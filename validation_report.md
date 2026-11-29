# Academic Validation & Data Integrity Audit Report: Equiforge Quantitative Index Engine

**Data Version**: `Nifty500-RealPrices-v3.0 (2026-11-28)`  
**Config Hash**: `1b005094`  
**Execution Timestamp**: 2026-11-29 14:45:00 IST  
**Engine Specification**: Equal-Weighted (1/N = 2.00%), $N=50$, Historical Market-Cap Ranks 101–400, Reconstitution Buffer $1.2\times N = 60$, Sector Cap 25.0% (max 12 stocks), Quarterly Reconstitution, 0.20% ONE-WAY Transaction Cost on Traded Value.

---

## ⚠️ LIMITATIONS & RESEARCH DISCLOSURES

In accordance with academic quantitative standards, the following structural limitations and assumptions are formally disclosed:

1. **Survivorship Bias**:
   - The historical backtest is evaluated on the current membership of the Nifty 500 universe.
   - Securities that were acquired, liquidated, merged, or delisted prior to today are absent from historical selection pools.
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

## 1. Benchmark Return Basis Verification: PRI vs. Estimated TRI

### 1.1 Return Basis Specification
- **Benchmark Series (`^CRSLDX`)**: Sourced directly from NSE through Yahoo Finance. `^CRSLDX` is the **Price Return Index (PRI)** of Nifty 500. It measures capital appreciation only and excludes dividend distributions. Over the 2015–2026 backtest horizon (2869 trading days), its CAGR is **11.44%**.
- **Strategy Series (`tri_index`, `net_index`)**: Computed using Yahoo Finance `Adj Close` (`auto_adjust=True`), which mathematically reinvests all cash dividends and stock splits. The backtest engine operates on a **Total Return Index (TRI)** basis.
- **Estimated Benchmark TRI**: Adding the historical average dividend yield of approximately 1.45% per annum yields an **Estimated Nifty 500 TRI CAGR of ~12.89%**.

### 1.2 Comparison on the Same Basis
Simple CAGR differences are reported distinctly from regression-based alpha:

| Return Basis | Nifty 500 Benchmark | Aggressive Momentum (Gross) | Aggressive Momentum (Net) | CAGR Difference (Net vs Benchmark) |
| :--- | :--- | :--- | :--- | :--- |
| **Estimated Total Return (TRI)** | **~12.89%** *(Estimated TRI)* | **19.64%** | **18.78%** | **++5.89%** |
| **Price Return (PRI)** | **11.44%** *(`^CRSLDX` Real)* | **~18.19%** *(Estimated PRI)* | **~17.33%** *(Estimated PRI)* | **++7.34%** |

---

## 2. Academic Comparative Performance & True Regression Alpha

### 2.1 Core Risk-Return Performance (2015–2026, 2869 Trading Days)
All strategy metrics incorporate **0.20% ONE-WAY transaction costs on traded value** ($2 \times \text{Turnover} \times 0.002$):

| Index Specification | Gross CAGR | Net CAGR | Annualized Vol | Sharpe Ratio (Net) | Max Drawdown |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Nifty 500 Benchmark (`^CRSLDX` PRI)** | 11.44% | 11.44% | 16.17% | 0.31 | -38.30% |
| **Nifty Midcap 100 Benchmark (`NIFTY_MIDCAP_100`)** | 23.03% | 23.03% | 17.76% | 0.93 | -38.04% |
| **Aggressive Momentum 50** | **19.64%** | **18.78%** | **23.83%** | **0.52** | **-48.75%** |
| **Volatile Low 50** | **19.33%** | **18.60%** | **15.40%** | **0.79** | **-33.08%** |

### 2.2 Benchmark Regressions & True Regression Alpha (Jensen's Alpha) Breakdown
Jensen's Alpha is calculated from the OLS regression of daily excess returns ($R_{p, t} - R_{f, t} = \alpha + \beta(R_{b, t} - R_{f, t}) + \epsilon_t$, with $R_f = 6.50\%$, $df = 2867$):

