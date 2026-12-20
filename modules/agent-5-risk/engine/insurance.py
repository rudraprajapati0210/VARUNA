"""Illustrative PARAMETRIC INSURANCE SANDBOX. A demonstration only: not an
insurance contract, not underwriting, not pricing. A forecast never confirms a
payout; only supplied OBSERVATIONS can satisfy a trigger."""
from __future__ import annotations
import numpy as np
from shapely.geometry import Point, shape
from engine.common import RiskInputError
from engine.weather import ForecastField
from geospatial.geo import exceed_prob

BANNER = ("DEMONSTRATION ONLY - not an insurance contract or underwriting system. "
          "A forecast probability is not an observed trigger and never confirms a payout.")


def _region_points(region, fc, assets):
    t = region.get("type")
    if t == "districts":
        if assets is None: raise RiskInputError("districts region needs a portfolio_id (assets locate the district)")
        a = assets[assets.district.isin(region.get("districts", []))]
        pts = list(zip(a.latitude, a.longitude)); poly = None
    elif t == "bbox":
        x0, y0, x1, y1 = region["bbox"]; poly = shape({"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]})
    elif t == "polygon":
        try: poly = shape(region["geometry"])
        except Exception: raise RiskInputError("invalid polygon geometry")
        if poly.geom_type != "Polygon" or not poly.is_valid: raise RiskInputError("region must be a valid Polygon")
    else: raise RiskInputError("region.type must be districts, bbox or polygon")
    if t != "districts":
        pts = [(la, lo) for la in fc.lats for lo in fc.lons if poly.contains(Point(lo, la))]
        if not pts:
            c = poly.centroid; pts = [(c.y, c.x)]
    if not pts: raise RiskInputError("region contains no sample points")
    return pts, poly


def _in_region(lat, lon, region, poly, districts_assets):
    if region["type"] == "districts": return None
    return poly.contains(Point(lon, lat))


def evaluate(contract: dict, fc: ForecastField, mode: str, assets=None, observations=None, period_corr=0.5):
    trig = float(contract["trigger_mm"]); win = int(contract["window_hours"])
    pay, cap = float(contract["payout_amount"]), float(contract["max_payout"])
    if trig <= 0 or pay < 0 or cap < 0: raise RiskInputError("trigger_mm > 0 and payouts >= 0 required")
    if win not in fc.period_end_hours: raise RiskInputError(f"window_hours must be one of {fc.period_end_hours}")
    structure = contract.get("payout_structure", "step"); exit_mm = contract.get("exit_mm")
    if structure == "linear" and (exit_mm is None or exit_mm <= trig): raise RiskInputError("linear payout needs exit_mm > trigger_mm")
    agg = contract.get("aggregation", "mean"); min_st = int(contract.get("min_stations", 1))
    pts, poly = _region_points(contract["region"], fc, assets)
    lat = np.array([p[0] for p in pts]); lon = np.array([p[1] for p in pts])
    m, s = fc.at_points(mode, lat, lon)
    k = fc.period_end_hours.index(win) + 1
    mu = m[:k].sum(axis=0)
    sds = s[:k]
    var = (sds ** 2).sum(axis=0) + 2 * period_corr * sum(sds[i] * sds[j] for i in range(k) for j in range(i + 1, k)) if k > 1 else sds[0] ** 2
    ok = ~np.isnan(mu)
    prob = exceed_prob(mu[ok], np.sqrt(var[ok]), trig) if ok.any() else np.array([])
    fprob = {"n_sample_points": int(ok.sum()), "mean": float(prob.mean()) if len(prob) else None,
             "min": float(prob.min()) if len(prob) else None, "max": float(prob.max()) if len(prob) else None,
             "window_rain_mean_mm_avg": float(mu[ok].mean()) if ok.any() else None,
             "method": f"normal approximation on summed {win} h window; period correlation assumed {period_corr} (user-adjustable assumption)",
             "note": "Range across sample points, not a joint probability that the contract aggregation is met."}
    # observed trigger
    obs_in = []
    for o in observations or []:
        if _in_region(o["lat"], o["lon"], contract["region"], poly, assets) in (True, None): obs_in.append(o)
    if contract["region"]["type"] == "districts" and obs_in:
        from geospatial.geo import nearest_district
        dd = nearest_district([o["lat"] for o in obs_in], [o["lon"] for o in obs_in])
        obs_in = [o for o, d in zip(obs_in, dd) if d in contract["region"]["districts"]]
    if not observations: status, agg_val = "not_observed", None
    elif len(obs_in) < min_st: status, agg_val = "insufficient_observations", None
    else:
        vals = [o["rainfall_mm"] for o in obs_in]; agg_val = float(np.mean(vals) if agg == "mean" else np.max(vals))
        status = "trigger_met" if agg_val >= trig else "trigger_not_met"
    if status == "trigger_met":
        raw = pay if structure == "step" else pay * min((agg_val - trig) / (exit_mm - trig), 1.0)
        payout = min(raw, cap)
    elif status == "not_observed": payout = None
    else: payout = 0.0
    return {"banner": BANNER, "contract_echo": contract, "data_mode": fc.data_mode, "forecast_mode": mode,
            "forecast_probability_of_trigger": fprob,
            "observed": {"status": status, "n_stations_in_region": len(obs_in), "aggregated_rainfall_mm": agg_val,
                         "aggregation": agg, "min_stations": min_st},
            "illustrative_payout": payout,
            "payout_basis": "observations only" if status in ("trigger_met", "trigger_not_met") else "none - no qualifying observations supplied; forecast cannot trigger a payout",
            "conditions": contract.get("conditions", [])}
