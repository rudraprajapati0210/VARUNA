## Ideal State
L3. A single globe lets you explore archived Gujarat forecasts from orbit to individual samples.
L2. The standalone and integrated Earth share one renderer.
- Replay works offline.
- Layers carry provenance.
- Selection exports GeoJSON.
- Commands reject invalid inputs.
L1. Replace the active renderer with Cesium and verify the map, replay and command bridge.
## Vision
A forecast comparison and its observed context stay on the same map.
## Test Strategy
| ID | Probe |
|---|---|
| E1 | Bun geometry and command tests |
| E2 | Next build and offline asset requests |
| E3 | Browser verification |
| E4 | Worldwide imagery and point forecasts | Global NASA asset, multi-continent city search and selected-point weather probes |
| E5 | Closer views use detailed georeferenced imagery | Detail activation test, tile requests at multiple zoom levels and offline basemap availability |
| E6 | Mouse wheel and touch pinch operate the globe camera | Explicit Cesium zoom configuration and build check |
| E7 | Chat drives labeled illustrative weather scenes | Validate coordinates and effects, stream Florida cyclone command and build viewer |
| E8 | Weather exists at world positions and altitudes | Seeded storm geometry tests, Cesium primitive tests and production compilation |
| E9 | A public checkout can render a fallback map without the local legacy file | Production route and redirect probes |

