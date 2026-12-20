from .base import Failure, Provider, Weather, now, stamp


class OpenMeteoProvider(Provider):
    name = "openmeteo"

    async def fetch(self, kind, **args):
        if kind == "direct":
            d = await self.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                {"name": args["q"].split(",")[0], "count": 5, "countryCode": "IN"},
                kind,
            )
            return [
                {
                    "name": v["name"],
                    "lat": v["latitude"],
                    "lon": v["longitude"],
                    "state": v.get("admin1"),
                    "country": v.get("country_code"),
                }
                for v in d.get("results", [])
            ]
        if kind not in ("current", "forecast"):
            raise Failure("unsupported")
        current = kind == "current"
        group = "current" if current else "hourly"
        fields = "temperature_2m,relative_humidity_2m,pressure_msl,wind_speed_10m,wind_direction_10m,cloud_cover,rain,showers,weather_code"
        params = {
            "latitude": args["lat"],
            "longitude": args["lon"],
            "wind_speed_unit": "ms",
            "timeformat": "unixtime",
            "timezone": "UTC",
        }
        params[group] = fields if current else fields + ",precipitation_probability"
        if not current:
            params["forecast_hours"] = 120
        data = await self.get("https://api.open-meteo.com/v1/forecast", params, kind)
        u = data[group + "_units"]
        for k, v in {
            "temperature_2m": "°C",
            "rain": "mm",
            "showers": "mm",
            "wind_speed_10m": "m/s",
            "pressure_msl": "hPa",
            "relative_humidity_2m": "%",
            "cloud_cover": "%",
        }.items():
            if u[k] != v:
                raise Failure("unexpected units")
        h = data[group]
        rows = []
        for r in (
            [h] if current else [dict(zip(h, v)) for v in zip(*h.values(), strict=True)]
        ):
            p = r.get("precipitation_probability")
            rain = (
                None if None in (r["rain"], r["showers"]) else r["rain"] + r["showers"]
            )
            rows.append(
                Weather(
                    **args,
                    source=self.name,
                    valid_at=stamp(r["time"]),
                    temp=r["temperature_2m"],
                    wind=r["wind_speed_10m"],
                    direction=r["wind_direction_10m"],
                    humidity=r["relative_humidity_2m"],
                    pressure=r["pressure_msl"],
                    clouds=r["cloud_cover"],
                    rain=rain,
                    period_h=r["interval"] / 3600 if current else 1,
                    pop=None if p is None else p / 100,
                    condition=r["weather_code"],
                ).record("model current" if current else "operational")
            )
        return (
            rows
            if current
            else [
                r for r in rows if r["valid_at"] > now().strftime("%Y-%m-%dT%H:%M:%SZ")
            ]
        )
