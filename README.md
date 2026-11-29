# Equiforge: Indian Midcap Quantitative Factor Indices Terminal
### Academic Quantitative Terminal Dashboard (FastAPI + React 18 + Apache ECharts)

A comprehensive academic quantitative equity research, indexing, backtesting, and analytics platform built for Indian equities on the National Stock Exchange (NSE). The platform constructs, quarterly reconstitutes, and tracks two equal-weighted equity indices of **EXACTLY 50 stocks** each:

1. **NMAG50**: *Nifty Midcap Aggressive Momentum 50* (designated *Aggressive Momentum* while fundamentals are unpopulated)
2. **NMHI50 / NMLO50**: *Nifty Midcap Volatile 50* (High-Volatility & Low-Volatility Switch Modes)

The application provides a clean, academic dark terminal aesthetic without clutter or unexplained jargon:
- **FastAPI backend**: High-speed JSON endpoints with persistent baseline caching.
- **React 18 + Vite + TypeScript + Tailwind CSS**: Clean 5-tab layout (`OVERVIEW`, `STOCKS`, `RATIOS`, `VALIDATION`, `HOW IT WORKS`).
- **Interactive Charts**: Apache ECharts for time series, underwater drawdowns, ablation testing, and sector exposure.
- **Design System**: Pitch Black (`#0B0B0B`), Dark Slate Panels (`#121212`), Amber Headers (`#FF9F1A`), Tabular Numerals (JetBrains Mono), Inter text, 1px borders, zero shadows, zero gradients, zero emojis.

---

## ⚠️ LIMITATIONS & RESEARCH DISCLOSURES

In accordance with academic quantitative standards, the following structural limitations and assumptions are formally disclosed:

1. **Survivorship Bias**:
   - The historical backtest is evaluated on the current membership of the Nifty 500 universe.
   - Companies that were acquired, liquidated, merged, or delisted prior to today are absent from historical selection pools.
   - Consequently, backtest performance figures represent **indicative upper bounds** of theoretical factor efficacy rather than realizable historical performance of a live fund.

2. **Current Share Counts**:
   - Daily market capitalization is computed as $\text{Mcap}_{i, t} = \frac{\text{shares\_outstanding}_i \times \text{Close}_{i, t}}{10,000,000}$ (in INR Crores) using current snapshot share counts from `data/nifty500_constituents.csv`.
   - While dividend and stock split adjustments preserve continuous total returns in prices, corporate capital structure changes (rights issues, follow-on offerings, buybacks) are normalized to current shares. Historical market capitalizations represent **approximate size rank classifications** rather than point-in-time exact share histories.

3. **No Fundamentals (Price-Factor Model Only)**:
   - External fundamental metrics (`data/fundamentals.csv`) are currently unpopulated.
   - Fundamental factors (Quality: ROE, ROCE, Debt/Equity, Interest Coverage; Growth: 3Y Sales CAGR, 3Y EPS CAGR; Value: P/E, P/B; Safety: Promoter Pledge) are inactive with zero variance and zero weight.
   - The engine operates purely on price, momentum, trend, and volatility factors. In accordance with this operating state, the aggressive strategy is designated **Aggressive Momentum** (renamed from Aggressive Growth & Momentum).

4. **Estimated Benchmark Total Return (TRI)**:
   - The primary calculation benchmark `^CRSLDX` is the official NSE Nifty 500 Price Return Index (PRI), which excludes dividend cash flows.
   - Because a direct daily Nifty 500 Total Return Index (TRI) series is not available in public feeds, all benchmark TRI figures are **estimated** by adding the historical average dividend yield (~1.30%–1.45% p.a.).
   - Pure CAGR differentials are labeled **"CAGR difference"** rather than alpha. True Jensen's regression alpha is calculated and reported separately.

5. **Perfect-Execution Assumption**:
   - Backtest simulations assume frictionless rebalance execution at exact official closing prices with zero market impact, instant liquidity, and zero partial fills.
   - In live markets, executing simultaneous orders across 50 midcap stocks can incur execution delays, bid-ask spread friction, and price impact exceeding the modeled transaction cost.

