"""The manager's view. Read only: nothing here changes data."""
from fastapi import APIRouter, HTTPException

import priority
import shops
from db import connect, demo_date
from visit_rules import IST, rupees, week_start

router = APIRouter(prefix="/api/manager")


def is_quiet(shop):
    """Quiet = billed before July and nothing in July."""
    return shop["billed_before_july"] and shop["july"] == 0


def order_key(shop):
    """Quiet and not visited, then falling, then the rest."""
    if is_quiet(shop) and not shop["visited_this_week"]:
        group = 0
    elif shop["july"] < shop["june"]:
        group = 1
    else:
        group = 2
    return (group, shop["type"] != "Multi-Yard", -shop["avg_units"], shop["code"])


def open_help(conn, today):
    """Agreed help that is not done: marked so, or past its date."""
    return conn.execute("""
        SELECT p.help, p.due_date, p.status, o.name AS shop, o.town, b.name AS bdm, b.code AS bdm_code
        FROM promises p
        JOIN outlets o ON o.code = p.outlet_code
        JOIN bdms b ON b.code = p.bdm_code
        WHERE p.status = 'not_done' OR (p.status = 'open' AND p.due_date < %s)
        ORDER BY p.due_date
    """, (today,)).fetchall()


@router.get("")
def overview():
    with connect() as conn:
        today = demo_date(conn)
        week = week_start(today)
        not_done = open_help(conn, today)
        rows = []
        for bdm in conn.execute("SELECT code, name, territory FROM bdms ORDER BY name").fetchall():
            town = shops.for_town(conn, bdm["territory"], today)
            quiet = sum(1 for s in town if is_quiet(s) and not s["visited_this_week"])
            visited = sum(1 for s in town if s["visited_this_week"])
            waiting = sum(1 for s in priority.todays_list(town) if not s["visited_this_week"])
            rows.append({
                **bdm, "visits": visited, "listed": visited + waiting, "quiet": quiet,
                "help_not_done": sum(1 for p in not_done if p["bdm_code"] == bdm["code"]),
            })

        attention = [
            {"bdm_code": p["bdm_code"], "bdm": p["bdm"], "shop": p["shop"],
             "text": f"{p['help']} not done, due {p['due_date']:%d %b}"}
            for p in not_done]
        attention += [
            {"bdm_code": d["bdm_code"], "bdm": d["bdm"], "shop": d["shop"],
             "text": f"{rupees(d['amount'])} overdue since {d['pay_by']:%d %b}"}
            for d in conn.execute("""
                SELECT o.name AS shop, b.name AS bdm, b.code AS bdm_code,
                       SUM(d.remaining)::bigint AS amount, MIN(d.pay_by) AS pay_by
                FROM dues d
                JOIN outlets o ON o.code = d.outlet_code
                JOIN bdms b ON b.territory = o.town
                WHERE d.remaining > 0 AND d.pay_by < %s
                GROUP BY o.name, b.name, b.code ORDER BY amount DESC
            """, (today,))]
        attention += [
            {"bdm_code": v["bdm_code"], "bdm": v["bdm"], "shop": v["shop"],
             "text": f"Visit unconfirmed: {v['unconfirmed_reason']}"}
            for v in conn.execute("""
                SELECT o.name AS shop, b.name AS bdm, b.code AS bdm_code, v.unconfirmed_reason
                FROM visits v
                JOIN outlets o ON o.code = v.outlet_code
                JOIN bdms b ON b.code = v.bdm_code
                WHERE NOT v.confirmed AND v.visit_date >= %s
                ORDER BY v.visited_at DESC
            """, (week,))]

        duplicates = {
            "counted_once": conn.execute(
                "SELECT count(*) AS n FROM outlets WHERE duplicate_of IS NOT NULL").fetchone()["n"],
            "possible": conn.execute("""
                SELECT code, name, town FROM outlets WHERE possible_duplicate
                ORDER BY town, regexp_replace(lower(name), '\\s*-\\s*branch$', ''), code
            """).fetchall(),
        }
    return {"demo_date": today, "bdms": rows, "attention": attention, "duplicates": duplicates}


@router.get("/bdms/{code}")
def bdm_detail(code: str):
    with connect() as conn:
        bdm = conn.execute("SELECT name, territory FROM bdms WHERE code = %s", (code,)).fetchone()
        if not bdm:
            raise HTTPException(404, "Unknown BDM")
        today = demo_date(conn)
        rows = shops.for_town(conn, bdm["territory"], today)
        visits = {v["outlet_code"]: v for v in conn.execute("""
            SELECT DISTINCT ON (outlet_code) outlet_code, visit_date, confirmed, unconfirmed_reason
            FROM visits WHERE visit_date >= %s ORDER BY outlet_code, visit_date DESC
        """, (week_start(today),))}
        promises = {p["outlet_code"]: p for p in conn.execute("""
            SELECT outlet_code, help, due_date, status FROM promises ORDER BY id
        """)}  # the latest one per shop wins
        dues = {d["outlet_code"]: d for d in conn.execute("""
            SELECT outlet_code, SUM(remaining)::bigint AS total,
                   COALESCE(SUM(remaining) FILTER (WHERE pay_by < %s), 0)::bigint AS overdue
            FROM dues WHERE remaining > 0 GROUP BY outlet_code
        """, (today,))}

    out = []
    for s in sorted(rows, key=order_key):
        promise = promises.get(s["code"])
        if promise:
            late = promise["status"] == "open" and promise["due_date"] < today
            promise = {**promise, "status": "overdue" if late else promise["status"]}
        due = dues.get(s["code"], {"total": 0, "overdue": 0})
        out.append({
            "code": s["code"], "name": s["name"], "type": s["type"],
            "june": s["june"], "july": s["july"], "quiet": is_quiet(s),
            "visit": visits.get(s["code"]), "promise": promise,
            "due": due["total"], "overdue": due["overdue"],
        })
    return {"demo_date": today, "bdm": bdm, "shops": out}


@router.get("/shops/{outlet_code}")
def shop_detail(outlet_code: str):
    """Everything the BDM entered for one shop, plus its row in the old visit log."""
    with connect() as conn:
        visits = conn.execute("""
            SELECT v.*, b.name AS bdm FROM visits v JOIN bdms b ON b.code = v.bdm_code
            WHERE v.outlet_code = %s ORDER BY v.visit_date DESC
        """, (outlet_code,)).fetchall()
        promises = conn.execute(
            "SELECT visit_id, help, note, due_date, status, reason, closed_on FROM promises "
            "WHERE outlet_code = %s ORDER BY id", (outlet_code,)).fetchall()
        log = conn.execute("""
            SELECT count(*) AS visits, MAX(visit_date) AS last_date,
                   count(*) FILTER (WHERE purpose IS NULL) AS no_purpose
            FROM visit_log WHERE outlet_code = %s
        """, (outlet_code,)).fetchone()
    for v in visits:
        v["time"] = v.pop("visited_at").astimezone(IST).strftime("%I:%M %p")
    return {"visits": visits, "promises": promises, "log": log}
