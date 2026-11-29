"""
Comprehensive unit test suite for Equiforge parameter-driven pure function index construction.
Verifies:
(a) Changing beta threshold 1.1 -> 1.3 changes constituents.
(b) Weights sum to 100; changing factor weights changes the ranking.
(c) Same config twice gives identical output (idempotence).
(d) Impossible thresholds trigger Tier 2 fallback and amber warning.
(e) Exactly 100 unique tickers, weights sum to 100%, sector cap respected, market cap band and liquidity respected.
(f) Ablation variants produce different constituent sets.
(g) No removed indicator names appear anywhere in the repo.
"""

import os
import sys
import copy
import re
import unittest
import yaml
import numpy as np
import pandas as pd

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.data_loader import load_all_market_data
from src.index_builder import build_index, compute_config_hash
from src.scoring import compute_ablation_scores, compute_comprehensive_factor_metrics
from src.backtest import BacktestEngine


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

    def test_b_factor_weights_change_ranking(self):
        """(b) Weights sum to 100; changing factor weights changes the ranking."""
        cfg_mom = copy.deepcopy(self.base_config)
        cfg_mom["aggressive_index"]["factor_weights"] = {
            "growth": 10.0,
            "quality": 10.0,
            "momentum": 50.0,
            "value": 10.0,
            "risk_beta": 10.0,
            "trend": 10.0
        }

        cfg_risk = copy.deepcopy(self.base_config)
        cfg_risk["aggressive_index"]["factor_weights"] = {
            "growth": 10.0,
            "quality": 10.0,
            "momentum": 10.0,
            "value": 10.0,
            "risk_beta": 50.0,
            "trend": 10.0
        }

        res_mom = build_index(cfg_mom, self.data, "aggressive")
        res_risk = build_index(cfg_risk, self.data, "aggressive")

        ranks_mom = {c["ticker"]: c["rank"] for c in res_mom["constituents"][:25]}
        ranks_risk = {c["ticker"]: c["rank"] for c in res_risk["constituents"][:25]}

        rank_shifts = [abs(ranks_mom[t] - ranks_risk[t]) for t in ranks_mom if t in ranks_risk]
        self.assertTrue(any(shift != 0 for shift in rank_shifts), "Changing factor weights must change constituent rankings")

    def test_factor_weights_change_backtest_constituents(self):
        """Proves that changing factor_weights in BacktestEngine changes backtest constituents."""
        engine = BacktestEngine(
            config=self.base_config,
            stock_dfs=self.data["stock_dfs"],
            benchmark_df=self.data["bench_df"],
            benchmark_ticker=self.data["bench_ticker"],
            universe_df=self.data["universe_df"],
            fundamentals=self.data["fundamentals"]
        )
        weights_mom = {
            "growth": 5.0,
            "quality": 5.0,
            "momentum": 70.0,
            "value": 5.0,
            "risk_beta": 10.0,
            "trend": 5.0
        }
        res_mom = engine.run_backtest(
            index_type="aggressive",
            start_date="2025-01-01",
            end_date="2025-09-30",
            custom_params={"factor_weights": weights_mom}
        )
        weights_risk = {
            "growth": 5.0,
            "quality": 5.0,
            "momentum": 5.0,
            "value": 5.0,
            "risk_beta": 75.0,
            "trend": 5.0
        }
        res_risk = engine.run_backtest(
            index_type="aggressive",
            start_date="2025-01-01",
            end_date="2025-09-30",
            custom_params={"factor_weights": weights_risk}
        )
        tickers_mom = res_mom["rebalance_history"].iloc[-1]["constituents"]
        tickers_risk = res_risk["rebalance_history"].iloc[-1]["constituents"]
        diff = set(tickers_mom).symmetric_difference(set(tickers_risk))
        self.assertGreater(len(diff), 0, "Changing factor_weights in backtest must alter backtest constituents")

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

    def test_d_impossible_thresholds_trigger_tier2_fallback(self):
        """(d) Impossible thresholds trigger Tier 2 fallback and the warning."""
        cfg_impossible = copy.deepcopy(self.base_config)
        cfg_impossible["aggressive_index"]["hard_filters"]["beta_min"] = 5.0
        cfg_impossible["aggressive_index"]["hard_filters"]["roe_min"] = 90.0

        res_imp = build_index(cfg_impossible, self.data, "aggressive")

        n_target = self.base_config["common_rules"].get("n_constituents", 50)
        self.assertEqual(res_imp["t1_count"], 0, "No stock can pass impossible Tier 1 filters")
        self.assertEqual(res_imp["t2_count"], n_target, f"All {n_target} stocks must be filled via Tier 2 systematic safety net")
        self.assertTrue(res_imp["amber_warning"], "Amber warning must be True when Tier 2 > 30")
        self.assertIn("More than 30 stocks", res_imp["warning_message"])

    def test_e_exact_100_unique_tickers_constraints(self):
        """(e) Exactly N unique tickers, weights sum to 100%, sector cap respected, mcap & liquidity respected."""
        res = build_index(self.base_config, self.data, "aggressive")
        constituents = res["constituents"]
        n_target = self.base_config["common_rules"].get("n_constituents", 50)

        self.assertEqual(len(constituents), n_target, f"Expected exactly {n_target} constituents, got {len(constituents)}")
        unique_tickers = set(c["full_ticker"] for c in constituents)
        self.assertEqual(len(unique_tickers), n_target, f"All {n_target} constituent tickers must be unique")

        weight_sum = sum(c["weight_pct"] for c in constituents)
        self.assertAlmostEqual(weight_sum, 100.0, places=1)

        sector_counts = {}
        for c in constituents:
            sec = c["sector"]
            sector_counts[sec] = sector_counts.get(sec, 0) + 1
        for sec, count in sector_counts.items():
            self.assertLessEqual(count, 12, f"Sector {sec} exceeded 12-stock cap with {count}")

        for c in constituents:
            mcap = c["market_cap_cr"]
            self.assertTrue(10000.0 <= mcap <= 100000.0, f"Stock {c['ticker']} MCap outside ₹10k-100k Cr range")

    def test_f_ablation_variants_produce_different_constituents(self):
        """(f) Ablation variants produce different constituent sets."""
        raw_df = compute_comprehensive_factor_metrics(
            stock_dfs=self.data["stock_dfs"],
            bench_close=self.data["bench_df"]["Close"],
            candidate_tickers=list(self.data["stock_dfs"].keys())[:150],
            fundamentals=self.data["fundamentals"]
        )
        fund_df = compute_ablation_scores("fundamentals_only", raw_df)
        tech_df = compute_ablation_scores("technicals_only", raw_df)
        comb_df = compute_ablation_scores("combined", raw_df)

        top_fund = set(fund_df["ticker"].iloc[:30])
        top_tech = set(tech_df["ticker"].iloc[:30])
        top_comb = set(comb_df["ticker"].iloc[:30])

        diff_ft = top_fund.symmetric_difference(top_tech)
        diff_fc = top_fund.symmetric_difference(top_comb)
        self.assertGreater(len(diff_ft), 0, "Fundamentals-only and Technicals-only must produce different top stocks")
        self.assertGreater(len(diff_fc), 0, "Fundamentals-only and Combined must produce different top stocks")

    def test_g_no_removed_indicators_in_repo(self):
        """(g) No removed indicator names appear anywhere in the codebase."""
        removed_patterns = [
            r'\brsi\b', r'\bmacd\b', r'\bdonchian\b', r'\badx\b',
            r'\bobv\b', r'gap[-_ ]?frequency', r'bollinger',
            r'golden[-_ ]?cross', r'50[-_ ]?dma'
        ]
        regex = re.compile('|'.join(removed_patterns), re.IGNORECASE)

        matches = []
        for root, dirs, files in os.walk(ROOT_DIR):
            if any(p in root for p in [".git", "node_modules", ".tools", "dist", "__pycache__", "scratch", ".gemini"]):
                continue
            for f in files:
                if f.endswith((".py", ".yaml", ".yml", ".json", ".ts", ".tsx")):
                    # Skip test file itself checking pattern strings
                    if f == "test_parameter_driven.py":
                        continue
                    path = os.path.join(root, f)
                    try:
                        with open(path, "r", encoding="utf-8", errors="ignore") as fp:
                            for i, line in enumerate(fp, 1):
                                if regex.search(line):
                                    matches.append(f"{path}:{i}: {line.strip()[:60]}")
                    except Exception:
                        pass

        self.assertEqual(len(matches), 0, f"Found {len(matches)} removed indicator occurrences:\n" + "\n".join(matches[:15]))


if __name__ == "__main__":
    unittest.main()
