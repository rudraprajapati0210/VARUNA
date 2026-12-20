"use client";
import type { DataSource, ForecastMode, LayerState, OperatingMode, Place, ThemeName } from "@/contracts/types";
import { LAYER_SWATCH } from "@/fixtures/demo";
import { DeleteCollapse, DragLift, HoldToConfirm, OriginAwarePopover, SearchExpand, TextDecoder, ToggleSquash } from "@/interactions";
import { Icon } from "./Icons";

const SRC: Record<DataSource, string> = { openweather: "OpenWeather", "open-meteo": "Open-Meteo fallback", fixture: "Demo fixtures" };
const MODE: Record<OperatingMode, string> = { live: "Live", fallback: "Fallback", demo: "Demo" };

export interface NavProps {
  places: Place[]; onPlaceSelect: (p: Place) => void;
  layers: LayerState[]; onLayersChange: (l: LayerState[]) => void;
  saved: Place[]; onSavedRemove: (id: string) => void; onSavedClear: () => void;
  theme: ThemeName; onThemeToggle: (el: HTMLElement | null) => void;
  dataSource: DataSource; operatingMode: OperatingMode;
  riskOpen: boolean; onRiskToggle: () => void; chatOpen: boolean; onChatToggle: () => void; sheetOpen: boolean;
}

export default function NavigationBar(p: NavProps) {
  return (
    <>
      <header className="nav">
        <TextDecoder as="h1" text="VARUNA" className="brand" />
        <SearchExpand places={p.places} onSelect={p.onPlaceSelect} />
        <OriginAwarePopover label="Weather layers" trigger={<><Icon n="layers" /><span className="hide-sm">Layers</span></>}>
          <h2 className="pop-t">Weather layers</h2>
          <p className="muted small">Drag a handle, or focus it and use arrow keys, to change draw order. Top is drawn last.</p>
          <DragLift items={p.layers} label="Layer order" itemName={(l) => l.label} onChange={p.onLayersChange}
            renderItem={(l) => <ToggleSquash label={l.label} swatch={LAYER_SWATCH[l.id]} checked={l.enabled}
              onChange={(v) => p.onLayersChange(p.layers.map((x) => (x.id === l.id ? { ...x, enabled: v } : x)))} />} />
        </OriginAwarePopover>
        <OriginAwarePopover label="Saved locations" trigger={<><Icon n="bookmark" /><span className="hide-sm">Saved</span><span className="count">{p.saved.length}</span></>}>
          {(close) => (<>
            <h2 className="pop-t">Saved locations</h2>
            {p.saved.length === 0 && <p className="muted small">Nothing saved. Use the heart on the weather panel.</p>}
            {p.saved.map((s) => (
              <DeleteCollapse key={s.id} removeLabel={`Remove ${s.name}`} onRemoved={() => p.onSavedRemove(s.id)}>
                <button type="button" className="saved-pick" onClick={() => { p.onPlaceSelect(s); close(); }}>
                  <span>{s.name}</span><span className="muted small">{s.region}</span>
                </button>
              </DeleteCollapse>
            ))}
            {p.saved.length > 0 && <div className="pop-foot"><HoldToConfirm onConfirm={p.onSavedClear} onFallback={() => { if (window.confirm("Clear all saved locations?")) p.onSavedClear(); }}>Clear all</HoldToConfirm></div>}
          </>)}
        </OriginAwarePopover>
        <button type="button" className="icon-btn" data-theme-btn aria-label={`Switch to ${p.theme === "dark" ? "light" : "dark"} theme`}
          onClick={(e) => p.onThemeToggle(e.currentTarget)}><Icon n={p.theme === "dark" ? "sun" : "moon"} /></button>
      </header>
      <div className="dock" data-sheet={p.sheetOpen}>
        <div className="status" role="status" aria-label="Data source and mode">
          <span className="chip"><i className="dot" data-mode={p.operatingMode} />{SRC[p.dataSource]}</span>
          <span className="chip">{MODE[p.operatingMode]}</span>
        </div>
        <button type="button" className="icon-btn dock-btn" aria-pressed={p.riskOpen} aria-label="Financial risk panel" onClick={p.onRiskToggle}><Icon n="risk" /></button>
        <button type="button" className="icon-btn dock-btn" aria-pressed={p.chatOpen} aria-label="Chat assistant" onClick={p.onChatToggle}><Icon n="chat" /></button>
      </div>
    </>
  );
}
