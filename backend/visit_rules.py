"""Money and date rules for a visit. Pure functions."""
from datetime import date, datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def real_today() -> date:
    """The calendar date in India, wherever the server is."""
    return datetime.now(IST).date()


def current_date(start: date, anchor: date, now: date) -> date:
    """Demo "today": the stored date plus the real days passed since the anchor."""
    return start + (now - anchor)


def rupees(amount: int) -> str:
    """Indian grouping: 210000 -> ₹2,10,000."""
    head, tail = str(amount)[:-3], str(amount)[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join(groups + [tail])


def week_start(today: date) -> date:
    return today - timedelta(days=today.weekday())


def pay_by(visit_date: date, credit_days: int) -> date:
    """Overdue from the day after this date, so 0 days is overdue the next day."""
    return visit_date + timedelta(days=credit_days)


def apply_collection(dues, amount):
    """Pay the oldest due first. dues = [(id, remaining)], oldest first.

    Returns [(id, new_remaining)] for the dues that changed.
    """
    if amount > sum(remaining for _, remaining in dues):
        raise ValueError("Cannot collect more than is due.")
    changed = []
    for due_id, remaining in dues:
        if amount <= 0:
            break
        paid = min(remaining, amount)
        amount -= paid
        changed.append((due_id, remaining - paid))
    return changed
