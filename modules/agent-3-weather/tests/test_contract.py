import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
from fastapi.testclient import TestClient

from api.main import app, live
from providers import base
from providers.cached import archive
from scripts.match import matches


def test_api_export():
    assert app.openapi() == json.loads(Path("contracts/openapi.json").read_text())
    assert "appid=" not in json.dumps(app.openapi())


def test_api_uncorrected(monkeypatch):
    monkeypatch.setenv("WEATHER_DEMO_MODE", "false")
    r = {
        "issued_at": None,
        "valid_at": "2026-08-22T00:00:00Z",
        "period_h": 3,
        "rain": 4.1,
        "corrected": None,
    }
    monkeypatch.setattr(
        live,
        "fetch",
        AsyncMock(
            return_value={"provider": "openweather", "rows": [r], "warnings": []}
        ),
    )
    response = TestClient(app).get("/api/v1/weather/corrected").json()
    assert (
        response["status"] == "unavailable"
        and response["data"]["rows"][0]["corrected"] is None
    )


def test_api_station_join(monkeypatch, tmp_path):
    monkeypatch.setenv("WEATHER_CACHE_DIR", str(tmp_path))
    r = {
        "source": "openweather",
        "location_id": "23.0,72.0",
        "valid_at": "2024-08-26T03:00:00Z",
        "period_h": 3,
        "rain": 4,
    }
    archive([r], "2024-08-25T23:00:00Z")
    obs = {
        "station_id": "A",
        "observed_at": r["valid_at"],
        "lat": 23,
        "lon": 72,
        "rain": 6,
        "period_h": 3,
    }
    client = TestClient(app)
    assert (
        client.post("/api/v1/weather/stations/observations", json=obs).status_code
        == 200
    )
    assert next(iter(matches()))["unverified_error_mm"] == -2


def test_provider_retry(monkeypatch):
    monkeypatch.setenv("WEATHER_MAX_RETRIES", "1")
    monkeypatch.setenv("WEATHER_DEMO_MODE", "false")
    provider = base.Provider()
    provider.name = "test"
    get = AsyncMock(
        side_effect=[
            httpx.ReadTimeout("test"),
            httpx.Response(200, json={"success": True}),
        ]
    )
    monkeypatch.setattr(httpx.AsyncClient, "get", get)
    assert asyncio.run(provider.get("https://api.openweathermap.org", {}, "current"))[
        "success"
    ]
    assert get.await_count == 2
