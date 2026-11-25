import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface RollingMetricsProps {
  data: Array<{ time: string; roll_return: number; roll_vol: number }>;
}

export const RollingMetricsChart: React.FC<RollingMetricsProps> = ({ data }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;
    const times = data.map((d) => d.time);
    const returns = data.map((d) => d.roll_return);
    const vols = data.map((d) => d.roll_vol);

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
      },
      legend: {
        top: 4,
        right: 15,
        textStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
        data: ['Rolling 1Y Return (%)', 'Rolling Volatility (%)'],
      },
      grid: {
        left: 45,
        right: 45,
        top: 30,
        bottom: 25,
      },
      xAxis: {
        type: 'category',
        data: times,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9 },
        splitLine: { show: true, lineStyle: { color: '#181818' } },
      },
      yAxis: [
        {
          type: 'value',
          axisLine: { show: false },
          axisLabel: { color: '#FF9F1A', fontFamily: 'JetBrains Mono', fontSize: 9, formatter: (v: number) => `${v}%` },
          splitLine: { show: true, lineStyle: { color: '#181818' } },
        },
        {
          type: 'value',
          position: 'right',
          axisLine: { show: false },
          axisLabel: { color: '#2D9CFF', fontFamily: 'JetBrains Mono', fontSize: 9, formatter: (v: number) => `${v}%` },
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: 'Rolling 1Y Return (%)',
          type: 'line',
          yAxisIndex: 0,
          data: returns,
          showSymbol: false,
          lineStyle: { color: '#FF9F1A', width: 1.5 },
        },
        {
          name: 'Rolling Volatility (%)',
          type: 'line',
          yAxisIndex: 1,
          data: vols,
          showSymbol: false,
          lineStyle: { color: '#2D9CFF', width: 1.5, type: 'dashed' },
        },
      ],
    };

    myChart.setOption(option);
    const handleResize = () => myChart.resize();
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [data]);

  return <div ref={chartRef} className="w-full h-[220px]" />;
};

