"""Geospatial helpers: district reference points, bilinear interpolation,
exceedance probability, GeoJSON helpers, anonymisation, route densification."""
from __future__ import annotations
import math
import numpy as np
from pyproj import Geod

GEOD = Geod(ellps="WGS84")
GUJARAT_BBOX = (68.0, 20.0, 74.6, 24.8)  # minx, miny, maxx, maxy (approximate)

# Approximate district headquarters coordinates (public geographic facts).
# These are REFERENCE POINTS, not boundaries. Nearest-reference assignment is an
# approximation; replace with official boundary polygons (e.g. Survey of India /
# GADM, check licence) via `assign_district_polygons` when available.
DISTRICT_REFS = {
    "Ahmedabad": (23.02, 72.57), "Gandhinagar": (23.22, 72.65), "Rajkot": (22.30, 70.80),
    "Surat": (21.17, 72.83), "Vadodara": (22.31, 73.18), "Bhavnagar": (21.76, 72.15),
    "Junagadh": (21.52, 70.46), "Surendranagar": (22.72, 71.65), "Amreli": (21.60, 71.22),
    "Mehsana": (23.59, 72.37), "Kutch": (23.25, 69.67), "Jamnagar": (22.47, 70.07),
    "Anand": (22.56, 72.95), "Bharuch": (21.70, 72.99), "Morbi": (22.82, 70.84),
    "Porbandar": (21.64, 69.60),
}

_erfc = np.vectorize(math.erfc, otypes=[float])


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0088 * 2 * np.arcsin(np.sqrt(a))


def nearest_district(lat, lon) -> np.ndarray:
    lat = np.atleast_1d(np.asarray(lat, float)); lon = np.atleast_1d(np.asarray(lon, float))
    names = list(DISTRICT_REFS)
    d = np.stack([haversine_km(lat, lon, DISTRICT_REFS[n][0], DISTRICT_REFS[n][1]) for n in names])
    out = np.array(names, dtype=object)[np.argmin(d, axis=0)]
    far = d.min(axis=0) > 120  # >120 km from any reference point: not reliably in Gujarat
    out[far] = "Outside reference area"
    return out


def bilinear(grid, lats, lons, plat, plon):
    """Bilinear interpolation on a regular lat/lon grid. NaN outside the grid."""
    plat = np.atleast_1d(np.asarray(plat, float)); plon = np.atleast_1d(np.asarray(plon, float))
    inside = (plat >= lats[0]) & (plat <= lats[-1]) & (plon >= lons[0]) & (plon <= lons[-1])
    i = np.clip(np.searchsorted(lats, plat, side="right") - 1, 0, len(lats) - 2)
    j = np.clip(np.searchsorted(lons, plon, side="right") - 1, 0, len(lons) - 2)
    ty = (plat - lats[i]) / (lats[i + 1] - lats[i]); tx = (plon - lons[j]) / (lons[j + 1] - lons[j])
    v = (grid[i, j] * (1 - ty) * (1 - tx) + grid[i + 1, j] * ty * (1 - tx)
         + grid[i, j + 1] * (1 - ty) * tx + grid[i + 1, j + 1] * ty * tx)
    return np.where(inside, v, np.nan)


def exceed_prob(mean, sd, threshold):
    """P(X >= threshold) under a normal approximation N(mean, sd). Documented
    simplification: real rainfall is skewed; use model-native probabilities when
    the forecast provider supplies them."""
    mean = np.asarray(mean, float); sd = np.maximum(np.asarray(sd, float), 1e-9)
    return 0.5 * _erfc((threshold - mean) / (sd * math.sqrt(2)))


def point_feature(lon, lat, props):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": props}


def feature_collection(features, **foreign):
    return {"type": "FeatureCollection", **foreign, "features": features}


def validate_feature_collection(fc) -> list[str]:
    """Light structural GeoJSON validation used by tests and the API."""
    errs = []
    if fc.get("type") != "FeatureCollection": errs.append("type must be FeatureCollection")
    for k, f in enumerate(fc.get("features", [])):
        g = f.get("geometry") or {}
        if f.get("type") != "Feature": errs.append(f"feature {k}: bad type")
        c = g.get("coordinates")
        if g.get("type") == "Point":
            if not (isinstance(c, list) and len(c) == 2 and -180 <= c[0] <= 180 and -90 <= c[1] <= 90):
                errs.append(f"feature {k}: bad Point coordinates")
        elif g.get("type") == "LineString":
            if not (isinstance(c, list) and len(c) >= 2): errs.append(f"feature {k}: bad LineString")
        else:
            errs.append(f"feature {k}: unsupported geometry {g.get('type')}")
    return errs


def densify_line(coords, spacing_km):
    """Resample a lon/lat polyline every ~spacing_km along the geodesic.
    Returns (points[N,2] lon/lat, cum_km[N], total_km)."""
    pts = [tuple(coords[0])]; cum = [0.0]; total = 0.0
    for (x1, y1), (x2, y2) in zip(coords[:-1], coords[1:]):
        _, _, dist = GEOD.inv(x1, y1, x2, y2); dist_km = dist / 1000
        n = max(int(math.ceil(dist_km / spacing_km)), 1)
        for k in range(1, n + 1):
            f = k / n
            lon, lat, _ = GEOD.fwd(x1, y1, GEOD.inv(x1, y1, x2, y2)[0], dist * f)
            pts.append((lon, lat)); cum.append(total + dist_km * f)
        total += dist_km
    return np.array(pts), np.array(cum), total


def anonymise_id(asset_id: str, salt: str = "varuna") -> str:
    import hashlib
    return "A-" + hashlib.sha256((salt + asset_id).encode()).hexdigest()[:8]


def value_band(v: float) -> str:
    """Coarse band for anonymised display (reporting-currency units)."""
    for lim, name in ((1e6, "under 1M"), (1e7, "1M-10M"), (1e8, "10M-100M")):
        if v < lim: return name
    return "over 100M"
