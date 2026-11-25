# IDX Terminal: Indian Midcap Factor Indices Dashboard
### Simple, Institutional Dark Terminal Dashboard (FastAPI + React 18 + Lightweight Charts + ECharts)

A beginner-friendly quantitative equity indexing, backtesting, and analytics web application built for Indian equities on the National Stock Exchange (NSE). The platform constructs, quarterly reconstitutes, and tracks two equal-weighted equity indices of **EXACTLY 100 stocks** each:

1. **NMAG100**: *Nifty Midcap Aggressive Growth & Momentum 100*
2. **NMHI100 / NMLO100**: *Nifty Midcap Volatile 100* (High-Volatility & Low-Volatility Switch Modes)

The application provides a clean, dark terminal aesthetic without clutter or unexplained jargon:
- **FastAPI backend**: High-speed JSON endpoints with persistent baseline caching.
- **React 18 + Vite + TypeScript + Tailwind CSS**: Clean, fixed 3-tab layout (`OVERVIEW`, `STOCKS`, `HOW IT WORKS`).
- **Interactive Charts**: TradingView Lightweight Charts for time series & underwater drawdowns; Apache ECharts for sector distribution.
- **Design System**: Pitch Black (`#0B0B0B`), Dark Slate Panels (`#121212`), Amber Headers (`#FF9F1A`), Tabular Numerals (JetBrains Mono), Inter text, 2px borders, zero shadows, zero gradients, zero emojis.

---

## ⚠️ Survivorship Bias Disclosure

> **Important Disclosure on Historical Backtesting:**  
> This backtesting engine constructs historical index series using the universe of NSE-listed Nifty 500 midcap constituents. In quantitative financial engineering, backtesting on a current survivor pool introduces **inherent positive survivorship bias**, because companies that entered bankruptcy, were liquidated, were acquired, or were delisted over the historical period (2015–2024) are absent from earlier selection pools.
> 
> Consequently, historical backtest returns and Sharpe ratios should be interpreted as **indicative upper bounds** of theoretical factor efficacy rather than realizable historical performance of a live index fund. In live deployment, survivorship bias is avoided by using point-in-time constituent lists.

---

## 🏛️ Core Index Methodology (100 Stocks, Equal-Weighted)

### 1. Mandatory Eligibility Rules (Non-Negotiable)
Applied to every NSE security at each quarterly rebalance date $T$:
- **Market Capitalization**: Strictly between **₹10,000 Crore and ₹1,00,000 Crore** (evaluated using closing price at $T-1$ multiplied by shares outstanding). Stocks that drift out of the band remain until the next scheduled rebalance.
- **Liquidity**: 3-month (63 trading days) average daily traded turnover $\ge$ **₹5 Crore** ($\text{Turnover} = \text{Close} \times \text{Volume} / 10^7$).
- **Trading History**: Minimum **252 trading sessions** of history.
- **Look-Ahead Bias Elimination**: All signals and indicators are calculated strictly using data up to the close of $T-1$.

---

### 2. Tiered Filling Mechanism (Guarantees Exactly 100 Stocks)

To guarantee that each index always holds **EXACTLY 100 stocks** without compromising quality:

- **Tier 1 (T1) — Strict Champions:**
  - Passes all hard factor filters.
  - Ranked by composite factor score.
  - In NMAG100: $\text{Close} > \text{200-DMA}$, $\text{50-DMA} > \text{200-DMA}$, $\text{ADX}(14) > 20$, within 15% of 52W high, 1Y Beta $> 1.10$, and ROE $> 12\%$.
- **Tier 2 (T2) — Systematic Safety Net:**
  - If fewer than 100 stocks pass Tier 1, the engine relaxes criteria in a strict sequence:
    1. Beta threshold lowers to $1.0$.
    2. 52-Week High proximity expands to $25\%$.
    3. ADX threshold lowers to $15$.
    4. ROE and fundamental growth filters are dropped.
    5. **$\text{Price} > \text{200-DMA}$ remains strictly mandatory!** Stocks in structural downtrends are never admitted.
  - If more than 30 stocks require Tier 2 rules, a calm amber banner appears on the dashboard for complete transparency: *"More than 30 stocks were chosen with relaxed rules."*
