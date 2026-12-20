import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

from .schema import Location

root = Path(__file__).resolve().parents[1] / "fixtures"
grid = json.loads((root / "gujarat.json").read_text())
assets = json.loads((root / "assets.json").read_text())
country_views = json.loads((root / "country-views.json").read_text())
cities = {
    "India": (22.97, 78.65),
    "Gujarat": (22.75, 71.5),
    "Ahmedabad": (23.0225, 72.5714),
    "Rajkot": (22.3, 70.8),
    "Surat": (21.17, 72.83),
    "Mumbai": (19.076, 72.877),
    "Delhi": (28.61, 77.21),
    "Vadodara": (22.31, 73.18),
    "Florida": (27.8, -81.7),
}


def city(name):
    return Location(name=name, latitude=cities[name][0], longitude=cities[name][1])


def nearest(lat, lon):
    row = min(grid, key=lambda r: (lat - r["lat"]) ** 2 + (lon - r["lon"]) ** 2)
    if abs(row["lat"] - lat) > 0.25 or abs(row["lon"] - lon) > 0.25:
        raise ValueError("outside pilot")
    return row


async def request(base, path, params=None, body=None):
    if not base.startswith(("http://localhost:", "http://127.0.0.1:", "https://")):
        raise ValueError("invalid base")
    async with httpx.AsyncClient(timeout=12, trust_env=False) as c:
        r = await c.request(
            "POST" if body else "GET",
            base.rstrip("/") + "/" + path,
            params=params,
            json=body,
        )
        return r.raise_for_status().json()


async def locate(name, demo, *, worldwide=False):
    for c in cities:
        if name.casefold() == c.casefold():
            return city(c)
    for country, (lat, lon, _) in country_views.items():
        if name.casefold() == country.casefold():
            return Location(name=country, latitude=lat, longitude=lon)
    if worldwide and not demo:
        async with httpx.AsyncClient(timeout=5,trust_env=False) as client:
            response=await client.get("https://geocoding-api.open-meteo.com/v1/search", params={"name":name,"count":5})
            hits=response.raise_for_status().json().get("results", [])
        exact=next((row for row in hits if row.get("name","").casefold()==name.casefold()),None)
        if exact:
            return Location(name=exact["name"],latitude=exact["latitude"],longitude=exact["longitude"])
    if not demo and os.getenv("WEATHER_URL"):
        d = await request(os.environ["WEATHER_URL"], "geocode", {"q": name})
        hits = [
            x
            for x in d["data"]["rows"]
            if x["name"].casefold() == name.casefold() and x.get("country") == "IN"
        ]
        if len(hits) == 1:
            return Location(
                name=name, latitude=hits[0]["lat"], longitude=hits[0]["lon"]
            )
    raise ValueError("unresolved")


paths = dict(
    get_weather="current",
    get_rainfall_forecast="forecast",
    get_corrected_forecast="corrected",
    compare_forecasts="corrected",
    get_monsoon_regime="regime",
    get_forecast_uncertainty="uncertainty",
    get_historical_weather="historical",
    get_official_alerts="alerts",
    analyze_selected_region="forecast",
)


class MockWeather:
    async def fetch(self, tool, p, day, horizon):
        if (
            tool == "get_official_alerts"
            or horizon
            or (day and str(day) != "2024-08-26")
        ):
            raise ValueError("no snapshot")
        if p.name == "India":
            raise ValueError("no national coverage")
        r = nearest(p.latitude, p.longitude)
        return "GFS · PERSIANN-CDR · Agent 3 replay", "demo", r


class Weather:
    async def fetch(self, tool, p, day, horizon):
        path = paths[tool]
        params = dict(lat=p.latitude, lon=p.longitude)
        if path == "alerts":
            params = dict(district=p.name)
        elif day and path == "historical":
            params.update(start=str(day), end=str(day))
        elif day and path != "current":
            params.update(day=str(day))
        d = await request(os.environ["WEATHER_URL"], path, params)
        if d["status"] != "ok":
            raise ValueError("unsupported")
        data = d["data"]
        if path == "alerts":
            r = data
        elif horizon:
            target = (datetime.now(UTC) + timedelta(days=horizon)).date().isoformat()
            row = next(
                (
                    x
                    for x in data.get("daily", [])
                    if x["date"] == target and x["complete"]
                ),
                None,
            )
            if not row:
                raise ValueError("partial window")
            r = dict(rain=row["rain"], period_h=24, valid_at=target + " UTC")
        elif "rows" in data:
            r = data["rows"][0]
        else:
            r = data
        return " · ".join(d["source"]), d["data_mode"], r


class MockRisk:
    async def fetch(self, tool, args, p):
        factor = 1 + args.get("percent", 0) / 100
        sites = (
            assets
            if "points" not in args
            else [
                dict(name=f"P{i + 1}", lat=v["latitude"], lon=v["longitude"], inr=0)
                for i, v in enumerate(args["points"])
            ]
        )
        values = {s["name"]: nearest(s["lat"], s["lon"])["raw"] * factor for s in sites}
        hits = [s for s in sites if values[s["name"]] >= 64.5]
        return dict(
            source="Synthetic assets · GFS replay",
            mode="simulated",
            values=values,
            exposed=[s["name"] for s in hits],
            inr=sum(s["inr"] for s in hits),
            valid_at=grid[0]["valid_at"],
        )


class Risk:
    async def fetch(self, tool, args, p):
        base = os.environ["RISK_URL"]
        prefix = "Fictional Gujarat portfolio · Agent 5 synthetic rainfall"
        if tool == "analyze_route_exposure":
            coordinates = [[v["longitude"], v["latitude"]] for v in args["points"]]
            result = await request(base, "route", body={"route":{"type":"LineString","coordinates":coordinates}})
            if result["status"] != "ok":
                raise ValueError("route unavailable")
            return {"source":prefix,"mode":"simulated","values":{},"exposed":[],"inr":0,"valid_at":result["valid_at"],"route_checked":True}
        if tool == "simulate_weather_scenario":
            result = await request(base, "scenario", body={"rainfall_change_pct":args["percent"]})
            summary, ranking = result["data"]["scenario"], result["data"]["priority_scenario"]
        else:
            result = await request(base, "exposure", body={"model":"corrected"})
            priority = await request(base, "prioritize", body={"model":"corrected"})
            summary, ranking = result["data"]["selected"], priority["data"]["ranking"]
        if result["status"] != "ok":
            raise ValueError("risk unavailable")
        exposed = [r for r in ranking if r.get("rank") is not None]
        return {"source":prefix,"mode":"simulated","values":{r["asset_name"]:r["asset_value"] for r in exposed},"exposed":[r["asset_name"] for r in exposed],"first":min(exposed,key=lambda r:r["rank"])["asset_name"] if exposed else None,"inr":summary["exposed_value"],"valid_at":result["valid_at"],"unit":"INR"}
