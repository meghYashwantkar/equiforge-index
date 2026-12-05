# Equiforge: rules-based equal-weight index engine for Indian midcaps

Author: Megh Yashwantkar | B.Tech (Computer Science), Savitribai Phule Pune University | December 2026

Independent academic project. Not investment advice. Not affiliated with NSE or any index provider.

**Live demo:** https://meghYashwantkar.github.io/equiforge-index/

![Equiforge Overview Tab](screenshots/overview.png)

## What this is

Equiforge is an automated stock-picking rulebook that selects 50 medium-sized Indian companies every quarter using only historical share prices, trading volume, and simple trend rules. Each chosen company receives an equal 2.00% share of the portfolio, with limits on how many stocks can come from any single industry. The engine simulates how three 50-stock indices (**Equiforge Aggressive 50**, **Equiforge Volatility 50 (High)**, and **Equiforge Volatility 50 (Low)**) would have performed from 2015-03-31 to 2026-11-27 after trading costs and displays the results in an interactive web dashboard.

## Key findings

*All metrics come from one unified backtest run (2015-03-31 to 2026-11-27, 2869 trading days, 47 quarterly rebalances; Config Hash `bb6218b1`, Data Version `Nifty500-RealPrices-v3.0 (2026-11-28)`).*

- **Beat Nifty 500:** Equiforge Aggressive 50 (`NMAG50`) delivered **18.78%** net annual growth (CAGR) and Equiforge Volatility 50 (Low) (`NMLO50`) delivered **18.60%**, both ahead of the broad Nifty 500 Price Return Index (**11.44%** PRI; estimated ~**12.89%** including dividends), while Equiforge Volatility 50 (Low) also reduced risk (volatility **15.40%** vs. **16.17%**).
- **Did not clearly beat Nifty Midcap 100:** Equiforge Aggressive 50 underperformed the Nifty Midcap 100 index (**18.78%** vs. **23.03%**, CAGR difference **-4.25%**, regression alpha **-4.89%**), while Equiforge Volatility 50 (Low) paired lower risk with lower total return (**-4.43%** CAGR difference, smoother **-33.08%** max drawdown vs. **-38.04%**).
- **Alpha statistically weak except Equiforge Volatility 50 (Low) vs Nifty 500:** Only Equiforge Volatility 50 (Low) vs. Nifty 500 achieved statistically significant regression alpha at the 5% level (**+7.95%**, $t = +3.78$, $p = 0.0002$); alphas for Equiforge Aggressive 50 vs. Nifty 500 ($p = 0.0528$), Equiforge Aggressive 50 vs. Nifty Midcap 100 ($p = 0.0782$), and Equiforge Volatility 50 (Low) vs. Nifty Midcap 100 ($p = 0.9569$) were **not** significant.
- **Momentum signal statistically significant:** Across 46 historical quarters on ranks 101–400, 12-1 month price momentum ranked winners (**+6.84%** avg Q5 return) ahead of losers (**+2.72%** avg Q1 return; **+4.12%** spread, strictly monotonic $Q1 < Q2 < Q3 < Q4 < Q5$) with mean Rank IC **+0.0709** and **$t$-stat = +3.08** ($p = 0.00350$).

| Strategy / Benchmark (Backtest, survivorship-biased) | Gross CAGR | Net CAGR | Annualized Vol | Sharpe (Net) | Max Drawdown |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Nifty 500 (`^CRSLDX` PRI)** | 11.44% | 11.44% | 16.17% | 0.31 | -38.30% |
| **Nifty Midcap 100 (`NIFTY_MIDCAP_100`)** | 23.03% | 23.03% | 17.76% | 0.93 | -38.04% |
| **Equiforge Aggressive 50 (`NMAG50`)** | **19.64%** | **18.78%** | **23.83%** | **0.52** | **-48.75%** |
| **Equiforge Volatility 50 (High) (`NMHI50`)** | **17.02%** | **16.20%** | **24.28%** | **0.40** | **-55.75%** |
| **Equiforge Volatility 50 (Low) (`NMLO50`)** | **19.33%** | **18.60%** | **15.40%** | **0.79** | **-33.08%** |

### Interactive Dashboard Tabs

| Tab | What it shows | Screenshot |
| :--- | :--- | :--- |
| **OVERVIEW** | Rebased growth curve, underwater drawdowns, top 10 sector cap bars, T1/T2 health | ![Overview](screenshots/overview.png) |
| **STOCKS** | 50-stock holdings table, search, sorting, CSV download, Screener.in links, candlestick drawer | ![Stocks](screenshots/stocks.png) |
| **RATIOS** | Risk/return ratios vs chosen benchmark + educational reference links | ![Ratios](screenshots/ratios.png) |
| **VALIDATION** | Multi-strategy comparison, tilt hypothesis tests, sensitivity matrix | ![Validation](screenshots/validation.png) |
| **HOW IT WORKS** | Title, author, academic abstract, plain-English rules, and research citations | ![How It Works](screenshots/how_it_works.png) |

