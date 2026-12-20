"""VARUNA Agent 5 - risk API. Run:  uvicorn api.main:app --app-dir modules/agent-5-risk"""
from __future__ import annotations
import json, os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException
from api import schemas as S
from engine import db, insurance, output, pipeline, portfolio, route, scenario, stress
from engine.common import DISCLAIMER, SCHEMA_VERSION, UNITS, RiskInputError, clean
from engine.pipeline import AnalysisParams
from engine.weather import get_adapter

ROOT = Path(__file__).resolve().parent.parent
DEMO_ID, BANK_ID = "demo-gujarat-cotton", "demo-fictional-bank"
FIXTURES = {DEMO_ID: ("Fictional Gujarat cotton trader (DEMO)", ROOT / "fixtures/gujarat_cotton_portfolio.csv"),
            BANK_ID: ("Fictional Gujarat bank collateral book (DEMO)", ROOT / "fixtures/fictional_bank_portfolio.csv")}
P = "/api/v1/risk"
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(_):
    ensure_demo(); yield


app = FastAPI(lifespan=lifespan, title="VARUNA Risk Intelligence API", version="1.0.0",
              description="Exposure, prioritisation, hypothetical scenarios, insurance sandbox. " + DISCLAIMER)
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get("VARUNA_CORS", "http://localhost:5173").split(","),
                   allow_methods=["GET", "POST"], allow_headers=["*"])


def envelope(data, fc=None, warnings=None, status="ok", sources=None):
    iso = fc.issued_at if fc else None
    valid = None
    if fc:
        t0 = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        valid = f"{iso}/{(t0 + timedelta(hours=fc.period_end_hours[-1])).strftime('%Y-%m-%dT%H:%M:%SZ')}"
    return clean({"schema_version": SCHEMA_VERSION, "status": status, "data_mode": fc.data_mode if fc else "demo",
                  "source": sources if sources is not None else (fc.sources if fc else []), "issued_at": iso, "valid_at": valid,
                  "units": UNITS, "data": data, "warnings": warnings or []})


def ensure_demo():
    have = {p["portfolio_id"] for p in db.list_all()}
    for pid, (name, path) in FIXTURES.items():
        if pid not in have:
            df, _, _ = portfolio.ingest(path.read_bytes(), path.name); db.save(name, df, "demo", pid)


def _assets(pid):
    ensure_demo()
    try: return db.load(pid)
    except KeyError: raise HTTPException(404, f"portfolio '{pid}' not found")


def _params(r, **kw) -> AnalysisParams:
    return AnalysisParams(threshold_mm=r.threshold_mm, prob_cutoff=r.prob_cutoff, model=r.model,
                          reporting_currency=r.reporting_currency, fx_rates=r.fx_rates, **kw)


def _wm(fc, extra=()):
    w = list(extra)
    if fc.data_mode == "demo": w.append("DEMO DATA: forecasts are synthetic and portfolios fictional unless noted.")
    return w + [DISCLAIMER]


@app.exception_handler(RiskInputError)
async def _risk_err(_, e):
    try: msg = json.loads(str(e))
    except Exception: msg = {"message": str(e)}
    return JSONResponse(envelope(msg, status="error", warnings=["input rejected"]), status_code=422)

@app.exception_handler(RequestValidationError)
async def _val_err(_, e):
    return JSONResponse(envelope({"message": "request schema validation failed", "errors": json.loads(json.dumps(e.errors(), default=str))},
                                 status="error"), status_code=422)

@app.exception_handler(StarletteHTTPException)
async def _http_err(_, e):
    return JSONResponse(envelope({"message": e.detail}, status="error"), status_code=e.status_code)


