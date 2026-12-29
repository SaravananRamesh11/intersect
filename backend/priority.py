"""Who to visit today. Pure functions, no database, so the rules are easy to test.

Seven slots: up to 2 "other" (overdue dues, then agreed help not done), and the
rest split between shops that stopped billing and shops whose billing fell.
"""
from calendar import month_name
from datetime import date

SLOTS = 7
# other shops listed -> (stopped slots, drop slots)
SPLIT = {0: (4, 3), 1: (4, 2), 2: (3, 2)}
MONTH_NAMES = ("June", "July")


def reason_for(shop):
    """Return (key, text) for why this shop needs a visit. First match wins."""
    june, july = shop["june"], shop["july"]
    if shop.get("overdue_due"):
        return "overdue_due", "Payment overdue"
    if shop.get("help_not_done"):
        return "help_not_done", f"Agreed help not done: {shop['help_not_done']}"
    if july == 0 and shop["billed_before_july"]:
        if june:
            return "stopped", f"Stopped billing: {june} in {MONTH_NAMES[0]}, 0 in {MONTH_NAMES[1]}"
        last_billed = shop.get("last_billed")  # "2026-04"
        when = month_name[int(last_billed[-2:])] if last_billed else f"before {MONTH_NAMES[0]}"
        return "stopped", f"Stopped billing: last billed in {when}"
    if july < june:
        return "drop", f"Billing fell: {june} in {MONTH_NAMES[0]}, {july} in {MONTH_NAMES[1]}"
    last = shop.get("last_visit")
    return "unvisited", f"Last visit {last.day} {last:%b}" if last else "No visit on record"


def _value(shop):
    """Order inside one reason: Multi-Yard first, then higher average billing."""
    return (shop["type"] != "Multi-Yard", -shop["avg_units"], shop["code"])


def _group(shops, key):
    return sorted((s for s in shops if s["reason_key"] == key), key=_value)


def ranked(shops):
    """Every shop with its reason, in priority order (used for "All my shops")."""
    for shop in shops:
        shop["reason_key"], shop["reason"] = reason_for(shop)
    unvisited = sorted(_group(shops, "unvisited"),
                       key=lambda s: s.get("last_visit") or date.min)
    return (_group(shops, "overdue_due") + _group(shops, "help_not_done")
            + _group(shops, "stopped") + _group(shops, "drop") + unvisited)


def todays_list(shops):
    """The seven shops for today."""
    # A shop visited this week drops off, unless money or help is overdue.
    due = [s for s in ranked(shops)
           if not s.get("visited_this_week") or s.get("overdue_due") or s.get("help_overdue")]
    other = [s for s in due if s["reason_key"] in ("overdue_due", "help_not_done")]
    stopped = [s for s in due if s["reason_key"] == "stopped"]
    drop = [s for s in due if s["reason_key"] == "drop"]
    unvisited = [s for s in due if s["reason_key"] == "unvisited"]

    n_other = min(len(other), 2)
    n_stopped, n_drop = SPLIT[n_other]
    # A short group gives its free slots to the other one.
    n_stopped += max(0, n_drop - len(drop))
    n_drop += max(0, SPLIT[n_other][0] - len(stopped))

    chosen = other[:n_other] + stopped[:n_stopped] + drop[:n_drop]
    spare = other[n_other:] + unvisited
    return chosen + spare[:SLOTS - len(chosen)]
