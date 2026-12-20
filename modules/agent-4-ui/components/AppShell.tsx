"use client";
import { useEffect, useMemo, useState } from "react";
import { isFlyTo, makeFlyTo, type ForecastMode, type GlobeCommand, type LayerState, type Place, type ShellProps, type ThemeName } from "@/contracts/types";
import { DEFAULT_LAYERS, PLACES, TIMELINE, daysBetween, demoRisk, demoWeather } from "@/fixtures/demo";
import { setThemeWithWipe } from "@/interactions";
import { ChatPlaceholder, EarthPlaceholder } from "./IntegrationSlots";
import NavigationBar from "./NavigationBar";
import RiskPanel from "./RiskPanel";
import Timeline from "./Timeline";
import WeatherPanel from "./WeatherPanel";

const narrow = () => typeof window !== "undefined" && window.matchMedia("(max-width:719px)").matches;

function Legend({ layers }: { layers: LayerState[] }) {
  const on = (id: string) => layers.some((l) => l.id === id && l.enabled);
  if (!on("rainfall") && !on("temperature")) return null;
  return (
    <div className="legend panel" aria-label="Layer legend">
      {on("rainfall") && <div><span className="small">Rainfall, mm</span><i className="ramp" style={{ background: "linear-gradient(90deg,var(--wx-rain-0),var(--wx-rain-1),var(--wx-rain-2),var(--wx-rain-3),var(--wx-rain-4))" }} /><span className="ramp-l small muted"><span>0</span><span>60+</span></span></div>}
      {on("temperature") && <div><span className="small">Temperature, °C</span><i className="ramp" style={{ background: "linear-gradient(90deg,var(--wx-temp-cold),var(--wx-temp-mid),var(--wx-temp-hot))" }} /><span className="ramp-l small muted"><span>5</span><span>40</span></span></div>}
    </div>
  );
}

