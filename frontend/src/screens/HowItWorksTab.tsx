import React from 'react';
import { LearnMoreLink } from '../ratios';

export const HowItWorksTab: React.FC = () => {
  return (
    <div className="flex-1 overflow-y-auto p-4 max-w-4xl mx-auto space-y-6 text-[13px] leading-relaxed select-none">
      {/* SECTION 1: WHAT IS THIS INDEX */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          1. What is this Index?
        </h2>
        <p className="text-[#EDEDED] mb-3">
          This platform tracks and manages custom systematic Indian equity indices. Unlike traditional market-cap-weighted indices where a few massive giants dominate, each index holds <strong>EXACTLY 100 Indian midcap stocks</strong>, each with an <strong>equal weight of 1.00%</strong>.
        </p>
        <p className="text-[#8A8A8A]">
          Every quarter, all holdings are reset back to 1.00%. This rebalancing captures upside from high-momentum leaders while preventing any single company from overwhelming your portfolio risk.
        </p>
      </div>

      {/* SECTION 2: MANDATORY RULES */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          2. Mandatory Eligibility Rules
        </h2>
        <p className="text-[#EDEDED] mb-3">
          On every quarterly rebalance date, every single stock on the National Stock Exchange (NSE) must satisfy three non-negotiable checks:
        </p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 font-mono text-[12px]">
          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px] flex flex-col justify-between">
            <div>
              <span className="text-[#FF9F1A] block font-semibold mb-1">MARKET CAP</span>
              <span className="text-[#EDEDED]">₹10,000 Cr to ₹1,00,000 Cr</span>
              <span className="block text-[11px] text-[#8A8A8A] mt-1 font-sans">
                Strict midcap band. Stocks that drift out remain until the next rebalance.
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
                3-month average daily traded value ensures smooth real-world execution.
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
                Mandatory long-term uptrend. Never buys stocks in a structural downtrend.
              </span>
            </div>
            <div className="mt-2 pt-2 border-t border-[#1C1C1C]">
              <LearnMoreLink ratioId="200_dma" ratioName="200-DMA" className="text-[11px]" />
            </div>
          </div>
        </div>
      </div>

      {/* SECTION 3: TIER 1 VS TIER 2 FILLING */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          3. Tier 1 vs Tier 2 Filling
        </h2>
        <p className="text-[#EDEDED] mb-3">
          To ensure the index maintains <strong>exactly 100 stocks</strong> while upholding quality, stocks are chosen through a 2-tier systematic funnel:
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
              Stocks that meet every aggressive condition: price above 200-day average, 50-day average above 200-day average (Golden Cross), ADX trend strength &gt; 20, within 15% of 52-week high, and 1-year Beta &gt; 1.10. Ranked by composite factor score.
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
              If fewer than 100 stocks pass Tier 1, the rules relax in a strict sequence: Beta threshold lowers to 1.0, 52-week high proximity expands to 25%, and ADX lowers to 15. The <strong>Price &gt; 200-day average rule always stays mandatory</strong>.
            </p>
          </div>
        </div>

        <div className="mt-3 text-[12px] text-[#8A8A8A]">
          If more than 30 stocks need Tier 2 rules, a calm amber notice appears on the dashboard to maintain complete transparency.
        </div>
      </div>

      {/* SECTION 4: SAFETY CONTROLS */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-2 uppercase tracking-wide">
          4. Portfolio Safety &amp; Churn Controls
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[12px]">
          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px] flex flex-col justify-between">
            <div>
              <span className="text-[#FF9F1A] font-semibold block mb-1">25-Stock Sector Cap</span>
              <p className="text-[#8A8A8A]">
                No single sector can hold more than 25 stocks (25.00% total weight). If a 26th stock from the same sector qualifies, it is skipped in favor of the highest-ranked stock from an under-represented sector.
              </p>
            </div>
            <div className="mt-2 pt-2 border-t border-[#1C1C1C]">
              <LearnMoreLink ratioId="sector_cap" ratioName="Sector Cap" className="text-[11px]" />
            </div>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px] flex flex-col justify-between">
            <div>
              <span className="text-[#2D9CFF] font-semibold block mb-1">150-Rank Buffer Rule</span>
              <p className="text-[#8A8A8A]">
                To prevent wasteful trading costs, an existing constituent is retained at rebalance unless its updated rank drops below 150. This avoids churn between closely ranked stocks.
              </p>
            </div>
            <div className="mt-2 pt-2 border-t border-[#1C1C1C]">
              <LearnMoreLink ratioId="buffer_rule" ratioName="Buffer Rule" className="text-[11px]" />
            </div>
          </div>
        </div>
      </div>

      {/* SECTION 5: PLAIN ENGLISH GLOSSARY */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4">
        <h2 className="text-[15px] font-bold text-[#FF9F1A] mb-3 uppercase tracking-wide">
          5. Plain-English Glossary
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
              <span className="text-[#EDEDED]">Compound Annual Growth Rate—the average pace at which money grew every year since inception, factoring in trading costs.</span>
            </div>
            <LearnMoreLink ratioId="cagr" ratioName="CAGR" className="text-[11px]" />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 p-2 bg-[#0B0B0B] border border-[#1E1E1E]">
            <div>
              <span className="text-[#FF9F1A] font-mono font-medium">Biggest Fall (Max Drawdown): </span>
              <span className="text-[#EDEDED]">The deepest loss experienced from peak to trough during market corrections.</span>
            </div>
            <LearnMoreLink ratioId="max_drawdown" ratioName="Max Drawdown" className="text-[11px]" />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 p-2 bg-[#0B0B0B] border border-[#1E1E1E]">
            <div>
              <span className="text-[#FF9F1A] font-mono font-medium">Risk-Adjusted Return (Sharpe): </span>
              <span className="text-[#EDEDED]">Compares return against a safe 6.5% bank fixed deposit (&gt;1.0 indicates strong risk-adjusted returns).</span>
            </div>
            <LearnMoreLink ratioId="sharpe" ratioName="Sharpe Ratio" className="text-[11px]" />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 p-2 bg-[#0B0B0B] border border-[#1E1E1E]">
            <div>
              <span className="text-[#FF9F1A] font-mono font-medium">200-Day Moving Average (200-DMA): </span>
              <span className="text-[#EDEDED]">The average closing price over the last 200 trading days (~10 months) confirming long-term uptrend.</span>
            </div>
            <LearnMoreLink ratioId="200_dma" ratioName="200-DMA" className="text-[11px]" />
          </div>
        </div>
      </div>
    </div>
  );
};

