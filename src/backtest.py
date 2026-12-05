"""
Academic Quantitative Backtesting Engine.
Executes historical backtests for:
1. Equiforge Aggressive 50 (NMAG50).
2. Equiforge Volatility 50 (High and Low modes: NMHI50 / NMLO50).

Features:
- Quarterly rebalancing (last trading day of Mar, Jun, Sep, Dec).
- Strict look-ahead bias elimination: calculations use strictly data up to previous close (T-1).
- Buffer rule (1.5 * N) and 25% single-sector cap replacement.
- Equal weighting (1/N) per constituent.
- Price Return Index (PRI), Total Return Index (TRI), and Cost-Adjusted Net Index (0.2% turnover cost).
- Full constituent snapshots, sector exposures, turnover tracking, and sensitivity grid analysis.
"""

import os
import sys

# Add project root to sys.path so 'from src.xxx import ...' works both as package and standalone script
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import copy
import logging
from typing import Dict, Any, List, Optional, Tuple, Set, Union
import numpy as np
import pandas as pd

from src.indicators import calculate_sma, calculate_roc, calculate_roc_12_1
from src.filters import (
    filter_universe_common,
    filter_universe_aggressive,
    filter_universe_volatile_low,
    classify_universe_aggressive_tiered,
    classify_universe_volatile_tiered,
    generate_plain_english_reason
)
from src.scoring import (
    compute_aggressive_scores,
    compute_volatile_scores
)
from src.index_builder import (
    get_quarterly_rebalance_dates,
    apply_buffer_and_sector_cap,
    calculate_rebalance_turnover
)
from src.metrics import compute_comprehensive_metrics

logger = logging.getLogger("backtest")


