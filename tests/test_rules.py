import unittest
from datetime import date

from credit_control import rules


def contract(credits, start, end, user_id=None, type_="BASE_QUOTA"):
    return {
        "user_id": user_id,
        "type": type_,
        "credits": credits,
        "start_date": start,
        "end_date": end,
    }


class TotalsTest(unittest.TestCase):
    def setUp(self):
        self.contracts = [
            contract(100, "2026-01-01", "2026-12-31"),
            contract(30, "2026-03-01", "2026-03-31", type_="ADDON_CREDIT"),
            contract(50, "2026-01-01", "2026-12-31", user_id=1),
            contract(20, "2026-03-01", "2026-03-31", user_id=1),
            contract(40, "2026-01-01", "2026-12-31", user_id=2),
        ]

    def test_contract_counts_from_first_to_last_day(self):
        for day, expected in [
            (date(2026, 2, 28), 100),
            (date(2026, 3, 1), 130),
            (date(2026, 3, 31), 130),
            (date(2026, 4, 1), 100),
        ]:
            self.assertEqual(rules.cap(self.contracts, day), expected, day)

    def test_overlapping_contracts_are_summed_per_user(self):
        day = date(2026, 3, 15)
        self.assertEqual(rules.quota(self.contracts, 1, day), 70)
        self.assertEqual(rules.quota(self.contracts, 2, day), 40)
        self.assertEqual(rules.allocated(self.contracts, day), 110)

    def test_unallocated_and_excess(self):
        day = date(2026, 3, 15)
        self.assertEqual(rules.unallocated(self.contracts, day), 20)
        self.assertEqual(rules.excess(self.contracts, day), 0)

    def test_over_allocated_client_has_no_unallocated_credits(self):
        contracts = [*self.contracts, contract(25, "2026-01-01", "2026-12-31", user_id=3)]
        day = date(2026, 5, 1)
        self.assertEqual(rules.unallocated(contracts, day), 0)
        self.assertEqual(rules.excess(contracts, day), 15)

    def test_no_contract_in_force(self):
        day = date(2027, 1, 1)
        self.assertEqual(rules.cap(self.contracts, day), 0)
        self.assertEqual(rules.quota(self.contracts, 1, day), 0)
        self.assertEqual(rules.unallocated(self.contracts, day), 0)
        self.assertEqual(rules.cap([], day), 0)


class StatusTest(unittest.TestCase):
    def test_status(self):
        item = contract(10, "2026-03-01", "2026-03-31")
        for day, expected in [
            (date(2026, 2, 28), "upcoming"),
            (date(2026, 3, 1), "in_force"),
            (date(2026, 3, 31), "in_force"),
            (date(2026, 4, 1), "ended"),
        ]:
            self.assertEqual(rules.status(item, day), expected, day)

    def test_about_to_end(self):
        base = contract(10, "2026-01-01", "2026-03-31")
        addon = contract(10, "2026-01-01", "2026-03-31", type_="ADDON_CREDIT")
        for day, base_expected, addon_expected in [
            (date(2026, 2, 28), False, False),  # 31 days
            (date(2026, 3, 1), True, False),  # 30 days
            (date(2026, 3, 23), True, False),  # 8 days
            (date(2026, 3, 24), True, True),  # 7 days
            (date(2026, 3, 31), True, True),
            (date(2026, 4, 1), False, False),
        ]:
            self.assertEqual(rules.about_to_end(base, day), base_expected, day)
            self.assertEqual(rules.about_to_end(addon, day), addon_expected, day)

    def test_contract_without_credits_is_never_about_to_end(self):
        item = contract(0, "2026-01-01", "2026-03-31", user_id=1)
        self.assertFalse(rules.about_to_end(item, date(2026, 3, 31)))


class SpendingTest(unittest.TestCase):
    def test_available(self):
        self.assertEqual(rules.available(50, 20), 30)
        self.assertEqual(rules.available(50, 12.5), 37.5)
        self.assertEqual(rules.available(50, 60), 0)

    def test_quota_range(self):
        self.assertEqual(rules.quota_range(50, 10, 20), (20, 60))
        self.assertEqual(rules.quota_range(50, 10, 20.1), (21, 60))
        self.assertEqual(rules.quota_range(50, 10, 60), (60, 60))
        self.assertEqual(rules.quota_range(50, 10, None), (None, 60))

    def test_quota_range_without_valid_value(self):
        minimum, maximum = rules.quota_range(50, 10, 61)
        self.assertGreater(minimum, maximum)

    def test_rounding_ignores_float_noise(self):
        self.assertEqual(rules.whole(sum([0.1] * 30)), 3)

    def test_spent_whole_quota(self):
        self.assertTrue(rules.spent_whole_quota(50, 50))
        self.assertTrue(rules.spent_whole_quota(50, 51))
        self.assertTrue(rules.spent_whole_quota(0, 5))
        self.assertFalse(rules.spent_whole_quota(50, 49.5))
        self.assertFalse(rules.spent_whole_quota(0, 0))


if __name__ == "__main__":
    unittest.main()
