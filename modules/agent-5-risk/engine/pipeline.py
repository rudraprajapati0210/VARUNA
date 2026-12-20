"""Exposure computation, aggregation and priority scoring (shared by every module)."""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
import pandas as pd
from engine.common import RiskInputError
from engine.portfolio import VULN_LEVELS
from engine.weather import ForecastField
from geospatial.geo import exceed_prob

DEFAULT_THRESHOLD_MM = 64.5   # IMD "heavy rain" lower bound per 24 h (verify against current IMD definition)
DEFAULT_WEIGHTS = {"probability": 0.35, "value": 0.20, "vulnerability": 0.20, "urgency": 0.10, "importance": 0.15}
FACTOR_LABELS = {"probability": "heavy-rainfall probability", "value": "asset value (share of portfolio max)",
                 "vulnerability": "vulnerability category", "urgency": "time until forecast event",
                 "importance": "operational importance"}


@dataclass
class AnalysisParams:
    threshold_mm: float = DEFAULT_THRESHOLD_MM
    prob_cutoff: float = 0.5
    model: str = "corrected"
    rain_scale: float = 1.0
    crews: int = 1
    weights: dict = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    reporting_currency: str = "INR"
    fx_rates: dict = field(default_factory=dict)  # {"USD": 83.0} = units of reporting currency per 1 unit

    def validate(self):
        if self.threshold_mm <= 0: raise RiskInputError("threshold_mm must be > 0")
        if not 0 < self.prob_cutoff <= 1: raise RiskInputError("prob_cutoff must be in (0, 1]")
        if self.rain_scale <= 0: raise RiskInputError("rain scale must be > 0")
        if self.crews < 0: raise RiskInputError("crews must be >= 0")
        w = {k: float(self.weights.get(k, 0)) for k in DEFAULT_WEIGHTS}
        extra = set(self.weights) - set(DEFAULT_WEIGHTS)
        if extra: raise RiskInputError(f"unknown weight keys: {sorted(extra)}")
        if any(v < 0 for v in w.values()) or sum(w.values()) <= 0: raise RiskInputError("weights must be >= 0 and not all zero")
        return self


def normalised_weights(w):
    w = {k: float(w.get(k, 0)) for k in DEFAULT_WEIGHTS}; s = sum(w.values())
    return {k: v / s for k, v in w.items()}


def _reporting_values(df, p: AnalysisParams):
    rate = df.currency.map(lambda c: 1.0 if c == p.reporting_currency else p.fx_rates.get(c))
    if rate.isna().any():
        bad = sorted(set(df.currency[rate.isna()]))
        raise RiskInputError(f"Currencies {bad} differ from reporting currency {p.reporting_currency}; supply fx_rates (no FX feed is bundled).")
    return df.asset_value * rate


def compute_exposure(assets: pd.DataFrame, fc: ForecastField, p: AnalysisParams) -> pd.DataFrame:
    p.validate(); df = assets.copy().reset_index(drop=True)
    df["value_rep"] = _reporting_values(df, p)
    mean, sd = fc.at_points(p.model, df.latitude.values, df.longitude.values)  # (P, N)
    covered = ~np.isnan(mean).any(axis=0)
    mean, sd = mean * p.rain_scale, sd * p.rain_scale
    prob = np.nan_to_num(exceed_prob(mean, sd, p.threshold_mm), nan=0.0)
    ends = fc.period_end_hours; starts = fc.period_start_hours
    for k, h in enumerate(ends):
        df[f"mean_mm_{h}"] = mean[k]; df[f"sd_mm_{h}"] = sd[k]; df[f"prob_{h}"] = prob[k]
    pmax = prob.max(axis=0)
    df["covered"] = covered
    df["max_prob"] = np.where(covered, pmax, 0.0)
    df["exposed"] = covered & (df.max_prob >= p.prob_cutoff)
    hit = prob >= p.prob_cutoff
    first_hit = np.where(hit.any(axis=0), hit.argmax(axis=0), prob.argmax(axis=0))
    df["event_period_end"] = np.array(ends)[first_hit]
    df["lead_hours"] = np.array(starts)[first_hit]
    idx = np.arange(len(df))
    df["peak_mean_mm"] = mean[first_hit, idx]; df["peak_sd_mm"] = sd[first_hit, idx]
    df["prob_weighted_value"] = df.value_rep * df.max_prob   # exposure weighting, NOT expected loss
    return df


def _grp(df, key):
    g = df.groupby(key).apply(lambda x: pd.Series({
        "n_assets": len(x), "n_exposed": int(x.exposed.sum()), "total_value": x.value_rep.sum(),
        "exposed_value": x.value_rep[x.exposed].sum()}), include_groups=False).reset_index()
    return g.sort_values("exposed_value", ascending=False).to_dict("records")


