"""
Performance Metrics and Risk Analytics Engine.
Calculates comprehensive performance and risk statistics for backtested indices:
- CAGR (Compound Annual Growth Rate)
- Annualized Volatility
- Sharpe Ratio (configurable risk-free rate, default 6.5%)
- Sortino Ratio (downside deviation risk-adjusted)
- Maximum Drawdown and Drawdown Series
- Beta vs Benchmark
- Jensen's Alpha vs Benchmark
- Up-Capture and Down-Capture Ratios
- Rolling 1-Year (252-day) Return Series
- Average Annual Rebalance Turnover
- Cost-Adjusted Net Returns (incorporating transaction costs)
"""

from typing import Dict, Any, Optional, Tuple, Union
import numpy as np
import pandas as pd


def calculate_cagr(series: pd.Series, periods_per_year: int = 252) -> float:
    """
    Computes Compound Annual Growth Rate (CAGR).
    CAGR = (P_end / P_start) ** (periods_per_year / N) - 1
    """
    clean_series = series.dropna()
    if len(clean_series) < 2:
        return 0.0
    p_start = clean_series.iloc[0]
    p_end = clean_series.iloc[-1]
    if p_start <= 0 or p_end <= 0:
        return 0.0
    n_days = len(clean_series) - 1
    if n_days <= 0:
        return 0.0
    return float((p_end / p_start) ** (periods_per_year / n_days) - 1.0)


def calculate_annualized_volatility(returns: pd.Series, periods_per_year: int = 252) -> float:
    """
    Computes sample annualized standard deviation of returns.
    Vol = std(returns) * sqrt(periods_per_year)
    """
    clean_ret = returns.dropna()
    if len(clean_ret) < 2:
        return 0.0
    return float(clean_ret.std(ddof=1) * np.sqrt(periods_per_year))


def calculate_sharpe_ratio(
    series: Optional[pd.Series] = None,
    returns: Optional[pd.Series] = None,
    risk_free_rate: float = 0.065,
    periods_per_year: int = 252
) -> float:
    """
    Computes Annualized Sharpe Ratio:
    Sharpe = (CAGR - Rf) / Annualized_Vol
    """
    if returns is None and series is not None:
        returns = series.pct_change().dropna()
    if returns is None or len(returns) < 2:
        return 0.0

    if series is not None:
        cagr = calculate_cagr(series, periods_per_year)
    else:
        cum_ret = (1.0 + returns).prod()
        n_days = len(returns)
        cagr = (cum_ret ** (periods_per_year / n_days) - 1.0) if n_days > 0 and cum_ret > 0 else 0.0

    ann_vol = calculate_annualized_volatility(returns, periods_per_year)
    if ann_vol <= 1e-8:
        return 0.0
    return float((cagr - risk_free_rate) / ann_vol)


def calculate_sortino_ratio(
    series: Optional[pd.Series] = None,
    returns: Optional[pd.Series] = None,
    risk_free_rate: float = 0.065,
    periods_per_year: int = 252
) -> float:
    """
    Computes Annualized Sortino Ratio:
    Sortino = (CAGR - Rf) / Downside_Deviation
    Downside deviation considers returns below the daily risk-free rate.
    """
    if returns is None and series is not None:
        returns = series.pct_change().dropna()
    if returns is None or len(returns) < 2:
        return 0.0

    if series is not None:
        cagr = calculate_cagr(series, periods_per_year)
    else:
        cum_ret = (1.0 + returns).prod()
        n_days = len(returns)
        cagr = (cum_ret ** (periods_per_year / n_days) - 1.0) if n_days > 0 and cum_ret > 0 else 0.0

    rf_daily = (1.0 + risk_free_rate) ** (1.0 / periods_per_year) - 1.0
    underperformance = np.minimum(returns - rf_daily, 0.0)
    downside_var = np.mean(underperformance ** 2)
    downside_dev = np.sqrt(downside_var) * np.sqrt(periods_per_year)

    if downside_dev <= 1e-8:
        return 0.0
    return float((cagr - risk_free_rate) / downside_dev)


