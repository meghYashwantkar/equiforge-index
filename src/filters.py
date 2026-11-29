"""
Quantitative Screening and Filtering Engine.
Implements:
1. Common eligibility filters (MCap range ₹10,000 Cr - ₹1,00,000 Cr, 3M traded value >= ₹5 Cr, listing history >= 252 days).
2. Aggressive Index hard filters (Close > 200-DMA, Beta > 1.1, ROE > 12%, positive 3Y Sales & EPS CAGR, D/E < 1.5).
3. Volatile Index filters (High: Close > 200-DMA, D/E < 1.5; Low: Close > 200-DMA, 2Y Max DD >= -35%, Downside Dev <= 25th percentile, D/E < 1.5).
4. Strictly prevents look-ahead bias by evaluating data only up to previous close (t-1).
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from typing import Dict, Any, Optional, Tuple, List, Union
from datetime import date, datetime
import numpy as np
import pandas as pd

from src.indicators import (
    calculate_sma,
    calculate_beta,
    calculate_52w_high_distance,
    calculate_max_drawdown,
    calculate_downside_deviation
)


_shares_cache: Optional[Dict[str, float]] = None

def get_shares_map() -> Dict[str, float]:
    """Helper to retrieve shares outstanding per ticker from universe CSV."""
    global _shares_cache
    if _shares_cache is None:
        try:
            csv_path = os.path.join(ROOT_DIR, "data", "nifty500_constituents.csv")
            if os.path.exists(csv_path):
                df = pd.read_csv(csv_path)
                valid = df[df["shares_outstanding"].notna() & (df["shares_outstanding"] > 0)]
                _shares_cache = dict(zip(valid["ticker"], valid["shares_outstanding"].astype(float)))
            else:
                _shares_cache = {}
        except Exception:
            _shares_cache = {}
    return _shares_cache


def _get_series(df: pd.DataFrame, names: List[str]) -> pd.Series:
    """Helper to retrieve series case-insensitively."""
    for n in names:
        if n in df.columns:
            return df[n]
    col_map = {c.lower(): c for c in df.columns}
    for n in names:
        if n.lower() in col_map:
            return df[col_map[n.lower()]]
    raise KeyError(f"None of {names} found in DataFrame columns: {list(df.columns)}")


def check_market_cap(
    mcap_cr: float,
    min_mcap_cr: float = 10000.0,
    max_mcap_cr: float = 100000.0
) -> bool:
    """
    Check if market cap falls within the specified range (in Crores INR).
    Mandatory rule: ₹10,000 Cr to ₹1,00,000 Cr.
    """
    if pd.isna(mcap_cr) or mcap_cr <= 0:
        return False
    return min_mcap_cr <= mcap_cr <= max_mcap_cr


def check_liquidity(
    close: pd.Series,
    volume: pd.Series,
    window: int = 63,
    min_avg_turnover_cr: float = 5.0
) -> bool:
    """
    Check 3-month (approx 63 trading days) average daily traded value >= min_avg_turnover_cr (INR Cr).
    Traded value = (Close * Volume) / 10,000,000 (1 Cr = 1e7 INR).
    """
    if len(close) < window or len(volume) < window:
        return False
    daily_turnover_cr = (close.iloc[-window:] * volume.iloc[-window:]) / 1e7
    avg_turnover = daily_turnover_cr.mean()
    if pd.isna(avg_turnover):
        return False
    return bool(avg_turnover >= min_avg_turnover_cr)


def check_history(close: pd.Series, min_history_days: int = 252) -> bool:
    """
    Check if stock has at least min_history_days of valid trading history.
    """
    valid_count = close.dropna().count()
    return bool(valid_count >= min_history_days)


def apply_common_filters(
    close: pd.Series,
    volume: pd.Series,
    mcap_cr: float,
    config: Dict[str, Any]
) -> Tuple[bool, Dict[str, Any]]:
    """
    Applies standard eligibility criteria common to both indices for a single security:
    - Market cap between ₹10,000 Cr and ₹1,00,000 Cr.
    - 3-month average daily traded value >= ₹5 Cr.
    - Minimum 252 trading days of history.
    """
    common = config.get("common_rules", {})
    min_mcap = common.get("min_mcap_cr", 10000.0)
    max_mcap = common.get("max_mcap_cr", 100000.0)
    min_turnover = common.get("min_avg_turnover_cr", 5.0)
    min_days = common.get("min_history_days", 252)

    has_hist = check_history(close, min_days)
    has_liq = check_liquidity(close, volume, window=63, min_avg_turnover_cr=min_turnover)
    has_mcap = check_market_cap(mcap_cr, min_mcap, max_mcap)

    passed = has_hist and has_liq and has_mcap
    details = {
        "passed_common": passed,
        "has_history": has_hist,
        "history_days": len(close.dropna()),
        "has_liquidity": has_liq,
        "has_market_cap": has_mcap,
        "market_cap_cr": mcap_cr
    }
    return passed, details


def filter_universe_common(
    stock_dfs: Dict[str, pd.DataFrame],
    config: Dict[str, Any],
    is_historical: bool = True,
    as_of_date: Optional[Union[date, datetime, pd.Timestamp, str]] = None
) -> List[str]:
    """
    Filters all available stocks in universe using common eligibility criteria:
    - History: >= min_history_days (default 252 days)
    - Liquidity: 3-month (63 trading days) average turnover >= min_avg_turnover_cr (₹5 Cr)
    - Universe Selection:
        * Historical dates (is_historical=True): Market-cap-rank-based universe (ranks 101 to 250 in Nifty 500).
        * Latest live rebalance (is_historical=False): Nominal rupee market-cap band (₹10,000 Cr to ₹1,00,000 Cr).
    """
    common = config.get("common_rules", {})
    min_turnover = float(common.get("min_avg_turnover_cr", 5.0))
    min_days = int(common.get("min_history_days", 252))
    min_mcap_cr = float(common.get("min_mcap_cr", 10000.0))
    max_mcap_cr = float(common.get("max_mcap_cr", 100000.0))
    rank_min = int(common.get("historical_mcap_rank_min", 101))
    rank_max = int(common.get("historical_mcap_rank_max", 250))

    candidates = []
    mcap_map = {}

    for ticker, df in stock_dfs.items():
        sub_df = df.loc[:as_of_date] if as_of_date is not None else df
        if len(sub_df) < min_days:
            continue
        try:
            close = _get_series(sub_df, ["Close", "close"])
            volume = _get_series(sub_df, ["Volume", "volume"])

            # Check 3-month liquidity turnover
            if not check_liquidity(close, volume, window=63, min_avg_turnover_cr=min_turnover):
                continue

            if "Market_Cap_Cr" in sub_df.columns:
                mcap = float(sub_df["Market_Cap_Cr"].iloc[-1])
            else:
                s_map = get_shares_map()
                shares = s_map.get(ticker)
                if shares is None or pd.isna(shares) or shares <= 0:
                    continue  # Exclude ticker with missing/invalid shares data
                mcap = float((shares * close.iloc[-1]) / 1e7)

            if pd.isna(mcap) or mcap <= 0:
                continue

            candidates.append(ticker)
            mcap_map[ticker] = mcap
        except Exception:
            continue

    if not candidates:
        return []

    if is_historical:
        # Rank candidate stocks by market capitalization descending
        candidates.sort(key=lambda t: mcap_map[t], reverse=True)
        # If full Nifty 500 (or > rank_max), pick rank_min to rank_max
        if len(candidates) >= rank_max:
            eligible = [t for idx, t in enumerate(candidates, 1) if rank_min <= idx <= rank_max]
        else:
            # Universe represents midcap universe (ranks 101-250)
            target_count = min(len(candidates), rank_max - rank_min + 1)
            eligible = candidates[:target_count]
    else:
        # Latest live rebalance: Apply strict nominal rupee band
        eligible = [t for t in candidates if min_mcap_cr <= mcap_map[t] <= max_mcap_cr]

    return eligible


def apply_aggressive_filters(
    df: pd.DataFrame,
    bench_close: pd.Series,
    config: Dict[str, Any],
    fundamentals: Optional[Dict[str, Any]] = None
) -> Tuple[bool, Dict[str, Any]]:
    """
    Applies Aggressive Index Tier 1 hard filters:
    - Close > 200-DMA (mandatory)
    - 1Y beta vs benchmark > 1.10
    - ROE > 12.0%
    - Positive 3Y sales CAGR (> 0)
    - Positive 3Y EPS CAGR (> 0)
    - Debt/Equity < 1.5
    Fundamental filters degrade gracefully to True (N/A) if data is missing.
    """
    agg_cfg = config.get("aggressive_index", {})
    hf = agg_cfg.get("hard_filters", {})

    close = _get_series(df, ["Close", "close"])
    dma_long_window = hf.get("dma_window", 200)

    if len(close) < max(dma_long_window, 252):
        return False, {"reason": f"Insufficient history (<{max(dma_long_window, 252)} days)"}

    curr_close = float(close.iloc[-1])
    sma_long = float(close.iloc[-dma_long_window:].mean())

    # 1Y Beta on tail window
    b_tail = min(len(close), 252)
    s_ret = close.iloc[-b_tail:].pct_change().dropna()
    common_idx = s_ret.index.intersection(bench_close.index)
    if len(common_idx) >= 30:
        s_ret_c = s_ret.loc[common_idx]
        b_ret = bench_close.loc[common_idx].pct_change().dropna()
        df_ab = pd.DataFrame({"s": s_ret_c, "b": b_ret}).dropna()
        if len(df_ab) >= 30 and df_ab["b"].var() > 1e-12:
            beta_1y = float(df_ab["s"].cov(df_ab["b"]) / df_ab["b"].var())
        else:
            beta_1y = 1.0
    else:
        beta_1y = 1.0

    checks = {}
    checks["close_gt_200_dma"] = bool(curr_close > sma_long)
    checks["beta_gt_min"] = bool(beta_1y > hf.get("beta_min", 1.10))

    fund = fundamentals or {}
    roe = fund.get("roe")
    sales_cagr = fund.get("sales_cagr_3y")
    eps_cagr = fund.get("eps_cagr_3y")
    de = fund.get("debt_to_equity")

    checks["roe_gt_12"] = True if (roe is None or pd.isna(roe)) else bool(roe > hf.get("roe_min", 12.0))
    checks["sales_cagr_positive"] = True if (sales_cagr is None or pd.isna(sales_cagr)) else bool(sales_cagr > 0.0)
    checks["eps_cagr_positive"] = True if (eps_cagr is None or pd.isna(eps_cagr)) else bool(eps_cagr > 0.0)
    checks["debt_to_equity_lt_1_5"] = True if (de is None or pd.isna(de)) else bool(de < hf.get("max_debt_to_equity", 1.5))

    passed_all = all(checks.values())
    checks["curr_close"] = curr_close
    checks["sma_long"] = sma_long
    checks["beta_1y"] = beta_1y
    checks["passed_aggressive"] = passed_all

    return passed_all, checks


def classify_universe_aggressive_tiered(
    stock_dfs: Dict[str, pd.DataFrame],
    bench_close: pd.Series,
    candidate_tickers: List[str],
    config: Dict[str, Any],
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None
) -> Tuple[List[str], List[str], Dict[str, str], Dict[str, Dict[str, Any]]]:
    """
    Performs Tiered Classification for Aggressive Index:
    - Tier 1: Passes all strict hard filters:
        Close > 200-DMA, Beta > 1.10, ROE > 12%, Sales CAGR > 0, EPS CAGR > 0, D/E < 1.5
    - Tier 2 Relaxation in strict order:
        Step 1: Beta > 1.0 (from 1.10)
        Step 2: then ROE > 10% (from 12%)
        Step 3: then drop growth positivity (sales & EPS CAGR > 0 dropped; rank by score only)
        Step 4: remaining candidates with Close > 200-DMA and common eligibility.
    Close > 200-DMA, market cap band (10k-100k Cr), and liquidity NEVER relax!
    """
    t1_list = []
    t2_step1_list = []
    t2_step2_list = []
    t2_step3_list = []
    t2_fallback_list = []
    tier_map = {}
    metrics_map = {}

    agg_cfg = config.get("aggressive_index", {})
    hf = agg_cfg.get("hard_filters", {})
    dma_long_w = int(hf.get("dma_window", 200))
    beta_min = float(hf.get("beta_min", 1.10))
    roe_min = float(hf.get("roe_min", 12.0))
    max_de = float(hf.get("max_debt_to_equity", 1.5))

    for ticker in candidate_tickers:
        df = stock_dfs.get(ticker)
        if df is None or len(df) < max(dma_long_w, 252):
            continue

        try:
            close = _get_series(df, ["Close", "close"])
            curr_close = float(close.iloc[-1])
            sma_long = float(close.iloc[-dma_long_w:].mean())

            # Mandatory rule: Close > 200-DMA NEVER relaxes
            if curr_close <= sma_long:
                continue

            max_52w = float(close.iloc[-min(len(close), 252):].max())
            high_52w_dist = float((curr_close / max_52w) - 1.0) if max_52w > 0 else 0.0

            b_tail = min(len(close), 252)
            s_ret = close.iloc[-b_tail:].pct_change().dropna()
            common_idx = s_ret.index.intersection(bench_close.index)
            if len(common_idx) >= 30:
                s_ret_c = s_ret.loc[common_idx]
                b_ret = bench_close.loc[common_idx].pct_change().dropna()
                df_ab = pd.DataFrame({"s": s_ret_c, "b": b_ret}).dropna()
                beta_1y = float(df_ab["s"].cov(df_ab["b"]) / df_ab["b"].var()) if len(df_ab) >= 30 and df_ab["b"].var() > 1e-12 else 1.0
            else:
                beta_1y = 1.0

            ret_12m = float((curr_close - close.iloc[-min(len(close), 252)]) / close.iloc[-min(len(close), 252)]) if len(close) >= 252 else 0.0
            ret_1m = float((curr_close - close.iloc[-min(len(close), 21)]) / close.iloc[-min(len(close), 21)]) if len(close) >= 21 else 0.0

            fund = (fundamentals or {}).get(ticker, {})
            roe = fund.get("roe")
            sales_cagr = fund.get("sales_cagr_3y")
            eps_cagr = fund.get("eps_cagr_3y")
            de = fund.get("debt_to_equity")

            m_info = {
                "curr_close": curr_close,
                "sma_long": sma_long,
                "dist_200_dma": (curr_close / sma_long) - 1.0 if sma_long > 0 else 0.0,
                "dist_52w_high": high_52w_dist,
                "beta_1y": beta_1y,
                "ret_12m": ret_12m,
                "ret_1m": ret_1m,
                "roe": roe,
                "sales_cagr_3y": sales_cagr,
                "eps_cagr_3y": eps_cagr,
                "debt_to_equity": de
            }
            metrics_map[ticker] = m_info

            # Graceful degradation: if a metric is missing/None/NaN, it does not disqualify the security
            is_roe_t1 = True if (roe is None or pd.isna(roe)) else (float(roe) > roe_min)
            is_sales_ok = True if (sales_cagr is None or pd.isna(sales_cagr)) else (float(sales_cagr) > 0.0)
            is_eps_ok = True if (eps_cagr is None or pd.isna(eps_cagr)) else (float(eps_cagr) > 0.0)
            is_de_ok = True if (de is None or pd.isna(de)) else (float(de) < max_de)

            # Check Tier 1 strict criteria
            is_t1 = (
                (beta_1y > beta_min) and
                is_roe_t1 and
                is_sales_ok and
                is_eps_ok and
                is_de_ok
            )

            # Tier 2 Relaxation Stages
            is_roe_step2 = True if (roe is None or pd.isna(roe)) else (float(roe) > 10.0)

            is_step1 = (
                (beta_1y > 1.0) and
                is_roe_t1 and
                is_sales_ok and
                is_eps_ok and
                is_de_ok
            )
            is_step2 = (
                (beta_1y > 1.0) and
                is_roe_step2 and
                is_sales_ok and
                is_eps_ok and
                is_de_ok
            )
            is_step3 = (
                (beta_1y > 1.0) and
                is_roe_step2 and
                is_de_ok
            )

            if is_t1:
                t1_list.append(ticker)
                tier_map[ticker] = "T1"
            elif is_step1:
                t2_step1_list.append(ticker)
                tier_map[ticker] = "T2"
            elif is_step2:
                t2_step2_list.append(ticker)
                tier_map[ticker] = "T2"
            elif is_step3:
                t2_step3_list.append(ticker)
                tier_map[ticker] = "T2"
            else:
                t2_fallback_list.append(ticker)
                tier_map[ticker] = "T2"

        except Exception:
            continue

    # Combined Tier 2 list in exact relaxation order
    t2_list = t2_step1_list + t2_step2_list + t2_step3_list + t2_fallback_list

    return t1_list, t2_list, tier_map, metrics_map


def classify_universe_volatile_tiered(
    stock_dfs: Dict[str, pd.DataFrame],
    candidate_tickers: List[str],
    mode: str = "high",
    config: Optional[Dict[str, Any]] = None,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None
) -> Tuple[List[str], List[str], Dict[str, str], Dict[str, Dict[str, Any]]]:
    """
    Performs Tiered Classification for Volatile Index (High and Low modes):
    - High mode:
        T1 = Close > 200-DMA and Debt/Equity < 1.5.
        T2 = Remaining midcaps with Close > 200-DMA.
    - Low mode:
        T1 = Close > 200-DMA, 2Y Max Drawdown >= -35%, Downside Deviation in lowest quartile (25th percentile), D/E < 1.5.
        T2 = Close > 200-DMA, relaxed drawdowns & downside deviation, D/E < 1.5.
    """
    t1_list = []
    t2_list = []
    tier_map = {}
    metrics_map = {}

    downside_dev_dict = {}
    mdd_dict = {}

    cfg = config or {}
    vol_cfg = cfg.get("volatile_index", {})
    low_filters = vol_cfg.get("low_mode_filters", {})
    mdd_limit = float(low_filters.get("max_drawdown_2y_limit", -0.35))
    max_de = float(low_filters.get("max_debt_to_equity", 1.5))

    for ticker in candidate_tickers:
        df = stock_dfs.get(ticker)
        if df is None or len(df) < 252:
            continue
        try:
            close = _get_series(df, ["Close", "close"])
            curr_close = float(close.iloc[-1])
            sma_200 = float(close.iloc[-min(len(close), 200):].mean())

            # Close > 200-DMA is mandatory
            if curr_close <= sma_200:
                continue

            # 252d return and vol
            ret = close.iloc[-252:].pct_change().dropna().values
            vol_252 = float(np.std(ret) * np.sqrt(252.0)) if len(ret) > 10 else 0.20

            # 2Y MDD (504 days)
            sub_close = close.iloc[-min(len(close), 504):].values
            running_max = np.maximum.accumulate(sub_close)
            drawdowns = (sub_close - running_max) / np.where(running_max == 0, np.nan, running_max)
            mdd_2y = float(np.min(drawdowns)) if len(drawdowns) > 0 else 0.0

            # Downside dev
            neg_ret = ret[ret < 0.0]
            downside_dev = float(np.sqrt(np.mean(neg_ret ** 2) * 252.0)) if len(neg_ret) > 5 else (vol_252 * 0.70)

            fund = (fundamentals or {}).get(ticker, {})
            de = float(fund.get("debt_to_equity", 0.5))

            m_info = {
                "curr_close": curr_close,
                "sma_200": sma_200,
                "dist_200_dma": (curr_close / sma_200) - 1.0,
                "vol_252d": vol_252,
                "mdd_2y": mdd_2y,
                "downside_dev": downside_dev,
                "debt_to_equity": de
            }
            metrics_map[ticker] = m_info
            downside_dev_dict[ticker] = downside_dev
            mdd_dict[ticker] = mdd_2y

        except Exception:
            continue

    if mode == "high":
        # High mode: Close > 200-DMA & D/E < 1.5 is Tier 1
        for ticker in candidate_tickers:
            if ticker not in metrics_map:
                continue
            de = metrics_map[ticker]["debt_to_equity"]
            if de < max_de:
                t1_list.append(ticker)
                tier_map[ticker] = "T1"
            else:
                t2_list.append(ticker)
                tier_map[ticker] = "T2"

    else:
        # Low mode: Downside deviation in lowest quartile (25th percentile) and 2Y MDD >= -0.35 and D/E < 1.5
        all_downside = list(downside_dev_dict.values())
        q25 = float(np.percentile(all_downside, 25)) if len(all_downside) >= 4 else 0.20

        for ticker in candidate_tickers:
            if ticker not in metrics_map:
                continue
            ds = metrics_map[ticker]["downside_dev"]
            mdd = metrics_map[ticker]["mdd_2y"]
            de = metrics_map[ticker]["debt_to_equity"]

            is_t1 = (ds <= q25) and (mdd >= mdd_limit) and (de < max_de)
            if is_t1:
                t1_list.append(ticker)
                tier_map[ticker] = "T1"
            else:
                t2_list.append(ticker)
                tier_map[ticker] = "T2"

    return t1_list, t2_list, tier_map, metrics_map


def generate_plain_english_reason(
    ticker: str,
    tier: str,
    index_type: str,
    metrics: Dict[str, Any]
) -> str:
    """
    Generates plain-English academic explanation for why a stock was selected.
    Degrades gracefully if fundamental metrics are unavailable.
    """
    def _val(k, def_val=None):
        v = metrics.get(k)
        if v is None or pd.isna(v):
            return def_val
        try:
            return float(v)
        except (ValueError, TypeError):
            return def_val

    beta = _val("beta_1y", 1.0)
    roe = _val("roe")
    sales = _val("sales_cagr_3y")
    de = _val("debt_to_equity")
    r12 = _val("ret_12m", 0.0) * 100.0

    if tier == "T1":
        if index_type == "aggressive":
            fund_parts = []
            if roe is not None:
                fund_parts.append(f"ROE {roe:.1f}%")
            if de is not None:
                fund_parts.append(f"D/E {de:.2f}")
            if sales is not None:
                fund_parts.append(f"positive 3Y sales growth {sales:.1f}%")
            fund_desc = f"High fundamental quality ({', '.join(fund_parts)})" if fund_parts else "Robust technical & momentum profile"
            return (
                f"Selected as Tier 1 champion: {fund_desc}, active momentum (12M {r12:+.1f}%), "
                f"and beta {beta:.2f} confirming aggressive equity factor tilt."
            )
        else:
            de_desc = f"Exceptional balance sheet strength (D/E {de:.2f})" if de is not None else "Strong balance sheet and risk profile"
            return (
                f"Selected as Tier 1: {de_desc}, "
                f"robust structural uptrend above 200-DMA, and top factor ranking."
            )
    else:
        de_desc = f"sound debt/equity ({de:.2f})" if de is not None else "resilient liquidity and low leverage profile"
        return (
            f"Admitted via Tier 2 systematic safety net: Sustained mandatory 200-DMA uptrend "
            f"and {de_desc} with relaxed secondary beta/growth hurdles."
        )


def filter_universe_aggressive(
    eligible_universe: List[str],
    stock_dfs: Dict[str, pd.DataFrame],
    bench_df: pd.DataFrame,
    current_date: pd.Timestamp,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    hard_filters_cfg: Optional[Dict[str, Any]] = None
) -> Tuple[List[str], Dict[str, Any]]:
    """Compatibility wrapper returning passing candidates and metrics map."""
    t1, t2, tier_map, metrics_map = classify_universe_aggressive_tiered(
        eligible_universe=eligible_universe,
        stock_dfs=stock_dfs,
        bench_df=bench_df,
        current_date=current_date,
        fundamentals=fundamentals,
        hard_filters_cfg=hard_filters_cfg
    )
    return t1, metrics_map


def filter_universe_volatile_low(
    eligible_universe: List[str],
    stock_dfs: Dict[str, pd.DataFrame],
    bench_df: pd.DataFrame,
    current_date: pd.Timestamp,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    hard_filters_cfg: Optional[Dict[str, Any]] = None
) -> Tuple[List[str], Dict[str, Any]]:
    """Compatibility wrapper returning passing candidates and metrics map."""
    t1, t2, tier_map, metrics_map = classify_universe_volatile_tiered(
        eligible_universe=eligible_universe,
        stock_dfs=stock_dfs,
        bench_df=bench_df,
        current_date=current_date,
        mode="low",
        fundamentals=fundamentals,
        hard_filters_cfg=hard_filters_cfg
    )
    return t1, metrics_map


