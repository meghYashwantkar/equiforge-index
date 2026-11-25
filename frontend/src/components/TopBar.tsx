import React from 'react';
import { TerminalStatus } from '../types';

interface TopBarProps {
  status: TerminalStatus | null;
  selectedIndex: 'aggressive' | 'volatile';
  volatileMode: 'high' | 'low';
  onSelectIndex: (idx: 'aggressive' | 'volatile') => void;
  onSelectVolatileMode: (mode: 'high' | 'low') => void;
  onOpenSettings: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  status,
  selectedIndex,
  volatileMode,
  onSelectIndex,
  onSelectVolatileMode,
  onOpenSettings,
}) => {
  const appName = status?.app_name || 'Equiforge';
  const cfgHash = status?.config_hash || '74001d4f';
  const benchPrice = status ? status.benchmark_price.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : '61,140.28';
  const benchChg = status ? status.benchmark_change_pct : -2.16;
  const isBenchPos = benchChg >= 0;

  return (
    <header className="h-[52px] bg-[#121212] border-b border-[#2A2A2A] px-4 flex items-center justify-between select-none font-mono">
      {/* LEFT: APP NAME + CONFIG STAMP + SETTINGS BTN */}
      <div className="flex items-center gap-3">
        <div className="text-[17px] font-bold tracking-tight text-[#FF9F1A] flex items-center gap-2">
          <span>{appName}</span>
          <span className="text-[10px] text-[#8A8A8A] border border-[#2A2A2A] px-1.5 py-0.5 rounded-[2px] tracking-normal font-medium bg-[#181818]">
            IMG100
          </span>
        </div>

        <div className="hidden md:flex items-center gap-1.5 text-[11px] bg-[#1A1A1A] border border-[#333333] px-2 py-1">
          <span className="text-[#8A8A8A]">Config:</span>
          <span className="text-[#EDEDED] font-bold">{cfgHash}</span>
        </div>

        <button
          onClick={onOpenSettings}
          className="px-2.5 py-1 text-[11px] font-bold bg-[#1A261A] hover:bg-[#203620] text-[#00D26A] border border-[#00D26A]/50 transition-colors flex items-center gap-1"
          title="Edit quant parameters, view sensitivity matrix & preview entering/exiting stocks"
        >
          <span>⚙️ PARAMETERS</span>
        </button>
      </div>

      {/* CENTER: BIG TOGGLE BUTTONS + HIGH/LOW SWITCH */}
      <div className="flex items-center gap-2">
        <div className="inline-flex bg-[#0B0B0B] border border-[#2A2A2A] p-0.5 rounded-[2px]">
          <button
            onClick={() => onSelectIndex('aggressive')}
            className={`px-4 py-1.5 text-[12px] font-medium transition-colors rounded-[2px] ${
              selectedIndex === 'aggressive'
                ? 'bg-[#FF9F1A] text-[#0B0B0B] font-bold'
                : 'text-[#8A8A8A] hover:text-[#EDEDED]'
            }`}
          >
            Aggressive Growth
          </button>
          <button
            onClick={() => onSelectIndex('volatile')}
            className={`px-4 py-1.5 text-[12px] font-medium transition-colors rounded-[2px] ${
              selectedIndex === 'volatile'
                ? 'bg-[#FF9F1A] text-[#0B0B0B] font-bold'
                : 'text-[#8A8A8A] hover:text-[#EDEDED]'
            }`}
          >
            Volatile
          </button>
        </div>

        {/* Small High / Low switch when Volatile is selected */}
        {selectedIndex === 'volatile' && (
          <div className="inline-flex items-center bg-[#0B0B0B] border border-[#2A2A2A] p-0.5 rounded-[2px] text-[11px]">
            <button
              onClick={() => onSelectVolatileMode('high')}
              className={`px-2.5 py-1 rounded-[2px] transition-colors ${
                volatileMode === 'high'
                  ? 'bg-[#2D9CFF] text-white font-bold'
                  : 'text-[#8A8A8A] hover:text-[#EDEDED]'
              }`}
            >
              High
            </button>
            <button
              onClick={() => onSelectVolatileMode('low')}
              className={`px-2.5 py-1 rounded-[2px] transition-colors ${
                volatileMode === 'low'
                  ? 'bg-[#2D9CFF] text-white font-bold'
                  : 'text-[#8A8A8A] hover:text-[#EDEDED]'
              }`}
            >
              Low
            </button>
          </div>
        )}
      </div>

      {/* RIGHT: BENCHMARK LEVEL & % CHANGE */}
      <div className="flex items-center gap-3 text-right">
        <div>
          <div className="text-[10px] text-[#8A8A8A] leading-tight uppercase">
            Nifty 500 Benchmark
          </div>
          <div className="text-[12px] flex items-center justify-end gap-1.5 leading-tight mt-0.5">
            <span className="text-[#EDEDED]">{benchPrice}</span>
            <span className={`font-bold ${isBenchPos ? 'text-[#00D26A]' : 'text-[#FF3B30]'}`}>
              {isBenchPos ? '+' : ''}{benchChg.toFixed(2)}%
            </span>
          </div>
        </div>
        <div className="h-2 w-2 rounded-full bg-[#00D26A] shadow-[0_0_6px_#00D26A]" title="Engine Active" />
      </div>
    </header>
  );
};
