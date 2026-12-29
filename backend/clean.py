"""Cleaning rules for the four supplied CSVs. The files themselves are never edited."""
import csv
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

TOWNS = {"chennai", "coimbatore", "dindigul", "erode", "karur", "madurai",
         "salem", "thanjavur", "tirunelveli", "tirupur", "trichy", "vellore"}
TOWN_ALIASES = {"cbe": "coimbatore", "madras": "chennai", "mdu": "madurai",
                "nellai": "tirunelveli", "tanjore": "thanjavur",
                "tiruppur": "tirupur", "tiruchirappalli": "trichy"}
PURPOSES = {"followup": "Follow up", "follow up": "Follow up",
            "routine": "Routine visit", "routine visit": "Routine visit"}


def read(name):
    with open(DATA / name, newline="", encoding="utf-8-sig") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def town(raw):
    key = raw.strip().lower()
    key = TOWN_ALIASES.get(key, key)
    if key not in TOWNS:
        raise ValueError(f"Unknown town: {raw!r}. Add it to clean.py before loading.")
    return key.title()


def date(raw):
    if not raw:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%y"):  # slash dates are day first
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unknown date format: {raw!r}")


def phone(raw):
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits if len(digits) == 10 else None


def credit_days(raw):
    match = re.match(r"\d+", raw)
    return int(match.group()) if match else 0  # COD and blank -> 0


def bdms():
    return [{"code": r["BDM Code"], "name": r["Name"], "territory": town(r["Territory"]),
             "phone": phone(r["Phone"]), "joined": date(r["Joined"])}
            for r in read("bdms.csv")]


def outlets():
    rows = [{
        "code": r["Outlet Code"], "name": r["Outlet Name"] or r["Outlet Code"],
        "type": r["Type"], "town": town(r["Town"]), "owner_name": r["Owner Name"] or None,
        "phone": phone(r["Phone"]), "onboarded": date(r["Onboarded"]),
        "credit_days": credit_days(r["Credit Days"]),
        "latitude": float(r["Latitude"]) if r["Latitude"] else None,
        "longitude": float(r["Longitude"]) if r["Longitude"] else None,
        "status": r["Status"].title() or None,
        "duplicate_of": None, "possible_duplicate": False,
    } for r in read("outlets.csv")]
    rows.sort(key=lambda o: o["code"])
    mark_duplicates(rows)
    return rows


def mark_duplicates(rows):
    # Sure duplicate: same name, phone and location. The lowest code is kept.
    first = {}
    for o in rows:
        if o["name"] != o["code"] and o["phone"] and o["latitude"] is not None:
            key = (o["name"].lower(), o["phone"], o["latitude"], o["longitude"])
            keep = first.setdefault(key, o["code"])
            if keep != o["code"]:
                o["duplicate_of"] = keep

    # Possible duplicate: same name (ignoring "- Branch") at the same spot. Flagged only.
    groups = defaultdict(list)
    for o in rows:
        if not o["duplicate_of"] and o["name"] != o["code"] and o["latitude"] is not None:
            base = re.sub(r"\s*-\s*branch$", "", o["name"], flags=re.I).lower()
            groups[(base, round(o["latitude"], 3), round(o["longitude"], 3))].append(o)
    for group in groups.values():
        if len(group) > 1:
            for o in group:
                o["possible_duplicate"] = True


def billing(outlet_rows):
    merged_into = {o["code"]: o["duplicate_of"] or o["code"] for o in outlet_rows}
    totals = defaultdict(lambda: [0, 0])
    for r in read("billing-monthly.csv"):
        total = totals[(merged_into[r["Outlet Code"]], r["Month"])]
        total[0] += int(r["Units"] or 0)
        total[1] += int(r["Value"] or 0)
    return [{"outlet_code": c, "month": m, "units": u, "value": v}
            for (c, m), (u, v) in totals.items()]


def visit_log(outlet_rows):
    merged_into = {o["code"]: o["duplicate_of"] or o["code"] for o in outlet_rows}
    return [{
        "id": r["Visit ID"], "bdm_code": r["BDM Code"],
        "outlet_code": merged_into[r["Outlet Code"]], "visit_date": date(r["Visit Date"]),
        "check_in": r["Check In"] or None,
        "duration_mins": int(r["Duration (mins)"]) if r["Duration (mins)"] else None,
        "purpose": PURPOSES.get(r["Purpose"].lower(), r["Purpose"]) or None,
        "remarks": r["Remarks"] or None,
    } for r in read("visit-log.csv")]
