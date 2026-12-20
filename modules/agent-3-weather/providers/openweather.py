import os
from typing import ClassVar

from .base import Failure, Provider, Weather, stamp


class OpenWeatherProvider(Provider):
    name = "openweather"
    paths: ClassVar = {
        "current": "data/2.5/weather",
        "forecast": "data/2.5/forecast",
        "direct": "geo/1.0/direct",
        "reverse": "geo/1.0/reverse",
    }

    async def fetch(self, kind, **args):
        key = os.getenv("OPENWEATHER_API_KEY")
        if not key or kind not in self.paths:
            raise Failure("not configured")
        geo = kind in ("direct", "reverse")
        data = await self.get(
            "https://api.openweathermap.org/" + self.paths[kind],
            dict(args, appid=key, **({"limit": 5} if geo else {"units": "metric"})),
            kind,
        )
        if geo:
            return [
                {
                    k: v
                    for k, v in r.items()
                    if k in ("name", "lat", "lon", "country", "state")
                }
                for r in data
            ]
        rows = []
        for r in data["list"] if kind == "forecast" else [data]:
            main = r["main"]
            w = r.get("wind", {})
            period = 3 if kind == "forecast" else 1
            rain = r.get("rain") or {}
            if rain and f"{period}h" not in rain:
                raise Failure("wrong rain period")
            solar = r.get("sys", {})
            rows.append(
                Weather(
                    **args,
                    source=self.name,
                    valid_at=stamp(r["dt"]),
                    temp=main["temp"],
                    humidity=main.get("humidity"),
                    pressure=main.get("pressure"),
                    wind=w.get("speed"),
                    direction=w.get("deg"),
                    gust=w.get("gust"),
                    clouds=r.get("clouds", {}).get("all"),
                    visibility=r.get("visibility"),
                    pop=r.get("pop"),
                    rain=rain.get(f"{period}h"),
                    period_h=period,
                    condition=(r.get("weather") or [{}])[0].get("description"),
                    feels_like=main.get("feels_like"),
                    minimum=main.get("temp_min"),
                    maximum=main.get("temp_max"),
                    sunrise=stamp(solar["sunrise"]) if solar.get("sunrise") else None,
                    sunset=stamp(solar["sunset"]) if solar.get("sunset") else None,
                ).record("operational" if kind == "forecast" else "provider current")
            )
        return rows
