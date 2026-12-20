# Integration

Run from the module root (top-level packages `api`, `engine`, `geospatial`); mount as its own service
(`uvicorn api.main:app --app-dir modules/agent-5-risk`) to avoid name clashes with other agents' `api` packages.

## Agent 3 (forecasts)
Write forecast grids in `contracts/forecast_grid.example.json` format (periods, `models.raw` / `models.corrected` with
`mean_mm` and `sd_mm` shaped [period][lat][lon]) and set `VARUNA_WEATHER_FILE`, or subclass `WeatherAdapter.get_forecast()`
to call Agent 3 and return a `ForecastField`. Set `data_mode: "live"` only for real model output.

## Agent 2 (globe)
`GET /api/v1/risk/layers` lists layers. Exposure points: `POST /exposure` -> `data.geojson`; scenario points: `POST /scenario`
-> `data.geojson`; route segments: `POST /route` -> `data.geojson`. Feature properties: asset_id, asset_category, exposure_status
(`exposed|not_exposed|no_forecast_coverage`), rainfall_threshold_mm, forecast_probability, asset_value (or asset_value_band when
`anonymize: true`), priority_score, data_mode, timestamp (= forecast issue time). Anonymised mode hashes ids, drops names and
exact values, and rounds coordinates to 0.1 deg.

## Agent 4 (design)
Components read `--vt-*` CSS variables (see `frontend/src/tokens.ts`) with built-in fallbacks. Map your tokens to
`--vt-color-text|surface|panel|border|accent|warning|danger`, `--vt-font-body`, `--vt-radius`, `--vt-motion-ms`.

## Frontend
```tsx
import { createRiskClient, useRiskDashboard, RiskDashboard } from "modules/agent-5-risk/frontend/src";
const client = createRiskClient({ baseUrl: "http://localhost:8005/api/v1/risk" });
const { input, loading, error } = useRiskDashboard(client, { portfolio_id: "demo-gujarat-cotton", crews: 1 });
return <RiskDashboard input={input} loading={loading} error={error} />;
```
Hooks: `useRiskDashboard`, `useRiskQuery` (any call, abortable), `usePrefersReducedMotion`. Components: `Odometer` (number
odometer), `DragLift` (drag-lift sheet), `DepthCarousel`, `ProgressButton` (step-through demo flow), `SkeletonHandoff`.

## Chatbot (tool definitions)
Expose these as tools; always relay `warnings` and the exposure-not-loss caveat, and say when `data_mode` is `demo`.
| Tool | Endpoint | Use when the user asks |
|---|---|---|
| `risk_exposure` | POST /exposure | which assets are exposed to >= X mm |
| `risk_prioritize` | POST /prioritize | what to inspect first with N crews |
| `risk_scenario` | POST /scenario | "what if rainfall is 30% higher" (answer as hypothetical) |
| `risk_insurance` | POST /insurance | parametric trigger demo (never imply a payout from a forecast) |
| `risk_stress_test` | POST /stress-test | portfolio concentration under scenarios |
| `risk_route` | POST /route | rainfall along a route (never say "safe") |
Example: "What if rain is 30% higher?" -> `risk_scenario {"rainfall_change_pct": 30}`; summarise `differences`, state it is a hypothetical scaling.
