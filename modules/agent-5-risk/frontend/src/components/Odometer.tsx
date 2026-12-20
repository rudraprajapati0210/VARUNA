import { usePrefersReducedMotion } from "../hooks";

/** Rolling-digit number. Each digit column translates to its value; non-digits render statically. */
export function Odometer({ value, format = (v: number) => Math.round(v).toLocaleString("en-IN"), label }: { value: number; format?: (v: number) => string; label: string }) {
  const reduce = usePrefersReducedMotion(); const text = format(value);
  return (
    <span role="text" aria-label={`${label}: ${text}`} style={{ display: "inline-flex", fontVariantNumeric: "tabular-nums", lineHeight: 1.1 }}>
      {[...text].map((ch, i) => /\d/.test(ch) ? (
        <span key={text.length - i} aria-hidden style={{ display: "inline-block", height: "1.1em", overflow: "hidden" }}>
          <span style={{ display: "block", transform: `translateY(${-Number(ch) * 1.1}em)`, transition: reduce ? "none" : "transform var(--rk-motion, 320ms) cubic-bezier(.2,.8,.2,1)" }}>
            {Array.from({ length: 10 }, (_, d) => <span key={d} style={{ display: "block", height: "1.1em" }}>{d}</span>)}
          </span>
        </span>) : <span key={`s${i}`} aria-hidden>{ch}</span>)}
    </span>);
}
