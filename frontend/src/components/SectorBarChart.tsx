import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';
import { SectorExposureItem } from '../types';

interface SectorBarChartProps {
  sectors: SectorExposureItem[];
}

export const SectorBarChart: React.FC<SectorBarChartProps> = ({ sectors }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;

    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, 'dark', {
        renderer: 'canvas',
      });
    }

    const chart = chartInstance.current;

    // Take top 10 sectors
    const top10 = [...sectors].slice(0, 10).reverse(); // reverse so highest is at top of yAxis
    const sectorNames = top10.map((s) => s.sector);
    const counts = top10.map((s) => s.count);

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      grid: {
        top: 15,
        bottom: 25,
        left: 140,
        right: 45,
      },
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1E1E1E',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'Inter', fontSize: 12 },
        formatter: (params: any) => {
          const item = params[0];
          return `<div style="font-family: Inter;">
            <div style="color: #FF9F1A; font-weight: 600; margin-bottom: 2px;">${item.name}</div>
            <div style="font-family: 'JetBrains Mono';">${item.value} stocks (${(item.value * 2).toFixed(2)}% weight)</div>
            <div style="color: #8A8A8A; font-size: 11px;">Max allowed: 12 stocks (25.0%)</div>
          </div>`;
        },
      },
      xAxis: {
        type: 'value',
        max: 30,
        splitLine: {
          lineStyle: { color: '#222222', type: 'dashed' },
        },
        axisLabel: {
          color: '#8A8A8A',
          fontFamily: 'JetBrains Mono',
          fontSize: 10,
          formatter: '{value}',
        },
      },
      yAxis: {
        type: 'category',
        data: sectorNames,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: {
          color: '#EDEDED',
          fontFamily: 'Inter',
          fontSize: 11,
          width: 130,
          overflow: 'truncate',
        },
      },
      series: [
        {
          name: 'Stocks Count',
          type: 'bar',
          data: counts,
          barWidth: 12,
          itemStyle: {
            color: '#2D9CFF',
            borderRadius: [0, 2, 2, 0],
          },
          label: {
            show: true,
            position: 'right',
            color: '#EDEDED',
            fontFamily: 'JetBrains Mono',
            fontSize: 10,
            formatter: '{c}',
          },
          markLine: {
            silent: true,
            symbol: 'none',
            lineStyle: {
              color: '#FF9F1A',
              type: 'dashed',
              width: 1.5,
            },
            label: {
              formatter: '12 Cap (25%)',
              position: 'end',
              color: '#FF9F1A',
              fontFamily: 'JetBrains Mono',
              fontSize: 10,
            },
            data: [{ xAxis: 12 }],
          },
        },
      ],
    };

    chart.setOption(option);

    const handleResize = () => {
      chart.resize();
    };

    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('resize', handleResize);
    };
  }, [sectors]);

  return <div ref={chartRef} className="w-full h-full min-h-[220px]" />;
};