def calculate_drawdown_series(series: pd.Series) -> pd.Series:
    """
    Calculates historical percentage drawdown series:
    DD_t = (P_t - HighWaterMark_t) / HighWaterMark_t
    """
    clean_series = series.dropna()
    if clean_series.empty:
        return pd.Series(dtype=float)
    running_max = clean_series.cummax()
    drawdown = (clean_series - running_max) / running_max
    return drawdown


def calculate_max_drawdown(series: pd.Series) -> float:
    """
    Computes Maximum Drawdown as a non-positive float (e.g. -0.28 for -28%).
    """
    dd = calculate_drawdown_series(series)
    if dd.empty:
        return 0.0
    return float(dd.min())


def calculate_beta_alpha(
    strategy_returns: pd.Series,
    benchmark_returns: pd.Series,
    risk_free_rate: float = 0.065,
    periods_per_year: int = 252
) -> Tuple[float, float]:
    """
    Computes Beta and Annualized Jensen's Alpha relative to benchmark:
    Beta = Cov(R_strat, R_bench) / Var(R_bench)
    Alpha = CAGR_strat - [Rf + Beta * (CAGR_bench - Rf)]
    """
    df = pd.DataFrame({
        "strat": strategy_returns,
        "bench": benchmark_returns
    }).dropna()

    if len(df) < 10:
        return 1.0, 0.0

    bench_var = df["bench"].var()
    if bench_var <= 1e-12:
        return 1.0, 0.0

    cov = df["strat"].cov(df["bench"])
    beta = float(cov / bench_var)

    # Calculate CAGRs
    n_days = len(df)
    cum_strat = (1.0 + df["strat"]).prod()
    cum_bench = (1.0 + df["bench"]).prod()

    cagr_strat = float(cum_strat ** (periods_per_year / n_days) - 1.0) if cum_strat > 0 else 0.0
    cagr_bench = float(cum_bench ** (periods_per_year / n_days) - 1.0) if cum_bench > 0 else 0.0

    # Jensen's Alpha
    expected_strat = risk_free_rate + beta * (cagr_bench - risk_free_rate)
    alpha = float(cagr_strat - expected_strat)

    return beta, alpha


def calculate_capture_ratios(
    strategy_returns: pd.Series,
    benchmark_returns: pd.Series
) -> Tuple[float, float]:
    """
    Computes Up-Market and Down-Market Capture Ratios.
    Up-Capture: Compound return of strategy when benchmark > 0 / Compound return of benchmark when benchmark > 0.
    Down-Capture: Compound return of strategy when benchmark < 0 / Compound return of benchmark when benchmark < 0.
    Values returned in percentage (e.g. 115.0 means 115% capture).
    """
    df = pd.DataFrame({
        "strat": strategy_returns,
        "bench": benchmark_returns
    }).dropna()

    if len(df) < 10:
        return 100.0, 100.0

    up_market = df[df["bench"] > 0]
    down_market = df[df["bench"] < 0]

    # Up capture
    if len(up_market) > 0:
        strat_up_cum = (1.0 + up_market["strat"]).prod() - 1.0
        bench_up_cum = (1.0 + up_market["bench"]).prod() - 1.0
        up_capture = (strat_up_cum / bench_up_cum * 100.0) if abs(bench_up_cum) > 1e-8 else 100.0
    else:
        up_capture = 100.0

    # Down capture
    if len(down_market) > 0:
        strat_down_cum = (1.0 + down_market["strat"]).prod() - 1.0
        bench_down_cum = (1.0 + down_market["bench"]).prod() - 1.0
        down_capture = (strat_down_cum / bench_down_cum * 100.0) if abs(bench_down_cum) > 1e-8 else 100.0
    else:
        down_capture = 100.0

    return float(up_capture), float(down_capture)


def calculate_rolling_returns(series: pd.Series, window: int = 252) -> pd.Series:
    """
    Computes rolling 1-year (window periods) percentage return series:
    RollRet_t = P_t / P_{t-window} - 1.0
    """
    clean_series = series.dropna()
    if len(clean_series) < window:
        return pd.Series(dtype=float, index=clean_series.index)
    return clean_series.pct_change(window).dropna()


