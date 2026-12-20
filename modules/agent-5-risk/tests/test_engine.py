import numpy as np, pandas as pd
from conftest import FIX
from engine import portfolio, pipeline, weather
from engine.common import RiskInputError
import pytest
from geospatial.geo import bilinear, exceed_prob, nearest_district

def test_bilinear_exact_at_nodes_and_midpoint():
    lats = np.array([0., 1.]); lons = np.array([0., 1.]); g = np.array([[0., 10.], [20., 30.]])
    assert bilinear(g, lats, lons, 1, 1)[0] == 30 and bilinear(g, lats, lons, .5, .5)[0] == 15
    assert np.isnan(bilinear(g, lats, lons, 2, 0.5)[0])

def test_exceed_prob_properties():
    assert abs(exceed_prob(50, 10, 50) - 0.5) < 1e-9
    assert exceed_prob(100, 10, 50) > 0.999 and exceed_prob(0, 10, 100) < 1e-6

def test_district_and_outside():
    assert nearest_district(22.3, 70.8)[0] == "Rajkot" and nearest_district(28.6, 77.2)[0] == "Outside reference area"

def test_validation_details():
    rows = [{"asset_id": "a", "asset_name": "n", "asset_type": "x", "latitude": "22", "longitude": "70", "asset_value": "1"},
            {"asset_id": "a", "asset_name": "n", "asset_type": "x", "latitude": "22", "longitude": "70", "asset_value": "1"},
            {"asset_id": "b", "asset_name": "n", "asset_type": "x", "latitude": "abc", "longitude": "70", "asset_value": "1"},
            {"asset_id": "c", "asset_name": "n", "asset_type": "x", "latitude": "22", "longitude": "70", "asset_value": "", "currency": ""}]
    df, errs, _ = portfolio.validate_rows(rows)
    assert len(df) == 1 and {e["field"] for e in errs} == {"asset_id", "coordinates", "asset_value"}
    with pytest.raises(RiskInputError): portfolio.validate_rows([{"asset_id": "a"}])

def test_missing_values_defaulted_with_warnings():
    r = [{"asset_id": "a", "asset_name": "n", "asset_type": "Cotton Yard", "latitude": 22, "longitude": 70, "asset_value": 5}]
    df, e, w = portfolio.validate_rows(r)
    assert df.currency[0] == "INR" and df.vulnerability[0] == "medium" and df.asset_type[0] == "cotton_yard" and len(w) >= 2

def test_csv_injection_neutralised():
    df = pd.DataFrame({"asset_name": ["=HYPERLINK(1)", "ok"]}); assert "'=HYPERLINK" in portfolio.export_csv(df)

def test_multi_currency_requires_fx():
    df, _, _ = portfolio.ingest((FIX/"gujarat_cotton_portfolio.csv").read_bytes(), "x.csv"); df.loc[0, "currency"] = "USD"
    fc = weather.MockWeatherAdapter().get_forecast()
    with pytest.raises(RiskInputError): pipeline.compute_exposure(df, fc, pipeline.AnalysisParams())
    out = pipeline.compute_exposure(df, fc, pipeline.AnalysisParams(fx_rates={"USD": 80}))
    assert out.value_rep[0] == df.asset_value[0] * 80

def test_exposed_value_is_sum_of_exposed_and_not_loss():
    df, _, _ = portfolio.ingest((FIX/"gujarat_cotton_portfolio.csv").read_bytes(), "x.csv"); fc = weather.MockWeatherAdapter().get_forecast()
    r = pipeline.analyze(df, fc, pipeline.AnalysisParams()); f = r["frame"]
    assert r["summary"]["exposed_value"] == f.value_rep[f.exposed].sum() <= r["summary"]["total_asset_value"]

def test_file_adapter_roundtrip(tmp_path):
    import json
    fc = weather.MockWeatherAdapter().get_forecast(); p = tmp_path / "f.json"; p.write_text(json.dumps(weather.export_forecast_json(fc)))
    fc2 = weather.FileWeatherAdapter(str(p)).get_forecast()
    m1, _ = fc.at_points("corrected", [22.3], [70.8]); m2, _ = fc2.at_points("corrected", [22.3], [70.8])
    assert np.allclose(m1, m2, atol=0.01)
