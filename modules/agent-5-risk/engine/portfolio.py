"""Portfolio ingestion: CSV / GeoJSON parsing, validation, duplicate detection,
filtering, grouping and (injection-safe) CSV export."""
from __future__ import annotations
import io, json, re
import numpy as np
import pandas as pd
from engine.common import RiskInputError
from geospatial.geo import GUJARAT_BBOX, nearest_district

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
REQUIRED = ["asset_id", "asset_name", "asset_type", "latitude", "longitude", "asset_value"]
OPTIONAL = ["currency", "vulnerability", "operational_importance", "insured", "sum_insured",
            "deductible", "constraints"]
VULN_LEVELS = {"low": 0.25, "medium": 0.5, "high": 0.75, "very_high": 1.0}
ALIASES = {"id": "asset_id", "name": "asset_name", "type": "asset_type", "category": "asset_type",
           "lat": "latitude", "lon": "longitude", "lng": "longitude", "long": "longitude",
           "value": "asset_value", "vulnerability_category": "vulnerability",
           "operational_constraints": "constraints", "insurance_sum_insured": "sum_insured",
           "insurance_deductible": "deductible", "importance": "operational_importance"}


def _norm(h): 
    h = re.sub(r"[^a-z0-9]+", "_", str(h).strip().lower()).strip("_")
    return ALIASES.get(h, h)


def parse_upload(content: bytes, filename: str = "", content_type: str = "") -> list[dict]:
    """Return raw row dicts from CSV or GeoJSON bytes. Raises RiskInputError."""
    if len(content) == 0: raise RiskInputError("Uploaded file is empty.")
    if len(content) > MAX_BYTES: raise RiskInputError(f"File exceeds {MAX_BYTES // 1024 // 1024} MB limit.")
    if b"\x00" in content[:4096]: raise RiskInputError("File looks binary; upload CSV or GeoJSON text.")
    try: text = content.decode("utf-8-sig")
    except UnicodeDecodeError: raise RiskInputError("File is not valid UTF-8 text.")
    name = filename.lower()
    if name.endswith((".geojson", ".json")) or text.lstrip().startswith("{"):
        return _parse_geojson(text)
    return _parse_csv(text)


def _parse_csv(text):
    try: df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    except Exception as e: raise RiskInputError(f"CSV could not be parsed: {e}")
    df.columns = [_norm(c) for c in df.columns]
    if df.columns.duplicated().any(): raise RiskInputError("CSV has duplicate column names after normalisation.")
    return df.to_dict("records")


def _parse_geojson(text):
    try: g = json.loads(text)
    except json.JSONDecodeError as e: raise RiskInputError(f"Invalid JSON: {e}")
    if not isinstance(g, dict) or g.get("type") != "FeatureCollection" or not isinstance(g.get("features"), list):
        raise RiskInputError("GeoJSON must be a FeatureCollection of Point features.")
    rows = []
    for k, f in enumerate(g["features"]):
        geom = (f or {}).get("geometry") or {}
        props = {_norm(a): b for a, b in ((f or {}).get("properties") or {}).items()}
        if geom.get("type") != "Point" or not isinstance(geom.get("coordinates"), list) or len(geom["coordinates"]) < 2:
            props["_geom_error"] = f"feature {k}: geometry must be a Point"
        else:
            props["longitude"], props["latitude"] = geom["coordinates"][0], geom["coordinates"][1]
        rows.append(props)
    return rows


