import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import priority
import shops
from db import connect

app = FastAPI(title="BDM field tool")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip().rstrip("/") for o in
                   os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


def demo_date(conn):
    """The only "today" used by business rules. Never the system date."""
    return conn.execute("SELECT value FROM settings WHERE key = 'demo_date'").fetchone()["value"]


@app.get("/api/health")
def health():
    with connect() as conn:
        return conn.execute("""
            SELECT (SELECT value FROM settings WHERE key = 'demo_date') AS demo_date,
                   (SELECT count(*) FROM bdms) AS bdms,
                   (SELECT count(*) FROM outlets WHERE duplicate_of IS NULL) AS outlets
        """).fetchone()


@app.get("/api/bdms")
def bdms():
    with connect() as conn:
        return {
            "demo_date": demo_date(conn),
            "bdms": conn.execute(
                "SELECT code, name, territory FROM bdms ORDER BY name").fetchall(),
        }


@app.get("/api/bdms/{code}/shops")
def bdm_shops(code: str):
    with connect() as conn:
        bdm = conn.execute("SELECT territory FROM bdms WHERE code = %s", (code,)).fetchone()
        if not bdm:
            raise HTTPException(404, "Unknown BDM")
        rows = shops.for_town(conn, bdm["territory"])
        today = demo_date(conn)
    everything = priority.ranked(rows)
    return {"demo_date": today, "today": priority.todays_list(rows), "all": everything}
