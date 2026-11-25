"""
Multi-Factor Cross-Sectional Scoring Engine for Equiforge.
Computes winsorized z-scores and composite multi-factor scores for:
1. Aggressive Growth & Momentum (Momentum, Growth, Quality, Technical Trend, Beta/Volatility, Value).
2. Volatile High (Volatility, Beta, Growth, Quality, Momentum).
3. Volatile Low (Low-Volatility, Quality, Value, Safety, Trend).
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd

from src.indicators import (
    calculate_roc_12_1,
    calculate_roc,
    calculate_adx,
    calculate_atr,
    calculate_rolling_volatility,
    calculate_bollinger_width,
    calculate_beta,
    calculate_gap_frequency,
    winsorized_zscore
)


def _get_series(df: pd.DataFrame, names: List[str]) -> pd.Series:
    """Helper to retrieve series case-insensitively."""
    for n in names:
        if n in df.columns:
            return df[n]
    col_map = {c.lower(): c for c in df.columns}
    for n in names:
        if n.lower() in col_map:
            return df[col_map[n.lower()]]
    raise KeyError(f"None of {names} found in columns: {list(df.columns)}")


def compute_comprehensive_factor_metrics(
    stock_dfs: Dict[str, pd.DataFrame],
    bench_close: pd.Series,
    candidate_tickers: List[str],
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    roc_horizon_months: int = 12
) -> pd.DataFrame:
    """
    Computes all raw technical and fundamental factor metrics for candidate stocks:
    - Momentum: 12-1M ROC, 6M RS vs Benchmark
    - Growth: 3Y Sales CAGR, 3Y EPS CAGR, Quarterly YoY profit growth
    - Quality: ROE, ROCE, Debt/Equity, Interest Coverage, CFO/PAT
    - Technical Trend: ADX(14), Proximity to 52W High
    - Beta/Vol: 1Y Beta, 252d Volatility, ATR(14)/Price, Bollinger Width, Gap Freq
    - Value: P/E, P/B, EV/EBITDA, PEG, Dividend Yield
    - Safety: Piotroski Score, Promoter Pledge %, FCF Positive
    """
    records = []

    # Benchmark 6M return (126 trading days)
    if len(bench_close) >= 126 and bench_close.iloc[-126] > 0:
        bench_ret_6m = float((bench_close.iloc[-1] - bench_close.iloc[-126]) / bench_close.iloc[-126])
    else:
        bench_ret_6m = 0.0

    for ticker in candidate_tickers:
        df = stock_dfs.get(ticker)
        if df is None or len(df) < 252:
            continue

        try:
            close = _get_series(df, ["Close", "close"])
            high = _get_series(df, ["High", "high"])
            low = _get_series(df, ["Low", "low"])
            open_p = _get_series(df, ["Open", "open"])
        except KeyError:
            continue

        curr_price = float(close.iloc[-1])
        if curr_price <= 0:
            continue

        # 1. Momentum: ROC 12-1M or 6M
        if roc_horizon_months == 6:
            roc_val = float(calculate_roc(close, 126).iloc[-1])
        else:
            roc_val = float(calculate_roc_12_1(close).iloc[-1])
        if np.isnan(roc_val):
            roc_val = 0.0

        # 6M Relative Strength
        stock_ret_6m = float((curr_price - close.iloc[-min(len(close), 126)]) / close.iloc[-min(len(close), 126)]) if len(close) >= 126 else 0.0
        rs_6m = stock_ret_6m - bench_ret_6m

        # 2. Technical Trend: ADX(14) & 52W High Distance
        tail_w = min(len(close), 80)
        adx_series = calculate_adx(high.iloc[-tail_w:], low.iloc[-tail_w:], close.iloc[-tail_w:], 14)
        adx_val = float(adx_series.iloc[-1]) if not adx_series.empty and not np.isnan(adx_series.iloc[-1]) else 20.0

        max_52w = float(close.iloc[-min(len(close), 252):].max())
        high_52w_dist = float((curr_price / max_52w) - 1.0) if max_52w > 0 else 0.0

        # 3. Beta & Volatility
        b_tail = min(len(close), 252)
        s_ret = close.iloc[-b_tail:].pct_change().dropna()
        b_ret = bench_close.loc[s_ret.index].pct_change().dropna()
        df_ab = pd.DataFrame({"s": s_ret, "b": b_ret}).dropna()
        if len(df_ab) >= 30 and df_ab["b"].var() > 1e-12:
            beta_1y = float(df_ab["s"].cov(df_ab["b"]) / df_ab["b"].var())
        else:
            beta_1y = 1.0

        vol_252d = float(s_ret.std() * np.sqrt(252.0)) if len(s_ret) > 20 else 0.25

        atr_series = calculate_atr(high.iloc[-40:], low.iloc[-40:], close.iloc[-40:], 14)
        atr_val = float(atr_series.iloc[-1]) if not atr_series.empty and not np.isnan(atr_series.iloc[-1]) else (curr_price * 0.02)
        atr_pct = (atr_val / curr_price) if curr_price > 0 else 0.02

        sub_20 = close.iloc[-20:]
        bbw = float((4.0 * sub_20.std()) / sub_20.mean()) if sub_20.mean() > 0 else 0.10

        o_sub = open_p.iloc[-min(len(open_p), 252):].values
        c_prev = close.iloc[-min(len(close), 253):-1].values
        if len(o_sub) == len(c_prev) and len(o_sub) > 0:
            gap_freq = float(np.mean(np.abs(o_sub / c_prev - 1.0) > 0.025))
        else:
            gap_freq = 0.05

        # 4. Fundamentals
        fund = (fundamentals or {}).get(ticker, {})
        roe = float(fund.get("roe", 15.0))
        roce = float(fund.get("roce", 16.0))
        debt_to_equity = float(fund.get("debt_to_equity", 0.5))
        interest_coverage = float(fund.get("interest_coverage", 6.0))
        cfo_to_pat = float(fund.get("cfo_to_pat", 0.9))

        sales_cagr_3y = float(fund.get("sales_cagr_3y", 12.0))
        eps_cagr_3y = float(fund.get("eps_cagr_3y", 14.0))
        profit_growth = float(fund.get("quarterly_yoy_profit_growth", 15.0))

        pe = float(fund.get("pe", 25.0))
        pb = float(fund.get("pb", 4.0))
        ev_to_ebitda = float(fund.get("ev_to_ebitda", 15.0))
        peg_ratio = float(fund.get("peg_ratio", 1.5))
        dividend_yield = float(fund.get("dividend_yield", 1.2))

        piotroski_score = int(fund.get("piotroski_score", 7))
        promoter_pledge_pct = float(fund.get("promoter_pledge_pct", 5.0))
        fcf_positive = 1.0 if fund.get("fcf_positive", True) else 0.0

        records.append({
            "ticker": ticker,
            # Momentum
            "roc_12_1": roc_val,
            "rs_benchmark_6m": rs_6m,
            # Growth
            "sales_cagr_3y": sales_cagr_3y,
            "eps_cagr_3y": eps_cagr_3y,
            "profit_growth": profit_growth,
            # Quality
            "roe": roe,
            "roce": roce,
            "debt_to_equity": debt_to_equity,
            "interest_coverage": interest_coverage,
            "cfo_to_pat": cfo_to_pat,
            # Technical Trend
            "adx_14": adx_val,
            "high_52w_dist": high_52w_dist,
            # Beta & Volatility
            "beta_1y": beta_1y,
            "volatility_252d": vol_252d,
            "atr_pct_14": atr_pct,
            "bollinger_width": bbw,
            "gap_frequency": gap_freq,
            # Value
            "pe": pe,
            "pb": pb,
            "ev_to_ebitda": ev_to_ebitda,
            "peg_ratio": peg_ratio,
            "dividend_yield": dividend_yield,
            # Safety
            "piotroski_score": piotroski_score,
            "promoter_pledge_pct": promoter_pledge_pct,
            "fcf_positive": fcf_positive
        })

    return pd.DataFrame(records)


def compute_aggressive_scores(
    stock_dfs: Optional[Dict[str, pd.DataFrame]] = None,
    bench_close: Optional[pd.Series] = None,
    candidate_tickers: Optional[List[str]] = None,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    raw_df: Optional[pd.DataFrame] = None,
    weights_config: Optional[Dict[str, float]] = None,
    roc_horizon_months: int = 12
) -> pd.DataFrame:
    """
    Computes composite winsorized multi-factor score for Aggressive Index.
    Factor Weights Default:
      - Momentum: 30%
      - Growth: 25%
      - Quality: 15%
      - Technical Trend: 15%
      - Beta / Volatility: 10%
      - Value: 5%
    """
    if raw_df is None:
        if stock_dfs is None or bench_close is None or candidate_tickers is None:
            return pd.DataFrame()
        raw_df = compute_comprehensive_factor_metrics(
            stock_dfs=stock_dfs,
            bench_close=bench_close,
            candidate_tickers=candidate_tickers,
            fundamentals=fundamentals,
            roc_horizon_months=roc_horizon_months
        )

    if raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()

    # Calculate winsorized z-scores for each sub-metric
    z_roc = winsorized_zscore(df["roc_12_1"])
    z_rs = winsorized_zscore(df["rs_benchmark_6m"])
    df["factor_momentum"] = 0.60 * z_roc + 0.40 * z_rs

    z_sales = winsorized_zscore(df["sales_cagr_3y"])
    z_eps = winsorized_zscore(df["eps_cagr_3y"])
    z_profit = winsorized_zscore(df["profit_growth"])
    df["factor_growth"] = (z_sales + z_eps + z_profit) / 3.0

    z_roe = winsorized_zscore(df["roe"])
    z_roce = winsorized_zscore(df["roce"])
    z_de = winsorized_zscore(df["debt_to_equity"])
    z_ic = winsorized_zscore(df["interest_coverage"])
    z_cfo = winsorized_zscore(df["cfo_to_pat"])
    df["factor_quality"] = (z_roe + z_roce - z_de + z_ic + z_cfo) / 5.0

    z_adx = winsorized_zscore(df["adx_14"])
    z_52w = winsorized_zscore(df["high_52w_dist"])
    df["factor_technical_trend"] = 0.50 * z_adx + 0.50 * z_52w

    z_beta = winsorized_zscore(df["beta_1y"])
    z_vol = winsorized_zscore(df["volatility_252d"])
    z_atr = winsorized_zscore(df["atr_pct_14"])
    df["factor_beta_volatility"] = (z_beta + z_vol + z_atr) / 3.0

    z_pe = winsorized_zscore(df["pe"])
    z_pb = winsorized_zscore(df["pb"])
    z_ev = winsorized_zscore(df["ev_to_ebitda"])
    z_peg = winsorized_zscore(df["peg_ratio"])
    z_div = winsorized_zscore(df["dividend_yield"])
    df["factor_value"] = (-z_pe - z_pb - z_ev - z_peg + z_div) / 5.0

    weights = weights_config or {
        "momentum": 0.30,
        "growth": 0.25,
        "quality": 0.15,
        "technical_trend": 0.15,
        "beta_volatility": 0.10,
        "value": 0.05
    }

    # Normalize weights
    total_w = sum(weights.values()) if sum(weights.values()) > 0 else 1.0
    w_m = weights.get("momentum", 0.30) / total_w
    w_g = weights.get("growth", 0.25) / total_w
    w_q = weights.get("quality", 0.15) / total_w
    w_t = weights.get("technical_trend", 0.15) / total_w
    w_bv = weights.get("beta_volatility", 0.10) / total_w
    w_v = weights.get("value", 0.05) / total_w

    df["composite_zscore"] = (
        w_m * df["factor_momentum"] +
        w_g * df["factor_growth"] +
        w_q * df["factor_quality"] +
        w_t * df["factor_technical_trend"] +
        w_bv * df["factor_beta_volatility"] +
        w_v * df["factor_value"]
    )

    n_stocks = len(df)
    if n_stocks > 1:
        df["composite_score"] = df["composite_zscore"].rank(pct=True) * 100.0
    else:
        df["composite_score"] = 50.0

    df = df.sort_values(by="composite_score", ascending=False).reset_index(drop=True)
    df["rank"] = df.index + 1
    return df


def compute_volatile_scores(
    stock_dfs: Optional[Dict[str, pd.DataFrame]] = None,
    bench_close: Optional[pd.Series] = None,
    candidate_tickers: Optional[List[str]] = None,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    raw_df: Optional[pd.DataFrame] = None,
    mode: str = "high",
    weights_config: Optional[Dict[str, float]] = None
) -> pd.DataFrame:
    """
    Computes composite winsorized z-scores for Volatile Index.
    In High mode:
      - Volatility: 40%
      - Beta: 15%
      - Growth: 15%
      - Quality: 15%
      - Momentum: 15%
    In Low mode:
      - Low-volatility: 35%
      - Quality: 25%
      - Value: 15%
      - Safety: 15%
      - Trend: 10%
    """
    if raw_df is None:
        if stock_dfs is None or bench_close is None or candidate_tickers is None:
            return pd.DataFrame()
        raw_df = compute_comprehensive_factor_metrics(
            stock_dfs=stock_dfs,
            bench_close=bench_close,
            candidate_tickers=candidate_tickers,
            fundamentals=fundamentals
        )

    if raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()

    # Z-scores
    z_vol = winsorized_zscore(df["volatility_252d"])
    z_atr = winsorized_zscore(df["atr_pct_14"])
    z_bbw = winsorized_zscore(df["bollinger_width"])
    factor_vol = (z_vol + z_atr + z_bbw) / 3.0

    z_beta = winsorized_zscore(df["beta_1y"])
    factor_beta = z_beta

    z_sales = winsorized_zscore(df["sales_cagr_3y"])
    z_eps = winsorized_zscore(df["eps_cagr_3y"])
    factor_growth = (z_sales + z_eps) / 2.0

    z_roe = winsorized_zscore(df["roe"])
    z_roce = winsorized_zscore(df["roce"])
    z_de = winsorized_zscore(df["debt_to_equity"])
    factor_quality = (z_roe + z_roce - z_de) / 3.0

    z_roc = winsorized_zscore(df["roc_12_1"])
    factor_momentum = z_roc

    z_pe = winsorized_zscore(df["pe"])
    z_pb = winsorized_zscore(df["pb"])
    z_div = winsorized_zscore(df["dividend_yield"])
    factor_value = (-z_pe - z_pb + z_div) / 3.0

    z_piot = winsorized_zscore(df["piotroski_score"])
    z_pledge = winsorized_zscore(df["promoter_pledge_pct"])
    factor_safety = (z_piot - z_pledge) / 2.0

    z_adx = winsorized_zscore(df["adx_14"])
    factor_trend = z_adx

    if mode.lower() == "high":
        weights = weights_config or {
            "volatility": 0.40,
            "beta": 0.15,
            "growth": 0.15,
            "quality": 0.15,
            "momentum": 0.15
        }
        total_w = sum(weights.values()) if sum(weights.values()) > 0 else 1.0
        w_vol = weights.get("volatility", 0.40) / total_w
        w_beta = weights.get("beta", 0.15) / total_w
        w_growth = weights.get("growth", 0.15) / total_w
        w_quality = weights.get("quality", 0.15) / total_w
        w_mom = weights.get("momentum", 0.15) / total_w

        df["composite_zscore"] = (
            w_vol * factor_vol +
            w_beta * factor_beta +
            w_growth * factor_growth +
            w_quality * factor_quality +
            w_mom * factor_momentum
        )
    else:  # Low mode
        weights = weights_config or {
            "low_volatility": 0.35,
            "quality": 0.25,
            "value": 0.15,
            "safety": 0.15,
            "trend": 0.10
        }
        total_w = sum(weights.values()) if sum(weights.values()) > 0 else 1.0
        w_lvol = weights.get("low_volatility", 0.35) / total_w
        w_qual = weights.get("quality", 0.25) / total_w
        w_val = weights.get("value", 0.15) / total_w
        w_safe = weights.get("safety", 0.15) / total_w
        w_trnd = weights.get("trend", 0.10) / total_w

        # In Low Mode, lower volatility receives higher score (-factor_vol, -factor_beta)
        df["composite_zscore"] = (
            w_lvol * (-factor_vol) +
            w_qual * factor_quality +
            w_val * factor_value +
            w_safe * factor_safety +
            w_trnd * factor_trend
        )

    n_stocks = len(df)
    if n_stocks > 1:
        df["composite_score"] = df["composite_zscore"].rank(pct=True) * 100.0
    else:
        df["composite_score"] = 50.0

    df = df.sort_values(by="composite_score", ascending=False).reset_index(drop=True)
    df["rank"] = df.index + 1
    return df
