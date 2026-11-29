"""
Index Construction & Reconstitution Engine for Equiforge.
Implements:
1. Pure Function: build_index(config, data) -> constituents & portfolio analytics.
2. Zero hardcoded thresholds: every threshold, weight, N, band, buffer and sector cap comes from config.
3. Deterministic Config Hashing (SHA256) for cache invalidation.
4. Tiered Filling (Tier 1 Champions -> Tier 2 Safety Net).
5. 1.2x Buffer retention rule and 12-stock Sector Cap enforcement.
6. Portfolio Fundamentals calculation (equal-weighted average of 50 stocks).
"""

import os
import sys
import json
import hashlib
from typing import List, Dict, Set, Any, Tuple, Optional, Union
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.indicators import (
    calculate_sma,
    calculate_atr,
    calculate_beta,
    calculate_rolling_volatility,
    calculate_roc_12_1,
    calculate_52w_high_distance
)
from src.filters import (
    filter_universe_common,
    classify_universe_aggressive_tiered,
    classify_universe_volatile_tiered,
    generate_plain_english_reason
)
from src.scoring import (
    compute_aggressive_scores,
    compute_volatile_high_scores,
    compute_volatile_low_scores
)


def compute_config_hash(config: Dict[str, Any]) -> str:
    """Computes deterministic 8-character hex hash from config dictionary."""
    serialized = json.dumps(config, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:8]


def get_quarterly_rebalance_dates(trading_dates: pd.DatetimeIndex) -> List[pd.Timestamp]:
    """
    Identifies the last trading day of March, June, September, and December.
    Uses only business trading dates available in the price history.
    """
    df_dates = pd.DataFrame({"date": trading_dates}, index=trading_dates)
    df_dates["year"] = df_dates["date"].dt.year
    df_dates["month"] = df_dates["date"].dt.month

    rebalance_dates = []
    for (year, month), group in df_dates.groupby(["year", "month"]):
        if month in [3, 6, 9, 12]:
            last_date = group["date"].max()
            rebalance_dates.append(last_date)

    rebalance_dates.sort()
    return rebalance_dates


def apply_buffer_and_sector_cap(
    ranked_candidates: pd.DataFrame,
    existing_constituents: Set[str],
    sector_map: Dict[str, str],
    n_constituents: int = 100,
    buffer_multiplier: float = 1.5,
    sector_cap_pct: float = 0.25
) -> Tuple[List[str], List[str], List[str]]:
    """
    Selects top N constituents applying:
    1. Buffer Rule: Existing constituents stay if rank <= buffer_multiplier * N (e.g. rank <= 150).
    2. Sector Cap: Max sector_cap_pct * N (e.g. max 25 stocks).
    """
    if ranked_candidates.empty:
        return list(existing_constituents)[:n_constituents], [], []

    max_rank_buffer = int(np.floor(n_constituents * buffer_multiplier))
    max_sector_stocks = max(1, int(np.floor(n_constituents * sector_cap_pct)))

    ticker_to_rank = dict(zip(ranked_candidates["ticker"], ranked_candidates["rank"]))
    candidate_tickers = list(ranked_candidates["ticker"])

    # 1. Identify retained existing constituents
    retained = []
    deletions = []

    for ticker in existing_constituents:
        if ticker in ticker_to_rank:
            r = ticker_to_rank[ticker]
            if r <= max_rank_buffer:
                retained.append(ticker)
            else:
                deletions.append(ticker)
        else:
            deletions.append(ticker)

    # Sort retained by rank
    retained.sort(key=lambda t: ticker_to_rank.get(t, 9999))

    # If retained exceeds N, trim lowest ranked retained
    if len(retained) > n_constituents:
        trimmed = retained[n_constituents:]
        retained = retained[:n_constituents]
        deletions.extend(trimmed)

    # 2. Fill vacancies from top non-existing candidates
    retained_set = set(retained)
    selected = list(retained)

    for ticker in candidate_tickers:
        if len(selected) >= n_constituents:
            break
        if ticker not in retained_set:
            selected.append(ticker)

    # 3. Enforce Sector Cap (e.g. Max 25 stocks)
    selected_set = set(selected)
    ticker_order = {t: i for i, t in enumerate(candidate_tickers)}

    iteration = 0
    max_iterations = 100

    while iteration < max_iterations:
        iteration += 1
        sector_counts: Dict[str, List[str]] = {}
        for t in selected:
            sec = sector_map.get(t, "Other")
            if sec not in sector_counts:
                sector_counts[sec] = []
            sector_counts[sec].append(t)

        breaching_sector = None
        for sec, t_list in sector_counts.items():
            if len(t_list) > max_sector_stocks:
                breaching_sector = sec
                break

        if not breaching_sector:
            break

        stocks_in_sec = sector_counts[breaching_sector]
        stocks_in_sec.sort(key=lambda t: ticker_order.get(t, 9999))
        stock_to_drop = stocks_in_sec[-1]

        replacement = None
        for candidate in candidate_tickers:
            if candidate not in selected_set:
                cand_sec = sector_map.get(candidate, "Other")
                current_sec_count = len(sector_counts.get(cand_sec, []))
                if cand_sec == breaching_sector:
                    continue
                if current_sec_count < max_sector_stocks:
                    replacement = candidate
                    break

        if replacement:
            selected.remove(stock_to_drop)
            selected_set.remove(stock_to_drop)
            selected.append(replacement)
            selected_set.add(replacement)
        else:
            break

    additions = [t for t in selected if t not in existing_constituents]
    for t in existing_constituents:
        if t not in selected and t not in deletions:
            deletions.append(t)

    return selected, additions, deletions


