"use client";
import React, { useState, useRef, useEffect } from "react";
import Markdown from "react-markdown";
import {
  ArrowUp,
  ArrowUpRight,
  Check,
  ChevronDown,
  CloudRain,
  Copy,
  Globe2,
  Heart,
  Mic,
  Minus,
  Plus,
  RefreshCw,
  Search,
  Square,
  Trash2,
  Volume2,
  Warehouse,
  MapPin,
} from "lucide-react";
import "./chat.css";

type Point = { latitude: number; longitude: number };
type Location = Point & { name: string };
export type GlobeState = {
  selected_location?: Location;
  selected_region?: string;
  active_layers?: string[];
  time?: string;
};
export type GlobeCommand = {
  version: "1.0";
  type: "globe.command";
  request_id: string;
  action: string;
  payload: Record<string, unknown>;
};
type Ref = {
  title: string;
  url?: string;
  excerpt?: string;
  published?: string;
  valid_at?: string;
  chunk_id?: string;
};
type Card = {
  label: string;
  mode: string;
  values: Record<string, number>;
  unit: string;
  valid_at?: string;
};
type Result = {
  text: string;
  language: string;
  conversation_id: string;
  provider: string;
  cards: Card[];
  citations: Ref[];
  followups: string[];
};
type Turn = {
  id: string;
  question: string;
  text: string;
  result?: Result;
  status?: string;
  error?: boolean;
  saved?: boolean;
};
export type ChatProps = {
  baseUrl?: string;
  globe?: GlobeState;
  onCommand?: (cmd: GlobeCommand) => void;
  demo?: boolean;
  onMotion?: (name: string) => void;
};
const hints = [
  "Show me the monsoon situation across India",
  "Compare rainfall in Gujarat",
  "Which of my warehouses are exposed to heavy rainfall?",
];
const icons = [CloudRain, MapPin, Warehouse];
const speechCodes: Record<string, string> = {
  en: "en-IN",
  gu: "gu-IN",
  hi: "hi-IN",
};
export async function streamEvents(
  res: Response,
  emit: (event: string, d: any) => void,
) {
  if (!res.ok || !res.body) throw Error("Service unavailable");
  const reader = res.body.getReader(),
    decoder = new TextDecoder();
  let pending = "",
    done = false;
  while (true) {
    const chunk = await reader.read();
    if (chunk.done) break;
    pending += decoder.decode(chunk.value, { stream: true });
    pending = pending.replaceAll("\r\n", "\n");
    let index;
    while ((index = pending.indexOf("\n\n")) >= 0) {
      const lines = pending.slice(0, index).split("\n");
      pending = pending.slice(index + 2);
      const type = lines
        .find((l) => l.startsWith("event:"))
        ?.slice(6)
        .trim();
      const data = lines
        .filter((l) => l.startsWith("data:"))
        .map((l) => l.slice(5))
        .join("\n");
      if (type && data) {
        if (type === "error") throw Error("Request failed");
        emit(type, JSON.parse(data));
        if (type === "done") done = true;
      }
    }
  }
  if (!done) throw Error("Incomplete stream");
}
function Evidence({
  result,
  onMotion,
}: {
  result: Result;
  onMotion?: ChatProps["onMotion"];
}) {
  return (
    <>
      {result.cards.map((card, i) => {
        const values = Object.entries(card.values),
          max = Math.max(1, ...Object.values(card.values));
        return (
          <figure key={i}>
            <figcaption>
              {card.label} · {card.mode}
            </figcaption>
            {values.map(([label, v]) => (
              <div key={label} className="v-bar">
                <span>{label}</span>
                <div>
                  <i style={{ width: String((100 * v) / max) + "%" }} />
                </div>
                <b>
                  {v} {card.unit}
                </b>
              </div>
            ))}
            <small>{card.valid_at}</small>
          </figure>
        );
      })}
      {!!result.citations.length && (
        <details
          onToggle={(e) => {
            if (e.currentTarget.open) onMotion?.("origin-aware-popover");
          }}
        >
          <summary>Sources ({result.citations.length})</summary>
          {result.citations.map((r, i) => (
            <div className="v-ref" key={i}>
              {r.url?.startsWith("https://") ? (
                <a href={r.url} target="_blank" rel="noreferrer">
                  {r.title}
                </a>
              ) : (
                r.title
              )}{" "}
              · {r.published || r.valid_at} {r.chunk_id}
              {r.excerpt && <blockquote>{r.excerpt}</blockquote>}
            </div>
          ))}
        </details>
      )}
    </>
  );
}
export function VarunaChat({
  baseUrl = "http://127.0.0.1:8001",
  globe,
  onCommand,
  demo = false,
  onMotion,
}: ChatProps) {
  const [provider, setProvider] = useState("fast");
  const [turns, set] = useState<Turn[]>([]),
    [text, write] = useState(""),
    [lang, language] = useState("en"),
    [busy, working] = useState(false),
    [mini, collapse] = useState(false),
    [filter, search] = useState<string | null>(null),
    [copied, copy] = useState(""),
    [voice, enable] = useState(false),
    [speaking, speak] = useState(false);
  const session = useRef<string | undefined>(undefined),
    abort = useRef<AbortController | null>(null),
    log = useRef<HTMLDivElement>(null),
    mic = useRef<any>(null);
  useEffect(() => {
    enable(
      Boolean(
        (window as any).SpeechRecognition ||
        (window as any).webkitSpeechRecognition,
      ),
    );
    speak("speechSynthesis" in window);
    return () => {
      abort.current?.abort();
      mic.current?.abort();
      window.speechSynthesis?.cancel();
    };
  }, []);
  useEffect(() => {
    if (log.current && filter === null)
      log.current.scrollTop = log.current.scrollHeight;
  }, [turns, filter]);
  function patch(id: string, change: Partial<Turn>) {
    set((old) => old.map((t) => (t.id === id ? { ...t, ...change } : t)));
  }
  async function send(input: string, regen = false) {
    if (!input.trim() || abort.current) return;
    const id = crypto.randomUUID(),
      controller = new AbortController();
    abort.current = controller;
    working(true);
    write("");
    search(null);
    onMotion?.("button-progress");
    onMotion?.("text-decoder-status-only");
    set((old) => [
      ...(regen ? old.slice(0, -1) : old),
      { id, question: input, text: "", status: "Routing request…" },
    ]);
    let answer = "";
    try {
      const res = await fetch(baseUrl + "/api/v1/chat/stream", {
        method: "POST",
        signal: controller.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: input,
          language: lang,
          conversation_id: session.current,
          globe,
          demo,
          provider,
        }),
      });
      await streamEvents(res, (event, d) => {
        if (event === "tool.started")
          patch(id, { status: d.name.replaceAll("_", " ") + "…" });
        if (event === "tool.completed")
          patch(id, {
            status: d.ok ? "Formatting evidence…" : "Checking coverage…",
          });
        if (event === "globe.command") {
          onCommand?.(d);
          onMotion?.("globe-command");
        }
        if (event === "message.delta") {
          if (!answer) onMotion?.("skeleton-handoff");
          answer += d.text;
          patch(id, { text: answer, status: "" });
        }
        if (event === "done") {
          session.current = d.conversation_id;
          language(d.language);
          patch(id, { result: d, text: d.text, status: "" });
        }
      });
    } catch {
      patch(id, {
        error: true,
        text: controller.signal.aborted
          ? "Generation cancelled."
          : "Unable to complete this request. Check the chat service and try again.",
        status: "",
      });
    } finally {
      working(false);
      abort.current = null;
    }
  }
  function listen() {
    const R =
      (window as any).SpeechRecognition ||
      (window as any).webkitSpeechRecognition;
    const r = new R();
    mic.current = r;
    r.lang = speechCodes[lang];
    r.onresult = (e: any) => write(e.results[0][0].transcript);
    r.start();
  }
  const last = turns.at(-1);
  return (
    <section
      className={"varuna" + (mini ? " mini" : "")}
      aria-label="VARUNA chat"
    >
      <header>
        <Globe2 size={21} />
        <strong>VARUNA</strong>
        <small>{demo ? "Offline demo" : "Assistant"}</small>
        <button
          title="New chat"
          disabled={busy}
          onClick={() => {
            set([]);
            session.current = undefined;
            search(null);
            write("");
          }}
        >
          <Plus />
        </button>
        <button
          title="Search conversation"
          onClick={() => {
            search(filter === null ? "" : null);
            onMotion?.("search-expand");
          }}
        >
          <Search />
        </button>
        <button
          title={mini ? "Expand" : "Collapse"}
          onClick={() => collapse(!mini)}
        >
          {mini ? <ChevronDown /> : <Minus />}
        </button>
      </header>
      <div hidden={mini} className="v-body">
        {filter !== null && (
          <input
            className="v-search"
            placeholder="Find messages"
            autoFocus
            value={filter}
            onChange={(e) => search(e.target.value)}
          />
        )}
        <div ref={log} className="v-log" role="log">
          {!turns.length && (
            <div className="v-start">
              <div className="v-kicker">
                <span /> EARTH INTELLIGENCE
              </div>
              <h1>
                What would you
                <br />
                like to explore?
              </h1>
              <p>
                Ask about rainfall, compare forecasts or explore a place on
                Earth.
              </p>
              {hints.map((q, i) => {
                const Icon = icons[i];
                return (
                  <button className="v-hint" key={q} onClick={() => send(q)}>
                    <Icon />
                    {q}
                    <ArrowUpRight />
                  </button>
                );
              })}
            </div>
          )}
          {turns
            .filter((t) =>
              (t.text + t.question)
                .toLowerCase()
                .includes(filter?.toLowerCase() || ""),
            )
            .map((t) => (
              <article key={t.id}>
                <div className="v-question">{t.question}</div>
                <div className="v-author">
                  <Globe2 /> VARUNA <small>{t.result?.provider}</small>
                </div>
                {t.status && (
                  <div role="status" className="v-progress">
                    {t.status}
                  </div>
                )}
                <Markdown
                  skipHtml
                  allowedElements={[
                    "p",
                    "strong",
                    "em",
                    "ul",
                    "ol",
                    "li",
                    "code",
                    "br",
                  ]}
                  unwrapDisallowed
                >
                  {t.text}
                </Markdown>
                {t.result && <Evidence result={t.result} onMotion={onMotion} />}
                {!t.status && (
                  <div className="v-actions">
                    <button
                      title="Copy"
                      onClick={async () => {
                        await navigator.clipboard.writeText(t.text);
                        copy(t.id);
                      }}
                    >
                      {copied === t.id ? <Check /> : <Copy />}
                    </button>
                    {speaking && (
                      <button
                        title="Speak"
                        onClick={() => {
                          const s = new SpeechSynthesisUtterance(
                            t.text.replaceAll("*", ""),
                          );
                          s.lang = speechCodes[t.result?.language || lang];
                          speechSynthesis.cancel();
                          speechSynthesis.speak(s);
                        }}
                      >
                        <Volume2 />
                      </button>
                    )}
                    <button
                      aria-pressed={!!t.saved}
                      title="Save insight"
                      onClick={() => {
                        patch(t.id, { saved: !t.saved });
                        onMotion?.("liquid-heart");
                      }}
                    >
                      <Heart fill={t.saved ? "currentColor" : "none"} />
                    </button>
                    {t === last && (
                      <button
                        title="Regenerate"
                        disabled={busy}
                        onClick={() => send(t.question, true)}
                      >
                        <RefreshCw />
                      </button>
                    )}
                    <button
                      title="Hide message"
                      onClick={() => {
                        onMotion?.("delete-collapse");
                        set((old) => old.filter((x) => x.id !== t.id));
                      }}
                    >
                      <Trash2 />
                    </button>
                  </div>
                )}
              </article>
            ))}
        </div>
        <footer>
          {!busy && last?.result && (
            <div className="v-pills">
              {last.result.followups.map((s) => (
                <button
                  key={s}
                  onClick={() => {
                    onMotion?.("tap-pill-glide");
                    send(s);
                  }}
                >
                  {s}
                </button>
              ))}
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (busy) abort.current?.abort();
              else send(text);
            }}
          >
            <textarea
              rows={2}
              aria-label="Message"
              maxLength={1600}
              placeholder="Ask VARUNA…"
              value={text}
              onChange={(e) => write(e.target.value)}
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  !e.nativeEvent.isComposing
                ) {
                  e.preventDefault();
                  send(text);
                }
              }}
            />
            <div>
              <Globe2 />
              <select
                aria-label="Language"
                value={lang}
                onChange={(e) => language(e.target.value)}
              >
                <option value="en">English</option>
                <option value="hi">हिन्दी</option>
                <option value="gu">ગુજરાતી</option>
              </select>
              {!demo && (
                <select aria-label="AI provider" value={provider} onChange={(e) => setProvider(e.target.value)}>
                  <option value="fast">Fast</option>
                  <option value="groq">Groq</option>
                  <option value="gemini">Gemini</option>
                  <option value="ollama">Ollama</option>
                  <option value="nim">NVIDIA NIM</option>
                </select>
              )}
              {voice && (
                <button type="button" title="Voice input" onClick={listen}>
                  <Mic />
                </button>
              )}
              <button
                className="v-send"
                title={busy ? "Cancel" : "Send"}
                disabled={!busy && !text.trim()}
              >
                {busy ? <Square /> : <ArrowUp />}
              </button>
            </div>
          </form>
          <small>
            {demo
              ? "Archived forecasts · Synthetic assets"
              : "Check official warnings with IMD"}
          </small>
        </footer>
      </div>
    </section>
  );
}
export default VarunaChat;
