"""
Unit Tests for src/indicators.py.
Validates indicators used for fundamentals-led factor construction and overlays.
"""
import unittest
import numpy as np
import pandas as pd
from src.indicators import (
    calculate_sma,
    calculate_ema,
    calculate_atr,
    calculate_roc,
    calculate_roc_12_1,
    calculate_price_to_sma_ratio,
    calculate_rolling_volatility,
    calculate_beta,
    calculate_downside_deviation,
    calculate_max_drawdown,
    calculate_52w_high_distance,
    winsorized_zscore
)

class TestIndicators(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)
        n = 300
        dates = pd.date_range("2020-01-01", periods=n, freq="B")
        prices = 100.0 * np.exp(np.cumsum(np.random.normal(0.0005, 0.015, n)))
        highs = prices * (1.0 + np.random.uniform(0.002, 0.02, n))
        lows = prices * (1.0 - np.random.uniform(0.002, 0.02, n))
        opens = (highs + lows) / 2.0
        volume = np.random.uniform(1e5, 5e5, n)

        self.df = pd.DataFrame({
            "open": opens,
            "high": highs,
            "low": lows,
            "close": prices,
            "volume": volume
        }, index=dates)

        # Benchmark series
        bench_prices = 1000.0 * np.exp(np.cumsum(np.random.normal(0.0004, 0.012, n)))
        self.bench = pd.Series(bench_prices, index=dates)

    def test_sma(self):
        sma200 = calculate_sma(self.df["close"], 200)
        self.assertEqual(len(sma200), len(self.df))
        self.assertTrue(np.isnan(sma200.iloc[0]))
        self.assertFalse(np.isnan(sma200.iloc[205]))
        self.assertAlmostEqual(sma200.iloc[199], self.df["close"].iloc[:200].mean(), places=4)

    def test_ema(self):
        ema20 = calculate_ema(self.df["close"], 20)
        self.assertEqual(len(ema20), len(self.df))
        self.assertFalse(np.isnan(ema20.iloc[-1]))

    def test_atr(self):
        atr = calculate_atr(self.df["high"], self.df["low"], self.df["close"], 14)
        self.assertEqual(len(atr), len(self.df))
        self.assertFalse(np.isnan(atr.iloc[20]))
        self.assertTrue((atr.dropna() > 0).all())

    def test_roc(self):
        roc20 = calculate_roc(self.df["close"], 20)
        expected = (self.df["close"].iloc[20] - self.df["close"].iloc[0]) / self.df["close"].iloc[0]
        self.assertAlmostEqual(roc20.iloc[20], expected, places=5)

    def test_roc_12_1(self):
        roc_12_1 = calculate_roc_12_1(self.df["close"])
        self.assertEqual(len(roc_12_1), len(self.df))
        idx = 260
        expected = (self.df["close"].iloc[idx - 21] - self.df["close"].iloc[idx - 252]) / self.df["close"].iloc[idx - 252]
        self.assertAlmostEqual(roc_12_1.iloc[idx], expected, places=5)

    def test_price_to_sma_ratio(self):
        ratio = calculate_price_to_sma_ratio(self.df["close"], 200)
        self.assertEqual(len(ratio), len(self.df))
        self.assertTrue((ratio.dropna() > 0).all())

    def test_rolling_volatility(self):
        vol = calculate_rolling_volatility(self.df["close"], 252)
        self.assertTrue((vol.dropna() > 0).all())

    def test_beta(self):
        beta = calculate_beta(self.df["close"], self.bench, 252)
        self.assertFalse(np.isnan(beta.iloc[-1]))

    def test_downside_deviation(self):
        dd = calculate_downside_deviation(self.df["close"], 0.0, 252)
        self.assertTrue((dd.dropna() >= 0).all())

    def test_max_drawdown(self):
        mdd = calculate_max_drawdown(self.df["close"], 252)
        self.assertTrue((mdd.dropna() <= 0.0).all())

    def test_52w_high_distance(self):
        dist = calculate_52w_high_distance(self.df["close"], 252)
        self.assertTrue((dist.dropna() <= 0.0).all())

    def test_winsorized_zscore(self):
        s = pd.Series([0.0]*50 + [1000.0, -1000.0])
        z = winsorized_zscore(s, clip_limit=3.0)
        self.assertAlmostEqual(z.max(), 3.0, places=1)
        self.assertAlmostEqual(z.min(), -3.0, places=1)

    def test_sector_neutral_zscore(self):
        s = pd.Series([10.0, 20.0, 30.0, 100.0, 200.0, 300.0])
        groups = pd.Series(["A", "A", "A", "B", "B", "B"])
        z = winsorized_zscore(s, clip_limit=3.0, groups=groups)
        self.assertEqual(len(z), 6)
        # Group A mean should be ~0, Group B mean should be ~0
        self.assertAlmostEqual(z.iloc[:3].mean(), 0.0, places=5)
        self.assertAlmostEqual(z.iloc[3:].mean(), 0.0, places=5)

if __name__ == "__main__":
    unittest.main()
