import json
from conftest import FIX
from geospatial.geo import validate_feature_collection

ENV = {"schema_version", "status", "data_mode", "source", "issued_at", "valid_at", "units", "data", "warnings"}

def test_health_and_envelope(client):
    r = client.get("/api/v1/risk/health"); j = r.json()
    assert r.status_code == 200 and set(j) == ENV and j["status"] == "ok" and j["data_mode"] == "demo"

def test_upload_csv_ok_and_listed(client):
    r = client.post("/api/v1/risk/portfolios", data={"name": "t"}, files={"file": ("p.csv", (FIX/"gujarat_cotton_portfolio.csv").read_bytes(), "text/csv")})
    assert r.status_code == 201 and r.json()["data"]["n_assets"] == 14
    ids = [p["portfolio_id"] for p in client.get("/api/v1/risk/portfolios").json()["data"]["portfolios"]]
    assert r.json()["data"]["portfolio_id"] in ids and "demo-gujarat-cotton" in ids

def test_upload_geojson_ok(client):
    gj = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [70.8, 22.3]},
          "properties": {"asset_id": "G1", "asset_name": "x", "asset_type": "warehouse", "asset_value": 1000}}]}
    r = client.post("/api/v1/risk/portfolios", files={"file": ("p.geojson", json.dumps(gj).encode())})
    assert r.status_code == 201 and r.json()["data"]["n_assets"] == 1

def test_invalid_files_rejected(client):
    for name, content in [("a.csv", (FIX/"invalid_missing_columns.csv").read_bytes()), ("b.csv", (FIX/"invalid_rows.csv").read_bytes()),
                          ("c.csv", b""), ("d.bin", b"\x00\x01\x02binary"), ("e.geojson", b"{not json"),
                          ("f.geojson", b'{"type":"Feature"}')]:
        r = client.post("/api/v1/risk/portfolios", files={"file": (name, content)})
        assert r.status_code == 422 and r.json()["status"] == "error", name

def test_partial_upload_keeps_valid_rows(client):
    r = client.post("/api/v1/risk/portfolios", data={"allow_partial": "true"}, files={"file": ("x.csv", (FIX/"invalid_rows.csv").read_bytes())})
    d = r.json()["data"]; assert r.status_code == 201 and d["n_assets"] == 1 and d["n_rejected_rows"] == 3

def test_exposure_reproducible_and_geojson_valid(post):
    a = post("exposure", {}).json(); b = post("exposure", {}).json()
    for j in (a, b): j["data"].pop("computed_at")
    assert a == b
    g = a["data"]["geojson"]; assert validate_feature_collection(g) == []
    p = g["features"][0]["properties"]
    for k in ("asset_id", "asset_category", "exposure_status", "rainfall_threshold_mm", "forecast_probability", "asset_value", "priority_score", "data_mode", "timestamp"):
        assert k in p
    assert "NOT expected financial loss" in a["data"]["disclaimer"]
    rc = a["data"]["raw_vs_corrected"]; assert rc["corrected"]["exposed_value"] != rc["raw"]["exposed_value"]

def test_anonymized_geojson_hides_details(post):
    g = post("exposure", {"anonymize": True}).json()["data"]["geojson"]
    for f in g["features"]:
        pr = f["properties"]; assert "asset_value" not in pr and "asset_name" not in pr and pr["asset_id"].startswith("A-")
        assert "CTN" not in json.dumps(f)

def test_prioritize_explainable_and_crew_limit(post):
    d = post("prioritize", {"crews": 2}).json()["data"]
    first = [r for r in d["ranking"] if r["action"] == "act_first"]; assert len(first) == 2
    assert all("Rank" in r["explanation"] and "guarantee" in r["explanation"] for r in first)
    assert abs(sum(first[0]["weights_used"].values()) - 1) < 1e-3
    assert "raw_vs_corrected" in d

def test_weights_change_ranking(post):
    a = post("prioritize", {"weights": {"probability": 1, "value": 0, "vulnerability": 0, "urgency": 0, "importance": 0}}).json()["data"]["ranking"]
    b = post("prioritize", {"weights": {"probability": 0, "value": 1, "vulnerability": 0, "urgency": 0, "importance": 0}}).json()["data"]["ranking"]
    assert [x["asset_id"] for x in a] != [x["asset_id"] for x in b]

def test_scenario_recalculates_and_is_labeled(post):
    base = post("scenario", {"rainfall_change_pct": 0}).json()["data"]; s = post("scenario", {"rainfall_change_pct": 30}).json()
    d = s["data"]
    assert d["hypothetical"] is True and any("HYPOTHETICAL" in w for w in s["warnings"])
    assert base["differences"]["delta_n_exposed"] == 0
    assert d["differences"]["delta_n_exposed"] > 0 and d["differences"]["delta_exposed_value"] > 0
    assert all(f["properties"]["hypothetical"] for f in d["geojson"]["features"])
    assert "flood" in " ".join(s["warnings"]).lower()

