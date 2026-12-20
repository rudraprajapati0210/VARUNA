"""Exact station windows only. Unverified matches never enter model training."""

import json
from datetime import datetime

from providers.cached import db


def matches():
    with db() as c:
        for (payload,) in c.execute("SELECT payload FROM station"):
            obs = json.loads(payload)
            if obs["rain"] is None:
                continue
            stamp = (
                datetime.fromisoformat(obs["observed_at"])
                .isoformat()
                .replace("+00:00", "Z")
            )
            for fid, raw in c.execute(
                "SELECT id,payload FROM archive WHERE location=? AND end=? AND h=?",
                (f"{obs['lat']},{obs['lon']}", stamp, obs["period_h"]),
            ):
                pred = json.loads(raw)
                if pred["rain"] is not None and datetime.fromisoformat(
                    pred["retrieved_at"]
                ) < datetime.fromisoformat(stamp):
                    yield {
                        "forecast_id": fid,
                        "station": obs["station_id"],
                        "valid_at": stamp,
                        "unverified_error_mm": pred["rain"] - obs["rain"],
                    }


if __name__ == "__main__":
    for row in matches():
        print(json.dumps(row))
