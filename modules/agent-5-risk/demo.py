"""Offline Gujarat cotton-trader demo (no network, no server). Run: python demo.py [--html out.html]"""
import sys, pathlib, copy
ROOT = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(ROOT))
from engine import portfolio, pipeline, scenario, insurance, output
from engine.weather import get_adapter
from engine.pipeline import AnalysisParams

fc = get_adapter().get_forecast(); M = lambda v: f"INR {v/1e6:,.1f}M"
print(f"*** DATA MODE: {fc.data_mode.upper()} - synthetic forecast, fictional portfolio. Exposure is NOT loss. ***\n")
df, _, _ = portfolio.ingest((ROOT / "fixtures/gujarat_cotton_portfolio.csv").read_bytes(), "p.csv")
print(f"1. Uploaded {len(df)} fictional assets, total {M(df.asset_value.sum())}")
p = AnalysisParams(crews=1); res = {m: pipeline.analyze(df, fc, AnalysisParams(crews=1, model=m)) for m in ("raw", "corrected")}
print("2-3. Exposure (>=64.5 mm/24h, P>=0.5)")
for m, r in res.items(): s = r["summary"]; print(f"   {m:9s}: {s['n_exposed']} assets exposed, exposed value {M(s['exposed_value'])}")
print("4-5. Priority (1 crew) - cotton yards")
cmp = pipeline.compare_priority(res["raw"]["priority"], res["corrected"]["priority"], 1)
for a in cmp["assets"]:
    if a["asset_id"].startswith("CTN"): print(f"   {a['asset_id']}: raw rank {a['rank_raw']} -> corrected rank {a['rank_corrected']} ({a['action_corrected']})")
print("   Act first (raw):", cmp["act_first_raw"], "| (corrected):", cmp["act_first_corrected"])
print("   Why:", res["corrected"]["priority"][0]["explanation"])
sc = scenario.run_scenario(df, fc, p, rainfall_change_pct=30, name="+30% rainfall")
d = sc["differences"]; print(f"6. HYPOTHETICAL +30% rainfall: {d['delta_n_exposed']:+d} exposed assets, {d['delta_exposed_value']/1e6:+.1f}M exposed value; newly exposed {d['newly_exposed']}")
c = {"trigger_mm": 100, "window_hours": 48, "region": {"type": "districts", "districts": ["Rajkot", "Surendranagar"]}, "payout_amount": 1e6, "max_payout": 1e6}
ev = insurance.evaluate(c, fc, "corrected", df)
print(f"7. Insurance sandbox (DEMO): forecast P(trigger) mean {ev['forecast_probability_of_trigger']['mean']:.2f}; observed={ev['observed']['status']}; payout={ev['illustrative_payout']}")
rep = output.build_report(df, fc, p, "Fictional Gujarat cotton trader", sc)
out = pathlib.Path(sys.argv[sys.argv.index("--html") + 1]) if "--html" in sys.argv else ROOT / "demo_report.html"
out.write_text(output.report_html(rep)); out.with_suffix(".csv").write_text(output.report_csv(rep)); print(f"8. Reports written: {out}, {out.with_suffix('.csv')}")
