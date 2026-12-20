export type DataMode = "demo" | "live";
export interface Envelope<T> {
  schema_version: string; status: "ok" | "error"; data_mode: DataMode; source: { name: string; kind?: string; license?: string; note?: string }[];
  issued_at: string | null; valid_at: string | null; units: Record<string, string>; data: T; warnings: string[];
}
export interface GroupRow { n_assets: number; n_exposed: number; total_value: number; exposed_value: number; district?: string; asset_type?: string }
export interface ExposureSummary {
  model: "raw" | "corrected"; threshold_mm: number; prob_cutoff: number; reporting_currency: string;
  total_asset_value: number; n_assets: number; n_exposed: number; exposed_value: number; probability_weighted_exposed_value: number;
  mean_forecast_sd_mm_exposed: number | null; n_without_forecast_coverage: number;
  by_district: GroupRow[]; by_category: GroupRow[]; by_period: { period: string; n_exposed: number; exposed_value: number }[];
}
export interface ExposureData {
  selected: ExposureSummary; disclaimer: string; resolution_note: string;
  raw_vs_corrected?: { raw: ExposureSummary; corrected: ExposureSummary; delta_exposed_value: number; delta_n_exposed: number };
  geojson?: GeoJSON.FeatureCollection;
}
export interface PriorityRow {
  asset_id: string; asset_name: string; district: string; rank: number | null; score: number; action: string; probability: number;
  asset_value: number; explanation: string; contributions: Record<string, number>;
}
export interface PrioritizeData { ranking: PriorityRow[]; crews: number; caveat: string; raw_vs_corrected?: { act_first_raw: string[]; act_first_corrected: string[]; selection_differs: boolean } }
export interface ScenarioData {
  hypothetical: true; label: string; name: string; baseline: ExposureSummary; scenario: ExposureSummary;
  differences: { delta_n_exposed: number; delta_exposed_value: number; newly_exposed: string[]; no_longer_exposed: string[] };
}
export interface DashboardInput { exposure?: ExposureData; prioritize?: PrioritizeData; scenarios?: ScenarioData[]; sources: Envelope<unknown>["source"]; dataMode: DataMode }
