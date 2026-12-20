from datetime import date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

from providers.base import Measures, Point


class Envelope(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    status: Literal["ok", "unavailable", "error"] = "ok"
    data_mode: Literal["live", "forecast", "demo", "historical", "simulated"]
    source: list[str] = []
    issued_at: AwareDatetime | None = None
    valid_at: AwareDatetime | None = None
    units: dict = {}
    data: dict = {}
    warnings: list[str] = []


class Batch(BaseModel):
    points: list[Point] = Field(min_length=1, max_length=20)
    day: date | None = None


class Station(Measures):
    station_id: str = Field(pattern="^[a-zA-Z0-9_-]{1,50}$")
    observed_at: AwareDatetime
