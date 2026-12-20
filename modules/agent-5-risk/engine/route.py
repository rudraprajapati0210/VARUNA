"""Route weather exposure along a GeoJSON LineString. Reports where sampled
route points meet the rainfall criterion in forecast periods; never declares a route safe."""
from __future__ import annotations
import numpy as np
from engine.common import RiskInputError
from engine.weather import ForecastField
from geospatial.geo import densify_line, exceed_prob, GEOD

MAX_VERTS = 5000


def parse_route(geojson) -> list:
    g = geojson.get("geometry", geojson) if isinstance(geojson, dict) else None
    if not g or g.get("type") != "LineString": raise RiskInputError("route must be a GeoJSON LineString (or Feature of one)")
    c = g.get("coordinates")
    if not isinstance(c, list) or not (2 <= len(c) <= MAX_VERTS): raise RiskInputError(f"LineString needs 2-{MAX_VERTS} vertices")
    for p in c:
        if not (isinstance(p, list) and len(p) >= 2 and -180 <= p[0] <= 180 and -90 <= p[1] <= 90): raise RiskInputError("route has invalid coordinates")
    return [tuple(p[:2]) for p in c]


def analyze_route(geojson, fc: ForecastField, mode, threshold_mm, prob_cutoff, spacing_km=2.0,
                  duration_hours=6.0, departure_hours=(0, 24, 48), rain_scale=1.0):
    coords = parse_route(geojson)
    if not 0.5 <= spacing_km <= 25: raise RiskInputError("spacing_km must be in [0.5, 25]")
    if duration_hours <= 0: raise RiskInputError("duration_hours must be > 0")
    pts, cum, total = densify_line(coords, spacing_km)
    if total > 3000: raise RiskInputError("route longer than 3000 km not supported")
    mean, sd = fc.at_points(mode, pts[:, 1], pts[:, 0]); mean, sd = mean * rain_scale, sd * rain_scale
    covered = ~np.isnan(mean).any(axis=0)
    prob = np.nan_to_num(exceed_prob(mean, sd, threshold_mm), nan=0.0)   # (P, N)
    ends = fc.period_end_hours; horizon = ends[-1]
    frac = cum / total if total > 0 else np.zeros_like(cum)
    step = (cum[1:] - cum[:-1]); seg_km = np.append(step, step[-1] if len(step) else 0.0)
    options = []
    for dep in departure_hours:
        t = dep + duration_hours * frac
        beyond = t >= horizon
        k = np.clip((t // 24).astype(int), 0, len(ends) - 1)
        p_pass = prob[k, np.arange(len(k))]
        flag = covered & ~beyond & (p_pass >= prob_cutoff)
        # merge consecutive flagged samples into segments
        segs, i = [], 0
        while i < len(flag):
            if flag[i]:
                j = i
                while j + 1 < len(flag) and flag[j + 1]: j += 1
                sl = slice(i, j + 1)
                segs.append({"start_km": float(cum[i]), "end_km": float(cum[j]), "length_km": float(seg_km[sl].sum()),
                             "max_probability": float(p_pass[sl].max()), "forecast_period": f"{(int(k[i]) * 24)}-{(int(k[i]) + 1) * 24}h",
                             "mean_rain_mm": float(mean[k[sl], np.arange(len(k))[sl]].mean()),
                             "geometry": {"type": "LineString", "coordinates": pts[max(i - 0, 0):j + 1].round(5).tolist() if j > i else (pts[[i, min(i + 1, len(pts) - 1)]].round(5).tolist())}})
                i = j + 1
            else: i += 1
        options.append({"departure_hours": dep, "duration_hours": duration_hours,
                        "exposed_km": float(seg_km[flag].sum()), "n_segments": len(segs),
                        "max_probability_along_route": float(p_pass[covered & ~beyond].max()) if (covered & ~beyond).any() else None,
                        "km_without_forecast_coverage_or_beyond_horizon": float(seg_km[~covered | beyond].sum()),
                        "segments": segs})
    best = min(options, key=lambda o: (o["exposed_km"], o["departure_hours"]))
    return {"route_length_km": float(total), "n_samples": len(pts), "sample_spacing_km": spacing_km,
            "options": options,
            "lowest_flagged_km_option": {"departure_hours": best["departure_hours"], "exposed_km": best["exposed_km"]},
            "limitations": [f"Forecast resolution about {fc.resolution_deg} deg (~{fc.resolution_deg * 111:.0f} km); sub-grid storms and road-level flooding are not resolved.",
                            "Travel-time position is a linear approximation between departure and arrival.",
                            "Low rainfall probability does not mean the route is safe; no road, drainage, flood-depth or traffic data are used.",
                            f"Forecast covers {horizon} h only; later portions are reported as uncovered."]}
