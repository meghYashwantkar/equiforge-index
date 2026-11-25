import React, { useEffect, useRef, useState } from 'react';
import * as echarts from 'echarts';
import { fetchStockDetail } from '../api';
import { StockDetail } from '../types';
import { LearnMoreLink } from '../ratios';

interface StockDrawerProps {
  ticker: string | null;
  onClose: () => void;
}

export const StockDrawer: React.FC<StockDrawerProps> = ({ ticker, onClose }) => {
  const [detail, setDetail] = useState<StockDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!ticker) return;
    setLoading(true);
    setError(null);

    fetchStockDetail(ticker)
      .then((data) => {
        setDetail(data);
      })
      .catch((err) => {
        setError(err.message || 'Failed to load stock data');
      })
      .finally(() => {
        setLoading(false);
      });
  }, [ticker]);

  // Render ECharts Candlestick + 50/200 DMA (No third-party logos)
  useEffect(() => {
    if (!detail || !chartContainerRef.current) return;

    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartContainerRef.current, undefined, {
        renderer: 'canvas',
      });
    }

    const myChart = chartInstance.current;
    const dates = detail.candlesticks.map((c) => c.time);
    // ECharts candlestick data format: [open, close, lowest, highest]
    const candleData = detail.candlesticks.map((c) => [c.open, c.close, c.low, c.high]);
    const sma50Data = detail.candlesticks.map((c) => c.sma_50);
    const sma200Data = detail.candlesticks.map((c) => c.sma_200);

    const option: echarts.EChartsOption = {
      backgroundColor: '#0B0B0B',
      animation: false,
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#161616',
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
          const s50 = params.find((p) => p.seriesName === '50-DMA')?.value;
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
              ${s50 !== undefined && s50 !== null ? `<div style="color: #2D9CFF;">50-DMA: ${Number(s50).toFixed(1)}</div>` : ''}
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
        data: ['50-DMA', '200-DMA'],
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
          name: '50-DMA',
          type: 'line',
          data: sma50Data,
          showSymbol: false,
          lineStyle: { color: '#2D9CFF', width: 1.5 },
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
    };
  }, [detail]);

  if (!ticker) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 select-none">
      {/* Click outside backdrop */}
      <div className="flex-1" onClick={onClose} />

      {/* Slide Drawer */}
      <div className="w-full max-w-[480px] bg-[#121212] border-l border-[#2A2A2A] h-full flex flex-col z-50 overflow-y-auto">
        {/* DRAWER HEADER */}
        <div className="p-4 border-b border-[#2A2A2A] flex items-center justify-between bg-[#161616]">
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-[16px] font-bold text-[#FF9F1A]">
                {detail ? detail.ticker : ticker}
              </span>
              {detail && (
                <span
                  className={`px-2 py-0.5 text-[10px] font-mono font-semibold rounded-[2px] ${
                    detail.tier === 'T1'
                      ? 'bg-[#00D26A]/20 text-[#00D26A] border border-[#00D26A]/40'
                      : 'bg-[#FF9F1A]/20 text-[#FF9F1A] border border-[#FF9F1A]/40'
                  }`}
                >
                  {detail.tier === 'T1' ? 'Tier 1' : 'Tier 2'}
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
            Loading stock details...
          </div>
        ) : error ? (
          <div className="p-4 text-[#FF3B30] font-mono text-[12px]">{error}</div>
        ) : detail ? (
          <div className="p-4 space-y-4">
            {/* WHY IS THIS STOCK HERE? */}
            <div className="p-3 border border-[#FF9F1A]/40 bg-[#FF9F1A]/5 rounded-[2px]">
              <h3 className="text-[11px] font-mono uppercase tracking-wider text-[#FF9F1A] font-bold mb-1">
                WHY IS THIS STOCK HERE?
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
                <div className="flex items-center justify-between mb-1">
                  <span className="text-[10px] font-mono uppercase text-[#8A8A8A] block">Market Cap</span>
                  <LearnMoreLink ratioId="market_cap" ratioName="Market Cap" className="text-[10px]" />
                </div>
                <span className="text-[15px] font-mono font-bold text-[#EDEDED]">
                  ₹{detail.market_cap_cr.toLocaleString('en-IN', { maximumFractionDigits: 0 })} Cr
                </span>
              </div>
            </div>

            {/* 2-YEAR CANDLESTICK CHART WITH 50/200 DMA */}
            <div className="border border-[#2A2A2A] bg-[#0B0B0B] p-2">
              <div className="flex items-center justify-between mb-1 px-1">
                <span className="text-[11px] font-mono text-[#8A8A8A] uppercase">
                  2-Year Daily Price (50/200-DMA)
                </span>
                <LearnMoreLink ratioId="200_dma" ratioName="200-DMA" className="text-[10px]" />
              </div>
              <div ref={chartContainerRef} className="w-full h-[220px]" />
            </div>

            {/* FACTOR CONTRIBUTIONS */}
            <div className="border border-[#2A2A2A] bg-[#0B0B0B] p-3">
              <h4 className="text-[11px] font-mono uppercase text-[#8A8A8A] mb-2 tracking-wider">
                FACTOR CONTRIBUTIONS
              </h4>
              <div className="space-y-2">
                {detail.factors.map((f, i) => (
                  <div key={i} className="space-y-0.5">
                    <div className="flex justify-between items-center text-[11px] font-mono">
                      <div className="flex items-center gap-1.5">
                        <span className="text-[#EDEDED]">{f.factor}</span>
                        <LearnMoreLink ratioId={f.factor} ratioName={f.factor} className="text-[10px]" />
                      </div>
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
