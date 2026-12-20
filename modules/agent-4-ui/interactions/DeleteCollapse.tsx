"use client";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useReducedMotion } from "@/hooks/useReducedMotion";
import { Icon } from "@/components/Icons";

/** Row with a remove button. Collapses and fades, then calls onRemoved so the parent can drop it from state. */
export function DeleteCollapse({ children, onRemoved, removeLabel = "Remove" }: { children: ReactNode; onRemoved: () => void; removeLabel?: string }) {
  const reduced = useReducedMotion();
  const [gone, setGone] = useState(false);
  const cb = useRef(onRemoved); cb.current = onRemoved;
  useEffect(() => { if (!gone) return; const t = setTimeout(() => cb.current(), reduced ? 0 : 320); return () => clearTimeout(t); }, [gone, reduced]);
  return (
    <div className="dc" data-gone={gone} aria-hidden={gone}>
      <div className="dc-in">
        <div className="dc-row">
          <div className="dc-main">{children}</div>
          <button type="button" className="dc-x" aria-label={removeLabel} disabled={gone} onClick={() => setGone(true)}><Icon n="x" size={14} /></button>
        </div>
      </div>
    </div>
  );
}
