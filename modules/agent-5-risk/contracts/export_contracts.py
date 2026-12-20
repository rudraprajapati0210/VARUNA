"""Regenerate contracts/openapi.json, forecast_grid example and example requests.
Run from module root:  python contracts/export_contracts.py"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from api.main import app
from engine.weather import MockWeatherAdapter, export_forecast_json

(ROOT / "contracts/openapi.json").write_text(json.dumps(app.openapi(), indent=1))
ex = ROOT / "contracts/examples"
EXAMPLES = {
 "exposure.request.json": {"portfolio_id": "demo-gujarat-cotton", "threshold_mm": 64.5, "prob_cutoff": 0.5, "model": "corrected", "compare_raw_corrected": True, "anonymize": False},
 "prioritize.request.json": {"portfolio_id": "demo-gujarat-cotton", "crews": 1, "weights": {"probability": 0.35, "value": 0.2, "vulnerability": 0.2, "urgency": 0.1, "importance": 0.15}},
 "scenario.request.json": {"portfolio_id": "demo-gujarat-cotton", "name": "Rainfall +30% (hypothetical)", "rainfall_change_pct": 30, "crews": 1},
 "insurance.request.json": {"portfolio_id": "demo-gujarat-cotton", "contract": {"trigger_mm": 100, "window_hours": 48, "region": {"type": "districts", "districts": ["Rajkot", "Surendranagar"]}, "payout_amount": 1000000, "max_payout": 1000000, "aggregation": "mean", "min_stations": 1, "conditions": ["Illustrative only"]}, "observations": []},
 "stress-test.request.json": {"portfolio_id": "demo-fictional-bank", "scale_pcts": [0, 10, 20, 30]},
 "route.request.json": {"route": json.load(open(ROOT / "fixtures/route_rajkot_surat.geojson")), "duration_hours": 6, "departure_hours": [0, 24, 48]},
 "report.request.json": {"portfolio_id": "demo-gujarat-cotton", "format": "html", "crews": 1, "rainfall_change_pct": 30},
}
for k, v in EXAMPLES.items(): (ex / k).write_text(json.dumps(v, indent=1))
(ROOT / "contracts/forecast_grid.example.json").write_text(json.dumps(export_forecast_json(MockWeatherAdapter().get_forecast())))
print("contracts exported")
