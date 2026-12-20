import { useState } from "react";

/** Button that advances a multi-step flow (e.g. the demo story). Fill shows completed steps; each press runs `onAdvance(step)`. */
export function ProgressButton({ steps, onAdvance, doneLabel = "Demo complete" }: { steps: string[]; onAdvance: (step: number) => Promise<void> | void; doneLabel?: string }) {
  const [step, setStep] = useState(0); const [busy, setBusy] = useState(false); const done = step >= steps.length;
  const press = async () => { if (busy || done) return; setBusy(true); try { await onAdvance(step); setStep((s) => s + 1); } finally { setBusy(false); } };
  return (
    <button type="button" onClick={press} disabled={busy || done} aria-busy={busy}
      style={{ position: "relative", overflow: "hidden", padding: "10px 18px", border: "1px solid var(--rk-accent, #2f6f8f)", borderRadius: "var(--rk-radius, 6px)", background: "var(--rk-panel, #fff)", color: "var(--rk-ink, #12212b)", font: "inherit", cursor: done ? "default" : "pointer" }}>
      <span aria-hidden style={{ position: "absolute", inset: 0, width: `${(step / steps.length) * 100}%`, background: "var(--rk-accent, #2f6f8f)", opacity: 0.18, transition: "width var(--rk-motion, 320ms)" }} />
      <span style={{ position: "relative" }}>{done ? doneLabel : `${busy ? "Working: " : ""}${steps[step]} (${step + 1}/${steps.length})`}</span>
    </button>);
}
