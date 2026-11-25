import React from 'react';
import { TerminalStatus, MetaResponse } from '../types';

interface FooterProps {
  status?: TerminalStatus | null;
  meta?: MetaResponse | null;
}

export const Footer: React.FC<FooterProps> = ({ status, meta }) => {
  // Use metadata endpoint values strictly, with fallback to status if available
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
  const isStale = meta?.is_stale ?? status?.is_stale ?? false;
  const cfgHash = meta?.config_hash || status?.config_hash || '-';
  const builtTime = meta?.built_time || status?.built_time || '-';

  return (
    <footer className="h-[28px] bg-[#121212] border-t border-[#2A2A2A] px-4 flex items-center justify-between text-[11px] text-[#8A8A8A] font-mono select-none shrink-0">
      <div className="flex items-center gap-4">
        <div className="whitespace-nowrap">
          <span>Last Rebalance: </span>
          <span className="text-[#EDEDED] font-mono tabular-nums whitespace-nowrap font-medium">{lastRebal}</span>
        </div>
        <div className="whitespace-nowrap">
          <span>Next Rebalance: </span>
          <span className="text-[#EDEDED] font-mono tabular-nums whitespace-nowrap font-medium">{nextRebal}</span>
        </div>
        <div className="flex items-center gap-1.5 whitespace-nowrap">
          <span>Data as of: </span>
          <span className="text-[#EDEDED] font-mono tabular-nums whitespace-nowrap font-medium">{dataDate}</span>
          {isStale && (
            <span className="px-1.5 py-0.2 bg-[#FF3B30]/20 text-[#FF3B30] border border-[#FF3B30]/50 text-[10px] font-bold tracking-wide whitespace-nowrap tabular-nums font-mono">
              Data is stale
            </span>
          )}
        </div>
        <div className="hidden lg:flex items-center gap-1.5 text-[10px] bg-[#1A1A1A] px-2 py-0.5 border border-[#2A2A2A]">
          <span className="text-[#FF9F1A]">Config:</span>
          <span className="text-[#EDEDED] font-bold whitespace-nowrap tabular-nums">{cfgHash}</span>
          <span className="text-[#8A8A8A] whitespace-nowrap tabular-nums">| Built: {builtTime}</span>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <span className="text-[#FF9F1A] font-semibold whitespace-nowrap">Educational research tool.</span>
        <span className="text-[#EDEDED] hidden xl:inline whitespace-nowrap">
          Not investment advice. Backtest uses current share counts and fundamentals; results may be optimistic.
        </span>
      </div>
    </footer>
  );
};
