"""Climate stress testing of fictional institutional portfolios: exposure
concentration under HYPOTHETICAL rainfall scalings. No credit-loss, PD/LGD or
regulatory capital modelling."""
from __future__ import annotations
import copy
from engine.common import RiskInputError
from engine.pipeline import AnalysisParams, compute_exposure, summarize


def hhi(values):
    t = sum(values)
    return None if t <= 0 else float(sum((v / t) ** 2 for v in values))


def _conc(rows, key):
    vals = [r["exposed_value"] for r in rows]; t = sum(vals)
    srt = sorted(vals, reverse=True)
    return {"hhi": hhi(vals), "top1_share": (srt[0] / t) if t else None, "top3_share": (sum(srt[:3]) / t) if t else None,
            "n_groups_exposed": sum(1 for v in vals if v > 0)}


def run(assets, fc, base: AnalysisParams, scale_pcts=(0, 10, 20, 30), thresholds=None):
    if not scale_pcts: raise RiskInputError("scale_pcts must be non-empty")
    thresholds = thresholds or [base.threshold_mm]
    grid = []
    for thr in thresholds:
        for pct in scale_pcts:
            for mode in ("raw", "corrected"):
                p = copy.deepcopy(base); p.model = mode; p.threshold_mm = thr; p.rain_scale = base.rain_scale * (1 + pct / 100)
                s = summarize(compute_exposure(assets, fc, p), fc, p)
                grid.append({"threshold_mm": thr, "rainfall_change_pct": pct, "model": mode,
                             "n_exposed": s["n_exposed"], "exposed_value": s["exposed_value"],
                             "exposed_share_of_total": s["exposed_value"] / s["total_asset_value"] if s["total_asset_value"] else None,
                             "by_district": s["by_district"], "by_sector": s["by_category"],
                             "concentration_district": _conc(s["by_district"], "district"),
                             "concentration_sector": _conc(s["by_category"], "asset_type")})
    corr = [g for g in grid if g["model"] == "corrected" and g["threshold_mm"] == thresholds[0]]
    base_v = corr[0]["exposed_value"] if corr else 0
    sens = [{"rainfall_change_pct": g["rainfall_change_pct"], "exposed_value": g["exposed_value"],
             "delta_vs_first": g["exposed_value"] - base_v} for g in corr]
    cmp = [{"rainfall_change_pct": pct, "thresholds": thr,
            "raw_exposed_value": next(g for g in grid if g["rainfall_change_pct"] == pct and g["model"] == "raw" and g["threshold_mm"] == thr)["exposed_value"],
            "corrected_exposed_value": next(g for g in grid if g["rainfall_change_pct"] == pct and g["model"] == "corrected" and g["threshold_mm"] == thr)["exposed_value"]}
           for thr in thresholds for pct in scale_pcts]
    return {"hypothetical": True, "scenarios": grid, "sensitivity_corrected": sens, "raw_vs_corrected": cmp,
            "not_modelled": ["credit losses (PD/LGD)", "regulatory capital", "flood depth", "supply-chain effects"]}
