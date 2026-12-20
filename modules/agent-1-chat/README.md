# VARUNA · Agent 1

Independent conversational weather service and React client. The model chooses tools. Validated evidence drives all reported measurements. The bundled demo works without API keys, Ollama, other agents or internet after installation.

## Run from modules/agent-1-chat

PowerShell, terminal one

```powershell
uv venv --python 3.13
uv pip install -r requirements.lock
.venv/Scripts/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

Terminal two

```powershell
Set-Location frontend
bun install --frozen-lockfile
bun run dev --host 127.0.0.1 --port 5173 --strictPort
```

Open [the offline demonstration](http://127.0.0.1:5173). Select the first prompt, then the first suggested follow-up at each turn. [Connected mode](http://127.0.0.1:5173/?connected=1) uses backend configuration. [FastAPI docs](http://127.0.0.1:8001/docs) expose the endpoints.

## Enable local intelligence

Before starting the backend, if the indicated model is installed

```powershell
$env:OLLAMA_URL="http://127.0.0.1:11434"
$env:OLLAMA_MODEL="qwen3.5:4b"
$env:CHAT_TIMEOUT="90"
$env:WEATHER_URL="http://127.0.0.1:8003/api/v1/weather"
```

Omit WEATHER_URL for the bundled replay. For live weather run [Agent 3](../agent-3-weather/README.md) separately with its demo flag off. Configuration is read from process variables. The example file is a reference. No credential is needed for local mode.

## Verify

```powershell
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m backend.main
.venv/Scripts/python tests/smoke.py
Set-Location frontend
bun run test
bun run build
```

The optional Windows smoke test requires Agent 3's installed virtual environment, local Ollama and qwen3.5:4b. It starts loopback ports 18001 and 18003 and stops its own processes. The contract export command is backend.main. Tests use synthetic HTTP and document fixtures. The demonstration uses the [real replay and explicitly synthetic assets](fixtures/README.md).

See [handoff](HANDOFF.md) and [integration contracts](INTEGRATION.md).