@app.post(f"{P}/portfolios", status_code=201)
async def upload_portfolio(name: str = Form("Uploaded portfolio"), file: Optional[UploadFile] = File(None),
                           fixture: Optional[str] = Form(None), allow_partial: bool = Form(False)):
    if fixture:
        if fixture not in FIXTURES: raise RiskInputError(f"unknown fixture '{fixture}'")
        ensure_demo(); df = db.load(fixture); errs, warns, mode = [], [], "demo"
        if file is None: pass
    else:
        if file is None: raise RiskInputError("provide a CSV/GeoJSON file or a fixture id")
        content = await file.read(portfolio.MAX_BYTES + 1)
        df, errs, warns = portfolio.ingest(content, file.filename or "", allow_partial); mode = "user"
    if len(name) > 120: raise RiskInputError("name too long")
    pid = db.save(name, df, mode)
    fc = get_adapter().get_forecast()
    return envelope({"portfolio_id": pid, "name": name, "n_assets": len(df), "n_rejected_rows": len(errs),
                     "row_errors": errs[:50], "row_warnings": warns[:100],
                     "total_value_by_currency": df.groupby("currency").asset_value.sum().to_dict(),
                     "groups_by_type": portfolio.group_assets(df)}, fc, [w["message"] for w in warns[:5]] + ["Uploaded data is stored locally in SQLite."])


@app.get(f"{P}/portfolios")
def list_portfolios():
    ensure_demo(); return envelope({"portfolios": db.list_all()}, get_adapter().get_forecast())


