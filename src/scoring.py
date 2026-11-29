"""
Quantitative Multi-Factor Scoring Engine.
Implements:
1. Indicators grouped into standardized academic factors:
   - Momentum: 12-1M return (Jegadeesh & Titman 1993), 6M relative strength vs benchmark
   - Trend: Price / 200-DMA ratio
   - Risk: 1Y Beta, 252d Volatility, Downside Deviation, 2Y Max Drawdown, ATR(14)/Price
   - Quality: ROE, ROCE, Debt/Equity, Interest Coverage, Operating Margin Stability (Asness et al.)
   - Growth: 3Y Sales CAGR, 3Y EPS CAGR, Latest Quarterly YoY Profit Growth
   - Value: P/E vs Sector Median, P/B, EV/EBITDA, PEG (Fama & French)
   - Cash Flow: CFO/PAT, Free Cash Flow Positive
   - Safety: Promoter Pledge %, Piotroski F-Score (Piotroski 2000)
2. Average z-score per factor, winsorized at +/-3 sd, sign-flipped where lower is better.
3. Configurable sector-neutral z-scoring option.
4. Validation that factor weights sum to 100.
5. Ablation testing variants (Fundamentals only, Technicals/Risk only, Combined).
"""

from typing import Dict, Any, Optional, List
import numpy as np
import pandas as pd

