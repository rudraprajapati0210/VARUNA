"use client";
import { useRef, type CSSProperties, type ReactNode } from "react";
import { useFinePointer, useReducedMotion } from "@/hooks/useReducedMotion";

/** Tilts toward the pointer; faster pointer movement tilts slightly more. Mouse only. */
export function VelocityTilt({ children, max = 3, className, style }: { children: ReactNode; max?: number; className?: string; style?: CSSProperties }) {
  const ref = useRef<HTMLDivElement>(null);
  const last = useRef({ x: 0, y: 0, t: 0 });
  const fine = useFinePointer(), reduced = useReducedMotion();
  const move = (e: React.PointerEvent) => {
    const el = ref.current;
    if (!el || !fine || reduced || e.pointerType !== "mouse") return;
    const r = el.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
    const l = last.current, dt = Math.max(1, e.timeStamp - l.t);
    const v = Math.min(1, Math.hypot(e.clientX - l.x, e.clientY - l.y) / dt / 1.5);
    last.current = { x: e.clientX, y: e.clientY, t: e.timeStamp };
    const k = (0.55 + 0.45 * v) * max * 2;
    el.style.setProperty("--rx", `${(-py * k).toFixed(2)}deg`);
    el.style.setProperty("--ry", `${(px * k).toFixed(2)}deg`);
  };
  const reset = () => { ref.current?.style.setProperty("--rx", "0deg"); ref.current?.style.setProperty("--ry", "0deg"); };
  return <div ref={ref} className={"vt " + (className ?? "")} style={style} onPointerMove={move} onPointerLeave={reset}>{children}</div>;
}
