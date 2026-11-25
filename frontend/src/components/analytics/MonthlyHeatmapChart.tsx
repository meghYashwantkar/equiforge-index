import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface MonthlyHeatmapProps {
  data: Record<string, Record<string, number>>;
}

export const MonthlyHeatmapChart: React.FC<MonthlyHeatmapProps> = ({ data }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;

    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const years = Object.keys(data).sort();

    // Data format: [xIndex, yIndex, value]
    const heatmapData: Array<[number, number, number]> = [];
    years.forEach((yr, yIdx) => {
      const yrData = data[yr] || {};
      months.forEach((_, mIdx) => {
        const val = yrData[String(mIdx + 1)] ?? 0;
        heatmapData.push([mIdx, yIdx, val]);
      });
    });

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        position: 'top',
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
        formatter: (p: any) => {
          const m = months[p.value[0]];
          const y = years[p.value[1]];
          const val = Number(p.value[2]);
          const color = val >= 0 ? '#00D26A' : '#FF3B30';
          return `${y} ${m}: <strong style="color:${color}">${val >= 0 ? '+' : ''}${val.toFixed(2)}%</strong>`;
        },
      },
      grid: {
        top: 20,
        bottom: 25,
        left: 45,
        right: 15,
      },
      xAxis: {
        type: 'category',
        data: months,
        splitArea: { show: false },
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
      },
      yAxis: {
        type: 'category',
        data: years,
        splitArea: { show: false },
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#8A8A8A', fontFamily: 'JetBrains Mono', fontSize: 10 },
      },
      visualMap: {
        min: -15,
        max: 15,
        calculable: false,
        orient: 'horizontal',
        show: false,
        inRange: {
          color: ['#FF3B30', '#3A1414', '#1E1E1E', '#143A24', '#00D26A'],
        },
      },
      series: [
        {
          name: 'Monthly Return',
          type: 'heatmap',
          data: heatmapData,
          label: {
            show: true,
            color: '#EDEDED',
            fontFamily: 'JetBrains Mono',
            fontSize: 9,
            formatter: (p: any) => (p.value[2] !== 0 ? `${Number(p.value[2]).toFixed(1)}%` : '-'),
          },
          itemStyle: {
            borderColor: '#0B0B0B',
            borderWidth: 1,
          },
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

