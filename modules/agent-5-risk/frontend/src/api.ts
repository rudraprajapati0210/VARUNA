import type { Envelope, ExposureData, PrioritizeData, ScenarioData } from "./types";
export interface ClientOptions { baseUrl?: string; fetchImpl?: typeof fetch }
export function createRiskClient({ baseUrl = "/api/v1/risk", fetchImpl }: ClientOptions = {}) {
  const f = fetchImpl ?? ((...a: Parameters<typeof fetch>) => fetch(...a));
  async function post<T>(path: string, body: unknown, signal?: AbortSignal): Promise<Envelope<T>> {
    const r = await f(`${baseUrl}/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal });
    const j = await r.json(); if (!r.ok || j.status === "error") throw Object.assign(new Error(j?.data?.message ?? `HTTP ${r.status}`), { envelope: j });
    return j as Envelope<T>;
  }
  return {
    exposure: (b: object, s?: AbortSignal) => post<ExposureData>("exposure", b, s),
    prioritize: (b: object, s?: AbortSignal) => post<PrioritizeData>("prioritize", b, s),
    scenario: (b: object, s?: AbortSignal) => post<ScenarioData>("scenario", b, s),
    insurance: (b: object, s?: AbortSignal) => post<unknown>("insurance", b, s),
    stress: (b: object, s?: AbortSignal) => post<unknown>("stress-test", b, s),
    route: (b: object, s?: AbortSignal) => post<unknown>("route", b, s),
  };
}
export type RiskClient = ReturnType<typeof createRiskClient>;
