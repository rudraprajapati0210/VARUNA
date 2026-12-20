import { useRef, useState, type ReactNode, type PointerEvent } from "react";
import { usePrefersReducedMotion } from "../hooks";

/** Bottom sheet lifted by dragging its handle. Snaps open/closed; the handle is also a keyboard-operable button. */
export function DragLift({ title, peek = 56, openHeight = 320, children, onToggle }: { title: string; peek?: number; openHeight?: number; children: ReactNode; onToggle?: (open: boolean) => void }) {
  const reduce = usePrefersReducedMotion(); const [open, setOpen] = useState(false); const [drag, setDrag] = useState<number | null>(null);
  const start = useRef<{ y: number; h: number } | null>(null); const range = openHeight - peek;
  const settle = (o: boolean) => { setOpen(o); setDrag(null); onToggle?.(o); };
  const down = (e: PointerEvent) => { (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId); start.current = { y: e.clientY, h: open ? range : 0 }; };
  const move = (e: PointerEvent) => { if (!start.current) return; setDrag(Math.max(0, Math.min(range, start.current.h + (start.current.y - e.clientY)))); };
  const up = () => { if (start.current && drag !== null) settle(drag > range / 2); start.current = null; };
  const lift = drag ?? (open ? range : 0);
  return (
    <section aria-label={title} style={{ background: "var(--rk-panel, #fff)", border: "1px solid var(--rk-line, #c5d0d6)", borderRadius: "var(--rk-radius, 6px)", overflow: "hidden",
      height: peek + lift, transition: drag !== null || reduce ? "none" : "height var(--rk-motion, 320ms) cubic-bezier(.2,.8,.2,1)" }}>
      <button type="button" aria-expanded={open} onClick={() => settle(!open)} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}
        style={{ all: "unset", boxSizing: "border-box", width: "100%", height: peek, padding: "0 16px", display: "flex", alignItems: "center", justifyContent: "space-between", cursor: "grab", touchAction: "none" }}>
        <strong>{title}</strong><span aria-hidden style={{ width: 36, height: 4, borderRadius: 2, background: "var(--rk-line, #c5d0d6)" }} />
      </button>
      <div style={{ padding: "0 16px 16px", overflowY: "auto", height: Math.max(lift, 0) }} hidden={lift === 0}>{children}</div>
    </section>);
}
