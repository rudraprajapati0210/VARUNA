"""Optional loopback integration with Agent 3 and installed Ollama. No cloud calls."""

import os
import subprocess
import time
from pathlib import Path

import httpx


def start(cwd, module, port):
    env = {
        **os.environ,
        "WEATHER_DEMO_MODE": "false",
        "OLLAMA_URL": "http://127.0.0.1:11434",
        "CHAT_TIMEOUT": "90",
        "WEATHER_URL": "http://127.0.0.1:18003/api/v1/weather",
    }
    for key in ["GROQ_API_KEY", "GEMINI_API_KEY", "OPENWEATHER_API_KEY", "RISK_URL"]:
        env.pop(key, None)
    return subprocess.Popen(
        [
            str(Path(cwd) / ".venv" / "Scripts" / "python.exe"),
            "-m",
            "uvicorn",
            module + ":app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--no-access-log",
        ],
        cwd=cwd,
        env=env,
    )


if __name__ == "__main__":
    services = []
    try:
        services.append(start(Path("../agent-3-weather").resolve(), "api.main", 18003))
        services.append(start(Path.cwd(), "backend.main", 18001))
        with httpx.Client(trust_env=False, timeout=200) as client:
            url = "http://127.0.0.1:18001/api/v1/chat"
            for i in range(80):
                if any(s.poll() is not None for s in services):
                    raise RuntimeError("server failed")
                try:
                    if (
                        client.get(url + "/health").is_success
                        and client.get(
                            "http://127.0.0.1:18003/api/v1/weather/health"
                        ).is_success
                    ):
                        break
                except httpx.ConnectError:
                    time.sleep(0.25)
            print(client.get(url + "/providers?probe=true").json(), flush=True)
            d = (
                client.post(
                    url,
                    json={
                        "message": "Compare raw and corrected rainfall for Gujarat",
                        "globe": {"selected_region": "Gujarat", "time": "2024-08-26"},
                    },
                )
                .raise_for_status()
                .json()
            )
            print(d["provider"], d["tools"], d["cards"], flush=True)
            assert d["provider"] == "ollama" and d["cards"][0]["values"]["GFS"] == 48.25
            with client.stream(
                "POST",
                url + "/stream",
                json={"message": "Zoom into Gujarat", "demo": True},
            ) as response:
                types = [
                    line for line in response.iter_lines() if line.startswith("event:")
                ]
                assert "event: globe.command" in types and types[-1] == "event: done"
                print("SSE OK")
    finally:
        for s in services:
            s.terminate()
            s.wait(timeout=10)