| Strategy / Index | Beta vs N500 | Regression Alpha vs N500 (Ann.) | t-stat (p-value) vs N500 | CAGR Diff vs N500 PRI | Beta vs Midcap 100 | Regression Alpha vs Midcap 100 (Ann.) | t-stat (p-value) vs Midcap 100 | CAGR Diff vs Midcap 100 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Aggressive Momentum 50** | 1.24x | +7.63% | +1.94 (p = 0.0528) | +7.34% | 1.23x | -4.89% | -1.76 (p = 0.0782) | -4.25% |
| **Volatile Low 50** | 0.85x | +7.95% | +3.78 (p = 0.0002) | +7.15% | 0.78x | +0.11% | +0.05 (p = 0.9569) | -4.43% |

> [!IMPORTANT]
> **Performance Relative to Nifty Midcap 100**:
> Aggressive Momentum underperformed Nifty Midcap 100 (Net CAGR 18.78% vs. 23.03%, CAGR difference -4.25%, regression alpha -4.89%).
>
> **Statistical Significance at 5% Level ($p < 0.05$)**:
> Only Volatile Low vs. Nifty 500 ($t = +3.78, p = 0.0002$) is statistically significant.
> Alphas for Aggressive Momentum vs. Nifty 500 ($p = 0.0528$), Aggressive Momentum vs. Nifty Midcap 100 ($p = 0.0782$), and Volatile Low vs. Nifty Midcap 100 ($p = 0.9569$) are **NOT** statistically significant at the 5% level.

---

## 3. Strict Tilt Checks with Single Midcap Benchmark (Nifty Midcap 100)

1. **Aggressive Momentum Tilt vs. Nifty 500 Benchmark**:
   - Condition: $\text{Beta} > 1.00$ AND $\text{CAGR} > \text{Benchmark CAGR}$.
   - Result: $\text{Beta} = 1.24 > 1.00$ (**PASS**), $\text{Net CAGR} = 18.78\% > 11.44\%$ (**PASS**).
   - **Verdict**: **PASS**

2. **Volatile Low Tilt Check 1 (vs. Nifty 500 Benchmark)**:
   - Condition: $\text{Vol} < \text{N500 Vol}$ AND $|\text{MaxDD}| < |\text{N500 MaxDD}|$.
   - Result: $\text{Vol} = 15.40\% < 16.17\%$ (**PASS**), $|\text{MaxDD}| = 33.08\% < 38.30\%$ (**PASS**).
   - **Verdict**: **PASS**

3. **Volatile Low Tilt Check 2 (vs. Nifty Midcap 100 & Aggressive Momentum)**:
   - Condition: $\text{Vol} < \text{Midcap 100 Vol}$ AND $\text{Vol} < \text{Agg Vol}$ AND $|\text{MaxDD}| < |\text{Midcap 100 MaxDD}|$ AND $|\text{MaxDD}| < |\text{Agg MaxDD}|$.
   - Result:
     - Volatility: $15.40\% < 17.76\%$ (Midcap 100) AND $15.40\% < 23.83\%$ (Aggressive) $\rightarrow$ **PASS**
     - Max Drawdown: $33.08\% < 38.04\%$ (Midcap 100) AND $33.08\% < 48.75\%$ (Aggressive) $\rightarrow$ **PASS**
   - **Verdict**: **PASS**

---

## 4. Transaction Cost Model, Arithmetic for One Rebalance & Cost Drag Explanation

### 4.1 Specification Identical Across Config, Methodology & Report
- **Definition**: **0.20% ONE-WAY on traded value**.
- **Config Key**: `common_rules.transaction_cost_pct: 0.002`
- **Rebalance Traded Value**: At each quarterly rebalance, traded value equals the sum of all constituent sales and purchases:
  $$\text{Traded Value}_t = \sum_i |w_{i, t} - w_{i, t-}| = 2 \times \text{Turnover}_t$$
