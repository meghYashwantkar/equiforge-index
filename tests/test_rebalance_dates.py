import unittest
from datetime import date
from src.rebalance_calendar import get_rebalance_dates, get_quarter_end_trading_day


class TestRebalanceDates(unittest.TestCase):
    def test_current_date_2026_11_25(self):
        """With today = 2026-11-25, Last must be 2026-09-30 and Next must be 2026-12-31."""
        res = get_rebalance_dates("2026-11-25")
        self.assertEqual(res["last_rebalance"], "2026-09-30")
        self.assertEqual(res["last_rebalance_formatted"], "30 Sep 2026")
        self.assertEqual(res["next_rebalance"], "2026-12-31")
        self.assertEqual(res["next_rebalance_formatted"], "31 Dec 2026")

    def test_boundary_date_2026_12_31(self):
        """
        On boundary day 2026-12-31:
        Last rebalance is <= today, so it includes 2026-12-31.
        Next rebalance is > today, so it is 2027-03-31.
        """
        res = get_rebalance_dates("2026-12-31")
        self.assertEqual(res["last_rebalance"], "2026-12-31")
        self.assertEqual(res["last_rebalance_formatted"], "31 Dec 2026")
        self.assertEqual(res["next_rebalance"], "2027-03-31")
        self.assertEqual(res["next_rebalance_formatted"], "31 Mar 2027")

    def test_year_rollover_2027_01_05(self):
        """
        After year rollover with today = 2027-01-05:
        Last rebalance is 2026-12-31, Next rebalance is 2027-03-31.
        """
        res = get_rebalance_dates("2027-01-05")
        self.assertEqual(res["last_rebalance"], "2026-12-31")
        self.assertEqual(res["last_rebalance_formatted"], "31 Dec 2026")
        self.assertEqual(res["next_rebalance"], "2027-03-31")
        self.assertEqual(res["next_rebalance_formatted"], "31 Mar 2027")

    def test_weekend_rollback(self):
        """
        Test that month-ends on weekends roll back to the preceding Friday (or open trading day).
        e.g. 2024-06-30 was Sunday -> Friday 2024-06-28.
        2023-09-30 was Saturday -> Friday 2023-09-29.
        2023-12-31 was Sunday -> Friday 2023-12-29.
        """
        d_jun_2024 = get_quarter_end_trading_day(2024, 6)
        self.assertEqual(d_jun_2024, date(2024, 6, 28))
        self.assertEqual(d_jun_2024.weekday(), 4)  # Friday

        d_sep_2023 = get_quarter_end_trading_day(2023, 9)
        self.assertEqual(d_sep_2023, date(2023, 9, 29))
        self.assertEqual(d_sep_2023.weekday(), 4)  # Friday

        d_dec_2023 = get_quarter_end_trading_day(2023, 12)
        self.assertEqual(d_dec_2023, date(2023, 12, 29))
        self.assertEqual(d_dec_2023.weekday(), 4)  # Friday

    def test_display_format(self):
        """Test DD MMM YYYY display format."""
        res = get_rebalance_dates("2026-05-15")
        self.assertEqual(res["last_rebalance"], "2026-03-31")
        self.assertEqual(res["last_rebalance_formatted"], "31 Mar 2026")
        self.assertEqual(res["next_rebalance"], "2026-06-30")
        self.assertEqual(res["next_rebalance_formatted"], "30 Jun 2026")


if __name__ == "__main__":
    unittest.main()

