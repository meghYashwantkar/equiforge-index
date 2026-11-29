import os
import sys
import time
import urllib.parse
import concurrent.futures
import pandas as pd
import numpy as np
import requests

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

CACHE_DIR = os.path.join(ROOT_DIR, "data", "cache")
CSV_PATH = os.path.join(ROOT_DIR, "data", "nifty500_constituents.csv")

os.makedirs(CACHE_DIR, exist_ok=True)

# Aliases for tickers that underwent corporate symbol changes on NSE / Yahoo
TICKER_ALIASES = {
    "ZOMATO.NS": "ETERNAL.NS",
    "STRIDES.NS": "STAR.NS",
    "ROSSARI2.NS": "ROSSARI.NS",
    "PRISMCEM.NS": "PRSMJOHNSN.NS",
    "WAAREE.NS": "WAAREEENER.NS",
    "TBO-TEK.NS": "TBOTEK.NS",
    "NORTHERN.NS": "NORTHARC.NS",
    "DIFFN.NS": "DIFFUSN.NS",
    "MEGH.NS": "MOL.NS",
    "TATAMOTORS.NS": "TMCV.NS",
    "L&TFH.NS": "LTF.NS",
    "AMARAJABAT.NS": "ARE&M.NS",
    "KALPATPOWR.NS": "KPIL.NS",
    "IOBC.NS": "IOB.NS",
    "JUPITERWAG.NS": "JWL.NS",
    "JSWEGY.NS": "JSWENERGY.NS",
    "JBMAUTO.NS": "JBMA.NS",
    "FORCE.NS": "FORCEMOT.NS",
    "RAMKRSNA.NS": "RKFORGE.NS",
    "DOLAT.NS": "DOLATALGO.NS",
    "PRICOL.NS": "PRICOLLTD.NS",
    "ACTIONIND.NS": "ACE.NS",
    "GULFIOIL.NS": "GULFOILLUB.NS",
    "TALBROSENG.NS": "TALBROAUTO.NS",
    "UNITEDSPR.NS": "UNITDSPR.NS",
}

BENCHMARKS = [
    "^CRSLDX",
    "^NSEI",
    "^NSEBANK",
    "^CNXIT",
    "^NSEMDCP50",
    "NIFTY_MIDCAP_100.NS",
]

def fetch_ticker_data(ticker: str) -> dict:
    actual_ticker = TICKER_ALIASES.get(ticker, ticker)
    encoded_ticker = urllib.parse.quote(actual_ticker)
    url = f"https://query2.finance.yahoo.com/v8/finance/chart/{encoded_ticker}?period1=1388534400&period2=1795824000&interval=1d"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    for attempt in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code == 404:
                return {"ticker": ticker, "status": "NOT_FOUND", "rows": 0, "df": None, "reason": "404 Not Found on Yahoo"}
            if r.status_code != 200:
                time.sleep(0.5 * (attempt + 1))
                continue
                
            data = r.json()
            res = data.get("chart", {}).get("result")
            if not res or not res[0].get("timestamp"):
                return {"ticker": ticker, "status": "EMPTY", "rows": 0, "df": None, "reason": "Empty chart timestamps"}
                
            res = res[0]
            ts = res["timestamp"]
            quote = res["indicators"]["quote"][0]
            adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
            
            dates = pd.to_datetime(ts, unit="s").tz_localize("UTC").tz_convert("Asia/Kolkata").tz_localize(None).normalize()
            raw_close = np.array(quote.get("close"), dtype=float)
            adj_close = np.array(adj, dtype=float) if adj is not None else raw_close
            open_p = np.array(quote.get("open"), dtype=float)
            high_p = np.array(quote.get("high"), dtype=float)
            low_p = np.array(quote.get("low"), dtype=float)
            volume = np.array(quote.get("volume"), dtype=float)
            
            with np.errstate(divide="ignore", invalid="ignore"):
                ratio = np.where((raw_close != 0) & (~np.isnan(raw_close)), adj_close / raw_close, 1.0)
                ratio = np.nan_to_num(ratio, nan=1.0)
                
            df = pd.DataFrame({
                "Open": open_p * ratio,
                "High": high_p * ratio,
                "Low": low_p * ratio,
                "Close": adj_close,
                "Volume": np.nan_to_num(volume, nan=0.0)
            }, index=dates)
            
            df = df.sort_index()
            df = df[~df.index.duplicated(keep="first")]
            df = df.dropna(subset=["Close"])
            
            # Reject if less than 5 rows
            if len(df) < 5:
                return {"ticker": ticker, "status": "INSUFFICIENT", "rows": len(df), "df": None, "reason": f"Only {len(df)} rows"}
                
            return {
                "ticker": ticker,
                "status": "SUCCESS",
                "rows": len(df),
                "df": df,
                "first_date": df.index[0].strftime("%Y-%m-%d"),
                "last_date": df.index[-1].strftime("%Y-%m-%d"),
                "reason": "OK"
            }
        except Exception as e:
            if attempt == 2:
                return {"ticker": ticker, "status": "ERROR", "rows": 0, "df": None, "reason": str(e)}
            time.sleep(1.0)
            
    return {"ticker": ticker, "status": "FAILED", "rows": 0, "df": None, "reason": "Max retries exceeded"}

