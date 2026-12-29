"""Database connection. DATABASE_URL comes from the environment or the root .env file."""
import os
from datetime import date
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

from visit_rules import current_date, real_today

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")
    return psycopg.connect(url, row_factory=dict_row)


def demo_date(conn) -> date:
    """The only "today" used by business rules.

    It moves one day for each real day since the data was loaded, and "Next day"
    moves the stored start date to skip ahead.
    """
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    settings = {r["key"]: date.fromisoformat(r["value"]) for r in rows}
    now = real_today()
    return current_date(settings["demo_date"], settings.get("anchor_date", now), now)
