"use client";
import { useEffect, useRef, useState } from "react";
import type { RiskSlotProps } from "@/contracts/types";
import { ButtonToProgress, NumberOdometer, SkeletonBar, SkeletonHandoff } from "@/interactions";
import { Icon } from "./Icons";

export default function RiskPanel({ data, loading, mode, open, onOpenChange, rainAdjustPct, onRainAdjustChange, onRunScenario }: RiskSlotProps) {
  const [st, setSt] = useState<"idle" | "running" | "done">("idle");
  const [prog, setProg] = useState<number | null>(null);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
  const run = async () => {
    setSt("running"); setProg(null);
    if (onRunScenario) { try { await onRunScenario(rainAdjustPct); } catch { setSt("idle"); return; } }
    else { await sleep(500); for (let p = 0.15; p < 1.01 && alive.current; p += 0.17) { setProg(Math.min(1, p)); await sleep(200); } }
    if (!alive.current) return;
    setSt("done"); setProg(1);
    setTimeout(() => { if (alive.current) { setSt("idle"); setProg(null); } }, 1600);
  };
  const exp = mode === "raw" ? data.exposedRaw : data.exposedCorrected;
  const w = (v: number) => `${Math.min(100, (v / data.totalAssetValue) * 100 * 4)}%`; // bars use 4x scale for legibility
  const cur = data.currency;
  return (
    <section className="panel risk" data-open={open} aria-label="Financial risk">
      <header className="panel-h">
        <h2>Financial risk</h2>
        {data.isFixture && <span className="chip warn">Demo fixtures</span>}
        <button type="button" className="icon-btn" aria-expanded={open} aria-label={open ? "Collapse risk panel" : "Expand risk panel"} onClick={() => onOpenChange(!open)}>
          <span className="rot" data-open={open}><Icon n="down" /></span>
        </button>
      </header>
      <div className="collapse" data-open={open}><div className="collapse-in">
        <SkeletonHandoff loading={loading} skeleton={<div className="wx-sk"><SkeletonBar w="60%" h={28} /><SkeletonBar /><SkeletonBar w="80%" /></div>}>
          <dl className="risk-tot">
            <div><dt>Total asset value</dt><dd><NumberOdometer value={data.totalAssetValue} prefix={cur} unit={data.unit} digits={1} /></dd></div>
            <div><dt>Exposed, {mode}</dt><dd><NumberOdometer value={exp} prefix={cur} unit={data.unit} digits={1} /></dd></div>
          </dl>
          <div className="bars" aria-label="Raw versus corrected exposure">
            {(["raw", "corrected"] as const).map((k) => {
              const v = k === "raw" ? data.exposedRaw : data.exposedCorrected;
              return <div key={k} className="bar-row" data-active={mode === k}><span>{k === "raw" ? "Raw" : "Corrected"}</span>
                <span className="bar"><span className="bar-fill ui" style={{ width: w(v) }} /></span><span className="num">{cur}{v.toFixed(1)}</span></div>;
            })}
          </div>
          <h3 className="sub">Affected locations, {data.locations.length}</h3>
          <ul className="risk-list">
            {data.locations.map((l) => (
              <li key={l.name}><span className="prio" data-p={l.priority}>{l.priority}</span><span className="grow">{l.name}</span>
                <span className="num">{cur}{(mode === "raw" ? l.exposedRaw : l.exposedCorrected).toFixed(1)}</span></li>
            ))}
          </ul>
        </SkeletonHandoff>
        <label className="adj"><span>Hypothetical rainfall adjustment <b className="num">{rainAdjustPct > 0 ? "+" : ""}{rainAdjustPct}%</b></span>
          <input type="range" min={-30} max={30} step={5} value={rainAdjustPct} onChange={(e) => onRainAdjustChange(Number(e.target.value))} /></label>
        <p className="muted small">Hypothetical sensitivity test. Exposed asset value does not represent loss.</p>
        <ButtonToProgress label="Run scenario" runningLabel="Running scenario" doneLabel="Scenario ready" state={st} progress={prog} onClick={run} />
      </div></div>
    </section>
  );
}
