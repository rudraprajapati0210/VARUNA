/** Integration contracts for VARUNA UI. Mount real modules by implementing the *SlotProps below. */
export type ThemeName = "dark" | "light";
export type LayerId = "rainfall" | "temperature" | "wind" | "cloud";
export type ForecastMode = "raw" | "corrected";
export type DataSource = "openweather" | "open-meteo" | "fixture";
export type OperatingMode = "live" | "fallback" | "demo";

export interface Place { id: string; name: string; region: string; latitude: number; longitude: number }
export interface LayerState { id: LayerId; label: string; enabled: boolean }

export interface GlobeFlyTo {
  version: "1.0"; type: "globe.command"; request_id: string; action: "fly_to";
  payload: { latitude: number; longitude: number; altitude_m: number };
}
export interface GlobeGenericCommand {
  version: "1.0"; type: "globe.command"; request_id: string; action: string; payload: Record<string, unknown>;
}
export type GlobeCommand = GlobeFlyTo | GlobeGenericCommand;
export const isFlyTo = (c: GlobeCommand): c is GlobeFlyTo => c.action === "fly_to";
export function makeFlyTo(p: Pick<Place, "latitude" | "longitude">, altitude_m = 500000): GlobeFlyTo {
  return {
    version: "1.0", type: "globe.command",
    request_id: `ui-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`,
    action: "fly_to", payload: { latitude: p.latitude, longitude: p.longitude, altitude_m },
  };
}

export interface DailyForecast { label: string; tempC: number; rawMm: number; correctedMm: number }
export interface WeatherSnapshot {
  location: Place; temperatureC: number; rainfallMm: number; humidityPct: number; windKph: number;
  forecastTime: string; rawRainMm: number; correctedRainMm: number; uncertaintyMm?: number;
  source: DataSource; isFixture: boolean; daily?: DailyForecast[];
}
export interface RiskLocation {
  name: string; priority: "high" | "medium" | "low"; value: number; exposedRaw: number; exposedCorrected: number;
}
export interface RiskSummary {
  currency: string; unit: string; totalAssetValue: number; exposedRaw: number; exposedCorrected: number;
  locations: RiskLocation[]; isFixture: boolean;
}
/** ISO dates (YYYY-MM-DD). */
export interface TimelineState { min: string; max: string; now: string; value: string }

export interface EarthSlotProps {
  theme: ThemeName; location: Place; layers: LayerState[]; forecastMode: ForecastMode;
  timeISO: string; command: GlobeCommand | null;
}
export interface ChatSlotProps {
  timeISO?: string;
  open: boolean; onOpenChange: (open: boolean) => void; location: Place;
  onGlobeCommand: (cmd: GlobeCommand) => void;
}
export interface WeatherSlotProps {
  timeISO?: string;
  data: WeatherSnapshot; loading: boolean; mode: ForecastMode; onModeChange: (m: ForecastMode) => void;
  saved: boolean; onToggleSave: () => void; onAsk: () => void;
}
export interface RiskSlotProps {
  data: RiskSummary; loading: boolean; mode: ForecastMode; open: boolean; onOpenChange: (o: boolean) => void;
  rainAdjustPct: number; onRainAdjustChange: (pct: number) => void;
  onRunScenario?: (pct: number) => Promise<void> | void;
}
export interface TimelineSlotProps { state: TimelineState; onChange: (iso: string) => void }

export interface ShellSlots {
  Earth: React.ComponentType<EarthSlotProps>; Chat: React.ComponentType<ChatSlotProps>;
  Weather: React.ComponentType<WeatherSlotProps>; Risk: React.ComponentType<RiskSlotProps>;
  Timeline: React.ComponentType<TimelineSlotProps>;
}
export interface ShellProps {
  slots?: Partial<ShellSlots>;
  places?: Place[];
  initialLocation?: Place; initialLayers?: LayerState[]; theme?: ThemeName;
  /** Supply to replace fixtures. When omitted the shell uses demo fixtures. */
  weather?: WeatherSnapshot | null; weatherLoading?: boolean; risk?: RiskSummary | null;
  dataSource?: DataSource; operatingMode?: OperatingMode;
  onLocationSelect?: (p: Place) => void;
  onLayersChange?: (layers: LayerState[]) => void;
  onForecastModeChange?: (m: ForecastMode) => void;
  onTimelineChange?: (iso: string) => void;
  onThemeChange?: (t: ThemeName) => void;
  onGlobeCommand?: (cmd: GlobeCommand) => void;
  onRiskVisibilityChange?: (open: boolean) => void;
  onRainAdjustChange?: (pct: number) => void;
  onRunScenario?: (pct: number) => Promise<void> | void;
}
