# VARUNA Digital Earth

CesiumJS opens from orbit with a locally served 4096 × 2048 NASA Blue Marble composite, showing shaded land relief and ocean bathymetry. Natural Earth imagery is the fallback. The active VARUNA shell embeds this viewer. The standalone route at /earth-view requires only the Next.js server for imagery, offline replay and map controls. Countries are searchable offline, worldwide city search uses Open-Meteo and GeoNames, and selecting a city or a point queries the weather service with its coordinates. The previous Three.js implementation is accessible at /earth.

Basemap credit goes to NASA EOSDIS GIBS and the Blue Marble team. The image is a historical mosaic, separate from weather layers. [NASA imagery guidance](https://www.nasa.gov/nasa-brand-center/images-and-media/) · [GIBS service documentation](https://earthdata.nasa.gov/eosdis/science-system-description/eosdis-components/gibs)

The bundled image was downloaded from GIBS WMS layer `BlueMarble_ShadedRelief_Bathymetry` with EPSG:4326 and bounds −180, −90, 180, 90. The global city lookup requires internet access. The basemap and country presets remain local.

As the camera approaches Earth, the viewer adds EOxCloudless Sentinel-2 2024 imagery up to tile zoom 15. The original NASA layer remains underneath for missing tiles or offline use. Toggle **Satellite detail** in **View**. The mosaic is intended for satellite-scale detail, with no street-level or 3D building data. The online layer is for noncommercial use and its required attribution is shown on the map. [EOxCloudless terms](https://cloudless.eox.at/license-non-commercial)

Scroll over the globe to zoom in or out, drag to orbit, and pinch to zoom on touchscreens. Scrolling over a panel controls the panel. Google Photorealistic 3D Tiles is an optional future renderer source, requiring a Maps Platform project with billing and a restricted Map Tiles API key. [Google setup](https://developers.google.com/maps/documentation/tile/3d-tiles)

From the VARUNA root run PowerShell `./scripts/install.ps1` followed by `./scripts/start.ps1`. Open [Earth](http://127.0.0.1:3000/earth-view). Orbit, pick locations, switch to Gujarat or use **Replay demo**. Pick Raw, Corrected, Difference or Swipe to inspect the August 2024 archive. Play, scrub and change playback speed. To use live layers, run Agent 3 and select Today.

Run `bun test modules/agent-2-earth/tests` from the root. Type checking and a production build run in modules/agent-4-ui.

Offline replay uses NOAA GFS forecasts and PERSIANN-CDR satellite estimates as processed in [Agent 3](../agent-3-weather/MODEL_CARD.md). Colored marks represent sampled points. Swipe uses two imagery overlays on one camera. A difference is corrected minus raw at paired points. The research correction missed all 72 heavy test samples.

