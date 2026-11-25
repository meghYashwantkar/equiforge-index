"""
Integration tests for Quantitative Backtesting Engine (src/backtest.py).
"""

import unittest
import yaml
import pandas as pd
from src.data_loader import load_all_market_data
from src.backtest import BacktestEngine


class TestBacktestEngine(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with open("config.yaml", "r") as f:
            cls.config = yaml.safe_load(f)

        (
            cls.stock_dfs,
            cls.benchmark_df,
            cls.benchmark_ticker,
            cls.universe_df,
            cls.fundamentals
        ) = load_all_market_data(cls.config)

        cls.engine = BacktestEngine(
            config=cls.config,
            stock_dfs=cls.stock_dfs,
            benchmark_df=cls.benchmark_df,
            benchmark_ticker=cls.benchmark_ticker,
            universe_df=cls.universe_df,
            fundamentals=cls.fundamentals
        )

    def test_aggressive_index_backtest(self):
        res = self.engine.run_backtest(index_type="aggressive")
        self.assertIn("daily_index", res)
        self.assertIn("metrics", res)
        self.assertIn("latest_constituents", res)
        self.assertIn("rebalance_history", res)

        daily = res["daily_index"]
        self.assertGreater(len(daily), 1000)
        self.assertIn("tri_index", daily.columns)
        self.assertIn("net_index", daily.columns)
        self.assertIn("benchmark_index", daily.columns)

        m = res["metrics"]
        self.assertGreater(m["cagr_gross"], 0.0)
        self.assertIn("sharpe_gross", m)
        self.assertIn("max_drawdown_gross", m)

        constituents = res["latest_constituents"]
        expected_n = self.config.get("common_rules", {}).get("n_constituents", 100)
        self.assertEqual(len(constituents), expected_n)

    def test_volatile_high_index_backtest(self):
        res = self.engine.run_backtest(index_type="volatile", volatile_mode="high")
        self.assertIn("daily_index", res)
        daily = res["daily_index"]
        self.assertGreater(len(daily), 1000)
        m = res["metrics"]
        self.assertGreater(m["volatility_gross"], 0.10)

    def test_volatile_low_index_backtest(self):
        res = self.engine.run_backtest(index_type="volatile", volatile_mode="low")
        self.assertIn("daily_index", res)
        daily = res["daily_index"]
        self.assertGreater(len(daily), 1000)
        m = res["metrics"]
        self.assertGreater(m["cagr_gross"], 0.0)


if __name__ == "__main__":
    unittest.main()

