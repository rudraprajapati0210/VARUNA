import json
from functools import lru_cache
from pathlib import Path

from regimes.rules import explain

from .base import Failure, Provider


@lru_cache
def read(name):
    return json.loads(
        (
            Path(__file__).resolve().parents[1] / "fixtures" / (name + ".json")
        ).read_text()
    )


class HistoricalWeatherProvider(Provider):
    def grid(self, date):
        rows = [r for r in read("replay") if r["issued_at"][:10] == str(date)]
        if not rows:
            raise Failure("Outside replay dates")
        return rows

    async def fetch(self, kind, lat, lon, date):
        row = min(
            self.grid(date), key=lambda r: (lat - r["lat"]) ** 2 + (lon - r["lon"]) ** 2
        )
        if abs(lat - row["lat"]) > 0.25 or abs(lon - row["lon"]) > 0.25:
            raise Failure("Outside replay footprint")
        r = read("metrics")
        return dict(
            row,
            forecast_id=f"{r['version']}/{date}/{row['lat']}/{row['lon']}",
            model_version=r["version"],
            resolution="0.25 degree, sampled every 0.5 degree",
            period_h=24,
            regime_evidence=explain(row),
            delta=row["corrected"] - row["raw"],
            raw_error=row["raw"] - row["observed"],
            corrected_error=row["corrected"] - row["observed"],
            uncertainty={
                "method": "validation absolute residual q90, experimental",
                "coverage": r["coverage"],
                "lower": row["lower"],
                "upper": row["upper"],
                "p_heavy": row["p_heavy"],
                "threshold_mm": 64.5,
            },
            evidence={
                "training_residual_mm": r["training_residual_mm"],
                "global_importance": r["importance"],
                "association_only": True,
            },
            quality=[
                "Satellite estimate",
                "Retrospective only",
                "Cycle time, publication unknown",
            ],
        )