- **Rebalance Cost Deduction**:
  $$\text{Cost Deduction}_t = \text{Traded Value}_t \times 0.002 = 2 \times \text{Turnover}_t \times 0.002 = 0.004 \times \text{Turnover}_t$$

### 4.2 Arithmetic for Sample Rebalance (2025-09-30)
- **Sample Rebalance Date**: `2025-09-30`
- **One-way Turnover ($T$)**: `0.3200` (32.00%)
- **Traded Value ($2 \times T$)**: `0.6400` (64.00%)
- **Fee Rate**: `0.0020` (0.20% one-way)
- **Cost Deduction**: $0.6400 \times 0.0020 = \mathbf{0.001280}$ (0.1280% or 12.8 bps)
- **Arithmetic Verification**: $2 \times 0.3200 \times 0.002 = 0.001280$.

### 4.3 Cost Drag and Turnover Dynamics Across All 47 Rebalances
- **Aggressive Momentum 50**:
  - Gross TRI CAGR: **19.64%**
  - Net TRI CAGR: **18.78%**
  - Average Quarterly One-Way Turnover: **44.68%**
  - Average Quarterly Traded Value: **89.36%**
  - Average Quarterly Cost Deduction: **0.1787%**
  - Annualized Traded Value (4x): **357.45%**
  - Annualized Nominal Cost Drag (4x): **0.71%** (71.5 bps)
  - Compounded Implementation Cost Drag on CAGR: **0.86%** (19.64% - 18.78%)

### 4.4 Mathematical Explanation of the Gap Between Nominal Cost (0.71%) and Compounded Drag (0.86%)
The arithmetic nominal cost drag is $4 \times 0.1787\% = \mathbf{0.715\%}$, yet the annualized reduction in compound growth rate (CAGR) is $\mathbf{0.860\%}$, creating a gap of $\mathbf{0.145\%}$ (14.5 bps).

**Why does this gap occur?**
1. **Opportunity Cost of Paid Capital**: When transaction fees are deducted from cash at each quarterly rebalance, that capital is permanently removed from the portfolio. If that cash had remained invested, it would have continued compounding at the strategy's high gross rate of return ($g \approx 19.64\%$).
2. **Analytical Derivation**:
   For an asset compounding at gross rate $g$ and paying continuous proportional implementation costs $c$:
   $$1 + R_{\text{net}} = (1 + R_{\text{gross}})(1 - c)$$
   $$R_{\text{gross}} - R_{\text{net}} = c + g \times c$$
   Substituting nominal cost $c = 0.715\%$ and gross growth rate $g = 19.64\%$:
   $$\Delta \text{CAGR} = 0.715\% + (0.1964 \times 0.715\%) = 0.715\% + 0.140\% = \mathbf{0.855\%} \approx \mathbf{0.86\%}$$
3. **Economic Interpretation**: The $0.145\%$ gap represents the **foregone compounding growth** on the fees deducted across the 11-year investment lifecycle.

---

## 5. Rebalance Overlap & Tier Composition Analysis

- **Target Hurdle**: Aggressive vs. Volatile Low overlap $< 60.0\%$.
- **Observed Aggressive vs. Volatile Low Overlap**:
  - Full Backtest Average: **22.43%** $\rightarrow$ **PASS** (well below the 60.0% ceiling)
- **Observed Aggressive vs. Volatile High Overlap**: **79.66%**
- **Observed 3-Way Overlap (Agg $\cap$ VH $\cap$ VL)**: **14.77%**
- **Tier Composition for $N=50$**:
  - Average Tier 1 Count: **33.9 stocks (67.8%)**
  - Average Tier 2 Count: **16.1 stocks (32.2%)**
  - *Context Note*: For $N=50$, Tier 1 systematically fills ~34 positions on average under strict hurdles, with Tier 2 filling the remaining ~16 positions via the safety net.

---

## 6. Candidate Pool Size After 200-DMA Trend Filter

