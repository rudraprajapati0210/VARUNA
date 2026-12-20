"""GeoJSON output for Agent 2 (globe) and downloadable reports (CSV / printable HTML)."""
from __future__ import annotations
import html, io
from datetime import datetime, timezone
from engine.common import DISCLAIMER, HYPOTHETICAL, clean
from engine.pipeline import AnalysisParams, analyze, compare_priority
from engine.portfolio import _csv_safe
from geospatial.geo import anonymise_id, feature_collection, point_feature, value_band


def exposure_geojson(frame, priority_rows, p: AnalysisParams, fc, anonymize=False, hypothetical=False):
    score = {r["asset_id"]: r["score"] if r["rank"] is not None else None for r in priority_rows}
    feats = []
    for _, r in frame.iterrows():
        status = "no_forecast_coverage" if not r.covered else ("exposed" if r.exposed else "not_exposed")
        lon, lat = (round(r.longitude, 1), round(r.latitude, 1)) if anonymize else (r.longitude, r.latitude)
        props = {"asset_id": anonymise_id(r.asset_id) if anonymize else r.asset_id,
                 "asset_category": r.asset_type, "exposure_status": status, "rainfall_threshold_mm": p.threshold_mm,
                 "forecast_probability": round(float(r.max_prob), 4), "priority_score": score.get(r.asset_id),
                 "data_mode": fc.data_mode, "forecast_model": p.model, "timestamp": fc.issued_at,
                 "hypothetical": bool(hypothetical or r.get("hypothetical_addition", False)),
                 "anonymized": anonymize}
        if anonymize: props["asset_value_band"] = value_band(r.value_rep)
        else: props["asset_value"] = float(r.value_rep); props["asset_name"] = r.asset_name
        feats.append(point_feature(float(lon), float(lat), props))
    return clean(feature_collection(feats, properties={
        "disclaimer": DISCLAIMER + (" " + HYPOTHETICAL if hypothetical else ""), "schema": "varuna.risk.exposure/1.0"}))


def build_report(assets, fc, p: AnalysisParams, name="Portfolio", scenario=None):
    out = {}
    for m in ("raw", "corrected"):
        q = AnalysisParams(**{**p.__dict__, "model": m}); out[m] = analyze(assets, fc, q)
    primary = out[p.model if p.model in out else "corrected"]
    return {"name": name, "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "forecast_issued_at": fc.issued_at, "data_mode": fc.data_mode, "sources": fc.sources,
            "params": {k: v for k, v in p.__dict__.items()}, "raw": out["raw"]["summary"], "corrected": out["corrected"]["summary"],
            "priority": primary["priority"],
            "priority_comparison": compare_priority(out["raw"]["priority"], out["corrected"]["priority"], p.crews),
            "scenario": clean({k: v for k, v in scenario.items() if not k.startswith("_")}) if scenario else None,
            "frame": primary["frame"]}


LIMITS = ["Exposure is not loss: exposed asset value does not estimate damage, flood depth or financial loss.",
          "Forecast resolution is coarse (grid-cell scale); local conditions are not resolved.",
          "Probabilities use a normal approximation of forecast mean and spread.",
          "District assignment uses nearest reference points, not official boundaries.",
          "Priority scores are transparent weighted sums, not validated risk models, and guarantee no protection outcome."]


def report_csv(rep) -> str:
    f = rep["frame"]; pr = {r["asset_id"]: r for r in rep["priority"]}
    lines = [f"# VARUNA climate exposure report - {rep['name']}", f"# generated_at: {rep['generated_at']}",
             f"# forecast_issued_at: {rep['forecast_issued_at']}  data_mode: {rep['data_mode']}",
             f"# {DISCLAIMER}"] + ([f"# {HYPOTHETICAL}"] if rep["scenario"] else []) + \
            [f"# limitation: {x}" for x in LIMITS]
    cols = ["asset_id", "asset_name", "asset_type", "district", "asset_value_reporting", "forecast_probability",
            "exposed", "priority_rank", "priority_score", "action", "explanation"]
    buf = io.StringIO(); import csv; w = csv.writer(buf); w.writerow(cols)
    for _, r in f.iterrows():
        q = pr[r.asset_id]
        w.writerow([_csv_safe(v) for v in [r.asset_id, r.asset_name, r.asset_type, r.district, round(r.value_rep, 2),
                    round(r.max_prob, 4), bool(r.exposed), q["rank"], q["score"], q["action"], q["explanation"]]])
    return "\n".join(lines) + "\n" + buf.getvalue()