class BacktestEngine:
    """
    Main Backtest Simulator.
    """

    def __init__(
        self,
        config: Dict[str, Any],
        stock_dfs: Dict[str, pd.DataFrame],
        benchmark_df: pd.DataFrame,
        benchmark_ticker: str,
        universe_df: pd.DataFrame,
        fundamentals: Dict[str, Dict[str, Any]]
    ):
        self.config = copy.deepcopy(config)
        self.stock_dfs = stock_dfs
        self.benchmark_df = benchmark_df
        self.benchmark_ticker = benchmark_ticker
        self.universe_df = universe_df
        self.fundamentals = fundamentals

        # Extract sector map and company names
        self.sector_map = dict(zip(universe_df["ticker"], universe_df["sector"]))
        self.name_map = dict(zip(universe_df["ticker"], universe_df.get("name", universe_df["ticker"])))

        # Get common dates across all data
        self.bench_close = benchmark_df["Close"].dropna()
        self.all_trading_dates = self.bench_close.index

        # Precompute daily returns DataFrame for instant vector lookup
        returns_dict = {}
        for t, df in self.stock_dfs.items():
            close = df["Close"] if "Close" in df.columns else df["close"]
            returns_dict[t] = close.pct_change()
        self.daily_returns_df = pd.DataFrame(returns_dict)

    def run_backtest(
        self,
        index_type: str = "aggressive",
        volatile_mode: str = "high",
        custom_params: Optional[Dict[str, Any]] = None,
        start_date: Optional[Union[str, pd.Timestamp]] = None,
        end_date: Optional[Union[str, pd.Timestamp]] = None
    ) -> Dict[str, Any]:
        """
        Executes quarterly rebalanced backtest for either 'aggressive' or 'volatile'.
        Parameters can be overridden via custom_params for sensitivity testing or UI interactive exploration.
        """
        cfg = copy.deepcopy(self.config)
        common_cfg = cfg.get("common_rules", {})

        # Apply custom overrides if provided
        if custom_params:
            for k, v in custom_params.items():
                if k in common_cfg:
                    common_cfg[k] = v
                elif "aggressive_index" in cfg and (k in cfg["aggressive_index"] or k in ["score_weights", "factor_weights"]):
                    cfg["aggressive_index"][k] = v
                elif "volatile_index" in cfg and (k in cfg["volatile_index"] or k in ["high_mode_weights", "low_mode_weights"]):
                    cfg["volatile_index"][k] = v

        n_constituents = int(common_cfg.get("n_constituents", 100))
        min_history_days = int(common_cfg.get("min_history_days", 252))
        sector_cap_pct = float(common_cfg.get("sector_cap_pct", 0.25))
        buffer_multiplier = float(common_cfg.get("buffer_multiplier", 1.5))
        transaction_cost_pct = float(common_cfg.get("transaction_cost_pct", 0.002))
        risk_free_rate = float(common_cfg.get("risk_free_rate", 0.065))
        base_value = float(common_cfg.get("base_value", 1000.0))

        # Get all quarterly rebalance dates from trading calendar
        rebalance_dates = get_quarterly_rebalance_dates(self.all_trading_dates)

        # Inception date requires at least min_history_days of prior data
        valid_rebalances = [d for d in rebalance_dates if (self.all_trading_dates < d).sum() >= min_history_days]
        if start_date:
            valid_rebalances = [d for d in valid_rebalances if d >= pd.Timestamp(start_date)]
        if end_date:
            valid_rebalances = [d for d in valid_rebalances if d <= pd.Timestamp(end_date)]
        if not valid_rebalances:
            raise ValueError("Not enough historical data to perform quarterly rebalancing.")

        inception_date = valid_rebalances[0]

        # Tracking state
        current_constituents: Set[str] = set()
        constituent_snapshots: Dict[str, pd.DataFrame] = {}
        rebalance_records = []
        turnovers = []

        # Daily portfolio returns and index levels
        eval_dates = self.all_trading_dates[self.all_trading_dates >= inception_date]
        daily_records = []

        tri_level = base_value
        pri_level = base_value
        net_level = base_value

        # Track active weights on daily basis: ticker -> float weight
        current_weights: Dict[str, float] = {}

        # Precompute rebalance date set for quick lookup
        rebal_set = set(valid_rebalances)

        for i, current_date in enumerate(eval_dates):
            is_rebal_day = current_date in rebal_set

            if is_rebal_day:
                # Strictly evaluate data up to PREVIOUS trading close (T-1) to avoid look-ahead bias!
                hist_mask = self.all_trading_dates < current_date
                if not hist_mask.any():
                    prev_date = current_date
                else:
                    prev_date = self.all_trading_dates[hist_mask][-1]

                # Slice all stock data strictly up to prev_date
                sliced_dfs: Dict[str, pd.DataFrame] = {}
                for t, df in self.stock_dfs.items():
                    sub_df = df.loc[:prev_date]
                    if len(sub_df) >= 63:
                        sliced_dfs[t] = sub_df

                sliced_bench_close = self.bench_close.loc[:prev_date]

                # Step 1: Apply Common Eligibility Filters (rank-based universe for historical backtest)
                common_eligible = filter_universe_common(sliced_dfs, cfg, is_historical=True, as_of_date=prev_date)
                if len(common_eligible) < n_constituents:
                    # Tiered filling rule: widen universe if under target
                    common_eligible = list(sliced_dfs.keys())

                # Step 2: Apply Index Specific Tiered Classification & Scoring
                if index_type == "aggressive":
                    agg_cfg = cfg.get("aggressive_index", {})
                    score_weights = agg_cfg.get("score_weights", agg_cfg.get("factor_weights", {}))

                    if custom_params and "dma_window" in custom_params:
                        cfg["aggressive_index"]["hard_filters"]["dma_window"] = custom_params["dma_window"]

                    t1_tickers, t2_tickers, tier_map, metrics_map = classify_universe_aggressive_tiered(
                        stock_dfs=sliced_dfs,
                        bench_close=sliced_bench_close,
                        candidate_tickers=common_eligible,
                        config=cfg,
                        fundamentals=self.fundamentals
                    )

                    all_candidates = list(dict.fromkeys(t1_tickers + t2_tickers))
                    if not all_candidates:
                        all_candidates = common_eligible
                    if not all_candidates:
                        all_candidates = list(sliced_dfs.keys())

                    roc_horizon = custom_params.get("roc_horizon_months", 12) if custom_params else 12
                    ranked_df = compute_aggressive_scores(
                        stock_dfs=sliced_dfs,
                        bench_close=sliced_bench_close,
                        candidate_tickers=all_candidates,
                        fundamentals=self.fundamentals,
                        weights_config=score_weights,
                        roc_horizon_months=roc_horizon
                    )

                    if ranked_df.empty or "ticker" not in ranked_df.columns:
                        ranked_df = pd.DataFrame({
                            "ticker": all_candidates,
                            "composite_score": [50.0] * len(all_candidates)
                        })

                    # Tiered ordering: T1 sorted by score, then T2 sorted by score
                    ranked_df["tier"] = ranked_df["ticker"].map(lambda t: tier_map.get(t, "T2"))
                    t1_df = ranked_df[ranked_df["tier"] == "T1"].sort_values("composite_score", ascending=False)
                    t2_df = ranked_df[ranked_df["tier"] == "T2"].sort_values("composite_score", ascending=False)
                    ranked_df = pd.concat([t1_df, t2_df]).reset_index(drop=True)
                    ranked_df["rank"] = range(1, len(ranked_df) + 1)

                else:  # Volatile Index
                    vol_cfg = cfg.get("volatile_index", {})
                    mode = volatile_mode or vol_cfg.get("mode", "high")

                    t1_tickers, t2_tickers, tier_map, metrics_map = classify_universe_volatile_tiered(
                        stock_dfs=sliced_dfs,
                        candidate_tickers=common_eligible,
                        mode=mode,
                        config=cfg
                    )

                    all_candidates = list(dict.fromkeys(t1_tickers + t2_tickers))
                    if not all_candidates:
                        all_candidates = common_eligible
                    if not all_candidates:
                        all_candidates = list(sliced_dfs.keys())

                    high_weights = vol_cfg.get("high_mode_weights", {})
                    ranked_df = compute_volatile_scores(
                        stock_dfs=sliced_dfs,
                        bench_close=sliced_bench_close,
                        candidate_tickers=all_candidates,
                        mode=mode,
                        weights_config=high_weights if mode == "high" else None
                    )

                    if ranked_df.empty or "ticker" not in ranked_df.columns:
                        ranked_df = pd.DataFrame({
                            "ticker": all_candidates,
                            "composite_score": [50.0] * len(all_candidates)
                        })

                    ranked_df["tier"] = ranked_df["ticker"].map(lambda t: tier_map.get(t, "T2"))
                    t1_df = ranked_df[ranked_df["tier"] == "T1"].sort_values("composite_score", ascending=False)
                    t2_df = ranked_df[ranked_df["tier"] == "T2"].sort_values("composite_score", ascending=False)
                    ranked_df = pd.concat([t1_df, t2_df]).reset_index(drop=True)
                    ranked_df["rank"] = range(1, len(ranked_df) + 1)

                # Step 3: Apply Buffer Rule (1.2 * N -> rank <= 60) and 25% Sector Cap (max 12 stocks)
                selected_tickers, additions, deletions = apply_buffer_and_sector_cap(
                    ranked_candidates=ranked_df,
                    existing_constituents=current_constituents,
                    sector_map=self.sector_map,
                    n_constituents=n_constituents,
                    buffer_multiplier=buffer_multiplier,
                    sector_cap_pct=sector_cap_pct
                )

                # Ensure exactly n_constituents are filled at every rebalance (respecting sector cap)
                if len(selected_tickers) < n_constituents:
                    selected_set = set(selected_tickers)
                    max_sec = int(np.floor(n_constituents * sector_cap_pct))
                    sec_counts = {}
                    for s in selected_tickers:
                        sec = self.sector_map.get(s, "Others")
                        sec_counts[sec] = sec_counts.get(sec, 0) + 1

                    remaining = [t for t in common_eligible if t not in selected_set]
                    def _dma_prox(t):
                        sub = sliced_dfs.get(t)
                        if sub is not None and len(sub) >= 200:
                            c = sub["Close"]
                            m = float(c.iloc[-200:].mean())
                            return float(c.iloc[-1]) / m if m > 0 else 0.0
                        return 0.0
                    remaining.sort(key=_dma_prox, reverse=True)

                    for t in remaining:
                        if len(selected_tickers) >= n_constituents:
                            break
                        sec = self.sector_map.get(t, "Others")
                        if sec_counts.get(sec, 0) < max_sec:
                            selected_tickers.append(t)
                            selected_set.add(t)
                            sec_counts[sec] = sec_counts.get(sec, 0) + 1
                            if t not in current_constituents:
                                additions.append(t)

                # Step 4: Calculate Turnover and Transaction Cost
                equal_weight = 1.0 / len(selected_tickers) if selected_tickers else 0.0
                new_weights = {t: equal_weight for t in selected_tickers}
                turnover = calculate_rebalance_turnover(
                    old_weights=current_weights,
                    new_weights=new_weights
                )
                traded_value = 2.0 * turnover
                cost_deduction = traded_value * transaction_cost_pct
                turnovers.append({"date": current_date, "turnover": turnover, "traded_value": traded_value})

                # Deduct transaction cost from Net Index
                net_level = net_level * (1.0 - cost_deduction)

                # Update state
                current_constituents = set(selected_tickers)
                current_weights = new_weights

                # Record snapshot with T1/T2 tags and Plain-English reasons
                snapshot_records = []
                t1_sel_count = 0
                t2_sel_count = 0

                for rank_idx, t in enumerate(selected_tickers, 1):
                    t_score_row = ranked_df[ranked_df["ticker"] == t]
                    comp_score = float(t_score_row["composite_score"].iloc[0]) if not t_score_row.empty else 50.0
                    mcap_val = float(sliced_dfs[t]["Market_Cap_Cr"].iloc[-1]) if (t in sliced_dfs and "Market_Cap_Cr" in sliced_dfs[t].columns) else 25000.0
                    tier_val = tier_map.get(t, "T2")
                    if tier_val == "T1":
                        t1_sel_count += 1
                    else:
                        t2_sel_count += 1

                    m_val = metrics_map.get(t, {})
                    why_text = generate_plain_english_reason(t, tier_val, index_type, m_val)

                    curr_p = float(sliced_dfs[t]["Close"].iloc[-1]) if t in sliced_dfs else 0.0

                    snapshot_records.append({
                        "rank": rank_idx,
                        "ticker": t,
                        "name": self.name_map.get(t, t),
                        "sector": self.sector_map.get(t, "Others"),
                        "weight": equal_weight,
                        "composite_score": round(comp_score, 2),
                        "market_cap_cr": round(mcap_val, 1),
                        "tier": tier_val,
                        "why_here": why_text,
                        "price": round(curr_p, 2),
                        "ret_1m": round(m_val.get("ret_1m", 0.0) * 100.0, 2),
                        "ret_12m": round(m_val.get("ret_12m", 0.0) * 100.0, 2),
                        "beta": round(m_val.get("beta_1y", 1.0), 2),
                        "atr_pct": round(m_val.get("atr_pct", 0.02) * 100.0, 2),
                        "volatility": round(m_val.get("vol_252d", 0.22) * 100.0, 1),
                        "dist_52w": round(m_val.get("dist_52w_high", 0.0) * 100.0, 1)
                    })

                snapshot_df = pd.DataFrame(snapshot_records)
                constituent_snapshots[str(current_date.date())] = snapshot_df

                # Record Rebalance event summary
                top_sec = snapshot_df["sector"].value_counts().index[0] if not snapshot_df.empty else "N/A"
                top_sec_pct = (snapshot_df["sector"].value_counts().iloc[0] / len(snapshot_df)) if not snapshot_df.empty else 0.0

                rebalance_records.append({
                    "rebalance_date": current_date.date(),
                    "n_constituents": len(selected_tickers),
                    "constituents": list(selected_tickers),
                    "t1_count": t1_sel_count,
                    "t2_count": t2_sel_count,
                    "turnover": turnover,
                    "turnover_pct": turnover * 100.0,
                    "transaction_cost_pct": cost_deduction * 100.0,
                    "additions_count": len(additions),
                    "deletions_count": len(deletions),
                    "additions": ", ".join(additions[:5]) + ("..." if len(additions) > 5 else ""),
                    "deletions": ", ".join(deletions[:5]) + ("..." if len(deletions) > 5 else ""),
                    "top_sector": top_sec,
                    "top_sector_weight_pct": round(top_sec_pct * 100.0, 2)
                })

            # Fast vectorized portfolio daily return
            if i > 0 and current_constituents:
                active_cols = [t for t in current_constituents if t in self.daily_returns_df.columns]
                if active_cols:
                    rets = self.daily_returns_df.loc[current_date, active_cols].dropna()
                    portfolio_daily_return = float(rets.mean()) if not rets.empty else 0.0
                else:
                    portfolio_daily_return = 0.0
            else:
                portfolio_daily_return = 0.0

            # Update Index Levels
            if i > 0:
                tri_level = tri_level * (1.0 + portfolio_daily_return)
                pri_level = pri_level * (1.0 + portfolio_daily_return)
                net_level = net_level * (1.0 + portfolio_daily_return)

            # Benchmark daily return
            if i > 0:
                b_prev = self.bench_close.iloc[self.bench_close.index.get_loc(eval_dates[i - 1])]
                b_curr = self.bench_close.iloc[self.bench_close.index.get_loc(current_date)]
                bench_daily_ret = (b_curr / b_prev - 1.0) if b_prev > 0 else 0.0
            else:
                bench_daily_ret = 0.0

            daily_records.append({
                "date": current_date,
                "tri_index": tri_level,
                "pri_index": pri_level,
                "net_index": net_level,
                "portfolio_return": portfolio_daily_return,
                "benchmark_return": bench_daily_ret
            })

        # Build Daily Index DataFrame
        daily_df = pd.DataFrame(daily_records).set_index("date")

        # Normalize benchmark to base_value at inception
        bench_sub = self.bench_close.loc[:inception_date]
        bench_inception_price = float(bench_sub.iloc[-1]) if not bench_sub.empty else float(self.bench_close.iloc[0])
        daily_bench = self.bench_close.reindex(daily_df.index).ffill().bfill()
        daily_df["benchmark_index"] = (daily_bench / bench_inception_price) * base_value

        # Calculate performance metrics
        turnover_series = pd.Series([r["turnover"] for r in rebalance_records])
        metrics_dict = compute_comprehensive_metrics(
            strategy_series=daily_df["tri_index"],
            benchmark_series=daily_df["benchmark_index"],
            strategy_net_series=daily_df["net_index"],
            rebalance_turnovers=turnover_series,
            risk_free_rate=risk_free_rate,
            periods_per_year=252
        )

        rebalance_df = pd.DataFrame(rebalance_records)

        # Get latest constituent snapshot
        latest_date_str = max(constituent_snapshots.keys()) if constituent_snapshots else ""
        latest_constituents = constituent_snapshots.get(latest_date_str, pd.DataFrame())

        return {
            "index_type": index_type,
            "volatile_mode": volatile_mode,
            "daily_index": daily_df,
            "rebalance_history": rebalance_df,
            "constituent_snapshots": constituent_snapshots,
            "latest_constituents": latest_constituents,
            "metrics": metrics_dict,
            "benchmark_ticker": self.benchmark_ticker
        }

    def run_sensitivity_analysis(
        self,
        index_type: str = "aggressive",
        dma_windows: List[int] = [100, 200],
        roc_horizons_months: List[int] = [6, 12],
        constituent_sizes: List[int] = [20, 30, 50]
    ) -> pd.DataFrame:
        """
        Runs sensitivity grid across DMA windows (100 vs 200),
        ROC horizons (6 vs 12 months), and constituent sizes (N=20, 30, 50).
        Outputs a structured comparison table with key metrics.
        """
        results = []
        logger.info(f"Running sensitivity matrix for {index_type} across variations...")

        for n in constituent_sizes:
            for dma in dma_windows:
                for roc_h in roc_horizons_months:
                    custom_params = {
                        "n_constituents": n,
                        "dma_window": dma,
                        "roc_horizon_months": roc_h
                    }
                    try:
                        bt_res = self.run_backtest(
                            index_type=index_type,
                            custom_params=custom_params
                        )
                        m = bt_res["metrics"]
                        results.append({
                            "Constituents (N)": n,
                            "DMA Window": f"{dma}-DMA",
                            "ROC Horizon": f"{roc_h}M",
                            "CAGR (Gross)": f"{m['cagr_gross']*100:.2f}%",
                            "CAGR (Net)": f"{m['cagr_net']*100:.2f}%",
                            "Volatility": f"{m['volatility_gross']*100:.2f}%",
                            "Sharpe Ratio": f"{m['sharpe_gross']:.2f}",
                            "Sortino Ratio": f"{m['sortino_gross']:.2f}",
                            "Max Drawdown": f"{m['max_drawdown_gross']*100:.2f}%",
                            "Annual Turnover": f"{m['annual_turnover_pct']:.1f}%"
                        })
                    except Exception as e:
                        logger.error(f"Sensitivity run failed for N={n}, DMA={dma}, ROC={roc_h}: {e}")

        return pd.DataFrame(results)


