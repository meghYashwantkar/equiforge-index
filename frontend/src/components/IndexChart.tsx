import React, { useEffect, useRef, useState, useMemo } from 'react';
import * as echarts from 'echarts';
import { IndexSeriesPoint, DrawdownPoint } from '../types';

interface IndexChartProps {
  series: IndexSeriesPoint[];
  drawdowns: DrawdownPoint[];
  indexName: string;
}

type TimeRange = '1Y' | '3Y' | '5Y' | 'MAX';

export const IndexChart: React.FC<IndexChartProps> = ({
  series,
  drawdowns,
  indexName,
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);
  const [range, setRange] = useState<TimeRange>('MAX');
  const [hoverInfo, setHoverInfo] = useState<{
    date: string;
    value: number;
    benchmark: number;
    alpha: number;
  } | null>(null);

  // Filter series based on selected time range
  const filteredData = useMemo(() => {
    if (!series || series.length === 0) {
      return { series: [], drawdowns: [] };
    }

    let sliceDays = series.length;
    if (range === '1Y') sliceDays = Math.min(252, series.length);
    else if (range === '3Y') sliceDays = Math.min(252 * 3, series.length);
    else if (range === '5Y') sliceDays = Math.min(252 * 5, series.length);

    const sSlice = series.slice(-sliceDays);
    const dSlice = drawdowns.slice(-sliceDays);

    // Rebase slice to 100 at inception of the slice
    if (sSlice.length > 0) {
      const baseVal = sSlice[0].value;
      const baseBench = sSlice[0].benchmark;
      const rebasedS = sSlice.map((pt) => ({
        ...pt,
        value: round((pt.value / baseVal) * 100.0, 2),
        benchmark: round((pt.benchmark / baseBench) * 100.0, 2),
      }));
      return { series: rebasedS, drawdowns: dSlice };
    }

    return { series: sSlice, drawdowns: dSlice };
  }, [series, drawdowns, range]);

  useEffect(() => {
    if (!chartRef.current) return;

    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, {
        renderer: 'canvas',
      });
    }

    const myChart = chartInstance.current;
    const dates = filteredData.series.map((d) => d.time);
    const stratValues = filteredData.series.map((d) => d.value);
    const benchValues = filteredData.series.map((d) => d.benchmark);
    const stratDD = filteredData.drawdowns.map((d) => d.value);

    // Default hover info to latest point
    if (filteredData.series.length > 0) {
      const last = filteredData.series[filteredData.series.length - 1];
      setHoverInfo({
        date: last.time,
        value: last.value,
        benchmark: last.benchmark,
        alpha: round(last.value - last.benchmark, 2),
      });
    }

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      animation: false,
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#181818',
        borderColor: '#2A2A2A',
        borderWidth: 1,
        padding: [6, 10],
        textStyle: {
          color: '#EDEDED',
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 11,
        },
        axisPointer: {
          type: 'cross',
          lineStyle: {
            color: '#8A8A8A',
            type: 'dashed',
            width: 1,
          },
        },
        formatter: (params: any) => {
          if (!Array.isArray(params) || params.length === 0) return '';
          const ptDate = params[0].name;
          const sVal = params.find((p) => p.seriesIndex === 0)?.value ?? 0;
          const bVal = params.find((p) => p.seriesIndex === 1)?.value ?? 0;
          const ddVal = params.find((p) => p.seriesIndex === 2)?.value ?? 0;
          const diff = round(Number(sVal) - Number(bVal), 2);
          const diffSign = diff >= 0 ? `+${diff}` : `${diff}`;
          const diffColor = diff >= 0 ? '#00D26A' : '#FF3B30';

          // Update header readout
          setHoverInfo({
            date: ptDate,
            value: Number(sVal),
            benchmark: Number(bVal),
            alpha: diff,
          });

          return `
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 11px;">
              <div style="color: #8A8A8A; margin-bottom: 4px;">${ptDate}</div>
              <div style="display: flex; justify-content: space-between; gap: 12px;">
                <span style="color: #FF9F1A; font-weight: bold;">Strategy:</span>
                <span>${Number(sVal).toFixed(2)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; gap: 12px;">
                <span style="color: #8A8A8A;">Nifty 500:</span>
                <span>${Number(bVal).toFixed(2)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; gap: 12px; margin-top: 2px;">
                <span style="color: #8A8A8A;">Alpha:</span>
                <span style="color: ${diffColor}; font-weight: bold;">${diffSign}</span>
              </div>
              <div style="display: flex; justify-content: space-between; gap: 12px; margin-top: 2px; border-top: 1px solid #2A2A2A; padding-top: 2px;">
                <span style="color: #FF3B30;">Drawdown:</span>
                <span style="color: #FF3B30;">${Number(ddVal).toFixed(1)}%</span>
              </div>
            </div>
          `;
        },
      },
      axisPointer: {
        link: [{ xAxisIndex: 'all' }],
      },
      grid: [
        {
          left: 45,
          right: 65,
          top: 15,
          height: '65%',
        },
        {
          left: 45,
          right: 65,
          top: '78%',
          height: '16%',
        },
      ],
      xAxis: [
        {
          type: 'category',
          data: dates,
          gridIndex: 0,
          axisLine: { lineStyle: { color: '#2A2A2A' } },
          axisLabel: { show: false },
          axisTick: { show: false },
          splitLine: {
            show: true,
            lineStyle: { color: '#1B1B1B', type: 'dashed' },
          },
        },
        {
          type: 'category',
          data: dates,
          gridIndex: 1,
          axisLine: { lineStyle: { color: '#2A2A2A' } },
          axisLabel: {
            color: '#8A8A8A',
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 10,
          },
          axisTick: { lineStyle: { color: '#2A2A2A' } },
          splitLine: {
            show: true,
            lineStyle: { color: '#1B1B1B', type: 'dashed' },
          },
        },
      ],
      yAxis: [
        {
          type: 'value',
          gridIndex: 0,
          position: 'right',
          axisLine: { show: false },
          axisTick: { show: false },
          axisLabel: {
            color: '#8A8A8A',
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 10,
            formatter: (v: number) => v.toFixed(0),
          },
          splitLine: {
            show: true,
            lineStyle: { color: '#1B1B1B', type: 'dashed' },
          },
        },
        {
          type: 'value',
          gridIndex: 1,
          position: 'right',
          axisLine: { show: false },
          axisTick: { show: false },
          axisLabel: {
            color: '#FF3B30',
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 9,
            formatter: (v: number) => `${v.toFixed(0)}%`,
          },
          splitLine: {
            show: true,
            lineStyle: { color: '#1B1B1B', type: 'dashed' },
          },
        },
      ],
      series: [
        {
          name: 'Strategy (Rebased to 100)',
          type: 'line',
          xAxisIndex: 0,
          yAxisIndex: 0,
          data: stratValues,
          showSymbol: false,
          lineStyle: {
            color: '#FF9F1A',
            width: 2,
          },
        },
        {
          name: 'Nifty 500 Benchmark',
          type: 'line',
          xAxisIndex: 0,
          yAxisIndex: 0,
          data: benchValues,
          showSymbol: false,
          lineStyle: {
            color: '#8A8A8A',
            width: 1.5,
          },
        },
        {
          name: 'Drawdown (%)',
          type: 'line',
          xAxisIndex: 1,
          yAxisIndex: 1,
          data: stratDD,
          showSymbol: false,
          lineStyle: {
            color: '#FF3B30',
            width: 1,
          },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(255, 59, 48, 0.4)' },
              { offset: 1, color: 'rgba(255, 59, 48, 0.05)' },
            ]),
          },
        },
      ],
    };

    myChart.setOption(option);

    const handleResize = () => myChart.resize();
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
    };
  }, [filteredData]);

  function round(val: number, dec: number): number {
    return Number(val.toFixed(dec));
  }

  return (
    <div className="flex-1 flex flex-col border border-[#2A2A2A] bg-[#121212] overflow-hidden">
      {/* Chart Header Bar */}
      <div className="h-9 px-3 border-b border-[#2A2A2A] bg-[#161616] flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-[#FF9F1A]">
            {indexName}
          </span>
          {hoverInfo && (
            <div className="flex items-center gap-2 text-[11px] font-mono text-[#8A8A8A]">
              <span>{hoverInfo.date}</span>
              <span>•</span>
              <span>
                Index: <strong className="text-[#FF9F1A]">{hoverInfo.value.toFixed(2)}</strong>
              </span>
              <span>•</span>
              <span>
                Nifty 500: <strong className="text-[#EDEDED]">{hoverInfo.benchmark.toFixed(2)}</strong>
              </span>
              <span>•</span>
              <span>
                Alpha:{' '}
                <strong className={hoverInfo.alpha >= 0 ? 'text-[#00D26A]' : 'text-[#FF3B30]'}>
                  {hoverInfo.alpha >= 0 ? `+${hoverInfo.alpha.toFixed(2)}` : hoverInfo.alpha.toFixed(2)}
                </strong>
              </span>
            </div>
          )}
        </div>

        {/* Range Buttons */}
        <div className="flex items-center gap-1">
          {(['1Y', '3Y', '5Y', 'MAX'] as TimeRange[]).map((r) => (
            <button
              key={r}
              onClick={() => setRange(r)}
              className={`px-2 py-0.5 text-[10px] font-mono border transition-colors ${
                range === r
                  ? 'bg-[#FF9F1A] text-black border-[#FF9F1A] font-bold'
                  : 'bg-[#121212] text-[#8A8A8A] border-[#2A2A2A] hover:text-[#EDEDED]'
              }`}
            >
              {r}
            </button>
          ))}
        </div>
      </div>

      {/* Pure Apache ECharts Chart Area (Zero Third-Party Logos) */}
      <div ref={chartRef} className="w-full flex-1" style={{ minHeight: '380px' }} />
    </div>
  );
};
