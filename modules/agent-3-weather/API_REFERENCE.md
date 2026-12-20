# Weather API v1

Base path `/api/v1/weather`. [OpenAPI](contracts/openapi.json) · [Envelope schema](contracts/envelope.schema.json) · [Comparison response](contracts/comparison.json) · [Error response](contracts/error.json).

Every JSON result carries schema_version, status, data_mode, source, issued_at, valid_at, units, data and warnings. Check status even on HTTP 200. Unknown values are null. Times are UTC, durations hours, precipitation mm, pressure hPa, temperature Celsius, wind m/s, direction degrees from north, cloud and humidity percent. Precipitation probability is a fraction. Coordinates default to Ahmedabad. Query lat and lon together.

| GET suffix | Parameters and meaning |
|---|---|
| current | lat, lon. data.rows contains provider current conditions or an explicitly historical demo row |
| forecast | lat, lon. data.rows and complete UTC daily totals. Optional day selects GFS replay |
| historical | lat, lon, start, end inclusive cycle dates from 2024-08-15 to 2024-08-31 |
| corrected, regime, uncertainty | lat, lon, optional day. Shared evidence record. Without a day in live mode returns unavailable and raw rows |
| layers | key, day or lat, lon and hour_index. The index counts provider steps, including three-hour steps |
| alerts | optional exact district name. National IMD feed by default |
| geocode | q returns candidates, omitted q uses coordinates. Local fallback ranks three cities only |
| providers | usage and capabilities. probe=true attempts four standard OpenWeather calls if configured |
| health | service readiness and offline flag |
| model/metrics | training counts, validation, test, group scores and coverage |
| audit/{forecast_id} | archived live forecast UUID. Historical compound IDs are reproduced by date and grid point |

POST batch and region take the same JSON object with points and optional day. Both preserve asset order in data.assets. Up to 20 points and 32 KiB per body. The summary is a first-window sample mean over distinct requests only when source and interval agree. Missing assets are null. This is not a polygon integral.

POST stations/observations accepts station_id, lat, lon, observed_at with UTC offset and optional temp, humidity, pressure, rain, period_h, wind and direction. Rain requires a period. Duplicate station and instant returns 409. Uncalibrated data stays separate.

```powershell
$base="http://127.0.0.1:8003/api/v1/weather"
Invoke-RestMethod "$base/current?lat=23.02&lon=72.57"
Invoke-RestMethod "$base/corrected?day=2024-08-26"
Invoke-RestMethod "$base/layers?key=delta&day=2024-08-26"
Invoke-RestMethod "$base/providers?probe=true"
Invoke-RestMethod -Method Post "$base/batch" -ContentType application/json -Body '{"day":"2024-08-26","points":[{"lat":23,"lon":72},{"lat":21.2,"lon":72.9}]}'
```

HTTP errors include 404 missing audit ID, 409 duplicate, 413 body limit, 422 validation, 429 local limit and 503 missing provider or coverage. Upstream details are suppressed. Never convert unavailable to zero. Forecast timestamps mark accumulation ends. Missing OpenWeather rain is retained as unknown. Open-Meteo rain sums rain and showers only when both exist. Pressure and precipitation definitions may differ by provider. A cached response retains its mode and exposes cached and retrieved_at inside data.

