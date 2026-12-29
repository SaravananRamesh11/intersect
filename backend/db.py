"""Database connection. DATABASE_URL comes from the environment or the root .env file."""
import os
from datetime import date
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")
    return psycopg.connect(url, row_factory=dict_row)


def demo_date(conn) -> date:
    """The only "today" used by business rules. Never the system date."""
    row = conn.execute("SELECT value FROM settings WHERE key = 'demo_date'").fetchone()
    return date.fromisoformat(row["value"])
