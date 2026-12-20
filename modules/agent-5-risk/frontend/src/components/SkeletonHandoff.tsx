import { useEffect, useState, type ReactNode } from "react";
import { usePrefersReducedMotion } from "../hooks";

/** Shows a skeleton while `ready` is false, then cross-fades to children and unmounts the skeleton. */
export function SkeletonHandoff({ ready, children, lines = 3, height = 16 }: { ready: boolean; children: ReactNode; lines?: number; height?: number }) {
  const reduce = usePrefersReducedMotion(); const [gone, setGone] = useState(ready);
  useEffect(() => { if (!ready) setGone(false); else { const t = setTimeout(() => setGone(true), reduce ? 0 : 320); return () => clearTimeout(t); } }, [ready, reduce]);
  return (
    <div style={{ position: "relative" }} aria-busy={!ready}>
      {!gone && <div aria-hidden style={{ position: ready ? "absolute" : "static", inset: 0, opacity: ready ? 0 : 1, transition: reduce ? "none" : "opacity var(--rk-motion, 320ms)" }}>
        {Array.from({ length: lines }, (_, i) => <div key={i} style={{ height, margin: "8px 0", width: `${90 - i * 12}%`, background: "var(--rk-line, #c5d0d6)", borderRadius: "var(--rk-radius, 6px)", opacity: 0.6 }} />)}
      </div>}
      <div style={{ opacity: ready ? 1 : 0, transition: reduce ? "none" : "opacity var(--rk-motion, 320ms)" }}>{ready ? children : null}</div>
    </div>);
}
