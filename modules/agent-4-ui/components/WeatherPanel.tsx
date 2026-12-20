"use client";
import { useState } from "react";
import type { WeatherSlotProps } from "@/contracts/types";
import { CarouselDepth, LiquidHeart, MagneticButton, NumberOdometer, SkeletonBar, SkeletonHandoff, TapPillGlide, VelocityTilt } from "@/interactions";
import { Icon } from "./Icons";

const tempColor = (t: number) => {
  const k = Math.max(0, Math.min(1, (t - 5) / 35));
  return k < 0.5 ? `color-mix(in srgb, var(--wx-temp-mid) ${k * 200}%, var(--wx-temp-cold))` : `color-mix(in srgb, var(--wx-temp-hot) ${(k - 0.5) * 200}%, var(--wx-temp-mid))`;
};
const pct = (mm: number) => `${Math.min(100, (mm / 60) * 100)}%`;
const SRC = { openweather: "OpenWeather", "open-meteo": "Open-Meteo (fallback)", fixture: "Demo fixture" } as const;

export default function WeatherPanel({ data, loading, mode, onModeChange, saved, onToggleSave, onAsk }: WeatherSlotProps) {
  const [open, setOpen] = useState(false);
  const rain = mode === "raw" ? data.rawRainMm : data.correctedRainMm;
  const when = new Date(data.forecastTime).toLocaleString("en-GB", { timeZone: "UTC", dateStyle: "medium", timeStyle: "short" }) + " UTC";
  const u = data.uncertaintyMm;
  return (
    <VelocityTilt className="panel wx" max={1.6}>
      <header className="panel-h">
        <div>
          <h2>{data.location.name}</h2>
          <p className="muted small">{data.location.region}, {data.location.latitude.toFixed(2)}°, {data.location.longitude.toFixed(2)}°</p>
        </div>
        <LiquidHeart saved={saved} onToggle={onToggleSave} label={saved ? `Remove ${data.location.name} from saved` : `Save ${data.location.name}`} />
      </header>
      <TapPillGlide label="Rainfall forecast" value={mode} onChange={onModeChange} options={[{ id: "raw", label: "Raw" }, { id: "corrected", label: "AI-corrected" }]} />
      <SkeletonHandoff loading={loading} skeleton={<div className="wx-sk"><SkeletonBar w="45%" h={40} /><SkeletonBar w="70%" /><SkeletonBar w="55%" /></div>}>
        <div className="wx-main">
          <div className="wx-temp"><NumberOdometer value={data.temperatureC} unit="°C" digits={1} /></div>
          <div className="wx-rain"><span className="muted small">Rainfall, {mode}</span><NumberOdometer value={rain} unit="mm" digits={1} /></div>
        </div>
      </SkeletonHandoff>
      <button type="button" className="btn small wx-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Hide details" : "Details"}<Icon n="down" size={14} /></button>
      <div className="wx-more" data-open={open}>
        <dl className="wx-grid">
          <div><dt>Humidity</dt><dd><NumberOdometer value={data.humidityPct} unit="%" /></dd></div>
          <div><dt>Wind</dt><dd><NumberOdometer value={data.windKph} unit="km/h" digits={1} /></dd></div>
          <div><dt>Forecast time</dt><dd className="wx-time">{when}</dd></div>
        </dl>
        <div className="bars" aria-label="Raw versus corrected rainfall forecast">
          {(["raw", "corrected"] as const).map((k) => {
            const v = k === "raw" ? data.rawRainMm : data.correctedRainMm;
            return (
              <div key={k} className="bar-row" data-active={mode === k}>
                <span>{k === "raw" ? "Raw" : "Corrected"}</span>
                <span className="bar"><span className="bar-fill" data-k={k} style={{ width: pct(v) }} />
                  {k === "corrected" && u != null && <span className="bar-band" style={{ left: pct(Math.max(0, v - u)), width: pct(Math.min(60, 2 * u)) }} />}
                </span>
                <span className="num">{v.toFixed(1)} mm</span>
              </div>
            );
          })}
          {u != null && <p className="muted small">Corrected uncertainty: plus or minus {u.toFixed(1)} mm (band on bar).</p>}
        </div>
        {data.daily && (
          <CarouselDepth label="Daily forecast" items={data.daily} cardWidth={88}
            renderCard={(d) => (
              <div className="dayc" style={{ borderTopColor: tempColor(d.tempC) }}>
                <span className="small muted">{d.label}</span><b>{Math.round(d.tempC)}°C</b>
                <span className="small">{(mode === "raw" ? d.rawMm : d.correctedMm).toFixed(1)} mm</span>
              </div>)} />
        )}
        <p className="muted small">Source: {SRC[data.source]}.{data.isFixture ? " Values are demonstration fixtures, not real weather." : ""}</p>
        <MagneticButton onClick={onAsk}>Ask about this place</MagneticButton>
      </div>
    </VelocityTilt>
  );
}
