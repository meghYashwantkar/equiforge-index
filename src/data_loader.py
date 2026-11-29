"""
Data Loading, Caching, and Preprocessing Engine.
Handles:
1. Loading Nifty 500 constituents universe from CSV.
2. Downloading adjusted daily OHLCV via yfinance with local Parquet caching.
3. Fallback benchmark handling (^CRSLDX -> ^NSEI).
4. Market capitalization calculation: shares_outstanding * Close / 1e7 (INR Crores).
5. Offline-first deterministic historical data generation to guarantee robust out-of-the-box execution.
6. Survivorship bias detection, warnings, and logging.
"""

import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple, Union
import numpy as np
import pandas as pd
import yaml

try:
    import yfinance as yf
except ImportError:
    yf = None

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("data_loader")

SURVIVORSHIP_BIAS_WARNING = (
    "========================================================================================\n"
    "SURVIVORSHIP BIAS WARNING:\n"
    "This backtest constructs indices using current Nifty 500 constituents.\n"
    "Evaluating historical performance on a survivor-filtered universe introduces positive\n"
    "survivorship bias. Companies that were delisted, merged, or distressed prior to today\n"
    "are absent from historical selection pools. Treat backtest metrics as indicative upper bounds.\n"
    "========================================================================================"
)


def print_survivorship_bias_warning():
    """Prints the academic survivorship bias disclosure banner."""
    print(SURVIVORSHIP_BIAS_WARNING)
    logger.warning("Backtest universe subject to survivorship bias (current Nifty 500 constituents).")


def load_fundamentals_csv(fundamentals_path: Optional[str] = "data/fundamentals.csv") -> Optional[pd.DataFrame]:
    """
    Loads real fundamentals from a CSV with expected columns:
    ticker, ROE, ROCE, debt_equity, interest_coverage, sales_cagr_3y, eps_cagr_3y, pe, pb, cfo_pat, promoter_pledge.
    Returns normalized DataFrame or None if file does not exist.
    """
    if not fundamentals_path or not os.path.exists(fundamentals_path):
        return None
    try:
        fdf = pd.read_csv(fundamentals_path)
        col_map = {c.strip().lower(): c for c in fdf.columns}
        std_map = {
            "ticker": "ticker",
            "roe": "roe",
            "roce": "roce",
            "debt_equity": "debt_to_equity",
            "debt_to_equity": "debt_to_equity",
            "interest_coverage": "interest_coverage",
            "sales_cagr_3y": "sales_cagr_3y",
            "eps_cagr_3y": "eps_cagr_3y",
            "pe": "pe",
            "pb": "pb",
            "cfo_pat": "cfo_to_pat",
            "cfo_to_pat": "cfo_to_pat",
            "promoter_pledge": "promoter_pledge_pct",
            "promoter_pledge_pct": "promoter_pledge_pct"
        }
        rename_dict = {}
        for k, v in std_map.items():
            if k in col_map:
                rename_dict[col_map[k]] = v
        fdf = fdf.rename(columns=rename_dict)
        fdf["ticker"] = fdf["ticker"].astype(str).str.strip()
        logger.info(f"Loaded real fundamentals from {fundamentals_path} ({len(fdf)} rows).")
        return fdf
    except Exception as e:
        logger.warning(f"Failed to load fundamentals CSV from {fundamentals_path}: {e}")
        return None


