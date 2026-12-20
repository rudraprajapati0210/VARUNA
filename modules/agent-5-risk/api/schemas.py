"""Strict request schemas (extra fields forbidden) for the risk API."""
from __future__ import annotations
from typing import Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field

Model = Literal["raw", "corrected"]
Level = Literal["low", "medium", "high", "very_high"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Weights(Strict):
    probability: float = Field(0.35, ge=0); value: float = Field(0.20, ge=0); vulnerability: float = Field(0.20, ge=0)
    urgency: float = Field(0.10, ge=0); importance: float = Field(0.15, ge=0)


class Analysis(Strict):
    portfolio_id: str = Field("demo-gujarat-cotton", examples=["demo-gujarat-cotton"])
    threshold_mm: float = Field(64.5, gt=0, description="Rainfall criterion, mm per 24 h")
    prob_cutoff: float = Field(0.5, gt=0, le=1)
    model: Model = "corrected"
    reporting_currency: str = "INR"
    fx_rates: dict[str, float] = {}


class ExposureRequest(Analysis):
    compare_raw_corrected: bool = True
    anonymize: bool = False
    include_geojson: bool = True


class PrioritizeRequest(Analysis):
    crews: int = Field(1, ge=0, le=1000)
    weights: Weights = Weights()
    compare_raw_corrected: bool = True


class NewAsset(Strict):
    asset_id: str; asset_name: str; asset_type: str
    latitude: float = Field(ge=-90, le=90); longitude: float = Field(ge=-180, le=180)
    asset_value: float = Field(ge=0); currency: str = "INR"
    vulnerability: Level = "medium"; operational_importance: float = Field(3, ge=1, le=5)


class ScenarioRequest(Analysis):
    name: str = "What-if scenario"
    rainfall_change_pct: float = Field(0, gt=-100, le=500, examples=[30])
    scenario_threshold_mm: Optional[float] = Field(None, gt=0)
    scenario_model: Optional[Model] = None
    vulnerability_overrides: dict[str, Level] = Field({}, description="key: asset_id or 'type:<asset_type>'")
    additional_assets: list[NewAsset] = []
    crews: int = Field(1, ge=0, le=1000)
    scenario_crews: Optional[int] = Field(None, ge=0, le=1000)
    weights: Weights = Weights()
    anonymize: bool = False


class Region(Strict):
    type: Literal["districts", "bbox", "polygon"]
    districts: list[str] = []
    bbox: Optional[list[float]] = Field(None, min_length=4, max_length=4)
    geometry: Optional[dict] = None


class Contract(Strict):
    contract_id: str = "DEMO-001"
    trigger_mm: float = Field(100, gt=0)
    window_hours: Literal[24, 48, 72] = 48
    region: Region
    payout_amount: float = Field(ge=0); max_payout: float = Field(ge=0)
    payout_structure: Literal["step", "linear"] = "step"
    exit_mm: Optional[float] = None
    aggregation: Literal["mean", "max"] = "mean"
    min_stations: int = Field(1, ge=1)
    conditions: list[str] = []


class Observation(Strict):
    station_id: str; lat: float = Field(ge=-90, le=90); lon: float = Field(ge=-180, le=180); rainfall_mm: float = Field(ge=0)


class InsuranceRequest(Strict):
    portfolio_id: Optional[str] = "demo-gujarat-cotton"
    model: Model = "corrected"
    contract: Contract
    observations: list[Observation] = []
    period_correlation: float = Field(0.5, ge=0, le=1)


class StressRequest(Analysis):
    scale_pcts: list[float] = Field([0, 10, 20, 30], min_length=1, max_length=12)
    thresholds: Optional[list[float]] = Field(None, max_length=5)


class RouteRequest(Strict):
    route: dict
    threshold_mm: float = Field(64.5, gt=0); prob_cutoff: float = Field(0.5, gt=0, le=1)
    model: Model = "corrected"; spacing_km: float = Field(2.0, ge=0.5, le=25)
    duration_hours: float = Field(6.0, gt=0, le=72)
    departure_hours: list[float] = Field([0, 24, 48], min_length=1, max_length=12)
    rain_scale: float = Field(1.0, gt=0)


class ReportRequest(Analysis):
    format: Literal["csv", "html"] = "html"
    crews: int = Field(1, ge=0)
    rainfall_change_pct: Optional[float] = Field(None, description="Include a hypothetical scenario section")