def main():
    print("=" * 80)
    print("REAL PRICE DATASET DOWNLOADER (Yahoo Finance API v8 / query2)")
    print("=" * 80)
    
    u_df = pd.read_csv(CSV_PATH)
    all_tickers = list(u_df["ticker"].unique())
    print(f"Loaded {len(all_tickers)} constituents from {CSV_PATH}")
    print(f"Adding {len(BENCHMARKS)} benchmark series...")
    targets = BENCHMARKS + all_tickers
    
    print(f"Beginning concurrent download of {len(targets)} instruments...")
    t0 = time.time()
    
    success_full = 0
    success_recent_ipo = 0
    failed_count = 0
    
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        future_to_ticker = {executor.submit(fetch_ticker_data, t): t for t in targets}
        for future in concurrent.futures.as_completed(future_to_ticker):
            res = future.result()
            ticker = res["ticker"]
            results.append(res)
            
            if res["status"] == "SUCCESS":
                df = res["df"]
                safe_ticker = ticker.replace("^", "_").replace(":", "_").replace("/", "_")
                cache_file = os.path.join(CACHE_DIR, f"{safe_ticker}.parquet")
                df.to_parquet(cache_file)
                
                if res["rows"] >= 252:
                    success_full += 1
                else:
                    success_recent_ipo += 1
            else:
                failed_count += 1
                print(f"  [FAILED] {ticker:15}: {res['status']} - {res['reason']}")
                
    elapsed = time.time() - t0
    print("\n" + "=" * 80)
    print(f"DOWNLOAD COMPLETE IN {elapsed:.2f}s")
    print(f"  - Valid series (>= 252 days):  {success_full}")
    print(f"  - Recent IPOs  (< 252 days):   {success_recent_ipo}")
    print(f"  - Failed / Missing Tickers:    {failed_count}")
    print("=" * 80)
    
    summary_df = pd.DataFrame([{
        "ticker": r["ticker"],
        "status": r["status"],
        "rows": r["rows"],
        "first_date": r.get("first_date", ""),
        "last_date": r.get("last_date", ""),
        "reason": r.get("reason", "")
    } for r in results])
    summary_df.to_csv("scratch/download_real_prices_summary.csv", index=False)
    
    # Save list of failed tickers
    failed_tickers = summary_df[summary_df["status"] != "SUCCESS"]
    failed_tickers.to_csv("scratch/failed_tickers.csv", index=False)
    
    recent_ipos = summary_df[(summary_df["status"] == "SUCCESS") & (summary_df["rows"] < 252)]
    recent_ipos.to_csv("scratch/recent_ipos.csv", index=False)
    
    print(f"\nFailed tickers ({len(failed_tickers)}):")
    for _, r in failed_tickers.iterrows():
        print(f"  {r['ticker']:15}: {r['reason']}")
        
    print(f"\nRecent IPOs (< 252 days) ({len(recent_ipos)}):")
    for _, r in recent_ipos.iterrows():
        print(f"  {r['ticker']:15}: {r['rows']} rows, listed {r['first_date']}")

if __name__ == "__main__":
    main()
