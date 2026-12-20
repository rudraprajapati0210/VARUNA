"use client";
import type { CSSProperties } from "react";
import type { TimelineSlotProps } from "@/contracts/types";
import { addDays, daysBetween } from "@/fixtures/demo";
import { Icon } from "./Icons";

export default function Timeline({ state, onChange }: TimelineSlotProps) {
  const total = daysBetween(state.min, state.max), idx = daysBetween(state.min, state.value), nowIdx = daysBetween(state.min, state.now);
  const set = (i: number) => onChange(addDays(state.min, Math.max(0, Math.min(total, i))));
  const label = new Date(state.value).toLocaleDateString("en-GB", { timeZone: "UTC", day: "numeric", month: "short", year: "numeric" });
  const phase = idx > nowIdx ? "Forecast" : idx === nowIdx ? "Today" : "Archive";
  return (
    <section className="panel tl" aria-label="Historical timeline">
      <button type="button" className="icon-btn" aria-label="Previous day" disabled={idx === 0} onClick={() => set(idx - 1)}><Icon n="left" /></button>
      <div className="tl-mid">
        <div className="tl-head"><span className="tl-date">{label}</span><span className="muted small">{phase}</span></div>
        <div className="tl-track">
          <input className="tl-range" type="range" min={0} max={total} value={idx} onChange={(e) => set(Number(e.target.value))}
            aria-label="Timeline date" aria-valuetext={`${label}, ${phase}`} style={{ "--val": `${(idx / total) * 100}%` } as CSSProperties} />
          <i className="tl-now" style={{ left: `${(nowIdx / total) * 100}%` }} aria-hidden />
        </div>
      </div>
      <button type="button" className="icon-btn" aria-label="Next day" disabled={idx === total} onClick={() => set(idx + 1)}><Icon n="right" /></button>
    </section>
  );
}
