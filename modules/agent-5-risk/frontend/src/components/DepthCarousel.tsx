import { useState, type ReactNode, type KeyboardEvent } from "react";
import { usePrefersReducedMotion } from "../hooks";

/** Carousel where off-centre cards recede in depth (scale, translateZ, fade). Arrow keys and buttons navigate. */
export function DepthCarousel({ items, label }: { items: { key: string; node: ReactNode }[]; label: string }) {
  const reduce = usePrefersReducedMotion(); const [i, setI] = useState(0); const n = items.length;
  const go = (d: number) => setI((x) => Math.min(n - 1, Math.max(0, x + d)));
  const key = (e: KeyboardEvent) => { if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); };
  return (
    <div role="region" aria-roledescription="carousel" aria-label={label} tabIndex={0} onKeyDown={key}>
      <div style={{ position: "relative", height: 220, perspective: 900 }}>
        {items.map((it, k) => { const o = k - i; return (
          <div key={it.key} aria-hidden={o !== 0} style={{ position: "absolute", inset: 0, margin: "0 auto", width: "78%", padding: 16, boxSizing: "border-box",
            background: "var(--rk-panel, #fff)", border: "1px solid var(--rk-line, #c5d0d6)", borderRadius: "var(--rk-radius, 6px)",
            transform: `translateX(${o * 22}%) translateZ(${-Math.abs(o) * 120}px) scale(${1 - Math.abs(o) * 0.08})`, opacity: Math.abs(o) > 2 ? 0 : 1 - Math.abs(o) * 0.3,
            zIndex: n - Math.abs(o), pointerEvents: o === 0 ? "auto" : "none", transition: reduce ? "none" : "transform var(--rk-motion, 320ms), opacity var(--rk-motion, 320ms)" }}>{it.node}</div>); })}
      </div>
      <div style={{ display: "flex", gap: 8, justifyContent: "center", alignItems: "center" }}>
        <button type="button" onClick={() => go(-1)} disabled={i === 0} aria-label="Previous">Previous</button>
        <span aria-live="polite">{i + 1} of {n}</span>
        <button type="button" onClick={() => go(1)} disabled={i === n - 1} aria-label="Next">Next</button>
      </div>
    </div>);
}
