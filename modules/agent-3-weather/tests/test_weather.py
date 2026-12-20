import asyncio
import json
import socket
import time
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from api.main import Envelope, app
from geospatial.disagreement import compare
from providers import base
from providers.alerts import parse
from providers.cached import CachedWeatherProvider, daily, db, validate
from providers.historical import read
from providers.openweather import OpenWeatherProvider

P = "/api/v1/weather/"
loc = {"lat": 23.0, "lon": 72.0}


def run(c):
    return asyncio.run(c)


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    monkeypatch.setenv("WEATHER_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("WEATHER_MAX_RETRIES", "0")
    monkeypatch.setenv("WEATHER_DEMO_MODE", "false")
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    for x in [base.health, base.blocked, base.calls, base.errors]:
        x.clear()

    def deny(*a, **kw):
        pytest.fail("Network forbidden")

    connect = socket.socket.connect

    def local_only(sock, address):
        if address[0] not in ("127.0.0.1", "::1"):
            deny()
        return connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", local_only)
    monkeypatch.setattr(socket, "getaddrinfo", deny)


@pytest.fixture
def client():
    return TestClient(app)


def mock(monkeypatch, code=200, body=None):
    monkeypatch.setenv("OPENWEATHER_API_KEY", "TEST_SENTINEL")

    async def get(self, url, params):
        assert (
            url.startswith("https://api.openweathermap.org/")
            and params["appid"] == "TEST_SENTINEL"
        )
        if not code:
            raise httpx.ReadTimeout("TEST_SENTINEL")
        return httpx.Response(code, json=body)

    monkeypatch.setattr(httpx.AsyncClient, "get", get)


def row(t):
    return {"dt": t, "main": {"temp": 30}, "wind": {"speed": 2}, "weather": []}


def test_provider_valid(monkeypatch, client):
    mock(monkeypatch, body=row(int(time.time())))
    data = client.get(P + "current").json()
    r = data["data"]["rows"][0]
    assert r["rain"] is None and "rain" in r["missing"] and r["temp"] == 30
    assert "TEST_SENTINEL" not in json.dumps(data)
    assert client.get(P + "current").json()["data"]["cached"]


@pytest.mark.parametrize("code", [401, 403, 404, 429, None])
def test_provider_errors(monkeypatch, code, client):
    mock(monkeypatch, code)
    monkeypatch.setattr(
        "providers.openmeteo.OpenMeteoProvider.fetch",
        AsyncMock(side_effect=base.Failure("no data")),
    )
    response = client.get(P + "current")
    assert response.status_code == 503 and "TEST_SENTINEL" not in response.text
    if code == 429:
        assert base.blocked["openweather", "current"] > time.time()


def test_provider_fallback(monkeypatch):
    service = CachedWeatherProvider()
    network = AsyncMock(return_value=[{"valid_at": base.now().isoformat()}])
    service.providers[1].fetch = network

    async def call():
        return await asyncio.gather(
            *(service.fetch("current", **loc) for _ in range(3))
        )

    assert run(call())[0]["provider"] == "openmeteo" and network.await_count == 1
    with db() as c:
        c.execute("UPDATE cache SET t=1")
    assert (
        "Expired cache excluded" in run(call())[0]["warnings"]
        and network.await_count == 2
    )


def test_provider_forecast(monkeypatch, client):
    t = int(time.time() // 86400 + 1) * 86400
    rows = [dict(row(t + h * 3600), rain={"3h": 1}, pop=0.2) for h in range(3, 25, 3)]
    mock(monkeypatch, body={"list": rows})
    d = client.get(P + "forecast").json()["data"]
    assert d["daily"][0]["rain"] == 8
    assert daily(d["rows"][1:])[0]["rain"] is None
    assert (
        client.get(P + "audit/" + d["rows"][0]["forecast_id"]).json()["data"]["pop"]
        == 0.2
    )
    with pytest.raises(base.Failure):
        validate(d["rows"] * 2, "forecast")
    rows[0]["rain"] = {"1h": 2}
    with pytest.raises(base.Failure):
        run(OpenWeatherProvider().fetch("forecast", **loc))


def test_provider_meteo(monkeypatch, client):
    async def get(*a, **kw):
        return httpx.Response(
            200,
            json={
                "hourly_units": {
                    "temperature_2m": "°C",
                    "rain": "mm",
                    "showers": "mm",
                    "wind_speed_10m": "m/s",
                    "pressure_msl": "hPa",
                    "relative_humidity_2m": "%",
                    "cloud_cover": "%",
                },
                "hourly": {
                    k: [v]
                    for k, v in {
                        "time": int(time.time() + 3600),
                        "temperature_2m": 30,
                        "rain": 2,
                        "showers": 3,
                        "wind_speed_10m": 4,
                        "wind_direction_10m": 10,
                        "pressure_msl": 1004,
                        "relative_humidity_2m": 81,
                        "cloud_cover": 90,
                        "weather_code": 5,
                        "precipitation_probability": 73,
                    }.items()
                },
            },
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", get)
    r = client.get(P + "forecast").json()["data"]["rows"][0]
    assert r["pop"] == 0.73 and r["wind"] == 4 and r["rain"] == 5


def test_provider_alert():
    t = "2024-08-26T05:30:00+5:30"
    data = f"<channel><item><title>Example</title><sent>{t}</sent><Onset>{t}</Onset><Expires>{t}</Expires></item></channel>"
    assert parse(data)[0]["published"].hour == 0


@pytest.mark.parametrize(
    "route",
    [
        "current",
        "forecast",
        "historical",
        "regime",
        "corrected",
        "uncertainty",
        "layers",
        "model/metrics",
        "health",
        "providers",
        "geocode",
        "alerts",
    ],
)
def test_api_offline(client, monkeypatch, route):
    monkeypatch.setenv("WEATHER_DEMO_MODE", "true")
    d = Envelope.model_validate(client.get(P + route).json())
    assert d.data_mode == "demo" and d.status == (
        "unavailable" if route == "alerts" else "ok"
    )
    if route == "historical":
        assert len(d.data["rows"]) == 17
    if route == "layers":
        assert d.data["type"] == "FeatureCollection" and len(d.data["features"]) == 99
        for f in d.data["features"]:
            x, y = f["geometry"]["coordinates"]
            assert 69 <= x <= 74 and 20 <= y <= 25


def test_api_assets(client):
    for path in ["batch", "region"]:
        result = client.post(
            P + path, json={"day": "2024-08-26", "points": [loc, loc]}
        ).json()["data"]
        assert len(result["assets"]) == 2 and result["summary"]["points"] == 1
        assert result["summary"]["corrected_mean"] >= 0


def test_api_errors(client):
    for q in [
        "current?lat=91",
        "current?lon=-181",
        "historical?start=2025-01-01",
        "forecast?day=bad",
    ]:
        assert client.get(P + q).status_code == 422
    assert client.post(P + "region", content=b" " * 33000).status_code == 413
    assert client.post(P + "batch", json={"points": [loc] * 21}).status_code == 422


def test_api_station(client):
    obs = dict(loc, station_id="A", rain=1, observed_at="2024-08-21T00:00:00Z")
    assert client.post(P + "stations/observations", json=obs).status_code == 422
    obs.update(period_h=1)
    assert client.post(P + "stations/observations", json=obs).status_code == 200
    assert client.post(P + "stations/observations", json=obs).status_code == 409


def test_science_disagreement():
    a = dict(
        loc,
        source="a",
        issued_at="2024-08-21T00:00:00Z",
        valid_at="2024-08-22T00:00:00Z",
        lead_h=24,
        period_h=24,
        rain=4,
        resolution=".25",
    )
    b = dict(a, source="b", rain=7)
    assert compare([a], [b])["features"][0]["properties"]["value"] == 3
    with pytest.raises(base.Failure):
        compare([a], [dict(b, lead_h=None)])


def test_science_replay():
    import numpy as np

    rows = read("replay")
    for key, score in read("metrics")["test"].items():
        assert (
            abs(np.mean([abs(r[key] - r["observed"]) for r in rows]) - score["mae"])
            < 1e-5
        )
    assert all(
        r["corrected"] >= 0
        and r["lower"] <= r["corrected"] <= r["upper"]
        and r["p_heavy"] is None
        for r in rows
    )


def test_science_fit():
    import pandas as pd

    from evaluation.train import fit

    df = pd.DataFrame(read("replay")[:99])
    for k in ("issued_at", "valid_at"):
        df[k] = pd.to_datetime(df[k])
    d = pd.concat(
        [
            df.assign(
                issued_at=df.issued_at - pd.DateOffset(years=i),
                valid_at=df.valid_at - pd.DateOffset(years=i),
            )
            for i in [2, 1, 0]
        ],
        ignore_index=True,
    )
    a = fit(d)[0]
    d.loc[d.issued_at.dt.year == 2024, "observed"] = 999
    b = fit(d)[0]
    assert a.corrected.equals(b.corrected)
    for bad in [d.assign(source="openweather"), d.assign(lead_h=48), pd.concat([d, d])]:
        with pytest.raises(ValueError):
            fit(bad)


@pytest.mark.skipif(
    not Path("datasets/20240826.grib").exists(), reason="download inputs first"
)
def test_science_ingest():
    from preprocessing.pair import pair

    d, h = pair("20240826")
    assert len(d) == 99 and len(h) == 2 and d.raw.min() >= 0
