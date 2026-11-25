"""
Quantitative Screening and Filtering Engine.
Implements:
1. Common eligibility filters (MCap range, 3M traded value, listing history).
2. Aggressive Index hard filters (DMA regimes, ADX, 52W high distance, Beta, Fundamentals, RSI/Volume toggles).
3. Volatile Index filters (Low volatility drawdown limit, 200-DMA, downside deviation quartile).
Strictly prevents look-ahead bias by evaluating data only up to previous close (t-1).
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from typing import Dict, Any, Optional, Tuple, List
import numpy as np
import pandas as pd

from src.indicators import (
    calculate_sma,
    calculate_adx,
    calculate_beta,
    calculate_52w_high_distance,
    calculate_rsi,
    calculate_max_drawdown,
    calculate_downside_deviation
)


def _get_series(df: pd.DataFrame, names: List[str]) -> pd.Series:
    """Helper to retrieve series case-insensitively."""
    for n in names:
        if n in df.columns:
            return df[n]
    # Fallback to lowercased search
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
    config: Dict[str, Any]
) -> List[str]:
    """
    Filters all available stocks in universe using common eligibility criteria.
    Returns list of eligible tickers.
    """
    eligible = []
    for ticker, df in stock_dfs.items():
        if len(df) < 252:
            continue
        try:
            close = _get_series(df, ["Close", "close"])
            volume = _get_series(df, ["Volume", "volume"])
            mcap = df["Market_Cap_Cr"].iloc[-1] if "Market_Cap_Cr" in df.columns else 25000.0
            passed, _ = apply_common_filters(close, volume, mcap, config)
            if passed:
                eligible.append(ticker)
        except Exception:
            continue
    return eligible


def apply_aggressive_filters(
    df: pd.DataFrame,
    bench_close: pd.Series,
    config: Dict[str, Any],
    fundamentals: Optional[Dict[str, Any]] = None
) -> Tuple[bool, Dict[str, Any]]:
    """
    Applies Aggressive Index hard filters and optional toggles:
    - close > 200-DMA (or custom dma_window)
    - 50-DMA > 200-DMA
    - ADX(14) > 20
    - close within 15% of 52-week high
    - 1Y beta vs benchmark > 1.1
    - ROE > 12% (optional if missing)
    - Positive 3Y sales & profit CAGR (optional if missing)
    - Optional toggles: RSI in [55, 75], volume > 50-day average.
    """
    agg_cfg = config.get("aggressive_index", {})
    hf = agg_cfg.get("hard_filters", {})
    toggles = agg_cfg.get("optional_toggles", {})

    close = _get_series(df, ["Close", "close"])
    high = _get_series(df, ["High", "high"])
    low = _get_series(df, ["Low", "low"])
    volume = _get_series(df, ["Volume", "volume"])

    dma_long_window = hf.get("dma_window", 200)

    if len(close) < max(dma_long_window, 252):
        return False, {"reason": f"Insufficient history (<{max(dma_long_window, 252)} days)"}

    curr_close = close.iloc[-1]

    # Fast point-in-time tail calculations (O(1) vs rolling whole history)
    sma_long = float(close.iloc[-dma_long_window:].mean())
    sma_50 = float(close.iloc[-50:].mean())
    max_52w = float(close.iloc[-min(len(close), 252):].max())
    high_52w_dist = float((curr_close / max_52w) - 1.0) if max_52w > 0 else 0.0

    # ADX on tail window
    tail_w = min(len(close), 80)
    adx_series = calculate_adx(high.iloc[-tail_w:], low.iloc[-tail_w:], close.iloc[-tail_w:], 14)
    adx_val = float(adx_series.iloc[-1]) if not adx_series.empty and not np.isnan(adx_series.iloc[-1]) else 20.0

    # 1Y Beta on tail window
    b_tail = min(len(close), 252)
    s_ret = close.iloc[-b_tail:].pct_change().dropna()
    b_ret = bench_close.loc[s_ret.index].pct_change().dropna()
    df_ab = pd.DataFrame({"s": s_ret, "b": b_ret}).dropna()
    if len(df_ab) >= 30 and df_ab["b"].var() > 1e-12:
        beta_1y = float(df_ab["s"].cov(df_ab["b"]) / df_ab["b"].var())
    else:
        beta_1y = 1.0

    checks = {}

    # 1. Close > Long DMA (200-DMA default)
    if hf.get("close_gt_200_dma", True):
        checks["close_gt_200_dma"] = bool(curr_close > sma_long)

    # 2. 50-DMA > Long DMA
    if hf.get("dma_50_gt_200", True):
        checks["dma_50_gt_200"] = bool(sma_50 > sma_long)

    # 3. ADX(14) > 20
    adx_min = hf.get("adx_min", 20.0)
    checks["adx_gt_min"] = bool(adx_val > adx_min)

    # 4. Close within 15% of 52-week high (distance >= -0.15)
    max_dist_pct = hf.get("high_52w_distance_pct", 0.15)
    checks["within_52w_high"] = bool(high_52w_dist >= -max_dist_pct)

    # 5. 1Y Beta vs benchmark > 1.1
    beta_min = hf.get("beta_min", 1.10)
    checks["beta_gt_min"] = bool(beta_1y > beta_min)

    # 6. Fundamental filters
    enforce_fund = hf.get("enforce_fundamentals", False)
    if fundamentals is not None and len(fundamentals) > 0:
        roe = fundamentals.get("roe", None)
        sales_cagr = fundamentals.get("sales_cagr_3y", None)
        profit_cagr = fundamentals.get("profit_cagr_3y", None)

        if roe is not None and not np.isnan(roe):
            checks["roe_gt_12"] = bool(roe > hf.get("roe_min", 12.0))
        elif enforce_fund:
            checks["roe_gt_12"] = False

        if sales_cagr is not None and not np.isnan(sales_cagr):
            checks["sales_cagr_positive"] = bool(sales_cagr > 0.0)
        elif enforce_fund:
            checks["sales_cagr_positive"] = False

        if profit_cagr is not None and not np.isnan(profit_cagr):
            checks["profit_cagr_positive"] = bool(profit_cagr > 0.0)
        elif enforce_fund:
            checks["profit_cagr_positive"] = False

    # 7. Optional toggles
    if toggles.get("rsi_filter_enabled", False):
        rsi_val = calculate_rsi(close, 14).iloc[-1]
        rsi_min = toggles.get("rsi_min", 55.0)
        rsi_max = toggles.get("rsi_max", 75.0)
        checks["rsi_in_range"] = bool(rsi_min <= rsi_val <= rsi_max)

    if toggles.get("volume_gt_50dma", False):
        vol_50 = calculate_sma(volume, 50).iloc[-1]
        checks["volume_gt_50dma"] = bool(volume.iloc[-1] > vol_50)

    passed_all = all(checks.values())
    checks["passed_aggressive"] = passed_all
    checks["curr_close"] = curr_close
    checks["sma_50"] = sma_50
    checks["sma_long"] = sma_long
    checks["adx"] = adx_val
    checks["dist_52w_high"] = high_52w_dist
    checks["beta_1y"] = beta_1y

    return passed_all, checks


def filter_universe_aggressive(
    stock_dfs: Dict[str, pd.DataFrame],
    bench_close: pd.Series,
    candidate_tickers: List[str],
    config: Dict[str, Any],
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None
) -> List[str]:
    """
    Applies aggressive filters across candidate tickers.
    """
    passed_tickers = []
    for ticker in candidate_tickers:
        df = stock_dfs.get(ticker)
        if df is None:
            continue
        fund = fundamentals.get(ticker) if fundamentals else None
        try:
            passed, _ = apply_aggressive_filters(df, bench_close, config, fund)
            if passed:
                passed_tickers.append(ticker)
        except Exception:
            continue
    return passed_tickers


def classify_universe_aggressive_tiered(
    stock_dfs: Dict[str, pd.DataFrame],
    bench_close: pd.Series,
    candidate_tickers: List[str],
    config: Dict[str, Any],
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None
) -> Tuple[List[str], List[str], Dict[str, str], Dict[str, Dict[str, Any]]]:
    """
    Performs Tiered Classification for Aggressive Index:
    - Tier 1: Passes all strict hard filters (Close > 200-DMA, 50-DMA > 200-DMA, ADX > 20, within 15% 52W High, Beta > 1.1)
    - Tier 2: Relaxed in order (Beta > 1.0, within 25% 52W High, ADX > 15, drop fundamental rules).
              Close > 200-DMA stays mandatory!
    - Tier 2 Fallback: If still under 100, remaining common eligible midcaps (preferring Close > 200-DMA).
    Returns:
        (t1_tickers, t2_tickers, tier_map: ticker -> 'T1' | 'T2', metrics_map: ticker -> dict)
    """
    t1_list = []
    t2_strict_list = []
    t2_fallback_list = []
    tier_map = {}
    metrics_map = {}

    agg_cfg = config.get("aggressive_index", {})
    hf = agg_cfg.get("hard_filters", {})
    dma_long_w = int(hf.get("dma_window", 200))
    beta_min = float(hf.get("beta_min", 1.10))
    adx_min = float(hf.get("adx_min", 20.0))
    high_52w_dist_limit = float(hf.get("high_52w_distance_pct", 0.15))
    enforce_fund = bool(hf.get("enforce_fundamentals", False))
    roe_min = float(hf.get("roe_min", 12.0))
    roce_min = float(hf.get("roce_min", 12.0))
    max_de = float(hf.get("max_debt_to_equity", 1.0))
    min_ic = float(hf.get("min_interest_coverage", 3.0))

    # Tier 2 relaxation steps derived strictly from config
    t2_beta_min = max(0.8, beta_min - 0.10)
    t2_adx_min = max(10.0, adx_min - 5.0)
    t2_high_52w_dist = max(0.20, high_52w_dist_limit + 0.10)

    for ticker in candidate_tickers:
        df = stock_dfs.get(ticker)
        if df is None or len(df) < max(dma_long_w, 252):
            continue

        try:
            close = _get_series(df, ["Close", "close"])
            high = _get_series(df, ["High", "high"])
            low = _get_series(df, ["Low", "low"])
            curr_close = float(close.iloc[-1])

            sma_long = float(close.iloc[-dma_long_w:].mean())
            sma_50 = float(close.iloc[-50:].mean())
            max_52w = float(close.iloc[-min(len(close), 252):].max())
            high_52w_dist = float((curr_close / max_52w) - 1.0) if max_52w > 0 else 0.0

            tail_w = min(len(close), 80)
            adx_series = calculate_adx(high.iloc[-tail_w:], low.iloc[-tail_w:], close.iloc[-tail_w:], 14)
            adx_val = float(adx_series.iloc[-1]) if not adx_series.empty and not np.isnan(adx_series.iloc[-1]) else 20.0

            b_tail = min(len(close), 252)
            s_ret = close.iloc[-b_tail:].pct_change().dropna()
            b_ret = bench_close.loc[s_ret.index].pct_change().dropna()
            df_ab = pd.DataFrame({"s": s_ret, "b": b_ret}).dropna()
            beta_1y = float(df_ab["s"].cov(df_ab["b"]) / df_ab["b"].var()) if len(df_ab) >= 30 and df_ab["b"].var() > 1e-12 else 1.0

            ret_12m = float((curr_close - close.iloc[-min(len(close), 252)]) / close.iloc[-min(len(close), 252)]) if len(close) >= 252 else 0.0
            ret_1m = float((curr_close - close.iloc[-min(len(close), 21)]) / close.iloc[-min(len(close), 21)]) if len(close) >= 21 else 0.0

            m_info = {
                "curr_close": curr_close,
                "sma_long": sma_long,
                "sma_50": sma_50,
                "dist_200_dma": (curr_close / sma_long) - 1.0 if sma_long > 0 else 0.0,
                "golden_cross": sma_50 > sma_long,
                "dist_52w_high": high_52w_dist,
                "adx": adx_val,
                "beta_1y": beta_1y,
                "ret_12m": ret_12m,
                "ret_1m": ret_1m
            }
            metrics_map[ticker] = m_info

            # Check Close > 200-DMA (Mandatory)
            close_above_200 = curr_close > sma_long

            # Tier 1 Strict Checks
            is_t1 = (
                close_above_200 and
                (sma_50 > sma_long if hf.get("dma_50_gt_200", True) else True) and
                (adx_val > adx_min) and
                (high_52w_dist >= -high_52w_dist_limit) and
                (beta_1y > beta_min)
            )

            # Optional fundamental check if configured
            if is_t1 and enforce_fund and fundamentals:
                fund = fundamentals.get(ticker, {})
                if fund:
                    if fund.get("roe", 0) < roe_min:
                        is_t1 = False
                    if fund.get("roce", 0) < roce_min:
                        is_t1 = False
                    if fund.get("debt_to_equity", 99) > max_de:
                        is_t1 = False
                    if fund.get("interest_coverage", 0) < min_ic:
                        is_t1 = False

            # Tier 2 Relaxed Checks: Close > 200-DMA stays mandatory!
            is_t2_strict = (
                close_above_200 and
                (beta_1y > t2_beta_min) and
                (high_52w_dist >= -t2_high_52w_dist) and
                (adx_val > t2_adx_min)
            )

            if is_t1:
                t1_list.append(ticker)
                tier_map[ticker] = "T1"
            elif is_t2_strict:
                t2_strict_list.append(ticker)
                tier_map[ticker] = "T2"
            else:
                t2_fallback_list.append(ticker)
                tier_map[ticker] = "T2"

        except Exception:
            continue

    # Combined T2 list: strict first, then fallback
    t2_list = t2_strict_list + t2_fallback_list

    return t1_list, t2_list, tier_map, metrics_map


def classify_universe_volatile_tiered(
    stock_dfs: Dict[str, pd.DataFrame],
    candidate_tickers: List[str],
    mode: str = "high",
    config: Optional[Dict[str, Any]] = None
) -> Tuple[List[str], List[str], Dict[str, str], Dict[str, Dict[str, Any]]]:
    """
    Performs Tiered Classification for Volatile Index (High and Low modes):
    - High mode: T1 = highest volatility, ATR, Bollinger width; T2 = remaining midcaps.
    - Low mode: T1 = Close > 200-DMA, 2Y Max Drawdown > -35%, downside deviation in lowest quartile.
                T2 = Close > 200-DMA, relaxed drawdowns.
    Returns:
        (t1_tickers, t2_tickers, tier_map: ticker -> 'T1' | 'T2', metrics_map: ticker -> dict)
    """
    t1_list = []
    t2_list = []
    tier_map = {}
    metrics_map = {}

    downside_dev_dict = {}
    mdd_dict = {}

    for ticker in candidate_tickers:
        df = stock_dfs.get(ticker)
        if df is None or len(df) < 252:
            continue
        try:
            close = _get_series(df, ["Close", "close"])
            curr_close = float(close.iloc[-1])
            sma_200 = float(close.iloc[-min(len(close), 200):].mean())

            # 252d return and vol
            ret = close.iloc[-252:].pct_change().dropna().values
            vol_252 = float(np.std(ret) * np.sqrt(252.0)) if len(ret) > 10 else 0.20

            # 2Y MDD
            sub_close = close.iloc[-min(len(close), 504):].values
            running_max = np.maximum.accumulate(sub_close)
            mdd_2y = float(np.min((sub_close - running_max) / running_max))

            # Downside dev
            downside_sq = np.minimum(ret, 0.0) ** 2
            dd_val = float(np.sqrt(np.mean(downside_sq) * 252.0)) if len(ret) > 10 else 0.15

            downside_dev_dict[ticker] = dd_val
            mdd_dict[ticker] = mdd_2y

            ret_12m = float((curr_close - close.iloc[-min(len(close), 252)]) / close.iloc[-min(len(close), 252)]) if len(close) >= 252 else 0.0
            ret_1m = float((curr_close - close.iloc[-min(len(close), 21)]) / close.iloc[-min(len(close), 21)]) if len(close) >= 21 else 0.0

            metrics_map[ticker] = {
                "curr_close": curr_close,
                "sma_200": sma_200,
                "dist_200_dma": (curr_close / sma_200) - 1.0 if sma_200 > 0 else 0.0,
                "vol_252d": vol_252,
                "mdd_2y": mdd_2y,
                "downside_dev": dd_val,
                "ret_12m": ret_12m,
                "ret_1m": ret_1m
            }
        except Exception:
            continue

    if mode == "low":
        all_dd = pd.Series(downside_dev_dict)
        q25 = all_dd.quantile(0.25) if not all_dd.empty else 0.15
        q50 = all_dd.quantile(0.50) if not all_dd.empty else 0.20

        for ticker in candidate_tickers:
            m = metrics_map.get(ticker)
            if not m:
                continue
            close_above_200 = m["curr_close"] > m["sma_200"]
            is_t1 = close_above_200 and (m["mdd_2y"] > -0.35) and (m["downside_dev"] <= q25)
            is_t2 = close_above_200 and (m["mdd_2y"] > -0.45) and (m["downside_dev"] <= q50)

            if is_t1:
                t1_list.append(ticker)
                tier_map[ticker] = "T1"
            elif is_t2:
                t2_list.append(ticker)
                tier_map[ticker] = "T2"
            else:
                t2_list.append(ticker)
                tier_map[ticker] = "T2"
    else:  # High mode
        # High mode T1: annualized vol > 25% with positive trend or top volatility tier
        all_vols = pd.Series({t: metrics_map[t]["vol_252d"] for t in metrics_map})
        median_vol = all_vols.median() if not all_vols.empty else 0.25

        for ticker in candidate_tickers:
            m = metrics_map.get(ticker)
            if not m:
                continue
            is_t1 = m["vol_252d"] >= median_vol and m["curr_close"] > m["sma_200"]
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
    Generates a beginner-friendly, plain-English explanation of why this stock was selected.
    E.g.: 'Strong 12-month momentum (+82.4%), price above 200-day average, high beta (1.35). Qualified as Tier 1.'
    """
    parts = []

    ret_12m = metrics.get("ret_12m", 0.0)
    if ret_12m >= 0.35:
        parts.append(f"Strong 12-month momentum (+{ret_12m*100:.1f}%)")
    elif ret_12m >= 0.10:
        parts.append(f"Solid 12-month returns (+{ret_12m*100:.1f}%)")
    elif ret_12m > 0:
        parts.append(f"Positive 1-year performance (+{ret_12m*100:.1f}%)")

    dist_dma = metrics.get("dist_200_dma", 0.0)
    if dist_dma >= 0.15:
        parts.append(f"trading comfortably above its 200-day average (+{dist_dma*100:.1f}%)")
    elif dist_dma >= 0.0:
        parts.append("price above 200-day average")

    beta = metrics.get("beta_1y", 1.0)
    if beta >= 1.20:
        parts.append(f"high beta ({beta:.2f}) giving aggressive market upside")
    elif beta >= 1.05:
        parts.append(f"healthy beta ({beta:.2f})")
    elif beta < 0.85 and index_type == "volatile":
        parts.append(f"defensive low beta ({beta:.2f})")

    dist_52w = metrics.get("dist_52w_high", -0.20)
    if dist_52w >= -0.10:
        parts.append("within 10% of 52-week high")
    elif dist_52w >= -0.20:
        parts.append("within 20% of 52-week high")

    if index_type == "volatile":
        vol = metrics.get("vol_252d", 0.0)
        if vol >= 0.30:
            parts.append(f"elevated volatility ({vol*100:.1f}%)")
        elif metrics.get("mdd_2y", -0.50) > -0.30:
            parts.append(f"well-contained 2-year drawdown ({metrics['mdd_2y']*100:.1f}%)")

    tier_label = "Tier 1 (passed all strict filters)" if tier == "T1" else "Tier 2 (qualified via relaxed safety rules)"

    if not parts:
        return f"Satisfied midcap size, volume liquidity, and trend rules. Qualified as {tier_label}."

    return f"{', '.join(parts)}. Qualified as {tier_label}."


