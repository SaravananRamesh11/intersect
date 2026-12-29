"""The visit screen, the owner code and saving a visit."""
import hashlib
import json
import secrets
from datetime import date
from pathlib import Path

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from db import connect, demo_date
from visit_rules import apply_collection, pay_by, rupees

router = APIRouter(prefix="/api")
CONFIG = json.loads((Path(__file__).parent / "checklists.json").read_text(encoding="utf-8"))
MAX_TRIES = 3
MONEY = Field(0, ge=0, le=1_000_000_000)


class Help(BaseModel):
    type: str
    other: str = Field("", max_length=200)
    due_date: date
    note: str = Field("", max_length=500)


class FollowUp(BaseModel):
    promise_id: int
    done: bool
    reason: str = Field("", max_length=200)
    new_date: date | None = None


class Draft(BaseModel):
    bdm_code: str
    outlet_code: str
    answers: dict[str, str] = {}
    help: Help | None = None
    followups: list[FollowUp] = []
    collected: int = MONEY
    phones: int = Field(0, ge=0, le=10_000)
    order_value: int = MONEY
    paid_now: int = MONEY


class Save(BaseModel):
    draft: Draft
    code_id: int | None = None
    code: str = ""
    reason: str = ""


def bad(message, status=400):
    raise HTTPException(status, message)


def find_outlet(conn, bdm_code, outlet_code):
    row = conn.execute("""
        SELECT o.* FROM outlets o JOIN bdms b ON b.territory = o.town
        WHERE b.code = %s AND o.code = %s AND o.duplicate_of IS NULL
    """, (bdm_code, outlet_code)).fetchone()
    return row or bad("This shop is not in your territory.", 404)


def open_dues(conn, outlet_code):
    return conn.execute(
        "SELECT id, remaining FROM dues WHERE outlet_code = %s AND remaining > 0 ORDER BY id",
        (outlet_code,)).fetchall()


def open_promises(conn, outlet_code):
    return conn.execute(
        "SELECT id, help, note, due_date, status, reason FROM promises "
        "WHERE outlet_code = %s AND status <> 'done' ORDER BY due_date, id",
        (outlet_code,)).fetchall()


def keys_for(outlet_type, kind):
    return [k for k in CONFIG["types"][outlet_type] if CONFIG["items"][k]["kind"] in kind]


def check(conn, draft, outlet, today):
    """Validate a draft and work out the money. Returns the figures the owner sees."""
    visited = conn.execute("SELECT 1 FROM visits WHERE outlet_code = %s AND visit_date = %s",
                           (outlet["code"], today)).fetchone()
    if visited:
        bad("A visit to this shop is already saved for today.", 409)
    if set(draft.answers) - set(keys_for(outlet["type"], ("text", "text_help"))):
        bad("These answers do not match this shop's checklist.")
    if any(len(v) > 500 for v in draft.answers.values()):
        bad("Keep each answer under 500 characters.")
    if draft.help:
        if draft.help.type not in CONFIG["help_types"]:
            bad("Choose the help agreed.")
        if draft.help.type == "Other" and not draft.help.other.strip():
            bad("Describe the other help.")
        if draft.help.due_date < today:
            bad("The help date cannot be in the past.")
    open_ids = {p["id"] for p in open_promises(conn, outlet["code"])}
    answered = [f.promise_id for f in draft.followups]
    if len(set(answered)) != len(answered) or set(answered) - open_ids:
        bad("The earlier help has changed. Reload this shop.", 409)
    for f in draft.followups:
        if not f.done:
            if not f.reason.strip():
                bad("Say why the help was not done.")
            if not f.new_date or f.new_date < today:
                bad("Choose a new date for the help, today or later.")
    if (draft.phones == 0) != (draft.order_value == 0):
        bad("Enter both the number of phones and the order value.")
    if draft.paid_now > draft.order_value:
        bad("Paid now cannot be more than the order value.")
    due_before = sum(d["remaining"] for d in open_dues(conn, outlet["code"]))
    if draft.collected > due_before:
        bad(f"Only {rupees(due_before)} is due, so you cannot collect more.")
    new_due = draft.order_value - draft.paid_now
    return {
        "new_due": new_due,
        "pay_by": pay_by(today, outlet["credit_days"]) if new_due else None,
        "total_due": due_before - draft.collected + new_due,
    }


