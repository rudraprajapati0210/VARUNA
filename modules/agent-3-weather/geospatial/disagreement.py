"""Adapter for independent forecasts with known cycles, canonical UTC windows."""

from providers.base import Failure

from .layers import layer


def compare(left, right):
    def index(rows):
        result = {}
        for r in rows:
            key = tuple(
                r.get(k)
                for k in [
                    "lat",
                    "lon",
                    "issued_at",
                    "valid_at",
                    "lead_h",
                    "period_h",
                    "resolution",
                ]
            )
            if None in key or r.get("rain") is None:
                continue
            if key in result:
                raise Failure("duplicate")
            result[key] = r
        return result

    a, b = index(left), index(right)
    points = []
    for k in a.keys() & b.keys():
        x, y = a[k], b[k]
        if x["source"] == y["source"]:
            continue
        points.append(
            dict(
                x,
                source=[x["source"], y["source"]],
                values=[x["rain"], y["rain"]],
                delta=abs(x["rain"] - y["rain"]),
            )
        )
    if not points:
        raise Failure("No compatible forecast cycles")
    points.sort(key=lambda r: -r["delta"])
    result = layer(points, "delta", "forecast")
    for f, r in zip(result["features"], points):
        f["properties"]["values_mm"] = r["values"]
    result["quality"].append("Absolute spread only, not an error probability")
    return result