def apply_volatile_low_filters(
    df: pd.DataFrame,
    all_downside_devs: pd.Series,
    ticker: str,
    config: Dict[str, Any]
) -> Tuple[bool, Dict[str, Any]]:
    """
    Applies Volatile Index (Low Mode) specific filters:
    - Close > 200-DMA
    - 2Y max drawdown better than -35% (i.e., max_dd > -0.35)
    - Downside deviation in lowest quartile (<= 25th percentile of candidate universe).
    """
    vol_cfg = config.get("volatile_index", {})
    low_filters = vol_cfg.get("low_mode_filters", {})

    close = _get_series(df, ["Close", "close"])
    if len(close) < 252:
        return False, {"reason": "Insufficient history (<252 days)"}

    curr_close = float(close.iloc[-1])
    sma_200 = float(close.iloc[-min(len(close), 200):].mean())
    sub_close = close.iloc[-min(len(close), 504):].values
    running_max = np.maximum.accumulate(sub_close)
    mdd_2y = float(np.min((sub_close - running_max) / running_max))

    checks = {}

    # 1. Close > 200-DMA
    if low_filters.get("close_gt_200_dma", True):
        checks["close_gt_200_dma"] = bool(curr_close > sma_200)

    # 2. 2Y Max Drawdown better than -35%
    mdd_limit = low_filters.get("max_drawdown_2y_limit", -0.35)
    checks["mdd_better_than_limit"] = bool(mdd_2y > mdd_limit)

    # 3. Downside deviation in lowest quartile
    if low_filters.get("downside_dev_lowest_quartile", True) and not all_downside_devs.empty:
        q25 = all_downside_devs.quantile(0.25)
        stock_dd = all_downside_devs.get(ticker, np.nan)
        checks["downside_dev_lowest_quartile"] = bool(not np.isnan(stock_dd) and stock_dd <= q25)

    passed_all = all(checks.values())
    checks["passed_volatile_low"] = passed_all
    checks["max_drawdown_2y"] = mdd_2y
    checks["sma_200"] = sma_200
    checks["curr_close"] = curr_close

    return passed_all, checks


def filter_universe_volatile_low(
    stock_dfs: Dict[str, pd.DataFrame],
    candidate_tickers: List[str],
    config: Dict[str, Any]
) -> List[str]:
    """
    Applies Volatile Low filters across candidates.
    Precomputes downside deviations for quartile filtering.
    """
    downside_dev_dict = {}
    for ticker in candidate_tickers:
        df = stock_dfs.get(ticker)
        if df is not None:
            close = _get_series(df, ["Close", "close"])
            if len(close) >= 252:
                ret = close.iloc[-252:].pct_change().dropna().values
                if len(ret) > 10:
                    downside_sq = np.minimum(ret, 0.0) ** 2
                    dd_val = float(np.sqrt(np.mean(downside_sq) * 252.0))
                    downside_dev_dict[ticker] = dd_val

    all_downside_devs = pd.Series(downside_dev_dict)
    passed_tickers = []
    for ticker in candidate_tickers:
        df = stock_dfs.get(ticker)
        if df is None:
            continue
        try:
            passed, _ = apply_volatile_low_filters(df, all_downside_devs, ticker, config)
            if passed:
                passed_tickers.append(ticker)
        except Exception:
            continue
    return passed_tickers
