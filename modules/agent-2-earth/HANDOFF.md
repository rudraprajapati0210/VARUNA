# VARUNA Earth: handoff (Agent 2)

## Cesium revision

The active renderer is CesiumJS 1.148.1. [Setup](README.md) · [Integration](INTEGRATION.md) · [Command schema](contracts/globe.command.schema.json). The shell and the standalone /earth-view route use DigitalEarth. The original implementation below remains accessible at /earth.

The viewer includes orbital controls, local Natural Earth imagery, country search, Gujarat presets, raw/corrected comparison, a swipe divider, signed differences, wind vectors, replay and GeoJSON selection. The demo can load Agent 5’s explicitly synthetic portfolio and +30% scenario when its API is running. No Cesium ion token is required.

Build and four protocol/geometry tests passed. The production server served the basemap metadata and a 12 KB tile in about 23 and 10 ms respectively. It served 99 replay samples in about 30 ms, measured on loopback in a single run. These timings cover delivery. Interceptor was missing, so WebGL rendering, frame time and mobile visuals remain unverified.

District boundaries, official warning geometries and validated heavy-rainfall probabilities are unavailable. Live forecast overlays use available point samples. The standalone replay archive supplies rainfall data only. Wind arrows use provider u/v vectors when present and do not imply a continuous gridded field. The research correction is unsuitable for operational heavy-rain decisions.

## Original Three.js delivery

Files: `varuna-earth.html` (standalone, engine and assets embedded), `earth-contract.json` (machine-readable contract), this file.
Protocol version: **1.0**. Full schemas are in `earth-contract.json`.

## Open it
- **Standalone:** open `varuna-earth.html` in a WebGL-capable browser. It starts on India with auto-spin off.
- **Wait for readiness:** `await VARUNA_EARTH.ready` (resolves with capabilities), or listen for the `varuna:ready` event on `document`. It rejects and fires `varuna:error` if start-up fails.

## Embed in an iframe
```html
<iframe id="earth" src="varuna-earth.html?trusted_origin=https://app.example.com"></iframe>
```
- Trusted origins can also be set through `window.VARUNA_CONFIG.trustedOrigins` or `VARUNA_EARTH.configure(...)`. Exact origins only; `*` and paths are rejected.
- With no trusted origins configured, inbound messages are ignored and nothing is posted to the parent.
- Messages are accepted only from `window.parent` at a trusted origin. Replies and events go only to trusted origins.

## Send commands
```js
const earth = document.getElementById('earth');
window.addEventListener('message', e => {
  if (e.origin !== EARTH_ORIGIN || e.source !== earth.contentWindow) return;
  const m = e.data;
  if (m.type === 'globe.ready') {
    earth.contentWindow.postMessage({
      version: '1.0', type: 'globe.command', request_id: 'r1',
      action: 'fly_to', payload: { latitude: 23.0225, longitude: 72.5714, zoom: 0.14 }
    }, EARTH_ORIGIN);
  }
  if (m.type === 'globe.response')  console.log(m.request_id, m.ok, m.status, m.result || m.error);
  if (m.type === 'globe.selection') console.log(m.label, m.geometry);
});
```
Direct (same window): `const res = await VARUNA_EARTH.dispatch(command)`. The response always includes the original `request_id`. If the iframe may already be ready, send `globe.ping` and wait for `globe.pong`.

Actions: `fly_to`, `select_country`, `set_layer`, `set_time`, `highlight_region`, `add_markers`, `clear_markers`, `reset_view`, `play_timeline`, `pause_timeline`, `compare_views`.
Invalid input returns `ok:false` with a code such as `invalid_payload`. Nothing from the chatbot is ever evaluated as code.

## Receive selections
```js
document.addEventListener('varuna:selection', e => console.log(e.detail));
```
Detail has `label`, `geometry` (GeoJSON, `[lon, lat]`), `properties.kind` (`country`, `point`, `marker`, `none`) and `properties.source`. Country geometry comes from the app's simplified polygons. There are no district or state boundaries, and none are invented. Clearing the selection emits `kind: "none"` with null geometry.

## Supply weather data (Agent 3)
```js
VARUNA_EARTH.setWeatherData({ layers: { rainfall: {
  source: 'Agent 3 / OpenWeather', timestamp: '2026-12-18T06:00:00Z', units: 'mm/h',
  grid: { bounds: { west: 68, south: 20, east: 74, north: 25 }, rows: 2, cols: 2, values: [0, 1.2, 3.4, null] }
}}});
VARUNA_EARTH.setLayer('rainfall', { visible: true, opacity: 0.7 });
```
- `source`, `timestamp` and, for grids, `units` are required, because weather shown without them would be misleading.
- Layers with no data stay marked **unavailable** in the panel, and `set_layer` on them returns `status: "unavailable"`.
- The animated cloud layer is decorative and is labelled that way; it is never treated as weather data.
- `compareForecasts(raw, corrected, {mode})` shows raw, corrected or difference (corrected minus raw). Difference is computed only when bounds, grid size, units and timestamps all match; otherwise the reasons are returned.

## Register extra layers or handlers
```js
VARUNA_EARTH.registerLayer('my_layer', { label: 'My layer', draw(ctx, h) { /* paint on the lat/lon canvas via h.project(lon, lat) */ } });
VARUNA_EARTH.registerCommandHandler('highlight_region', (payload, { builtin }) => /* custom regions */ builtin(payload));
```

## Implemented vs extension hooks
- **Implemented:** the full method list, all command actions, selection events, markers, the postMessage channel, grid and GeoJSON overlays with legend/opacity/visibility/units/source/timestamp, and forecast comparison.
- **Extension hooks:** non-country regions for `highlight_region`, custom layers (`registerLayer`), and command overrides (`registerCommandHandler`). `monsoon_regime`, `official_warnings`, `asset_exposure` and `scenario` accept GeoJSON or grids but have no built-in data source.

## Known limitations
- Weather is one snapshot per layer, with no frames. `set_time` and the timeline only move the Sun, Moon and day/night.
- Grids must be latitude/longitude. Polygons that cross the antimeridian are unsupported.
- Wind is shown as speed shading only, with no particles. Swipe comparison is not built.
- ISO2 country lookup is best effort; ISO3 and English names are exact.

## Tests actually performed
- Static syntax check (`node --check`) of the bridge script: passed.
- Build script: all 14 edit anchors matched exactly once in the original file.
- Headless Chromium with software WebGL: the page loaded, `VARUNA_EARTH.ready` resolved, no console errors or warnings were captured, and `getState()` reported camera `{latitude: 22.5, longitude: 79, zoom: 0.85}`.

## Not tested (please run manually)
- Visual confirmation that the globe renders (reading the WebGL canvas crashed the headless browser, so there is no screenshot).
- Drag/zoom, the India and Ahmedabad buttons, country click selection, and the "More" menu.
- Selection event contents, invalid-command rejection, and markers.
- Weather overlay painting, legend and panel layout, and forecast comparison.
- postMessage origin checks in a real iframe, and mobile layout.
