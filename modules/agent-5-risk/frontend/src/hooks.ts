import { useCallback, useEffect, useRef, useState } from "react";
import type { RiskClient } from "./api";
import type { DashboardInput, Envelope } from "./types";

export interface AsyncState<T> { data: T | null; loading: boolean; error: string | null }

/** Generic integration hook: run any client call, abort stale requests, expose loading/error. */
export function useRiskQuery<T>(run: (signal: AbortSignal) => Promise<Envelope<T>>, deps: unknown[]) {
  const [s, set] = useState<AsyncState<Envelope<T>>>({ data: null, loading: true, error: null });
  const tick = useRef(0);
  const reload = useCallback(() => {
    const id = ++tick.current; const ac = new AbortController();
    set((p) => ({ ...p, loading: true, error: null }));
    run(ac.signal).then((d) => { if (id === tick.current) set({ data: d, loading: false, error: null }); })
      .catch((e: Error) => { if (id === tick.current && e.name !== "AbortError") set((p) => ({ ...p, loading: false, error: e.message })); });
    return () => ac.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => reload(), [reload]);
  return { ...s, reload };
}

/** Loads everything the dashboard needs in one hook. */
export function useRiskDashboard(client: RiskClient, params: { portfolio_id: string; threshold_mm?: number; crews?: number; rainfallChangePct?: number }) {
  const [state, set] = useState<{ input: DashboardInput | null; loading: boolean; error: string | null }>({ input: null, loading: true, error: null });
  useEffect(() => {
    const ac = new AbortController(); set((p) => ({ ...p, loading: true, error: null }));
    const base = { portfolio_id: params.portfolio_id, threshold_mm: params.threshold_mm ?? 64.5 };
    Promise.all([client.exposure({ ...base, include_geojson: false }, ac.signal), client.prioritize({ ...base, crews: params.crews ?? 1 }, ac.signal),
      client.scenario({ ...base, rainfall_change_pct: params.rainfallChangePct ?? 30, crews: params.crews ?? 1 }, ac.signal)])
      .then(([e, p, sc]) => set({ loading: false, error: null, input: { exposure: e.data, prioritize: p.data, scenarios: [sc.data], sources: e.source, dataMode: e.data_mode } }))
      .catch((er: Error) => { if (er.name !== "AbortError") set({ input: null, loading: false, error: er.message }); });
    return () => ac.abort();
  }, [client, params.portfolio_id, params.threshold_mm, params.crews, params.rainfallChangePct]);
  return state;
}

export function usePrefersReducedMotion() {
  const [r, set] = useState(() => typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches);
  useEffect(() => { if (typeof matchMedia === "undefined") return; const m = matchMedia("(prefers-reduced-motion: reduce)"); const h = () => set(m.matches); m.addEventListener("change", h); return () => m.removeEventListener("change", h); }, []);
  return r;
}