def fingerprint(draft, today):
    """Any change to the details gives a different value, which cancels the code."""
    body = json.dumps([draft.model_dump(mode="json"), str(today)], sort_keys=True)
    return hashlib.sha256(body.encode()).hexdigest()


def help_label(item):
    return item.other.strip() if item.type == "Other" else item.type


@router.get("/bdms/{bdm_code}/outlets/{outlet_code}")
def visit_screen(bdm_code: str, outlet_code: str):
    with connect() as conn:
        outlet = find_outlet(conn, bdm_code, outlet_code)
        today = demo_date(conn)
        units = {r["month"]: r["units"] for r in conn.execute(
            "SELECT month, units FROM billing WHERE outlet_code = %s", (outlet_code,))}
        saved = conn.execute(
            "SELECT confirmed FROM visits WHERE outlet_code = %s AND visit_date = %s",
            (outlet_code, today)).fetchone()
        return {
            "demo_date": today,
            "outlet": {
                "code": outlet["code"], "name": outlet["name"], "type": outlet["type"],
                "owner_name": outlet["owner_name"], "phone": outlet["phone"],
                "june": units.get("2026-06", 0), "july": units.get("2026-07", 0),
                "history": [units.get(f"2026-{m:02}", 0) for m in range(2, 8)],  # Feb to Jul
            },
            "due": sum(d["remaining"] for d in open_dues(conn, outlet_code)),
            "overdue": conn.execute(
                "SELECT COALESCE(SUM(remaining), 0)::bigint AS n FROM dues "
                "WHERE outlet_code = %s AND pay_by < %s", (outlet_code, today)).fetchone()["n"],
            "promises": open_promises(conn, outlet_code),
            "checklist": [{"key": k, **CONFIG["items"][k]} for k in CONFIG["types"][outlet["type"]]],
            "help_types": CONFIG["help_types"],
            "reasons": CONFIG["unconfirmed_reasons"],
            "saved": saved,
        }


@router.post("/visits/code")
def send_code(draft: Draft):
    with connect() as conn:
        outlet = find_outlet(conn, draft.bdm_code, draft.outlet_code)
        if not outlet["phone"]:
            bad("No phone number for this owner. Save as Unconfirmed.")
        today = demo_date(conn)
        # A code is only sent for a complete checklist. (Unconfirmed saves are never blocked.)
        for key in keys_for(outlet["type"], ("text", "text_help")):
            if not draft.answers.get(key, "").strip():
                bad(f"Fill in \"{CONFIG['items'][key]['label']}\" before sending the code.")
        money = check(conn, draft, outlet, today)
        earlier = {p["id"]: p["help"] for p in open_promises(conn, outlet["code"])}
        if set(earlier) - {f.promise_id for f in draft.followups}:
            bad("Mark the earlier help as done or not done before sending the code.")
        code = f"{secrets.randbelow(10_000):04}"
        conn.execute("UPDATE owner_codes SET used = true WHERE outlet_code = %s", (outlet["code"],))
        row = conn.execute("""
            INSERT INTO owner_codes (outlet_code, code, draft_hash, expires_at)
            VALUES (%s, %s, %s, now() + interval '10 minutes') RETURNING id
        """, (outlet["code"], code, fingerprint(draft, today))).fetchone()

    # DEMO ONLY: a real build would send this by SMS and never return the code here.
    lines = []
    if keys_for(outlet["type"], ("text",)).count("holding_back"):
        lines.append(["Holding back", draft.answers.get("holding_back") or "Not noted"])
    for f in draft.followups:
        lines.append([f"Earlier: {earlier[f.promise_id]}",
                      "Done" if f.done else f"Not done, now {f.new_date:%d %b}"])
    lines.append(["Help agreed", f"{help_label(draft.help)} by {draft.help.due_date:%d %b}"
                  if draft.help else "No help agreed"])
    lines.append(["Due collected", f"{rupees(draft.collected)}"])
    lines.append(["New order", f"{draft.phones} phones, {rupees(draft.order_value)}"
                  if draft.phones else "No order"])
    lines.append(["Paid now", f"{rupees(draft.paid_now)}"])
    lines.append(["New due", f"{rupees(money['new_due'])}"])
    if money["pay_by"]:
        lines.append(["Pay by", f"{money['pay_by']:%d %b %Y}"])
    return {"code_id": row["id"], "code": code, "phone": outlet["phone"],
            "shop": outlet["name"], "lines": lines}


