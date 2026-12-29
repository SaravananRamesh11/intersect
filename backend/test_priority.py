import unittest
from collections import Counter
from datetime import date

from priority import todays_list


def shop(code, june=0, july=0, before=False, kind="General Trade", **extra):
    return {"code": code, "type": kind, "june": june, "july": july,
            "billed_before_july": before or june > 0, "avg_units": june, **extra}


def stopped(n):
    return [shop(f"S{i:02}", june=10 + i) for i in range(n)]


def drops(n):
    return [shop(f"D{i:02}", june=20, july=5) for i in range(n)]


def overdue(n):
    return [shop(f"O{i:02}", overdue_due=True) for i in range(n)]


def mix(shops):
    return Counter(s["reason_key"] for s in todays_list(shops))


class TodaysList(unittest.TestCase):
    def test_no_other_reasons_gives_4_and_3(self):
        self.assertEqual(mix(stopped(10) + drops(10)), {"stopped": 4, "drop": 3})

    def test_one_other(self):
        self.assertEqual(mix(overdue(1) + stopped(10) + drops(10)),
                         {"overdue_due": 1, "stopped": 4, "drop": 2})

    def test_two_or_more_others_take_only_two_slots(self):
        self.assertEqual(mix(overdue(5) + stopped(10) + drops(10)),
                         {"overdue_due": 2, "stopped": 3, "drop": 2})

    def test_short_group_is_filled_by_the_other(self):
        self.assertEqual(mix(stopped(10) + drops(1)), {"stopped": 6, "drop": 1})
        self.assertEqual(mix(stopped(1) + drops(10)), {"stopped": 1, "drop": 6})

    def test_both_short_uses_longest_unvisited(self):
        never = shop("N1")
        old = shop("N2", last_visit=date(2026, 5, 1))
        recent = shop("N3", last_visit=date(2026, 7, 30))
        codes = [s["code"] for s in todays_list([recent, old, never] + stopped(1))]
        self.assertEqual(codes, ["S00", "N1", "N2", "N3"])

    def test_multi_yard_first_then_higher_billing(self):
        big = shop("M1", june=1, kind="Multi-Yard")
        codes = [s["code"] for s in todays_list(stopped(5) + [big])]
        self.assertEqual(codes[:3], ["M1", "S04", "S03"])

    def test_stopped_reason_names_the_last_billed_month(self):
        quiet = shop("Q1", before=True, last_billed="2026-04")
        self.assertEqual(todays_list([quiet])[0]["reason"], "Stopped billing: last billed in April")

    def test_visited_drops_off_unless_overdue(self):
        seen = shop("V1", june=50, visited_this_week=True)
        owing = shop("V2", overdue_due=True, visited_this_week=True)
        self.assertEqual([s["code"] for s in todays_list([seen, owing])], ["V2"])


if __name__ == "__main__":
    unittest.main()
