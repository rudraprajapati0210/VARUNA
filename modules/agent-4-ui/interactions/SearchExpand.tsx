"use client";
import { useEffect, useId, useRef, useState } from "react";
import type { Place } from "@/contracts/types";
import { Icon } from "@/components/Icons";

export function SearchExpand({ places, onSelect, placeholder = "Search places" }: {
  places: Place[]; onSelect: (p: Place) => void; placeholder?: string;
}) {
  const [open, setOpen] = useState(false), [q, setQ] = useState(""), [active, setActive] = useState(0);
  const input = useRef<HTMLInputElement>(null), root = useRef<HTMLDivElement>(null);
  const lid = useId();
  const ql = q.trim().toLowerCase();
  const results = (ql ? places.filter((p) => `${p.name} ${p.region}`.toLowerCase().includes(ql)) : places).slice(0, 6);
  useEffect(() => { if (open) input.current?.focus(); }, [open]);
  useEffect(() => setActive(0), [q]);
  const pick = (p: Place) => { onSelect(p); setQ(""); setOpen(false); };
  const key = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(results.length - 1, a + 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(0, a - 1)); }
    else if (e.key === "Enter" && results[active]) { e.preventDefault(); pick(results[active]); }
    else if (e.key === "Escape") { setOpen(false); setQ(""); }
  };
  return (
    <div ref={root} className="sx" data-open={open} onBlur={(e) => { if (!root.current?.contains(e.relatedTarget as Node)) { setOpen(false); setQ(""); } }}>
      <button type="button" className="sx-btn" aria-label={open ? "Close search" : "Search places"} aria-expanded={open}
        onClick={() => (open ? (setOpen(false), setQ("")) : setOpen(true))}><Icon n="search" /></button>
      <input ref={input} className="sx-input" value={q} placeholder={placeholder} tabIndex={open ? 0 : -1}
        role="combobox" aria-expanded={open} aria-controls={lid} aria-autocomplete="list" aria-label="Search places"
        aria-activedescendant={open && results[active] ? `${lid}-${active}` : undefined}
        onChange={(e) => setQ(e.target.value)} onKeyDown={key} />
      {open && (
        <ul id={lid} role="listbox" className="sx-list panel">
          {results.length === 0 && <li className="sx-empty">No match in demo places</li>}
          {results.map((p, i) => (
            <li key={p.id} id={`${lid}-${i}`} role="option" aria-selected={i === active}
              onPointerDown={(e) => e.preventDefault()} onClick={() => pick(p)} onPointerEnter={() => setActive(i)}>
              <span>{p.name}</span><span className="muted small">{p.region}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
