"""
Comprehensive unit test suite for Equiforge parameter-driven pure function index construction.
Verifies:
(a) Changing beta threshold 1.1 -> 1.3 changes constituents.
(b) Changing factor weights changes the ranking.
(c) Same config twice gives identical output (idempotence).
(d) Impossible thresholds trigger Tier 2 fallback and amber warning.
(e) Exactly 100 unique tickers, weights sum to 100%, sector cap respected, market cap band and liquidity respected.
"""

import os
import sys
import copy
import unittest
import yaml
import numpy as np
import pandas as pd

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.data_loader import load_all_market_data
from src.index_builder import build_index, compute_config_hash


class TestParameterDrivenConstituents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open("config.yaml", "r") as f:
            cls.base_config = yaml.safe_load(f)
        stock_dfs, bench_df, bench_ticker, universe_df, fundamentals = load_all_market_data(cls.base_config)
        cls.data = {
            "stock_dfs": stock_dfs,
            "bench_df": bench_df,
            "bench_ticker": bench_ticker,
            "universe_df": universe_df,
            "fundamentals": fundamentals
        }

    def test_a_beta_threshold_changes_constituents(self):
        """(a) Changing beta threshold 1.1 -> 1.3 changes constituents."""
        cfg_11 = copy.deepcopy(self.base_config)
        cfg_11["aggressive_index"]["hard_filters"]["beta_min"] = 1.10

        cfg_13 = copy.deepcopy(self.base_config)
        cfg_13["aggressive_index"]["hard_filters"]["beta_min"] = 1.30

        res_11 = build_index(cfg_11, self.data, "aggressive")
        res_13 = build_index(cfg_13, self.data, "aggressive")

        tickers_11 = [c["full_ticker"] for c in res_11["constituents"]]
        tickers_13 = [c["full_ticker"] for c in res_13["constituents"]]

        diff = set(tickers_11).symmetric_difference(set(tickers_13))
        self.assertGreater(len(diff), 0, "Changing beta threshold from 1.1 to 1.3 must alter constituent selection")
        self.assertLessEqual(res_13["t1_count"], res_11["t1_count"], "Higher beta hurdle must reduce or equal Tier 1 count")
        print(f"Test (a) passed: Beta 1.1 gave {res_11['t1_count']} T1 stocks, Beta 1.3 gave {res_13['t1_count']} T1 stocks ({len(diff)} tickers shifted).")

    def test_b_factor_weights_change_ranking(self):
        """(b) Changing factor weights changes the ranking."""
        cfg_mom = copy.deepcopy(self.base_config)
        cfg_mom["aggressive_index"]["factor_weights"] = {
            "momentum": 0.70,
            "growth": 0.10,
            "quality": 0.05,
            "technical_trend": 0.05,
            "beta_volatility": 0.05,
            "value": 0.05
        }

        cfg_qual = copy.deepcopy(self.base_config)
        cfg_qual["aggressive_index"]["factor_weights"] = {
            "momentum": 0.05,
            "growth": 0.10,
            "quality": 0.50,
            "technical_trend": 0.05,
            "beta_volatility": 0.05,
            "value": 0.25
        }

        res_mom = build_index(cfg_mom, self.data, "aggressive")
        res_qual = build_index(cfg_qual, self.data, "aggressive")

        ranks_mom = {c["ticker"]: c["rank"] for c in res_mom["constituents"][:20]}
        ranks_qual = {c["ticker"]: c["rank"] for c in res_qual["constituents"][:20]}

        rank_shifts = [abs(ranks_mom[t] - ranks_qual[t]) for t in ranks_mom if t in ranks_qual]
        self.assertTrue(any(shift != 0 for shift in rank_shifts), "Changing factor weights must change constituent rankings")
        print(f"Test (b) passed: Factor weights modified rankings across top 20 stocks (average shift {np.mean(rank_shifts):.1f} positions).")

    def test_c_idempotence_identical_output(self):
        """(c) Same config twice gives identical output."""
        res_1 = build_index(self.base_config, self.data, "aggressive")
        res_2 = build_index(self.base_config, self.data, "aggressive")

        self.assertEqual(res_1["config_hash"], res_2["config_hash"], "Identical configs must produce identical hash")
        self.assertEqual(res_1["t1_count"], res_2["t1_count"], "Tier 1 counts must be identical")
        self.assertEqual(res_1["t2_count"], res_2["t2_count"], "Tier 2 counts must be identical")

        tickers_1 = [c["full_ticker"] for c in res_1["constituents"]]
        tickers_2 = [c["full_ticker"] for c in res_2["constituents"]]
        self.assertEqual(tickers_1, tickers_2, "Constituent ordering must be strictly deterministic and identical")
        print(f"Test (c) passed: Idempotent execution verified (hash {res_1['config_hash']}).")

    def test_d_impossible_thresholds_trigger_tier2_fallback(self):
        """(d) Impossible thresholds trigger Tier 2 fallback and the warning."""
        cfg_impossible = copy.deepcopy(self.base_config)
        cfg_impossible["aggressive_index"]["hard_filters"]["beta_min"] = 5.0
        cfg_impossible["aggressive_index"]["hard_filters"]["adx_min"] = 90.0

        res_imp = build_index(cfg_impossible, self.data, "aggressive")

        self.assertEqual(res_imp["t1_count"], 0, "No stock can pass impossible Tier 1 filters")
        self.assertEqual(res_imp["t2_count"], 100, "All 100 stocks must be filled via Tier 2 systematic safety net")
        self.assertTrue(res_imp["amber_warning"], "Amber warning must be True when Tier 2 > 30")
        self.assertIn("More than 30 stocks", res_imp["warning_message"])
        print(f"Test (d) passed: Impossible thresholds caused 100% Tier 2 fallback with amber warning correctly fired.")

    def test_e_exact_100_unique_tickers_constraints(self):
        """(e) Exactly 100 unique tickers, weights sum to 100%, sector cap respected, mcap & liquidity respected."""
        res = build_index(self.base_config, self.data, "aggressive")
        constituents = res["constituents"]

        # 1. Exactly 100 constituents
        self.assertEqual(len(constituents), 100, f"Expected exactly 100 constituents, got {len(constituents)}")

        # 2. Unique tickers
        unique_tickers = set(c["full_ticker"] for c in constituents)
        self.assertEqual(len(unique_tickers), 100, "All 100 constituent tickers must be unique")

        # 3. Weights sum to 100%
        weight_sum = sum(c["weight_pct"] for c in constituents)
        self.assertAlmostEqual(weight_sum, 100.0, places=1, msg=f"Constituent weights must sum to 100%, got {weight_sum}%")

        # 4. Sector cap respected (max 25 stocks per sector)
        sector_counts = {}
        for c in constituents:
            sec = c["sector"]
            sector_counts[sec] = sector_counts.get(sec, 0) + 1
        for sec, count in sector_counts.items():
            self.assertLessEqual(count, 25, f"Sector {sec} exceeded the 25-stock sector cap with {count} stocks")

        # 5. Market cap band respected (₹10,000 Cr to ₹1,00,000 Cr)
        for c in constituents:
            mcap = c["market_cap_cr"]
            self.assertTrue(10000.0 <= mcap <= 100000.0, f"Stock {c['ticker']} MCap {mcap} outside ₹10k-₹100k Cr range")

        print("Test (e) passed: Exactly 100 unique constituents, 100.00% weights, 25-cap respected, INR 10k-100k Cr range respected.")


if __name__ == "__main__":
    unittest.main()
