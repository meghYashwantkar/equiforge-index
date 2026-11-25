"""
Quantitative Technical & Statistical Indicators Module.
Vectorized implementation of indicators required for aggressive and volatile index
scoring and filtering, utilizing pandas and numpy with full type hints and docstrings.
"""

from typing import Tuple, Optional
import numpy as np
import pandas as pd


def calculate_sma(series: pd.Series, window: int) -> pd.Series:
    """
    Calculate Simple Moving Average (SMA).

    Parameters:
        series: Price or volume series.
        window: Rolling window length.

    Returns:
        pd.Series containing the rolling simple moving average.
    """
    if series.empty or window <= 0:
        return pd.Series(index=series.index, dtype=float)
    return series.rolling(window=window, min_periods=window).mean()


def calculate_ema(series: pd.Series, window: int) -> pd.Series:
    """
    Calculate Exponential Moving Average (EMA).

    Parameters:
        series: Price series.
        window: Decay window period.

    Returns:
        pd.Series containing the EMA.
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

    Parameters:
        high: Daily high prices.
        low: Daily low prices.
        close: Daily close prices.
        window: ATR lookback period (default 14).

    Returns:
        pd.Series of Average True Range values.
    """
    if close.empty:
        return pd.Series(index=close.index, dtype=float)

    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    # Wilder's Smoothing: ewm with alpha = 1 / window
    atr = true_range.ewm(alpha=1.0 / window, adjust=False, min_periods=window).mean()
    return atr


def calculate_adx(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    window: int = 14
) -> pd.Series:
    """
    Calculate Average Directional Index (ADX).

    Parameters:
        high: Daily high prices.
        low: Daily low prices.
        close: Daily close prices.
        window: Indicator lookback period (default 14).

    Returns:
        pd.Series of ADX values (0 to 100 scale).
    """
    if len(close) < window * 2:
        return pd.Series(index=close.index, dtype=float)

    up_move = high - high.shift(1)
    down_move = low.shift(1) - low

    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    plus_dm_s = pd.Series(plus_dm, index=close.index)
    minus_dm_s = pd.Series(minus_dm, index=close.index)

    atr = calculate_atr(high, low, close, window=window)

    alpha = 1.0 / window
    plus_di = 100.0 * (plus_dm_s.ewm(alpha=alpha, adjust=False, min_periods=window).mean() / atr.replace(0, np.nan))
    minus_di = 100.0 * (minus_dm_s.ewm(alpha=alpha, adjust=False, min_periods=window).mean() / atr.replace(0, np.nan))

    di_sum = (plus_di + minus_di).replace(0, np.nan)
    dx = 100.0 * ((plus_di - minus_di).abs() / di_sum)
    adx = dx.ewm(alpha=alpha, adjust=False, min_periods=window).mean()

    return adx.fillna(0.0)


def calculate_rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """
    Calculate Relative Strength Index (RSI) using Wilder's smoothing.

    Parameters:
        close: Daily close prices.
        window: Lookback period (default 14).

    Returns:
        pd.Series of RSI values (0 to 100).
    """
    if len(close) < window:
        return pd.Series(index=close.index, dtype=float)

    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)

    alpha = 1.0 / window
    avg_gain = gain.ewm(alpha=alpha, adjust=False, min_periods=window).mean()
    avg_loss = loss.ewm(alpha=alpha, adjust=False, min_periods=window).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    # Where loss is 0 and gain > 0, RSI is 100
    rsi = rsi.fillna(100.0)
    return rsi


def calculate_macd(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9
) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculate Moving Average Convergence Divergence (MACD).

    Returns:
        Tuple of (macd_line, signal_line, histogram).
    """
    ema_fast = calculate_ema(close, fast)
    ema_slow = calculate_ema(close, slow)
    macd_line = ema_fast - ema_slow
    signal_line = calculate_ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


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
    ROC_12_1[t] = (Close[t - 21] - Close[t - 252]) / Close[t - 252]
    """
    if len(close) < 252:
        return pd.Series(index=close.index, dtype=float)
    lag_21 = close.shift(21)
    lag_252 = close.shift(252)
    roc = (lag_21 - lag_252) / lag_252.replace(0, np.nan)
    return roc


def calculate_bollinger_width(
    close: pd.Series,
    window: int = 20,
    num_std: float = 2.0
) -> pd.Series:
    """
    Calculate Bollinger Band Width = (Upper Band - Lower Band) / Middle Band.
    Upper = SMA + num_std * std, Lower = SMA - num_std * std
    Width = 2 * num_std * std / SMA
    """
    sma = calculate_sma(close, window)
    rolling_std = close.rolling(window=window, min_periods=window).std()
    width = (2.0 * num_std * rolling_std) / sma.replace(0, np.nan)
    return width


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
    Calculate rolling 1-year Beta against the benchmark series.
    Beta = Cov(R_stock, R_bench) / Var(R_bench)
    """
    stock_ret = stock_close.pct_change()
    bench_ret = benchmark_close.pct_change()

    # Align dates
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
    Calculate rolling peak-to-trough Maximum Drawdown over a rolling window (e.g. 504 days ~ 2 years).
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
    Values are <= 0.0 (e.g., -0.05 means 5% below 52w high).
    """
    high_52w = close.rolling(window=window, min_periods=max(20, window // 4)).max()
    dist = (close - high_52w) / high_52w.replace(0, np.nan)
    return dist


def calculate_gap_frequency(
    open_p: pd.Series,
    close_p: pd.Series,
    threshold: float = 0.025,
    window: int = 252
) -> pd.Series:
    """
    Calculate frequency of opening gaps > threshold (default 2.5%) over past 252 days.
    Gap = |Open[t] / Close[t - 1] - 1| > threshold.
    """
    prev_close = close_p.shift(1)
    gap_pct = (open_p / prev_close - 1.0).abs()
    is_gap = (gap_pct > threshold).astype(float)
    gap_freq = is_gap.rolling(window=window, min_periods=max(20, window // 4)).mean()
    return gap_freq


def calculate_obv(close: pd.Series, volume: pd.Series) -> pd.Series:
    """
    Calculate On-Balance Volume (OBV).
    """
    direction = np.sign(close.diff()).fillna(0.0)
    obv = (direction * volume).cumsum()
    return obv


def winsorized_zscore(
    series: pd.Series,
    clip_limit: float = 3.0
) -> pd.Series:
    """
    Calculate z-scores with winsorization at +/- clip_limit standard deviations.
    z = (x - mean) / std, clipped to [-clip_limit, clip_limit].

    Parameters:
        series: Raw input cross-sectional values.
        clip_limit: Maximum standard deviation limit (default 3.0).

    Returns:
        pd.Series containing normalized winsorized z-scores.
    """
    valid = series.dropna()
    if len(valid) < 2:
        return pd.Series(0.0, index=series.index)

    mean = valid.mean()
    std = valid.std()

    if std == 0 or np.isnan(std):
        return pd.Series(0.0, index=series.index)

    z = (series - mean) / std
    return z.clip(lower=-clip_limit, upper=clip_limit).fillna(0.0)

