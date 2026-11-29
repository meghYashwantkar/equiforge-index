"""
Quantitative Technical, Risk & Statistical Indicators Module.
Vectorized implementation of indicators required for academic fundamentals-led
equity indexing, backtesting, and factor scoring (Momentum, Trend, Risk, and Stats).
"""

from typing import Tuple, Optional
import numpy as np
import pandas as pd


def calculate_sma(series: pd.Series, window: int) -> pd.Series:
    """
    Calculate Simple Moving Average (SMA).
    """
    if series.empty or window <= 0:
        return pd.Series(index=series.index, dtype=float)
    return series.rolling(window=window, min_periods=window).mean()


def calculate_ema(series: pd.Series, window: int) -> pd.Series:
    """
    Calculate Exponential Moving Average (EMA).
    """
    if series.empty or window <= 0:
        return pd.Series(index=series.index, dtype=float)
    return series.ewm(span=window, adjust=False, min_periods=window).mean()


def calculate_atr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    window: int = 14
) -> pd.Series:
    """
    Calculate Average True Range (ATR) using Wilder's smoothing.
    Used for ATR(14)/Price risk metric.
    """
    if close.empty:
        return pd.Series(index=close.index, dtype=float)

    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    atr = true_range.ewm(alpha=1.0 / window, adjust=False, min_periods=window).mean()
    return atr


def calculate_roc(close: pd.Series, window: int) -> pd.Series:
    """
    Calculate Rate of Change (ROC).
    ROC = (Close[t] - Close[t - window]) / Close[t - window]
    """
    if window <= 0:
        return pd.Series(index=close.index, dtype=float)
    return close.pct_change(periods=window)


def calculate_roc_12_1(close: pd.Series) -> pd.Series:
    """
    Calculate 12-1 Month Price Momentum (excluding the most recent 1 month / 21 trading days).
    Jegadeesh and Titman (1993) standard specification:
    ROC_12_1[t] = (Close[t - 21] - Close[t - 252]) / Close[t - 252]
    """
    if len(close) < 252:
        return pd.Series(index=close.index, dtype=float)
    lag_21 = close.shift(21)
    lag_252 = close.shift(252)
    roc = (lag_21 - lag_252) / lag_252.replace(0, np.nan)
    return roc


def calculate_price_to_sma_ratio(close: pd.Series, window: int = 200) -> pd.Series:
    """
    Calculate Price / 200-DMA ratio:
    Ratio[t] = Close[t] / SMA_200[t]
    Values > 1.0 indicate structural uptrend.
    """
    sma = calculate_sma(close, window)
    return close / sma.replace(0, np.nan)


def calculate_rolling_volatility(
    close: pd.Series,
    window: int = 252
) -> pd.Series:
    """
    Calculate 252-day Annualized Historical Volatility of daily returns.
    Vol = std(daily_returns) * sqrt(252)
    """
    returns = close.pct_change()
    vol = returns.rolling(window=window, min_periods=max(20, window // 2)).std() * np.sqrt(252.0)
    return vol


def calculate_beta(
    stock_close: pd.Series,
    benchmark_close: pd.Series,
    window: int = 252
) -> pd.Series:
    """
    Calculate rolling 1-year Beta against benchmark series (Frazzini and Pedersen).
    Beta = Cov(R_stock, R_bench) / Var(R_bench)
    """
    stock_ret = stock_close.pct_change()
    bench_ret = benchmark_close.pct_change()

    df = pd.DataFrame({"stock": stock_ret, "bench": bench_ret}).dropna()
    if len(df) < 30:
        return pd.Series(1.0, index=stock_close.index)

    cov = df["stock"].rolling(window=window, min_periods=max(30, window // 4)).cov(df["bench"])
    var = df["bench"].rolling(window=window, min_periods=max(30, window // 4)).var()
    beta = (cov / var.replace(0, np.nan)).reindex(stock_close.index)
    return beta.fillna(1.0)


def calculate_downside_deviation(
    close: pd.Series,
    mar: float = 0.0,
    window: int = 252
) -> pd.Series:
    """
    Calculate annualized Downside Deviation over a rolling window.
    Downside deviation = sqrt(252 * mean(min(r - mar, 0)^2))
    """
    returns = close.pct_change()
    diff = returns - (mar / 252.0)
    downside_sq = diff.clip(upper=0.0) ** 2
    downside_var = downside_sq.rolling(window=window, min_periods=max(20, window // 4)).mean()
    downside_dev = np.sqrt(downside_var * 252.0)
    return downside_dev


def calculate_max_drawdown(
    close: pd.Series,
    window: int = 504
) -> pd.Series:
    """
    Calculate rolling peak-to-trough Maximum Drawdown over rolling 2 years (504 days).
    """
    cummax = close.rolling(window=window, min_periods=1).max()
    drawdown = (close - cummax) / cummax.replace(0, np.nan)
    max_dd = drawdown.rolling(window=window, min_periods=1).min()
    return max_dd


def calculate_52w_high_distance(
    close: pd.Series,
    window: int = 252
) -> pd.Series:
    """
    Calculate distance from 52-week (252-day) High.
    Distance = (Close[t] - High_52w[t]) / High_52w[t]
    """
    high_52w = close.rolling(window=window, min_periods=max(20, window // 4)).max()
    dist = (close - high_52w) / high_52w.replace(0, np.nan)
    return dist


def winsorized_zscore(
    series: pd.Series,
    clip_limit: float = 3.0,
    groups: Optional[pd.Series] = None
) -> pd.Series:
    """
    Calculate z-scores with winsorization at +/- clip_limit standard deviations.
    If groups is provided (e.g. sectors), standardizes within each sector group (sector-neutral).
    z = (x - mean) / std, clipped to [-clip_limit, clip_limit].
    """
    if groups is not None and not groups.empty:
        df = pd.DataFrame({"val": series, "grp": groups})
        def _group_z(sub: pd.Series) -> pd.Series:
            valid = sub.dropna()
            if len(valid) < 2 or valid.std() == 0 or np.isnan(valid.std()):
                return pd.Series(0.0, index=sub.index)
            z = (sub - valid.mean()) / valid.std()
            return z.clip(lower=-clip_limit, upper=clip_limit).fillna(0.0)
        return df.groupby("grp")["val"].transform(_group_z).fillna(0.0)

    valid = series.dropna()
    if len(valid) < 2:
        return pd.Series(0.0, index=series.index)

    mean = valid.mean()
    std = valid.std()

    if std == 0 or np.isnan(std):
        return pd.Series(0.0, index=series.index)

    z = (series - mean) / std
    return z.clip(lower=-clip_limit, upper=clip_limit).fillna(0.0)
