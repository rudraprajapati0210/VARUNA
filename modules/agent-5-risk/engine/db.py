"""SQLite persistence for portfolios (standalone demo; swap for PostgreSQL later)."""
import json, os, sqlite3, uuid
from datetime import datetime, timezone
import pandas as pd
from engine.common import RiskInputError

def _path(): return os.environ.get("VARUNA_RISK_DB", "varuna_risk.sqlite3")

def _conn():
    c = sqlite3.connect(_path())
    c.execute("""CREATE TABLE IF NOT EXISTS portfolios(id TEXT PRIMARY KEY, name TEXT, created_at TEXT,
                 data_mode TEXT, n_assets INTEGER, assets_json TEXT)""")
    return c

def save(name, df, data_mode="user", pid=None):
    pid = pid or "pf-" + uuid.uuid4().hex[:10]
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO portfolios VALUES (?,?,?,?,?,?)",
                  (pid, name, datetime.now(timezone.utc).isoformat(timespec="seconds"), data_mode, len(df),
                   df.to_json(orient="records")))
    return pid

def list_all():
    with _conn() as c:
        rows = c.execute("SELECT id,name,created_at,data_mode,n_assets FROM portfolios ORDER BY created_at").fetchall()
    return [dict(zip(("portfolio_id", "name", "created_at", "data_mode", "n_assets"), r)) for r in rows]

def load(pid) -> pd.DataFrame:
    with _conn() as c:
        r = c.execute("SELECT assets_json FROM portfolios WHERE id=?", (pid,)).fetchone()
    if not r: raise KeyError(pid)
    return pd.read_json(__import__("io").StringIO(r[0]), orient="records", dtype={"asset_id": str})

def meta(pid):
    return next((p for p in list_all() if p["portfolio_id"] == pid), None)
