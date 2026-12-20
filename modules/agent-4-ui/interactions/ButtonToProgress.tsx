"use client";

/** Pass a 0..1 progress for a determinate bar; pass null/undefined while running for an indeterminate one. */
export function ButtonToProgress({ label, runningLabel = "Running", doneLabel = "Done", state, progress, onClick, disabled }: {
  label: string; runningLabel?: string; doneLabel?: string; state: "idle" | "running" | "done";
  progress?: number | null; onClick: () => void; disabled?: boolean;
}) {
  const det = typeof progress === "number";
  return (
    <button type="button" className="btp" data-state={state} onClick={() => state === "idle" && onClick()}
      disabled={disabled} aria-disabled={state !== "idle"}>
      <span className="btp-label">{state === "done" ? doneLabel : label}</span>
      <span className="btp-bar" aria-hidden>
        <span className="btp-track"
          role="progressbar" aria-label={runningLabel} aria-valuemin={0} aria-valuemax={100}
          aria-valuenow={det ? Math.round(progress! * 100) : undefined}>
          <span className={"btp-fill" + (det ? "" : " btp-indet")} style={det ? { transform: `scaleX(${progress})` } : undefined} />
        </span>
        {det && <span className="btp-pct">{Math.round(progress! * 100)}%</span>}
      </span>
      <span className="sr-only" role="status">{state === "running" ? runningLabel : state === "done" ? doneLabel : ""}</span>
    </button>
  );
}
