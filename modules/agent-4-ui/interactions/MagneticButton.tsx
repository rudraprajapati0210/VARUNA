"use client";
import { useRef, type ButtonHTMLAttributes } from "react";
import { useFinePointer, useReducedMotion } from "@/hooks/useReducedMotion";

export function MagneticButton({ strength = 0.28, children, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { strength?: number }) {
  const btn = useRef<HTMLButtonElement>(null);
  const fine = useFinePointer(), reduced = useReducedMotion();
  const on = fine && !reduced;
  const move = (e: React.PointerEvent) => {
    if (!on || e.pointerType !== "mouse" || !btn.current) return;
    const r = btn.current.getBoundingClientRect();
    const dx = (e.clientX - (r.left + r.width / 2)) * strength, dy = (e.clientY - (r.top + r.height / 2)) * strength;
    btn.current.style.translate = `${Math.max(-8, Math.min(8, dx))}px ${Math.max(-6, Math.min(6, dy))}px`;
  };
  const reset = () => { if (btn.current) btn.current.style.translate = "0 0"; };
  return (
    <span className="mag" onPointerMove={move} onPointerLeave={reset}>
      <button ref={btn} type="button" {...rest} className={"mag-btn " + (rest.className ?? "")}>{children}</button>
    </span>
  );
}