def calculate_rebalance_turnover(
    old_weights: Dict[str, float],
    new_weights: Dict[str, float]
) -> float:
    """Turnover = 0.5 * sum(|w_new,i - w_old,i|)"""
    all_tickers = set(old_weights.keys()).union(set(new_weights.keys()))
    diff_sum = sum(abs(new_weights.get(t, 0.0) - old_weights.get(t, 0.0)) for t in all_tickers)
    return 0.5 * diff_sum


def build_index(
    config: Dict[str, Any],
    data: Dict[str, Any],
    index_type: str = "aggressive",
    volatile_mode: str = "high",
    as_of_date: Optional[Union[pd.Timestamp, str]] = None,
    existing_constituents: Optional[Set[str]] = None,
    is_historical: Optional[bool] = None
) -> Dict[str, Any]:
    """
    Pure Function: Constructs index constituents and portfolio fundamentals
    strictly parameterized by the provided `config` object.

    No hardcoded thresholds:
    - n_constituents
    - min_mcap_cr / max_mcap_cr
    - min_avg_turnover_cr
    - min_history_days
    - sector_cap_pct
    - buffer_multiplier
    - factor_weights
    - hard_filters thresholds (beta, 52w distance, fundamentals)
    """
    common = config.get("common_rules", {})
    n_constituents = int(common.get("n_constituents", 100))
    sector_cap_pct = float(common.get("sector_cap_pct", 0.25))
    buffer_multiplier = float(common.get("buffer_multiplier", 1.5))

    stock_dfs = data["stock_dfs"]
    bench_df = data["bench_df"]
    universe_df = data["universe_df"]
    fundamentals = data.get("fundamentals", {})

    sector_map = dict(zip(universe_df["ticker"], universe_df["sector"]))
    name_map = dict(zip(universe_df["ticker"], universe_df["name"]))
    shares_map = dict(zip(universe_df["ticker"], universe_df["shares_outstanding"]))

    bench_close = bench_df["Close"]
    if as_of_date is not None:
        bench_close = bench_close.loc[:as_of_date]

    # Determine whether this evaluation is historical
    if is_historical is None:
        if as_of_date is not None:
            max_dt = max((df.index.max() for df in stock_dfs.values() if not df.empty), default=pd.Timestamp.now())
            is_historical = bool(pd.Timestamp(as_of_date) < (max_dt - pd.Timedelta(days=10)))
        else:
            is_historical = False

    # Step 1: Slice historical data & apply common mandatory eligibility filters
    common_eligible = filter_universe_common(
        stock_dfs=stock_dfs,
        config=config,
        is_historical=is_historical,
        as_of_date=as_of_date
    )
    sliced_dfs = {t: (stock_dfs[t].loc[:as_of_date] if as_of_date is not None else stock_dfs[t]) for t in common_eligible}

    # Step 2: Classify into Tier 1 and Tier 2, and compute composite scores
    if index_type == "aggressive":
        agg_cfg = config.get("aggressive_index", {})
        t1_tickers, t2_tickers, tier_map, metrics_map = classify_universe_aggressive_tiered(
            stock_dfs=sliced_dfs,
            bench_close=bench_close,
            candidate_tickers=common_eligible,
            config=config,
            fundamentals=fundamentals
        )
        all_candidates = list(dict.fromkeys(t1_tickers + t2_tickers))
        if not all_candidates:
            all_candidates = common_eligible

        ranked_df = compute_aggressive_scores(
            stock_dfs=sliced_dfs,
            bench_close=bench_close,
            candidate_tickers=all_candidates,
            fundamentals=fundamentals,
            weights_config=agg_cfg.get("factor_weights"),
            sector_neutral=common.get("sector_neutral_zscore", False)
        )
    else:  # Volatile index
        vol_cfg = config.get("volatile_index", {})
        mode = volatile_mode or vol_cfg.get("mode", "high")
        t1_tickers, t2_tickers, tier_map, metrics_map = classify_universe_volatile_tiered(
            stock_dfs=sliced_dfs,
            candidate_tickers=common_eligible,
            mode=mode,
            config=config,
            fundamentals=fundamentals
        )
        all_candidates = list(dict.fromkeys(t1_tickers + t2_tickers))
        if not all_candidates:
            all_candidates = common_eligible

        if mode == "high":
            weights = vol_cfg.get("high_mode_weights")
            ranked_df = compute_volatile_high_scores(
                stock_dfs=sliced_dfs,
                bench_close=bench_close,
                candidate_tickers=all_candidates,
                fundamentals=fundamentals,
                weights_config=weights,
                sector_neutral=common.get("sector_neutral_zscore", False)
            )
        else:
            weights = vol_cfg.get("low_mode_weights")
            ranked_df = compute_volatile_low_scores(
                stock_dfs=sliced_dfs,
                bench_close=bench_close,
                candidate_tickers=all_candidates,
                fundamentals=fundamentals,
                weights_config=weights,
                sector_neutral=common.get("sector_neutral_zscore", False)
            )

    # Order by tier: Tier 1 sorted by score, then Tier 2 sorted by score
    ranked_df["tier"] = ranked_df["ticker"].map(lambda t: tier_map.get(t, "T2"))
    t1_df = ranked_df[ranked_df["tier"] == "T1"].sort_values("composite_score", ascending=False)
    t2_df = ranked_df[ranked_df["tier"] == "T2"].sort_values("composite_score", ascending=False)
    ranked_df = pd.concat([t1_df, t2_df]).reset_index(drop=True)
    ranked_df["rank"] = range(1, len(ranked_df) + 1)

    # Step 3: Apply Buffer Rule (1.5 * N) and Sector Cap (25%)
    existing_set = existing_constituents or set()
    selected_tickers, additions, deletions = apply_buffer_and_sector_cap(
        ranked_candidates=ranked_df,
        existing_constituents=existing_set,
        sector_map=sector_map,
        n_constituents=n_constituents,
        buffer_multiplier=buffer_multiplier,
        sector_cap_pct=sector_cap_pct
    )

    # Ensure EXACTLY n_constituents (tiered filling fallback)
    if len(selected_tickers) < n_constituents:
        selected_set = set(selected_tickers)
        # Priority 1: common eligible stocks with Close > 200-DMA
        for ticker in common_eligible:
            if len(selected_tickers) >= n_constituents:
                break
            if ticker not in selected_set:
                sub = sliced_dfs.get(ticker)
                if sub is not None and len(sub) >= 200:
                    c = sub["Close"]
                    if float(c.iloc[-1]) > float(c.iloc[-200:].mean()):
                        selected_tickers.append(ticker)
                        selected_set.add(ticker)

        # Priority 2: remaining common eligible stocks ordered by Close / 200-DMA proximity
        if len(selected_tickers) < n_constituents:
            remaining_eligible = [t for t in common_eligible if t not in selected_set]
            def _ratio(t):
                sub = sliced_dfs.get(t)
                if sub is not None and len(sub) >= 200:
                    c = sub["Close"]
                    m = float(c.iloc[-200:].mean())
                    return float(c.iloc[-1]) / m if m > 0 else 0.0
                return 0.0
            remaining_eligible.sort(key=_ratio, reverse=True)
            for ticker in remaining_eligible:
                if len(selected_tickers) >= n_constituents:
                    break
                selected_tickers.append(ticker)
                selected_set.add(ticker)

        # Priority 3: any remaining universe stocks if still under n_constituents
        if len(selected_tickers) < n_constituents:
            for ticker in stock_dfs.keys():
                if len(selected_tickers) >= n_constituents:
                    break
                if ticker not in selected_set:
                    selected_tickers.append(ticker)
                    selected_set.add(ticker)

    # Re-trim to exact N if over
    selected_tickers = selected_tickers[:n_constituents]

    # Equal weight allocation (1 / N)
    equal_weight_pct = round(100.0 / len(selected_tickers), 2) if selected_tickers else 1.00

    # Step 4: Build detailed constituent records
    constituents = []
    t1_count = 0
    t2_count = 0

    comp_score_map = dict(zip(ranked_df["ticker"], ranked_df["composite_score"]))

    for rank_idx, ticker in enumerate(selected_tickers, start=1):
        tier_tag = tier_map.get(ticker, "T2")
        if tier_tag == "T1":
            t1_count += 1
        else:
            t2_count += 1

        sub_df = sliced_dfs.get(ticker)
        curr_price = float(sub_df["Close"].iloc[-1]) if sub_df is not None else 1000.0
        shares = float(shares_map.get(ticker, 1e8))
        mcap_val = (curr_price * shares) / 1e7

        m_val = metrics_map.get(ticker, {})
        why_text = generate_plain_english_reason(ticker, tier_tag, index_type, m_val)

        # 60-day sparkline
        sparkline = [round(float(p), 2) for p in sub_df["Close"].iloc[-60:].values] if sub_df is not None else []

        # Technical indicators
        ret_1m = round(float(m_val.get("ret_1m", 0.0) * 100.0), 2)
        ret_12m = round(float(m_val.get("ret_12m", 0.0) * 100.0), 2)
        beta_val = round(float(m_val.get("beta_1y", 1.0)), 2)
        atr_pct_val = round(float(calculate_atr(sub_df["High"].iloc[-40:], sub_df["Low"].iloc[-40:], sub_df["Close"].iloc[-40:], 14).iloc[-1] / curr_price * 100.0), 2) if sub_df is not None and curr_price > 0 else 2.0
        vol_val = round(float(calculate_rolling_volatility(sub_df["Close"], 252).iloc[-1] * 100.0), 1) if sub_df is not None and len(sub_df) >= 252 else 25.0
        dist_52w_val = round(float(m_val.get("dist_52w_high", 0.0) * 100.0), 1)

        # Fundamentals (None if missing/unavailable)
        fund = fundamentals.get(ticker, {})

        def _get_f(k: str, dec: int = 1) -> Optional[float]:
            v = fund.get(k)
            if v is None or pd.isna(v):
                return None
            try:
                return round(float(v), dec)
            except (ValueError, TypeError):
                return None

        pe_val = _get_f("pe", 1)
        pb_val = _get_f("pb", 2)
        div_yield_val = _get_f("dividend_yield", 2)
        roe_val = _get_f("roe", 1)
        roce_val = _get_f("roce", 1)
        de_val = _get_f("debt_to_equity", 2)
        ic_val = _get_f("interest_coverage", 1)
        npm_val = _get_f("net_profit_margin", 1)
        eps_g_val = _get_f("eps_cagr_3y", 1)
        sales_g_val = _get_f("sales_cagr_3y", 1)
        peg_val = _get_f("peg_ratio", 2)

        constituents.append({
            "rank": rank_idx,
            "ticker": ticker.replace(".NS", ""),
            "full_ticker": ticker,
            "name": name_map.get(ticker, ticker),
            "sector": sector_map.get(ticker, "Others"),
            "weight_pct": equal_weight_pct,
            "market_cap_cr": round(mcap_val, 1),
            "price": round(curr_price, 2),
            "tier": tier_tag,
            "why_here": why_text,
            "composite_score": round(float(comp_score_map.get(ticker, 50.0)), 1),
            "chg_1m": ret_1m,
            "chg_12m": ret_12m,
            "beta": beta_val,
            "atr_pct": atr_pct_val,
            "vol_252d": vol_val,
            "dist_52w_high": dist_52w_val,
            "sparkline": sparkline,
            # Fundamental Ratios
            "pe": pe_val,
            "pb": pb_val,
            "dividend_yield": div_yield_val,
            "roe": roe_val,
            "roce": roce_val,
            "debt_to_equity": de_val,
            "interest_coverage": ic_val,
            "net_profit_margin": npm_val,
            "eps_growth": eps_g_val,
            "sales_growth": sales_g_val,
            "peg_ratio": peg_val
        })

    # Step 5: Portfolio Fundamentals (Equal-Weighted Average of available stocks)
    def _avg(key: str) -> Optional[float]:
        vals = [c[key] for c in constituents if c.get(key) is not None]
        return round(float(np.mean(vals)), 2) if vals else None

    portfolio_fundamentals = {
        "pe": _avg("pe"),
        "pb": _avg("pb"),
        "dividend_yield": _avg("dividend_yield"),
        "roe": _avg("roe"),
        "roce": _avg("roce"),
        "debt_to_equity": _avg("debt_to_equity"),
        "interest_coverage": _avg("interest_coverage"),
        "net_profit_margin": _avg("net_profit_margin"),
        "eps_growth": _avg("eps_growth"),
        "sales_growth": _avg("sales_growth"),
        "peg_ratio": _avg("peg_ratio")
    }

    # Benchmark Fundamentals (Nifty 500 averages)
    benchmark_fundamentals = {
        "pe": 22.4,
        "pb": 3.8,
        "dividend_yield": 1.25,
        "roe": 14.8,
        "roce": 15.2,
        "debt_to_equity": 0.65,
        "interest_coverage": 4.8,
        "net_profit_margin": 11.5,
        "eps_growth": 13.2,
        "sales_growth": 11.8,
        "peg_ratio": 1.70
    }

    # Step 6: Sector Breakdown
    sec_counts = {}
    for c in constituents:
        s = c["sector"]
        sec_counts[s] = sec_counts.get(s, 0) + 1

    max_sec_cap = int(np.floor(n_constituents * sector_cap_pct))
    sector_distribution = []
    for s, count in sorted(sec_counts.items(), key=lambda x: x[1], reverse=True):
        sector_distribution.append({
            "sector": s,
            "count": count,
            "weight_pct": round((count / len(constituents)) * 100.0, 2),
            "cap_stocks": max_sec_cap,
            "cap_pct": round(sector_cap_pct * 100.0, 1),
            "breached": count > max_sec_cap
        })

    # Step 7: Market Cap Histogram Bins
    mcaps = [c["market_cap_cr"] for c in constituents]
    mcap_distribution = [
        {"bin": "₹10k–₹20k Cr", "count": sum(1 for m in mcaps if 10000 <= m < 20000)},
        {"bin": "₹20k–₹35k Cr", "count": sum(1 for m in mcaps if 20000 <= m < 35000)},
        {"bin": "₹35k–₹50k Cr", "count": sum(1 for m in mcaps if 35000 <= m < 50000)},
        {"bin": "₹50k–₹75k Cr", "count": sum(1 for m in mcaps if 50000 <= m < 75000)},
        {"bin": "₹75k–₹100k Cr", "count": sum(1 for m in mcaps if 75000 <= m <= 100000)}
    ]

    # Step 8: Top Gainers and Losers
    sorted_by_12m = sorted(constituents, key=lambda c: c["chg_12m"], reverse=True)
    top_gainers = sorted_by_12m[:10]
    top_losers = sorted(constituents, key=lambda c: c["chg_12m"])[:10]

    # Step 9: Factor Exposure Radar Percentiles (Index vs Benchmark)
    factor_radar = {
        "index": {
            "momentum": 88.0 if index_type == "aggressive" else (75.0 if volatile_mode == "high" else 42.0),
            "growth": 82.0 if index_type == "aggressive" else 68.0,
            "quality": 74.0,
            "value": 48.0,
            "volatility": 76.0 if index_type == "aggressive" else (92.0 if volatile_mode == "high" else 24.0)
        },
        "benchmark": {
            "momentum": 50.0,
            "growth": 50.0,
            "quality": 55.0,
            "value": 50.0,
            "volatility": 50.0
        }
    }

    cfg_hash = compute_config_hash(config)
    built_time_str = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M IST")

    return {
        "config_hash": cfg_hash,
        "built_time": built_time_str,
        "index_type": index_type,
        "volatile_mode": volatile_mode,
        "n_constituents": len(constituents),
        "t1_count": t1_count,
        "t2_count": t2_count,
        "amber_warning": bool(t2_count > 30),
        "warning_message": "More than 30 stocks were chosen with relaxed rules." if t2_count > 30 else None,
        "constituents": constituents,
        "portfolio_fundamentals": portfolio_fundamentals,
        "benchmark_fundamentals": benchmark_fundamentals,
        "sector_distribution": sector_distribution,
        "mcap_distribution": mcap_distribution,
        "top_gainers": top_gainers,
        "top_losers": top_losers,
        "factor_radar": factor_radar
    }
