import type { CSSProperties } from "react";
import type { DashboardInput, ExposureSummary, GroupRow } from "../types";
import { tokenStyle } from "../tokens";
import { Odometer } from "./Odometer";
import { DragLift } from "./DragLift";
import { DepthCarousel } from "./DepthCarousel";
import { SkeletonHandoff } from "./SkeletonHandoff";

const crore = (v: number) => (v / 1e7).toFixed(2);   // INR crore (1 crore = 10^7); reporting currency shown alongside
const panel: CSSProperties = { background: "var(--rk-panel)", border: "1px solid var(--rk-line)", borderRadius: "var(--rk-radius)", padding: 16 };

function Bars({ rows, nameKey }: { rows: GroupRow[]; nameKey: "district" | "asset_type" }) {
  const max = Math.max(1, ...rows.map((r) => r.exposed_value));
  return <div>{rows.filter((r) => r.n_exposed > 0).map((r) => (
    <div key={String(r[nameKey])} style={{ margin: "6px 0" }}>
      <div style={{ display: "flex", justifyContent: "space-between" }}><span>{String(r[nameKey]).replace(/_/g, " ")}</span><span>{r.n_exposed}/{r.n_assets} assets, {crore(r.exposed_value)} cr</span></div>
      <div style={{ height: 8, background: "var(--rk-line)", borderRadius: 4 }}><div style={{ height: 8, width: `${(r.exposed_value / max) * 100}%`, background: "var(--rk-accent)", borderRadius: 4 }} /></div>
    </div>))}</div>;
}

function Compare({ raw, cor, cur }: { raw: ExposureSummary; cor: ExposureSummary; cur: string }) {
  const max = Math.max(raw.exposed_value, cor.exposed_value, 1);
  const row = (l: string, s: ExposureSummary) => (
    <div style={{ margin: "8px 0" }}><div>{l}: {s.n_exposed} assets, {cur} {crore(s.exposed_value)} crore exposed</div>
      <div style={{ height: 10, background: "var(--rk-line)", borderRadius: 5 }}><div style={{ height: 10, width: `${(s.exposed_value / max) * 100}%`, background: l === "Raw" ? "var(--rk-warn)" : "var(--rk-accent)", borderRadius: 5 }} /></div></div>);
  return <div>{row("Raw", raw)}{row("Corrected", cor)}</div>;
}

export interface RiskDashboardProps { input: DashboardInput | null; loading?: boolean; error?: string | null; onSelectAsset?: (assetId: string) => void }

export function RiskDashboard({ input, loading = false, error = null, onSelectAsset }: RiskDashboardProps) {
  const e = input?.exposure; const s = e?.selected; const cur = s?.reporting_currency ?? "INR";
  return (
    <div style={{ ...tokenStyle, fontFamily: "var(--rk-font)", color: "var(--rk-ink)", background: "var(--rk-paper)", padding: 16, display: "grid", gap: 16 }}>
      <div role="note" style={{ ...panel, borderLeft: "4px solid var(--rk-warn)" }}>
        <strong>Exposure is not loss.</strong> Exposed asset value is the value of assets where the forecast meets the rainfall criterion. It is not expected, estimated or realised financial loss.
        {input?.dataMode === "demo" && <> <strong>Demo data:</strong> synthetic forecast and fictional assets.</>}
      </div>
      {error && <div role="alert" style={{ ...panel, borderLeft: "4px solid var(--rk-danger)" }}>Could not load risk data: {error}. Check that the risk API is running and the portfolio exists.</div>}
      <SkeletonHandoff ready={!loading && !!s} lines={4} height={28}>
        {s && e && <div style={{ display: "grid", gap: 16 }}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(200px,1fr))", gap: 12 }}>
            <div style={panel}>Total asset value<div style={{ fontSize: 26 }}>{cur} <Odometer value={s.total_asset_value / 1e7} format={(v) => v.toFixed(2)} label="Total asset value in crore" /> cr</div></div>
            <div style={panel}>Exposed assets<div style={{ fontSize: 26 }}><Odometer value={s.n_exposed} label="Exposed assets" /> of {s.n_assets}</div></div>
            <div style={panel}>Exposed asset value<div style={{ fontSize: 26 }}>{cur} <Odometer value={s.exposed_value / 1e7} format={(v) => v.toFixed(2)} label="Exposed asset value in crore" /> cr</div></div>
            <div style={panel}>Forecast uncertainty at exposed assets<div style={{ fontSize: 26 }}>{s.mean_forecast_sd_mm_exposed != null ? `±${s.mean_forecast_sd_mm_exposed.toFixed(0)} mm` : "n/a"}</div><small>mean standard deviation; rainfall criterion {s.threshold_mm} mm per 24 h</small></div>
          </div>
          {e.raw_vs_corrected && <div style={panel}><strong>Raw versus corrected forecast</strong><Compare raw={e.raw_vs_corrected.raw} cor={e.raw_vs_corrected.corrected} cur={cur} /></div>}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(280px,1fr))", gap: 12 }}>
            <div style={panel}><strong>Regional exposure</strong><Bars rows={s.by_district} nameKey="district" /></div>
            <div style={panel}><strong>Exposure by asset category</strong><Bars rows={s.by_category} nameKey="asset_type" /></div>
          </div>
          {input?.prioritize && <DragLift title={`High-priority locations (${input.prioritize.crews} crew${input.prioritize.crews === 1 ? "" : "s"})`}>
            {input.prioritize.ranking.filter((r) => r.rank !== null).slice(0, 8).map((r) => (
              <button key={r.asset_id} type="button" onClick={() => onSelectAsset?.(r.asset_id)} style={{ all: "unset", display: "block", cursor: "pointer", padding: "8px 0", borderBottom: "1px solid var(--rk-line)", width: "100%" }}>
                <strong>#{r.rank} {r.asset_name}</strong> ({r.district}), score {r.score}, {r.action === "act_first" ? "act first" : "monitor"}<br /><small>{r.explanation}</small></button>))}
            <small>{input.prioritize.caveat}</small></DragLift>}
          {input?.scenarios?.length ? <div style={panel}><strong>Scenario differences (hypothetical)</strong>
            <DepthCarousel label="Scenarios" items={input.scenarios.map((sc) => ({ key: sc.name, node: (<div><strong>{sc.name}</strong><p>{sc.label}</p>
              <p>Exposed assets {sc.baseline.n_exposed} to {sc.scenario.n_exposed} ({sc.differences.delta_n_exposed >= 0 ? "+" : ""}{sc.differences.delta_n_exposed}); exposed value change {cur} {(sc.differences.delta_exposed_value / 1e7).toFixed(2)} crore.</p>
              {sc.differences.newly_exposed.length > 0 && <small>Newly exposed: {sc.differences.newly_exposed.join(", ")}</small>}</div>) }))} /></div> : null}
          <div style={panel}><strong>Data sources</strong><ul>{(input?.sources ?? []).map((d) => <li key={d.name}>{d.name}{d.kind ? ` (${d.kind})` : ""}{d.note ? `: ${d.note}` : ""}</li>)}</ul><small>{e.resolution_note}</small></div>
        </div>}
      </SkeletonHandoff>
    </div>);
}
