import React, { useState } from 'react';
import { TerminalStatus, MetaResponse } from '../types';
import { refreshMarketData, IS_STATIC } from '../api';

interface FooterProps {
  status?: TerminalStatus | null;
  meta?: MetaResponse | null;
  onRefreshData?: () => void;
}

export const Footer: React.FC<FooterProps> = ({ status, meta, onRefreshData }) => {
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [refreshMsg, setRefreshMsg] = useState<string | null>(null);

  const lastRebal =
    meta?.last_rebalance_formatted ||
    meta?.last_rebalance ||
    status?.last_rebalance_formatted ||
    status?.last_rebalance ||
    '-';
  const nextRebal =
    meta?.next_rebalance_formatted ||
    meta?.next_rebalance ||
    status?.next_rebalance_formatted ||
    status?.next_rebalance ||
    '-';
  const dataDate =
    meta?.data_date_formatted ||
    meta?.data_date ||
    status?.data_date_formatted ||
    status?.data_date ||
    '-';
  const todayDate =
    meta?.today_formatted ||
    meta?.today ||
    status?.ist_time?.split(' ')[0] ||
    '-';

  const isStale = meta?.is_stale ?? status?.is_stale ?? false;
  const freshnessStatus = meta?.status || status?.status || (isStale ? 'stale' : 'up_to_date');
  const failedCount = meta?.failed_tickers_count ?? status?.failed_tickers_count ?? 0;
  const errorReason = meta?.error_reason ?? status?.error_reason ?? null;

  const cfgHash = meta?.config_hash || status?.config_hash || '-';
  const builtTime = meta?.built_time || status?.built_time || '-';

  const handleManualRefresh = async () => {
    try {
      setRefreshing(true);
      setRefreshMsg('Refreshing...');
      await refreshMarketData();
      if (onRefreshData) {
        onRefreshData();
      }
      setRefreshMsg('Refreshed');
      setTimeout(() => setRefreshMsg(null), 3000);
    } catch (err: any) {
      console.error('Footer refresh error:', err);
      setRefreshMsg('Failed');
      setTimeout(() => setRefreshMsg(null), 3000);
    } finally {
      setRefreshing(false);
    }
  };

  return (
    <footer className="bg-[#121212] border-t border-[#2A2A2A] px-4 py-1 flex flex-col gap-0.5 text-[11px] text-[#8A8A8A] font-mono select-none shrink-0">
      <div className="flex items-center justify-between gap-3 min-h-[24px]">
        <div className="flex items-center gap-2.5 min-w-0 flex-1 overflow-x-auto">
          <div className="whitespace-nowrap">
            <span>Last Rebalance: </span>
            <span className="text-[#EDEDED] font-mono tabular-nums whitespace-nowrap font-medium">{lastRebal}</span>
          </div>

          <div className="whitespace-nowrap">
            <span>Next Rebalance: </span>
            <span className="text-[#EDEDED] font-mono tabular-nums whitespace-nowrap font-medium">{nextRebal}</span>
          </div>

          <div className="flex items-center gap-1.5 whitespace-nowrap">
            <span>Today: </span>
            <span className="text-[#EDEDED] font-mono tabular-nums whitespace-nowrap font-medium">{todayDate}</span>
          </div>

          {/* Freshness Badge */}
          <div className="flex items-center gap-1.5 whitespace-nowrap">
            {freshnessStatus === 'up_to_date' && !isStale && (
              <span className="px-1.5 py-0.2 bg-[#00D26A]/20 text-[#00D26A] border border-[#00D26A]/50 text-[10px] font-bold whitespace-nowrap">
                Up to date
              </span>
            )}
            {freshnessStatus === 'slightly_delayed' && !isStale && (
              <span className="px-1.5 py-0.2 bg-[#FF9F1A]/20 text-[#FF9F1A] border border-[#FF9F1A]/50 text-[10px] font-bold whitespace-nowrap">
                Slightly delayed
              </span>
            )}
            {(freshnessStatus === 'stale' || isStale) && (
              <span className="px-1.5 py-0.2 bg-[#FF3B30]/20 text-[#FF3B30] border border-[#FF3B30]/50 text-[10px] font-bold whitespace-nowrap">
                Snapshot
              </span>
            )}

            {/* Failed Refresh Warning Tooltip */}
            {(failedCount > 0 || errorReason) && (
              <span
                className="px-1.5 py-0.2 bg-[#FF3B30]/20 text-[#FF3B30] border border-[#FF3B30]/50 text-[10px] font-bold cursor-help whitespace-nowrap"
                title={`Refresh warning: ${failedCount} tickers failed (${errorReason || 'Network/offline'})`}
              >
                ⚠️ {failedCount} failed
              </span>
            )}

            {/* Refresh Data Button */}
            <button
              onClick={handleManualRefresh}
              disabled={refreshing || IS_STATIC}
              className="px-2 py-0.2 bg-[#1A1A1A] hover:bg-[#252525] text-[#EDEDED] hover:text-[#FF9F1A] border border-[#333333] hover:border-[#FF9F1A] text-[10px] font-bold transition-colors whitespace-nowrap disabled:opacity-40 disabled:cursor-not-allowed"
              title={
                IS_STATIC
                  ? 'Disabled in static demo mode (precomputed results)'
                  : 'Incrementally download missing days up to most recent trading day'
              }
            >
              {IS_STATIC ? '↻ Refresh disabled (Demo)' : (refreshing ? 'Refreshing...' : (refreshMsg || '↻ Refresh data'))}
            </button>
          </div>

          {/* Fundamentals Model Status Badge */}
          {!(meta?.has_real_fundamentals ?? status?.has_real_fundamentals ?? false) && (
            <span
              className="px-2 py-0.5 bg-[#FF9F1A]/10 text-[#FF9F1A] border border-[#FF9F1A]/40 text-[10px] font-semibold cursor-help whitespace-nowrap"
              title={`Inactive factors: ${(meta?.inactive_factors || status?.inactive_factors || [
                'Quality (ROE, ROCE, D/E, IC)',
                'Growth (Sales & EPS CAGR)',
                'Value (P/E, P/B, EV/EBITDA, PEG)',
                'Cash Flow (CFO/PAT, FCF)',
                'Safety (Pledge, Piotroski)'
              ]).join(', ')}`}
            >
              ⚠️ FUNDAMENTALS NOT LOADED: price-factor model only
            </span>
          )}

          <div
            className="hidden lg:flex items-center gap-1.5 text-[10px] bg-[#1A1A1A] px-2 py-0.5 border border-[#2A2A2A] whitespace-nowrap shrink-0"
            title={`Built: ${builtTime}`}
          >
            <span className="text-[#FF9F1A]">Config:</span>
            <span className="text-[#EDEDED] font-bold whitespace-nowrap tabular-nums">{cfgHash}</span>
            <span className="hidden 2xl:inline text-[#8A8A8A] whitespace-nowrap tabular-nums">| Built: {builtTime}</span>
          </div>
        </div>

        <div className="flex items-center gap-2 whitespace-nowrap shrink-0">
          <span className="text-[#FF9F1A] font-semibold whitespace-nowrap">Educational research tool.</span>
        </div>
      </div>

      <div className="flex items-center justify-between text-[10px] text-[#777777] border-t border-[#1B1B1B] pt-0.5">
        <span className="tabular-nums">
          Backtest data through: <strong className="text-[#BDBDBD] font-medium">{dataDate}</strong>
        </span>
        <span className="hidden md:inline">
          Not investment advice. Backtest uses current share counts and price-based factors; results may be optimistic.
        </span>
      </div>
    </footer>
  );
};
