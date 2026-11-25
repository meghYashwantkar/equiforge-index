import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface ScatterItem {
  ticker: string;
  name: string;
  sector: string;
  beta: number;
  momentum: number;
  market_cap_cr: number;
  tier: string;
}

interface BetaMomentumScatterProps {
  data: ScatterItem[];
  onSelectStock?: (ticker: string) => void;
}

export const BetaMomentumScatterChart: React.FC<BetaMomentumScatterProps> = ({ data, onSelectStock }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;

    // Series format: [beta, momentum, mcap, ticker, name, tier]
    const t1Data = data
      .filter((d) => d.tier === 'T1')
      .map((d) => [d.beta, d.momentum, d.market_cap_cr, d.ticker, d.name, d.tier, d.sector]);

    const t2Data = data
      .filter((d) => d.tier === 'T2')
      .map((d) => [d.beta, d.momentum, d.market_cap_cr, d.ticker, d.name, d.tier, d.sector]);

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
        formatter: (p: any) => {
          const [beta, mom, mcap, ticker, name, tier, sector] = p.value;
          return `
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 11px;">
              <div style="font-weight: bold; color: ${tier === 'T1' ? '#00D26A' : '#FF9F1A'};">${ticker} • ${name}</div>
              <div style="color: #8A8A8A; font-size: 10px;">${sector} • Tier: ${tier}</div>
              <div style="margin-top: 4px;">1Y Beta: <strong>${Number(beta).toFixed(2)}</strong></div>
              <div>12-1M Momentum: <strong>${Number(mom).toFixed(1)}%</strong></div>
              <div>Market Cap: <strong>₹${Number(mcap).toLocaleString()} Cr</strong></div>
            </div>
          `;
        },
      },
      legend: {
        top: 2,
        right: 10,
        textStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
        data: ['Tier 1 Champions', 'Tier 2 Safety Net'],
      },
      grid: {
        left: 45,
        right: 20,
        top: 30,
        bottom: 30,
      },
      xAxis: {
        name: '1Y Beta vs Benchmark',
        nameLocation: 'middle',
        nameGap: 18,
        nameTextStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9 },
        type: 'value',
        scale: true,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9 },
        splitLine: { show: true, lineStyle: { color: '#181818' } },
      },
      yAxis: {
        name: 'Momentum ROC (%)',
        nameTextStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9 },
        type: 'value',
        scale: true,
        axisLine: { show: false },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9, formatter: (v: number) => `${v}%` },
        splitLine: { show: true, lineStyle: { color: '#181818' } },
      },
      series: [
        {
          name: 'Tier 1 Champions',
          type: 'scatter',
          data: t1Data,
          symbolSize: (val: any) => {
            const mcap = val[2] || 25000;
            return Math.max(6, Math.min(22, (mcap / 100000) * 20 + 6));
          },
          itemStyle: {
            color: 'rgba(0, 210, 106, 0.75)',
            borderColor: '#00D26A',
          },
        },
        {
          name: 'Tier 2 Safety Net',
          type: 'scatter',
          data: t2Data,
          symbolSize: (val: any) => {
            const mcap = val[2] || 25000;
            return Math.max(6, Math.min(22, (mcap / 100000) * 20 + 6));
          },
          itemStyle: {
            color: 'rgba(255, 159, 26, 0.75)',
            borderColor: '#FF9F1A',
          },
        },
      ],
    };

    myChart.setOption(option);
    myChart.on('click', (params: any) => {
      const val = params.data;
      if (val && val[3] && onSelectStock) {
        onSelectStock(val[3]);
      }
    });

    const handleResize = () => myChart.resize();
    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('resize', handleResize);
      myChart.off('click');
    };
  }, [data, onSelectStock]);

  return <div ref={chartRef} className="w-full h-[220px]" />;
};
