# Agent 3 handoff · 18 December 2026

The local module is runnable. Operational correction remains disabled. See [installation and commands](README.md), [source licenses and archive limits](DATA_SOURCES.md), [API](API_REFERENCE.md), [team integration](INTEGRATION.md) and [model card](MODEL_CARD.md).

## Install and start

```powershell
uv venv --python 3.13
uv pip install -r requirements.lock
$env:WEATHER_DEMO_MODE="true"
.venv/Scripts/python -m uvicorn api.main:app --port 8003
```

No required credentials for demo or fallback. Set WEATHER_DEMO_MODE to false and inject OPENWEATHER_API_KEY in the backend environment for primary access. See .env.example for timeout, retries, TTL and paths. Never put the key in frontend code. Requested Python and server-side HTTPS appid exceptions are scoped to this module.

## Verified capabilities

| Surface | Evidence |
|---|---|
| Standard OpenWeather current, 5-day/3-hour, direct/reverse | Implemented with runtime probes. No account key supplied. Current and forecast tested with mocks. Geocoding account access unknown |
| Open-Meteo | Live current, hourly forecast and Ahmedabad search succeeded |
| Official warnings | Live IMD RSS parsed. District JSON required IP approval. Severity absent |
| API and offline | All 15 requested endpoints plus audit. Uvicorn loopback smoke ran with demo on and off. Offline checks blocked DNS and external sockets |
| Data | 68 GFS fields and 68 PERSIANN NetCDF files paired into 6,732 rows. CSV and Parquet regenerated |
| Science | Random forests, bias and raw baseline on 1,683 held-out points. Test MAE 12.90 raw, 12.93 bias, 10.06 global, 10.86 regional mm. Regional heavy detection 0/72 and interval coverage 33.21% |
| Verification | 33 pytest tests passed. One Starlette TestClient HTTPX deprecation warning. Ruff passed. OpenAPI export matched runtime. Assay code checks passed for provider, science and API groups |

## Integration decisions and remaining gaps

- Agent 1 gets evidence and limitations together. Agent 2 gets GeoJSON point features with source, times, legend and units. Agent 5 gets ordered batch responses and archived live forecast IDs. See [worked examples](INTEGRATION.md).

- Per-operation provider fallback preserves missing fields. A fresh SQLite cache is preferred before network calls. Expired results are excluded. SQLite archives are append-only by application convention. Collection is optional. Matching local sensors creates inspection records only.

- This is a single-process local prototype. No shared quota ledger, authentication, guaranteed cancellation on disconnect, background refresh or multi-worker coordination. Protect station ingestion and audit access before external use. Do not expose the service directly to the internet.

- Remaining work includes account-specific probes, map licensing, official district geometries, longer gauge-verified seasons, circulation-based labels, independently validated probabilities and OpenWeather-specific hindcasts. The geographic pilot and retrospective models provide no live heavy-rain assurance. Cross-provider spread is adapter-only. Other agents' applications were unavailable for end-to-end testing.