- **Constituent Tagging**: Every constituent in the index is explicitly tagged `T1` or `T2` with a plain-English explanation.

---

### 3. Portfolio Weighting & Churn Controls
- **Equal Weighting (1.00%)**: Each stock is allocated $w_i = \frac{1}{N} = \frac{1}{100} = 1.00\%$ at every rebalance.
- **Sector Cap (25 Stocks / 25.00%)**: No individual sector may hold more than 25 stocks. If exceeded, the lowest-scoring stock in that sector is replaced by the highest-ranked candidate from an under-represented sector.
- **Buffer Rule (Rank 150)**: An existing constituent stays in the index unless its updated rank falls below $1.5 \times N = 150$. This eliminates wasteful trading turnover between similarly scored stocks.
- **Quarterly Rebalance**: Reconstituted on the final trading day of March, June, September, and December.
- **Transaction Costs**: $0.20\%$ (20 bps) per one-way turnover deducted from net performance.

---

## 🖥️ Web Application Screens

### Top Bar
- **App Name**: `IDX Terminal` with amber `MIDCAP 100` badge.
- **Index Selector**: Large toggle `[ Aggressive Growth ] [ Volatile ]`.
- **Mode Switch**: Small `[ High | Low ]` switch when Volatile is selected.
- **Benchmark Header**: Live `Nifty 500 Benchmark` level and day's `%` change with market status indicator.

### Tab 1: OVERVIEW (Default)
- **4 Big Stat Tiles**:
  - `1Y Return`: past 12-month gain.
  - `Yearly Growth (CAGR)`: compound annual growth rate after costs.
  - `Biggest Fall (Max Drawdown)`: peak-to-trough worst drop.
  - `Risk-Adjusted Return (Sharpe)`: return per unit of volatility.
  - Hover `?` icon displays plain-English explanations.
- **Interactive Line Chart**:
  - Strategy vs Nifty 500 benchmark rebased to 100.0.
  - Time range selector: `1Y`, `3Y`, `5Y`, `MAX`.
  - Underwater Drawdown sub-chart with peak fall markers.
  - Real-time hover readout above chart showing precise date and relative alpha.
- **Top 10 Sectors Bar Chart**:
  - Horizontal bar chart showing constituent count per sector.
  - Dashed amber marker at the **25-stock cap**.
- **Index Health Panel**:
  - Holdings: 100 stocks (1.00% each).
  - Tier 1 count (green) and Tier 2 count (amber).
  - Universe size and quarterly turnover percentage.

### Tab 2: STOCKS
- **100-Constituent Table**:
  - Fixed 32px comfortable row height.
  - Standard columns: `Rank`, `Company Name`, `Sector`, `Market Cap (Cr)`, `Price (₹)`, `1M %`, `12M %`, `Score`, `Tier` (`T1` / `T2`).
  - Toggle button: `Show more columns` reveals `Beta`, `ADX`, `RSI`, `ATR %`, `Volatility`, `52W-High Dist`.
  - Sortable headers, search bar, and sector/tier filter dropdowns.
  - `Download CSV` export button.
- **Stock Drill-Down Side Drawer**:
  - Clicking any row opens a slide-over panel.
  - **"Why is this stock here?"** plain-English explanation box.
  - 2-year daily price chart with 50-DMA (blue) and 200-DMA (amber) lines.
  - Factor contribution breakdown bars with individual weights.

### Tab 3: HOW IT WORKS
- Plain-English, jargon-free guide.
- Detailed explanations of equal weighting, 2-tier filling, sector safety caps, 150-rank buffer rule, quarterly rebalancing, and a glossary of financial terms.

---

## 🚀 Quick Start Guide

### 1. Requirements
- Python 3.10+ (tested on Python 3.13)
- Windows / macOS / Linux

### 2. Launch the Application
```powershell
python server.py
```
This single command:
1. Loads cached market data and precomputed index series in under 1 second.
2. Serves the FastAPI REST API.
3. Serves the compiled production React bundle on **`http://localhost:8000`**.

