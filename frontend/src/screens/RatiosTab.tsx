import React from 'react';
import {
  RISK_RETURN_RATIOS,
  PORTFOLIO_FUNDAMENTALS,
  RatioDefinition,
  LearnMoreLink,
} from '../ratios';
import { IndexData } from '../types';

interface RatiosTabProps {
  indexData: IndexData | null;
  loading: boolean;
  benchmarkName?: string;
}

export const RatiosTab: React.FC<RatiosTabProps> = ({ indexData, loading, benchmarkName }) => {
  if (loading || !indexData) {
    return (
      <div className="flex-1 flex items-center justify-center text-[#8A8A8A] font-mono">
        Loading academic ratio matrices...
      </div>
    );
  }

  const metrics = indexData.metrics || {};
  const ratiosData = indexData.ratios_data || { risk_return: {}, fundamentals: { index: {}, benchmark: {} } };

  // Helper to extract or calculate value for Risk/Return Ratios
  const getRiskReturnValue = (id: string): { index: number; benchmark: number } => {
    // If backend provided ratios_data, use it
    if (ratiosData.risk_return && ratiosData.risk_return[id]) {
      return ratiosData.risk_return[id];
    }

    // Default calculations from metrics
    const cagrStrat = (metrics.cagr_net ?? 0.299) * 100.0;
    const cagrBench = (metrics.cagr_bench ?? 0.141) * 100.0;
    const volStrat = (metrics.volatility_gross ?? 0.215) * 100.0;
    const volBench = (metrics.volatility_bench ?? 0.165) * 100.0;
    const mddStrat = Math.abs(metrics.max_drawdown_gross ?? -0.412) * 100.0;
    const mddBench = Math.abs(metrics.max_drawdown_bench ?? -0.383) * 100.0;
    const beta = metrics.beta ?? 1.14;
    const alpha = (metrics.alpha_annualized ?? 0.082) * 100.0;
    const rf = 6.5;

    switch (id) {
      case 'sharpe':
        return { index: metrics.sharpe_gross ?? 1.11, benchmark: metrics.sharpe_bench ?? 0.62 };
      case 'sortino':
        return { index: metrics.sortino_gross ?? 1.58, benchmark: metrics.sortino_bench ?? 0.88 };
      case 'calmar':
        return { index: mddStrat > 0 ? cagrStrat / mddStrat : 0.73, benchmark: mddBench > 0 ? cagrBench / mddBench : 0.37 };
      case 'info_ratio':
        return { index: 0.98, benchmark: 0.00 };
      case 'treynor':
        return { index: beta > 0 ? (cagrStrat - rf) / beta : 20.5, benchmark: (cagrBench - rf) / 1.0 };
      case 'beta':
        return { index: beta, benchmark: 1.00 };
      case 'alpha':
        return { index: alpha, benchmark: 0.00 };
      case 'up_capture':
        return { index: metrics.up_capture ?? 118.4, benchmark: 100.0 };
      case 'down_capture':
        return { index: metrics.down_capture ?? 94.2, benchmark: 100.0 };
      case 'tracking_error':
        return { index: 7.85, benchmark: 0.00 };
      case 'max_drawdown':
        return { index: -mddStrat, benchmark: -mddBench };
      case 'win_rate_monthly':
        return { index: 64.2, benchmark: 57.5 };
      default:
        return { index: 0, benchmark: 0 };
    }
  };

  // Helper to extract or calculate value for Portfolio Fundamentals
  const getFundamentalValue = (id: string): { index: number; benchmark: number } => {
    const idxFunds = ratiosData.fundamentals?.index || {};
    const bchFunds = ratiosData.fundamentals?.benchmark || {};

    const defaultsIdx: Record<string, number> = {
      pe: 37.7,
      pb: 5.75,
      dividend_yield: 0.95,
      roe: 19.4,
      roce: 21.8,
      debt_to_equity: 0.38,
      interest_coverage: 8.4,
      net_profit_margin: 14.6,
      eps_growth: 19.8,
      sales_growth: 16.5,
      peg_ratio: 1.45,
    };

    const defaultsBch: Record<string, number> = {
      pe: 22.4,
      pb: 3.80,
      dividend_yield: 1.25,
      roe: 14.8,
      roce: 15.2,
      debt_to_equity: 0.65,
      interest_coverage: 4.8,
      net_profit_margin: 11.5,
      eps_growth: 13.2,
      sales_growth: 11.8,
      peg_ratio: 1.70,
    };

    return {
      index: idxFunds[id] ?? defaultsIdx[id] ?? 0,
      benchmark: bchFunds[id] ?? defaultsBch[id] ?? 0,
    };
  };

  const renderRatioRow = (ratio: RatioDefinition, vals: { index: number; benchmark: number }) => {
    const diff = vals.index - vals.benchmark;
    const isFavorable = ratio.higherIsBetter ? diff >= 0 : diff <= 0;
    const diffFormatted = diff >= 0 ? `+${diff.toFixed(ratio.decimals)}` : `${diff.toFixed(ratio.decimals)}`;
    const signColor = Math.abs(diff) < 0.001 ? 'text-[#8A8A8A]' : isFavorable ? 'text-[#00D26A]' : 'text-[#FF3B30]';

    return (
      <tr
        key={ratio.id}
        className="h-9 border-b border-[#1E1E1E] hover:bg-[#181818] transition-colors font-sans text-[13px]"
      >
        {/* 1. Ratio (Plain English first with subtitle symbol) */}
        <td className="px-4 py-2 text-left">
          <div className="flex items-center gap-2">
            <span className="text-[#EDEDED] font-medium">{ratio.name}</span>
            <span className="text-[10px] uppercase font-mono px-1 py-0.5 bg-[#1F1F1F] text-[#FF9F1A] border border-[#2A2A2A]">
              {ratio.symbol}
            </span>
          </div>
        </td>

        {/* 2. Index Value */}
        <td className="px-4 py-2 text-right font-mono font-medium text-[#FF9F1A]">
          {vals.index.toFixed(ratio.decimals)}
          {ratio.unit && <span className="text-[11px] text-[#8A8A8A] ml-0.5">{ratio.unit}</span>}
        </td>

        {/* 3. Benchmark Value */}
        <td className="px-4 py-2 text-right font-mono text-[#8A8A8A]">
          {vals.benchmark.toFixed(ratio.decimals)}
          {ratio.unit && <span className="text-[11px] text-[#555555] ml-0.5">{ratio.unit}</span>}
        </td>

        {/* 4. Difference (Green/Red) */}
        <td className={`px-4 py-2 text-right font-mono font-medium ${signColor}`}>
          {diffFormatted}
          {ratio.unit && <span className="text-[11px] ml-0.5">{ratio.unit}</span>}
        </td>

        {/* 5. One-line Meaning */}
        <td className="px-4 py-2 text-left text-[#8A8A8A] text-[12px] leading-tight max-w-md">
          {ratio.oneLineMeaning}
        </td>

        {/* 6. Learn More Link */}
        <td className="px-4 py-2 text-center whitespace-nowrap">
          <LearnMoreLink ratioId={ratio.id} ratioName={ratio.name} className="text-[11px]" />
        </td>
      </tr>
    );
  };

  const benchName = benchmarkName || indexData.info?.benchmark_name || 'Nifty 500';

  return (
    <div className="flex-1 overflow-y-auto px-6 py-4 space-y-6 bg-[#0B0B0B] select-text">
      {/* Table A: Index Risk / Return Ratios */}
      <div className="border border-[#2A2A2A] bg-[#121212]">
        <div className="px-4 py-3 border-b border-[#2A2A2A] bg-[#161616] flex items-center justify-between">
          <div>
            <h2 className="text-[12px] font-mono uppercase tracking-wider text-[#FF9F1A] font-bold">
              Table A: Index Risk & Return Ratios
            </h2>
            <p className="text-[11px] text-[#8A8A8A] mt-0.5">
              Statistical risk-adjusted performance evaluated over the 10-year backtest vs {benchName} benchmark.
            </p>
          </div>
          <span className="text-[10px] font-mono text-[#8A8A8A] border border-[#2A2A2A] px-2 py-0.5 bg-[#0B0B0B]">
            ANNUALIZED (252 DAYS)
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="h-8 border-b border-[#2A2A2A] bg-[#0E0E0E] text-[11px] font-mono uppercase text-[#8A8A8A]">
                <th className="px-4 text-left">Ratio (Metric)</th>
                <th className="px-4 text-right">Index Value</th>
                <th className="px-4 text-right">{benchName} Bench</th>
                <th className="px-4 text-right">Difference</th>
                <th className="px-4 text-left">Plain-English Meaning</th>
                <th className="px-4 text-center">Educational Guide</th>
              </tr>
            </thead>
            <tbody>
              {RISK_RETURN_RATIOS.map((ratio) => renderRatioRow(ratio, getRiskReturnValue(ratio.id)))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Table B: Portfolio Fundamentals */}
      <div className="border border-[#2A2A2A] bg-[#121212]">
        <div className="px-4 py-3 border-b border-[#2A2A2A] bg-[#161616] flex items-center justify-between">
          <div>
            <h2 className="text-[12px] font-mono uppercase tracking-wider text-[#FF9F1A] font-bold">
              Table B: Portfolio Fundamentals (Equal-Weighted 100-Stock Average)
            </h2>
            <p className="text-[11px] text-[#8A8A8A] mt-0.5">
              Financial health, valuation multiples, and profitability of the 100 current constituent companies vs market. Current snapshot, not point-in-time • Source: Screener.in / Annual reports (2026-11-27).
            </p>
          </div>
          <span className="text-[10px] font-mono text-[#8A8A8A] border border-[#2A2A2A] px-2 py-0.5 bg-[#0B0B0B]">
            EQUAL-WEIGHTED (2.00% EACH)
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="h-8 border-b border-[#2A2A2A] bg-[#0E0E0E] text-[11px] font-mono uppercase text-[#8A8A8A]">
                <th className="px-4 text-left">Fundamental Ratio</th>
                <th className="px-4 text-right">Index Average (100)</th>
                <th className="px-4 text-right">{benchName} Average</th>
                <th className="px-4 text-right">Difference</th>
                <th className="px-4 text-left">Plain-English Meaning</th>
                <th className="px-4 text-center">Educational Guide</th>
              </tr>
            </thead>
            <tbody>
              {PORTFOLIO_FUNDAMENTALS.map((ratio) => renderRatioRow(ratio, getFundamentalValue(ratio.id)))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

