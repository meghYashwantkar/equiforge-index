"""
Unit Tests for src/indicators.py.
"""
import unittest
import numpy as np
import pandas as pd
from src.indicators import (
    calculate_sma,
    calculate_ema,
    calculate_atr,
    calculate_adx,
    calculate_rsi,
    calculate_macd,
    calculate_roc,
    calculate_roc_12_1,
    calculate_bollinger_width,
    calculate_rolling_volatility,
    calculate_beta,
    calculate_downside_deviation,
    calculate_max_drawdown,
    calculate_52w_high_distance,
    calculate_gap_frequency,
    calculate_obv,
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
        sma50 = calculate_sma(self.df["close"], 50)
        self.assertEqual(len(sma50), len(self.df))
        self.assertTrue(np.isnan(sma50.iloc[0]))
        self.assertFalse(np.isnan(sma50.iloc[55]))
        self.assertAlmostEqual(sma50.iloc[49], self.df["close"].iloc[:50].mean(), places=4)

    def test_atr(self):
        atr = calculate_atr(self.df["high"], self.df["low"], self.df["close"], 14)
        self.assertEqual(len(atr), len(self.df))
        self.assertFalse(np.isnan(atr.iloc[20]))
        self.assertTrue((atr.dropna() > 0).all())

    def test_adx(self):
        adx = calculate_adx(self.df["high"], self.df["low"], self.df["close"], 14)
        self.assertEqual(len(adx), len(self.df))
        valid = adx.dropna()
        self.assertTrue((valid >= 0).all() and (valid <= 100).all())

    def test_rsi(self):
        rsi = calculate_rsi(self.df["close"], 14)
        self.assertEqual(len(rsi), len(self.df))
        valid = rsi.dropna()
        self.assertTrue((valid >= 0).all() and (valid <= 100).all())

    def test_macd(self):
        macd, sig, hist = calculate_macd(self.df["close"], 12, 26, 9)
        self.assertEqual(len(macd), len(self.df))
        self.assertEqual(len(sig), len(self.df))
        self.assertEqual(len(hist), len(self.df))
        np.testing.assert_allclose((macd - sig).dropna(), hist.dropna())

    def test_roc(self):
        roc20 = calculate_roc(self.df["close"], 20)
        expected = (self.df["close"].iloc[20] - self.df["close"].iloc[0]) / self.df["close"].iloc[0]
        self.assertAlmostEqual(roc20.iloc[20], expected, places=5)

    def test_roc_12_1(self):
        roc_12_1 = calculate_roc_12_1(self.df["close"])
        self.assertEqual(len(roc_12_1), len(self.df))
        # Day 260
        idx = 260
        expected = (self.df["close"].iloc[idx - 21] - self.df["close"].iloc[idx - 252]) / self.df["close"].iloc[idx - 252]
        self.assertAlmostEqual(roc_12_1.iloc[idx], expected, places=5)

    def test_bollinger_width(self):
        bw = calculate_bollinger_width(self.df["close"], 20)
        self.assertTrue((bw.dropna() > 0).all())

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
        self.assertTrue((dist.dropna() <= 0.0001).all())

    def test_gap_frequency(self):
        gf = calculate_gap_frequency(self.df["open"], self.df["close"], 0.025, 252)
        self.assertTrue((gf.dropna() >= 0.0).all() and (gf.dropna() <= 1.0).all())

    def test_obv(self):
        obv = calculate_obv(self.df["close"], self.df["volume"])
        self.assertEqual(len(obv), len(self.df))

    def test_winsorized_zscore(self):
        s = pd.Series([10.0, 12.0, 11.0, 9.0, 100.0, 10.5])
        z = winsorized_zscore(s, clip_limit=3.0)
        self.assertTrue((z >= -3.0).all() and (z <= 3.0).all())
        self.assertAlmostEqual(z.mean(), 0.0, places=1)

if __name__ == "__main__":
    unittest.main()

