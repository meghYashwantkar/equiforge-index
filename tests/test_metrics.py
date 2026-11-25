"""
Unit tests for Performance Metrics and Risk Analytics (src/metrics.py).
"""

import unittest
import numpy as np
import pandas as pd

from src.metrics import (
    calculate_cagr,
    calculate_annualized_volatility,
    calculate_sharpe_ratio,
    calculate_sortino_ratio,
    calculate_drawdown_series,
    calculate_max_drawdown,
    calculate_beta_alpha,
    calculate_capture_ratios,
    calculate_rolling_returns,
    compute_comprehensive_metrics,
    format_metrics_table
)


class TestMetrics(unittest.TestCase):

    def setUp(self):
        np.random.seed(42)
        dates = pd.date_range("2020-01-01", periods=504, freq="B")
        self.dates = dates

        # Constant 10% annual growth
        daily_ret_const = (1.10) ** (1.0 / 252.0) - 1.0
        p_const = 1000.0 * np.cumprod(np.repeat(1.0 + daily_ret_const, 504))
        self.series_const = pd.Series(p_const, index=dates)

        # Volatile series
        r_strat = np.random.normal(0.0005, 0.015, 504)
        r_bench = np.random.normal(0.0003, 0.012, 504)
        p_strat = 1000.0 * np.cumprod(1.0 + r_strat)
        p_bench = 1000.0 * np.cumprod(1.0 + r_bench)

        self.series_strat = pd.Series(p_strat, index=dates)
        self.series_bench = pd.Series(p_bench, index=dates)

    def test_cagr_constant_growth(self):
        cagr = calculate_cagr(self.series_const, periods_per_year=252)
        self.assertAlmostEqual(cagr, 0.10, places=2)

    def test_annualized_volatility(self):
        ret = self.series_strat.pct_change().dropna()
        vol = calculate_annualized_volatility(ret, periods_per_year=252)
        # 0.015 * sqrt(252) ~= 0.238
        self.assertTrue(0.18 < vol < 0.30)

    def test_sharpe_and_sortino(self):
        sharpe = calculate_sharpe_ratio(self.series_strat, risk_free_rate=0.065)
        sortino = calculate_sortino_ratio(self.series_strat, risk_free_rate=0.065)
        self.assertIsInstance(sharpe, float)
        self.assertIsInstance(sortino, float)

    def test_drawdowns(self):
        dd = calculate_drawdown_series(self.series_strat)
        self.assertTrue((dd <= 0.0001).all())
        mdd = calculate_max_drawdown(self.series_strat)
        self.assertLessEqual(mdd, 0.0)
        self.assertGreaterEqual(mdd, -1.0)

    def test_beta_alpha(self):
        strat_ret = self.series_strat.pct_change().dropna()
        bench_ret = self.series_bench.pct_change().dropna()
        beta, alpha = calculate_beta_alpha(strat_ret, bench_ret, risk_free_rate=0.065)
        self.assertIsInstance(beta, float)
        self.assertIsInstance(alpha, float)

    def test_capture_ratios(self):
        strat_ret = self.series_strat.pct_change().dropna()
        bench_ret = self.series_bench.pct_change().dropna()
        up_cap, down_cap = calculate_capture_ratios(strat_ret, bench_ret)
        self.assertGreater(up_cap, -500.0)
        self.assertLess(up_cap, 500.0)

    def test_rolling_returns(self):
        roll = calculate_rolling_returns(self.series_const, window=252)
        self.assertEqual(len(roll), 504 - 252)
        self.assertAlmostEqual(roll.iloc[-1], 0.10, places=2)

    def test_comprehensive_metrics_and_formatting(self):
        metrics = compute_comprehensive_metrics(
            self.series_strat,
            self.series_bench,
            risk_free_rate=0.065
        )
        self.assertIn("cagr_gross", metrics)
        self.assertIn("sharpe_gross", metrics)
        self.assertIn("max_drawdown_gross", metrics)
        self.assertIn("beta", metrics)
        self.assertIn("alpha", metrics)

        tbl = format_metrics_table(metrics)
        self.assertIsInstance(tbl, pd.DataFrame)
        self.assertGreater(len(tbl), 5)


if __name__ == "__main__":
    unittest.main()