def test_scenario_other_levers(post):
    d = post("scenario", {"scenario_threshold_mm": 30}).json()["data"]; assert d["differences"]["delta_n_exposed"] > 0
    d = post("scenario", {"vulnerability_overrides": {"CTN-002": "very_high"}}).json()["data"]
    sc = {x["asset_id"]: x["score"] for x in d["priority_scenario"]}; bs = {x["asset_id"]: x["score"] for x in d["priority_baseline"]}
    assert sc["CTN-002"] > bs["CTN-002"] and sc["CTN-001"] == bs["CTN-001"]
    d = post("scenario", {"additional_assets": [{"asset_id": "NEW-1", "asset_name": "n", "asset_type": "warehouse", "latitude": 22.2, "longitude": 71.0, "asset_value": 5e7}]}).json()["data"]
    assert d["scenario"]["n_assets"] == d["baseline"]["n_assets"] + 1 and "NEW-1" in d["differences"]["newly_exposed"]
    assert post("scenario", {"vulnerability_overrides": {"NOPE": "low"}}).status_code == 422
    assert post("scenario", {"scenario_crews": 3, "scenario_model": "raw"}).status_code == 200

def test_insurance_forecast_alone_never_pays(post):
    c = {"trigger_mm": 100, "window_hours": 48, "region": {"type": "districts", "districts": ["Rajkot", "Surendranagar"]}, "payout_amount": 1e6, "max_payout": 1e6}
    d = post("insurance", {"contract": c}).json()["data"]
    assert d["forecast_probability_of_trigger"]["mean"] > 0.5 and d["observed"]["status"] == "not_observed" and d["illustrative_payout"] is None
    assert "DEMONSTRATION" in d["banner"]
    obs = lambda mm: [{"station_id": "s", "lat": 22.3, "lon": 70.8, "rainfall_mm": mm}]
    assert post("insurance", {"contract": c, "observations": obs(130)}).json()["data"]["illustrative_payout"] == 1e6
    assert post("insurance", {"contract": c, "observations": obs(50)}).json()["data"]["illustrative_payout"] == 0
    c2 = {**c, "payout_amount": 5e6, "max_payout": 2e6}
    assert post("insurance", {"contract": c2, "observations": obs(130)}).json()["data"]["illustrative_payout"] == 2e6

def test_insurance_bbox_and_validation(post):
    c = {"trigger_mm": 80, "window_hours": 24, "region": {"type": "bbox", "bbox": [69.5, 21, 71, 22.5]}, "payout_amount": 100, "max_payout": 100}
    assert post("insurance", {"contract": c, "portfolio_id": None}).status_code == 200
    assert post("insurance", {"contract": {**c, "window_hours": 36}}).status_code == 422
    assert post("insurance", {"contract": {**c, "bogus": 1}}).status_code == 422

def test_stress_test(post):
    d = post("stress-test", {"portfolio_id": "demo-fictional-bank"}).json()["data"]
    assert d["hypothetical"] and len(d["scenarios"]) == 8 and "credit losses (PD/LGD)" in d["not_modelled"]
    assert 0 < d["scenarios"][0]["concentration_district"]["hhi"] <= 1
    v = [s["exposed_value"] for s in d["sensitivity_corrected"]]; assert v == sorted(v)

def test_route(post):
    route = json.load(open(FIX/"route_rajkot_surat.geojson"))
    j = post("route", {"route": route}).json(); d = j["data"]
    assert d["route_length_km"] > 300 and len(d["options"]) == 3 and "safe" in " ".join(d["limitations"]).lower()
    assert validate_feature_collection(d["geojson"]) == []
    assert post("route", {"route": {"type": "Point", "coordinates": [0, 0]}}).status_code == 422

def test_reports(client):
    h = client.post("/api/v1/risk/report", json={"format": "html", "rainfall_change_pct": 30, "crews": 1})
    assert h.status_code == 200 and "Exposure is not loss" in h.text and "HYPOTHETICAL" in h.text and "Limitations" in h.text
    c = client.post("/api/v1/risk/report", json={"format": "csv"})
    assert "attachment" in c.headers["content-disposition"] and "NOT expected financial loss" in c.text and "CTN-001" in c.text

def test_portfolio_filter_group_export(client):
    d = client.get("/api/v1/risk/portfolios/demo-gujarat-cotton", params={"asset_type": "cotton_storage_yard", "group_by": "district"}).json()["data"]
    assert d["n_assets"] == 3 and len(d["groups"]) == 3
    assert client.get("/api/v1/risk/portfolios/demo-gujarat-cotton", params={"export": "csv"}).text.startswith("asset_id")
    assert client.get("/api/v1/risk/portfolios/nope").status_code == 404

def test_layers_and_strict_schema(client, post):
    assert len(client.get("/api/v1/risk/layers").json()["data"]["layers"]) >= 3
    r = post("exposure", {"threshold_mm": -1}); assert r.status_code == 422 and r.json()["status"] == "error"
    assert post("exposure", {"unknown": 1}).status_code == 422
