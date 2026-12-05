import React, { useState } from 'react';
import { IndexData } from '../types';
import { StatCard } from '../components/StatCard';
import { IndexChart } from '../components/IndexChart';
import { SectorBarChart } from '../components/SectorBarChart';
import { MonthlyHeatmapChart } from '../components/analytics/MonthlyHeatmapChart';
import { RollingMetricsChart } from '../components/analytics/RollingMetricsChart';
import { FactorRadarChart } from '../components/analytics/FactorRadarChart';
import { BetaMomentumScatterChart } from '../components/analytics/BetaMomentumScatterChart';
import { MarketCapHistogramChart } from '../components/analytics/MarketCapHistogramChart';
import { TurnoverHistoryChart } from '../components/analytics/TurnoverHistoryChart';
import { TierCompositionChart } from '../components/analytics/TierCompositionChart';
import { SectorTreemapChart } from '../components/analytics/SectorTreemapChart';
import { GainersLosersChart } from '../components/analytics/GainersLosersChart';

interface OverviewTabProps {
  data: IndexData | null;
  loading: boolean;
  error: string | null;
  onSelectStock?: (ticker: string) => void;
  benchmarkName?: string;
  displayBenchmark?: string;
}

export const OverviewTab: React.FC<OverviewTabProps> = ({
  data,
  loading,
  error,
  onSelectStock,
  benchmarkName = 'Nifty 500',
  displayBenchmark = 'NIFTY500',
}) => {
  const [analyticsOpen, setAnalyticsOpen] = useState<boolean>(true);
  const [analyticsSubTab, setAnalyticsSubTab] = useState<'returns' | 'factors' | 'composition'>('returns');

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center text-[#8A8A8A] font-mono text-[13px]">
        Loading index calculation...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="flex-1 flex items-center justify-center text-[#FF3B30] font-mono text-[13px]">
        {error || 'Unable to load index data.'}
      </div>
    );
  }

  const { stat_tiles, health, sector_exposure, series, drawdowns, info, analytics } = data;

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      {/* ROW 1: 4 BIG STAT TILES */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <StatCard
          title={stat_tiles.ret_1y.title}
          value={stat_tiles.ret_1y.value}
          isPositive={stat_tiles.ret_1y.positive}
          explanation={stat_tiles.ret_1y.help}
        />
        <StatCard
          title={stat_tiles.cagr.title}
          value={stat_tiles.cagr.value}
          isPositive={stat_tiles.cagr.positive}
          explanation={stat_tiles.cagr.help}
        />
        <StatCard
          title={stat_tiles.max_drawdown.title}
          value={stat_tiles.max_drawdown.value}
          isPositive={false}
          explanation={stat_tiles.max_drawdown.help}
        />
        <StatCard
          title={stat_tiles.sharpe.title}
          value={stat_tiles.sharpe.value}
          isPositive={stat_tiles.sharpe.positive}
          explanation={stat_tiles.sharpe.help}
        />
      </div>

      {/* AMBER BANNER: IF TIER 2 > 30 */}
      {health.amber_warning && (
        <div className="p-3 bg-[#1B150A] border border-[#FF9F1A]/50 text-[#FF9F1A] rounded-[2px] text-[12px] flex items-center justify-between font-mono">
          <div className="flex items-center gap-2">
            <span className="font-semibold uppercase tracking-wide">Notice:</span>
            <span>{health.warning_message || "More than 30 stocks were chosen with relaxed rules."}</span>
          </div>
          <span className="text-[11px] text-[#EDEDED]">
            {health.t2_count} / {health.n_constituents} Tier 2 stocks
          </span>
        </div>
      )}

      {/* ROW 2: PRIMARY ECHARTS TIME SERIES CHART */}
      <div className="h-[430px]">
        <IndexChart
          series={series}
          drawdowns={drawdowns}
          indexName={info.name}
          indexTicker={info.ticker}
          benchmarkName={benchmarkName || info.benchmark_name || 'Nifty 500'}
          benchmarkKey={displayBenchmark || info.benchmark_key || 'NIFTY500'}
        />
      </div>

      {/* ROW 3: TWO PANELS (TOP 10 SECTORS & INDEX HEALTH) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Panel 1: Top 10 Sectors */}
        <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-3 flex flex-col">
          <div className="flex items-center justify-between pb-2 border-b border-[#222222] mb-2 font-mono">
            <span className="text-[13px] font-semibold text-[#FF9F1A] uppercase tracking-wide">
              Top 10 Sectors
            </span>
            <span className="text-[11px] text-[#8A8A8A]">
              Max Cap: 12 stocks (25.00%)
            </span>
          </div>
          <div className="h-[260px] w-full">
            <SectorBarChart sectors={sector_exposure} />
          </div>
        </div>

        {/* Panel 2: Index Health */}
        <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] p-3 flex flex-col justify-between font-mono">
          <div>
            <div className="flex items-center justify-between pb-2 border-b border-[#222222] mb-3">
              <div className="flex items-center gap-2">
                <span className="text-[13px] font-semibold text-[#FF9F1A] uppercase tracking-wide">
                  Index Health &amp; Composition
                </span>
                <span className="text-[10px] text-[#8A8A8A] border border-[#2A2A2A] px-1.5 py-0.2 bg-[#161616]">
                  {info.name} ({info.ticker})
                </span>
              </div>
              <span className="text-[11px] text-[#00D26A] font-medium">
                Active &amp; Balanced
              </span>
            </div>

            <div className="space-y-3 text-[13px]">
              <div className="flex items-center justify-between py-1.5 border-b border-[#1C1C1C]">
                <span className="text-[#8A8A8A]">Portfolio Holdings</span>
                <span className="text-[#EDEDED] font-semibold">
                  {health.n_constituents} stocks (2.00% each)
                </span>
              </div>

              <div className="flex items-center justify-between py-1.5 border-b border-[#1C1C1C]">
                <div>
                  <span className="text-[#EDEDED] font-medium">Tier 1 Champions</span>
                  <span className="block text-[11px] text-[#8A8A8A]">Passed all strict momentum &amp; trend filters</span>
                </div>
                <span className="text-[#00D26A] font-bold text-[14px]">
                  {health.t1_count}
                </span>
              </div>

              <div className="flex items-center justify-between py-1.5 border-b border-[#1C1C1C]">
                <div>
                  <span className="text-[#EDEDED] font-medium">Tier 2 Safety Net</span>
                  <span className="block text-[11px] text-[#8A8A8A]">Systematic safety rules filled</span>
                </div>
                <span className="text-[#FF9F1A] font-bold text-[14px]">
                  {health.t2_count}
                </span>
              </div>

              <div className="flex items-center justify-between py-1.5 border-b border-[#1C1C1C]">
                <span className="text-[#8A8A8A]">Eligible Midcap Universe</span>
                <span className="text-[#EDEDED]">
                  {health.eligible_universe_size} NSE Midcap Stocks
                </span>
              </div>

              <div className="flex items-center justify-between py-1.5">
                <span className="text-[#8A8A8A]">Quarterly Rebalance Turnover</span>
                <span className="text-[#2D9CFF] font-medium">
                  ~{health.next_rebalance_turnover}%
                </span>
              </div>
            </div>
          </div>

          <div className="mt-4 p-2.5 bg-[#0B0B0B] border border-[#222222] rounded-[2px] text-[11px] text-[#8A8A8A] leading-relaxed">
            Every stock is re-evaluated quarterly against ₹10k–₹100k Cr market cap and ₹5 Cr minimum daily turnover.
            Weights are systematically reset to 2.00% equal weighting.
          </div>
        </div>
      </div>

      {/* ROW 4: COLLAPSIBLE ADVANCED ANALYTICS SECTION */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] overflow-hidden font-mono">
        {/* Accordion Header */}
        <div
          onClick={() => setAnalyticsOpen(!analyticsOpen)}
          className="px-4 py-3 bg-[#161616] border-b border-[#2A2A2A] flex items-center justify-between cursor-pointer hover:bg-[#1A1A1A] transition-colors"
        >
          <div className="flex items-center space-x-3">
            <span className="text-[#FF9F1A] font-bold text-sm tracking-wide">
              {analyticsOpen ? '▼' : '►'} QUANTITATIVE ANALYTICS &amp; FACTOR EXPOSURES
            </span>
            <span className="text-[11px] text-[#8A8A8A]">
              (Heatmap, Rolling Metrics, Factor Radar, Beta vs ROC Scatter, Rebalances)
            </span>
          </div>
          <span className="text-[11px] text-[#2D9CFF]">
            {analyticsOpen ? '[ COLLAPSE - ]' : '[ EXPAND + ]'}
          </span>
        </div>

        {analyticsOpen && analytics && (
          <div className="p-4 space-y-4">
            {/* Sub-navigation bar inside Analytics */}
            <div className="flex border-b border-[#222222] text-xs">
              <button
                onClick={() => setAnalyticsSubTab('returns')}
                className={`px-3 py-1.5 border-r border-[#2A2A2A] font-semibold ${
                  analyticsSubTab === 'returns'
                    ? 'bg-[#181818] text-[#FF9F1A] border-b border-b-[#FF9F1A]'
                    : 'text-[#8A8A8A] hover:text-[#EDEDED]'
                }`}
              >
                1. RETURNS HEATMAP &amp; ROLLING METRICS
              </button>
              <button
                onClick={() => setAnalyticsSubTab('factors')}
                className={`px-3 py-1.5 border-r border-[#2A2A2A] font-semibold ${
                  analyticsSubTab === 'factors'
                    ? 'bg-[#181818] text-[#FF9F1A] border-b border-b-[#FF9F1A]'
                    : 'text-[#8A8A8A] hover:text-[#EDEDED]'
                }`}
              >
                2. FACTOR RADAR &amp; BETA SCATTER SCREEN
              </button>
              <button
                onClick={() => setAnalyticsSubTab('composition')}
                className={`px-3 py-1.5 border-r border-[#2A2A2A] font-semibold ${
                  analyticsSubTab === 'composition'
                    ? 'bg-[#181818] text-[#FF9F1A] border-b border-b-[#FF9F1A]'
                    : 'text-[#8A8A8A] hover:text-[#EDEDED]'
                }`}
              >
                3. SECTOR TREEMAP, TURNOVER &amp; MOVERS
              </button>
            </div>

            {/* SUB-VIEW 1: RETURNS & ROLLING */}
            {analyticsSubTab === 'returns' && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                  <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                    Monthly Returns Heatmap (Year × Month)
                  </div>
                  <MonthlyHeatmapChart data={analytics.monthly_returns} />
                </div>
                <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                  <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                    Rolling 1Y Return &amp; Annualized Volatility
                  </div>
                  <RollingMetricsChart data={analytics.rolling_metrics} />
                </div>
              </div>
            )}

            {/* SUB-VIEW 2: FACTOR RADAR & SCATTER */}
            {analyticsSubTab === 'factors' && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                  <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                    Factor Exposure Radar (Index vs Nifty 500)
                  </div>
                  <FactorRadarChart data={analytics.factor_radar} />
                </div>
                <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                  <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                    Beta (X) vs Momentum ROC (Y) Scatter Screen
                  </div>
                  <BetaMomentumScatterChart
                    data={analytics.scatter_points}
                    onSelectStock={onSelectStock}
                  />
                </div>
              </div>
            )}

            {/* SUB-VIEW 3: SECTOR TREEMAP, TURNOVER & MOVERS */}
            {analyticsSubTab === 'composition' && (
              <div className="space-y-4">
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                    <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                      Sector Exposure Treemap
                    </div>
                    <SectorTreemapChart data={analytics.sector_treemap} />
                  </div>
                  <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                    <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                      Market Cap Distribution (₹10k–₹100k Cr Bins)
                    </div>
                    <MarketCapHistogramChart data={analytics.mcap_distribution} />
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                  <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                    <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                      Quarterly Turnover History (%)
                    </div>
                    <TurnoverHistoryChart data={analytics.turnover_history} />
                  </div>
                  <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                    <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                      Tier 1 vs Tier 2 History Over Time
                    </div>
                    <TierCompositionChart data={analytics.tier_history} />
                  </div>
                  <div className="bg-[#0E0E0E] p-3 border border-[#222222]">
                    <div className="text-xs font-semibold text-[#FF9F1A] uppercase tracking-wide mb-2">
                      Top 1Y Gainers &amp; Laggards
                    </div>
                    <GainersLosersChart
                      gainers={analytics.top_gainers}
                      losers={analytics.top_losers}
                      onSelectStock={onSelectStock}
                    />
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