def verify_code(body, today):
    """Check the owner code. A wrong try is committed before the error is raised."""
    with connect() as conn:
        row = conn.execute("""
            SELECT *, expires_at < now() AS expired FROM owner_codes
            WHERE id = %s AND outlet_code = %s FOR UPDATE
        """, (body.code_id, body.draft.outlet_code)).fetchone()
        if not row or row["used"] or row["draft_hash"] != fingerprint(body.draft, today):
            error = "This code is no longer valid. Send a new one."
        elif row["expired"]:
            error = "The code has expired. Send a new one."
        elif row["tries"] >= MAX_TRIES:
            error = "Too many wrong tries. Send a new code."
        elif body.code.strip() != row["code"]:
            conn.execute("UPDATE owner_codes SET tries = tries + 1 WHERE id = %s", (row["id"],))
            left = MAX_TRIES - row["tries"] - 1
            plural = "try" if left == 1 else "tries"
            error = f"Wrong code. {left} {plural} left." if left else "Wrong code. Send a new one."
        else:
            return
    bad(error)


@router.post("/visits")
def save_visit(body: Save):
    draft = body.draft
    confirmed = body.code_id is not None
    if not confirmed and body.reason not in CONFIG["unconfirmed_reasons"]:
        bad("Choose why there is no code.")
    with connect() as conn:
        today = demo_date(conn)
    if confirmed:
        verify_code(body, today)

    with connect() as conn:  # one transaction
        outlet = find_outlet(conn, draft.bdm_code, draft.outlet_code)
        conn.execute("SELECT 1 FROM outlets WHERE code = %s FOR UPDATE", (outlet["code"],))
        money = check(conn, draft, outlet, today)
        visit_id = conn.execute("""
            INSERT INTO visits (bdm_code, outlet_code, visit_date, confirmed, unconfirmed_reason,
                                answers, collected, phones, order_value, paid_now)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
        """, (draft.bdm_code, outlet["code"], today, confirmed,
              None if confirmed else body.reason, Jsonb(draft.answers), draft.collected,
              draft.phones, draft.order_value, draft.paid_now)).fetchone()["id"]
        dues = [(d["id"], d["remaining"]) for d in open_dues(conn, outlet["code"])]
        for due_id, remaining in apply_collection(dues, draft.collected):
            conn.execute("UPDATE dues SET remaining = %s WHERE id = %s", (remaining, due_id))
        if money["new_due"]:
            conn.execute("""
                INSERT INTO dues (visit_id, outlet_code, amount, remaining, pay_by)
                VALUES (%s, %s, %s, %s, %s)
            """, (visit_id, outlet["code"], money["new_due"], money["new_due"], money["pay_by"]))
        for f in draft.followups:
            if f.done:
                conn.execute("UPDATE promises SET status = 'done', closed_on = %s WHERE id = %s",
                             (today, f.promise_id))
            else:
                conn.execute(
                    "UPDATE promises SET status = 'not_done', reason = %s, due_date = %s WHERE id = %s",
                    (f.reason.strip(), f.new_date, f.promise_id))
        if draft.help:
            conn.execute("""
                INSERT INTO promises (visit_id, outlet_code, bdm_code, help, note, due_date)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (visit_id, outlet["code"], draft.bdm_code, help_label(draft.help),
                  draft.help.note.strip() or None, draft.help.due_date))
        if confirmed:
            conn.execute("UPDATE owner_codes SET used = true WHERE id = %s", (body.code_id,))
    return {"confirmed": confirmed, "total_due": money["total_due"]}
