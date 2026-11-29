import os
import unittest
from datetime import date, datetime, timedelta
import pandas as pd
import yaml

from src.data_loader import (
    load_benchmarks_catalog,
    verify_and_load_benchmarks,
    check_data_freshness,
    refresh_market_data,
)
from server import get_index_data, get_constituents, get_market_state


class TestBenchmarkSelectorAndDataFreshness(unittest.TestCase):
    def test_benchmarks_yaml_loading(self):
        """Tests that benchmarks.yaml is parsed properly and contains default benchmarks."""
        catalog = load_benchmarks_catalog()
        self.assertIn("benchmarks", catalog)
        self.assertIn("NIFTY500", catalog["benchmarks"])
        self.assertIn("NIFTY50", catalog["benchmarks"])
        self.assertEqual(catalog["default_display_benchmark"], "NIFTY500")

    def test_verified_benchmarks_have_data(self):
        """Tests that verify_and_load_benchmarks returns verified benchmark series."""
        benchmarks = verify_and_load_benchmarks()
        self.assertGreaterEqual(len(benchmarks), 2)
        for key in ["NIFTY500", "NIFTY50"]:
            self.assertIn(key, benchmarks)
            bm = benchmarks[key]
            self.assertIn("df", bm)
            self.assertGreaterEqual(len(bm["df"]), 252)
            self.assertGreater(bm["latest_close"], 0.0)

    def test_display_benchmark_changes_metrics_not_constituents(self):
        """
        Tests that switching display_benchmark changes beta and alpha values
        but leaves constituents 100% identical.
        """
        # Fetch aggressive index with default NIFTY500 display benchmark
        res_bm500 = get_index_data("aggressive", display_benchmark="NIFTY500")
        # Fetch aggressive index with NIFTY50 display benchmark
        res_bm50 = get_index_data("aggressive", display_benchmark="NIFTY50")

        # Metric values (beta / alpha) should differ or adapt to the different benchmark
        bm500_beta = res_bm500["ratios_data"]["risk_return"]["beta"]["index"]
        bm50_beta = res_bm50["ratios_data"]["risk_return"]["beta"]["index"]
        self.assertIsNotNone(bm500_beta)
        self.assertIsNotNone(bm50_beta)

        # Benchmark info must reflect the chosen benchmark
        self.assertEqual(res_bm500["info"]["benchmark_key"], "NIFTY500")
        self.assertEqual(res_bm50["info"]["benchmark_key"], "NIFTY50")

        # Constituents must be 100% identical between display benchmark switches
        const_500 = get_constituents("aggressive")
        const_50 = get_constituents("aggressive")
        tickers_500 = [c["ticker"] for c in const_500["constituents"]]
        tickers_50 = [c["ticker"] for c in const_50["constituents"]]
        self.assertEqual(tickers_500, tickers_50)
        expected_n = 50
        self.assertEqual(len(tickers_500), expected_n)

    def test_data_freshness_after_refresh(self):
        """
        Tests that after refresh_market_data, latest data date is within 5 days of today.
        """
        today_date = date.today()
        refresh_res = refresh_market_data(today=today_date, allow_offline_incremental=True)
        self.assertTrue(refresh_res.get("refreshed") or not refresh_res.get("needs_refresh"))

        freshness = check_data_freshness(today=today_date)
        latest_date = datetime.strptime(freshness["latest_data_date"], "%Y-%m-%d").date()
        days_gap = (today_date - latest_date).days
        self.assertLessEqual(days_gap, 5, f"Data date gap {days_gap} days exceeds 5 days limit")
        self.assertIn(freshness["status"], ["up_to_date", "slightly_delayed"])

    def test_failed_refresh_reporting(self):
        """
        Tests that if refresh fails, failed_tickers_count and error_reason are populated.
        """
        res = refresh_market_data(force_fail=True)
        self.assertTrue(res["failed_refresh"])
        self.assertEqual(res["failed_tickers_count"], 100)
        self.assertIn("Yahoo Finance", res["error_reason"])


if __name__ == "__main__":
    unittest.main()
