# Equiforge Quantitative Index Engine: Academic Index Methodology

## 1. Executive Summary & Objective
Equiforge is an academic quantitative equity research platform that designs, backtests, and validates multi-factor systematic indices on Indian equities (NSE). The index family targets high-performing midcap equities through a transparent, rules-based, pure-function construction framework with zero discretionary overrides.

The index design pairs an academic multi-factor ranking architecture with strict structural risk controls:
- **Constituent Count**: Exactly $N = 50$ single-stock equal-weighted equities ($1/N = 2.00\%$ each).
- **Mandatory Trend Filter**: Mandatory 200-DMA trend rule (inviolable).
- **Sector Diversification Cap**: Maximum **25.0%** concentration cap (computed dynamically in code as $\lfloor N \times \text{sector\_cap\_pct} \rfloor = \lfloor 50 \times 0.25 \rfloor = 12$ stocks maximum).
- **Reconstitution Buffer Rule**: **1.2x** buffer multiplier (retaining existing constituents ranked within the top $1.2 \times N = 60$ candidates).
- **Transaction Costs**: Modeled as **0.20% ONE-WAY on traded value** (applied to both buy and sell legs: $2 \times \text{Turnover} \times 0.002$).
- **Active Model Nomenclature**: While fundamentals remain unpopulated, the aggressive strategy is designated **Aggressive Momentum** to accurately reflect its active factor exposure.

---

## 2. Universe Selection & Dual-Regime Market Capitalization

### 2.1 The Nominal Rupee Band Problem in Historical Backtests
In contemporary market conditions (2025–2026), midcap equities in India are commonly defined as companies with nominal market capitalizations between ₹10,000 Cr and ₹100,000 Cr. However, applying a static nominal rupee threshold historically across a 10-year backtest horizon (2014–2026) introduces severe economic distortion:
- In 2014–2016, aggregate Indian equity market capitalization was approximately 25% of current levels.
- High-quality midcap companies that ranked between 101 and 400 by size in 2014 had nominal market capitalizations of ₹1,500 Cr to ₹6,000 Cr.
- A rigid ₹10,000 Cr nominal minimum historically would cause synthetic universe collapse in early backtest periods, falsely excluding the true midcap universe of that era.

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
   - Passing candidate securities are ranked by market capitalization in descending order.
   - The engine selects securities within **market-cap ranks 101 to 400** in the Nifty 500 candidate pool.
   - This dynamically scales with aggregate economic expansion and eliminates survivorship/inflation bias across historical cycles.

3. **Latest Live Rebalance (`is_historical=False`) — Nominal Rupee Band**:
   - On the current/live rebalance date, the engine enforces the contemporary academic midcap band:
     $$\text{₹}10,000\text{ Cr} \le \text{Market Cap} \le \text{₹}100,000\text{ Cr}$$
   - This ensures live portfolio constituents match contemporary academic mandate constraints.

---

## 3. Benchmark Choices & Basis Specification

### 3.1 Benchmark Selection Architecture
The system configures four distinct benchmark references, maintaining **one unified midcap benchmark**:
- **Calculation / Backtest Benchmark (`benchmark_ticker: ^CRSLDX`)**:
  `^CRSLDX` is the NSE official Nifty 500 index. Used for beta calculation, relative strength computation, and rolling risk attribution.
- **Midcap Benchmark (`selection_benchmark: NIFTY_MIDCAP_100`)**:
  **Nifty Midcap 100 Index** (`NIFTY_MIDCAP_100`). Used exclusively for category-specific midcap performance comparison and secondary tilt validation.
- **Display Benchmark (`display_benchmark: NIFTY500`)**:
  Nifty 500 Broad Market Index. Used for macro performance comparison.
- **Fallback Benchmark (`fallback_benchmark: ^NSEI`)**:
  `^NSEI` (Nifty 50). Used if primary benchmark data is unavailable.

### 3.2 Index Basis Disclosure: Price Return (PRI) vs. Estimated Total Return (TRI)
- **Benchmark Basis**: `^CRSLDX` is an NSE **Price Return Index (PRI)**. It does NOT reinvest dividends. Over the 2015–2026 backtest horizon, its CAGR is **11.44%**.
- **Strategy Basis**: The Equiforge strategy (`tri_index`, `net_index`) uses Yahoo Finance dividend/split-adjusted close prices (`auto_adjust=True`), which mathematically reinvests dividends and corporate actions. Thus, the strategy model is fundamentally a **Total Return Index (TRI)**.
- **Consistent Comparison & Labeling**:
  - Because public daily historical feeds do not provide a real daily Nifty 500 TRI series, all benchmark TRI figures are labeled **"Estimated"**.
  - Historical average dividend yield is estimated at ~1.30%–1.45% p.a., yielding an **Estimated Nifty 500 TRI CAGR of ~12.89%**.
  - Simple CAGR differentials ($CAGR_p - CAGR_b$) are explicitly labeled **"CAGR difference"** rather than "Net Alpha".
  - **True Regression Alpha**: Jensen's regression alpha is calculated separately via ordinary least squares regression of portfolio excess returns against benchmark excess returns:
    $$R_{p, t} - R_{f, t} = \alpha + \beta (R_{b, t} - R_{f, t}) + \epsilon_t$$

---

## 4. Fundamental Data Integration & Factor Model Status

