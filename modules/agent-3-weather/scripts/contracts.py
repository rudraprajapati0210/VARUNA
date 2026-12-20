import json
import os
from pathlib import Path

os.environ["WEATHER_DEMO_MODE"] = "true"
from fastapi.testclient import TestClient

from api.main import Envelope, app

out = Path("contracts")
out.mkdir(exist_ok=True)


def save(name, data):
    (out / name).write_text(json.dumps(data, indent=2), encoding="utf-8")


save("openapi.json", app.openapi())
save("envelope.schema.json", Envelope.model_json_schema())
with TestClient(app) as c:
    for name, path in [("comparison", "corrected"), ("error", "current?lat=95")]:
        save(name + ".json", c.get("/api/v1/weather/" + path).json())
