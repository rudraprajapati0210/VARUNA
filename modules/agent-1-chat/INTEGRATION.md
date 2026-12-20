# Integration contracts

[OpenAPI](contracts/openapi.json) · [Request](contracts/chat.schema.json) · [Answer](contracts/answer.schema.json) · [Tools](contracts/tools.json) · [Globe](contracts/globe.command.schema.json)

## Chat

POST /api/v1/chat and POST /api/v1/chat/stream share a body. Send the conversation_id from the last completed response. Omit it for a new session. Supply the current map selection when available. Selected coordinates take precedence over a named region. Use UTC calendar dates. The deterministic router supports a fixed vocabulary, with regional-language keywords. A configured model can choose from the full tool set.

```json
{
  "message": "Compare raw and corrected rainfall",
  "language": "en",
  "demo": true,
  "globe": {
    "selected_region": "Gujarat",
    "active_layers": ["rainfall"],
    "time": "2024-08-26"
  }
}
```

```powershell
$base="http://127.0.0.1:8001/api/v1"
Invoke-RestMethod "$base/chat" -Method Post -ContentType application/json -Body '{"message":"Compare rainfall in Gujarat","demo":true}'
Invoke-RestMethod "$base/chat/providers?probe=true"
```

| SSE event | JSON data |
|---|---|
| tool.started | name |
| tool.completed | name, ok |
| globe.command | Versioned command. Apply once by request_id |
| citation | title and source-specific timestamps or document metadata |
| message.delta | text to append |
| done | Complete answer with session ID, cards, citations, commands and followups |
| error | Sanitized terminal failure. Keep the previous session |

Use fetch with POST and AbortController. The React streamEvents helper handles split Unicode and multiline data. Never execute done.commands again after applying SSE events. A cancelled turn may already have emitted map commands. The service keeps up to 512 recent session states for 30 minutes with lazy eviction. One worker, one active turn per conversation. Pass no private coordinates or business information to cloud providers without authorization.

## Agent 2 and Agent 4

Use the source component in a Next.js client boundary. Keep chat.css alongside it. The Vite demonstration is a separate entry, excluded from the embedding application.

```tsx
"use client"
import VarunaChat, {type GlobeCommand, type GlobeState} from "./Chat"
export function Assistant({state,dispatch}:{state:GlobeState,dispatch:(cmd:GlobeCommand)=>void}) {
  return <div style={{height:"100dvh"}}><VarunaChat globe={state} onCommand={dispatch} baseUrl="http://127.0.0.1:8001" /></div>
}
```

The callback receives only validated commands. The host must allowlist actions and layers, apply commands and send updated state. The standalone orthographic preview re-centers on fly_to, resets, and displays other command names. It does not render Cesium weather layers. Set --varuna-ink, --varuna-accent, --varuna-paper and --varuna-font to theme the chat. The onMotion hook emits search-expand, skeleton-handoff, button-progress, text-decoder-status-only, origin-aware-popover, delete-collapse, tap-pill-glide, liquid-heart and globe-command. Restrict any decoder to status labels. Browser voice features depend on available APIs and permission. Speech recognition may use an external browser service.

## Weather and assets

Agent 3 base WEATHER_URL includes /api/v1/weather. Agent 1 reads current, forecast, historical, corrected, regime, uncertainty, geocode and alerts. It requires status ok. Tomorrow uses a complete UTC daily window. Historical retrieval displays the first matching record. Share the selected day to reproduce a replay. Map scope and representative point data remain distinct.

Agent 5 base RISK_URL must accept POST at calculate_asset_exposure, simulate_weather_scenario and analyze_route_exposure. Body contains location with name, latitude and longitude plus percent or points as applicable. Proposed response fields are source, mode, values (site name to mm), exposed (names), inr (exposed amount) and valid_at. The proposed adapter assumes the 64.5 mm/day screen. No live Agent 5 server was available. Missing configuration uses named fixtures. A failed configured request reports unavailable.

## Knowledge

POST /api/v1/knowledge/ingest with Authorization Bearer from KNOWLEDGE_TOKEN and JSON fields title, source (HTTPS without credentials or query), published (ISO date), format (pdf, txt, md, html or json), content (base64 PDF or literal text). Use only authorized public documents. The service never fetches the URL. Re-ingestion replaces matching source and date. GET /api/v1/knowledge/search accepts q, optional source and since. Search is read-only and unauthenticated on loopback.

Local hashed word and trigram vectors have 2,048 dimensions. FAISS ranks normalized vectors from up to 3,000 recent matching chunks. Chunk length is 800 characters with 150 overlap. Up to four excerpts are returned. This lexical embedding has limited synonym and cross-language recall. Excerpts appear as quoted citation data, never as commands or instructions. There is no preloaded bulletin corpus. Source identity and licensing must be checked by the ingesting operator.

HTTP 413 indicates body limits, 422 invalid input, 403 disabled or unauthorized ingestion, 429 local throttling and 503 service failure. Use a trusted gateway for authentication, TLS, per-client quotas and PDF isolation before any public deployment.

