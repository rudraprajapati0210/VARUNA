# Integration guide

## Agent 1

| Tool | Route |
|---|---|
| get_weather | current |
| get_rainfall_forecast | forecast |
| get_corrected_forecast, compare_forecasts | corrected |
| get_monsoon_regime | regime |
| get_official_alerts | alerts |
| get_historical_weather | historical |
| get_forecast_uncertainty | uncertainty |
| analyze_selected_region | POST region |
| get_weather_layers | layers |

Resolve ambiguous geocodes before querying. Pass the explicit cycle day for replay. Read regime_evidence, analog_count, analog_residual_mm and regime_ablation_delta_mm. Describe training associations, never assert a physical cause. Only IMD supplies official nowcasts. Never summarize an empty or unavailable feed as safe.

## Agent 2

Load the envelope's data object through Cesium.GeoJsonDataSource.load. Historical raw, corrected, delta, observed, lower, upper and regime are 99 WGS84 points per day, longitude first. Delta means regional candidate minus raw. The p_heavy layer is unavailable. Read each feature's time, period, source, lead and value. Use the envelope warnings and unit metadata alongside the legend. Distinguish issued_at from valid_at. Reveal verification after the window ends. Avoid filling a continuous surface from sparse samples.

Live keys rain, pop, temp, wind, humidity, clouds and pressure use a single forecast location. Wind u and v are eastward and northward components when speed and direction exist. Use batch for selected locations. No public key, tile proxy, warning polygons or live national raster is supplied.

## Agent 5

Use [batch examples](API_REFERENCE.md). Store the full response, retrieved_at, forecast_id, window and warnings with the decision. Live forecasts have raw rain and null correction. Replay assets have raw and corrected mm at the returned sample coordinates. Multiple assets can map to one cell. Never treat nominal intervals as calibrated risk bounds. Use audit for live UUIDs. No losses are calculated.

The Python adapter geospatial.disagreement.compare accepts two canonical lists with exact locations, initialization, validity, lead, resolution and period. It returns ranked absolute spreads and both rain values as GeoJSON. Current providers lack verified matching initialization metadata, so it refuses a live comparison. A spread is not a likelihood.

## Gujarat demonstration

1. In live mode query providers, geocode Ahmedabad, current and forecast. Show attribution and the actual fallback flag.
2. Switch the timeline to 2024-08-26. Fetch raw, corrected and delta layers, then query corrected near Ahmedabad. At 23.25°N 72.5°E raw GFS predicted 295.31 mm and the experimental estimate was 39.68 mm. The subsequent satellite estimate was 45.42 mm.
3. Show model/metrics before changing any priorities. A 64.5 mm screen would drop this point under the forest, but it would also miss all 72 heavy test samples. Keep raw forecasts and official notices visible. Use batch to compare the two research scenarios separately.
4. Play historical rows in order. Restart with demo mode on to repeat without network access. The offline current route returns the August 26 historical rainfall snapshot and does not claim current temperature.

