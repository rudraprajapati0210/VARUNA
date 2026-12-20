import asyncio
import logging
import os
import time
from collections import Counter, defaultdict, deque
from datetime import UTC, datetime
from typing import Annotated

import httpx
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


def now():
    return datetime.now(UTC)


def stamp(t):
    return datetime.fromtimestamp(t, UTC)


def offline():
    return os.getenv("WEATHER_DEMO_MODE", "false").lower() == "true"


Percent = Annotated[float, Field(ge=0, le=100)]
Temp = Annotated[float, Field(ge=-100, le=70)]
Positive = Annotated[float, Field(ge=0)]


class Point(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class Measures(Point):
    temp: Temp | None = None
    humidity: Percent | None = None
    pressure: float | None = Field(None, ge=300, le=1150)
    wind: Positive | None = None
    direction: float | None = Field(None, ge=0, le=360)
    rain: Positive | None = None
    period_h: float | None = Field(None, gt=0, le=24)

    @model_validator(mode="after")
    def check(self):
        if self.rain is not None and not self.period_h:
            raise ValueError("rain window required")
        return self


class Weather(Measures):
    source: str
    valid_at: AwareDatetime
    issued_at: AwareDatetime | None = None
    pop: float | None = Field(None, ge=0, le=1)
    clouds: Percent | None = None
    gust: Positive | None = None
    visibility: Positive | None = None
    feels_like: Temp | None = None
    minimum: Temp | None = None
    maximum: Temp | None = None
    condition: str | int | None = None
    sunrise: AwareDatetime | None = None
    sunset: AwareDatetime | None = None
    resolution: str | None = None

    def record(self, kind):
        if self.issued_at and self.issued_at > self.valid_at:
            raise ValueError("time order")
        r = self.model_dump(mode="json")
        missing = [
            k
            for k in (
                "rain",
                "temp",
                "wind",
                "direction",
                "humidity",
                "pressure",
                "clouds",
            )
            if r[k] is None
        ]
        return dict(
            r,
            location_id=f"{self.lat},{self.lon}",
            missing=missing,
            quality=["missing " + k for k in missing],
            kind=kind,
            lead_h=(self.valid_at - self.issued_at).total_seconds() / 3600
            if self.issued_at
            else None,
        )


class Failure(Exception):
    pass


class SafeLog(logging.Filter):
    def filter(self, record):
        return "appid=" not in record.getMessage().lower()


for name in ["httpx", "httpcore.http11", "httpcore.connection", "httpcore.proxy"]:
    logging.getLogger(name).addFilter(SafeLog())
stats = Counter()
calls = defaultdict(deque)
blocked = defaultdict(float)
errors = Counter()
health = {}


class Provider:
    async def fetch(self, kind, **args):
        raise NotImplementedError

    async def get(self, url, params, kind, xml=False):
        key = (self.name, kind)
        if offline() or time.time() < blocked[key]:
            raise Failure("circuit open")
        n = min(3, int(os.getenv("WEATHER_MAX_RETRIES", "3")))
        for i in range(n + 1):
            start = time.time()
            queue = calls[self.name]
            while queue and queue[0] < start - 86400:
                queue.popleft()
            if (
                len(queue) >= 5000
                or (len(queue) >= 450 and queue[-450] > start - 3600)
                or (len(queue) >= 45 and queue[-45] > start - 60)
            ):
                stats["rate_limits"] += 1
                raise Failure("local quota")
            queue.append(start)
            stats["requests"] += 1
            code = "transport"
            try:
                async with httpx.AsyncClient(
                    timeout=float(os.getenv("WEATHER_REQUEST_TIMEOUT_SECONDS", "15")),
                    trust_env=False,
                ) as client:
                    res = await client.get(url, params=params)
                code = res.status_code
                if code == 200:
                    if params.get("appid") and params["appid"] in res.text:
                        raise Failure("unsafe provider response")
                    payload = res.content if xml else res.json()
                    health[key] = "accessible"
                    errors[key] = 0
                    return payload
            except (httpx.HTTPError, ValueError):
                code = "transport"
            finally:
                stats["seconds"] += time.time() - start
            stats["errors"] += 1
            health[key] = str(code)
            if code == 429:
                stats["rate_limits"] += 1
                blocked[key] = time.time() + max(
                    60,
                    int(res.headers.get("retry-after", "60"))
                    if res.headers.get("retry-after", "").isdigit()
                    else 60,
                )
            if code != "transport" and code < 500:
                break
            if i < n:
                await asyncio.sleep(0.25 * 2**i)
        errors[key] += 1
        if errors[key] >= 3 or code in (401, 403, 404):
            blocked[key] = time.time() + 300
        raise Failure(str(code))


def usage():
    return {
        **stats,
        "average_seconds": stats["seconds"] / max(1, stats["requests"]),
        "hit_rate": stats["hits"] / max(1, stats["lookups"]),
        "capabilities": {".".join(k): v for k, v in health.items()},
    }