from src.indicators import (
    calculate_sma,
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


def validate_factor_weights(weights: Dict[str, float], tolerance: float = 0.01) -> bool:
    """
    Validates that factor weights sum to 100% (or 1.0 depending on scale).
    Raises ValueError if weights do not sum to 100 (or 1.0).
    """
    total = sum(weights.values())
    if abs(total - 100.0) <= tolerance:
        return True
    if abs(total - 1.0) <= (tolerance / 100.0):
        return True
    raise ValueError(f"Factor weights must sum to 100! Current sum is {total:.2f}")


def compute_comprehensive_factor_metrics(
    stock_dfs: Dict[str, pd.DataFrame],
    bench_close: pd.Series,
    candidate_tickers: List[str],
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    roc_horizon_months: int = 12
) -> pd.DataFrame:
    """
    Computes all raw technical, risk, and fundamental factor metrics for candidate stocks:
    - Momentum: 12-1M return, 6M RS vs Benchmark
    - Trend: Price / 200-DMA ratio
    - Risk: 1Y Beta, 252d Volatility, Downside Deviation, 2Y Max Drawdown, ATR(14)/Price
    - Quality: ROE, ROCE, Debt/Equity, Interest Coverage, Operating Margin Stability
    - Growth: 3Y Sales CAGR, 3Y EPS CAGR, Quarterly YoY Profit Growth
    - Value: P/E, P/B, EV/EBITDA, PEG
    - Cash Flow: CFO/PAT, Free Cash Flow Positive
    - Safety: Promoter Pledge %, Piotroski F-Score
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
        except KeyError:
            continue

        curr_price = float(close.iloc[-1])
        if curr_price <= 0:
            continue

        # 1. Momentum: 12-1M ROC or 6M ROC
        if roc_horizon_months == 6:
            roc_val = float(calculate_roc(close, 126).iloc[-1])
        else:
            roc_val = float(calculate_roc_12_1(close).iloc[-1])
        if np.isnan(roc_val):
            roc_val = 0.0

        # 6M Relative Strength vs Benchmark
        stock_ret_6m = float((curr_price - close.iloc[-min(len(close), 126)]) / close.iloc[-min(len(close), 126)]) if len(close) >= 126 else 0.0
        rs_6m = stock_ret_6m - bench_ret_6m

        # 2. Trend: Price / 200-DMA ratio
        sma_200 = float(close.iloc[-min(len(close), 200):].mean())
        price_to_200_dma = (curr_price / sma_200) if sma_200 > 0 else 1.0

        # 3. Risk & Volatility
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

        vol_252d = float(s_ret.std() * np.sqrt(252.0)) if len(s_ret) > 20 else 0.25

        # Downside deviation (annualized)
        neg_ret = s_ret[s_ret < 0.0]
        downside_dev = float(np.sqrt(np.mean(neg_ret ** 2) * 252.0)) if len(neg_ret) > 5 else (vol_252d * 0.70)

        # 2Y Max Drawdown (504 days)
        sub_close = close.iloc[-min(len(close), 504):].values
        running_max = np.maximum.accumulate(sub_close)
        drawdowns = (sub_close - running_max) / np.where(running_max == 0, np.nan, running_max)
        mdd_2y = float(np.min(drawdowns)) if len(drawdowns) > 0 else 0.0

        # ATR(14) / Price
        atr_series = calculate_atr(high.iloc[-40:], low.iloc[-40:], close.iloc[-40:], 14)
        atr_val = float(atr_series.iloc[-1]) if not atr_series.empty and not np.isnan(atr_series.iloc[-1]) else (curr_price * 0.02)
        atr_pct = (atr_val / curr_price) if curr_price > 0 else 0.02

        # 52-Week High Distance
        max_52w = float(close.iloc[-min(len(close), 252):].max())
        high_52w_dist = float((curr_price / max_52w) - 1.0) if max_52w > 0 else 0.0

        # 4. Fundamentals (with 45-day lag applied from loader; np.nan if missing)
        fund = (fundamentals or {}).get(ticker, {})
        sector = fund.get("sector", "Diversified")

        def _get_val(k, default=np.nan):
            v = fund.get(k)
            if v is None or pd.isna(v):
                return default
            try:
                return float(v)
            except (ValueError, TypeError):
                return default

        roe = _get_val("roe")
        roce = _get_val("roce")
        debt_to_equity = _get_val("debt_to_equity")
        interest_coverage = _get_val("interest_coverage")
        op_margin_stability = _get_val("op_margin_stability")

        sales_cagr_3y = _get_val("sales_cagr_3y")
        eps_cagr_3y = _get_val("eps_cagr_3y")
        profit_growth = _get_val("quarterly_yoy_profit_growth", _get_val("profit_growth"))

        pe = _get_val("pe")
        pb = _get_val("pb")
        ev_to_ebitda = _get_val("ev_to_ebitda")
        peg_ratio = _get_val("peg_ratio")

        cfo_to_pat = _get_val("cfo_to_pat")
        fcf_pos = fund.get("fcf_positive")
        fcf_positive = np.nan if fcf_pos is None else (1.0 if fcf_pos else 0.0)

        promoter_pledge_pct = _get_val("promoter_pledge_pct")
        piot = fund.get("piotroski_score", fund.get("piotroski_f_score"))
        piotroski_score = np.nan if piot is None or pd.isna(piot) else float(piot)

        records.append({
            "ticker": ticker,
            "sector": sector,
            # Momentum
            "roc_12_1": roc_val,
            "rs_benchmark_6m": rs_6m,
            # Trend
            "price_to_200_dma": price_to_200_dma,
            # Risk
            "beta_1y": beta_1y,
            "volatility_252d": vol_252d,
            "downside_deviation": downside_dev,
            "max_drawdown_2y": mdd_2y,
            "atr_pct_14": atr_pct,
            "high_52w_dist": high_52w_dist,
            # Quality
            "roe": roe,
            "roce": roce,
            "debt_to_equity": debt_to_equity,
            "interest_coverage": interest_coverage,
            "op_margin_stability": op_margin_stability,
            # Growth
            "sales_cagr_3y": sales_cagr_3y,
            "eps_cagr_3y": eps_cagr_3y,
            "profit_growth": profit_growth,
            # Value
            "pe": pe,
            "pb": pb,
            "ev_to_ebitda": ev_to_ebitda,
            "peg_ratio": peg_ratio,
            # Cash Flow
            "cfo_to_pat": cfo_to_pat,
            "fcf_positive": fcf_positive,
            # Safety
            "promoter_pledge_pct": promoter_pledge_pct,
            "piotroski_score": piotroski_score
        })

    return pd.DataFrame(records)


def _compute_standard_factor_zscores(
    raw_df: pd.DataFrame,
    sector_neutral: bool = False
) -> pd.DataFrame:
    """
    Standardizes each grouped academic factor from raw metrics:
    - Momentum: average z(12-1M ROC, 6M RS)
    - Trend: z(price / 200-DMA ratio)
    - Risk/Beta: average z(1Y Beta, 252d Volatility, ATR/Price)
    - Low-Volatility: average z(-Volatility, -Downside Dev, Max Drawdown)
    - Quality: average z(ROE, ROCE, -D/E, Interest Coverage, Op Margin Stability)
    - Growth: average z(3Y Sales CAGR, 3Y EPS CAGR, Profit Growth)
    - Value: average z(-P/E, -P/B, -EV/EBITDA, -PEG)
    - Cash Flow: average z(CFO/PAT, FCF Positive)
    - Safety: average z(-Promoter Pledge %, Piotroski F-Score)
    """
    df = raw_df.copy()
    groups = df["sector"] if sector_neutral and "sector" in df.columns else None

    # Momentum (+)
    z_roc = winsorized_zscore(df["roc_12_1"], groups=groups)
    z_rs = winsorized_zscore(df["rs_benchmark_6m"], groups=groups)
    df["factor_momentum"] = (z_roc + z_rs) / 2.0

    # Trend (+)
    df["factor_trend"] = winsorized_zscore(df["price_to_200_dma"], groups=groups)

    # Risk / Beta (Aggressive: high beta/vol positive; Low-vol: negative)
    z_beta = winsorized_zscore(df["beta_1y"], groups=groups)
    z_vol = winsorized_zscore(df["volatility_252d"], groups=groups)
    z_atr = winsorized_zscore(df["atr_pct_14"], groups=groups)
    df["factor_risk_beta"] = (z_beta + z_vol + z_atr) / 3.0

    z_downside = winsorized_zscore(df["downside_deviation"], groups=groups)
    z_mdd = winsorized_zscore(df["max_drawdown_2y"], groups=groups) # mdd is negative, higher is better
    df["factor_low_volatility"] = (-z_vol - z_downside + z_mdd) / 3.0

    # Quality (+)
    z_roe = winsorized_zscore(df["roe"], groups=groups)
    z_roce = winsorized_zscore(df["roce"], groups=groups)
    z_de = winsorized_zscore(df["debt_to_equity"], groups=groups)
    z_ic = winsorized_zscore(df["interest_coverage"], groups=groups)
    z_stab = winsorized_zscore(df["op_margin_stability"], groups=groups)
    df["factor_quality"] = (z_roe + z_roce - z_de + z_ic + z_stab) / 5.0

    # Growth (+)
    z_sales = winsorized_zscore(df["sales_cagr_3y"], groups=groups)
    z_eps = winsorized_zscore(df["eps_cagr_3y"], groups=groups)
    z_profit = winsorized_zscore(df["profit_growth"], groups=groups)
    df["factor_growth"] = (z_sales + z_eps + z_profit) / 3.0

    # Value (sign-flipped: lower is better)
    z_pe = winsorized_zscore(df["pe"], groups=groups)
    z_pb = winsorized_zscore(df["pb"], groups=groups)
    z_ev = winsorized_zscore(df["ev_to_ebitda"], groups=groups)
    z_peg = winsorized_zscore(df["peg_ratio"], groups=groups)
    df["factor_value"] = (-z_pe - z_pb - z_ev - z_peg) / 4.0

    # Cash Flow (+)
    z_cfo = winsorized_zscore(df["cfo_to_pat"], groups=groups)
    z_fcf = winsorized_zscore(df["fcf_positive"], groups=groups)
    df["factor_cash_flow"] = (z_cfo + z_fcf) / 2.0

    # Safety (+)
    z_pledge = winsorized_zscore(df["promoter_pledge_pct"], groups=groups)
    z_piotroski = winsorized_zscore(df["piotroski_score"], groups=groups)
    df["factor_safety"] = (-z_pledge + z_piotroski) / 2.0

    return df


def compute_aggressive_scores(
    stock_dfs: Optional[Dict[str, pd.DataFrame]] = None,
    bench_close: Optional[pd.Series] = None,
    candidate_tickers: Optional[List[str]] = None,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    raw_df: Optional[pd.DataFrame] = None,
    weights_config: Optional[Dict[str, float]] = None,
    roc_horizon_months: int = 12,
    sector_neutral: bool = False
) -> pd.DataFrame:
    """
    Computes composite winsorized multi-factor score for Aggressive Index.
    Factor Weights Default (must sum to 100):
      - Growth: 30
      - Quality: 25
      - Momentum: 20
      - Value: 10
      - Risk/Beta: 10
      - Trend: 5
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

    df = _compute_standard_factor_zscores(raw_df, sector_neutral=sector_neutral)

    weights = weights_config or {
        "growth": 30.0,
        "quality": 25.0,
        "momentum": 20.0,
        "value": 10.0,
        "risk_beta": 10.0,
        "trend": 5.0
    }
    validate_factor_weights(weights)

    # Normalize weights to scale to 1.0 for linear combination
    total_w = sum(weights.values())
    w_growth = weights.get("growth", 30.0) / total_w
    w_qual = weights.get("quality", 25.0) / total_w
    w_mom = weights.get("momentum", 20.0) / total_w
    w_val = weights.get("value", 10.0) / total_w
    w_risk = (weights.get("risk_beta", weights.get("beta_volatility", 10.0))) / total_w
    w_trend = weights.get("trend", weights.get("technical_trend", 5.0)) / total_w

    # Normalize active factor weights (if fundamentals are unavailable, rescale price factors)
    raw_factor_weights = {
        "factor_growth": w_growth,
        "factor_quality": w_qual,
        "factor_momentum": w_mom,
        "factor_value": w_val,
        "factor_risk_beta": w_risk,
        "factor_trend": w_trend
    }
    active_weights = {col: w for col, w in raw_factor_weights.items() if col in df.columns and df[col].std() > 1e-6}
    if active_weights:
        active_sum = sum(active_weights.values())
        df["composite_score"] = sum((w / active_sum) * df[col] for col, w in active_weights.items())
    else:
        df["composite_score"] = (
            w_growth * df["factor_growth"] +
            w_qual * df["factor_quality"] +
            w_mom * df["factor_momentum"] +
            w_val * df["factor_value"] +
            w_risk * df["factor_risk_beta"] +
            w_trend * df["factor_trend"]
        )

    # Clean display score in 0-100 range
    min_s = df["composite_score"].min()
    max_s = df["composite_score"].max()
    if max_s > min_s:
        df["display_score"] = ((df["composite_score"] - min_s) / (max_s - min_s)) * 100.0
    else:
        df["display_score"] = 50.0

    return df.sort_values(by="composite_score", ascending=False).reset_index(drop=True)


def compute_volatile_high_scores(
    stock_dfs: Optional[Dict[str, pd.DataFrame]] = None,
    bench_close: Optional[pd.Series] = None,
    candidate_tickers: Optional[List[str]] = None,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    raw_df: Optional[pd.DataFrame] = None,
    weights_config: Optional[Dict[str, float]] = None,
    roc_horizon_months: int = 12,
    sector_neutral: bool = False,
    **kwargs
) -> pd.DataFrame:
    """
    Computes composite multi-factor score for Volatile High Index.
    Factor Weights Default (must sum to 100):
      - Volatility: 35
      - Growth: 20
      - Quality: 20
      - Beta: 15
      - Momentum: 10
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

    df = _compute_standard_factor_zscores(raw_df, sector_neutral=sector_neutral)

    weights = weights_config or {
        "volatility": 35.0,
        "growth": 20.0,
        "quality": 20.0,
        "beta": 15.0,
        "momentum": 10.0
    }
    validate_factor_weights(weights)

    total_w = sum(weights.values())
    w_vol = weights.get("volatility", 35.0) / total_w
    w_growth = weights.get("growth", 20.0) / total_w
    w_qual = weights.get("quality", 20.0) / total_w
    w_beta = weights.get("beta", 15.0) / total_w
    w_mom = weights.get("momentum", 10.0) / total_w

    z_vol = winsorized_zscore(df["volatility_252d"])
    z_beta = winsorized_zscore(df["beta_1y"])

    df["z_vol"] = z_vol
    df["z_beta"] = z_beta
    raw_factor_weights = {
        "z_vol": w_vol,
        "factor_growth": w_growth,
        "factor_quality": w_qual,
        "z_beta": w_beta,
        "factor_momentum": w_mom
    }
    active_weights = {col: w for col, w in raw_factor_weights.items() if col in df.columns and df[col].std() > 1e-6}
    if active_weights:
        active_sum = sum(active_weights.values())
        df["composite_score"] = sum((w / active_sum) * df[col] for col, w in active_weights.items())
    else:
        df["composite_score"] = (
            w_vol * z_vol +
            w_growth * df["factor_growth"] +
            w_qual * df["factor_quality"] +
            w_beta * z_beta +
            w_mom * df["factor_momentum"]
        )

    min_s = df["composite_score"].min()
    max_s = df["composite_score"].max()
    if max_s > min_s:
        df["display_score"] = ((df["composite_score"] - min_s) / (max_s - min_s)) * 100.0
    else:
        df["display_score"] = 50.0

    return df.sort_values(by="composite_score", ascending=False).reset_index(drop=True)


def compute_volatile_low_scores(
    stock_dfs: Optional[Dict[str, pd.DataFrame]] = None,
    bench_close: Optional[pd.Series] = None,
    candidate_tickers: Optional[List[str]] = None,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    raw_df: Optional[pd.DataFrame] = None,
    weights_config: Optional[Dict[str, float]] = None,
    roc_horizon_months: int = 12,
    sector_neutral: bool = False,
    **kwargs
) -> pd.DataFrame:
    """
    Computes composite multi-factor score for Volatile Low Index.
    Factor Weights Default (must sum to 100):
      - Low-volatility: 35
      - Quality: 30
      - Value: 15
      - Safety: 10
      - Trend: 10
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

    df = _compute_standard_factor_zscores(raw_df, sector_neutral=sector_neutral)

    weights = weights_config or {
        "low_volatility": 35.0,
        "quality": 30.0,
        "value": 15.0,
        "safety": 10.0,
        "trend": 10.0
    }
    validate_factor_weights(weights)

    total_w = sum(weights.values())
    w_low_vol = weights.get("low_volatility", 35.0) / total_w
    w_qual = weights.get("quality", 30.0) / total_w
    w_val = weights.get("value", 15.0) / total_w
    w_safe = weights.get("safety", 10.0) / total_w
    w_trend = weights.get("trend", 10.0) / total_w

    raw_factor_weights = {
        "factor_low_volatility": w_low_vol,
        "factor_quality": w_qual,
        "factor_value": w_val,
        "factor_safety": w_safe,
        "factor_trend": w_trend
    }
    active_weights = {col: w for col, w in raw_factor_weights.items() if col in df.columns and df[col].std() > 1e-6}
    if active_weights:
        active_sum = sum(active_weights.values())
        df["composite_score"] = sum((w / active_sum) * df[col] for col, w in active_weights.items())
    else:
        df["composite_score"] = (
            w_low_vol * df["factor_low_volatility"] +
            w_qual * df["factor_quality"] +
            w_val * df["factor_value"] +
            w_safe * df["factor_safety"] +
            w_trend * df["factor_trend"]
        )

    min_s = df["composite_score"].min()
    max_s = df["composite_score"].max()
    if max_s > min_s:
        df["display_score"] = ((df["composite_score"] - min_s) / (max_s - min_s)) * 100.0
    else:
        df["display_score"] = 50.0

    return df.sort_values(by="composite_score", ascending=False).reset_index(drop=True)


def compute_ablation_scores(
    variant: str,
    raw_df: pd.DataFrame,
    sector_neutral: bool = False
) -> pd.DataFrame:
    """
    Computes ablation test scoring variants:
    1. 'fundamentals_only': 50% Growth + 35% Quality + 15% Value
    2. 'technicals_only': 55% Momentum + 30% Risk/Beta + 15% Trend
    3. 'combined': Full model (Growth 30, Quality 25, Momentum 20, Value 10, Risk/Beta 10, Trend 5)
    """
    if raw_df.empty:
        return pd.DataFrame()

    df = _compute_standard_factor_zscores(raw_df, sector_neutral=sector_neutral)

    if variant == "fundamentals_only":
        df["composite_score"] = (
            0.50 * df["factor_growth"] +
            0.35 * df["factor_quality"] +
            0.15 * df["factor_value"]
        )
    elif variant == "technicals_only":
        df["composite_score"] = (
            0.55 * df["factor_momentum"] +
            0.30 * df["factor_risk_beta"] +
            0.15 * df["factor_trend"]
        )
    else: # 'combined'
        df["composite_score"] = (
            0.30 * df["factor_growth"] +
            0.25 * df["factor_quality"] +
            0.20 * df["factor_momentum"] +
            0.10 * df["factor_value"] +
            0.10 * df["factor_risk_beta"] +
            0.05 * df["factor_trend"]
        )

    min_s = df["composite_score"].min()
    max_s = df["composite_score"].max()
    if max_s > min_s:
        df["display_score"] = ((df["composite_score"] - min_s) / (max_s - min_s)) * 100.0
    else:
        df["display_score"] = 50.0

    return df.sort_values(by="composite_score", ascending=False).reset_index(drop=True)


def compute_volatile_scores(
    mode: str = "high",
    stock_dfs: Optional[Dict[str, pd.DataFrame]] = None,
    bench_close: Optional[pd.Series] = None,
    candidate_tickers: Optional[List[str]] = None,
    fundamentals: Optional[Dict[str, Dict[str, Any]]] = None,
    raw_df: Optional[pd.DataFrame] = None,
    weights_config: Optional[Dict[str, float]] = None,
    roc_horizon_months: int = 12,
    sector_neutral: bool = False,
    **kwargs
) -> pd.DataFrame:
    """Dispatches to high or low volatile score calculator."""
    if mode == "low":
        return compute_volatile_low_scores(
            stock_dfs=stock_dfs,
            bench_close=bench_close,
            candidate_tickers=candidate_tickers,
            fundamentals=fundamentals,
            raw_df=raw_df,
            weights_config=weights_config,
            roc_horizon_months=roc_horizon_months,
            sector_neutral=sector_neutral,
            **kwargs
        )
    return compute_volatile_high_scores(
        stock_dfs=stock_dfs,
        bench_close=bench_close,
        candidate_tickers=candidate_tickers,
        fundamentals=fundamentals,
        raw_df=raw_df,
        weights_config=weights_config,
        roc_horizon_months=roc_horizon_months,
        sector_neutral=sector_neutral,
        **kwargs
    )