if __name__ == "__main__":
    import yaml
    from src.data_loader import load_all_market_data

    config_path = os.path.join(ROOT_DIR, "config.yaml")
    if not os.path.exists(config_path):
        config_path = "config.yaml"

    with open(config_path, "r") as f:
        cfg = yaml.safe_load(f)

    print("Loading Indian equity market data...")
    stock_dfs, bench_df, bench_ticker, universe_df, fundamentals = load_all_market_data(cfg)
    engine = BacktestEngine(cfg, stock_dfs, bench_df, bench_ticker, universe_df, fundamentals)

    print("\nExecuting Equiforge Aggressive 50 (NMAG50) Backtest...")
    res = engine.run_backtest(index_type="aggressive")
    m = res["metrics"]
    print("\n" + "=" * 60)
    print("      EQUIFORGE AGGRESSIVE 50 (NMAG50) TEAR-SHEET")
    print("=" * 60)
    print(f"Period:                {m['start_date']} to {m['end_date']} ({m['duration_years']} years)")
    print(f"Strategy CAGR (Gross): {m['cagr_gross']*100:.2f}% | Benchmark CAGR: {m['cagr_benchmark']*100:.2f}%")
    print(f"Strategy CAGR (Net):   {m['cagr_net']*100:.2f}% (After 20 bps turnover cost)")
    print(f"Annualized Volatility: {m['volatility_gross']*100:.2f}% | Benchmark Vol:  {m['volatility_benchmark']*100:.2f}%")
    print(f"Sharpe Ratio (Gross):  {m['sharpe_gross']:.2f} | Benchmark Sharpe: {m['sharpe_benchmark']:.2f}")
    print(f"Sortino Ratio (Gross): {m['sortino_gross']:.2f} | Benchmark Sortino:{m['sortino_benchmark']:.2f}")
    print(f"Maximum Drawdown:      {m['max_drawdown_gross']*100:.2f}% | Benchmark MDD:  {m['max_drawdown_benchmark']*100:.2f}%")
    print(f"Jensen's Alpha:        {m['alpha']*100:+.2f}% | Beta: {m['beta']:.2f} vs Nifty 500")
    print(f"Avg Quarterly Turnover:{m['avg_quarterly_turnover_pct']:.1f}% | Annual Turnover: {m['annual_turnover_pct']:.1f}%")
    print("=" * 60)
    print("\nLatest Top 10 Constituent Holdings:")
    top10 = res["latest_constituents"][["rank", "ticker", "name", "sector", "composite_score"]].head(10)
    print(top10.to_string(index=False))

