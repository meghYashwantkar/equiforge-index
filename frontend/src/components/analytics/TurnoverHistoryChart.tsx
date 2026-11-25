import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface TurnoverProps {
  data: Array<{ date: string; turnover_pct: number }>;
}

export const TurnoverHistoryChart: React.FC<TurnoverProps> = ({ data }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;
    const dates = data.map((d) => d.date);
    const turnovers = data.map((d) => d.turnover_pct);

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
        formatter: (p: any) => `${p[0].name}: <strong>${Number(p[0].value).toFixed(1)}% Turnover</strong>`,
      },
      grid: {
        left: 35,
        right: 15,
        top: 20,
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
        axisLine: { show: false },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9, formatter: (v: number) => `${v}%` },
        splitLine: { show: true, lineStyle: { color: '#181818' } },
      },
      series: [
        {
          name: 'Turnover',
          type: 'bar',
          data: turnovers,
          barWidth: '50%',
          itemStyle: {
            color: '#FF9F1A',
            borderRadius: [2, 2, 0, 0],
          },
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

