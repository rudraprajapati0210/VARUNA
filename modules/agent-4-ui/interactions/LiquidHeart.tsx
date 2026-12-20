"use client";
import { useId } from "react";

const HEART = "M12 21s-7.5-4.6-9.5-9.2C1.2 8.6 3.2 5 6.6 5c2 0 3.7 1.1 5.4 3 1.7-1.9 3.4-3 5.4-3 3.4 0 5.4 3.6 4.1 6.8C19.5 16.4 12 21 12 21z";

export function LiquidHeart({ saved, onToggle, label, size = 28 }: { saved: boolean; onToggle: () => void; label: string; size?: number }) {
  const id = "lh" + useId().replace(/[^a-zA-Z0-9]/g, "");
  return (
    <button type="button" className="lh" aria-pressed={saved} aria-label={label} onClick={onToggle}>
      <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden>
        <defs><clipPath id={id}><path d={HEART} /></clipPath></defs>
        <g clipPath={`url(#${id})`}>
          <g className="lh-fill" style={{ transform: `translateY(${saved ? 0 : 24}px)` }}>
            <rect x="-12" y="4" width="48" height="24" fill="var(--accent)" />
            <path className="lh-wave" fill="var(--accent)" d="M-12 4 q3 -2.4 6 0 t6 0 t6 0 t6 0 t6 0 t6 0 t6 0 t6 0 V8 H-12 Z" />
          </g>
        </g>
        <path d={HEART} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      </svg>
    </button>
  );
}