def compute_comprehensive_metrics(
    strategy_series: pd.Series,
    benchmark_series: pd.Series,
    strategy_net_series: Optional[pd.Series] = None,
    rebalance_turnovers: Optional[pd.Series] = None,
    risk_free_rate: float = 0.065,
    periods_per_year: int = 252
) -> Dict[str, Any]:
    """
    Generates a full institutional performance tear-sheet dictionary:
    - Inception & End dates, Total Days, Years
    - Strategy CAGR (Gross and Net)
    - Benchmark CAGR
    - Annualized Volatility (Strategy Gross/Net vs Benchmark)
    - Sharpe Ratio (Gross and Net vs Benchmark)
    - Sortino Ratio (Gross and Net vs Benchmark)
    - Max Drawdown (Gross and Net vs Benchmark)
    - Beta & Jensen's Alpha
    - Up-Market and Down-Market Capture
    - Average Turnover per Rebalance & Annualized Turnover
    """
    strat_ret = strategy_series.pct_change().dropna()
    bench_ret = benchmark_series.pct_change().dropna()

    # Align series
    aligned = pd.DataFrame({
        "strat": strat_ret,
        "bench": bench_ret
    }).dropna()

    strat_aligned_ret = aligned["strat"]
    bench_aligned_ret = aligned["bench"]

    # Reconstruct aligned index levels for consistent duration
    strat_cum = (1.0 + strat_aligned_ret).cumprod() * 1000.0
    bench_cum = (1.0 + bench_aligned_ret).cumprod() * 1000.0

    cagr_gross = calculate_cagr(strat_cum, periods_per_year)
    cagr_bench = calculate_cagr(bench_cum, periods_per_year)

    vol_gross = calculate_annualized_volatility(strat_aligned_ret, periods_per_year)
    vol_bench = calculate_annualized_volatility(bench_aligned_ret, periods_per_year)

    sharpe_gross = calculate_sharpe_ratio(strat_cum, strat_aligned_ret, risk_free_rate, periods_per_year)
    sharpe_bench = calculate_sharpe_ratio(bench_cum, bench_aligned_ret, risk_free_rate, periods_per_year)

    sortino_gross = calculate_sortino_ratio(strat_cum, strat_aligned_ret, risk_free_rate, periods_per_year)
    sortino_bench = calculate_sortino_ratio(bench_cum, bench_aligned_ret, risk_free_rate, periods_per_year)

    mdd_gross = calculate_max_drawdown(strat_cum)
    mdd_bench = calculate_max_drawdown(bench_cum)

    beta, alpha = calculate_beta_alpha(strat_aligned_ret, bench_aligned_ret, risk_free_rate, periods_per_year)
    up_cap, down_cap = calculate_capture_ratios(strat_aligned_ret, bench_aligned_ret)

    # Net metrics (cost-adjusted)
    if strategy_net_series is not None and not strategy_net_series.empty:
        net_ret = strategy_net_series.pct_change().dropna()
        net_aligned = net_ret.reindex(aligned.index).dropna()
        net_cum = (1.0 + net_aligned).cumprod() * 1000.0
        cagr_net = calculate_cagr(net_cum, periods_per_year)
        vol_net = calculate_annualized_volatility(net_aligned, periods_per_year)
        sharpe_net = calculate_sharpe_ratio(net_cum, net_aligned, risk_free_rate, periods_per_year)
        sortino_net = calculate_sortino_ratio(net_cum, net_aligned, risk_free_rate, periods_per_year)
        mdd_net = calculate_max_drawdown(net_cum)
    else:
        cagr_net = cagr_gross
        vol_net = vol_gross
        sharpe_net = sharpe_gross
        sortino_net = sortino_gross
        mdd_net = mdd_gross

    # Turnover statistics
    avg_rebalance_turnover = 0.0
    annual_turnover = 0.0
    if rebalance_turnovers is not None and not rebalance_turnovers.empty:
        avg_rebalance_turnover = float(rebalance_turnovers.mean())
        # Assuming quarterly rebalance (4 per year)
        annual_turnover = avg_rebalance_turnover * 4.0

    n_years = len(aligned) / periods_per_year if periods_per_year > 0 else 0.0

    return {
        "start_date": str(aligned.index[0].date()) if not aligned.empty else "",
        "end_date": str(aligned.index[-1].date()) if not aligned.empty else "",
        "total_trading_days": len(aligned),
        "duration_years": round(n_years, 2),
        "cagr_gross": cagr_gross,
        "cagr_net": cagr_net,
        "cagr_benchmark": cagr_bench,
        "volatility_gross": vol_gross,
        "volatility_net": vol_net,
        "volatility_benchmark": vol_bench,
        "sharpe_gross": sharpe_gross,
        "sharpe_net": sharpe_net,
        "sharpe_benchmark": sharpe_bench,
        "sortino_gross": sortino_gross,
        "sortino_net": sortino_net,
        "sortino_benchmark": sortino_bench,
        "max_drawdown_gross": mdd_gross,
        "max_drawdown_net": mdd_net,
        "max_drawdown_benchmark": mdd_bench,
        "beta": beta,
        "alpha": alpha,
        "up_capture_pct": up_cap,
        "down_capture_pct": down_cap,
        "avg_quarterly_turnover_pct": avg_rebalance_turnover * 100.0,
        "annual_turnover_pct": annual_turnover * 100.0,
        "risk_free_rate": risk_free_rate
    }