### 4.1 Operating Status: `FUNDAMENTALS NOT LOADED: price-factor model only`
- Current status in system: **`FUNDAMENTALS NOT LOADED: price-factor model only`**.
- Model designation: **`Aggressive Momentum`** (reflecting active factor exposure).
- When `data/fundamentals.csv` is missing or unpopulated:
  - **Inactive Factors (0 Weight)**:
    - *Quality*: ROE, ROCE, Debt/Equity, Interest Coverage.
    - *Growth*: 3Y Sales CAGR, 3Y EPS CAGR.
    - *Value*: P/E, P/B, EV/EBITDA.
    - *Safety*: Promoter Pledge percentage.
  - **Active Factors**:
    - *Momentum*: 12-1 Month Rate of Change (`roc_12_1`), 6-Month Relative Strength vs. Benchmark.
    - *Trend*: Price / 200-DMA Ratio.
    - *Risk / Volatility*: 252-day Historical Volatility, 1-year Beta, ATR(14)/Price.
  - **Dynamic Factor Renormalization**: The scoring engine detects inactive factors with zero variance and automatically normalizes active weights to sum strictly to 1.0 (100%).

---

## 5. Mandatory Filters & Tiered Reconstitution

### 5.1 Common Eligibility Filters
At every quarterly rebalance date, all candidate equities must strictly pass:
- **History**: At least 252 valid real trading days of price history (pre-listing NaN values strictly excluded).
- **Liquidity**: 63-day (3-month) average daily traded turnover $\ge ₹5\text{ Cr}$.
- **Universe Rank**: Fall strictly within ranks 101 to 400 by market capitalization.

### 5.2 Aggressive Momentum Factor Filters & Two-Tier Architecture
The Aggressive Momentum Index applies a systematic two-tier filling algorithm to populate exactly $N = 50$ constituents:

- **Tier 1 (Champions)**:
  - **Mandatory Trend**: $\text{Close} > \text{200-DMA}$ (Strictly mandatory; never relaxed under any circumstance).
  - **Beta Hurdle**: $1\text{Y Beta vs. Benchmark} > 1.30$ (quoted directly from runtime config: `beta_min = 1.30`).
  - **Fundamental Quality**: When fundamentals are loaded, enforces ROE $> 12.0\%$, Debt/Equity $< 1.50$, and positive 3Y Sales and EPS CAGR. While fundamentals are unpopulated, fundamental hurdles degrade to N/A without disqualifying securities.

- **Tier 2 (Systematic Safety Net Relaxation)**:
  If Tier 1 candidates are fewer than $N = 50$, Tier 2 candidates are systematically admitted in strict sequential stages:
  1. *Step 1*: Beta threshold lowered from 1.30 to 1.00.
  2. *Step 2*: ROE threshold lowered to 10.0% (when fundamentals active).
  3. *Step 3*: Growth positivity hurdles dropped; ranked purely by multi-factor score.
  4. *Step 4*: Remaining common-eligible securities with $\text{Close} > \text{200-DMA}$.
  - **Inviolable Constraints**: $\text{Close} > \text{200-DMA}$, market-cap rank bounds (101–400), and liquidity hurdles are **NEVER** relaxed.

---

## 6. Portfolio Construction & Risk Control Rules

- **Constituent Count ($N$)**: Exactly **50** unique equities.
- **Weighting Scheme**: Strict equal weighting ($1/N = 2.00\%$ per stock at rebalance).
- **Sector Diversification Cap**: Maximum **25.0%** portfolio weight in any single ICB/NSE industry sector (computed dynamically in code as $\lfloor N \times \text{sector\_cap\_pct} \rfloor = \lfloor 50 \times 0.25 \rfloor = 12$ stocks maximum).
- **Turnover Mitigation (1.2x Buffer Rule)**:
  - Existing constituents ranked within the top **1.2 $\times N = 60$** candidates are retained before non-constituents are added.
- **Transaction Costs & Realism**: Modeled as **0.20% ONE-WAY on traded value**, stated identically across config, methodology, and validation reports:
  $$\text{Traded Value}_t = \sum_i |w_{i, t} - w_{i, t-}| = 2 \times \text{Turnover}_t$$
  $$\text{Cost Drag}_t = \text{Traded Value}_t \times 0.002 = 2 \times \text{Turnover}_t \times 0.002$$

---

## 7. Limitations & Empirical Disclosures

1. **Survivorship Bias**:
   - Evaluated on current Nifty 500 membership. Delisted, bankrupt, or merged companies are absent from historical selection pools. Backtest metrics represent indicative theoretical upper bounds.
2. **Current Share Counts**:
   - Market capitalization uses current snapshot shares outstanding (`data/nifty500_constituents.csv`). Corporate capital structure changes are normalized to current shares; point-in-time exact share histories are not claimed.
3. **No Fundamentals (Price-Factor Model Only)**:
   - External fundamental metrics are unpopulated (`fundamentals.csv`). The index family currently operates as a price-momentum and volatility model.
4. **Estimated Benchmark TRI**:
   - Benchmark series `^CRSLDX` is a Price Return Index. Benchmark Total Return (TRI) is estimated. CAGR differences are distinguished from true regression alpha.
5. **Perfect-Execution Assumption**:
   - All rebalances assume frictionless fills at official closing prices with zero market impact, instant liquidity, and zero partial fills beyond the modeled 0.20% one-way cost on traded value.