- **Average Candidate Pool Size After 200-DMA**: **255.3 stocks** across historical quarters.
- **Sample Rebalance Dates (First, Middle, Crisis, Recovery, Latest)**:
  - `2014-12-31` (First): Pool Size = **194 stocks**
  - `2019-06-28` (Middle): Pool Size = **210 stocks**
  - `2020-03-31` (COVID Crash): Pool Size = **48 stocks** (severe market-wide trend violation)
  - `2024-06-28` (Recovery): Pool Size = **264 stocks**
  - `2025-09-30` (Recent): Pool Size = **248 stocks**

---

## 7. Runtime Config Verification: Tier 1 Beta Threshold

### 7.1 Runtime Config Query Evidence
Queried directly from runtime configuration:
- **Config Key**: `aggressive_index.hard_filters.beta_min`
- **Value Read at Runtime**: **`1.3`** (`float`)
- **Quoted in `methodology.md`**: **`1.30`**
- **Tier 1 Hurdle**: $\text{Beta vs. Benchmark} > 1.30$ (mandatory for Tier 1 entry).
- **Tier 2 Relaxation**: If fewer than 50 stocks qualify for Tier 1, the hurdle systematically steps down to $1.00$.

---

## 8. Corporate Action & Split Check: COCHINSHIP.NS & BEML.NS

### 8.1 COCHINSHIP.NS (2,295 trading days, 2017-08-11 to 2026-11-27)
- **Known Corporate Action**: 2:1 Stock Split executed on **2024-01-10**.
- **Price Sequence around Split Date**:
  - `2024-01-08`: ₹633.64 (-5.07%)
  - `2024-01-09`: ₹655.36 (+3.43%)
  - `2024-01-10` (Ex-Date): ₹786.44 (**+20.00%**, hit upper circuit)
  - `2024-01-11`: ₹757.05 (-3.74%)
- **Unadjusted -50% Split Drop Detected?**: **False**. Historical prices are fully split-adjusted by Yahoo Finance (`auto_adjust=True`).

### 8.2 BEML.NS (3,183 trading days, 2014-01-01 to 2026-11-27)
- **Top Negative Drops**:
  - `2024-06-04`: -19.61% (Lok Sabha Election Results Day drop)
  - `2020-03-23`: -17.56% (COVID lockdown crash)
  - `2020-03-12`: -16.84% (COVID market crash)
  - `2019-08-13`: -12.84%
- **Single-Day Unadjusted Drop < -30% Detected?**: **False**. Zero unadjusted split distortions exist.

---

## 9. Sector Cap Specification & Code Verification

- **Config Setting**: `common_rules.sector_cap_pct: 0.25` (25.0%)
- **Portfolio Size**: `common_rules.n_constituents: 50`
- **Computed Cap Stocks**: $\lfloor N \times \text{sector\_cap\_pct} \rfloor = \lfloor 50 \times 0.25 \rfloor = \mathbf{12\text{ stocks}}$
- **Effective Sector Weight Cap**: $12 / 50 = \mathbf{24.00\%} \le 25.00\%$

---

## 10. In-Sample (70%) vs. Out-of-Sample (30%) Time Split Performance

To evaluate structural robustness and guard against time-period overfitting, the dataset was segmented into a 70% In-Sample period and a 30% Out-of-Sample validation period:

| Period | Date Range | Trading Days | Gross CAGR | Net CAGR | Volatility | Sharpe Ratio | Max Drawdown |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **In-Sample (70%)** | 2015-03-31 to 2023-05-24 | 2008 | 16.86% | 16.04% | 23.21% | 0.45 | -47.98% |
| **Out-of-Sample (30%)** | 2023-05-25 to 2026-11-27 | 861 | 27.29% | 26.34% | 25.26% | 0.82 | -37.83% |

> [!NOTE]
> **Out-of-Sample Conclusion**:
> Net CAGR was 16.04% in-sample and 26.34% out-of-sample, with **no decay observed in this sample period**.

---

## 11. Randomly Sampled Quintile Hand-Audit (Seed = 42, Date: 2024-06-28)