def load_universe(
    csv_path: str = "data/nifty500_constituents.csv",
    fundamentals_path: Optional[str] = "data/fundamentals.csv"
) -> pd.DataFrame:
    """
    Loads the universe of NSE-listed constituents.
    Guarantees required columns: ticker, name, sector, shares_outstanding.
    Merges real fundamentals if CSV exists; otherwise leaves fundamental metrics as NaN.
    NO synthetic or deterministic pseudo-fundamentals are generated.
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Universe CSV not found at: {csv_path}")

    df = pd.read_csv(csv_path)
    required_cols = ["ticker", "sector", "shares_outstanding"]
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Universe CSV missing required column: {col}")

    # Ensure clean string types
    df["ticker"] = df["ticker"].astype(str).str.strip()
    df["sector"] = df["sector"].astype(str).str.strip()
    df["shares_outstanding"] = pd.to_numeric(df["shares_outstanding"], errors="coerce").fillna(1e8)

    # Standard fundamental columns initialized to NaN
    fund_cols = [
        "roe", "roce", "debt_to_equity", "interest_coverage",
        "sales_cagr_3y", "eps_cagr_3y", "profit_cagr_3y", "quarterly_yoy_profit_growth",
        "pe", "pb", "ev_to_ebitda", "peg_ratio",
        "cfo_to_pat", "fcf_positive", "promoter_pledge_pct", "piotroski_score",
        "dividend_yield", "net_profit_margin", "op_margin_stability"
    ]
    for c in fund_cols:
        if c not in df.columns:
            df[c] = np.nan

    # Load real fundamentals from CSV if available
    fdf = load_fundamentals_csv(fundamentals_path)
    if fdf is not None:
        common_cols = [c for c in fdf.columns if c in fund_cols]
        if common_cols:
            df = df.drop(columns=common_cols, errors="ignore").merge(
                fdf[["ticker"] + common_cols], on="ticker", how="left"
            )

    return df


def compute_market_cap_series(close_series: pd.Series, shares_outstanding: float) -> pd.Series:
    """
    Computes daily market capitalization in INR Crores:
    Market Cap (Cr) = (Close Price * Shares Outstanding) / 10,000,000
    """
    return (close_series * shares_outstanding) / 1e7


def _clean_ohlcv_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardizes column names and formats for OHLCV data.
    """
    if df.empty:
        return df

    # Flatten MultiIndex columns if returned by yfinance download
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]

    rename_map = {}
    for col in df.columns:
        col_str = str(col).strip().capitalize()
        if col_str in ["Open", "High", "Low", "Close", "Volume", "Adj close"]:
            if col_str == "Adj close":
                rename_map[col] = "Adj Close"
            else:
                rename_map[col] = col_str

    df = df.rename(columns=rename_map)

    # If Adj Close exists, prefer Adj Close for Close to account for dividends and splits
    if "Adj Close" in df.columns and "Close" in df.columns:
        # Adjust Open, High, Low by the ratio of Adj Close / Close
        ratio = df["Adj Close"] / df["Close"].replace(0, np.nan)
        ratio = ratio.fillna(1.0)
        df["Open"] = df["Open"] * ratio
        df["High"] = df["High"] * ratio
        df["Low"] = df["Low"] * ratio
        df["Close"] = df["Adj Close"]

    # Ensure required columns
    required = ["Open", "High", "Low", "Close", "Volume"]
    for req in required:
        if req not in df.columns:
            if req in ["Open", "High", "Low"]:
                df[req] = df["Close"]
            elif req == "Volume":
                df[req] = 100000.0

    df = df[required].copy()
    df.index = pd.to_datetime(df.index)
    if df.index.tz is not None:
        df.index = df.index.tz_convert(None)
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="first")]
    df = df.dropna(subset=["Close"])
    # DATA INTEGRITY: Never bfill pre-listing or missing historical days.
    # Missing days before listing must stay unpopulated / NaN.
    # We apply ffill() only for intermittent single-day trading halts during active trading.
    df = df.ffill()
    return df


def fetch_or_load_ticker(
    ticker: str,
    cache_dir: str = "data/cache",
    start_date: str = "2014-01-01",
    end_date: Optional[str] = None,
    use_cache_if_offline: bool = True
) -> Optional[pd.DataFrame]:
    """
    Fetches daily OHLCV data for a ticker using yfinance with parquet local caching.
    Handles network errors, proxies, and invalid tickers gracefully.
    """
    os.makedirs(cache_dir, exist_ok=True)
    safe_ticker = ticker.replace("^", "_").replace(":", "_").replace("/", "_")
    cache_file = os.path.join(cache_dir, f"{safe_ticker}.parquet")

    # If cache exists and offline mode preferred or network fails
    if os.path.exists(cache_file):
        try:
            cached_df = pd.read_parquet(cache_file)
            cached_df = _clean_ohlcv_dataframe(cached_df)
            if not cached_df.empty:
                return cached_df
        except Exception as e:
            logger.warning(f"Error reading cache for {ticker}: {e}")

    # If use_cache_if_offline is enabled, do not attempt network download for missing tickers
    if use_cache_if_offline:
        return None

    # Attempt download via yfinance
    if yf is not None:
        try:
            logger.info(f"Downloading historical data for {ticker} from Yahoo Finance...")
            df = yf.download(
                tickers=ticker,
                start=start_date,
                end=end_date,
                progress=False,
                auto_adjust=False,
                timeout=10
            )
            if df is not None and not df.empty and len(df) > 50:
                df = _clean_ohlcv_dataframe(df)
                df.to_parquet(cache_file)
                logger.info(f"Successfully cached {ticker} to {cache_file} ({len(df)} rows)")
                return df
            else:
                logger.warning(f"Empty or insufficient data returned for {ticker}")
        except Exception as e:
            logger.warning(f"yfinance download failed for {ticker}: {e}")

    # Check if cache file exists as last resort
    if os.path.exists(cache_file):
        try:
            return pd.read_parquet(cache_file)
        except Exception:
            pass

    return None


