"use client";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { useReducedMotion } from "@/hooks/useReducedMotion";

/** Hold pointer or Enter/Space to confirm. Other keys are ignored. With reduced motion a quick tap calls onFallback (e.g. a confirm dialog). */
export function HoldToConfirm({ children, onConfirm, onFallback, duration = 900 }: {
  children: ReactNode; onConfirm: () => void; onFallback?: () => void; duration?: number;
}) {
  const reduced = useReducedMotion();
  const ref = useRef<HTMLButtonElement>(null);
  const raf = useRef(0), t0 = useRef(0), done = useRef(false), holding = useRef(false);
  const [hint, setHint] = useState(false);
  const setP = (p: number) => ref.current?.style.setProperty("--p", String(p));
  const stop = useCallback((cancelled: boolean) => {
    if (!holding.current) return;
    holding.current = false; cancelAnimationFrame(raf.current); setP(0);
    if (cancelled && !done.current) { if (reduced && onFallback) onFallback(); else setHint(true); }
  }, [reduced, onFallback]);
  const begin = () => {
    if (holding.current) return;
    holding.current = true; done.current = false; setHint(false); t0.current = performance.now();
    const tick = (t: number) => {
      const p = Math.min(1, (t - t0.current) / duration); setP(p);
      if (p >= 1) { done.current = true; stop(false); onConfirm(); return; }
      raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
  };
  useEffect(() => () => cancelAnimationFrame(raf.current), []);
  useEffect(() => { if (!hint) return; const t = setTimeout(() => setHint(false), 1800); return () => clearTimeout(t); }, [hint]);
  const isAct = (k: string) => k === "Enter" || k === " ";
  return (
    <span className="hold-wrap">
      <button ref={ref} type="button" className="hold" aria-describedby="hold-hint"
        onPointerDown={(e) => { if (e.button === 0) begin(); }}
        onPointerUp={() => stop(true)} onPointerLeave={() => stop(true)} onPointerCancel={() => stop(true)}
        onKeyDown={(e) => { if (isAct(e.key)) { e.preventDefault(); if (!e.repeat) begin(); } }}
        onKeyUp={(e) => { if (isAct(e.key)) stop(true); }}
        onBlur={() => stop(false)}>
        <span className="hold-fill" aria-hidden /><span className="hold-label">{children}</span>
      </button>
      <span id="hold-hint" className="hold-hint" role="status">{hint ? "Keep holding to confirm" : "Press and hold"}</span>
    </span>
  );
}
