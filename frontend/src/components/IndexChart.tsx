import React, { useEffect, useRef, useState, useMemo } from 'react';
import * as echarts from 'echarts';
import { IndexSeriesPoint, DrawdownPoint, CompareSeriesResponse } from '../types';
import { fetchBenchmarkCompareSeries } from '../api';

interface IndexChartProps {
  series: IndexSeriesPoint[];
  drawdowns: DrawdownPoint[];
  indexName: string;
  indexTicker?: string;
  benchmarkName?: string;
  benchmarkKey?: string;
}

type TimeRange = '1Y' | '3Y' | '5Y' | 'MAX';
type ChartMode = 'standard' | 'compare';

const DEFAULT_SERIES_COLORS: Record<string, string> = {
  NMAG50: '#FF9F1A',
  NMHI50: '#2D9CFF',
  NMLO50: '#00D26A',
  NIFTY500: '#8A8A8A',
  NIFTY50: '#E056FD',
  NIFTY_MIDCAP_100: '#F0932B',
  NIFTY_BANK: '#686DE0',
  NIFTY_IT: '#00CEC9',
};

const SERIES_LABELS: Record<string, string> = {
  NMAG50: 'Equiforge Aggressive 50',
  NMHI50: 'Equiforge Volatility 50 (High)',
  NMLO50: 'Equiforge Volatility 50 (Low)',
  NIFTY500: 'Nifty 500',
  NIFTY50: 'Nifty 50',
  NIFTY_MIDCAP_100: 'Midcap 100',
  NIFTY_BANK: 'Nifty Bank',
  NIFTY_IT: 'Nifty IT',
};