export default function AppShell(props: ShellProps) {
  const places = props.places ?? PLACES;
  const Earth = props.slots?.Earth ?? EarthPlaceholder, Chat = props.slots?.Chat ?? ChatPlaceholder;
  const Weather = props.slots?.Weather ?? WeatherPanel, Risk = props.slots?.Risk ?? RiskPanel, TL = props.slots?.Timeline ?? Timeline;

  const [place, setPlace] = useState<Place>(props.initialLocation ?? places[0]);
  const [layers, setLayers] = useState<LayerState[]>(props.initialLayers ?? DEFAULT_LAYERS);
  const [mode, setMode] = useState<ForecastMode>("raw");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0,10));
  const [theme, setTheme] = useState<ThemeName>(props.theme ?? "dark");
  const [riskOpen, setRiskOpen] = useState(false), [chatOpen, setChatOpen] = useState(false);
  const [saved, setSaved] = useState<Place[]>([places[1], places[3], places[6]].filter(Boolean));
  const [command, setCommand] = useState<GlobeCommand | null>(null);
  const [demoLoading, setDemoLoading] = useState(true);
  const [adj, setAdj] = useState(0);

  useEffect(() => { document.documentElement.dataset.theme = theme; if (!narrow()) setRiskOpen(true); /* eslint-disable-next-line */ }, []);
  useEffect(() => {
    const dateChange=(e:Event)=>setDate((e as CustomEvent<string>).detail);
    const pick=(e:Event)=>setPlace((e as CustomEvent<Place>).detail);
    window.addEventListener('varuna:date',dateChange);
    window.addEventListener('varuna:pick',pick);
    return ()=>{window.removeEventListener('varuna:date',dateChange);window.removeEventListener('varuna:pick',pick)};
  },[]);
  useEffect(() => { setDemoLoading(true); const t = setTimeout(() => setDemoLoading(false), 650); return () => clearTimeout(t); }, [place.id]);

  const weather = useMemo(() => props.weather ?? demoWeather(place, date), [props.weather, place, date]);
  const risk = useMemo(() => props.risk ?? demoRisk(), [props.risk]);
  const loading = props.weatherLoading ?? (props.weather ? false : demoLoading);

  const emit = (c: GlobeCommand) => { setCommand(c); props.onGlobeCommand?.(c); };
  const selectPlace = (p: Place) => { setPlace(p); props.onLocationSelect?.(p); emit(makeFlyTo(p)); };
  const onGlobe = (c: GlobeCommand) => {
    emit(c);
    if (isFlyTo(c)) {
      const { latitude: la, longitude: lo } = c.payload;
      const hit = places.find((p) => Math.abs(p.latitude - la) < 0.5 && Math.abs(p.longitude - lo) < 0.5);
      const p = hit ?? { id: `pt-${la.toFixed(2)}-${lo.toFixed(2)}`, name: "Map pin", region: "Selected point", latitude: la, longitude: lo };
      setPlace(p); props.onLocationSelect?.(p);
    }
  };
  const toggleTheme = (el: HTMLElement | null) => { const n: ThemeName = theme === "dark" ? "light" : "dark"; setThemeWithWipe(n, el); setTheme(n); props.onThemeChange?.(n); };
  const openRisk = (v: boolean) => { setRiskOpen(v); props.onRiskVisibilityChange?.(v); if (v && narrow()) setChatOpen(false); };
  const openChat = (v: boolean) => { setChatOpen(v); if (v && narrow()) { setRiskOpen(false); props.onRiskVisibilityChange?.(false); } };
  const isSaved = saved.some((s) => s.id === place.id);
  const today = new Date().toISOString().slice(0,10);
  const tl = date.startsWith("2024-08") ? {min:"2024-08-15",max:"2024-08-31",now:"2024-08-26",value:date} : {...TIMELINE,min:today,now:today,max:new Date(Date.parse(today)+3*86400000).toISOString().slice(0,10),value:date};
  void daysBetween;

  return (
    <div className="shell" data-sheet={riskOpen || chatOpen}>
      <div className="stage"><Earth theme={theme} location={place} layers={layers} forecastMode={mode} timeISO={date} command={command} /></div>
      <NavigationBar places={places} onPlaceSelect={selectPlace} layers={layers}
        onLayersChange={(l) => { setLayers(l); props.onLayersChange?.(l); }}
        saved={saved} onSavedRemove={(id) => setSaved((s) => s.filter((x) => x.id !== id))} onSavedClear={() => setSaved([])}
        theme={theme} onThemeToggle={toggleTheme} dataSource={props.dataSource ?? "fixture"} operatingMode={props.operatingMode ?? "demo"}
        riskOpen={riskOpen} onRiskToggle={() => openRisk(!riskOpen)} chatOpen={chatOpen} onChatToggle={() => openChat(!chatOpen)} sheetOpen={riskOpen || chatOpen} />
      <aside className="left">
        <Weather timeISO={date} data={weather} loading={loading} mode={mode} onModeChange={(m) => { setMode(m); props.onForecastModeChange?.(m); }}
          saved={isSaved} onToggleSave={() => setSaved((s) => (isSaved ? s.filter((x) => x.id !== place.id) : [...s, place]))} onAsk={() => openChat(true)} />
      </aside>
      <div className="rail" data-chat-open={chatOpen}>
        <Risk data={risk} loading={loading} mode={mode} open={riskOpen} onOpenChange={openRisk} rainAdjustPct={adj}
          onRainAdjustChange={(v) => { setAdj(v); props.onRainAdjustChange?.(v); }} onRunScenario={props.onRunScenario} />
        <Chat timeISO={date} open={chatOpen} onOpenChange={openChat} location={place} onGlobeCommand={onGlobe} />
      </div>
      <Legend layers={layers} />
      <TL state={tl} onChange={(iso) => { setDate(iso); props.onTimelineChange?.(iso); }} />
    </div>
  );
}
