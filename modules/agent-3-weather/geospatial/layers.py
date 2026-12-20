from math import cos, radians, sin

from providers.base import Failure

units = {
    "raw": "mm",
    "corrected": "mm",
    "delta": "mm",
    "observed": "mm",
    "regime": "class",
    "lower": "mm",
    "upper": "mm",
    "p_heavy": "fraction",
    "rain": "mm",
    "pop": "fraction",
    "wind": "m/s",
    "temp": "C",
    "pressure": "hPa",
    "humidity": "%",
    "clouds": "%",
}


def layer(rows, key, mode):
    features = []
    for r in rows:
        x, y = r["lon"], r["lat"]
        if key not in units or key not in r:
            raise Failure("unsupported layer")
        p = {
            "value": r[key],
            "source": r["source"],
            "valid_at": r["valid_at"],
            "issued_at": r.get("issued_at"),
            "lead_h": r.get("lead_h"),
            "period_h": r.get("period_h", 24),
            "forecast_id": r.get("forecast_id"),
        }
        if key == "wind" and r["wind"] is not None and r["direction"] is not None:
            d = radians(r["direction"])
            p.update(u=-r["wind"] * sin(d), v=-r["wind"] * cos(d))
        if key == "observed":
            p.update(source="NOAA PERSIANN-CDR", issued_at=None, lead_h=None)
        if key in ("delta", "corrected", "lower", "upper") and r["source"] == "GFS":
            p["source"] = "GFS + experimental RF"
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [x, y]},
                "properties": p,
            }
        )
    if not features or all(f["properties"]["value"] is None for f in features):
        raise Failure("no layer data")
    xs = [r["lon"] for r in rows]
    ys = [r["lat"] for r in rows]
    return {
        "type": "FeatureCollection",
        "features": features,
        "bbox": [min(xs), min(ys), max(xs), max(ys)],
        "layer_id": key,
        "units": units[key],
        "data_mode": mode,
        "resolution": "0.25 degree sampled at 0.5"
        if rows[0]["source"] == "GFS"
        else None,
        "legend": {"variable": key, "null": "unknown"},
        "quality": ["Sample points only, no interpolation"],
    }
