"use client";
import { createElement, useEffect, useState } from "react";
import { useReducedMotion } from "@/hooks/useReducedMotion";

const GLYPHS = "01<>/\\|=+*#%&";
/** Decorative headings only. Never use for measurements or warnings. */
export function TextDecoder({ text, as = "span", className, duration = 700 }: {
  text: string; as?: "span" | "h1" | "h2" | "h3" | "p"; className?: string; duration?: number;
}) {
  const reduced = useReducedMotion();
  const [out, setOut] = useState(text), [run, setRun] = useState(0);
  useEffect(() => {
    if (reduced) { setOut(text); return; }
    let raf = 0; const t0 = performance.now();
    const tick = (t: number) => {
      const p = Math.min(1, (t - t0) / duration), reveal = Math.floor(p * text.length);
      setOut(p >= 1 ? text : [...text].map((c, i) => (c === " " || i < reveal ? c : GLYPHS[(Math.random() * GLYPHS.length) | 0])).join(""));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [text, reduced, duration, run]);
  return createElement(as, { className: "td " + (className ?? ""), onPointerEnter: () => setRun((r) => r + 1) },
    <span className="sr-only">{text}</span>, <span aria-hidden>{out}</span>);
}