export const IndexChart: React.FC<IndexChartProps> = ({
  series,
  drawdowns,
  indexName,
  indexTicker,
  benchmarkName = 'Nifty 500',
  benchmarkKey = 'NIFTY500',
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  const [mode, setMode] = useState<ChartMode>('standard');
  const [range, setRange] = useState<TimeRange>('MAX');
  const [compareData, setCompareData] = useState<CompareSeriesResponse | null>(null);
  const [compareLoading, setCompareLoading] = useState<boolean>(false);
  const [selectedSeriesKeys, setSelectedSeriesKeys] = useState<string[]>(['NMAG50', benchmarkKey]);

  const [hoverInfo, setHoverInfo] = useState<{
    date: string;
    value: number;
    benchmark: number;
    alpha: number;
  } | null>(null);

  // Sync selected series if benchmarkKey changes
  useEffect(() => {
    if (!selectedSeriesKeys.includes(benchmarkKey)) {
      setSelectedSeriesKeys((prev) => {
        const filtered = prev.filter((k) => !k.startsWith('NIFTY') || k === benchmarkKey);
        return Array.from(new Set([...filtered, benchmarkKey])).slice(0, 4);
      });
    }
  }, [benchmarkKey]);

  // Lazy-load multi-benchmark compare series on switching to compare mode
  useEffect(() => {
    if (mode === 'compare' && !compareData && !compareLoading) {
      setCompareLoading(true);
      fetchBenchmarkCompareSeries()
        .then((res) => {
          setCompareData(res);
        })
        .catch((err) => console.error('Failed to load compare series:', err))
        .finally(() => setCompareLoading(false));
    }
  }, [mode, compareData, compareLoading]);

  // Filter and rebase Standard Data
  const filteredStandardData = useMemo(() => {
    if (!series || series.length === 0) {
      return { series: [], drawdowns: [] };
    }

    let sliceDays = series.length;
    if (range === '1Y') sliceDays = Math.min(252, series.length);
    else if (range === '3Y') sliceDays = Math.min(252 * 3, series.length);
    else if (range === '5Y') sliceDays = Math.min(252 * 5, series.length);

    const sSlice = series.slice(-sliceDays);
    const dSlice = drawdowns.slice(-sliceDays);

    if (sSlice.length > 0) {
      const baseVal = sSlice[0].value || 1.0;
      const baseBench = sSlice[0].benchmark || 1.0;
      const rebasedS = sSlice.map((pt) => ({
        ...pt,
        value: round((pt.value / baseVal) * 100.0, 2),
        benchmark: round((pt.benchmark / baseBench) * 100.0, 2),
      }));
      return { series: rebasedS, drawdowns: dSlice };
    }

    return { series: sSlice, drawdowns: dSlice };
  }, [series, drawdowns, range]);

  // Filter and rebase Compare Data
  const filteredCompareData = useMemo(() => {
    if (!compareData || !compareData.dates || compareData.dates.length === 0) {
      return { dates: [], lines: [] };
    }

    let sliceDays = compareData.dates.length;
    if (range === '1Y') sliceDays = Math.min(252, compareData.dates.length);
    else if (range === '3Y') sliceDays = Math.min(252 * 3, compareData.dates.length);
    else if (range === '5Y') sliceDays = Math.min(252 * 5, compareData.dates.length);

    const datesSlice = compareData.dates.slice(-sliceDays);

    const lines = selectedSeriesKeys.map((key) => {
      const item = compareData.series[key];
      if (!item || !item.values) {
        return { key, name: key, color: DEFAULT_SERIES_COLORS[key] || '#8A8A8A', values: [] };
      }
      const valsSlice = item.values.slice(-sliceDays);
      const baseVal = valsSlice.length > 0 && valsSlice[0] !== 0 ? valsSlice[0] : 1.0;
      const rebasedVals = valsSlice.map((v) => round((v / baseVal) * 100.0, 2));

      return {
        key,
        name: item.name || SERIES_LABELS[key] || key,
        color: item.color || DEFAULT_SERIES_COLORS[key] || '#8A8A8A',
        values: rebasedVals,
      };
    });

    return { dates: datesSlice, lines };
  }, [compareData, range, selectedSeriesKeys]);

  const handleToggleSeriesKey = (key: string) => {
    if (selectedSeriesKeys.includes(key)) {
      if (selectedSeriesKeys.length > 1) {
        setSelectedSeriesKeys(selectedSeriesKeys.filter((k) => k !== key));
      }
    } else {
      if (selectedSeriesKeys.length < 4) {
        setSelectedSeriesKeys([...selectedSeriesKeys, key]);
      }
    }
  };

  useEffect(() => {
    if (!chartRef.current) return;

    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, {
        renderer: 'canvas',
      });
    }

    const myChart = chartInstance.current;

    if (mode === 'compare') {
      const { dates, lines } = filteredCompareData;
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
            lineStyle: { color: '#8A8A8A', type: 'dashed', width: 1 },
          },
          formatter: (params: any) => {
            if (!Array.isArray(params) || params.length === 0) return '';
            const ptDate = params[0].name;
            const rows = params
              .map((p: any) => {
                const color = p.color || '#EDEDED';
                const val = Number(p.value).toFixed(2);
                const retFromBase = (Number(p.value) - 100.0).toFixed(1);
                const sign = Number(p.value) >= 100.0 ? '+' : '';
                return `
                  <div style="display: flex; justify-content: space-between; gap: 14px; margin-top: 2px;">
                    <span style="color: ${color}; font-weight: bold;">${p.seriesName}:</span>
                    <span>${val} <span style="color: ${Number(p.value) >= 100.0 ? '#00D26A' : '#FF3B30'}; font-size: 10px;">(${sign}${retFromBase}%)</span></span>
                  </div>
                `;
              })
              .join('');

            return `
              <div style="font-family: 'JetBrains Mono', monospace; font-size: 11px;">
                <div style="color: #8A8A8A; margin-bottom: 4px; border-bottom: 1px solid #2A2A2A; padding-bottom: 2px;">${ptDate} (Rebased to 100)</div>
                ${rows}
              </div>
            `;
          },
        },
        legend: {
          top: 8,
          right: 12,
          textStyle: {
            color: '#8A8A8A',
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 10,
          },
          data: lines.map((l) => l.name),
        },
        grid: {
          left: 45,
          right: 55,
          top: 36,
          bottom: 28,
        },
        xAxis: {
          type: 'category',
          data: dates,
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
        yAxis: {
          type: 'value',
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
        series: lines.map((l) => ({
          name: l.name,
          type: 'line',
          data: l.values,
          showSymbol: false,
          lineStyle: {
            color: l.color,
            width: 2,
          },
          itemStyle: {
            color: l.color,
          },
        })),
      };

      myChart.setOption(option, true);
    } else {
      // STANDARD MODE
      const dates = filteredStandardData.series.map((d) => d.time);
      const stratValues = filteredStandardData.series.map((d) => d.value);
      const benchValues = filteredStandardData.series.map((d) => d.benchmark);
      const stratDD = filteredStandardData.drawdowns.map((d) => d.value);

      if (filteredStandardData.series.length > 0) {
        const last = filteredStandardData.series[filteredStandardData.series.length - 1];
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
                  <span style="color: #FF9F1A; font-weight: bold;">${indexName}:</span>
                  <span>${Number(sVal).toFixed(2)}</span>
                </div>
                <div style="display: flex; justify-content: space-between; gap: 12px;">
                  <span style="color: #8A8A8A;">${benchmarkName}:</span>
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
            name: `${indexName} (Rebased to 100)`,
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
            name: `${benchmarkName} Benchmark`,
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

      myChart.setOption(option, true);
    }

    const handleResize = () => myChart.resize();
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
    };
  }, [mode, filteredStandardData, filteredCompareData, indexName, benchmarkName]);

  function round(val: number, dec: number): number {
    return Number(val.toFixed(dec));
  }

  const allAvailableKeys = [
    'NMAG50',
    'NMHI50',
    'NMLO50',
    'NIFTY500',
    'NIFTY50',
    'NIFTY_MIDCAP_100',
    'NIFTY_BANK',
    'NIFTY_IT',
  ];

  return (
    <div className="flex-1 flex flex-col border border-[#2A2A2A] bg-[#121212] overflow-hidden select-none">
      {/* Chart Header Bar */}
      <div className="h-9 px-3 border-b border-[#2A2A2A] bg-[#161616] flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-[#FF9F1A] flex items-center gap-1.5">
            <span>{mode === 'standard' ? indexName : 'Comparative Overlay (Rebased to 100)'}</span>
            {mode === 'standard' && indexTicker && (
              <span className="text-[9px] text-[#8A8A8A] border border-[#2A2A2A] px-1 py-0.2 bg-[#101010] font-normal">
                {indexTicker}
              </span>
            )}
          </span>
          {mode === 'standard' && hoverInfo && (
            <div className="hidden md:flex items-center gap-2 text-[11px] font-mono text-[#8A8A8A]">
              <span>{hoverInfo.date}</span>
              <span>•</span>
              <span>
                Index: <strong className="text-[#FF9F1A]">{hoverInfo.value.toFixed(2)}</strong>
              </span>
              <span>•</span>
              <span>
                {benchmarkName}: <strong className="text-[#EDEDED]">{hoverInfo.benchmark.toFixed(2)}</strong>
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

        {/* Mode & Range Controls */}
        <div className="flex items-center gap-2">
          {/* Mode Switch: Standard vs Compare */}
          <div className="inline-flex bg-[#0B0B0B] border border-[#2A2A2A] p-0.5 rounded-[2px] text-[10px] font-mono">
            <button
              onClick={() => setMode('standard')}
              className={`px-2.5 py-0.5 transition-colors ${
                mode === 'standard'
                  ? 'bg-[#FF9F1A] text-[#0B0B0B] font-bold rounded-[2px]'
                  : 'text-[#8A8A8A] hover:text-[#EDEDED]'
              }`}
            >
              Standard
            </button>
            <button
              onClick={() => setMode('compare')}
              className={`px-2.5 py-0.5 transition-colors ${
                mode === 'compare'
                  ? 'bg-[#2D9CFF] text-[#0B0B0B] font-bold rounded-[2px]'
                  : 'text-[#8A8A8A] hover:text-[#EDEDED]'
              }`}
            >
              Compare
            </button>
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
      </div>

      {/* Compare Mode Checkbox Selector Sub-bar */}
      {mode === 'compare' && (
        <div className="px-3 py-1.5 bg-[#0E0E0E] border-b border-[#2A2A2A] flex flex-wrap items-center justify-between text-[11px] font-mono gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[#8A8A8A] text-[10px] uppercase font-bold tracking-wider">
              Select Series (Max 4):
            </span>
            {allAvailableKeys.map((key) => {
              const isChecked = selectedSeriesKeys.includes(key);
              const color = DEFAULT_SERIES_COLORS[key] || '#8A8A8A';
              const label = SERIES_LABELS[key] || key;
              return (
                <label
                  key={key}
                  className={`inline-flex items-center gap-1.5 px-2 py-0.5 border rounded-[2px] cursor-pointer transition-colors ${
                    isChecked
                      ? 'border-[#3A3A3A] bg-[#1A1A1A] text-[#EDEDED]'
                      : 'border-transparent text-[#666666] hover:text-[#AAAAAA]'
                  }`}
                  onClick={(e) => {
                    e.preventDefault();
                    handleToggleSeriesKey(key);
                  }}
                >
                  <span
                    className="w-2 h-2 rounded-full inline-block"
                    style={{ backgroundColor: isChecked ? color : '#444444' }}
                  />
                  <span>{label}</span>
                </label>
              );
            })}
          </div>
          <span className="text-[10px] text-[#8A8A8A]">
            {selectedSeriesKeys.length} / 4 active
          </span>
        </div>
      )}

      {/* Pure Apache ECharts Chart Area (Zero Third-Party Logos) */}
      <div ref={chartRef} className="w-full flex-1" style={{ minHeight: '370px' }} />
    </div>
  );
};
