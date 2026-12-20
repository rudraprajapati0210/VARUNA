# VARUNA Agent 5 - Climate impact, exposure and scenario engine

Standalone FastAPI module: asset portfolios, rainfall exposure, transparent prioritisation, hypothetical
what-if scenarios, a parametric-insurance sandbox, climate stress testing, route exposure, GeoJSON for the
globe, CSV/HTML reports, and React/TypeScript dashboard components.

**Everything runs offline.** Without a real forecast it uses a clearly labelled synthetic forecast
(`data_mode: "demo"`) and fictional Gujarat portfolios. No paid APIs, no network calls.

> **Exposure is not loss.** Exposed asset value is the total value of assets where the forecast meets a rainfall
> criterion. It is not expected, estimated or realised financial loss. Scenarios are hypothetical scalar
> perturbations, not atmospheric simulations. The insurance sandbox is a demonstration, not a contract or
> underwriting system. No regulatory compliance is claimed.

## Quick start
```bash
cd modules/agent-5-risk
pip install -r requirements.txt
python demo.py                      # 8-step cotton-trader story in the terminal + demo_report.html/.csv
pytest -q                           # 27 tests
uvicorn api.main:app --port 8005    # docs at http://localhost:8005/docs
curl -s localhost:8005/api/v1/risk/health
```
Use a real forecast by setting `VARUNA_WEATHER_FILE=/path/forecast_grid.json`
(format: `contracts/forecast_grid.example.json`). Other env: `VARUNA_RISK_DB` (SQLite path), `VARUNA_CORS`.

## Layout
`api/` FastAPI app + strict schemas - `engine/` calculations, SQLite, reports - `geospatial/` interpolation, districts,
GeoJSON - `frontend/` TS components - `contracts/` OpenAPI + examples - `fixtures/` fictional data - `tests/`.
See METHODOLOGY.md, INTEGRATION.md, HANDOFF.md.
