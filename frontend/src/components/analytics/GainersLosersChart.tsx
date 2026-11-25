import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';

interface StockReturnItem {
  rank: number;
  ticker: string;
  name: string;
  sector: string;
  chg_12m: number;
  tier: string;
}

interface GainersLosersProps {
  gainers: StockReturnItem[];
  losers: StockReturnItem[];
  onSelectStock?: (ticker: string) => void;
}

export const GainersLosersChart: React.FC<GainersLosersProps> = ({
  gainers,
  losers,
  onSelectStock,
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    }

    const myChart = chartInstance.current;

    // 5 top gainers and 5 top losers for compact readable rendering
    const gTop = [...gainers].slice(0, 6).reverse();
    const lTop = [...losers].slice(0, 6).reverse();

    const allItems = [...lTop, ...gTop];
    const categories = allItems.map((item) => item.ticker);
    const values = allItems.map((item) => item.chg_12m);

    const option: echarts.EChartsOption = {
      backgroundColor: '#121212',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#161616',
        borderColor: '#2A2A2A',
        axisPointer: { type: 'shadow' },
        textStyle: { color: '#EDEDED', fontFamily: 'JetBrains Mono', fontSize: 11 },
        formatter: (params: any) => {
          const p = params[0];
          const item = allItems[p.dataIndex];
          if (!item) return '';
          return `<div style="font-family:JetBrains Mono;font-size:11px;">
            <b style="color:#FF9F1A;">${item.ticker}</b> (${item.tier})<br/>
            <span style="color:#8A8A8A;">${item.name} • ${item.sector}</span><br/>
            1Y Return: <b style="color:${item.chg_12m >= 0 ? '#00D26A' : '#FF3B30'}">${item.chg_12m >= 0 ? '+' : ''}${item.chg_12m.toFixed(1)}%</b>
          </div>`;
        },
      },
      grid: {
        left: 60,
        right: 40,
        top: 20,
        bottom: 20,
      },
      xAxis: {
        type: 'value',
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: {
          color: '#8A8A8A',
          fontFamily: 'JetBrains Mono',
          fontSize: 9,
          formatter: (v: number) => `${v}%`,
        },
        splitLine: { lineStyle: { color: '#1A1A1A' } },
      },
      yAxis: {
        type: 'category',
        data: categories,
        axisLine: { lineStyle: { color: '#2A2A2A' } },
        axisLabel: { color: '#FF9F1A', fontFamily: 'JetBrains Mono', fontSize: 10 },
      },
      series: [
        {
          name: '1Y Return',
          type: 'bar',
          data: values.map((val) => ({
            value: val,
            itemStyle: {
              color: val >= 0 ? '#00D26A' : '#FF3B30',
            },
          })),
          label: {
            show: true,
            position: 'right',
            formatter: (p: any) => `${p.value >= 0 ? '+' : ''}${p.value.toFixed(1)}%`,
            color: '#EDEDED',
            fontFamily: 'JetBrains Mono',
            fontSize: 9,
          },
        },
      ],
    };

    myChart.setOption(option);
    myChart.on('click', (params: any) => {
      const ticker = categories[params.dataIndex];
      if (ticker && onSelectStock) {
        onSelectStock(ticker);
      }
    });

    const handleResize = () => myChart.resize();
    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('resize', handleResize);
      myChart.off('click');
    };
  }, [gainers, losers, onSelectStock]);

  return <div ref={chartRef} className="w-full h-[220px]" />;
};

