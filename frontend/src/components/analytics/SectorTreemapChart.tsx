import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface SectorTreemapItem {
  name: string;
  value: number; // percentage or count
  count?: number;
  return_12m?: number;
}

interface SectorTreemapProps {
  data: SectorTreemapItem[];
}

export const SectorTreemapChart: React.FC<SectorTreemapProps> = ({ data }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;

    const formattedData = data.map((item) => ({
      name: item.name,
      value: item.value,
      count: item.count,
      return_12m: item.return_12m,
    }));

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
        formatter: (info: any) => {
          const d = info.data;
          const countStr = d.count ? ` | ${d.count} stocks` : '';
          const retStr = d.return_12m !== undefined ? `<br/><span style="color:${d.return_12m >= 0 ? '#00D26A' : '#FF3B30'}">1Y Avg Ret: ${d.return_12m >= 0 ? '+' : ''}${d.return_12m.toFixed(1)}%</span>` : '';
          return `<div style="font-family:JetBrains Mono;font-size:11px;">
            <b style="color:#FF9F1A;">${d.name}</b><br/>
            Weight: <span style="color:#EDEDED;">${d.value.toFixed(1)}%</span>${countStr}${retStr}
          </div>`;
        },
      },
      series: [
        {
          type: 'treemap',
          width: '100%',
          height: '100%',
          top: 0,
          bottom: 0,
          left: 0,
          right: 0,
          roam: false,
          nodeClick: false,
          breadcrumb: { show: false },
          label: {
            show: true,
            formatter: '{b}\n{c}%',
            color: '#EDEDED',
            fontFamily: 'JetBrains Mono',
            fontSize: 10,
          },
          itemStyle: {
            borderColor: '#0B0B0B',
            borderWidth: 2,
            gapWidth: 1,
          },
          levels: [
            {
              itemStyle: {
                borderWidth: 1,
                borderColor: '#1F1F1F',
                gapWidth: 1,
              },
              color: [
                '#1F3A5F', '#1E4935', '#4A3B18', '#38254A',
                '#2D4255', '#163E32', '#4D2F24', '#2C3E50',
                '#34495E', '#1B3B4B'
              ],
            },
          ],
          data: formattedData,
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