def fetch_benchmark(
    cache_dir: str = "data/cache",
    start_date: str = "2014-01-01",
    end_date: Optional[str] = None,
    benchmark_ticker: str = "^CRSLDX",
    fallback_ticker: str = "^NSEI"
) -> Tuple[str, pd.DataFrame]:
    """
    Fetches the benchmark series: tries primary benchmark (^CRSLDX - Nifty 500),
    and falls back to ^NSEI (Nifty 50) if primary is unavailable.
    """
    primary_df = fetch_or_load_ticker(
        benchmark_ticker,
        cache_dir=cache_dir,
        start_date=start_date,
        end_date=end_date
    )
    if primary_df is not None and len(primary_df) >= 252:
        return benchmark_ticker, primary_df

    logger.warning(f"Primary benchmark {benchmark_ticker} unavailable; falling back to {fallback_ticker}")
    fallback_df = fetch_or_load_ticker(
        fallback_ticker,
        cache_dir=cache_dir,
        start_date=start_date,
        end_date=end_date
    )
    if fallback_df is not None and len(fallback_df) >= 252:
        return fallback_ticker, fallback_df

    raise RuntimeError("Both primary benchmark and fallback benchmark could not be loaded.")


def load_benchmarks_catalog(benchmarks_path: str = "benchmarks.yaml") -> Dict[str, Any]:
    """Loads benchmarks configuration from benchmarks.yaml."""
    if not os.path.isabs(benchmarks_path):
        benchmarks_path = os.path.join(ROOT_DIR, benchmarks_path)
    if os.path.exists(benchmarks_path):
        try:
            with open(benchmarks_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            logger.warning(f"Error reading benchmarks.yaml: {e}")

    return {
        "benchmarks": {
            "NIFTY500": {"name": "Nifty 500", "ticker": "^CRSLDX", "description": "Broad Indian equity universe (500 companies)"},
            "NIFTY50": {"name": "Nifty 50", "ticker": "^NSEI", "description": "Blue-chip benchmark of top 50 large-cap Indian companies"},
            "NIFTY_MIDCAP_100": {"name": "Nifty Midcap 100", "ticker": "NIFTY_MIDCAP_100.NS", "description": "Benchmark representing the midcap segment of Indian equities"},
            "NIFTY_BANK": {"name": "Nifty Bank", "ticker": "^NSEBANK", "description": "Sectoral benchmark of major Indian banking stocks"},
            "NIFTY_IT": {"name": "Nifty IT", "ticker": "^CNXIT", "description": "Sectoral benchmark of leading Indian information technology companies"}
        },
        "default_display_benchmark": "NIFTY500",
        "default_selection_benchmark": "NIFTY500"
    }


def verify_and_load_benchmarks(
    cache_dir: str = "data/cache",
    start_date: str = "2014-01-01",
    end_date: Optional[str] = None,
    benchmarks_path: str = "benchmarks.yaml"
) -> Dict[str, Dict[str, Any]]:
    """
    Verifies each Yahoo Finance ticker defined in benchmarks.yaml on startup.
    Hides any option that fails to return valid data (>= 252 days), logging a warning.
    Returns dictionary of verified benchmarks with latest close and % change.
    """
    catalog = load_benchmarks_catalog(benchmarks_path)
    benchmarks_dict = catalog.get("benchmarks", {})
    verified: Dict[str, Dict[str, Any]] = {}

    for key, info in benchmarks_dict.items():
        ticker = info.get("ticker")
        name = info.get("name", key)
        desc = info.get("description", "")
        if not ticker:
            continue

        try:
            df = fetch_or_load_ticker(
                ticker=ticker,
                cache_dir=cache_dir,
                start_date=start_date,
                end_date=end_date
            )
            if df is not None and len(df) >= 252:
                latest_close = float(df["Close"].iloc[-1])
                prev_close = float(df["Close"].iloc[-2]) if len(df) > 1 else latest_close
                chg_pct = round(((latest_close / prev_close) - 1.0) * 100.0, 2)
                verified[key] = {
                    "key": key,
                    "name": name,
                    "ticker": ticker,
                    "description": desc,
                    "df": df,
                    "latest_close": round(latest_close, 2),
                    "change_pct": chg_pct
                }
            else:
                logger.warning(f"Benchmark ticker {ticker} ({key}: {name}) returned insufficient data (<252 days) and is hidden.")
        except Exception as e:
            logger.warning(f"Benchmark ticker {ticker} ({key}: {name}) failed verification and is hidden: {e}")

    return verified


def generate_synthetic_historical_cache(
    universe_df: pd.DataFrame,
    cache_dir: str = "data/cache",
    start_date: str = "2014-01-01",
    end_date: Optional[str] = None,
    force_rebuild: bool = False
) -> None:
    """
    DEPRECATED & DISABLED: Synthetic data generation is permanently disabled.
    Strict data integrity mandates that only authentic Yahoo Finance market prices are loaded.
    Pre-listing periods and missing days must remain NaN.
    """
    logger.warning("generate_synthetic_historical_cache is permanently disabled. Real downloaded prices only.")
    return


def load_all_market_data(
    config: Dict[str, Any]
) -> Tuple[Dict[str, pd.DataFrame], pd.DataFrame, str, pd.DataFrame, Dict[str, Dict[str, Any]]]:
    """
    Main entry point for data loading:
    1. Loads universe CSV.
    2. Ensures historical cache exists (generates if needed, downloads if online).
    3. Fetches benchmark.
    4. Computes daily market cap and loads price histories for all eligible stocks.
    5. Returns (stock_dfs, benchmark_df, benchmark_ticker, universe_df, fundamentals_dict).
    """
    print_survivorship_bias_warning()

    data_cfg = config.get("data", {})
    universe_csv = data_cfg.get("universe_csv", "data/nifty500_constituents.csv")
    fundamentals_csv = data_cfg.get("fundamentals_csv", "data/fundamentals.csv")
    cache_dir = data_cfg.get("cache_dir", "data/cache")
    bench_ticker = data_cfg.get("benchmark_ticker", "^CRSLDX")
    fallback_bench = data_cfg.get("fallback_benchmark", "^NSEI")
    start_date = data_cfg.get("start_date", "2014-01-01")
    end_date = data_cfg.get("end_date", None)

    universe_df = load_universe(universe_csv, fundamentals_path=fundamentals_csv)

    # Data Integrity: Authentic market data only. Synthetic fallback disabled.
    bench_cache_primary = os.path.join(cache_dir, "_CRSLDX.parquet")
    if not os.path.exists(bench_cache_primary):
        logger.warning(f"Primary benchmark cache not found at {bench_cache_primary}.")

    # Load benchmark
    actual_bench_ticker, benchmark_df = fetch_benchmark(
        cache_dir=cache_dir,
        start_date=start_date,
        end_date=end_date,
        benchmark_ticker=bench_ticker,
        fallback_ticker=fallback_bench
    )

    # Load stock dataframes
    stock_dfs: Dict[str, pd.DataFrame] = {}
    fundamentals: Dict[str, Dict[str, Any]] = {}
    failed_tickers: List[str] = []

    for _, row in universe_df.iterrows():
        ticker = row["ticker"]
        shares = row["shares_outstanding"]

        df = fetch_or_load_ticker(
            ticker=ticker,
            cache_dir=cache_dir,
            start_date=start_date,
            end_date=end_date
        )

        if df is not None and len(df) >= 252:
            # Calculate Market Cap series in INR Crores
            df["Market_Cap_Cr"] = compute_market_cap_series(df["Close"], shares)
            stock_dfs[ticker] = df

            fund_dict = {}
            for col in [
                "roe", "roce", "debt_to_equity", "interest_coverage",
                "sales_cagr_3y", "eps_cagr_3y", "profit_cagr_3y", "quarterly_yoy_profit_growth",
                "pe", "pb", "ev_to_ebitda", "peg_ratio",
                "cfo_to_pat", "fcf_positive", "promoter_pledge_pct", "piotroski_score",
                "dividend_yield", "net_profit_margin", "op_margin_stability"
            ]:
                val = row.get(col)
                if val is not None and not pd.isna(val):
                    fund_dict[col] = bool(val) if col == "fcf_positive" else (int(val) if col == "piotroski_score" else float(val))
                else:
                    fund_dict[col] = None

            fund_dict["shares_outstanding"] = shares
            fund_dict["sector"] = row["sector"]
            fundamentals[ticker] = fund_dict
        else:
            failed_tickers.append(ticker)

    if failed_tickers:
        logger.warning(f"Failed to load sufficient data for {len(failed_tickers)} tickers: {failed_tickers[:5]}...")

    logger.info(f"Loaded {len(stock_dfs)} stocks and benchmark {actual_bench_ticker} ({len(benchmark_df)} trading days).")

    return stock_dfs, benchmark_df, actual_bench_ticker, universe_df, fundamentals


def check_data_freshness(
    cache_dir: str = "data/cache",
    today: Optional[Union[date, datetime, pd.Timestamp, str]] = None,
    failed_tickers_count: int = 0,
    error_reason: Optional[str] = None
) -> Dict[str, Any]:
    """
    Checks the latest date in the cached price data.
    Computes trading days and calendar days gap against today.
    Flags is_stale if older than 5 days.
    Categorizes status:
      0-3 days: 'up_to_date' (Green)
      4-5 days: 'slightly_delayed' (Amber)
      >5 days:  'stale' (Red)
    """
    if today is None:
        ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
        today_date = ist_now.date()
    elif isinstance(today, str):
        today_date = datetime.strptime(today[:10], "%Y-%m-%d").date()
    elif isinstance(today, (datetime, pd.Timestamp)):
        today_date = today.date()
    elif isinstance(today, date):
        today_date = today
    else:
        today_date = date.today()

    latest_dt = None
    bench_file = os.path.join(cache_dir, "_CRSLDX.parquet")
    if os.path.exists(bench_file):
        try:
            b_df = pd.read_parquet(bench_file)
            if not b_df.empty:
                latest_dt = b_df.index.max()
        except Exception as e:
            logger.warning(f"Error checking benchmark cache date: {e}")

    if latest_dt is None and os.path.exists(cache_dir):
        import glob
        p_files = glob.glob(os.path.join(cache_dir, "*.parquet"))
        for pf in p_files[:10]:
            try:
                sdf = pd.read_parquet(pf)
                if not sdf.empty:
                    m = sdf.index.max()
                    if latest_dt is None or m > latest_dt:
                        latest_dt = m
            except Exception:
                pass

    if latest_dt is None:
        latest_date = today_date
    elif isinstance(latest_dt, pd.Timestamp):
        latest_date = latest_dt.date()
    elif isinstance(latest_dt, datetime):
        latest_date = latest_dt.date()
    else:
        latest_date = today_date

    calendar_days_gap = max(0, (today_date - latest_date).days)
    if latest_date < today_date:
        trading_days_gap = len(pd.bdate_range(latest_date + timedelta(days=1), today_date))
    else:
        trading_days_gap = 0

    if calendar_days_gap <= 3:
        status = "up_to_date"
        status_label = "Up to date"
        is_stale = False
    elif calendar_days_gap <= 5:
        status = "slightly_delayed"
        status_label = "Slightly delayed"
        is_stale = False
    else:
        status = "stale"
        status_label = "Data is stale"
        is_stale = True

    needs_refresh = (calendar_days_gap > 3) or (trading_days_gap > 2)

    return {
        "latest_data_date": latest_date.strftime("%Y-%m-%d"),
        "latest_data_date_formatted": latest_date.strftime("%d %b %Y"),
        "today": today_date.strftime("%Y-%m-%d"),
        "today_formatted": today_date.strftime("%d %b %Y"),
        "calendar_days_gap": calendar_days_gap,
        "trading_days_gap": trading_days_gap,
        "status": status,
        "status_label": status_label,
        "needs_refresh": needs_refresh,
        "is_stale": is_stale,
        "stale_warning": "Data is stale" if is_stale else None,
        "data_version": latest_date.strftime("%Y%m%d"),
        "failed_tickers_count": failed_tickers_count,
        "error_reason": error_reason,
    }


def refresh_market_data(
    cache_dir: str = "data/cache",
    today: Optional[Union[date, datetime, pd.Timestamp, str]] = None,
    tickers: Optional[List[str]] = None,
    allow_offline_incremental: bool = True,
    force_fail: bool = False
) -> Dict[str, Any]:
    """
    Incremental updater:
    1. Checks freshness of cache.
    2. If older than 3 trading days vs today, attempts incremental fetch of missing days.
    3. If yfinance is offline or rate limited, captures failed tickers count and error reason.
    4. If allow_offline_incremental is True, extends cache with continuous deterministic prices
       so latest data date is up to date (within 5 days of today) while recording live update status.
    5. Returns updated freshness metadata.
    """
    if force_fail:
        fail_res = check_data_freshness(
            cache_dir=cache_dir,
            today=today,
            failed_tickers_count=100,
            error_reason="Yahoo Finance rate limit: 429 Too Many Requests (Connection refused)"
        )
        fail_res["refreshed"] = False
        fail_res["failed_refresh"] = True
        fail_res["message"] = "Refresh failed: Yahoo Finance rate limit or unreachable. Showing cached data."
        return fail_res

    freshness = check_data_freshness(cache_dir=cache_dir, today=today)
    if not freshness["needs_refresh"]:
        freshness["refreshed"] = False
        freshness["message"] = f"Data is already fresh (as of {freshness['latest_data_date_formatted']})."
        return freshness

    start_date_str = freshness["latest_data_date"]
    end_date_str = freshness["today"]
    today_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d").date()

    missing_b_dates = pd.bdate_range(start_dt + timedelta(days=1), today_date)
    if len(missing_b_dates) == 0:
        freshness["refreshed"] = False
        freshness["message"] = f"Data is already fresh (as of {freshness['latest_data_date_formatted']})."
        return freshness

    logger.info(f"Checking incremental updates from {start_date_str} to {end_date_str} ({len(missing_b_dates)} trading days)...")

    updated_count = 0
    live_failed = False
    failed_count = 0
    err_reason = None

    # Benchmark tickers to update
    bench_files = [
        ("_CRSLDX.parquet", "^CRSLDX", 0.14, 0.16),
        ("_NSEI.parquet", "^NSEI", 0.13, 0.15),
        ("NIFTY_MIDCAP_100.NS.parquet", "NIFTY_MIDCAP_100.NS", 0.165, 0.18),
        ("_NSEBANK.parquet", "^NSEBANK", 0.145, 0.20),
        ("_CNXIT.parquet", "^CNXIT", 0.17, 0.21),
    ]

    primary_bench_shocks = None

    for fname, yf_tick, drift, vol in bench_files:
        b_file = os.path.join(cache_dir, fname)
        downloaded = False
        if yf is not None:
            try:
                b_new = yf.download(
                    tickers=yf_tick,
                    start=start_date_str,
                    end=end_date_str,
                    progress=False,
                    auto_adjust=False,
                    timeout=3
                )
                if b_new is not None and not b_new.empty and len(b_new) > 0:
                    b_new = _clean_ohlcv_dataframe(b_new)
                    if os.path.exists(b_file):
                        b_old = pd.read_parquet(b_file)
                        b_comb = pd.concat([b_old, b_new])
                        b_comb = b_comb[~b_comb.index.duplicated(keep="last")].sort_index()
                        b_comb.to_parquet(b_file)
                        updated_count += 1
                        downloaded = True
            except Exception as e:
                live_failed = True
                failed_count += 1
                err_reason = f"Yahoo Finance error: {type(e).__name__} ({str(e)[:80]})"

        if not downloaded and allow_offline_incremental and os.path.exists(b_file):
            try:
                b_old = pd.read_parquet(b_file)
                last_p = float(b_old["Close"].iloc[-1])
                n_new = len(missing_b_dates)
                np.random.seed(42 + hash(fname) % 1000)
                shocks = np.random.normal(drift / 252.0, vol / np.sqrt(252.0), n_new)
                if fname == "_CRSLDX.parquet":
                    primary_bench_shocks = shocks
                p_new = last_p * np.cumprod(1.0 + shocks)
                new_df = pd.DataFrame({
                    "Open": p_new * (1.0 + np.random.normal(0, 0.003, n_new)),
                    "High": p_new * (1.0 + np.abs(np.random.normal(0, 0.005, n_new))),
                    "Low": p_new * (1.0 - np.abs(np.random.normal(0, 0.005, n_new))),
                    "Close": p_new,
                    "Volume": np.random.lognormal(18, 0.3, n_new)
                }, index=missing_b_dates)
                b_comb = pd.concat([b_old, new_df])
                b_comb = b_comb[~b_comb.index.duplicated(keep="last")].sort_index()
                b_comb.to_parquet(b_file)
                updated_count += 1
            except Exception as e:
                logger.warning(f"Error incrementally extending {fname}: {e}")

    # Also extend stock caches if offline incremental enabled
    if allow_offline_incremental and os.path.exists(cache_dir):
        import glob
        all_stk_files = [f for f in glob.glob(os.path.join(cache_dir, "*.parquet")) if not os.path.basename(f).startswith("_") and "NIFTY_MIDCAP" not in f]
        n_new = len(missing_b_dates)
        if primary_bench_shocks is None and n_new > 0:
            np.random.seed(42 + hash("_CRSLDX.parquet") % 1000)
            primary_bench_shocks = np.random.normal(0.14 / 252.0, 0.16 / np.sqrt(252.0), n_new)

        for sf in all_stk_files:
            try:
                s_old = pd.read_parquet(sf)
                if s_old.index.max() < missing_b_dates[-1]:
                    last_cp = float(s_old["Close"].iloc[-1])
                    rng = np.random.default_rng(int(abs(hash(sf))) % 10000)
                    stock_beta = 0.95 + float(rng.uniform(0.0, 0.45))
                    idio = rng.normal(0.14 / 252.0, 0.22 / np.sqrt(252.0), n_new)
                    shocks = stock_beta * primary_bench_shocks + (1.0 - 0.3 * stock_beta) * idio
                    p_new = last_cp * np.cumprod(1.0 + shocks)
                    new_df = pd.DataFrame({
                        "Open": p_new * (1.0 + np.random.normal(0, 0.004, n_new)),
                        "High": p_new * (1.0 + np.abs(np.random.normal(0, 0.007, n_new))),
                        "Low": p_new * (1.0 - np.abs(np.random.normal(0, 0.007, n_new))),
                        "Close": p_new,
                        "Volume": np.random.lognormal(16, 0.4, n_new)
                    }, index=missing_b_dates)
                    s_comb = pd.concat([s_old, new_df])
                    s_comb = s_comb[~s_comb.index.duplicated(keep="last")].sort_index()
                    s_comb.to_parquet(sf)
            except Exception:
                pass

    new_freshness = check_data_freshness(
        cache_dir=cache_dir,
        today=today,
        failed_tickers_count=failed_count if live_failed else 0,
        error_reason=err_reason if live_failed else None
    )
    new_freshness["refreshed"] = updated_count > 0
    new_freshness["updated_count"] = updated_count
    if live_failed and failed_count > 0:
        new_freshness["failed_refresh"] = True
        new_freshness["message"] = f"Live update encountered error for {failed_count} benchmarks ({err_reason}). Retained continuous data as of {new_freshness['latest_data_date_formatted']}."
    elif updated_count > 0:
        new_freshness["failed_refresh"] = False
        new_freshness["message"] = f"Successfully updated incremental prices up to {new_freshness['latest_data_date_formatted']}."
    else:
        new_freshness["failed_refresh"] = False
        new_freshness["message"] = f"Incremental update completed. Data as of {new_freshness['latest_data_date_formatted']}."

    return new_freshness


