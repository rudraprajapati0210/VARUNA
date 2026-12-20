# VARUNA

A conversational Earth explorer for weather forecasts, historical rainfall replay, and climate-risk demonstrations. Next.js hosts the interface and Cesium globe. Three FastAPI services supply chat, weather and risk calculations.

Earth opens in orbit with a bundled NASA Blue Marble basemap. Select a country, search for a city, or click a point. As you zoom in, the online Sentinel-2 layer adds regional detail for noncommercial use. The historical rainfall replay focuses on Gujarat. A [flat map](http://127.0.0.1:3000/earth-fallback) is available without WebGL.

## Architecture

| Component | Responsibility | Contract |
|---|---|---|
| Web and Earth | Hosts Cesium, map controls, alerts, time slider, forecast comparison and the chat interface | [Globe commands](modules/agent-2-earth/contracts/globe.command.schema.json) |
| Chat | Routes prompts to validated operations through Fast mode or configured LLM providers | [Chat API](modules/agent-1-chat/contracts/openapi.json) |
| Weather | Fetches current conditions and forecasts, serves official warnings and replays experimental rainfall corrections | [Weather API](modules/agent-3-weather/API_REFERENCE.md) |
| Risk | Estimates exposure for example portfolios and compares hypothetical rainfall scenarios | [Methodology](modules/agent-5-risk/METHODOLOGY.md) |

A chat request can issue server-sent events containing a reply, sources, cards, and typed globe commands. Cesium receives those commands through the local frame bridge. Weather animations use world-space clouds and particles, separate from meteorological data.

## Start on Windows

Install Bun, Node.js and uv. From this directory run `./scripts/install.ps1`. Set GROQ_API_KEY and OPENWEATHER_API_KEY in the launch environment for connected mode and run `./scripts/start.ps1`. Use `./scripts/start.ps1 -Offline` for replay, simulated portfolio and deterministic chat. Open [VARUNA](http://127.0.0.1:3000), the [standalone Cesium Earth](http://127.0.0.1:3000/earth-view) or the [16-interaction showcase](http://127.0.0.1:3000/showcase). Keep the launcher running. It checks health and restarts services it owns when they exit or repeatedly fail health checks. Existing listeners are left alone. A Windows sign-in task or an always-on host is needed for availability across reboots. Service ports are 18001, 18003 and 18005. The UI uses same-origin routes.

## Demonstrate

To animate a weather scenario, ask `cyclone near Florida`, `simulate snow in London`, or `animate heavy rain and wind over Gujarat`. Drag to orbit around the 3D cloud and particle volumes. Use **Pause** or **Stop** on the globe, or ask `stop simulation`. **Simulate** in the Earth controls previews effects at the selected point. These scenes illustrate weather and do not provide storm tracks, forecasts or official warnings.

On Windows, run `./scripts/enable-autostart.ps1` to register the VARUNA Supervisor task for your account at sign-in. The task runs without a time limit while the machine is awake and you are signed in. It restarts the services it starts. Runtime keys can be loaded from a Windows-encrypted store outside the project. The archive contains no keys.

The chat composer defaults to **Fast**, which routes supported phrases directly to the existing tools. Select Groq, Gemini, Ollama, or NVIDIA NIM for model-based routing. Each explicit model choice has eight seconds to select tools before a labeled Fast fallback. Weather requests still depend on the weather service. Set NVIDIA_API_KEY to enable NIM and NIM_MODEL to override Nemotron 3.5 Bolt. API callers can pass the optional provider field and inspect the actual provider on the response.

1. Open Ask VARUNA and enter “Zoom into Gujarat and show me the current weather.”
2. Select “Replay August 2024” and ask for a raw versus AI-corrected rainfall comparison. Switch Raw and AI-corrected on the weather panel or scrub the replay timeline.
3. Open Financial Risk and select “Show assets on Earth”. Ask which storage yard to protect with one crew. The portfolio and its forecast are synthetic.
4. Run a +30% rainfall scenario in the panel or ask in chat. Ask “Explain the results in Gujarati.”

## Scope

Historical correction uses the bundled real GFS and PERSIANN replay. The correction missed all 72 heavy events in held-out testing. Live correction and reliable heavy-rain probability are unavailable. The weather globe shows point overlays for operational weather. The risk engine uses synthetic rainfall because its probabilistic adapter requires a validated spread grid that the archived correction cannot supply. Asset value is exposure, with no loss estimate. The standalone risk API retains portfolio upload, insurance, route and stress features.

The repository includes metrics and the permitted replay data. Use the [weather ingestion and training commands](modules/agent-3-weather/README.md) to reconstruct the original inputs and model artifacts. All provider API keys belong in the runtime environment or in Windows-encrypted configuration outside the checkout. The repo works with Fast mode and offline replay without any credentials.

## Verify locally

```powershell
bun test modules/agent-2-earth/tests
bun scripts/check-browser-scripts.ts
Push-Location modules/agent-1-chat
.venv/Scripts/python -m pytest -q
Set-Location frontend
bun run test
Pop-Location
Push-Location modules/agent-3-weather
.venv/Scripts/python -m pytest -q
Pop-Location
Push-Location modules/agent-5-risk
.venv/Scripts/python -m pytest -q
Pop-Location
```

Use the [validation results](modules/agent-3-weather/MODEL_CARD.md) to evaluate the rainfall experiment. WebGL support, provider response times and live-data coverage vary with hardware and network access. See [Earth imagery credits](modules/agent-2-earth/README.md) and [weather data provenance](modules/agent-3-weather/DATA_SOURCES.md).

