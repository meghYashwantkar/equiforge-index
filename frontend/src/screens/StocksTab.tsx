import React, { useState, useMemo } from 'react';
import { ConstituentItem } from '../types';
import { StockDrawer } from './StockDrawer';
import { Sparkline } from '../components/Sparkline';
import { screenerUrl } from '../screener_overrides';

interface StocksTabProps {
  constituents: ConstituentItem[];
  t1Count: number;
  t2Count: number;
  loading: boolean;
  indexName?: string;
  indexTicker?: string;
}

type SortField =
  | 'rank'
  | 'name'
  | 'sector'
  | 'market_cap_cr'
  | 'price'
  | 'chg_1m'
  | 'chg_12m'
  | 'composite_score'
  | 'tier'
  | 'beta'
  | 'atr_pct'
  | 'vol_252d'
  | 'dist_52w_high'
  | 'roe'
  | 'roce'
  | 'debt_to_equity'
  | 'pe'
  | 'sales_growth'
  | 'eps_growth';

export const StocksTab: React.FC<StocksTabProps> = ({
  constituents,
  t1Count,
  t2Count,
  loading,
  indexName = 'Equiforge Aggressive 50',
  indexTicker = 'NMAG50',
}) => {
  const [search, setSearch] = useState('');
  const [sectorFilter, setSectorFilter] = useState('ALL');
  const [tierFilter, setTierFilter] = useState('ALL');
  const [showMoreCols, setShowMoreCols] = useState(false);
  const [sortField, setSortField] = useState<SortField>('rank');
  const [sortAsc, setSortAsc] = useState(true);
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);

  // Collect unique sectors
  const sectors = useMemo(() => {
    const set = new Set<string>();
    constituents.forEach((c) => {
      if (c.sector) set.add(c.sector);
    });
    return Array.from(set).sort();
  }, [constituents]);

  // Filter & Sort
  const filteredStocks = useMemo(() => {
    return constituents
      .filter((s) => {
        const matchSearch =
          s.ticker.toLowerCase().includes(search.toLowerCase()) ||
          s.name.toLowerCase().includes(search.toLowerCase());
        const matchSector = sectorFilter === 'ALL' || s.sector === sectorFilter;
        const matchTier = tierFilter === 'ALL' || s.tier === tierFilter;
        return matchSearch && matchSector && matchTier;
      })
      .sort((a, b) => {
        let valA: any = a[sortField];
        let valB: any = b[sortField];

        if (typeof valA === 'string') {
          return sortAsc ? valA.localeCompare(valB) : valB.localeCompare(valA);
        }
        return sortAsc ? (valA ?? 0) - (valB ?? 0) : (valB ?? 0) - (valA ?? 0);
      });
  }, [constituents, search, sectorFilter, tierFilter, sortField, sortAsc]);

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(field === 'rank' || field === 'name' || field === 'sector');
    }
  };

  const handleDownloadCSV = () => {
    if (!constituents.length) return;
    const headers = [
      'Rank',
      'Ticker',
      'Name',
      'Sector',
      'Tier',
      'Market Cap (Cr)',
      'Price',
      '1M Return (%)',
      '12M Return (%)',
      'Factor Score',
      'Beta',
      'Volatility (%)',
      'ATR (%)',
      '52W High Distance (%)',
      'ROE (%)',
      'ROCE (%)',
      'D/E',
      'P/E',
      'Sales CAGR (%)',
      'EPS CAGR (%)',
      'Why Here',
    ];

    const rows = constituents.map((c) => [
      c.rank,
      c.ticker,
      `"${c.name.replace(/"/g, '""')}"`,
      `"${c.sector}"`,
      c.tier,
      c.market_cap_cr.toFixed(1),
      c.price.toFixed(2),
      c.chg_1m.toFixed(2),
      c.chg_12m.toFixed(2),
      c.composite_score.toFixed(2),
      c.beta.toFixed(2),
      c.vol_252d.toFixed(1),
      c.atr_pct.toFixed(2),
      c.dist_52w_high.toFixed(1),
      c.roe?.toFixed(1) ?? 'N/A',
      c.roce?.toFixed(1) ?? 'N/A',
      c.debt_to_equity?.toFixed(2) ?? 'N/A',
      c.pe?.toFixed(1) ?? 'N/A',
      c.sales_growth?.toFixed(1) ?? 'N/A',
      c.eps_growth?.toFixed(1) ?? 'N/A',
      `"${c.why_here.replace(/"/g, '""')}"`,
    ]);

    const csvContent = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    const slug = indexName.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
    link.setAttribute('download', `${slug}_constituents.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="flex-1 flex flex-col p-4 overflow-hidden select-none font-mono">
      {/* HEADER SUMMARY BAR */}
      <div className="bg-[#121212] border border-[#2A2A2A] rounded-[2px] px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="text-[13px] flex items-center gap-2 flex-wrap">
          <span className="font-semibold text-[#EDEDED]">{indexName}</span>
          <span className="text-[10px] text-[#8A8A8A] border border-[#2A2A2A] px-1.5 py-0.2 bg-[#161616]">
            {indexTicker}
          </span>
          <span className="px-1.5 py-0.5 text-[10px] font-bold bg-[#00D26A]/20 text-[#00D26A] border border-[#00D26A]/40 uppercase tracking-wider rounded-[2px] tabular-nums font-mono">
            {constituents[0]?.rebalance_label || 'Current'}
          </span>
          <span className="font-semibold text-[#FF9F1A]">50 stocks</span>
          {constituents[0]?.as_of_date_formatted && (
            <>
              <span className="text-[#8A8A8A]">&bull;</span>
              <span className="text-[#8A8A8A] tabular-nums whitespace-nowrap">
                Rebalance date: <span className="text-[#EDEDED] font-mono">{constituents[0].as_of_date_formatted}</span>
              </span>
            </>
          )}
          <span className="text-[#8A8A8A]">&bull;</span>
          <span className="text-[#00D26A] font-medium">Tier 1: {t1Count}</span>
          <span className="text-[#8A8A8A]">&bull;</span>
          <span className="text-[#FF9F1A] font-medium">Tier 2: {t2Count}</span>
          <span className="text-[#8A8A8A]">&bull;</span>
          <span className="text-[#EDEDED]">Equal weight 2.00% each</span>
          <span className="text-[#8A8A8A]">&bull;</span>
          <span className="text-[#8A8A8A]">Max sector cap: 12 stocks</span>
        </div>

        {/* TOP RIGHT: DOWNLOAD CSV */}
        <button
          onClick={handleDownloadCSV}
          className="px-3 py-1 bg-[#1E1E1E] border border-[#3A3A3A] hover:border-[#FF9F1A] text-[#EDEDED] text-[12px] font-medium rounded-[2px] transition-colors flex items-center gap-1.5"
        >
          <span>Download CSV</span>
        </button>
      </div>

      {/* FILTER & SEARCH ROW */}
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3 text-[12px]">
        <div className="flex items-center gap-2 flex-wrap">
          {/* Search Box */}
          <input
            type="text"
            placeholder="Search stock or ticker..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-56 bg-[#121212] border border-[#2A2A2A] text-[#EDEDED] px-2.5 py-1.5 rounded-[2px] text-[12px] placeholder-[#8A8A8A] focus:outline-none focus:border-[#FF9F1A]"
          />

          {/* Sector Dropdown */}
          <select
            value={sectorFilter}
            onChange={(e) => setSectorFilter(e.target.value)}
            className="bg-[#121212] border border-[#2A2A2A] text-[#EDEDED] px-2.5 py-1.5 rounded-[2px] text-[12px] focus:outline-none focus:border-[#FF9F1A]"
          >
            <option value="ALL">All Sectors ({sectors.length})</option>
            {sectors.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>

          {/* Tier Dropdown */}
          <select
            value={tierFilter}
            onChange={(e) => setTierFilter(e.target.value)}
            className="bg-[#121212] border border-[#2A2A2A] text-[#EDEDED] px-2.5 py-1.5 rounded-[2px] text-[12px] focus:outline-none focus:border-[#FF9F1A]"
          >
            <option value="ALL">All Tiers</option>
            <option value="T1">Tier 1 Only ({t1Count})</option>
            <option value="T2">Tier 2 Only ({t2Count})</option>
          </select>
        </div>

        {/* Toggle More Columns Button */}
        <button
          onClick={() => setShowMoreCols(!showMoreCols)}
          className={`px-3 py-1.5 rounded-[2px] border text-[12px] transition-colors ${
            showMoreCols
              ? 'bg-[#2D9CFF]/20 text-[#2D9CFF] border-[#2D9CFF]/40 font-medium'
              : 'bg-[#121212] text-[#8A8A8A] border-[#2A2A2A] hover:text-[#EDEDED]'
          }`}
        >
          {showMoreCols ? 'Hide extra columns' : 'Show more columns (+ Fundamentals)'}
        </button>
        <span className="text-[10px] text-[#8A8A8A] italic hidden md:inline ml-2">
          Fundamentals: Current snapshot, not point-in-time • Source: Screener.in / Annual reports (2026-11-27). Missing values marked N/A.
        </span>
      </div>

      {/* TABLE CONTAINER */}
      <div className="flex-1 bg-[#121212] border border-[#2A2A2A] rounded-[2px] overflow-x-auto overflow-y-auto">
        {loading ? (
          <div className="text-center py-16 text-[#8A8A8A] text-[13px]">
            Loading 50 constituents...
          </div>
        ) : (
          <table className="w-full text-left border-collapse text-[12px]">
            <thead className="bg-[#161616] sticky top-0 border-b border-[#2A2A2A] text-[11px] font-medium text-[#8A8A8A] uppercase tracking-wider select-none z-10">
              <tr>
                <th
                  onClick={() => handleSort('rank')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-left w-12"
                >
                  Rank {sortField === 'rank' ? (sortAsc ? '▲' : '▼') : ''}
                </th>
                <th
                  onClick={() => handleSort('name')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-left min-w-[170px]"
                >
                  Company Name {sortField === 'name' ? (sortAsc ? '▲' : '▼') : ''}
                </th>
                <th
                  onClick={() => handleSort('sector')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-left"
                >
                  Sector {sortField === 'sector' ? (sortAsc ? '▲' : '▼') : ''}
                </th>
                <th
                  onClick={() => handleSort('market_cap_cr')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                >
                  Market Cap (Cr) {sortField === 'market_cap_cr' ? (sortAsc ? '▲' : '▼') : ''}
                </th>
                <th
                  onClick={() => handleSort('price')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                >
                  Price (₹) {sortField === 'price' ? (sortAsc ? '▲' : '▼') : ''}
                </th>
                <th className="py-2.5 px-3 text-center w-24">60D Trend</th>
                <th
                  onClick={() => handleSort('chg_1m')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                >
                  1M % {sortField === 'chg_1m' ? (sortAsc ? '▲' : '▼') : ''}
                </th>
                <th
                  onClick={() => handleSort('chg_12m')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                >
                  12M % {sortField === 'chg_12m' ? (sortAsc ? '▲' : '▼') : ''}
                </th>
                <th
                  onClick={() => handleSort('composite_score')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                >
                  Score {sortField === 'composite_score' ? (sortAsc ? '▲' : '▼') : ''}
                </th>
                <th
                  onClick={() => handleSort('tier')}
                  className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-center w-16"
                >
                  Tier {sortField === 'tier' ? (sortAsc ? '▲' : '▼') : ''}
                </th>

                {/* MORE COLUMNS */}
                {showMoreCols && (
                  <>
                    <th
                      onClick={() => handleSort('beta')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      Beta {sortField === 'beta' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('vol_252d')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      Vol % {sortField === 'vol_252d' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('atr_pct')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      ATR % {sortField === 'atr_pct' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('dist_52w_high')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      52W-H Dist {sortField === 'dist_52w_high' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('roe')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      ROE % {sortField === 'roe' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('roce')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      ROCE % {sortField === 'roce' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('debt_to_equity')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      D/E {sortField === 'debt_to_equity' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('pe')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      P/E {sortField === 'pe' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('sales_growth')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      Sales CAGR {sortField === 'sales_growth' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                    <th
                      onClick={() => handleSort('eps_growth')}
                      className="py-2.5 px-3 cursor-pointer hover:text-[#FF9F1A] text-right"
                    >
                      EPS CAGR {sortField === 'eps_growth' ? (sortAsc ? '▲' : '▼') : ''}
                    </th>
                  </>
                )}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E1E1E]">
              {filteredStocks.map((stock) => {
                const is1mPos = stock.chg_1m >= 0;
                const is12mPos = stock.chg_12m >= 0;

                return (
                  <tr
                    key={stock.ticker}
                    onClick={() => setSelectedTicker(stock.full_ticker)}
                    className="h-[32px] hover:bg-[#1A1A1A] cursor-pointer transition-colors"
                    title={stock.why_here}
                  >
                    <td className="py-1 px-3 text-[#8A8A8A] text-left">{stock.rank}</td>
                    <td className="py-1 px-3">
                      <div className="font-medium text-[#EDEDED] flex items-center gap-1.5">
                        <a
                          href={screenerUrl(stock.ticker)}
                          target="_blank"
                          rel="noopener noreferrer"
                          onClick={(e) => e.stopPropagation()}
                          className="flex items-center gap-1.5 group text-[#EDEDED] hover:text-[#FF9F1A] transition-colors"
                          title={`Open ${stock.name} (${stock.ticker}) on Screener.in ↗`}
                        >
                          <span className="truncate max-w-[160px] group-hover:underline">
                            {stock.name}
                          </span>
                          <span className="text-[11px] text-[#FF9F1A] font-mono group-hover:underline">
                            {stock.ticker} ↗
                          </span>
                        </a>
                      </div>
                    </td>
                    <td className="py-1 px-3 text-[#8A8A8A] text-[11px] truncate max-w-[120px]">
                      {stock.sector}
                    </td>
                    <td className="py-1 px-3 text-right text-[#EDEDED]">
                      ₹{stock.market_cap_cr.toLocaleString('en-IN', { maximumFractionDigits: 0 })}
                    </td>
                    <td className="py-1 px-3 text-right text-[#EDEDED]">₹{stock.price.toFixed(2)}</td>
                    <td className="py-1 px-3 text-center">
                      <Sparkline data={stock.sparkline} width={70} height={18} />
                    </td>
                    <td
                      className={`py-1 px-3 text-right font-medium ${
                        is1mPos ? 'text-[#00D26A]' : 'text-[#FF3B30]'
                      }`}
                    >
                      {is1mPos ? '+' : ''}
                      {stock.chg_1m.toFixed(2)}%
                    </td>
                    <td
                      className={`py-1 px-3 text-right font-medium ${
                        is12mPos ? 'text-[#00D26A]' : 'text-[#FF3B30]'
                      }`}
                    >
                      {is12mPos ? '+' : ''}
                      {stock.chg_12m.toFixed(2)}%
                    </td>
                    <td className="py-1 px-3 text-right text-[#FF9F1A] font-semibold">
                      {stock.composite_score.toFixed(1)}
                    </td>
                    <td className="py-1 px-3 text-center">
                      <span
                        className={`px-1.5 py-0.5 text-[10px] font-semibold rounded-[2px] ${
                          stock.tier === 'T1'
                            ? 'bg-[#00D26A]/20 text-[#00D26A]'
                            : 'bg-[#FF9F1A]/20 text-[#FF9F1A]'
                        }`}
                      >
                        {stock.tier}
                      </span>
                    </td>

                    {/* MORE COLUMNS VALUES */}
                    {showMoreCols && (
                      <>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.beta.toFixed(2)}
                        </td>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.vol_252d.toFixed(1)}%
                        </td>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.atr_pct.toFixed(2)}%
                        </td>
                        <td
                          className={`py-1 px-3 text-right ${
                            stock.dist_52w_high >= -10 ? 'text-[#00D26A]' : 'text-[#8A8A8A]'
                          }`}
                        >
                          {stock.dist_52w_high.toFixed(1)}%
                        </td>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.roe !== undefined ? `${stock.roe.toFixed(1)}%` : '--'}
                        </td>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.roce !== undefined ? `${stock.roce.toFixed(1)}%` : '--'}
                        </td>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.debt_to_equity !== undefined ? stock.debt_to_equity.toFixed(2) : '--'}
                        </td>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.pe !== undefined ? stock.pe.toFixed(1) : '--'}
                        </td>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.sales_growth !== undefined ? `${stock.sales_growth.toFixed(1)}%` : '--'}
                        </td>
                        <td className="py-1 px-3 text-right text-[#EDEDED]">
                          {stock.eps_growth !== undefined ? `${stock.eps_growth.toFixed(1)}%` : '--'}
                        </td>
                      </>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* STOCK DRILL-DOWN SIDE DRAWER */}
      <StockDrawer ticker={selectedTicker} onClose={() => setSelectedTicker(null)} />
    </div>
  );
};
