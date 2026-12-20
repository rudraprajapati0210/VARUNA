import asyncio
import json
import os
import sqlite3
import time
from collections import deque
from datetime import date
from typing import Annotated
from xml.etree.ElementTree import ParseError

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from api.schemas.types import Batch, Envelope, Station
from geospatial.layers import layer
from providers.alerts import Alerts, url
from providers.base import UTC, Failure, Point, now, offline, usage
from providers.cached import CachedWeatherProvider, archive, daily, db, validate
from providers.demo import DemoWeatherProvider
from providers.historical import read

app = FastAPI(title="VARUNA Weather", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("WEATHER_CORS", "http://localhost:3000").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
router = APIRouter(prefix="/api/v1/weather")
live = CachedWeatherProvider()
history = DemoWeatherProvider()
alerts = Alerts()
requests = deque()
units = {
    "temp": "C",
    "rain": "mm",
    "period_h": "hours",
    "pressure": "hPa",
    "wind": "m/s",
    "direction": "degrees",
    "humidity": "%",
    "clouds": "%",
    "pop": "fraction",
    "visibility": "m",
    "raw": "mm",
    "corrected": "mm",
    "observed": "mm",
    "lead_h": "hours",
}
sources = ["NOAA GFS", "NOAA PERSIANN-CDR v01r01"]
limitations = [
    "Retrospective only. Observed field is a satellite estimate. Regime RF missed all heavy events. Interval undercovers."
]


def env(data, mode="live", source=None, warnings=None, row=None, status="ok"):
    row = row or {}
    return Envelope(
        data_mode=mode,
        data=data,
        units=units,
        source=source or [],
        warnings=warnings or [],
        issued_at=row.get("issued_at"),
        valid_at=row.get("valid_at"),
        status=status,
    )


def err(code, message):
    return JSONResponse(
        env(
            {}, "demo" if offline() else "live", warnings=[message], status="error"
        ).model_dump(mode="json"),
        status_code=code,
    )


@app.exception_handler(RequestValidationError)
async def invalid(req, e):
    return err(422, "Invalid parameters")


@app.exception_handler(HTTPException)
async def http_error(req, e):
    return err(e.status_code, "Request rejected")


@app.exception_handler(Failure)
async def unavailable(req, e):
    return err(503, str(e))


@app.middleware("http")
async def guard(req: Request, call_next):
    t = time.monotonic()
    while requests and t - requests[0] > 60:
        requests.popleft()
    if len(requests) >= 180:
        return err(429, "Rate limited")
    requests.append(t)
    if req.method == "POST":
        length = req.headers.get("content-length", "")
        if (
            not length.isdigit()
            or len(length) > 6
            or int(length) > 32768
            or "transfer-encoding" in req.headers
        ):
            return err(413, "Bounded JSON required")
    try:
        return await call_next(req)
    except Exception:  # noqa: BLE001 - sanitize unexpected faults at HTTP boundary
        return err(500, "Internal service error")


def point(
    lat: float = Query(23.0225, ge=-90, le=90),
    lon: float = Query(72.5714, ge=-180, le=180),
):
    return Point(lat=lat, lon=lon)


Location = Annotated[Point, Depends(point)]


def mode():
    return "demo" if offline() else "historical"


async def replay(p, day):
    return await history.fetch("historical", date=day or history.date, **p.model_dump())


async def weather(kind, p, day):
    if day or offline():
        r = await replay(p, day)
        return env({"rows": [r]}, mode(), sources, limitations, r)
    d = await live.fetch(kind, **p.model_dump())
    if kind == "forecast":
        d = dict(d, daily=daily(d["rows"]))
    return env(
        d,
        "live" if kind == "current" else "forecast",
        [d["provider"]],
        d["warnings"],
        d["rows"][0],
    )


@router.get("/current")
async def current(p: Location) -> Envelope:
    return await weather("current", p, None)


@router.get("/forecast")
async def forecast(p: Location, day: date | None = None) -> Envelope:
    return await weather("forecast", p, day)


@router.get("/historical")
async def historical(
    p: Location, start: date = date(2024, 8, 15), end: date = date(2024, 8, 31)
) -> Envelope:
    if not date(2024, 8, 15) <= start <= end <= date(2024, 8, 31):
        return err(422, "Replay covers August 15–31 2024")
    rows = [
        await replay(p, date.fromordinal(i))
        for i in range(start.toordinal(), end.toordinal() + 1)
    ]
    return env({"rows": rows}, mode(), sources, limitations, rows[0])


@router.get("/corrected")
@router.get("/regime")
@router.get("/uncertainty")
async def evidence(p: Location, day: date | None = None) -> Envelope:
    if not day and not offline():
        d = await weather("forecast", p, None)
        d.status = "unavailable"
        d.warnings.append("No compatible model or regional grid. Raw only.")
        return d
    r = await replay(p, day)
    return env(r, mode(), sources, limitations, r)


@router.get("/model/metrics")
async def metrics() -> Envelope:
    return env(read("metrics"), mode(), sources, limitations)


@router.get("/layers")
async def layers(
    p: Location,
    key: str = Query("raw", max_length=30),
    day: date | None = None,
    hour_index: int = Query(0, ge=0, le=119),
) -> Envelope:
    if (
        day
        or offline()
        or key
        in (
            "raw",
            "corrected",
            "observed",
            "regime",
            "lower",
            "upper",
            "delta",
            "p_heavy",
        )
    ):
        rows = [
            dict(
                r,
                delta=r["corrected"] - r["raw"],
                forecast_id=f"{read('metrics')['version']}/{r['issued_at'][:10]}/{r['lat']}/{r['lon']}",
            )
            for r in history.grid(day or history.date)
        ]
        return env(layer(rows, key, mode()), mode(), sources, limitations, rows[0])
    d = await weather("forecast", p, None)
    if hour_index >= len(d.data["rows"]):
        return err(422, "Index beyond provider horizon")
    r = d.data["rows"][hour_index]
    return env(layer([r], key, "forecast"), "forecast", d.source, d.warnings, r)


@router.get("/alerts")
async def warnings(district: str | None = Query(None, max_length=80)) -> Envelope:
    try:
        rows = await alerts.fetch("nowcast", district) if not offline() else None
    except (ParseError, Failure, ValueError, TypeError, AttributeError):
        rows = None
    return env(
        {"alerts": rows, "url": url},
        "demo" if offline() else "live",
        ["IMD"],
        [
            "District nowcasts only. Check IMD directly. Missing coverage is not an all-clear."
        ],
        status="unavailable" if rows is None else "ok",
    )


@router.get("/geocode")
async def geo(
    p: Location, q: str | None = Query(None, min_length=2, max_length=100)
) -> Envelope:
    if offline() or (not q and not os.getenv("OPENWEATHER_API_KEY")):
        cities = [
            {"name": n, "state": "Gujarat", "lat": x, "lon": y}
            for n, x, y in [
                ("Ahmedabad", 23.0225, 72.5714),
                ("Surat", 21.17, 72.83),
                ("Rajkot", 22.3, 70.8),
            ]
        ]
        rows = (
            [c for c in cities if q.casefold() in c["name"].casefold()]
            if q
            else sorted(
                cities, key=lambda c: (c["lat"] - p.lat) ** 2 + (c["lon"] - p.lon) ** 2
            )
        )
        return env(
            {"rows": rows},
            "demo" if offline() else "live",
            ["Local Gujarat gazetteer"],
            ["Nearest of three approximate city centers only. No address resolution."],
        )
    d = await live.fetch(
        "direct" if q else "reverse", **({"q": q} if q else p.model_dump())
    )
    return env(d, source=[d["provider"]], warnings=d["warnings"])


@router.get("/health")
async def health() -> Envelope:
    return env(
        {"service": "ready", "offline": offline()}, "demo" if offline() else "live"
    )


@router.get("/providers")
async def providers(probe: bool = False) -> Envelope:
    result = {}
    if probe and not offline():
        for k in ["current", "forecast", "direct", "reverse"]:
            try:
                records = await live.providers[0].fetch(
                    k, **({"q": "Ahmedabad,IN"} if k == "direct" else point_default)
                )
                validate(records, k)
                if k == "forecast":
                    archive(records, now().isoformat())
                result[k] = "ok"
            except (
                Failure,
                ValueError,
                TypeError,
                IndexError,
                KeyError,
                AttributeError,
            ):
                result[k] = "unavailable"
    return env(
        {
            "openweather_probe": result,
            "usage": usage(),
            "openweather_configured": bool(os.getenv("OPENWEATHER_API_KEY")),
            "disabled": ["tiles", "One Call", "paid history"],
        },
        "demo" if offline() else "live",
    )


point_default = {"lat": 23.0225, "lon": 72.5714}


@router.post("/batch")
@router.post("/region")
async def batch(body: Batch) -> Envelope:
    async def lookup(p):
        try:
            return await weather("forecast", p, body.day)
        except Failure:
            return None

    unique = {(p.lat, p.lon): p for p in body.points}
    results = dict(
        zip(unique, await asyncio.gather(*(lookup(p) for p in unique.values())))
    )
    rows = [results[p.lat, p.lon] for p in body.points]
    valid = [v for v in results.values() if v]
    if not valid:
        raise Failure("No coverage")
    sample = [v.data["rows"][0] for v in valid]
    windows = {(s["valid_at"], s["period_h"], s["source"]) for s in sample}

    def avg(k):
        values = [s.get(k) for s in sample]
        return (
            sum(values) / len(values)
            if len(windows) == 1 and None not in values
            else None
        )

    summary = {
        "points": len(sample),
        "raw_mean": avg("raw" if offline() or body.day else "rain"),
        "corrected_mean": avg("corrected"),
        "windows": sorted(windows),
    }
    return env(
        {"assets": rows, "summary": summary},
        valid[0].data_mode,
        sorted({s for v in valid for s in v.source}),
        [
            "First interval, distinct requested points. Null indicates missing or incompatible coverage."
        ]
        + valid[0].warnings,
    )


@router.post("/stations/observations")
async def station(s: Station) -> Envelope:
    if s.observed_at > now() or all(
        v is None for v in [s.temp, s.rain, s.wind, s.humidity, s.pressure]
    ):
        return err(422, "Invalid measurement")
    s.observed_at = s.observed_at.astimezone(UTC)
    try:
        with db() as c:
            c.execute(
                "INSERT INTO station VALUES(?,?,?)",
                (s.station_id, s.observed_at.isoformat(), s.model_dump_json()),
            )
    except sqlite3.IntegrityError:
        return err(409, "Duplicate observation")
    return env(
        s.model_dump(mode="json"),
        "historical",
        ["local station"],
        ["Unverified, excluded from training"],
    )


@router.get("/audit/{forecast_id}")
async def audit(forecast_id: str) -> Envelope:
    with db() as c:
        row = c.execute(
            "SELECT payload FROM archive WHERE id=?", (forecast_id,)
        ).fetchone()
    if not row:
        return err(404, "Unknown forecast")
    r = json.loads(row[0])
    return env(r, "forecast", [r["source"]], r["warnings"], r)


app.include_router(router)
