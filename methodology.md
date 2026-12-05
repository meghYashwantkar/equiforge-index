# Equiforge Quantitative Index Engine: Academic Index Methodology

Author: Megh Yashwantkar | B.Tech (Computer Science), Savitribai Phule Pune University | December 2026

**Config Hash**: `bb6218b1` | **Data Version**: `Nifty500-RealPrices-v3.0 (2026-11-28)`

## 1. Executive Summary & Objective
Equiforge is an academic quantitative equity research platform that designs, backtests, and validates multi-factor systematic indices on Indian equities (NSE): **Equiforge Aggressive 50** (`NMAG50`), **Equiforge Volatility 50 (High)** (`NMHI50`), and **Equiforge Volatility 50 (Low)** (`NMLO50`). The index family targets high-performing midcap equities through a transparent, rules-based, pure-function construction framework with zero discretionary overrides.

The index design pairs an academic multi-factor ranking architecture with strict structural risk controls:
- **Constituent Count**: Exactly $N = 50$ single-stock equal-weighted equities ($1/N = 2.00\%$ each).
- **Mandatory Trend Filter**: Mandatory 200-DMA trend rule (inviolable).
- **Sector Diversification Cap**: Maximum **25.0%** concentration cap (computed dynamically in code as $\lfloor 50 \times 0.25 \rfloor = 12$ stocks maximum).
- **Reconstitution Buffer Rule**: **1.2x** buffer multiplier (retaining existing constituents ranked within the top $1.2 \times 50 = 60$ candidates).
- **Transaction Costs**: Modeled as **0.20% ONE-WAY on traded value** (applied to both buy and sell legs: $2 \times \text{Turnover} \times 0.002$).
- **Active Model Nomenclature**: While fundamentals remain unpopulated, the aggressive price-factor index is designated **Equiforge Aggressive 50** (`NMAG50`).

---

## 2. Universe Selection & Dual-Regime Market Capitalization

### 2.1 The Nominal Rupee Band Problem in Historical Backtests
In contemporary market conditions (2025–2026), midcap equities in India are commonly defined as companies with nominal market capitalizations between ₹10,000 Cr and ₹100,000 Cr. However, applying a static nominal rupee threshold historically across a decade-long backtest horizon (2015–2026) introduces severe economic distortion because aggregate equity market capitalizations earlier in the sample were substantially smaller.

### 2.2 Dual-Regime Universe Architecture & Current Shares Approximation
To resolve this while preserving economic comparability, Equiforge employs a dual-regime universe filter generated directly from configuration parameters:

1. **Market Capitalization Calculation Method (`market_cap_method: current_shares`)**:
   - Daily market capitalization is computed as:
     $$\text{Mcap}_{i, t} = \frac{\text{shares\_outstanding}_i \times \text{Close}_{i, t}}{10,000,000} \quad (\text{in INR Crores})$$
   - **Methodological Limitation & Disclosure**: Share counts are loaded from `data/nifty500_constituents.csv`. Corporate actions (historical share issuances, bonuses, stock splits, buybacks) are reflected in dividend/split-adjusted prices, but historical shares outstanding are normalized to current shares. Therefore, historical market capitalizations are **approximate size representations** rather than point-in-time capital structures. Point-in-time historical market cap is not claimed.
   - **Strict Data Integrity Hurdles**: Pre-listing and missing days remain strictly `NaN` (never backfilled, forward-filled across pre-listing periods, or constant-clamped). A stock is eligible at rebalance date $t$ only if it has at least 252 real trading days of history before that date.

2. **Historical Dates (`is_historical=True`) — Market-Cap-Rank-Based Universe**:
   - All NSE-listed securities in the investable pool are evaluated on each quarterly rebalance date ($T-1$).
   - Securities must satisfy the minimum listing history hurdle ($\ge 252$ real trading days) and 3-month liquidity threshold ($\ge ₹5\text{ Cr}$ average daily traded turnover).
   - Passing candidate securities are ranked by market capitalization in descending order, selecting securities within **market-cap ranks 101 to 400**.

3. **Latest Live Rebalance (`is_historical=False`) — Nominal Rupee Band**:
   - On the current rebalance date, the engine enforces the contemporary nominal midcap band:
     $$\text{₹}10,000\text{ Cr} \le \text{Market Cap} \le \text{₹}100,000\text{ Cr}$$

---

## 3. Benchmark Choices & Basis Specification

### 3.1 Benchmark Selection Architecture
The system configures four benchmark references, maintaining **one unified midcap benchmark**:
- **Calculation / Backtest Benchmark (`benchmark_ticker: ^CRSLDX`)**: `^CRSLDX` is the NSE official Nifty 500 index. Used for beta calculation, relative strength computation, and rolling risk attribution.
- **Midcap Benchmark (`selection_benchmark: NIFTY_MIDCAP_100`)**: **Nifty Midcap 100 Index** (`NIFTY_MIDCAP_100`). Used exclusively for category-specific midcap performance comparison and secondary tilt validation.
- **Display Benchmark (`display_benchmark: NIFTY500`)**: Nifty 500 Broad Market Index. Used for macro performance comparison.
- **Fallback Benchmark (`fallback_benchmark: ^NSEI`)**: `^NSEI` (Nifty 50). Used if primary benchmark data is unavailable.

