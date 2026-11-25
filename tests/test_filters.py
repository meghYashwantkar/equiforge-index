"""
Unit Tests for src/filters.py.
"""
import unittest
import numpy as np
import pandas as pd
from src.filters import (
    check_market_cap,
    check_liquidity,
    check_history,
    apply_common_filters,
    apply_aggressive_filters,
    apply_volatile_low_filters
)

class TestFilters(unittest.TestCase):
    def setUp(self):
        np.random.seed(100)
        n = 300
        dates = pd.date_range("2020-01-01", periods=n, freq="B")
        # Uptrending series
        trend = np.linspace(50, 150, n)
        noise = np.random.normal(0, 2, n)
        close = trend + noise
        high = close + np.random.uniform(1, 3, n)
        low = close - np.random.uniform(1, 3, n)
        open_p = (high + low) / 2.0
        volume = np.random.uniform(500000, 1500000, n)

        self.stock_df = pd.DataFrame({
            "open": open_p,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume
        }, index=dates)

        # Benchmark
        bench = 1000 + np.linspace(0, 200, n) + np.random.normal(0, 1, n)
        self.bench_close = pd.Series(bench, index=dates)

        self.config = {
            "common_rules": {
                "min_mcap_cr": 10000.0,
                "max_mcap_cr": 100000.0,
                "min_avg_turnover_cr": 5.0,
                "min_history_days": 252
            },
            "aggressive_index": {
                "hard_filters": {
                    "close_gt_200_dma": True,
                    "dma_50_gt_200": True,
                    "adx_min": 10.0,
                    "high_52w_distance_pct": 0.20,
                    "beta_min": 0.5,
                    "enforce_fundamentals": False
                },
                "optional_toggles": {
                    "rsi_filter_enabled": False,
                    "volume_gt_50dma": False
                }
            },
            "volatile_index": {
                "low_mode_filters": {
                    "close_gt_200_dma": True,
                    "max_drawdown_2y_limit": -0.40,
                    "downside_dev_lowest_quartile": True
                }
            }
        }

    def test_check_market_cap(self):
        self.assertTrue(check_market_cap(15000.0, 10000.0, 100000.0))
        self.assertFalse(check_market_cap(8000.0, 10000.0, 100000.0))
        self.assertFalse(check_market_cap(150000.0, 10000.0, 100000.0))
        self.assertFalse(check_market_cap(np.nan, 10000.0, 100000.0))

    def test_check_liquidity(self):
        # 100 price * 1,000,000 vol / 1e7 = 10 Cr daily turnover >= 5 Cr
        self.assertTrue(check_liquidity(self.stock_df["close"], self.stock_df["volume"], 63, 5.0))
        # Low volume -> fails
        low_vol = pd.Series(100.0, index=self.stock_df.index)
        self.assertFalse(check_liquidity(self.stock_df["close"], low_vol, 63, 5.0))

    def test_check_history(self):
        self.assertTrue(check_history(self.stock_df["close"], 252))
        self.assertFalse(check_history(self.stock_df["close"][:100], 252))

    def test_apply_common_filters(self):
        passed, details = apply_common_filters(self.stock_df["close"], self.stock_df["volume"], 25000.0, self.config)
        self.assertTrue(passed)
        self.assertTrue(details["has_history"])
        self.assertTrue(details["has_liquidity"])
        self.assertTrue(details["has_market_cap"])

    def test_apply_aggressive_filters(self):
        passed, checks = apply_aggressive_filters(self.stock_df, self.bench_close, self.config)
        self.assertTrue(checks["close_gt_200_dma"])
        self.assertTrue(checks["dma_50_gt_200"])

    def test_apply_volatile_low_filters(self):
        all_dd = pd.Series({"STOCK1": 0.10, "STOCK2": 0.20, "STOCK3": 0.30, "STOCK4": 0.40})
        passed, checks = apply_volatile_low_filters(self.stock_df, all_dd, "STOCK1", self.config)
        self.assertTrue(checks["close_gt_200_dma"])
        self.assertTrue(checks["mdd_better_than_limit"])
        self.assertTrue(checks["downside_dev_lowest_quartile"])

if __name__ == "__main__":
    unittest.main()

