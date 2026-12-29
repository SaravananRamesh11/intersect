"""Read one BDM's shops from the database in the shape priority.py expects."""

QUERY = """
SELECT o.code, o.name, o.type, o.owner_name,
       COALESCE(SUM(b.units) FILTER (WHERE b.month = '2026-06'), 0)::int AS june,
       COALESCE(SUM(b.units) FILTER (WHERE b.month = '2026-07'), 0)::int AS july,
       COALESCE(SUM(b.units), 0)::float / 6 AS avg_units,
       COALESCE(BOOL_OR(b.month < '2026-07' AND b.units > 0), false) AS billed_before_july,
       MAX(b.month) FILTER (WHERE b.units > 0) AS last_billed,
       (SELECT MAX(v.visit_date) FROM visit_log v WHERE v.outlet_code = o.code) AS last_visit
FROM outlets o
LEFT JOIN billing b ON b.outlet_code = o.code
WHERE o.town = %s AND o.duplicate_of IS NULL
GROUP BY o.code
"""


def for_town(conn, town):
    return conn.execute(QUERY, (town,)).fetchall()