### 3.2 Index Basis Disclosure: Price Return (PRI) vs. Estimated Total Return (TRI)
- **Benchmark Basis**: `^CRSLDX` is an NSE **Price Return Index (PRI)** (2015-03-31 = 6978.14 $\rightarrow$ 2026-11-27 = 23949.35, **CAGR = 11.44%**). It does NOT reinvest dividends.
- **Strategy Basis**: The Equiforge strategy (`tri_index`, `net_index`) uses Yahoo Finance adjusted close prices (`auto_adjust=True`), which mathematically reinvests dividends and corporate actions (TRI basis).
- **Consistent Comparison & Labeling**:
  - Historical average dividend yield (~1.45% p.a.) yields an **Estimated Nifty 500 TRI CAGR of ~12.89%**.
  - Simple CAGR differentials ($CAGR_p - CAGR_b$) are explicitly labeled **"CAGR difference"** rather than alpha. Jensen's regression alpha is computed separately via OLS excess-return regression.

---

## 4. Fundamental Data Integration & Factor Model Status

### 4.1 Operating Status: `FUNDAMENTALS NOT LOADED: price-factor model only`
- **Inactive Factors (0 Weight)**: Quality (ROE, ROCE, D/E, Interest Coverage), Growth (3Y Sales & EPS CAGR), Value (P/E, P/B, EV/EBITDA), Safety (Promoter Pledge).
- **Active Factors**:
  - *Momentum*: 12-1 Month Rate of Change (`roc_12_1`), 6-Month Relative Strength vs. Benchmark.
  - *Trend*: Price / 200-DMA Ratio.
  - *Risk / Volatility*: 252-day Historical Volatility, 1-year Beta, ATR(14)/Price.
- **Dynamic Factor Renormalization**: The scoring engine detects inactive factors with zero variance and automatically normalizes active weights to sum strictly to 1.0 (100%).

---

## 5. Mandatory Filters & Tiered Reconstitution

### 5.1 Common Eligibility Filters
At every quarterly rebalance date ($T-1$ data), all candidate equities must strictly pass:
- **History**: At least 252 valid real trading days of price history (pre-listing `NaN` values excluded).
- **Liquidity**: 63-day average daily traded turnover $\ge ₹5\text{ Cr}$.
- **Universe Rank**: Fall strictly within ranks 101 to 400 by market capitalization.

### 5.2 Equiforge Aggressive 50 (`NMAG50`) Factor Filters & Two-Tier Architecture
- **Tier 1 (Champions)**:
  - **Mandatory Trend**: $\text{Close} > \text{200-DMA}$ (never relaxed).
  - **Beta Hurdle**: $1\text{Y Beta vs. Benchmark} > 1.30$ (quoted directly from runtime config: `beta_min = 1.30`).
- **Tier 2 (Systematic Safety Net Relaxation)**:
  If Tier 1 candidates are fewer than $N = 50$, Tier 2 candidates are systematically admitted with beta relaxed to $1.00$ and multi-factor score ordering while strictly preserving $\text{Close} > \text{200-DMA}$, rank 101–400 bounds, and liquidity hurdles.

---

## 6. Portfolio Construction & Risk Control Rules

- **Constituent Count ($N$)**: Exactly **50** unique equities per index.
- **Weighting Scheme**: Strict equal weighting ($1/50 = 2.00\%$ per stock at rebalance).
- **Sector Diversification Cap**: Maximum **25.0%** single-sector weight (computed dynamically as $\lfloor 50 \times 0.25 \rfloor = 12$ stocks maximum).
- **Turnover Mitigation (1.2x Buffer Rule)**: Existing constituents ranked within the top **1.2 $\times 50 = 60$** candidates are retained before non-constituents are added.
- **Transaction Costs**: Modeled as **0.20% ONE-WAY on traded value**, stated identically across config, methodology, and validation reports:
  $$\text{Cost Drag}_t = \text{Traded Value}_t \times 0.002 = 2 \times \text{Turnover}_t \times 0.002$$

---

## 7. Limitations & Empirical Disclosures

1. **Survivorship Bias**: Evaluated on current Nifty 500 membership; delisted or merged companies are absent from historical pools.
2. **Current Share Counts**: Market capitalization uses current snapshot shares outstanding; point-in-time historical share histories are not claimed.
3. **No Fundamentals**: External fundamental metrics are unpopulated; operates as a price-factor model only.
4. **Estimated Benchmark TRI**: `^CRSLDX` is a Price Return Index; benchmark TRI is estimated.
5. **Perfect-Execution Assumption**: Rebalances assume frictionless fills at closing prices without slippage or market impact beyond the modeled 0.20% one-way cost on traded value.
