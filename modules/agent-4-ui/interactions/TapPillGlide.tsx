"use client";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

export function TapPillGlide<T extends string>({ label, value, onChange, options }: {
  label: string; value: T; onChange: (v: T) => void; options: { id: T; label: string }[];
}) {
  const root = useRef<HTMLDivElement>(null);
  const [pill, setPill] = useState({ x: 0, w: 0, ready: false });
  const measure = useCallback(() => {
    const el = root.current?.querySelector<HTMLElement>('[aria-checked="true"]');
    if (el) setPill({ x: el.offsetLeft, w: el.offsetWidth, ready: true });
  }, []);
  useLayoutEffect(measure, [value, options, measure]);
  useEffect(() => {
    window.addEventListener("resize", measure);
    document.fonts?.ready.then(measure);
    return () => window.removeEventListener("resize", measure);
  }, [measure]);
  const key = (e: React.KeyboardEvent, i: number) => {
    const d = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
    if (!d) return;
    e.preventDefault();
    const n = options[(i + d + options.length) % options.length];
    onChange(n.id);
    requestAnimationFrame(() => root.current?.querySelector<HTMLElement>(`[data-id="${n.id}"]`)?.focus());
  };
  return (
    <div ref={root} className="tpg" role="radiogroup" aria-label={label}>
      <span className="tpg-pill" aria-hidden style={{ width: pill.w, transform: `translateX(${pill.x}px)`, transition: pill.ready ? undefined : "none" }} />
      {options.map((o, i) => (
        <button key={o.id} type="button" role="radio" data-id={o.id} aria-checked={o.id === value} tabIndex={o.id === value ? 0 : -1}
          onClick={() => onChange(o.id)} onKeyDown={(e) => key(e, i)}>{o.label}</button>
      ))}
    </div>
  );
}
