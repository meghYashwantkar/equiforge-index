import React from 'react';
import { LearnMoreLink } from '../ratios';

export const HowItWorksTab: React.FC = () => {
  return (
    <div className="flex-1 overflow-y-auto p-6 max-w-4xl mx-auto space-y-6 text-[13px] leading-relaxed select-none">
      {/* ACADEMIC TITLE, AUTHOR & ABSTRACT */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-6 space-y-4">
        <div>
          <h1 className="text-[20px] font-semibold text-[#EDEDED] tracking-tight font-sans">
            Equiforge: rules-based equal-weight index engine for Indian midcaps
          </h1>
          <p className="text-[12px] text-[#8A8A8A] mt-1 font-sans">
            Author: Megh Yashwantkar | B.Tech (Computer Science), Savitribai Phule Pune University | December 2026
          </p>
        </div>

        <div className="max-w-[800px] pt-2 border-t border-[#222222]">
          <h2 className="text-[13px] font-semibold text-[#FF9F1A] uppercase tracking-wider mb-2 font-mono">
            Abstract
          </h2>
          <p className="text-[13.5px] text-[#D8D8D8] leading-[1.7] font-sans">
            This project builds Equiforge, a rules-based, equal-weighted index engine for Indian mid-cap equities. Three 50-stock indices (Equiforge Aggressive 50 and Equiforge Volatility 50, High and Low) are reconstituted quarterly using price-based factors (momentum, trend, beta, volatility), a 200-day trend filter, a sector cap and a turnover buffer. A validation framework tests the design for data errors, constituent overlap, factor significance (rank IC), regression alpha and out-of-sample behaviour. The Aggressive index outperformed the Nifty 500 but not the Nifty Midcap 100, and most alphas were not statistically significant at the 5% level. Results are subject to survivorship bias, current share counts and the absence of fundamental data.
          </p>
        </div>
      </div>

      {/* SECTION 1: WHAT IS THIS INDEX */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          1. What is this Index?
        </h2>
        <p className="text-[#EDEDED] mb-3">
          Equiforge constructs and manages custom systematic Indian equity indices designed for empirical research and academic evaluation: <strong>Equiforge Aggressive 50</strong> (NMAG50), <strong>Equiforge Volatility 50 (High)</strong> (NMHI50), and <strong>Equiforge Volatility 50 (Low)</strong> (NMLO50). Unlike traditional market-cap-weighted benchmarks where a handful of mega-caps dominate risk, each index holds <strong>EXACTLY 50 Indian midcap stocks</strong>, each with an <strong>equal weight of 2.00%</strong>.
        </p>
        <p className="text-[#8A8A8A]">
          Every quarter, all constituents are reset back to 2.00%. This periodic rebalancing harvests size and factor premiums while mitigating idiosyncratic stock concentration risk.
        </p>
      </div>

      {/* SECTION 2: WHY FUNDAMENTALS-LED */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4 space-y-2">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-1 uppercase tracking-wide">
          2. Why Fundamentals-Led with a Momentum &amp; Risk Overlay?
        </h2>
        <p className="text-[#EDEDED]">
          Pure technical or momentum strategies frequently suffer from catastrophic drawdown phases (academic &quot;momentum crashes&quot;) and high portfolio churn. Conversely, pure value screening often ensnares portfolios in structural &quot;value traps&quot;—cheap companies deteriorating into distress.
        </p>
        <p className="text-[#8A8A8A]">
          Equiforge implements a <strong>fundamentals-first architecture</strong>: candidates must first qualify through robust balance sheet health (Debt/Equity &lt; 1.5), strong return on equity (ROE &gt; 12%), and demonstrated sales and earnings expansion. A deliberate <strong>momentum (12-1M return)</strong> and <strong>trend overlay (Price &gt; 200-DMA)</strong> is then applied to ensure capital is allocated exclusively to quality businesses with established market recognition.
        </p>
      </div>

      {/* SECTION 3: ACADEMIC BASIS */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4 space-y-3">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          3. Academic Basis &amp; Foundational Literature
        </h2>
        <p className="text-[#8A8A8A] mb-2">
          The factor grouping, winsorized z-scoring, and risk overlays directly translate seminal empirical asset-pricing research:
        </p>

        <div className="space-y-2.5 font-sans text-[12px]">
          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="font-mono text-[#FF9F1A] font-semibold block mb-0.5">
              Fama and French (1992, 1993, 2015) — Multi-Factor Asset Pricing
            </span>
            <span className="text-[#8A8A8A]">
              Establishes that systematic returns are driven by risk factors beyond market beta, particularly size, value (book-to-market), profitability, and investment discipline.
            </span>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="font-mono text-[#00D26A] font-semibold block mb-0.5">
              Jegadeesh and Titman (1993) — Cross-Sectional Price Momentum
            </span>
            <span className="text-[#8A8A8A]">
              Demonstrates that 12-month returns skipping the most recent month (12-1M ROC) generate significant abnormal alpha while avoiding short-term 1-month bid-ask bounce and microstructure reversal.
            </span>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="font-mono text-[#2D9CFF] font-semibold block mb-0.5">
              Frazzini and Pedersen (2014) — Betting Against Beta (BAB)
            </span>
            <span className="text-[#8A8A8A]">
              Documents the leverage-constrained anomaly where low-beta assets deliver higher risk-adjusted Sharpe ratios than high-beta assets, powering the Low Volatility switch mode.
            </span>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="font-mono text-[#EDEDED] font-semibold block mb-0.5">
              Asness, Frazzini, and Pedersen (2019) — Quality Minus Junk (QMJ)
            </span>
            <span className="text-[#8A8A8A]">
              Quantifies high-quality stocks as safe, profitable, growing, and well-managed, showing persistent risk-adjusted premiums across global equity markets.
            </span>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="font-mono text-[#FF9F1A] font-semibold block mb-0.5">
              Piotroski (2000) — Fundamental Separation via F-Score
            </span>
            <span className="text-[#8A8A8A]">
              Pioneers a 9-point fundamental accounting score separating financially resilient companies from deteriorating businesses using cash flow, liquidity, and operating efficiency.
            </span>
          </div>
        </div>
      </div>

      {/* SECTION 4: MANDATORY RULES */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          4. Mandatory Eligibility Rules
        </h2>
        <p className="text-[#EDEDED] mb-3">
          On every quarterly rebalance date, every security in the NSE universe must satisfy three non-negotiable checks:
        </p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 font-mono text-[12px]">
          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px] flex flex-col justify-between">
            <div>
              <span className="text-[#FF9F1A] block font-semibold mb-1">MARKET CAP BAND</span>
              <span className="text-[#EDEDED]">₹10,000 Cr to ₹1,00,000 Cr</span>
              <span className="block text-[11px] text-[#8A8A8A] mt-1 font-sans">
                Strict Indian midcap band. Stocks that drift out remain until the next rebalance.
              </span>
            </div>
            <div className="mt-2 pt-2 border-t border-[#1C1C1C]">
              <LearnMoreLink ratioId="market_cap" ratioName="Market Cap" className="text-[11px]" />
            </div>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px] flex flex-col justify-between">
            <div>
              <span className="text-[#00D26A] block font-semibold mb-1">LIQUIDITY SAFETY</span>
              <span className="text-[#EDEDED]">≥ ₹5 Crore / Day</span>
              <span className="block text-[11px] text-[#8A8A8A] mt-1 font-sans">
                3-month average daily traded value ensures practical execution and low market impact.
              </span>
            </div>
            <div className="mt-2 pt-2 border-t border-[#1C1C1C]">
              <LearnMoreLink ratioId="liquidity" ratioName="Liquidity" className="text-[11px]" />
            </div>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px] flex flex-col justify-between">
            <div>
              <span className="text-[#2D9CFF] block font-semibold mb-1">TREND PROTECTION</span>
              <span className="text-[#EDEDED]">Price &gt; 200-DMA</span>
              <span className="block text-[11px] text-[#8A8A8A] mt-1 font-sans">
                Mandatory structural uptrend. Never buys securities trading below their 200-day average.
              </span>
            </div>
            <div className="mt-2 pt-2 border-t border-[#1C1C1C]">
              <LearnMoreLink ratioId="200_dma" ratioName="200-DMA" className="text-[11px]" />
            </div>
          </div>
        </div>
      </div>

      {/* SECTION 5: TIER 1 VS TIER 2 FILLING */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          5. Tier 1 vs Tier 2 Filling Funnel
        </h2>
        <p className="text-[#EDEDED] mb-3">
          To guarantee that the index always holds <strong>EXACTLY 50 stocks</strong> while safeguarding quality, candidates pass through a tiered systematic funnel:
        </p>

        <div className="space-y-3">
          <div className="p-3 bg-[#0B0B0B] border border-[#00D26A]/30 rounded-[2px]">
            <div className="flex items-center gap-2 mb-1">
              <span className="px-1.5 py-0.5 bg-[#00D26A]/20 text-[#00D26A] font-mono text-[11px] font-bold rounded-[2px]">
                Tier 1 (T1)
              </span>
              <span className="font-semibold text-[#EDEDED]">Strict Champions</span>
            </div>
            <p className="text-[12px] text-[#8A8A8A] leading-relaxed">
              Securities meeting all hard factor criteria: <strong>Price &gt; 200-DMA</strong>, <strong>Beta &gt; 1.30</strong> (runtime config), <strong>ROE &gt; 12.0%</strong>, positive 3Y sales and EPS CAGR, and <strong>Debt/Equity &lt; 1.5</strong>. Ranked by multi-factor composite score.
            </p>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#FF9F1A]/30 rounded-[2px]">
            <div className="flex items-center gap-2 mb-1">
              <span className="px-1.5 py-0.5 bg-[#FF9F1A]/20 text-[#FF9F1A] font-mono text-[11px] font-bold rounded-[2px]">
                Tier 2 (T2)
              </span>
              <span className="font-semibold text-[#EDEDED]">Systematic Safety Net</span>
            </div>
            <p className="text-[12px] text-[#8A8A8A] leading-relaxed">
              If fewer than 50 stocks pass Tier 1, secondary criteria relax in strict order: Beta threshold lowers to 1.0, ROE lowers to 10%, and growth positivity is dropped. <strong>Price &gt; 200-DMA, market cap ranks, and liquidity NEVER relax!</strong>
            </p>
          </div>
        </div>

        <div className="mt-3 text-[12px] text-[#8A8A8A]">
          If more than 15 stocks require Tier 2 rules, a calm amber notice appears on the dashboard to ensure complete transparency.
        </div>
      </div>

      {/* SECTION 6: SAFETY & CHURN CONTROLS */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          6. Portfolio Safety &amp; Churn Controls
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[12px]">
          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px] flex flex-col justify-between">
            <div>
              <span className="text-[#FF9F1A] font-semibold block mb-1">12-Stock Sector Cap (25.0%)</span>
              <p className="text-[#8A8A8A]">
                No single sector can exceed 12 stocks (25.00% total weight for N=50). If a 13th stock from the same sector qualifies, it is replaced by the highest-ranked candidate from an under-represented sector.
              </p>
            </div>
            <div className="mt-2 pt-2 border-t border-[#1C1C1C]">
              <LearnMoreLink ratioId="sector_cap" ratioName="Sector Cap" className="text-[11px]" />
            </div>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px] flex flex-col justify-between">
            <div>
              <span className="text-[#2D9CFF] font-semibold block mb-1">60-Rank Buffer Rule (1.2x)</span>
              <p className="text-[#8A8A8A]">
                To eliminate churn and transaction drag, an incumbent constituent is retained at rebalance unless its updated rank falls below 60 (1.2 × N).
              </p>
            </div>
            <div className="mt-2 pt-2 border-t border-[#1C1C1C]">
              <LearnMoreLink ratioId="buffer_rule" ratioName="Buffer Rule" className="text-[11px]" />
            </div>
          </div>
        </div>
      </div>

      {/* SECTION 7: PLAIN ENGLISH GLOSSARY */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-3 uppercase tracking-wide">
          7. Plain-English Glossary
        </h2>
        <div className="space-y-3 text-[12px]">
          <div className="flex flex-wrap items-center justify-between gap-2 p-2 bg-[#0B0B0B] border border-[#1E1E1E]">
            <div>
              <span className="text-[#FF9F1A] font-mono font-medium">1Y Return: </span>
              <span className="text-[#EDEDED]">The percentage gain or loss over the past 12 months.</span>
            </div>
            <LearnMoreLink ratioId="1y_return" ratioName="1Y Return" className="text-[11px]" />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 p-2 bg-[#0B0B0B] border border-[#1E1E1E]">
            <div>
              <span className="text-[#FF9F1A] font-mono font-medium">Yearly Growth (CAGR): </span>
              <span className="text-[#EDEDED]">Compound Annual Growth Rate—the average annualized growth pace since inception, net of transaction fees.</span>
            </div>
            <LearnMoreLink ratioId="cagr" ratioName="CAGR" className="text-[11px]" />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 p-2 bg-[#0B0B0B] border border-[#1E1E1E]">
            <div>
              <span className="text-[#FF9F1A] font-mono font-medium">Biggest Fall (Max Drawdown): </span>
              <span className="text-[#EDEDED]">The deepest historical loss experienced from peak to trough during market corrections.</span>
            </div>
            <LearnMoreLink ratioId="max_drawdown" ratioName="Max Drawdown" className="text-[11px]" />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 p-2 bg-[#0B0B0B] border border-[#1E1E1E]">
            <div>
              <span className="text-[#FF9F1A] font-mono font-medium">Risk-Adjusted Return (Sharpe): </span>
              <span className="text-[#EDEDED]">Excess portfolio return divided by total return volatility, benchmarked against 6.5% risk-free rate.</span>
            </div>
            <LearnMoreLink ratioId="sharpe" ratioName="Sharpe Ratio" className="text-[11px]" />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 p-2 bg-[#0B0B0B] border border-[#1E1E1E]">
            <div>
              <span className="text-[#FF9F1A] font-mono font-medium">200-Day Moving Average (200-DMA): </span>
              <span className="text-[#EDEDED]">The average closing price over the last 200 trading days confirming long-term structural uptrend.</span>
            </div>
            <LearnMoreLink ratioId="200_dma" ratioName="200-DMA" className="text-[11px]" />
          </div>
        </div>
      </div>
    </div>
  );
};
