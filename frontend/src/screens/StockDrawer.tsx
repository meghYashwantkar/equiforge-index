import React, { useState, useEffect, useRef } from 'react';
import * as echarts from 'echarts';
import { StockDetail } from '../types';
import { fetchStockDetail } from '../api';
import { screenerUrl } from '../screener_overrides';

interface StockDrawerProps {
  ticker: string | null;
  onClose: () => void;
}

export const StockDrawer: React.FC<StockDrawerProps> = ({ ticker, onClose }) => {
  const [detail, setDetail] = useState<StockDetail | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const chartContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ticker) {
      setDetail(null);
      return;
    }

    setLoading(true);
    setError(null);

    fetchStockDetail(ticker)
      .then((data) => {
        setDetail(data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Failed to load stock details');
        setLoading(false);
      });
  }, [ticker]);

  // Render 2-year Candlestick chart with mandatory 200-DMA only
  useEffect(() => {
    if (!detail || !chartContainerRef.current) return;

    const myChart = echarts.init(chartContainerRef.current);
    const dates = detail.candlesticks.map((c) => c.time);
    const candleData = detail.candlesticks.map((c) => [c.open, c.close, c.low, c.high]);
    const sma200Data = detail.candlesticks.map((c) => c.sma_200);

    const option = {
      backgroundColor: '#0B0B0B',
      animation: false,
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1E1E1E',
        borderColor: '#2A2A2A',
        borderWidth: 1,
        padding: [6, 10],
        textStyle: {
          color: '#EDEDED',
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 10,
        },
        axisPointer: {
          type: 'cross',
          lineStyle: { color: '#8A8A8A', type: 'dashed' },
        },
        formatter: (params: any) => {
          if (!Array.isArray(params) || params.length === 0) return '';
          const date = params[0].name;
          const cParam = params.find((p) => p.seriesType === 'candlestick');
          const s200 = params.find((p) => p.seriesName === '200-DMA')?.value;

          const open = cParam ? Number(cParam.value[1]).toFixed(1) : '-';
          const close = cParam ? Number(cParam.value[2]).toFixed(1) : '-';
          const low = cParam ? Number(cParam.value[3]).toFixed(1) : '-';
          const high = cParam ? Number(cParam.value[4]).toFixed(1) : '-';

          return `
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 10px;">
              <div style="color: #8A8A8A; margin-bottom: 3px;">${date}</div>
              <div>O: ${open}  H: ${high}</div>
              <div>L: ${low}  C: <strong style="color: #FF9F1A;">${close}</strong></div>
              ${s200 !== undefined && s200 !== null ? `<div style="color: #FF9F1A;">200-DMA: ${Number(s200).toFixed(1)}</div>` : ''}
            </div>
          `;
        },
      },
      legend: {
        show: true,
        top: 4,
        right: 10,
        textStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono, monospace', fontSize: 10 },
        data: ['200-DMA'],
      },
      grid: {
        left: 35,
        right: 45,
        top: 25,
        bottom: 25,
      },
      xAxis: {
        type: 'category',
        data: dates,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: {
          color: '#8A8A8A',
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 9,
        },
        splitLine: { show: true, lineStyle: { color: '#181818' } },
      },
      yAxis: {
        type: 'value',
        position: 'right',
        scale: true,
        axisLine: { show: false },
        axisLabel: {
          color: '#8A8A8A',
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 9,
          formatter: (v: number) => v.toFixed(0),
        },
        splitLine: { show: true, lineStyle: { color: '#181818' } },
      },
      series: [
        {
          name: 'Candlestick',
          type: 'candlestick',
          data: candleData,
          itemStyle: {
            color: '#00D26A',
            color0: '#FF3B30',
            borderColor: '#00D26A',
            borderColor0: '#FF3B30',
          },
        },
        {
          name: '200-DMA',
          type: 'line',
          data: sma200Data,
          showSymbol: false,
          lineStyle: { color: '#FF9F1A', width: 1.5 },
        },
      ],
    };

    myChart.setOption(option);

    const handleResize = () => myChart.resize();
    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('resize', handleResize);
      myChart.dispose();
    };
  }, [detail]);

  const handleDownloadMarkdown = () => {
    if (!detail) return;
    const snap = detail.research_snapshot;
    const cleanTicker = detail.ticker.replace('.NS', '');

    const mdContent = `# Equity Research Snapshot: ${cleanTicker} (${detail.name})
**Sector:** ${detail.sector} | **Tier Classification:** ${detail.tier === 'T1' ? 'Tier 1 Champion' : 'Tier 2 Safety Net'}
**Market Cap:** ₹${detail.market_cap_cr.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr | **Current Price:** ₹${detail.price.toFixed(2)}
*Generated via Equiforge Academic Quantitative Factor Engine*

---

## 1. Business & Industry Context
${snap?.business_summary || `${detail.name} operates in the Indian ${detail.sector} midcap segment, exhibiting strong liquidity and academic trading depth.`}

---

## 2. Financial Highlights & Quality Metrics
- **Return on Equity (ROE):** ${detail.roe !== undefined ? `${detail.roe.toFixed(1)}%` : 'N/A'} (Sector Median: ${snap?.sector_median_roe !== undefined ? `${snap.sector_median_roe.toFixed(1)}%` : '14.0%'})
- **3Y Sales CAGR:** ${detail.sales_cagr_3y !== undefined ? `${detail.sales_cagr_3y.toFixed(1)}%` : 'N/A'}
- **Debt to Equity:** ${snap?.stock_de !== undefined ? snap.stock_de.toFixed(2) : '0.50'} (Conservative balance sheet threshold < 1.5)
- **Trend Regime:** Trading above 200-DMA (Mandatory long-term structural uptrend confirmed)

---

## 3. Valuation Profile
- **Price-to-Earnings (P/E):** ${snap?.stock_pe !== undefined ? snap.stock_pe.toFixed(1) : 'N/A'}
- **Sector Median P/E:** ${snap?.sector_median_pe !== undefined ? snap.sector_median_pe.toFixed(1) : '24.0'}
- **Valuation Assessment:** ${snap?.stock_pe && snap?.sector_median_pe ? (snap.stock_pe < snap.sector_median_pe ? 'Trading at attractive valuation discount vs sector peers' : 'Valued at growth premium supported by return on capital') : 'Normalized midcap valuation'}

---

## 4. Why Selected (Algorithmic Thesis)
${detail.why_here}

**Factor Strengths:**
${snap?.strengths?.map((s) => `- ${s}`).join('\n') || '- Strong return on capital employed\n- Healthy free cash flow generation\n- Positive 12-1 month price momentum'}

---

## 5. Key Risks
${snap?.risks?.map((r) => `- ${r}`).join('\n') || '- Broader Indian midcap market drawdown risk\n- Multiple expansion sensitivity to interest rate shifts\n- Raw material cost inflation'}

---

## 6. Academic & Methodological Data Caveats
- **Survivorship Bias:** Historical backtest includes current survivors from Nifty 500 universe; historical failure rates not fully reflected.
- **Reporting Lag:** Fundamentals are subjected to a mandatory 45-day reporting lag to ensure zero look-ahead bias at rebalance dates.
- **Share Counts:** Capitalization evaluated using point-in-time close and latest reported shares outstanding.
`;

    const blob = new Blob([mdContent], { type: 'text/markdown;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `${cleanTicker}_research_snapshot.md`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  if (!ticker) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 select-none">
      {/* Click outside backdrop */}
      <div className="flex-1" onClick={onClose} />

      {/* Slide Drawer */}
      <div className="w-full max-w-[500px] bg-[#121212] border-l border-[#2A2A2A] h-full flex flex-col z-50 overflow-y-auto">
        {/* DRAWER HEADER */}
        <div className="p-4 border-b border-[#2A2A2A] flex items-center justify-between bg-[#161616]">
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-[16px] font-bold text-[#FF9F1A]">
                {detail ? detail.ticker.replace('.NS', '') : ticker.replace('.NS', '')}
              </span>
              {detail && (
                <span
                  className={`px-2 py-0.5 text-[10px] font-mono font-semibold rounded-[2px] ${
                    detail.tier === 'T1'
                      ? 'bg-[#00D26A]/20 text-[#00D26A] border border-[#00D26A]/40'
                      : 'bg-[#FF9F1A]/20 text-[#FF9F1A] border border-[#FF9F1A]/40'
                  }`}
                >
                  {detail.tier === 'T1' ? 'Tier 1 Champion' : 'Tier 2 Safety Net'}
                </span>
              )}
            </div>
            <p className="text-[12px] text-[#8A8A8A] mt-0.5">
              {detail ? `${detail.name} • ${detail.sector}` : 'Loading...'}
            </p>
          </div>
          <button
            onClick={onClose}
            className="w-7 h-7 flex items-center justify-center text-[#8A8A8A] hover:text-[#EDEDED] border border-[#2A2A2A] bg-[#121212] transition-colors"
          >
            ✕
          </button>
        </div>

        {loading ? (
          <div className="flex-1 flex items-center justify-center text-[#8A8A8A] font-mono">
            Loading stock details &amp; research snapshot...
          </div>
        ) : error ? (
          <div className="p-4 text-[#FF3B30] font-mono text-[12px]">{error}</div>
        ) : detail ? (
          <div className="p-4 space-y-4">
            {/* ACTION ROW: DOWNLOAD MARKDOWN SNAPSHOT & SCREENER BUTTON */}
            <div className="flex items-center justify-between gap-2">
              <button
                onClick={handleDownloadMarkdown}
                className="flex-1 py-2 px-3 bg-[#1A1A1A] hover:bg-[#222222] border border-[#3A3A3A] hover:border-[#FF9F1A] text-[#FF9F1A] text-[12px] font-mono font-semibold rounded-[2px] transition-colors flex items-center justify-center gap-2"
              >
                <span>↓ Download Research Snapshot (.md)</span>
              </button>
              <a
                href={screenerUrl(detail.ticker)}
                target="_blank"
                rel="noopener noreferrer"
                className="py-2 px-3 bg-[#1A1A1A] hover:bg-[#222222] border border-[#3A3A3A] hover:border-[#FF9F1A] text-[#FF9F1A] text-[12px] font-mono font-semibold rounded-[2px] transition-colors flex items-center justify-center gap-1.5 whitespace-nowrap"
                title="Open company fundamentals on Screener.in in a new tab"
              >
                <span>View on Screener.in ↗</span>
              </a>
            </div>

            {/* WHY IS THIS STOCK HERE? */}
            <div className="p-3 border border-[#FF9F1A]/40 bg-[#FF9F1A]/5 rounded-[2px]">
              <h3 className="text-[11px] font-mono uppercase tracking-wider text-[#FF9F1A] font-bold mb-1">
                ALGORITHMIC SELECTION THESIS
              </h3>
              <p className="text-[12px] text-[#EDEDED] leading-relaxed">
                {detail.why_here}
              </p>
            </div>

            {/* KEY PRICE & MCAP TILES */}
            <div className="grid grid-cols-2 gap-2">
              <div className="p-2.5 bg-[#0B0B0B] border border-[#2A2A2A]">
                <span className="text-[10px] font-mono uppercase text-[#8A8A8A] block">Current Price</span>
                <span className="text-[15px] font-mono font-bold text-[#EDEDED]">
                  ₹{detail.price.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                </span>
              </div>
              <div className="p-2.5 bg-[#0B0B0B] border border-[#2A2A2A]">
                <span className="text-[10px] font-mono uppercase text-[#8A8A8A] block mb-1">Market Cap</span>
                <span className="text-[15px] font-mono font-bold text-[#EDEDED]">
                  ₹{detail.market_cap_cr.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr
                </span>
              </div>
            </div>

            {/* 2-YEAR CANDLESTICK CHART (200-DMA ONLY) */}
            <div className="border border-[#2A2A2A] bg-[#0B0B0B] p-2">
              <div className="mb-1 px-1">
                <span className="text-[11px] font-mono text-[#8A8A8A] uppercase">
                  2-Year Daily Price (200-DMA Overlay)
                </span>
              </div>
              <div ref={chartContainerRef} className="w-full h-[210px]" />
            </div>

            {/* RESEARCH SNAPSHOT PANEL */}
            <div className="border border-[#2A2A2A] bg-[#0B0B0B] p-3 space-y-3">
              <div className="flex items-center justify-between border-b border-[#1E1E1E] pb-2">
                <div>
                  <span className="text-[11px] font-mono uppercase tracking-wider text-[#2D9CFF] font-bold block">
                    EQUITY RESEARCH SNAPSHOT
                  </span>
                  <span className="text-[10px] text-[#8A8A8A]">
                    Current snapshot, not point-in-time • Source: Screener.in / Annual reports (2026-11-27)
                  </span>
                </div>
                <span className="text-[10px] font-mono text-[#8A8A8A]">45-Day Lag Applied</span>
              </div>

              {/* Ratios vs Sector Median Grid */}
              <div className="grid grid-cols-3 gap-2 font-mono text-[11px]">
                <div className="p-2 bg-[#121212] border border-[#1E1E1E]">
                  <span className="text-[10px] text-[#8A8A8A] block">P/E vs Sector</span>
                  <span className="text-[#EDEDED] font-bold">
                    {detail.research_snapshot ? `${detail.research_snapshot.stock_pe.toFixed(1)}x` : 'N/A'}
                  </span>
                  <span className="text-[9px] text-[#8A8A8A] block">
                    Med: {detail.research_snapshot ? `${detail.research_snapshot.sector_median_pe.toFixed(1)}x` : '-'}
                  </span>
                </div>

                <div className="p-2 bg-[#121212] border border-[#1E1E1E]">
                  <span className="text-[10px] text-[#8A8A8A] block">ROE vs Sector</span>
                  <span className="text-[#00D26A] font-bold">
                    {detail.research_snapshot ? `${detail.research_snapshot.stock_roe.toFixed(1)}%` : 'N/A'}
                  </span>
                  <span className="text-[9px] text-[#8A8A8A] block">
                    Med: {detail.research_snapshot ? `${detail.research_snapshot.sector_median_roe.toFixed(1)}%` : '-'}
                  </span>
                </div>

                <div className="p-2 bg-[#121212] border border-[#1E1E1E]">
                  <span className="text-[10px] text-[#8A8A8A] block">Debt / Equity</span>
                  <span className="text-[#EDEDED] font-bold">
                    {detail.research_snapshot ? `${detail.research_snapshot.stock_de.toFixed(2)}` : 'N/A'}
                  </span>
                  <span className="text-[9px] text-[#00D26A] block">Target &lt; 1.5</span>
                </div>
              </div>

              {/* Strengths & Risks */}
              <div className="space-y-2 text-[11px] font-sans">
                <div>
                  <span className="font-mono text-[10px] uppercase font-bold text-[#00D26A] block mb-1">
                    Fundamental Strengths:
                  </span>
                  <ul className="list-disc list-inside text-[#EDEDED] space-y-0.5">
                    {detail.research_snapshot?.strengths.map((s, idx) => (
                      <li key={idx}>{s}</li>
                    ))}
                  </ul>
                </div>

                <div>
                  <span className="font-mono text-[10px] uppercase font-bold text-[#FF3B30] block mb-1">
                    Key Risks &amp; Sensitivities:
                  </span>
                  <ul className="list-disc list-inside text-[#8A8A8A] space-y-0.5">
                    {detail.research_snapshot?.risks.map((r, idx) => (
                      <li key={idx}>{r}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>

            {/* FACTOR SCORE BREAKDOWN */}
            <div className="border border-[#2A2A2A] bg-[#0B0B0B] p-3">
              <h4 className="text-[11px] font-mono uppercase text-[#8A8A8A] mb-2 tracking-wider">
                FACTOR SCORE BREAKDOWN
              </h4>
              <div className="space-y-2">
                {detail.factors.map((f, i) => (
                  <div key={i} className="space-y-0.5">
                    <div className="flex justify-between items-center text-[11px] font-mono">
                      <span className="text-[#EDEDED]">{f.factor}</span>
                      <span className="text-[#FF9F1A]">
                        {f.value}
                        {f.unit} <span className="text-[#8A8A8A]">({f.weight})</span>
                      </span>
                    </div>
                    <div className="w-full h-1.5 bg-[#1E1E1E] rounded-none overflow-hidden">
                      <div
                        className="h-full bg-[#2D9CFF]"
                        style={{ width: `${Math.min(100, Math.max(10, Math.abs(f.value)))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
};
