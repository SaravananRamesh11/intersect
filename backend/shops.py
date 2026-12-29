"""Read one BDM's shops from the database in the shape priority.py expects."""
from visit_rules import week_start

QUERY = """
SELECT o.code, o.name, o.type, o.owner_name,
       COALESCE(SUM(b.units) FILTER (WHERE b.month = '2026-06'), 0)::int AS june,
       COALESCE(SUM(b.units) FILTER (WHERE b.month = '2026-07'), 0)::int AS july,
       COALESCE(SUM(b.units), 0)::float / 6 AS avg_units,
       COALESCE(BOOL_OR(b.month < '2026-07' AND b.units > 0), false) AS billed_before_july,
       MAX(b.month) FILTER (WHERE b.units > 0) AS last_billed,
       GREATEST(
           (SELECT MAX(l.visit_date) FROM visit_log l WHERE l.outlet_code = o.code),
           (SELECT MAX(v.visit_date) FROM visits v WHERE v.outlet_code = o.code)
       ) AS last_visit,
       EXISTS (SELECT 1 FROM visits v
               WHERE v.outlet_code = o.code AND v.visit_date >= %(week)s) AS visited_this_week,
       EXISTS (SELECT 1 FROM dues d
               WHERE d.outlet_code = o.code AND d.remaining > 0
                 AND d.pay_by < %(today)s) AS overdue_due,
       (SELECT p.help FROM promises p
        WHERE p.outlet_code = o.code
          AND (p.status = 'not_done' OR (p.status = 'open' AND p.due_date < %(today)s))
        ORDER BY p.due_date LIMIT 1) AS help_not_done,
       EXISTS (SELECT 1 FROM promises p
               WHERE p.outlet_code = o.code AND p.status <> 'done'
                 AND p.due_date < %(today)s) AS help_overdue
FROM outlets o
LEFT JOIN billing b ON b.outlet_code = o.code
WHERE o.town = %(town)s AND o.duplicate_of IS NULL
GROUP BY o.code
"""


def for_town(conn, town, today):
    return conn.execute(QUERY, {"town": town, "today": today, "week": week_start(today)}).fetchall()
