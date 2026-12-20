import asyncio
import itertools
import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .base import Failure, Provider, now, offline, stats
from .openmeteo import OpenMeteoProvider
from .openweather import OpenWeatherProvider


@contextmanager
def db():
    path = Path(os.getenv("WEATHER_CACHE_DIR", "cache"))
    path.mkdir(exist_ok=True)
    con = sqlite3.connect(path / "weather.sqlite")
    try:
        with con:
            con.executescript("""CREATE TABLE IF NOT EXISTS cache(k TEXT PRIMARY KEY,t REAL,payload TEXT);
            CREATE TABLE IF NOT EXISTS archive(id TEXT PRIMARY KEY,provider TEXT,location TEXT,end TEXT,h REAL,retrieved TEXT,payload TEXT);
            CREATE TABLE IF NOT EXISTS station(id TEXT,t TEXT,payload TEXT,PRIMARY KEY(id,t));""")
            yield con
    finally:
        con.close()


def archive(rows, at):
    with db() as con:
        for r in rows:
            r.update(
                forecast_id=str(uuid.uuid4()),
                retrieved_at=at,
                corrected=None,
                model_version=None,
                regime=None,
                uncertainty=None,
                warnings=["Unknown cycle, no validated correction"],
            )
            con.execute(
                "INSERT INTO archive VALUES(?,?,?,?,?,?,?)",
                (
                    r["forecast_id"],
                    r["source"],
                    r["location_id"],
                    r["valid_at"],
                    r["period_h"],
                    at,
                    json.dumps(r),
                ),
            )


def daily(rows):
    # Fixed non-overlapping UTC windows ending at midnight
    groups = {}
    for r in rows:
        t = datetime.fromisoformat(r["valid_at"]).timestamp()
        groups.setdefault(int((t - 1) // 86400), []).append(r)
    out = []
    for day, g in groups.items():
        h = g[0]["period_h"]
        if h not in (1, 3):
            raise Failure("invalid window")
        valid = [datetime.fromisoformat(r["valid_at"]).timestamp() for r in g]
        complete = valid == [
            day * 86400 + i * 3600 for i in range(int(h), 25, int(h))
        ] and all(r["rain"] is not None and r["period_h"] == h for r in g)
        out.append(
            {
                "date": datetime.fromtimestamp(day * 86400, now().tzinfo)
                .date()
                .isoformat(),
                "rain": sum(r["rain"] for r in g) if complete else None,
                "complete": complete,
            }
        )
    return out


def validate(rows, kind):
    if not rows:
        raise Failure("empty")
    if kind in ("forecast", "current"):
        times = [datetime.fromisoformat(r["valid_at"]).timestamp() for r in rows]
        if kind == "forecast":
            if times[-1] <= time.time() or any(
                b - a != 3600 * rows[0]["period_h"]
                for a, b in itertools.pairwise(times)
            ):
                raise Failure("stale or irregular")
        elif not -1800 <= time.time() - times[0] <= 10800:
            raise Failure("stale")


class CachedWeatherProvider(Provider):
    def __init__(self):
        self.providers = [OpenWeatherProvider(), OpenMeteoProvider()]
        self.pending = {}

    async def fetch(self, kind, **args):
        if offline():
            raise Failure("offline")
        key = json.dumps([kind, args], sort_keys=True)
        if key in self.pending:
            return await asyncio.shield(self.pending[key])
        task = asyncio.create_task(self.load(key, kind, args))
        self.pending[key] = task
        try:
            return await task
        finally:
            self.pending.pop(key, None)

    async def load(self, key, kind, args):
        stats["lookups"] += 1
        with db() as con:
            entry = con.execute(
                "SELECT t,payload FROM cache WHERE k=?", (key,)
            ).fetchone()
        warnings = []
        if entry:
            t, payload = entry
            if time.time() - t < int(os.getenv("WEATHER_CACHE_TTL_SECONDS", "600")):
                data = json.loads(payload)
                try:
                    validate(data["rows"], kind)
                    stats["hits"] += 1
                    if kind == "forecast":
                        data["rows"] = [
                            r
                            for r in data["rows"]
                            if datetime.fromisoformat(r["valid_at"]) > now()
                        ]
                    return dict(data, cached=True)
                except Failure:
                    pass
            warnings.append("Expired cache excluded")
        for provider in self.providers:
            try:
                rows = await provider.fetch(kind, **args)
                validate(rows, kind)
            except (
                Failure,
                KeyError,
                TypeError,
                ValueError,
                IndexError,
                OverflowError,
                AttributeError,
            ):
                warnings.append(provider.name + " unavailable")
                continue
            at = now().isoformat()
            if kind == "forecast":
                archive(rows, at)
            result = {
                "rows": rows,
                "retrieved_at": at,
                "cached": False,
                "warnings": warnings,
                "provider": provider.name,
            }
            with db() as con:
                con.execute(
                    "INSERT OR REPLACE INTO cache VALUES(?,?,?)",
                    (key, time.time(), json.dumps(result)),
                )
            return result
        raise Failure("No verified provider response")