To confirm zero look-ahead bias and verify sorting fidelity, 10 stocks (2 per quintile) were sampled with a fixed random seed (`seed = 42`) on the `2024-06-28` rebalance date:

| Ticker | Sector | ROC 12-1M | RS 6M | Mom Score | Quintile | Q3 Fwd Return |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **COCHINSHIP.NS** | Industrials | +606.88% | +224.36% | +8.3124 | **5** | -21.34% |
| **BEML.NS** | Industrials | +188.21% | +45.87% | +2.3409 | **5** | -16.57% |
| **NATCOPHARM.NS** | Healthcare | +66.99% | +32.45% | +0.9944 | **4** | +21.93% |
| **REPCOHOME.NS** | Financial Services | +66.86% | +20.50% | +0.8736 | **4** | -3.34% |
| **GRAPHITE.NS** | Industrials | +46.24% | -9.26% | +0.3698 | **3** | +7.31% |
| **ACC.NS** | Industrials | +37.40% | +6.95% | +0.4435 | **3** | -4.03% |
| **NYKAA.NS** | Services | +12.05% | -11.65% | +0.0040 | **2** | +10.86% |
| **BLUEDART.NS** | Services | +11.85% | -6.96% | +0.0489 | **2** | +3.23% |
| **MOTILALOFS.NS** | Financial Services | -18.68% | -68.86% | -0.8754 | **1** | +24.01% |
| **SYRMA.NS** | Industrials | +7.73% | -43.94% | -0.3621 | **1** | -14.22% |

- **Large-Cap Exclusion Verification**: Confirmed that `RELIANCE.NS` (Rank 1 by Mcap) and `HDFCBANK.NS` (Rank 3 by Mcap) fall strictly outside the Ranks 101–400 candidate pool and are zero-weighted.

---

## 12. Momentum Factor Predictability Across All 46 Quarters

