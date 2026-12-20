"use client";
import { useState, type CSSProperties } from "react";
import { isFlyTo, makeFlyTo, type ChatSlotProps, type EarthSlotProps } from "@/contracts/types";
import { PLACES } from "@/fixtures/demo";
import { MagneticButton } from "@/interactions";
import { Icon } from "./Icons";

/** Placeholder for the CesiumJS Earth module. Replace via `slots.Earth` (see HANDOFF.md). */
export function EarthPlaceholder({ location, command, layers, forecastMode, timeISO }: EarthSlotProps) {
  const fly = command && isFlyTo(command) ? command.payload : null;
  const on = layers.filter((l) => l.enabled).map((l) => l.label.toLowerCase()).join(", ") || "none";
  return (
    <div className="earth" data-slot="earth">
      <div className="earth-globe" style={{ "--lon": location.longitude, "--lat": location.latitude } as CSSProperties}>
        <div className="earth-grid" />
        <div className="earth-marker" aria-hidden><i /></div>
      </div>
      <div className="earth-caption">
        <strong>{location.name}</strong>
        <span>{location.latitude.toFixed(2)}°, {location.longitude.toFixed(2)}°{fly ? `, altitude ${Math.round(fly.altitude_m / 1000)} km` : ""}</span>
        <span className="muted">Earth placeholder. Layers: {on}. {forecastMode} forecast for {timeISO}.</span>
      </div>
    </div>
  );
}

/** Placeholder for the chatbot module. Replace via `slots.Chat`. */
export function ChatPlaceholder({ open, onOpenChange, location, onGlobeCommand }: ChatSlotProps) {
  const [msgs, setMsgs] = useState<{ r: "you" | "ai"; t: string }[]>([
    { r: "ai", t: "Chat placeholder. The real module posts to /api/v1/chat and may return globe commands." },
  ]);
  const [text, setText] = useState("");
  if (!open) return <button type="button" className="chat-launch btn" onClick={() => onOpenChange(true)}><Icon n="chat" /> Ask Varuna</button>;
  const send = () => {
    const t = text.trim(); if (!t) return;
    setMsgs((m) => [...m, { r: "you", t }, { r: "ai", t: `Demo reply about ${location.name}. No backend is connected.` }]); setText("");
  };
  const fly = (i: number) => { const p = PLACES[i]; onGlobeCommand(makeFlyTo(p)); setMsgs((m) => [...m, { r: "you", t: `Fly to ${p.name}` }]); };
  return (
    <section className="panel chat" aria-label="Chat assistant" data-slot="chat">
      <header className="panel-h"><h2>Assistant</h2><button type="button" className="icon-btn" aria-label="Collapse chat" onClick={() => onOpenChange(false)}><Icon n="down" /></button></header>
      <div className="chat-log" role="log" aria-live="polite">
        {msgs.map((m, i) => <p key={i} className="msg" data-r={m.r}>{m.t}</p>)}
      </div>
      <div className="chat-chips">
        <button type="button" className="btn small" onClick={() => fly(0)}>Fly to {PLACES[0].name}</button>
        <button type="button" className="btn small" onClick={() => fly(6)}>Fly to {PLACES[6].name}</button>
      </div>
      <form className="chat-form" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask about rainfall or risk" aria-label="Message" />
        <MagneticButton type="submit" aria-label="Send">Send</MagneticButton>
      </form>
    </section>
  );
}
