"use client";
import { useState, type ReactNode } from "react";
import { Icon } from "@/components/Icons";

const ROW = 52;
/** Drag the handle, or focus it and press ArrowUp/ArrowDown. DOM order stays stable so focus survives reordering. */
export function DragLift<T extends { id: string }>({ items, onChange, renderItem, label, itemName }: {
  items: T[]; onChange: (next: T[]) => void; renderItem: (item: T) => ReactNode; label: string; itemName: (item: T) => string;
}) {
  const [drag, setDrag] = useState<{ id: string; from: number; startY: number; dy: number } | null>(null);
  const [msg, setMsg] = useState("");
  const n = items.length;
  const move = (from: number, to: number) => {
    if (to < 0 || to >= n || from === to) return;
    const next = items.slice(); const [it] = next.splice(from, 1); next.splice(to, 0, it);
    onChange(next); return it;
  };
  const stable = items.slice().sort((a, b) => (a.id < b.id ? -1 : 1));
  return (
    <div>
      <ul className="dl" role="list" aria-label={label} style={{ height: n * ROW, ["--row" as string]: `${ROW}px` }}>
        {stable.map((it) => {
          const idx = items.findIndex((x) => x.id === it.id);
          const lifted = drag?.id === it.id;
          const y = lifted ? drag!.from * ROW + drag!.dy : idx * ROW;
          return (
            <li key={it.id} className="dl-item" data-lift={lifted} style={{ transform: `translateY(${Math.max(0, Math.min((n - 1) * ROW, y))}px)` }}>
              <button type="button" className="dl-grip" aria-label={`Reorder ${itemName(it)}. Use arrow keys.`}
                onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); setDrag({ id: it.id, from: idx, startY: e.clientY, dy: 0 }); }}
                onPointerMove={(e) => {
                  if (!drag || drag.id !== it.id) return;
                  const dy = e.clientY - drag.startY;
                  setDrag({ ...drag, dy });
                  const target = Math.max(0, Math.min(n - 1, Math.round((drag.from * ROW + dy) / ROW)));
                  const cur = items.findIndex((x) => x.id === it.id);
                  if (target !== cur) move(cur, target);
                }}
                onPointerUp={() => setDrag(null)} onPointerCancel={() => setDrag(null)}
                onKeyDown={(e) => {
                  const d = e.key === "ArrowUp" ? -1 : e.key === "ArrowDown" ? 1 : 0;
                  if (!d) return;
                  e.preventDefault();
                  if (move(idx, idx + d)) setMsg(`${itemName(it)} moved to position ${idx + d + 1} of ${n}`);
                }}><Icon n="grip" size={16} /></button>
              <div className="dl-body">{renderItem(it)}</div>
            </li>
          );
        })}
      </ul>
      <span className="sr-only" role="status" aria-live="polite">{msg}</span>
    </div>
  );
}
