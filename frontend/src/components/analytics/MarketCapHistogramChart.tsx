import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface HistogramProps {
  data: Array<{ bin: string; count: number }>;
}

export const MarketCapHistogramChart: React.FC<HistogramProps> = ({ data }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;
    const bins = data.map((d) => d.bin);
    const counts = data.map((d) => d.count);

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
        formatter: (p: any) => `${p[0].name}: <strong>${p[0].value} stocks</strong> (${p[0].value}% weight)`,
      },
      grid: {
        left: 35,
        right: 15,
        top: 20,
        bottom: 25,
      },
      xAxis: {
        type: 'category',
        data: bins,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9 },
      },
      yAxis: {
        type: 'value',
        axisLine: { show: false },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 9 },
        splitLine: { show: true, lineStyle: { color: '#181818' } },
      },
      series: [
        {
          name: 'Count',
          type: 'bar',
          data: counts,
          barWidth: '45%',
          itemStyle: {
            color: '#2D9CFF',
            borderRadius: [2, 2, 0, 0],
          },
          label: {
            show: true,
            position: 'top',
            color: '#8A8A8A',
            fontFamily: 'JetBrains Mono',
            fontSize: 9,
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

