# VARUNA · Weather intelligence

Standalone FastAPI service for the Gujarat pilot. The offline demo includes real NOAA forecast and verification samples. Live correction is withheld.

## Run locally

From modules/agent-3-weather in PowerShell, using uv and Python 3.13 as tested on Windows

```powershell
uv venv --python 3.13
uv pip install -r requirements.lock
$env:WEATHER_DEMO_MODE="true"
.venv/Scripts/python -m uvicorn api.main:app --host 127.0.0.1 --port 8003
```

Open [interactive API documentation](http://127.0.0.1:8003/docs) or [the offline comparison](http://127.0.0.1:8003/api/v1/weather/corrected?day=2024-08-26). The API itself works without internet. Swagger assets may require internet. For other platforms use requirements.txt with a compatible ecCodes installation.

For live mode stop the server, set `$env:WEATHER_DEMO_MODE="false"` and restart. Inject OPENWEATHER_API_KEY from your backend launcher or secret store before startup. No key is needed for Open-Meteo. The example environment file is a reference, never loaded automatically. The provider order, HTTPS hosts and pilot region are fixed even if the corresponding descriptive entries change. CORS accepts a comma-separated WEATHER_CORS allowlist. Keep one worker and loopback binding. There is no public authentication layer.

## Reproduce the science

```powershell
.venv/Scripts/python -m ingestion.fetch
.venv/Scripts/python -m preprocessing.pair
.venv/Scripts/python -m evaluation.train
.venv/Scripts/python -m scripts.contracts
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m scripts.smoke
.venv/Scripts/python -m scripts.smoke --live
```

The first command downloads 68 forecast fields and 68 verification files. Pairing creates datasets/pairs.csv, pairs.parquet and manifest.json with source SHA-256 hashes. Training also evaluates, writes a local Joblib bundle and regenerates the replay, metrics and [charts](evaluation/results.png). Restart after changing fixtures. Only load trusted local bundles. Offline tests run without raw downloads except the real GRIB/NetCDF ingestion check, which skips until downloaded. Smoke tests start and stop a loopback server on 18393 and remove the key from its environment.

Optional one-shot collection uses `.venv/Scripts/python -m scripts.collect` with demo mode off. A local scheduler can invoke this every six hours from this directory. Nothing is scheduled automatically. Run `.venv/Scripts/python -m scripts.match` to join exact station coordinates, UTC end times and periods for inspection only.

See [handoff](HANDOFF.md), [sources](DATA_SOURCES.md), [model card](MODEL_CARD.md), [contract](API_REFERENCE.md) and [integration](INTEGRATION.md).

