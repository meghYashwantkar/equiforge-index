import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface FactorRadarProps {
  data: {
    index: Record<string, number>;
    benchmark: Record<string, number>;
  };
}

export const FactorRadarChart: React.FC<FactorRadarProps> = ({ data }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;
    const indicators = [
      { name: 'MOMENTUM', max: 100 },
      { name: 'GROWTH', max: 100 },
      { name: 'QUALITY', max: 100 },
      { name: 'VALUE', max: 100 },
      { name: 'VOLATILITY', max: 100 },
    ];

    const idxVals = [
      data.index.momentum ?? 85,
      data.index.growth ?? 80,
      data.index.quality ?? 75,
      data.index.value ?? 50,
      data.index.volatility ?? 75,
    ];

    const bchVals = [
      data.benchmark.momentum ?? 50,
      data.benchmark.growth ?? 50,
      data.benchmark.quality ?? 55,
      data.benchmark.value ?? 50,
      data.benchmark.volatility ?? 50,
    ];

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        trigger: 'item',
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
      },
      legend: {
        top: 2,
        right: 10,
        textStyle: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
        data: ['Strategy Index', 'Nifty 500 Benchmark'],
      },
      radar: {
        indicator: indicators,
        radius: '68%',
        splitNumber: 4,
        axisName: {
          color: '#FF9F1A',
          fontFamily: 'JetBrains Mono',
          fontSize: 10,
        },
        splitLine: {
          lineStyle: { color: '#2A2A2A' },
        },
        splitArea: {
          show: true,
          areaStyle: {
            color: ['#121212', '#161616', '#141414', '#181818'],
          },
        },
        axisLine: {
          lineStyle: { color: '#2A2A2A' },
        },
      },
      series: [
        {
          name: 'Factor Profile',
          type: 'radar',
          data: [
            {
              value: idxVals,
              name: 'Strategy Index',
              itemStyle: { color: '#FF9F1A' },
              lineStyle: { width: 2, color: '#FF9F1A' },
              areaStyle: { color: 'rgba(255, 159, 26, 0.25)' },
            },
            {
              value: bchVals,
              name: 'Nifty 500 Benchmark',
              itemStyle: { color: '#8A8A8A' },
              lineStyle: { width: 1.5, type: 'dashed', color: '#8A8A8A' },
              areaStyle: { color: 'rgba(138, 138, 138, 0.15)' },
            },
          ],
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