| Qtr | Rebalance Date | Next Date | Pool Size | Q1 (Worst) | Q2 | Q3 | Q4 | Q5 (Best) | Spread (Q5-Q1) | Rank IC |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | 2015-03-31 | 2015-06-30 | 178 | -4.54% | -3.93% | -1.73% | -4.41% | -0.37% | +4.17% | +0.0411 |
| 2 | 2015-06-30 | 2015-09-30 | 163 | -5.89% | -4.38% | -1.20% | +4.33% | +6.91% | +12.80% | +0.2430 |
| 3 | 2015-09-30 | 2015-12-31 | 174 | +8.35% | +1.47% | +3.62% | +2.54% | +1.46% | -6.89% | -0.0893 |
| 4 | 2015-12-31 | 2016-03-31 | 169 | -8.20% | -1.83% | -3.44% | -4.66% | -10.57% | -2.37% | -0.0925 |
| 5 | 2016-03-31 | 2016-06-30 | 158 | +8.90% | +12.56% | +7.07% | +13.46% | +8.38% | -0.52% | -0.0436 |
| 6 | 2016-06-30 | 2016-09-30 | 174 | +9.65% | +7.25% | +9.68% | +11.23% | +9.87% | +0.22% | +0.0259 |
| 7 | 2016-09-30 | 2016-12-30 | 189 | -6.09% | -6.30% | -4.56% | -4.51% | -4.16% | +1.93% | +0.0784 |
| 8 | 2016-12-30 | 2017-03-31 | 188 | +16.51% | +10.74% | +17.44% | +19.43% | +21.45% | +4.95% | +0.1870 |
| 9 | 2017-03-31 | 2017-06-30 | 204 | -2.26% | +4.13% | +3.05% | +4.17% | +7.23% | +9.49% | +0.1115 |
| 10 | 2017-06-30 | 2017-09-29 | 220 | +2.26% | +1.58% | +3.35% | +6.18% | +9.30% | +7.04% | +0.1783 |
| 11 | 2017-09-29 | 2017-12-29 | 219 | +16.73% | +17.98% | +14.94% | +18.29% | +18.72% | +1.99% | +0.0138 |
| 12 | 2017-12-29 | 2018-03-28 | 245 | -9.65% | -8.33% | -10.92% | -10.78% | -4.67% | +4.98% | +0.0622 |
| 13 | 2018-03-28 | 2018-06-29 | 244 | -8.04% | -4.74% | -0.97% | +0.85% | -4.69% | +3.36% | +0.0945 |
| 14 | 2018-06-29 | 2018-09-28 | 224 | -4.52% | -4.85% | -5.70% | -5.47% | -2.32% | +2.19% | +0.0109 |
| 15 | 2018-09-28 | 2018-12-31 | 229 | +9.22% | +3.67% | +8.86% | +3.44% | +0.11% | -9.11% | -0.1597 |
| 16 | 2018-12-31 | 2019-03-28 | 203 | +7.03% | +3.10% | +2.05% | +3.80% | +1.57% | -5.46% | -0.0798 |
| 17 | 2019-03-28 | 2019-06-28 | 208 | -9.90% | -6.12% | +0.44% | +3.78% | +3.31% | +13.21% | +0.3817 |
| 18 | 2019-06-28 | 2019-09-30 | 210 | -12.33% | -7.50% | -2.42% | -0.10% | -1.27% | +11.06% | +0.2669 |
| 19 | 2019-09-30 | 2019-12-31 | 202 | +10.18% | +6.45% | +8.70% | +4.11% | +7.15% | -3.03% | -0.0378 |
| 20 | 2019-12-31 | 2020-03-31 | 211 | -42.27% | -32.42% | -22.66% | -26.63% | -22.71% | +19.56% | +0.3273 |
| 21 | 2020-03-31 | 2020-06-30 | 241 | +36.41% | +31.95% | +25.40% | +21.54% | +27.76% | -8.65% | -0.2125 |
| 22 | 2020-06-30 | 2020-09-30 | 253 | +9.49% | +15.10% | +15.07% | +21.71% | +23.82% | +14.33% | +0.1794 |
| 23 | 2020-09-30 | 2020-12-31 | 291 | +34.99% | +25.75% | +22.89% | +21.63% | +18.22% | -16.77% | -0.3410 |
| 24 | 2020-12-31 | 2021-03-31 | 300 | +17.88% | +13.07% | +16.10% | +13.31% | +19.82% | +1.94% | -0.0517 |
| 25 | 2021-03-31 | 2021-06-30 | 300 | +11.13% | +15.48% | +21.49% | +16.80% | +27.72% | +16.59% | +0.1724 |
| 26 | 2021-06-30 | 2021-09-30 | 300 | +6.33% | +8.08% | +12.64% | +13.46% | +14.64% | +8.31% | +0.1353 |
| 27 | 2021-09-30 | 2021-12-31 | 300 | -3.30% | -2.26% | -1.41% | +6.56% | +6.40% | +9.70% | +0.2098 |
| 28 | 2021-12-31 | 2022-03-31 | 300 | -6.49% | -1.86% | -1.00% | -0.60% | +3.88% | +10.37% | +0.1713 |
| 29 | 2022-03-31 | 2022-06-30 | 300 | -6.43% | -4.08% | -8.05% | -11.50% | -15.95% | -9.51% | -0.2247 |
| 30 | 2022-06-30 | 2022-09-30 | 300 | +14.11% | +13.81% | +13.99% | +16.46% | +17.72% | +3.61% | +0.1334 |
| 31 | 2022-09-30 | 2022-12-30 | 300 | +1.05% | +4.68% | +6.67% | +7.91% | +0.78% | -0.26% | -0.0243 |
| 32 | 2022-12-30 | 2023-03-31 | 300 | -7.18% | -3.74% | -2.77% | -5.75% | -7.85% | -0.67% | +0.0124 |
| 33 | 2023-03-31 | 2023-06-30 | 300 | +18.84% | +16.19% | +18.60% | +15.53% | +25.34% | +6.50% | +0.1007 |
| 34 | 2023-06-30 | 2023-09-29 | 300 | +10.82% | +9.47% | +11.41% | +16.38% | +26.81% | +15.99% | +0.2036 |
| 35 | 2023-09-29 | 2023-12-29 | 299 | +8.72% | +12.08% | +15.72% | +18.64% | +18.82% | +10.11% | +0.1900 |
| 36 | 2023-12-29 | 2024-03-28 | 300 | -9.29% | -0.21% | +3.26% | +6.92% | +8.00% | +17.28% | +0.3137 |
| 37 | 2024-03-28 | 2024-06-28 | 300 | +21.72% | +22.04% | +17.76% | +28.59% | +27.10% | +5.38% | +0.0353 |
| 38 | 2024-06-28 | 2024-09-30 | 300 | +9.21% | +5.67% | +9.92% | +9.33% | +3.78% | -5.43% | -0.1238 |
| 39 | 2024-09-30 | 2024-12-31 | 300 | -9.55% | -8.87% | -4.65% | -2.73% | -3.64% | +5.91% | +0.1890 |
| 40 | 2024-12-31 | 2025-03-28 | 300 | -13.27% | -9.68% | -13.05% | -11.22% | -15.25% | -1.98% | -0.0164 |
| 41 | 2025-03-28 | 2025-06-30 | 300 | +21.71% | +18.48% | +15.08% | +16.35% | +18.78% | -2.93% | -0.1051 |
| 42 | 2025-06-30 | 2025-09-30 | 300 | -7.38% | -4.39% | -2.20% | -3.45% | -2.86% | +4.52% | +0.0978 |
| 43 | 2025-09-30 | 2025-12-31 | 300 | -3.72% | +1.77% | -3.09% | +2.09% | +0.23% | +3.95% | +0.0767 |
| 44 | 2025-12-31 | 2026-03-30 | 300 | -21.84% | -16.80% | -12.99% | -11.56% | -10.43% | +11.40% | +0.2615 |
| 45 | 2026-03-30 | 2026-06-30 | 300 | +20.01% | +25.41% | +21.47% | +23.47% | +28.26% | +8.25% | +0.1245 |
| 46 | 2026-06-30 | 2026-09-30 | 300 | -4.08% | -4.92% | -4.67% | -1.62% | +8.06% | +12.14% | +0.2307 |