def report_html(rep) -> str:
    e = html.escape; raw, cor = rep["raw"], rep["corrected"]; cur = cor["reporting_currency"]
    money = lambda v: f"{cur} {v:,.0f}"
    def table(rows, heads):
        return "<table><tr>" + "".join(f"<th>{e(h)}</th>" for h in heads) + "</tr>" + "".join(
            "<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
    pri = [[r["rank"] or "-", r["asset_name"], r["district"], f"{r['probability']:.2f}", r["score"], r["action"], r["explanation"]]
           for r in rep["priority"] if r["rank"]]
    dist = [[d["district"], d["n_exposed"], money(d["exposed_value"])] for d in cor["by_district"] if d["n_exposed"]]
    sc = rep["scenario"]
    sc_html = ""
    if sc:
        a = sc["assumptions"]
        sc_html = (f"<h2>Scenario assumptions (hypothetical)</h2><p class=warn>{e(HYPOTHETICAL)}</p><p>Rainfall change {a['rainfall_change_pct']}%, "
                   f"threshold {a['threshold_mm']} mm, model {e(a['model'])}. Exposed assets: baseline {sc['baseline']['n_exposed']} -> scenario "
                   f"{sc['scenario']['n_exposed']}; exposed value {money(sc['baseline']['exposed_value'])} -> {money(sc['scenario']['exposed_value'])}.</p>")
    return f"""<!doctype html><html lang=en><meta charset=utf-8><title>VARUNA exposure report</title>
<style>body{{font:14px/1.5 system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1d2530}}
table{{border-collapse:collapse;width:100%;margin:.5rem 0}}td,th{{border:1px solid #bcc5d0;padding:4px 8px;text-align:left;vertical-align:top}}
.warn{{border-left:4px solid #b25e00;padding:.4rem .8rem;background:#fff6e8}}@media print{{body{{margin:0}}}}</style>
<h1>Climate exposure report: {e(rep['name'])}</h1>
<p>Generated {e(rep['generated_at'])}. Forecast issued {e(rep['forecast_issued_at'])}. Data mode: <b>{e(rep['data_mode'])}</b>.
Sources: {e('; '.join(s.get('name','?') for s in rep['sources']))}.</p>
<p class=warn><b>Exposure is not loss.</b> {e(DISCLAIMER)}</p>
<h2>Portfolio summary</h2><p>{cor['n_assets']} assets, total value {money(cor['total_asset_value'])}. Rainfall criterion: at least
{cor['threshold_mm']:g} mm per 24 h with forecast probability at least {cor['prob_cutoff']:.2f}.</p>
<h2>Exposure: raw vs corrected forecast</h2>{table([["Raw", raw['n_exposed'], money(raw['exposed_value'])], ["Corrected", cor['n_exposed'], money(cor['exposed_value'])]], ["Forecast","Exposed assets","Exposed asset value"])}
<h2>Exposure by district (corrected)</h2>{table(dist, ["District","Exposed assets","Exposed value"])}
<h2>Priority recommendations ({e(rep['params']['model'])} forecast, {rep['params']['crews']} crew(s))</h2>{table(pri, ["Rank","Asset","District","Probability","Score","Action","Why"])}
<p>Raw and corrected selections differ: <b>{'yes' if rep['priority_comparison']['selection_differs'] else 'no'}</b>
(raw: {e(', '.join(rep['priority_comparison']['act_first_raw']) or 'none')}; corrected: {e(', '.join(rep['priority_comparison']['act_first_corrected']) or 'none')}).</p>
{sc_html}<h2>Uncertainty</h2><p>Mean forecast standard deviation at exposed assets: {('%.1f mm' % cor['mean_forecast_sd_mm_exposed']) if cor['mean_forecast_sd_mm_exposed'] else 'n/a'}.</p>
<h2>Limitations</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in LIMITS)}</ul></html>"""