def validate_rows(rows: list[dict], start_row: int = 2) -> tuple[pd.DataFrame, list[dict], list[dict]]:
    """Validate rows. Returns (valid_df, errors, warnings). Row numbers are 1-based
    data-row indices (+ header offset for CSV)."""
    if not rows: raise RiskInputError("No asset rows found.")
    if len(rows) > MAX_ROWS: raise RiskInputError(f"Too many rows (max {MAX_ROWS}).")
    cols = set().union(*[set(r) for r in rows])
    missing = [c for c in REQUIRED if c not in cols]
    if missing: raise RiskInputError(f"Missing required columns: {', '.join(missing)}.")
    errors, warnings, good, seen_ids, seen_loc = [], [], [], {}, {}
    for k, r in enumerate(rows):
        rn = k + start_row; aid = str(r.get("asset_id", "")).strip()
        def err(field, msg): errors.append({"row": rn, "asset_id": aid or None, "field": field, "message": msg})
        def warn(field, msg): warnings.append({"row": rn, "asset_id": aid or None, "field": field, "message": msg})
        if r.get("_geom_error"): err("geometry", r["_geom_error"]); continue
        bad = False
        if not aid: err("asset_id", "missing"); bad = True
        elif aid in seen_ids: err("asset_id", f"duplicate of row {seen_ids[aid]}"); bad = True
        for f in ("asset_name", "asset_type"):
            if not str(r.get(f, "")).strip(): err(f, "missing"); bad = True
        try:
            lat, lon = float(r["latitude"]), float(r["longitude"])
            if not (np.isfinite(lat) and np.isfinite(lon)): raise ValueError
            if not (-90 <= lat <= 90 and -180 <= lon <= 180): err("coordinates", f"out of range ({lat}, {lon})"); bad = True
        except (KeyError, TypeError, ValueError):
            err("coordinates", "latitude/longitude missing or not numeric"); bad = True; lat = lon = np.nan
        try:
            val = float(r["asset_value"])
            if not np.isfinite(val) or val < 0: raise ValueError
        except (KeyError, TypeError, ValueError):
            err("asset_value", "missing, non-numeric or negative"); bad = True; val = np.nan
        if bad: continue
        seen_ids[aid] = rn
        key = (round(lat, 5), round(lon, 5), str(r["asset_name"]).strip().lower())
        if key in seen_loc: warn("asset_id", f"same name and location as row {seen_loc[key]} (possible duplicate)")
        seen_loc[key] = rn
        cur = str(r.get("currency", "") or "").strip().upper()
        if not cur: cur = "INR"; warn("currency", "missing; defaulted to INR")
        vul = str(r.get("vulnerability", "") or "").strip().lower().replace(" ", "_")
        if vul not in VULN_LEVELS:
            if vul: warn("vulnerability", f"unrecognised '{vul}'; defaulted to medium")
            else: warn("vulnerability", "missing; defaulted to medium")
            vul = "medium"
        imp = r.get("operational_importance", "")
        try:
            imp = float(imp)
            if not 1 <= imp <= 5: raise ValueError
        except (TypeError, ValueError):
            if str(imp).strip() != "": warn("operational_importance", "must be 1-5; defaulted to 3")
            imp = 3.0
        def num(f):
            try: return float(r.get(f)) if str(r.get(f, "")).strip() != "" else None
            except (TypeError, ValueError): warn(f, "non-numeric; ignored"); return None
        ins = str(r.get("insured", "")).strip().lower() in ("1", "true", "yes", "y")
        good.append({"asset_id": aid, "asset_name": str(r["asset_name"]).strip(),
                     "asset_type": str(r["asset_type"]).strip().lower().replace(" ", "_"),
                     "latitude": lat, "longitude": lon, "asset_value": val, "currency": cur,
                     "vulnerability": vul, "operational_importance": imp, "insured": ins,
                     "sum_insured": num("sum_insured"), "deductible": num("deductible"),
                     "constraints": str(r.get("constraints", "") or "").strip()})
    df = pd.DataFrame(good, columns=["asset_id", "asset_name", "asset_type", "latitude", "longitude",
                                     "asset_value", "currency", "vulnerability", "operational_importance",
                                     "insured", "sum_insured", "deductible", "constraints"])
    if len(df):
        df["district"] = nearest_district(df.latitude.values, df.longitude.values)
        x0, y0, x1, y1 = GUJARAT_BBOX
        outside = ~((df.longitude.between(x0, x1)) & (df.latitude.between(y0, y1)))
        for aid in df.asset_id[outside]:
            warnings.append({"row": None, "asset_id": aid, "field": "coordinates",
                             "message": "outside the Gujarat demo forecast domain; will not receive exposure estimates"})
    return df, errors, warnings


def ingest(content: bytes, filename: str = "", allow_partial: bool = False):
    rows = parse_upload(content, filename)
    df, errors, warnings = validate_rows(rows)
    if errors and (not allow_partial or df.empty):
        raise RiskInputError(json.dumps({"message": "Upload rejected: validation errors "
                                         "(set allow_partial=true to keep valid rows).", "errors": errors[:50],
                                         "n_errors": len(errors)}))
    return df, errors, warnings


def apply_filters(df, asset_types=None, districts=None, min_value=None, max_value=None, vulnerability=None):
    m = pd.Series(True, index=df.index)
    if asset_types: m &= df.asset_type.isin([a.lower() for a in asset_types])
    if districts: m &= df.district.isin(districts)
    if vulnerability: m &= df.vulnerability.isin([v.lower() for v in vulnerability])
    if min_value is not None: m &= df.asset_value >= min_value
    if max_value is not None: m &= df.asset_value <= max_value
    return df[m].reset_index(drop=True)


def group_assets(df, by="asset_type"):
    if by not in ("asset_type", "district", "vulnerability", "currency"): raise RiskInputError(f"cannot group by '{by}'")
    g = df.groupby(by).agg(n_assets=("asset_id", "count"), total_value=("asset_value", "sum")).reset_index()
    return g.to_dict("records")


def _csv_safe(v):
    s = str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def export_csv(df) -> str:
    out = df.copy()
    for c in out.select_dtypes(include=["object", "string"]).columns: out[c] = out[c].map(_csv_safe)
    return out.to_csv(index=False)