@app.get(f"{P}/portfolios/{{portfolio_id}}")
def get_portfolio(portfolio_id: str, asset_type: list[str] = Query([]), district: list[str] = Query([]),
                  min_value: Optional[float] = None, max_value: Optional[float] = None, group_by: Optional[str] = None,
                  export: Optional[str] = None):
    df = portfolio.apply_filters(_assets(portfolio_id), asset_type, district, min_value, max_value)
    if export == "csv":
        return Response(portfolio.export_csv(df), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{portfolio_id}.csv"'})
    d = {"n_assets": len(df), "assets": df.to_dict("records")}
    if group_by: d["groups"] = portfolio.group_assets(df, group_by)
    return envelope(d, get_adapter().get_forecast())


@app.post(f"{P}/exposure")
def exposure(req: S.ExposureRequest):
    fc = get_adapter().get_forecast(); a = _assets(req.portfolio_id); p = _params(req)
    res = pipeline.analyze(a, fc, p); data = {"selected": res["summary"], "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "disclaimer": DISCLAIMER, "resolution_note": f"Forecast grid ~{fc.resolution_deg} deg (~{fc.resolution_deg*111:.0f} km); bilinear interpolation of mean and spread to asset points; sub-grid variability not resolved."}
    if req.compare_raw_corrected:
        other = AnalysisParams(**{**p.__dict__, "model": "raw" if p.model == "corrected" else "corrected"})
        o = pipeline.analyze(a, fc, other, with_priority=False)["summary"]
        raw, cor = (o, res["summary"]) if p.model == "corrected" else (res["summary"], o)
        data["raw_vs_corrected"] = {"raw": raw, "corrected": cor, "delta_exposed_value": cor["exposed_value"] - raw["exposed_value"],
                                    "delta_n_exposed": cor["n_exposed"] - raw["n_exposed"]}
    if req.include_geojson: data["geojson"] = output.exposure_geojson(res["frame"], res["priority"], p, fc, req.anonymize)
    return envelope(data, fc, _wm(fc))


@app.post(f"{P}/prioritize")
def prioritize(req: S.PrioritizeRequest):
    fc = get_adapter().get_forecast(); a = _assets(req.portfolio_id)
    p = _params(req, crews=req.crews, weights=req.weights.model_dump())
    res = pipeline.analyze(a, fc, p); data = {"model": p.model, "crews": p.crews, "ranking": res["priority"],
        "method": "weighted additive score 0-100 over exposed assets; see METHODOLOGY.md",
        "caveat": "Decision support only. Recommendations do not guarantee protection or avoided loss."}
    if req.compare_raw_corrected:
        r = {m: pipeline.analyze(a, fc, AnalysisParams(**{**p.__dict__, "model": m}))["priority"] for m in ("raw", "corrected")}
        data["raw_vs_corrected"] = pipeline.compare_priority(r["raw"], r["corrected"], p.crews)
    return envelope(data, fc, _wm(fc))


@app.post(f"{P}/scenario")
def run_scenario(req: S.ScenarioRequest):
    fc = get_adapter().get_forecast(); a = _assets(req.portfolio_id)
    p = _params(req, crews=req.crews, weights=req.weights.model_dump())
    r = scenario.run_scenario(a, fc, p, rainfall_change_pct=req.rainfall_change_pct, threshold_mm=req.scenario_threshold_mm,
        vulnerability_overrides=req.vulnerability_overrides, additional_assets=[x.model_dump() for x in req.additional_assets] or None,
        crews=req.scenario_crews, model=req.scenario_model, name=req.name)
    sf = r.pop("_frame_scenario"); sp = AnalysisParams(**{**p.__dict__, "rain_scale": r["assumptions"]["effective_rain_scale"],
        "threshold_mm": r["assumptions"]["threshold_mm"], "model": r["assumptions"]["model"]})
    r["geojson"] = output.exposure_geojson(sf, r["priority_scenario"], sp, fc, req.anonymize, hypothetical=True)
    return envelope(r, fc, ["HYPOTHETICAL SCENARIO - " + "not a physically simulated atmospheric event; no flood depths computed."] + _wm(fc))


@app.post(f"{P}/insurance")
def insurance_sandbox(req: S.InsuranceRequest):
    fc = get_adapter().get_forecast(); a = _assets(req.portfolio_id) if req.portfolio_id else None
    c = req.contract.model_dump(); c["region"] = {k: v for k, v in c["region"].items() if v not in (None, [])}
    r = insurance.evaluate(c, fc, req.model, a, [o.model_dump() for o in req.observations], req.period_correlation)
    return envelope(r, fc, [insurance.BANNER] + _wm(fc))


@app.post(f"{P}/stress-test")
def stress_test(req: S.StressRequest):
    fc = get_adapter().get_forecast(); a = _assets(req.portfolio_id)
    r = stress.run(a, fc, _params(req), req.scale_pcts, req.thresholds)
    return envelope(r, fc, ["HYPOTHETICAL scenarios. Not a regulatory stress test; no credit-loss model.", ] + _wm(fc))


@app.post(f"{P}/route")
def route_exposure(req: S.RouteRequest):
    fc = get_adapter().get_forecast()
    r = route.analyze_route(req.route, fc, req.model, req.threshold_mm, req.prob_cutoff, req.spacing_km,
                            req.duration_hours, req.departure_hours, req.rain_scale)
    feats = [{"type": "Feature", "geometry": s["geometry"], "properties": {
        "departure_hours": o["departure_hours"], "max_probability": s["max_probability"], "forecast_period": s["forecast_period"],
        "data_mode": fc.data_mode, "timestamp": fc.issued_at}} for o in r["options"] for s in o["segments"]]
    r["geojson"] = {"type": "FeatureCollection", "features": feats}
    return envelope(r, fc, ["Low rainfall probability does not mean a route is safe."] + _wm(fc))


@app.post(f"{P}/report")
def report(req: S.ReportRequest):
    fc = get_adapter().get_forecast(); a = _assets(req.portfolio_id); p = _params(req, crews=req.crews)
    sc = scenario.run_scenario(a, fc, p, rainfall_change_pct=req.rainfall_change_pct) if req.rainfall_change_pct is not None else None
    rep = output.build_report(a, fc, p, db.meta(req.portfolio_id)["name"], sc)
    if req.format == "csv":
        return Response(output.report_csv(rep), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="varuna_exposure_report.csv"'})
    return Response(output.report_html(rep), media_type="text/html")


LAYERS = [
    {"id": "risk.exposure", "title": "Asset rainfall exposure", "geometry": "Point", "method": "POST", "endpoint": f"{P}/exposure", "response_path": "data.geojson", "supports_anonymize": True},
    {"id": "risk.scenario", "title": "Hypothetical scenario exposure", "geometry": "Point", "method": "POST", "endpoint": f"{P}/scenario", "response_path": "data.geojson", "supports_anonymize": True},
    {"id": "risk.route", "title": "Route rainfall exposure segments", "geometry": "LineString", "method": "POST", "endpoint": f"{P}/route", "response_path": "data.geojson", "supports_anonymize": False}]

@app.get(f"{P}/layers")
def layers(): return envelope({"layers": LAYERS}, get_adapter().get_forecast())


@app.get(f"{P}/health")
def health():
    fc = get_adapter().get_forecast(); ensure_demo()
    return envelope({"service": "varuna-risk", "version": app.version, "weather_adapter": type(get_adapter()).__name__,
                     "n_portfolios": len(db.list_all()), "regulatory_status": "none claimed"}, fc)
