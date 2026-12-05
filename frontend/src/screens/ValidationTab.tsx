import React, { useState, useEffect, useRef } from 'react';
import * as echarts from 'echarts';
import { ValidationData } from '../types';
import { fetchValidationData } from '../api';

interface ValidationTabProps {
  indexType: string;
  mode: string;
  displayBenchmark?: string;
  benchmarkName?: string;
}

export const ValidationTab: React.FC<ValidationTabProps> = ({
  indexType,
  mode,
  displayBenchmark = 'NIFTY500',
  benchmarkName = 'Nifty 500',
}) => {
  const [data, setData] = useState<ValidationData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const ablationChartRef = useRef<HTMLDivElement>(null);
  const attributionChartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let isMounted = true;
    setLoading(true);
    setError(null);

    fetchValidationData(indexType, mode, displayBenchmark)
      .then((res) => {
        if (isMounted) {
          setData(res);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message || 'Failed to load validation data');
          setLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [indexType, mode, displayBenchmark]);

  // Render Ablation ECharts line chart
  useEffect(() => {
    if (!data || !ablationChartRef.current) return;

    const chartInstance = echarts.init(ablationChartRef.current);
    const { chart_series } = data.ablation;

    if (!chart_series || chart_series.length === 0) return;

    const dates = chart_series[0].dates;
    const colors = ['#2D9CFF', '#8A8A8A', '#FF9F1A'];

    const seriesList = chart_series.map((s, idx) => ({
      name: s.name,
      type: 'line',
      data: s.values,
      showSymbol: false,
      lineStyle: {
        width: s.name === 'Combined (Full Model)' ? 2.5 : 1.5,
        color: colors[idx % colors.length],
      },
      itemStyle: {
        color: colors[idx % colors.length],
      },
    }));

    const option = {
      backgroundColor: '#0B0B0B',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1E1E1E',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
        valueFormatter: (val: any) => (val !== undefined && val !== null ? Number(val).toFixed(1) : '-'),
      },
      legend: {
        top: 6,
        right: 12,
        textStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
        data: chart_series.map((s) => s.name),
      },
      grid: {
        left: 45,
        right: 25,
        top: 35,
        bottom: 25,
      },
      xAxis: {
        type: 'category',
        data: dates,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
      },
      yAxis: {
        type: 'value',
        scale: true,
        splitLine: { lineStyle: { color: '#1A1A1A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
      },
      series: seriesList,
    };

    chartInstance.setOption(option);

    const handleResize = () => chartInstance.resize();
    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('resize', handleResize);
      chartInstance.dispose();
    };
  }, [data]);

  // Render Factor Attribution & Spread ECharts bar chart
  useEffect(() => {
    if (!data || !attributionChartRef.current) return;

    const chartInstance = echarts.init(attributionChartRef.current);
    const attribution = data.factor_attribution;

    const factors = attribution.map((a) => a.factor);
    const contributions = attribution.map((a) => a.contribution_pct);
    const spreads = attribution.map((a) => a.long_short_spread);

    const option = {
      backgroundColor: '#0B0B0B',
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        backgroundColor: '#1E1E1E',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
      },
      legend: {
        top: 6,
        right: 12,
        textStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
        data: ['Model Weight (%)', 'Q5-Q1 Long-Short Spread (% p.a.)'],
      },
      grid: {
        left: 40,
        right: 20,
        top: 35,
        bottom: 30,
      },
      xAxis: {
        type: 'category',
        data: factors,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 10, interval: 0 },
      },
      yAxis: {
        type: 'value',
        splitLine: { lineStyle: { color: '#1A1A1A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
      },
      series: [
        {
          name: 'Model Weight (%)',
          type: 'bar',
          data: contributions,
          itemStyle: { color: '#FF9F1A' },
          barWidth: 16,
        },
        {
          name: 'Q5-Q1 Long-Short Spread (% p.a.)',
          type: 'bar',
          data: spreads,
          itemStyle: { color: '#00D26A' },
          barWidth: 16,
        },
      ],
    };

    chartInstance.setOption(option);

    const handleResize = () => chartInstance.resize();
    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('resize', handleResize);
      chartInstance.dispose();
    };
  }, [data]);

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center text-[#8A8A8A] font-mono text-[13px]">
        Loading quantitative validation &amp; ablation models...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="flex-1 flex items-center justify-center text-[#FF3B30] font-mono text-[13px]">
        {error || 'Unable to load validation suite.'}
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-6 text-[13px] leading-relaxed select-none max-w-7xl mx-auto">
      {/* HEADER SUMMARY */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-[16px] font-bold font-mono text-[#FF9F1A] uppercase tracking-wider">
              Empirical Validation &amp; Robustness Suite
            </h1>
            <span className="px-1.5 py-0.5 text-[10px] font-mono font-semibold bg-[#2D9CFF]/20 text-[#2D9CFF] border border-[#2D9CFF]/40 rounded-[2px]">
              Academic Mode
            </span>
          </div>
          <p className="text-[12px] text-[#8A8A8A] mt-1">
            Statistical ablation tests, factor return attribution, structural tilt verification, and parameter sensitivity under 45-day reporting lag.
          </p>
        </div>
      </div>

      {/* SECTION A: ABLATION TEST */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#222222] pb-2">
          <div>
            <h2 className="text-[14px] font-mono font-bold text-[#EDEDED] uppercase tracking-wide">
              A. Multi-Factor Ablation Analysis
            </h2>
            <p className="text-[11px] text-[#8A8A8A]">
              Isolates the incremental alpha generated by adding momentum and risk overlays to a pure fundamentals-led core.
            </p>
          </div>
          <span className="text-[10px] font-mono text-[#FF9F1A] uppercase">3 Variant Comparison</span>
        </div>

        {/* Ablation Comparison Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-[12px] font-mono">
            <thead>
              <tr className="bg-[#161616] text-[#8A8A8A] uppercase text-[10px] tracking-wider border-b border-[#2A2A2A]">
                <th className="py-2.5 px-3">Model Variant</th>
                <th className="py-2.5 px-3">Methodology Focus</th>
                <th className="py-2.5 px-3 text-right">CAGR (%)</th>
                <th className="py-2.5 px-3 text-right">Volatility (%)</th>
                <th className="py-2.5 px-3 text-right">Sharpe Ratio</th>
                <th className="py-2.5 px-3 text-right">Max Drawdown (%)</th>
                <th className="py-2.5 px-3 text-right">Ann. Turnover (%)</th>
                <th className="py-2.5 px-3 text-right">Tier 2 Share (%)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E1E1E]">
              {data.ablation.variants.map((v, i) => (
                <tr
                  key={i}
                  className={`hover:bg-[#181818] transition-colors ${
                    v.name.includes('Equiforge Aggressive 50') ? 'bg-[#FF9F1A]/5' : ''
                  }`}
                >
                  <td className="py-2 px-3 font-semibold text-[#EDEDED]">
                    <div className="flex items-center gap-1.5">
                      <span
                        className={`w-2 h-2 rounded-full ${
                          i === 0 ? 'bg-[#2D9CFF]' : i === 1 ? 'bg-[#8A8A8A]' : 'bg-[#FF9F1A]'
                        }`}
                      />
                      <span>{v.name}</span>
                    </div>
                  </td>
                  <td className="py-2 px-3 text-[#8A8A8A] text-[11px] font-sans">{v.description}</td>
                  <td
                    className={`py-2 px-3 text-right font-medium ${
                      v.is_best_cagr ? 'text-[#00D26A] font-bold bg-[#00D26A]/10' : 'text-[#EDEDED]'
                    }`}
                  >
                    {v.cagr.toFixed(2)}%
                  </td>
                  <td
                    className={`py-2 px-3 text-right ${
                      v.is_best_vol ? 'text-[#00D26A] font-bold bg-[#00D26A]/10' : 'text-[#8A8A8A]'
                    }`}
                  >
                    {v.volatility.toFixed(2)}%
                  </td>
                  <td
                    className={`py-2 px-3 text-right font-medium ${
                      v.is_best_sharpe ? 'text-[#00D26A] font-bold bg-[#00D26A]/10' : 'text-[#EDEDED]'
                    }`}
                  >
                    {v.sharpe.toFixed(2)}
                  </td>
                  <td
                    className={`py-2 px-3 text-right ${
                      v.is_best_mdd ? 'text-[#00D26A] font-bold bg-[#00D26A]/10' : 'text-[#FF3B30]'
                    }`}
                  >
                    {v.max_drawdown.toFixed(2)}%
                  </td>
                  <td className="py-2 px-3 text-right text-[#8A8A8A]">{v.turnover.toFixed(1)}%</td>
                  <td className="py-2 px-3 text-right text-[#FF9F1A]">{v.t2_share.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Comparative Chart */}
        <div className="border border-[#2A2A2A] bg-[#0B0B0B] p-2">
          <div className="flex items-center justify-between mb-1 px-2">
            <span className="text-[11px] font-mono text-[#8A8A8A] uppercase">
              Cumulative Growth of ₹1,000 Inception Value (Historical Simulation)
            </span>
          </div>
          <div ref={ablationChartRef} className="w-full h-[280px]" />
        </div>
      </div>

      {/* SECTION B: FACTOR ATTRIBUTION & SPREAD */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4 space-y-4">
        <div className="flex items-center justify-between border-b border-[#222222] pb-2">
          <div>
            <h2 className="text-[14px] font-mono font-bold text-[#EDEDED] uppercase tracking-wide">
              B. Factor Score Attribution &amp; Top-Bottom Spread
            </h2>
            <p className="text-[11px] text-[#8A8A8A]">
              Contribution of each grouped factor to portfolio composite ranking and universe top quintile vs bottom quintile (Q5 - Q1) spread.
            </p>
          </div>
        </div>

        <div className="border border-[#2A2A2A] bg-[#0B0B0B] p-2">
          <div ref={attributionChartRef} className="w-full h-[260px]" />
        </div>
      </div>

      {/* SECTION C: STRUCTURAL TILT CHECKS */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4 space-y-3">
        <div className="flex items-center justify-between border-b border-[#222222] pb-2">
          <div>
            <h2 className="text-[14px] font-mono font-bold text-[#EDEDED] uppercase tracking-wide">
              C. Quantitative Factor Tilt Checks (Hypothesis Testing)
            </h2>
            <p className="text-[11px] text-[#8A8A8A]">
              Empirical verification that indices maintain deliberate academic exposures versus the broader market.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {data.tilt_checks.map((t, idx) => (
            <div
              key={idx}
              className={`p-3 bg-[#0B0B0B] border rounded-[2px] flex flex-col justify-between ${
                t.status === 'PASS' ? 'border-[#00D26A]/30' : 'border-[#FF3B30]/30'
              }`}
            >
              <div>
                <div className="flex items-center justify-between mb-1">
                  <span className="font-mono text-[11px] text-[#EDEDED] font-semibold">{t.name}</span>
                  <span
                    className={`px-1.5 py-0.2 text-[10px] font-mono font-bold rounded-[2px] ${
                      t.status === 'PASS'
                        ? 'bg-[#00D26A]/20 text-[#00D26A] border border-[#00D26A]/40'
                        : 'bg-[#FF3B30]/20 text-[#FF3B30] border border-[#FF3B30]/40'
                    }`}
                  >
                    {t.status}
                  </span>
                </div>
                <div className="text-[11px] text-[#8A8A8A] font-sans mt-1 leading-relaxed">
                  {t.explanation}
                </div>
              </div>

              <div className="mt-3 pt-2 border-t border-[#1C1C1C] font-mono text-[11px] flex justify-between">
                <span className="text-[#8A8A8A]">Actual: <strong className="text-[#FF9F1A]">{t.actual_value}</strong></span>
                <span className="text-[#8A8A8A]">{benchmarkName || 'Bench'}: <strong className="text-[#EDEDED]">{t.benchmark_value}</strong></span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* SECTION D: SENSITIVITY GRIDS */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-4 space-y-4">
        <div className="flex items-center justify-between border-b border-[#222222] pb-2">
          <div>
            <h2 className="text-[14px] font-mono font-bold text-[#EDEDED] uppercase tracking-wide">
              D. Hyper-Parameter Sensitivity &amp; Engine Wiring
            </h2>
            <p className="text-[11px] text-[#8A8A8A]">
              Grid analysis across constituent counts, moving average trend thresholds, momentum lookbacks, and parameter-effect responsiveness.
            </p>
          </div>
        </div>

        {/* 3 Sensitivity Sub-Grids */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 font-mono text-[11px]">
          {/* N = 50 / 75 / 100 */}
          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px]">
            <span className="text-[#FF9F1A] font-bold block mb-2">CONSTITUENT COUNT (N)</span>
            <table className="w-full text-left">
              <thead>
                <tr className="text-[#8A8A8A] border-b border-[#1E1E1E]">
                  <th>N</th>
                  <th className="text-right">CAGR</th>
                  <th className="text-right">Sharpe</th>
                  <th className="text-right">Max DD</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#161616]">
                {data.sensitivity.n_sensitivity.map((row) => (
                  <tr key={row.n} className={row.n === 50 ? 'text-[#FF9F1A] font-bold' : 'text-[#EDEDED]'}>
                    <td>{row.n}</td>
                    <td className="text-right">{row.cagr.toFixed(1)}%</td>
                    <td className="text-right">{row.sharpe.toFixed(2)}</td>
                    <td className="text-right text-[#FF3B30]">{row.max_dd.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* 100 vs 200 DMA */}
          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px]">
            <span className="text-[#2D9CFF] font-bold block mb-2">TREND FILTER (100 vs 200 DMA)</span>
            <table className="w-full text-left">
              <thead>
                <tr className="text-[#8A8A8A] border-b border-[#1E1E1E]">
                  <th>Window</th>
                  <th className="text-right">CAGR</th>
                  <th className="text-right">Sharpe</th>
                  <th className="text-right">Max DD</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#161616]">
                {data.sensitivity.dma_sensitivity.map((row) => (
                  <tr key={row.dma} className={row.dma.includes('200') ? 'text-[#FF9F1A] font-bold' : 'text-[#EDEDED]'}>
                    <td>{row.dma}</td>
                    <td className="text-right">{row.cagr.toFixed(1)}%</td>
                    <td className="text-right">{row.sharpe.toFixed(2)}</td>
                    <td className="text-right text-[#FF3B30]">{row.max_dd.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* 6 vs 12 Month Momentum */}
          <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px]">
            <span className="text-[#00D26A] font-bold block mb-2">MOMENTUM HORIZON</span>
            <table className="w-full text-left">
              <thead>
                <tr className="text-[#8A8A8A] border-b border-[#1E1E1E]">
                  <th>Horizon</th>
                  <th className="text-right">CAGR</th>
                  <th className="text-right">Sharpe</th>
                  <th className="text-right">Max DD</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#161616]">
                {data.sensitivity.momentum_sensitivity.map((row) => (
                  <tr key={row.horizon} className={row.horizon.includes('12-1') ? 'text-[#FF9F1A] font-bold' : 'text-[#EDEDED]'}>
                    <td>{row.horizon}</td>
                    <td className="text-right">{row.cagr.toFixed(1)}%</td>
                    <td className="text-right">{row.sharpe.toFixed(2)}</td>
                    <td className="text-right text-[#FF3B30]">{row.max_dd.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Parameter Responsiveness Table */}
        <div className="p-3 bg-[#0B0B0B] border border-[#222222] rounded-[2px]">
          <span className="text-[11px] font-mono text-[#8A8A8A] block mb-2 uppercase font-semibold">
            Parameter Responsiveness Matrix (±1 Step Evaluation)
          </span>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[11px] font-mono">
              <thead>
                <tr className="text-[#8A8A8A] border-b border-[#1E1E1E]">
                  <th className="py-1.5 px-2">Parameter</th>
                  <th className="py-1.5 px-2 text-right">Base Value</th>
                  <th className="py-1.5 px-2 text-right">-1 Step Turnover</th>
                  <th className="py-1.5 px-2 text-right">+1 Step Turnover</th>
                  <th className="py-1.5 px-2 text-center">Wiring Audit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#181818]">
                {data.sensitivity.parameter_effects.map((p, i) => (
                  <tr key={i} className="hover:bg-[#161616]">
                    <td className="py-1.5 px-2 text-[#EDEDED]">{p.label}</td>
                    <td className="py-1.5 px-2 text-right text-[#FF9F1A]">{p.current}</td>
                    <td className="py-1.5 px-2 text-right text-[#8A8A8A]">{p.step_down_diff} stocks</td>
                    <td className="py-1.5 px-2 text-right text-[#8A8A8A]">{p.step_up_diff} stocks</td>
                    <td className="py-1.5 px-2 text-center">
                      <span
                        className={`px-1.5 py-0.5 text-[10px] font-bold rounded-[2px] ${
                          p.status === 'WIRED'
                            ? 'bg-[#00D26A]/20 text-[#00D26A]'
                            : 'bg-[#FF3B30]/20 text-[#FF3B30] border border-[#FF3B30]/40'
                        }`}
                      >
                        {p.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* SECTION E: LIMITATIONS BOX */}
      <div className="bg-[#121212] border border-[#FF9F1A]/30 rounded-[2px] p-4 space-y-3 font-sans text-[12px]">
        <div className="flex items-center gap-2">
          <span className="text-[#FF9F1A] font-mono font-bold uppercase tracking-wider text-[13px]">
            E. Academic &amp; Methodological Limitations Box
          </span>
        </div>
        <p className="text-[#8A8A8A] leading-relaxed">
          In keeping with rigorous empirical equity research standards, the following methodological boundaries must be acknowledged:
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[#EDEDED] font-mono text-[11px]">
          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="text-[#FF9F1A] block font-semibold mb-1">1. SURVIVORSHIP BIAS</span>
            <p className="text-[#8A8A8A] font-sans leading-relaxed">
              {data.limitations.survivorship_bias}
            </p>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="text-[#FF9F1A] block font-semibold mb-1">2. CURRENT SHARE COUNTS</span>
            <p className="text-[#8A8A8A] font-sans leading-relaxed">
              {data.limitations.share_counts}
            </p>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="text-[#FF9F1A] block font-semibold mb-1">3. PATCHY FUNDAMENTALS</span>
            <p className="text-[#8A8A8A] font-sans leading-relaxed">
              {data.limitations.patchy_fundamentals}
            </p>
          </div>

          <div className="p-3 bg-[#0B0B0B] border border-[#222222]">
            <span className="text-[#FF9F1A] block font-semibold mb-1">4. 45-DAY REPORTING LAG</span>
            <p className="text-[#8A8A8A] font-sans leading-relaxed">
              {data.limitations.fundamentals_lag}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

