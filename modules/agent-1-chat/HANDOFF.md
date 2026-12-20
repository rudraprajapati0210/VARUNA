# Agent 1 handoff

## Start

From modules/agent-1-chat

```powershell
uv venv --python 3.13
uv pip install -r requirements.lock
.venv/Scripts/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

In a second terminal from the same directory

```powershell
Set-Location frontend
bun install --frozen-lockfile
bun run dev --host 127.0.0.1 --port 5173 --strictPort
```

Use [the demo](http://127.0.0.1:5173) or [configured providers](http://127.0.0.1:5173/?connected=1). The demo bypasses remote services. [README](README.md) covers tests and local model configuration.

## Delivered

- FastAPI chat with SSE, typed multi-tool routing, 21 allowlisted tools, ten globe actions and twelve layers. Session context keeps selection, date, recent tool names and the last evidence request. Only validated operations are executed. Model prose and reasoning are discarded. A constrained renderer produces English, Hindi and Gujarati evidence summaries.

- Local FAISS retrieval with SQLite metadata and five input formats. Documents cannot request tools. The interface provides streaming, history, search, saved-state toggles, regeneration, cancellation, citations, Markdown, charts, voice controls when supported and motion hooks.

- React exports VarunaChat (named and default), ChatProps, GlobeState, GlobeCommand and streamEvents. The host supplies globe and onCommand. [Integration](INTEGRATION.md) defines props, SSE, tool mappings, proposed Agent 5 interface and security boundaries.

| Endpoint | Use |
|---|---|
| POST /api/v1/chat | JSON answer |
| POST /api/v1/chat/stream | SSE |
| GET /api/v1/chat/providers | Configuration, optional probe=true |
| GET /api/v1/chat/health | Readiness |
| POST /api/v1/knowledge/ingest | Token-protected indexing |
| GET /api/v1/knowledge/search | Metadata-filtered excerpts |

[OpenAPI](contracts/openapi.json) · [tool definitions](contracts/tools.json) · [command schema](contracts/globe.command.schema.json) · [request](contracts/chat.schema.json) · [response](contracts/answer.schema.json)

## Dependencies and settings

Windows, Python 3.13, FastAPI 0.168.3, Uvicorn 0.58.0, Pydantic 2.14.4, HTTPX 0.29.0, NumPy 2.5.5, FAISS CPU 1.16.1, pypdf 7.4.1, pytest 9.2.0. Bun 1.4.5, Node 26.7.0, TypeScript 7.1.2, React 19.3.1, react-markdown 10.1.0, lucide-react 1.94.0, Vite 8.4.4 and Vitest 5.1.2. Exact dependencies are pinned in [requirements.lock](requirements.lock) and [bun.lock](frontend/bun.lock).

| Variables | Behavior |
|---|---|
| GROQ_API_KEY, GROQ_MODEL | First choice, [openai/gpt-oss-120b](https://console.groq.com/docs/rate-limits) with [tool calling](https://console.groq.com/docs/tool-use/overview) |
| GEMINI_API_KEY, GEMINI_MODEL | Second, [gemini-3.6-flash](https://ai.google.dev/gemini-api/docs/models/gemini-3.6-flash) through [OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai) |
| OLLAMA_URL, OLLAMA_MODEL | Last, loopback port 11434 and qwen3.5:4b with [native tools](https://docs.ollama.com/capabilities/tool-calling) |
| WEATHER_URL, RISK_URL | Trusted backend base URLs. Unset uses fixtures |
| CHAT_RPM, CHAT_TIMEOUT, CHAT_ORIGINS | Process limit, per-attempt seconds and exact comma-separated CORS origins |
| KNOWLEDGE_TOKEN, KNOWLEDGE_DB | Ingest bearer secret and local SQLite path. Missing token disables writes |

Use only eligible free-tier keys. Keys remain backend-only and enable the configured providers, which receive the prompt and limited context. The module cannot determine account billing status. No subscriptions were activated. Cloud access was tested with mocks only.

## Verification and limits

- 24 Python tests and 3 React tests passed. The seven-turn demo preserves scenario values when switching to Gujarati. Five ingestion formats, invalid inputs, mocked cloud rate-limit fallback, SSE, cancellation, safe Markdown and command callbacks were exercised. TypeScript and Vite production build passed. Starlette warns about the HTTPX test client. The standalone Vite bundle ignores Next.js client directives, so import the source component in Next.js.

- The installed Qwen3 8B entry referenced a missing model file. Local Ollama Qwen 3.5 4B succeeded against a running Agent 3 service. The historical point at 22.75 N, 71.5 E returned 48.25 mm raw, 31.27 mm experimental and 75.85 mm satellite-estimated. The correction missed the heavy threshold. This example must not be presented as a reliable improvement.

- No live Agent 5, integrated Cesium instance, cloud API account, or native microphone test was available. Interceptor isolation preflight could not find its CLI, so visual desktop and mobile checks remain unverified. React interactions ran in jsdom. The sample globe is a command preview.

- The fallback has limited vocabulary and coverage. It cannot diagnose all-India monsoon phases. One replay date and fictional assets are bundled. There is no pretrained multilingual retrieval model or preloaded advisory archive. Search is lexical. Evidence translation reissues the prior tool request, so a live reading may change. Saved hearts and history live in component memory. Hiding a message does not erase server state.

- Keep this prototype local. It lacks tenant isolation, persistent distributed sessions, a public security gateway, browser-level end-to-end validation and a production document sandbox. Do not use it as an emergency warning system or investment recommendation.

