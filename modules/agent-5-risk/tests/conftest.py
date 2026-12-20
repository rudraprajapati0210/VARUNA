import os, sys, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["VARUNA_RISK_DB"] = os.path.join(tempfile.mkdtemp(), "t.sqlite3")
os.environ.pop("VARUNA_WEATHER_FILE", None)
import pytest
from fastapi.testclient import TestClient
from api.main import app
FIX = ROOT / "fixtures"

@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c: yield c

@pytest.fixture
def post(client):
    return lambda path, body: client.post("/api/v1/risk/" + path, json=body)