def format_metrics_table(metrics: Dict[str, Any], strategy_label: str = "Strategy (Gross)", benchmark_label: str = "Nifty 500") -> pd.DataFrame:
    """
    Formats the metrics dictionary into a clean comparison DataFrame for UI display.
    """
    rows = [
        {"Metric": "Compound Annual Growth Rate (CAGR - Gross)", strategy_label: f"{metrics['cagr_gross']*100:.2f}%", benchmark_label: f"{metrics['cagr_benchmark']*100:.2f}%"},
        {"Metric": "CAGR (Cost-Adjusted Net)", strategy_label: f"{metrics['cagr_net']*100:.2f}%", benchmark_label: f"{metrics['cagr_benchmark']*100:.2f}%"},
        {"Metric": "Annualized Volatility", strategy_label: f"{metrics['volatility_gross']*100:.2f}%", benchmark_label: f"{metrics['volatility_benchmark']*100:.2f}%"},
        {"Metric": "Sharpe Ratio (Gross, Rf=6.5%)", strategy_label: f"{metrics['sharpe_gross']:.2f}", benchmark_label: f"{metrics['sharpe_benchmark']:.2f}"},
        {"Metric": "Sharpe Ratio (Net, Rf=6.5%)", strategy_label: f"{metrics['sharpe_net']:.2f}", benchmark_label: f"{metrics['sharpe_benchmark']:.2f}"},
        {"Metric": "Sortino Ratio (Gross)", strategy_label: f"{metrics['sortino_gross']:.2f}", benchmark_label: f"{metrics['sortino_benchmark']:.2f}"},
        {"Metric": "Sortino Ratio (Net)", strategy_label: f"{metrics['sortino_net']:.2f}", benchmark_label: f"{metrics['sortino_benchmark']:.2f}"},
        {"Metric": "Maximum Drawdown", strategy_label: f"{metrics['max_drawdown_gross']*100:.2f}%", benchmark_label: f"{metrics['max_drawdown_benchmark']*100:.2f}%"},
        {"Metric": "Max Drawdown (Net)", strategy_label: f"{metrics['max_drawdown_net']*100:.2f}%", benchmark_label: f"{metrics['max_drawdown_benchmark']*100:.2f}%"},
        {"Metric": "Beta vs Benchmark", strategy_label: f"{metrics['beta']:.2f}", benchmark_label: "1.00"},
        {"Metric": "Jensen's Alpha (Annualized)", strategy_label: f"{metrics['alpha']*100:+.2f}%", benchmark_label: "0.00%"},
        {"Metric": "Up-Market Capture", strategy_label: f"{metrics['up_capture_pct']:.1f}%", benchmark_label: "100.0%"},
        {"Metric": "Down-Market Capture", strategy_label: f"{metrics['down_capture_pct']:.1f}%", benchmark_label: "100.0%"},
        {"Metric": "Avg Rebalance Turnover (One-Way)", strategy_label: f"{metrics['avg_quarterly_turnover_pct']:.2f}%", benchmark_label: "N/A"},
        {"Metric": "Annualized Turnover", strategy_label: f"{metrics['annual_turnover_pct']:.2f}%", benchmark_label: "N/A"},
    ]
    return pd.DataFrame(rows)