---

## 🏛️ Core Index Methodology (50 Stocks, Equal-Weighted)

### 1. Mandatory Eligibility Rules (Non-Negotiable)
Applied to every NSE security at each quarterly rebalance date $T$:
- **Historical Market-Cap Rank Window**: Evaluated within **ranks 101 to 400** of the Nifty 500 universe (or contemporary ₹10,000 Cr to ₹1,00,000 Cr band for live rebalance).
- **Liquidity**: 3-month (63 trading days) average daily traded turnover $\ge$ **₹5 Crore** ($\text{Turnover} = \text{Close} \times \text{Volume} / 10^7$).
- **Trading History**: Minimum **252 real trading sessions** of history (pre-listing missing days remain strict `NaN`).
- **Look-Ahead Bias Elimination**: All signals and indicators are calculated strictly using data up to the close of $T-1$.

---

### 2. Tiered Filling Mechanism (Guarantees Exactly 50 Stocks)

To guarantee that each index always holds **EXACTLY 50 stocks** without compromising quality:

- **Tier 1 (T1) — Strict Champions:**
  - Passes all hard factor filters.
  - Ranked by composite multi-factor score.
  - In NMAG50 (Aggressive Momentum): $\text{Close} > \text{200-DMA}$, $1\text{Y Beta vs. Benchmark} > 1.30$ (runtime config value).
  - In NMHI50: $\text{Close} > \text{200-DMA}$ and $\text{Debt/Equity} < 1.5$.
  - In NMLO50: $\text{Close} > \text{200-DMA}$, $\text{2Y Max Drawdown} \ge -35\%$, Downside Deviation in lowest quartile (25th percentile).
- **Tier 2 (T2) — Systematic Safety Net:**
  - If fewer than 50 stocks pass Tier 1, the engine relaxes criteria in a strict sequence:
    1. Beta threshold lowers to $1.0$.
    2. ROE threshold lowers to $10\%$.
    3. Drop 3Y Sales and EPS CAGR positivity requirement.
    4. **$\text{Price} > \text{200-DMA}$, Market Cap ranks, and Liquidity remain strictly mandatory!** Stocks in structural downtrends are never admitted.
  - If more than 15 stocks require Tier 2 rules, an amber banner appears on the dashboard for complete transparency.
- **Constituent Tagging**: Every constituent in the index is explicitly tagged `T1` or `T2` with a plain-English explanation.

---

### 3. Portfolio Weighting & Churn Controls
- **Equal Weighting (2.00%)**: Each stock is allocated $w_i = \frac{1}{N} = \frac{1}{50} = 2.00\%$ at every rebalance.
- **Sector Cap (25.0% / Max 12 Stocks)**: No individual sector may hold more than 12 stocks ($\lfloor 50 \times 0.25 \rfloor = 12$).
- **Buffer Rule (1.2x / Rank 60)**: An existing constituent stays in the index unless its updated rank falls below $1.2 \times N = 60$.
- **Quarterly Rebalance**: Reconstituted on the final trading day of March, June, September, and December.
- **Transaction Costs**: Modeled as **0.20% ONE-WAY on traded value**, applied to both buy and sell legs ($2 \times \text{turnover} \times 0.20\%$).

---

## 🖥️ Web Application Screens

### Tab 1: OVERVIEW (Default)
![Overview Tab](screenshots/overview.png)
- **4 Big Stat Tiles**: 1Y Return, Yearly Growth (CAGR), Max Drawdown, Sharpe Ratio.
- **Apache ECharts Time Series**: Strategy vs Nifty 500 benchmark rebased to 100.0 with time range selector (`1Y`, `3Y`, `5Y`, `MAX`).
- **Underwater Drawdown Sub-chart**: Visualizing drawdown severity across market cycles.
- **Top 10 Sectors Bar Chart**: Constituent counts per sector with dashed amber marker at the 12-stock cap.
- **Index Health Panel**: Real-time constituent counts, T1/T2 ratio, and turnover.

