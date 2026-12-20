"use client";
import { useEffect, useId, useLayoutEffect, useRef, useState, type ReactNode } from "react";

export function OriginAwarePopover({ trigger, label, children, placement = "bottom-start", triggerClassName = "btn" }: {
  trigger: ReactNode; label: string; placement?: "bottom-start" | "bottom-end" | "top-start" | "top-end";
  children: ReactNode | ((close: () => void) => ReactNode); triggerClassName?: string;
}) {
  const [open, setOpen] = useState(false);
  const wrap = useRef<HTMLDivElement>(null), btn = useRef<HTMLButtonElement>(null), panel = useRef<HTMLDivElement>(null);
  const id = useId();
  const [side, align] = placement.split("-") as ["bottom" | "top", "start" | "end"];
  const close = () => { setOpen(false); btn.current?.focus(); };
  useLayoutEffect(() => {
    const p = panel.current, b = btn.current, w = wrap.current;
    if (!open || !p || !b || !w) return;
    const wr = w.getBoundingClientRect();
    const left = wr.left + p.offsetLeft;
    const shift = Math.min(0, window.innerWidth - 8 - (left + p.offsetWidth)) || Math.max(0, 8 - left);
    p.style.translate = `${shift}px 0`;
    const cx = b.offsetLeft + b.offsetWidth / 2 - (p.offsetLeft + shift);
    p.style.transformOrigin = `${cx}px ${side === "bottom" ? "-8px" : "calc(100% + 8px)"}`;
  }, [open, side]);
  useEffect(() => {
    if (!open) return;
    const down = (e: PointerEvent) => { if (!wrap.current?.contains(e.target as Node)) setOpen(false); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    document.addEventListener("pointerdown", down); document.addEventListener("keydown", key);
    return () => { document.removeEventListener("pointerdown", down); document.removeEventListener("keydown", key); };
  }, [open]);
  return (
    <div ref={wrap} className="oap">
      <button ref={btn} type="button" className={triggerClassName} aria-haspopup="dialog" aria-expanded={open} aria-controls={id}
        aria-label={label} onClick={() => setOpen(!open)}>{trigger}</button>
      <div ref={panel} id={id} role="dialog" aria-label={label} className="oap-panel panel" data-open={open} data-side={side} data-align={align}>
        {typeof children === "function" ? children(close) : children}
      </div>
    </div>
  );
}
