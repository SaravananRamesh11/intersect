"""Create the tables and load the cleaned CSVs. Safe to re-run: it wipes and reloads."""
from pathlib import Path

import clean
from db import connect
from visit_rules import real_today

DEMO_START = "2026-08-03"  # a Monday; the data ends in July 2026


def insert(cur, table, rows):
    columns = list(rows[0])
    sql = (f"INSERT INTO {table} ({', '.join(columns)}) "
           f"VALUES ({', '.join(f'%({c})s' for c in columns)})")
    cur.executemany(sql, rows)


def main():
    # Clean everything first, so a bad row stops the load before anything is dropped.
    outlets = clean.outlets()
    tables = {
        "bdms": clean.bdms(),
        "outlets": outlets,
        "billing": clean.billing(outlets),
        "visit_log": clean.visit_log(outlets),
    }
    with connect() as conn, conn.cursor() as cur:  # one transaction
        cur.execute((Path(__file__).parent / "schema.sql").read_text(encoding="utf-8"))
        for table, rows in tables.items():
            insert(cur, table, rows)
        cur.executemany("INSERT INTO settings (key, value) VALUES (%s, %s)",
                        [("demo_date", DEMO_START), ("anchor_date", str(real_today()))])
        for table in tables:
            cur.execute(f"SELECT count(*) AS n FROM {table}")
            print(f"{table:10} {cur.fetchone()['n']}")
    print("sure duplicates    ", sum(1 for o in outlets if o["duplicate_of"]))
    print("possible duplicates", sum(1 for o in outlets if o["possible_duplicate"]), "outlets flagged")
    print("demo date          ", DEMO_START)


if __name__ == "__main__":
    main()
