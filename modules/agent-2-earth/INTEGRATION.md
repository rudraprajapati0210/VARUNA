# Integrating DigitalEarth

The primary component is the default export from components/DigitalEarth.tsx. The host app includes components/earth-runtime.ts for React and Cesium dependencies, /cesium for asset serving and /earth-replay/{day} for the local archive. The component imports earth.css at the route level.

Embed /earth-view?trusted_origin={same-origin} or mount the component. One viewer is created per mounted Earth. The public browser API is window.VARUNA_EARTH. It exposes dispatch, getState, setWeatherData and setLayer. The standalone app uses the same dispatcher. The iframe validates both parent identity and exact origin. It publishes globe.ready, globe.pong, globe.response and globe.selection. Use request_id to associate responses. Command arguments are validated through commands/protocol.ts and follow the shared [chat schema](../agent-1-chat/contracts/globe.command.schema.json).

Weather inputs attach metadata and a GeoJSON point collection. Point properties accept value and optional eastward u and northward v in m/s. Layer controls expose active visibility and opacity. Draw exports point, route and closed polygon geometry. Country selection publishes original simplified country geometry. Drawn routes and polygons reach the parent via selection events. The existing chat UI currently consumes points and the India preset.

Local basemap-provider initialization time and the selected resolution scale are available through window.VARUNA_METRICS. These are diagnostic timings and settings. No FPS is inferred from them.

