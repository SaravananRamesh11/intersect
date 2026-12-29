import unittest
from datetime import date

from visit_rules import apply_collection, current_date, pay_by, rupees, week_start


class VisitRules(unittest.TestCase):
    def test_oldest_due_is_paid_first(self):
        self.assertEqual(apply_collection([(1, 100), (2, 200)], 150), [(1, 0), (2, 150)])

    def test_cannot_collect_more_than_due(self):
        with self.assertRaises(ValueError):
            apply_collection([(1, 100)], 101)

    def test_nothing_collected_changes_nothing(self):
        self.assertEqual(apply_collection([(1, 100)], 0), [])

    def test_pay_by_uses_credit_days(self):
        self.assertEqual(pay_by(date(2026, 8, 3), 30), date(2026, 9, 2))
        self.assertEqual(pay_by(date(2026, 8, 3), 0), date(2026, 8, 3))

    def test_rupees_use_indian_grouping(self):
        self.assertEqual([rupees(n) for n in (0, 999, 1000, 210000, 12345678)],
                         ["₹0", "₹999", "₹1,000", "₹2,10,000", "₹1,23,45,678"])

    def test_demo_date_moves_with_the_calendar(self):
        start, anchor = date(2026, 8, 3), date(2026, 12, 29)
        self.assertEqual(current_date(start, anchor, anchor), start)
        self.assertEqual(current_date(start, anchor, date(2027, 1, 1)), date(2026, 8, 6))

    def test_week_starts_on_monday(self):
        self.assertEqual(week_start(date(2026, 8, 9)), date(2026, 8, 3))


if __name__ == "__main__":
    unittest.main()
