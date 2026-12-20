"""Weather adapters. The risk module never calls a forecast API directly: it
consumes a ForecastField through an adapter, so Agent 3 (forecast correction)
can be plugged in without changing the engine.

Forecast periods are 24 h ACCUMULATION INTERVALS (0-24, 24-48, 48-72 h), each
with a mean (mm) and a standard deviation (mm) for two data modes:
  raw        - uncorrected model output
  corrected  - bias/displacement-corrected output
"""
from __future__ import annotations
import json, os
from dataclasses import dataclass, field
import numpy as np
from geospatial.geo import bilinear

MODES = ("raw", "corrected")


@dataclass
class ForecastField:
    lats: np.ndarray
    lons: np.ndarray
    period_end_hours: list[int]
    mean: dict          # mode -> ndarray (P, nlat, nlon), mm per period
    sd: dict            # mode -> ndarray (P, nlat, nlon), mm
    issued_at: str
    data_mode: str      # "demo" | "live"
    sources: list = field(default_factory=list)
    resolution_deg: float = 0.25

    @property
    def period_start_hours(self):
        return [0] + self.period_end_hours[:-1]

    def at_points(self, mode, lat, lon):
        """Bilinear-interpolate mean and sd to points -> arrays (P, N); NaN outside grid."""
        if mode not in self.mean: raise KeyError(f"forecast mode '{mode}' unavailable")
        m = np.stack([bilinear(g, self.lats, self.lons, lat, lon) for g in self.mean[mode]])
        s = np.stack([bilinear(g, self.lats, self.lons, lat, lon) for g in self.sd[mode]])
        return m, s


class WeatherAdapter:
    def get_forecast(self) -> ForecastField: raise NotImplementedError


class MockWeatherAdapter(WeatherAdapter):
    """Deterministic SYNTHETIC monsoon-low scenario over Gujarat. Not a real forecast.
    'corrected' stands in for Agent 3 output; 'raw' is deliberately biased low and
    spatially displaced so the raw-vs-corrected comparison is demonstrable."""
    ISSUED_AT = os.environ.get("VARUNA_MOCK_ISSUED_AT", "2026-07-14T00:00:00Z")

    def get_forecast(self) -> ForecastField:
        lats = np.arange(20.0, 24.751, 0.25); lons = np.arange(68.0, 74.501, 0.25)
        LON, LAT = np.meshgrid(lons, lats)
        centres = [(21.6, 70.0), (22.2, 71.0), (22.8, 72.4)]
        peaks, sig = [95.0, 125.0, 75.0], [1.1, 1.3, 1.2]
        mean, sd = {"raw": [], "corrected": []}, {"raw": [], "corrected": []}
        for (cy, cx), pk, sg in zip(centres, peaks, sig):
            def blob(cy, cx, pk):
                d2 = (LAT - cy) ** 2 + ((LON - cx) * np.cos(np.radians(22))) ** 2
                return 4.0 + pk * np.exp(-d2 / (2 * sg ** 2))
            c = blob(cy, cx, pk); r = blob(cy + 0.2, cx - 0.5, pk * 0.78)
            mean["corrected"].append(c); sd["corrected"].append(3.0 + 0.22 * c)
            mean["raw"].append(r); sd["raw"].append(4.0 + 0.32 * r)
        return ForecastField(
            lats, lons, [24, 48, 72],
            {k: np.array(v) for k, v in mean.items()}, {k: np.array(v) for k, v in sd.items()},
            self.ISSUED_AT, "demo",
            [{"name": "VARUNA synthetic mock forecast", "kind": "synthetic",
              "license": "generated in-repo; no external data", "note": "NOT a real forecast"}])


class FileWeatherAdapter(WeatherAdapter):
    """Loads a JSON forecast grid (contract: contracts/forecast_grid.schema.json)."""
    def __init__(self, path): self.path = path

    def get_forecast(self) -> ForecastField:
        d = json.load(open(self.path))
        models = d["models"]
        return ForecastField(
            np.array(d["lats"], float), np.array(d["lons"], float), list(d["period_end_hours"]),
            {k: np.array(v["mean_mm"], float) for k, v in models.items()},
            {k: np.array(v["sd_mm"], float) for k, v in models.items()},
            d["issued_at"], d.get("data_mode", "live"), d.get("sources", []),
            float(d.get("resolution_deg", abs(d["lats"][1] - d["lats"][0]))))


def get_adapter() -> WeatherAdapter:
    p = os.environ.get("VARUNA_WEATHER_FILE")
    return FileWeatherAdapter(p) if p else MockWeatherAdapter()


def export_forecast_json(fc: ForecastField) -> dict:
    return {"issued_at": fc.issued_at, "data_mode": fc.data_mode, "resolution_deg": fc.resolution_deg,
            "lats": fc.lats.round(4).tolist(), "lons": fc.lons.round(4).tolist(),
            "period_end_hours": fc.period_end_hours, "sources": fc.sources,
            "models": {m: {"mean_mm": fc.mean[m].round(2).tolist(), "sd_mm": fc.sd[m].round(2).tolist()}
                       for m in fc.mean}}
