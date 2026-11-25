import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface TierHistoryProps {
  data: Array<{ date: string; t1_count: number; t2_count: number }>;
}

export const TierCompositionChart: React.FC<TierHistoryProps> = ({ data }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;
    const dates = data.map((d) => d.date);
    const t1 = data.map((d) => d.t1_count);
    const t2 = data.map((d) => d.t2_count);

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
      },
      legend: {
        top: 2,
        right: 15,
        textStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
        data: ['Tier 1 Champions', 'Tier 2 Safety Net'],
      },
      grid: {
        left: 35,
        right: 15,
        top: 25,
        bottom: 25,
      },
      xAxis: {
        type: 'category',
        data: dates,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9 },
      },
      yAxis: {
        type: 'value',
        max: 100,
        axisLine: { show: false },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9 },
        splitLine: { show: true, lineStyle: { color: '#181818' } },
      },
      series: [
        {
          name: 'Tier 1 Champions',
          type: 'bar',
          stack: 'total',
          data: t1,
          itemStyle: { color: '#00D26A' },
        },
        {
          name: 'Tier 2 Safety Net',
          type: 'bar',
          stack: 'total',
          data: t2,
          itemStyle: { color: '#FF9F1A' },
        },
      ],
    };

    myChart.setOption(option);
    const handleResize = () => myChart.resize();
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [data]);

  return <div ref={chartRef} className="w-full h-[180px]" />;
};