def summarize(df, fc, p: AnalysisParams) -> dict:
    ends = fc.period_end_hours; starts = fc.period_start_hours
    by_period = []
    for s, e in zip(starts, ends):
        m = df.covered & (df[f"prob_{e}"] >= p.prob_cutoff)
        by_period.append({"period": f"{s}-{e}h", "period_end_hours": e, "n_exposed": int(m.sum()),
                          "exposed_value": float(df.value_rep[m].sum())})
    unc = df[df.exposed]
    return {"model": p.model, "threshold_mm": p.threshold_mm, "prob_cutoff": p.prob_cutoff, "rain_scale": p.rain_scale,
            "reporting_currency": p.reporting_currency,
            "total_asset_value": float(df.value_rep.sum()), "n_assets": len(df),
            "n_exposed": int(df.exposed.sum()), "exposed_value": float(df.value_rep[df.exposed].sum()),
            "probability_weighted_exposed_value": float(df.prob_weighted_value[df.exposed].sum()),
            "n_without_forecast_coverage": int((~df.covered).sum()),
            "mean_forecast_sd_mm_exposed": float(unc.peak_sd_mm.mean()) if len(unc) else None,
            "by_district": _grp(df, "district"), "by_category": _grp(df, "asset_type"), "by_period": by_period}


def priority(df: pd.DataFrame, p: AnalysisParams) -> list[dict]:
    """Transparent weighted additive score in [0, 100] over exposed assets."""
    w = normalised_weights(p.weights); vmax = max(df.value_rep.max(), 1e-9)
    maxlead = max(df.event_period_end.max(), 1)
    f = pd.DataFrame({"probability": df.max_prob, "value": df.value_rep / vmax,
                      "vulnerability": df.vulnerability.map(VULN_LEVELS).fillna(0.5),
                      "urgency": 1 - df.lead_hours / maxlead, "importance": df.operational_importance / 5.0})
    contrib = pd.DataFrame({k: 100 * w[k] * f[k] for k in w})
    out = df[["asset_id", "asset_name", "asset_type", "district", "value_rep", "max_prob", "lead_hours", "exposed"]].copy()
    out["score"] = contrib.sum(axis=1)
    out = out.join(f.add_prefix("f_")).join(contrib.add_prefix("c_"))
    ex = out[out.exposed].sort_values(["score", "asset_id"], ascending=[False, True])
    ranks = {a: i + 1 for i, a in enumerate(ex.asset_id)}
    rows = []
    for _, r in out.iterrows():
        rk = ranks.get(r.asset_id)
        top = sorted(((k, r[f"c_{k}"]) for k in w), key=lambda t: -t[1])[:2]
        if rk is None:
            action = "below_exposure_cutoff"
            why = (f"Not ranked: forecast probability {r.max_prob:.2f} is below the cutoff {p.prob_cutoff:.2f} "
                   f"for >= {p.threshold_mm:g} mm/24 h.")
        else:
            action = "act_first" if rk <= p.crews else "monitor"
            why = (f"Rank {rk} of {len(ex)} exposed assets, score {r.score:.1f}/100. Largest contributors: "
                   + "; ".join(f"{FACTOR_LABELS[k]} ({v:.1f} pts)" for k, v in top)
                   + f". Peak probability {r.max_prob:.2f}, earliest relevant period starts at +{int(r.lead_hours)} h. "
                   + (f"Within the {p.crews} available crew(s)." if action == "act_first" else
                      f"Outside the {p.crews} available crew(s); keep under watch.")
                   + " Decision support only; no protection outcome is guaranteed.")
        rows.append({"asset_id": r.asset_id, "asset_name": r.asset_name, "asset_type": r.asset_type,
                     "district": r.district, "rank": rk, "score": round(float(r.score), 2), "action": action,
                     "probability": round(float(r.max_prob), 4), "lead_hours": int(r.lead_hours),
                     "asset_value": float(r.value_rep),
                     "factors": {k: round(float(r[f"f_{k}"]), 4) for k in w},
                     "contributions": {k: round(float(r[f"c_{k}"]), 2) for k in w},
                     "weights_used": {k: round(v, 4) for k, v in w.items()}, "explanation": why})
    rows.sort(key=lambda x: (x["rank"] is None, x["rank"] or 0, x["asset_id"]))
    return rows


def compare_priority(raw_rows, corr_rows, crews):
    r = {x["asset_id"]: x for x in raw_rows}; c = {x["asset_id"]: x for x in corr_rows}
    items = []
    for aid in c:
        a, b = r[aid], c[aid]
        items.append({"asset_id": aid, "asset_name": b["asset_name"], "rank_raw": a["rank"], "rank_corrected": b["rank"],
                      "rank_change": (a["rank"] - b["rank"]) if a["rank"] and b["rank"] else None,
                      "action_raw": a["action"], "action_corrected": b["action"],
                      "action_changed": a["action"] != b["action"]})
    items.sort(key=lambda x: (x["rank_corrected"] is None, x["rank_corrected"] or 0, x["asset_id"]))
    sel = lambda rows: [x["asset_id"] for x in rows if x["action"] == "act_first"]
    return {"crews": crews, "act_first_raw": sel(raw_rows), "act_first_corrected": sel(corr_rows),
            "selection_differs": set(sel(raw_rows)) != set(sel(corr_rows)), "assets": items}


def analyze(assets, fc, p: AnalysisParams, with_priority=True) -> dict:
    df = compute_exposure(assets, fc, p)
    out = {"summary": summarize(df, fc, p), "frame": df}
    if with_priority: out["priority"] = priority(df, p)
    return out