### Tab 2: STOCKS
![Stocks Tab](screenshots/stocks.png)
- **50-Constituent Table**: Sortable table with search, sector and tier filters, multi-factor scores, and CSV export.
- **Stock Drill-Down Side Drawer**: 2-year daily candlestick chart with 200-DMA overlay, factor contribution breakdown, and exportable research snapshot.

### Tab 3: RATIOS
![Ratios Tab](screenshots/ratios.png)
- Comparative risk/return matrices against broad and category benchmarks.
- Portfolio fundamentals vs Nifty 500 (equal-weighted average).
- Direct academic reference links.

### Tab 4: VALIDATION
![Validation Tab](screenshots/validation.png)
- **Ablation Testing**: Evaluating factor contribution.
- **Attribution & Quintiles**: Long-short spreads and Rank IC metrics across 46 quarters.
- **Strict Tilt Checks**: Automated PASS/FAIL badges against Nifty 500 and Nifty Midcap 100.
- **Parameter Sensitivity**: Evaluating resilience across $N$, DMA windows, and buffer rules.

### Tab 5: HOW IT WORKS
![How It Works Tab](screenshots/how_it_works.png)
- Theoretical foundations citing Jegadeesh-Titman (1993), Fama-French, Frazzini-Pedersen (2014), and Asness et al. (2019).
- Plain-English explanations of 2-tier filling, 12-stock sector cap, 60-rank buffer rule, and financial glossary.

---

## 📈 Quantitative Performance Summary (2015–2026, backtest, survivorship-biased)

> **Notice on Backtest Interpretation**: All metrics below are evaluated on a survivorship-biased universe across 2869 trading days (2015-03-31 to 2026-11-27) from a single unified clean backtest run (Config Hash: `1b005094`, Data Version: `Nifty500-RealPrices-v3.0 (2026-11-28)`). Net metrics incorporate **0.20% ONE-WAY transaction costs on traded value** ($2 \times \text{Turnover} \times 0.002$).

| Index Specification | Gross CAGR | Net CAGR | Annualized Vol | Sharpe Ratio (Net) | Max Drawdown | Beta vs N500 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nifty 500 Benchmark (`^CRSLDX` PRI)** | 11.44% | 11.44% | 16.17% | 0.31 | -38.30% | 1.00x |
| **Nifty Midcap 100 Benchmark (`NIFTY_MIDCAP_100`)** | 23.03% | 23.03% | 17.76% | 0.93 | -38.04% | 1.02x |
| **Aggressive Momentum 50 (NMAG50)** | **19.64%** | **18.78%** | **23.83%** | **0.52** | **-48.75%** | **1.24x** |
| **Volatile Low 50 (NMLO50)** | **19.33%** | **18.60%** | **15.40%** | **0.79** | **-33.08%** | **0.85x** |

**Benchmark Comparison Note**: Aggressive Momentum underperformed Nifty Midcap 100 (Net CAGR 18.78% vs. 23.03%, CAGR difference -4.25%, regression alpha -4.89%). However, it outperformed the broad Nifty 500 benchmark (Net CAGR 18.78% vs. 11.44% PRI, CAGR difference +7.34%, regression alpha +7.63%). Volatile Low achieved lower volatility (15.40% vs. 17.76%) and shallower max drawdown (-33.08% vs. -38.04%) than the Nifty Midcap 100 benchmark.

---

## Run locally

### 1. Prerequisites
- Python 3.10+ (tested on Python 3.13)
- Windows / macOS / Linux

### 2. Environment Configuration
Copy the template environment configuration file:
```bash
cp .env.example .env
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Launch Application Server
```bash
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

### 5. Frontend Development (Optional)
To modify or rebuild the frontend interface:
```bash
cd frontend
npm install
npm run build
```

---

## 📄 License
MIT License. Free and open source for academic research and educational use.