## What I built / what I learned

- **Data bugs found and fixed:** Audited cached equity price files and discovered corrupted constant/placeholder entries (`5.00`) and synthetic pre-listing back-filled rows for recent IPOs (Paytm, Nykaa, Zomato, Swiggy, Ola Electric, Hyundai). Purged placeholder rows, re-downloaded split/dividend-adjusted daily prices (`auto_adjust=True`), kept pre-listing days strictly `NaN`, and enforced at least 252 real trading days of history before eligibility. Also verified `COCHINSHIP.NS` and `BEML.NS` had zero unadjusted split drops and fixed market cap sizing to use `shares_outstanding * close` instead of a constant.
- **Overlap problem diagnosed (`N=100` to `N=50`):** Selecting 100 names from the 300-company rank 101–400 pool after a mandatory `Close > 200-DMA` filter forced heavy portfolio overlap between supposedly distinct strategies. Narrowing constituent count to **$N=50$** (2.00% equal weights) with a **1.2x buffer** (rank 60) and **25% sector cap** (max 12 stocks per sector) separated the strategies cleanly—cutting Equiforge Aggressive 50 vs. Equiforge Volatility 50 (Low) average overlap to **22.43%** (T1/T2 avg: 33.9/16.1).
- **Validation framework:** Built an end-to-end audit suite ([validation_report.md](validation_report.md) & [methodology.md](methodology.md)) covering 46-quarter quintile monotonicity and Rank IC $t$-tests, strict tilt checks against both Nifty 500 and Nifty Midcap 100, exact **0.20% one-way** transaction cost drag (**0.71%** nominal vs. **0.86%** compounded CAGR drag), and a 70/30 time split (In-Sample Net CAGR **16.04%** vs. Out-of-Sample Net CAGR **26.34%**, with **no decay observed in this sample period**).

## Limitations

1. **Survivorship bias:** Historical pools evaluate today's Nifty 500 constituents; companies delisted, acquired, or dropped before today are absent, making backtest returns indicative upper bounds.
2. **Current share counts:** Historical market capitalizations multiply current snapshot share counts (`data/nifty500_constituents.csv`) by adjusted daily prices; point-in-time historical share histories are not claimed.
3. **No fundamentals (price-factor model):** External fundamental statements (`data/fundamentals.csv`) are unpopulated, so Quality, Growth, and Value carry 0% weight and the engine runs purely on momentum, trend, and volatility signals.
4. **Estimated benchmark TRI:** `^CRSLDX` is NSE's Nifty 500 Price Return Index (excluding dividends); benchmark Total Return is estimated (~1.45% dividend yield), and simple return differences are kept distinct from Jensen's OLS regression alpha.
5. **Perfect-execution assumption:** Rebalances assume frictionless fills at closing prices with no bid-ask slippage or market impact beyond the modeled 0.20% one-way cost on traded value.

## Run locally

### Option A: Live Full-Stack App (FastAPI + React + Yahoo Finance Cache)
1. Clone the repository and copy environment settings:
   ```bash
   git clone https://github.com/meghYashwantkar/equiforge-index.git
   cd equiforge-index
   cp .env.example .env
   ```
2. Install Python dependencies and start the backend server (loads market cache and serves API + built frontend):
   ```bash
   pip install -r requirements.txt
   python server.py
   ```
3. To build static files or preview without Python backend:
   ```bash
   cd frontend
   npm install
   VITE_STATIC=true npm run build && npm run preview
   ```

### Option B: Streamlit Quantitative Terminal
```bash
streamlit run streamlit_app.py
```

## Tech stack

- **Quantitative Engine & Backtester:** Python 3, Pandas, NumPy, SciPy, PyYAML, yfinance, Parquet
- **Backend API & Static Exporter:** FastAPI, Uvicorn, Starlette TestClient (`export_static.py`)
- **Frontend Terminal:** React 18, TypeScript, Vite, Tailwind CSS, Apache ECharts
- **Secondary Research UI & CI:** Streamlit, Plotly, GitHub Actions, GitHub Pages

## Disclaimer

Independent academic project. Not investment advice. Not affiliated with NSE or any index provider. Backtest numbers use current constituent lists and current share counts and should not be treated as live fund returns.

MIT License — see [LICENSE](LICENSE).