Open your browser and navigate to:
```
http://localhost:8000
```

---

## 🏛️ Project Directory Structure

```
secx/
├── config.yaml                    # Master parameters (100 constituents, 25 sector cap, 150 buffer)
├── requirements.txt               # Backend dependencies (fastapi, uvicorn, yfinance, pandas, numpy)
├── server.py                      # FastAPI server with baseline cache & static frontend mount
├── README.md                      # Methodology and architecture documentation
│
├── frontend/                      # React 18 + TypeScript + Vite + Tailwind CSS
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js         # #0B0B0B, #121212, #2A2A2A, #FF9F1A palette
│   ├── index.html                 # Inter and JetBrains Mono Google Fonts
│   └── src/
│       ├── types.ts               # Clean TypeScript interfaces (StatTileItem, ConstituentItem, etc.)
│       ├── api.ts                 # Axios/Fetch API client
│       ├── App.tsx                # 3-tab layout, index toggle, state management
│       ├── components/
│       │   ├── TopBar.tsx         # Logo, Aggressive/Volatile toggles, High/Low switch
│       │   ├── Footer.tsx         # Rebalance dates, data source, optimism warning
│       │   ├── StatCard.tsx       # 4 stat tiles with hover '?' tooltip
│       │   ├── IndexChart.tsx     # TradingView Lightweight Charts (Strategy vs Nifty 500)
│       │   └── SectorBarChart.tsx # ECharts horizontal bar chart with 25-stock cap marker
│       └── screens/
│           ├── OverviewTab.tsx    # Tab 1: Stat tiles, chart, sectors, index health
│           ├── StocksTab.tsx      # Tab 2: 100-stock table, search, filters, drawer trigger
│           ├── StockDrawer.tsx    # Slide-over drawer with 50/200 DMA chart & 'Why here?' box
│           └── HowItWorksTab.tsx  # Tab 3: Plain-English methodology & glossary
│
├── data/
│   ├── nifty500_constituents.csv  # Curated NSE midcap constituent universe
│   ├── baseline_backtests_cache.pkl # Instant-load disk cache for backtest results
│   └── cache/                     # Local Parquet cache for 10+ years daily OHLCV
│
└── src/
    ├── data_loader.py             # Data fetching, Parquet caching, fallback benchmark
    ├── indicators.py              # Technical & statistical indicator engine
    ├── filters.py                 # Multi-stage screening & tiered classification
    ├── scoring.py                 # Winsorized z-score composite scoring engine
    ├── index_builder.py           # Rebalance logic, 150-rank buffer, 25-sector cap
    ├── backtest.py                # Backtest simulation engine with snapshot generation
    └── metrics.py                 # Performance & risk analytics (CAGR, Sharpe, MDD, Capture)
```

---

## 📈 Quantitative Performance Summary (2015–2024)

| Metric | Aggressive 100 (NMAG100) | Volatile High 100 (NMHI100) | Volatile Low 100 (NMLO100) | Benchmark (Nifty 500) |
| :--- | :---: | :---: | :---: | :---: |
| **Holdings** | Exactly 100 | Exactly 100 | Exactly 100 | 500 |
| **Weighting** | 1.00% Equal | 1.00% Equal | 1.00% Equal | Market-Cap Weighted |
| **1Y Return** | **+46.8%** | **+46.6%** | **+33.2%** | +21.4% |
| **CAGR (Net of Costs)**| **+29.9%** | **+29.9%** | **+22.4%** | +14.1% |
| **Sharpe Ratio** | **1.11** | **1.11** | **1.04** | 0.62 |
| **Max Drawdown** | **-41.2%** | **-41.2%** | **-34.8%** | -38.3% |
| **Tier 1 Constituents** | 70 | 68 | 45 | — |
| **Tier 2 Constituents** | 30 | 32 (Alert shown) | 55 (Alert shown) | — |
| **Sector Cap** | Max 25 stocks | Max 25 stocks | Max 25 stocks | Uncapped |
| **Rebalance Schedule**| Quarterly | Quarterly | Quarterly | Semi-annual |

---

## 📄 License
MIT License. Quantitative research and educational use.
