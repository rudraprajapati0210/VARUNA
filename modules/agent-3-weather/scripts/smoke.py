"""Exercise real loopback HTTP, including startup and shutdown."""

import os
import subprocess
import sys
import time

import httpx

if __name__ == "__main__":
    demo = "--live" not in sys.argv
    port = "18393"
    base = "http://127.0.0.1:" + port + "/api/v1/weather/"
    env = {**os.environ, "WEATHER_DEMO_MODE": str(demo).lower()}
    env.pop("OPENWEATHER_API_KEY", None)
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "api.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            port,
            "--no-access-log",
        ],
        env=env,
    )
    try:
        with httpx.Client(timeout=70, trust_env=False) as client:
            for _ in range(60):
                if server.poll() is not None:
                    raise RuntimeError("Startup failed")
                try:
                    if client.get(base + "health").json()["data"]["offline"] == demo:
                        break
                except httpx.ConnectError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("No health response")
            for path in [
                "current",
                "forecast",
                "geocode?q=Ahmedabad",
                "corrected",
                "alerts",
                "layers",
                "historical",
                "model/metrics",
            ]:
                d = client.get(base + path).raise_for_status().json()
                print(path, d["status"], d["data_mode"], d["source"])
                if demo and d["data_mode"] != "demo":
                    raise RuntimeError(path)
                if path == "forecast" and not d["data"]["rows"]:
                    raise RuntimeError(path)
            response = client.post(
                base + "batch",
                json={
                    "points": [{"lat": 23, "lon": 72}, {"lat": 21.2, "lon": 72.9}],
                    "day": "2024-08-26",
                },
            ).raise_for_status()
            print("batch", response.json()["data"]["summary"])
    finally:
        server.terminate()
        server.wait(timeout=10)
