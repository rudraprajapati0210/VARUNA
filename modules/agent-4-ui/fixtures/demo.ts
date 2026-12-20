/** DEMONSTRATION FIXTURES ONLY. Not real weather or financial data. */
import type { DailyForecast, LayerId, LayerState, Place, RiskSummary, TimelineState, WeatherSnapshot } from "@/contracts/types";

export const PLACES: Place[] = [
  { id: "ahmedabad", name: "Ahmedabad", region: "Gujarat, India", latitude: 23.0225, longitude: 72.5714 },
  { id: "mumbai", name: "Mumbai", region: "Maharashtra, India", latitude: 19.076, longitude: 72.8777 },
  { id: "chennai", name: "Chennai", region: "Tamil Nadu, India", latitude: 13.0827, longitude: 80.2707 },
  { id: "dhaka", name: "Dhaka", region: "Bangladesh", latitude: 23.8103, longitude: 90.4125 },
  { id: "jakarta", name: "Jakarta", region: "Indonesia", latitude: -6.2088, longitude: 106.8456 },
  { id: "lagos", name: "Lagos", region: "Nigeria", latitude: 6.5244, longitude: 3.3792 },
  { id: "rotterdam", name: "Rotterdam", region: "Netherlands", latitude: 51.9244, longitude: 4.4777 },
  { id: "houston", name: "Houston", region: "Texas, United States", latitude: 29.7604, longitude: -95.3698 },
];
export const DEFAULT_LAYERS: LayerState[] = [
  { id: "rainfall", label: "Rainfall", enabled: true },
  { id: "temperature", label: "Temperature", enabled: false },
  { id: "wind", label: "Wind", enabled: false },
  { id: "cloud", label: "Cloud cover", enabled: false },
];
/** Rain and temperature swatches use weather data colors; others stay neutral. */
export const LAYER_SWATCH: Record<LayerId, string> = {
  rainfall: "var(--wx-rain-2)", temperature: "var(--wx-temp-hot)", wind: "var(--muted)", cloud: "var(--muted)",
};
export const TIMELINE: TimelineState = { min: "2026-11-18", max: "2026-12-21", now: "2026-12-18", value: "2026-12-18" };

export const daysBetween = (a: string, b: string) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5);
export const addDays = (iso: string, n: number) => new Date(Date.parse(iso) + n * 864e5).toISOString().slice(0, 10);
const hash = (s: string) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 9973, 7);
const r1 = (n: number) => Math.round(n * 10) / 10;
const WD = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

export function demoWeather(place: Place, dateISO: string): WeatherSnapshot {
  const h = hash(place.id);
  const day = (iso: string): DailyForecast => {
    const o = daysBetween(TIMELINE.now, iso);
    const raw = Math.max(0, r1((h % 40) / 2 + 7 * Math.sin(o / 2 + h)));
    return {
      label: `${WD[new Date(iso).getUTCDay()]} ${iso.slice(8)}`,
      tempC: r1(12 + (h % 18) + 2 * Math.sin(o / 3)), rawMm: raw, correctedMm: r1(raw * (0.8 + (h % 7) / 20)),
    };
  };
  const today = day(dateISO);
  return {
    location: place, temperatureC: today.tempC, rainfallMm: today.rawMm, humidityPct: 48 + (h % 40),
    windKph: r1(6 + (h % 25)), forecastTime: `${dateISO}T12:00:00Z`, rawRainMm: today.rawMm,
    correctedRainMm: today.correctedMm, uncertaintyMm: r1(1.5 + (h % 6) / 2), source: "fixture", isFixture: true,
    daily: Array.from({ length: 7 }, (_, i) => day(addDays(dateISO, i))),
  };
}

export function demoRisk(): RiskSummary {
  return {
    currency: "₹", unit: "Cr", totalAssetValue: 1842.0, exposedRaw: 412.6, exposedCorrected: 318.4, isFixture: true,
    locations: [
      { name: "Sanand logistics hub", priority: "high", value: 540, exposedRaw: 168.2, exposedCorrected: 121.5 },
      { name: "Dholera plant", priority: "high", value: 610, exposedRaw: 112.4, exposedCorrected: 96.8 },
      { name: "Vatva warehouse", priority: "medium", value: 322, exposedRaw: 84.0, exposedCorrected: 61.3 },
      { name: "Bavla depot", priority: "low", value: 370, exposedRaw: 48.0, exposedCorrected: 38.8 },
    ],
  };
}
