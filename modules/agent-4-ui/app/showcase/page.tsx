"use client";
import { useRef, useState, type ReactNode } from "react";
import {
  ButtonToProgress, CarouselDepth, DeleteCollapse, DragLift, HoldToConfirm, LiquidHeart, MagneticButton, NumberOdometer,
  OriginAwarePopover, SearchExpand, SkeletonBar, SkeletonHandoff, TapPillGlide, TextDecoder, ToggleSquash, VelocityTilt, setThemeWithWipe,
} from "@/interactions";
import { DEFAULT_LAYERS, LAYER_SWATCH, PLACES } from "@/fixtures/demo";
import type { LayerState } from "@/contracts/types";

// All values on this page are DEMO FIXTURES.
const S = ({ n, t, children }: { n: number; t: string; children: ReactNode }) => (
  <section className="sc"><h2>{n}. {t}</h2>{children}</section>
);

export default function Showcase() {
  const [rain, setRain] = useState(true), [mode, setMode] = useState<"raw" | "corrected">("raw"), [saved, setSaved] = useState(false);
  const [mm, setMm] = useState(42), [dark, setDark] = useState(true), [loading, setLoading] = useState(true);
  const [layers, setLayers] = useState<LayerState[]>(DEFAULT_LAYERS), [picked, setPicked] = useState("none yet");
  const [rows, setRows] = useState(["Ahmedabad plant", "Surat depot", "Vadodara hub"]);
  const [st, setSt] = useState<"idle" | "running" | "done">("idle"), [prog, setProg] = useState<number | null>(null);
  const themeBtn = useRef<HTMLButtonElement>(null);
  const run = () => { setSt("running"); setProg(null); setTimeout(() => { setProg(0.6); setTimeout(() => { setProg(1); setSt("done"); setTimeout(() => { setSt("idle"); setProg(null); }, 1400); }, 700); }, 800); };
  const days = Array.from({ length: 7 }, (_, i) => ({ d: `Day ${i + 1}`, mm: [4.2, 12.8, 31.5, 18.0, 6.4, 0.8, 22.1][i] }));
  return (
    <main className="showcase">
      <h1>VARUNA UI showcase</h1>
      <p className="warn-t">Demo fixtures: values are not real weather data. <a href="/">Back to app</a></p>
      <div className="sc-grid">
        <S n={1} t="Toggle squash"><ToggleSquash label="Rainfall layer" swatch={LAYER_SWATCH.rainfall} checked={rain} onChange={setRain} /></S>
        <S n={2} t="Hold to confirm"><HoldToConfirm onConfirm={() => alert("Cleared (demo)")} onFallback={() => confirm("Clear all saved scenarios?") && alert("Cleared (demo)")}>Clear scenarios</HoldToConfirm></S>
        <S n={3} t="Magnetic button"><MagneticButton>Run analysis</MagneticButton></S>
        <S n={4} t="Tap pill glide"><TapPillGlide label="Forecast data" value={mode} onChange={setMode} options={[{ id: "raw", label: "Raw" }, { id: "corrected", label: "AI-corrected" }]} /></S>
        <S n={5} t="Skeleton handoff">
          <SkeletonHandoff loading={loading} skeleton={<div style={{ display: "grid", gap: 8 }}><SkeletonBar w="50%" h={28} /><SkeletonBar /></div>}>
            <div><NumberOdometer value={18.4} unit="mm" digits={1} /><p className="muted small">Loaded fixture value</p></div>
          </SkeletonHandoff>
          <button className="btn" onClick={() => setLoading(!loading)}>{loading ? "Show content" : "Show skeleton"}</button>
        </S>
        <S n={6} t="Button to progress"><ButtonToProgress label="Run scenario" state={st} progress={prog} onClick={run} /></S>
        <S n={7} t="Origin aware"><OriginAwarePopover label="Menu" trigger="Open menu" placement="bottom-start"><p className="small">Grows from the button that opened it.</p></OriginAwarePopover></S>
        <S n={8} t="Search expand"><div style={{ minHeight: 230 }}><SearchExpand places={PLACES} onSelect={(p) => setPicked(p.name)} /><p className="muted small">Selected: {picked}</p></div></S>
        <S n={9} t="Velocity tilt"><VelocityTilt className="panel" style={{ padding: 16 }} max={4}>Move the pointer across this card.</VelocityTilt></S>
        <S n={10} t="Liquid heart"><div style={{ display: "flex", gap: 8 }}><LiquidHeart saved={saved} label="Save location" onToggle={() => setSaved(!saved)} /><LiquidHeart saved={!saved} label="Save second location" onToggle={() => setSaved(!saved)} /></div></S>
        <S n={11} t="Dark mode wipe"><button ref={themeBtn} className="btn" onClick={() => { const n = dark ? "light" : "dark"; setDark(!dark); setThemeWithWipe(n, themeBtn.current); }}>Toggle theme</button></S>
        <S n={12} t="Number odometer"><p style={{ fontSize: 32, margin: 0 }}><NumberOdometer value={mm} unit="mm" digits={1} /></p><button className="btn" onClick={() => setMm(Math.round(((mm * 7919) % 3000)) / 10 + 0.3)}>New value</button></S>
        <S n={13} t="Text decoder"><TextDecoder as="h3" text="Climate intelligence" /></S>
        <S n={14} t="Drag lift"><DragLift items={layers} label="Layer order" itemName={(l) => l.label} onChange={setLayers} renderItem={(l) => <span>{l.label}</span>} /></S>
        <S n={15} t="Carousel depth"><CarouselDepth label="Forecast cards" items={days} renderCard={(d) => <div className="dayc"><span className="small muted">{d.d}</span><b>{d.mm} mm</b></div>} /></S>
        <S n={16} t="Delete collapse">{rows.map((r) => <DeleteCollapse key={r} removeLabel={`Remove ${r}`} onRemoved={() => setRows((x) => x.filter((y) => y !== r))}><span>{r}</span></DeleteCollapse>)}
          {rows.length === 0 && <button className="btn" onClick={() => setRows(["Ahmedabad plant", "Surat depot", "Vadodara hub"])}>Restore</button>}</S>
      </div>
    </main>
  );
}
