# HANDOFF - Agent 5 risk module

## Status
Working backend + tests + offline demo + typed React components. Verified in this build: `pytest` 27 passed;
`tsc --noEmit` clean for `frontend/`; `python demo.py` runs the 8-step story offline; OpenAPI exported to `contracts/openapi.json`.
**Not verified:** the React components were type-checked but not rendered in a browser or unit-tested; no load or security testing.

## Calculation methodology
See METHODOLOGY.md. Exposure = forecast meets criterion (bilinear-interpolated mean/sd, normal-approximation probability);
exposed value is not loss; priority = transparent weighted sum; scenarios scale forecast mean and sd.

## API contracts
Base `/api/v1/risk`, envelope `{schema_version, status, data_mode, source, issued_at, valid_at, units, data, warnings}`
(errors: `status:"error"`, HTTP 422/404, details in `data`). Strict schemas (unknown fields rejected): `api/schemas.py`,
published in `contracts/openapi.json`; examples in `contracts/examples/*.json`.
Required: POST/GET `/portfolios`, POST `/exposure`, `/prioritize`, `/scenario`, `/insurance`, `/stress-test`, `/route`, GET `/layers`, `/health`.
Additions: GET `/portfolios/{id}` (filters, `group_by`, `export=csv`), POST `/report` (`format: csv|html`).
Upload: multipart `file` (CSV or GeoJSON Points), `name`, optional `allow_partial`, or `fixture` (`demo-gujarat-cotton`, `demo-fictional-bank`).

## Dataset requirements
Portfolio columns: required `asset_id, asset_name, asset_type, latitude, longitude, asset_value`; optional `currency`
(default INR), `vulnerability` (low|medium|high|very_high, default medium), `operational_importance` (1-5, default 3; our extension),
`insured, sum_insured, deductible, constraints`. Limits: 5 MB, 5000 rows, UTF-8 text. Structural problems or any bad row reject the
upload unless `allow_partial=true`. Forecast grid: `contracts/forecast_grid.example.json`. Fixtures are fictional; no real financial data.
Licensing: no external datasets bundled; district points are public geographic facts, not official boundaries.

## Setup commands
`pip install -r requirements.txt` - `python demo.py` - `pytest -q` - `uvicorn api.main:app --port 8005` -
`python contracts/export_contracts.py` - `cd frontend && npm install && npm run typecheck`.

## Dependencies
Python 3.12; FastAPI, uvicorn, pydantic, pandas, numpy, shapely, pyproj, python-multipart, pytest, httpx (all open source).
GeoPandas is listed as optional and is not imported by the engine. Frontend: React >= 18, TypeScript.

## Frontend exports
`RiskDashboard, Odometer, DragLift, DepthCarousel, ProgressButton, SkeletonHandoff, createRiskClient, useRiskDashboard, useRiskQuery,
usePrefersReducedMotion, tokenStyle, TOKEN_MAP` and all types (`frontend/src/index.ts`).

## Test results
27 passed: portfolio upload (CSV, GeoJSON), rejection of empty/binary/malformed/missing-column/bad-row files, partial upload,
reproducible exposure, valid GeoJSON, anonymisation, explainable priorities, weight sensitivity, scenario recalculation and labelling,
insurance (forecast never pays; observation-driven payout; cap), stress ordering, route, reports, filters/export, strict schemas, FX guard,
CSV-injection guard, interpolation and probability unit tests.

## Known limitations
- Default forecast is synthetic. In it, raw vs corrected changes exposure counts (8 vs 11 assets) and some ranks, but the **top cotton-yard
  pick is identical** (CTN-001) with 1 crew. The demo does not force a different top pick.
- Districts are nearest-reference-point approximations, not boundaries. No terrain/DEM input (spec's optional item not implemented).
- Normal-approximation probabilities; coarse ~28 km grid; no flood depth/hydrology; no credit-loss or regulatory modelling.
- Priority weights are uncalibrated defaults. Insurance sandbox has no pricing, basis risk or real observation feed.
- No authentication or rate limiting; SQLite stores uploads unencrypted; CORS defaults to localhost:5173.
- Report CSV begins with `#` comment lines (strip them for strict CSV parsers).
- Package names `api/engine/geospatial` are generic; run as a separate service to avoid collisions.

## Integration instructions
See INTEGRATION.md (Agent 3 forecast file/adapter, Agent 2 layers, Agent 4 tokens, chatbot tool table).
