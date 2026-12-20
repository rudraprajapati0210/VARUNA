"use client";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Icon } from "@/components/Icons";

export function CarouselDepth<T>({ items, renderCard, label, cardWidth = 92, onActiveChange }: {
  items: T[]; renderCard: (item: T, active: boolean) => ReactNode; label: string; cardWidth?: number; onActiveChange?: (i: number) => void;
}) {
  const track = useRef<HTMLDivElement>(null);
  const [active, setActive] = useState(0);
  const update = useCallback(() => {
    const el = track.current; if (!el) return;
    const c = el.scrollLeft + el.clientWidth / 2; let best = 0, bd = Infinity;
    Array.from(el.children).forEach((ch, i) => {
      const h = ch as HTMLElement, d = (h.offsetLeft + h.offsetWidth / 2 - c) / (h.offsetWidth + 10);
      h.style.setProperty("--depth", Math.min(1, Math.abs(d)).toFixed(3));
      if (Math.abs(d) < bd) { bd = Math.abs(d); best = i; }
    });
    setActive(best);
  }, []);
  useEffect(() => { update(); window.addEventListener("resize", update); return () => window.removeEventListener("resize", update); }, [update, items.length]);
  useEffect(() => { onActiveChange?.(active); }, [active, onActiveChange]);
  const go = (i: number) => {
    const el = track.current, ch = el?.children[Math.max(0, Math.min(items.length - 1, i))] as HTMLElement | undefined;
    if (el && ch) el.scrollTo({ left: ch.offsetLeft + ch.offsetWidth / 2 - el.clientWidth / 2, behavior: "smooth" });
  };
  return (
    <div className="cd" role="group" aria-roledescription="carousel" aria-label={label}>
      <button type="button" className="cd-nav" data-dir="prev" aria-label="Previous" disabled={active === 0} onClick={() => go(active - 1)}><Icon n="left" size={16} /></button>
      <div ref={track} className="cd-track" tabIndex={0} style={{ ["--cw" as string]: `${cardWidth}px` }} onScroll={update}
        onKeyDown={(e) => { if (e.key === "ArrowRight") { e.preventDefault(); go(active + 1); } if (e.key === "ArrowLeft") { e.preventDefault(); go(active - 1); } }}>
        {items.map((it, i) => <div key={i} className="cd-card" aria-current={i === active}>{renderCard(it, i === active)}</div>)}
      </div>
      <button type="button" className="cd-nav" data-dir="next" aria-label="Next" disabled={active === items.length - 1} onClick={() => go(active + 1)}><Icon n="right" size={16} /></button>
    </div>
  );
}
