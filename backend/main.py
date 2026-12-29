import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import connect

app = FastAPI(title="BDM field tool")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip().rstrip("/") for o in
                   os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    with connect() as conn:
        return conn.execute("""
            SELECT (SELECT value FROM settings WHERE key = 'demo_date') AS demo_date,
                   (SELECT count(*) FROM bdms) AS bdms,
                   (SELECT count(*) FROM outlets WHERE duplicate_of IS NULL) AS outlets
        """).fetchone()
