import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import manager
import priority
import shops
import visits
from db import connect, demo_date

app = FastAPI(title="BDM field tool")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip().rstrip("/") for o in
                   os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(visits.router)
app.include_router(manager.router)


@app.get("/api/health")
def health():
    with connect() as conn:
        counts = conn.execute("""
            SELECT (SELECT count(*) FROM bdms) AS bdms,
                   (SELECT count(*) FROM outlets WHERE duplicate_of IS NULL) AS outlets
        """).fetchone()
        return {"demo_date": demo_date(conn), **counts}


@app.post("/api/next-day")
def next_day():
    """Demo only: skip "today" forward one day, for everyone using the app."""
    with connect() as conn:
        conn.execute("""
            UPDATE settings SET value = (value::date + 1)::text
            WHERE key = 'demo_date'
        """)
        return {"demo_date": demo_date(conn)}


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
        today = demo_date(conn)
        rows = shops.for_town(conn, bdm["territory"], today)
    everything = priority.ranked(rows)
    return {"demo_date": today, "today": priority.todays_list(rows), "all": everything}