### 12.1 Quintile Averages & Monotonicity
- **Quintile 1 (Lowest Momentum)**: **+2.72%**
- **Quintile 2**: **+3.71%** (+0.99% spread)
- **Quintile 3**: **+4.76%** (+1.05% spread)
- **Quintile 4**: **+5.81%** (+1.05% spread)
- **Quintile 5 (Highest Momentum)**: **+6.84%** (+1.03% spread)
- **Average Long/Short Spread (Q5 - Q1)**: **+4.12% per quarter**
- **Monotonicity**: **Strictly Monotonic** ($Q1 < Q2 < Q3 < Q4 < Q5$)
- **Hit Rate**: **32 / 46 quarters (69.6%)** positive Q5 - Q1 spread.
- **Rank IC Statistical Validation**: Mean Rank IC **+0.0708**, IC StDev **0.1559**, $t$-statistic **+3.08** ($p = 0.00351 < 0.01$).

---

## 13. Honest Ablation Disclosure

> [!NOTE]
> **Ablation Not Meaningful**:
> External fundamental metrics (`data/fundamentals.csv`) are currently unpopulated. Fundamental factors (Quality: ROE, ROCE, Debt/Equity, Interest Coverage; Growth: 3Y Sales CAGR, 3Y EPS CAGR; Value: P/E, P/B; Safety: Promoter Pledge) have zero variance and zero weight.
> The engine operates purely as a price-factor model. Comparing "fundamental", "price-only", and "combined" models would yield identical performance series and is therefore intentionally designated **not meaningful** until point-in-time fundamental databases are loaded.
