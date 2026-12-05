import React, { useState, useEffect } from 'react';
import {
  fetchConfig,
  previewConfigChanges,
  applyConfigChanges,
  fetchSensitivityGrid,
  refreshMarketData,
  IS_STATIC,
} from '../api';
import { ConfigPreviewResponse, SensitivityItem } from '../types';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  indexType: string;
  mode: string;
  onRebuilt: (newHash: string) => void;
}

export const SettingsModal: React.FC<SettingsModalProps> = ({
  isOpen,
  onClose,
  indexType,
  mode,
  onRebuilt,
}) => {
  const getInitialModalTab = (): 'params' | 'diff' | 'sensitivity' => {
    const h = window.location.hash.toLowerCase();
    if (h === '#sensitivity') return 'sensitivity';
    if (h === '#diff') return 'diff';
    return 'params';
  };

  const [activeTab, setActiveTab] = useState<'params' | 'diff' | 'sensitivity'>(getInitialModalTab);
  const [loading, setLoading] = useState<boolean>(false);
  const [serverConfig, setServerConfig] = useState<any>(null);
  const [config, setConfig] = useState<any>(null);
  const [configHash, setConfigHash] = useState<string>('');
  const [previewResult, setPreviewResult] = useState<ConfigPreviewResponse | null>(null);
  const [sensitivityData, setSensitivityData] = useState<SensitivityItem[]>([]);
  const [showConfirm, setShowConfirm] = useState<boolean>(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState<boolean>(false);

  const handleRefreshData = async () => {
    try {
      setRefreshing(true);
      setStatusMsg('Checking cache freshness & incrementally downloading missing days...');
      const res = await refreshMarketData();
      if (res.data_date_formatted) {
        setStatusMsg(`Data as of ${res.data_date_formatted}. ${res.message || ''}`);
      } else {
        setStatusMsg(res.message || 'Data checked.');
      }
      onRebuilt(configHash);
    } catch (err: any) {
      console.error('Data refresh failed:', err);
      setStatusMsg('Failed to refresh data: ' + (err.message || 'Error'));
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      loadInitialConfig();
      loadSensitivity();
    }
  }, [isOpen, indexType, mode]);

  const loadInitialConfig = async () => {
    try {
      setLoading(true);
      const res = await fetchConfig();
      setServerConfig(res.config);
      setConfig(JSON.parse(JSON.stringify(res.config)));
      setConfigHash(res.config_hash);
    } catch (err) {
      console.error('Failed to load config:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadSensitivity = async () => {
    try {
      const res = await fetchSensitivityGrid(indexType);
      if (res && res.parameters) {
        setSensitivityData(res.parameters);
      }
    } catch (err) {
      console.error('Failed to load sensitivity grid:', err);
    }
  };

  if (!isOpen) return null;

  const handlePreview = async () => {
    try {
      setLoading(true);
      setStatusMsg('Simulating rebalance with candidate parameters...');
      const preview = await previewConfigChanges(config, indexType, mode);
      setPreviewResult(preview);
      setActiveTab('diff');
      setStatusMsg(null);
    } catch (err) {
      console.error('Preview failed:', err);
      setStatusMsg('Preview computation failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleApply = async () => {
    try {
      setLoading(true);
      setStatusMsg('Applying config & reconstituting index across 50 stocks...');
      const res = await applyConfigChanges(config, indexType, mode);
      setShowConfirm(false);
      setStatusMsg('Index rebuilt successfully!');
      if (res.config_hash) {
        setConfigHash(res.config_hash);
        onRebuilt(res.config_hash);
      }
      setTimeout(() => {
        onClose();
      }, 1000);
    } catch (err) {
      console.error('Apply failed:', err);
      setStatusMsg('Failed to apply changes.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    if (serverConfig) {
      setConfig(JSON.parse(JSON.stringify(serverConfig)));
      setPreviewResult(null);
      setStatusMsg('Parameters reset to active server configuration.');
      setTimeout(() => setStatusMsg(null), 2500);
    }
  };

  // Safe accessor helpers
  const aggHard = config?.aggressive_index?.hard_filters || {};
  const aggWeights = config?.aggressive_index?.factor_weights || {};
  const common = config?.common_rules || {};

  // Compute total factor weight
  const rawWeightSum =
    (aggWeights.growth ?? 30) +
    (aggWeights.quality ?? 25) +
    (aggWeights.momentum ?? 20) +
    (aggWeights.value ?? 10) +
    (aggWeights.risk_beta ?? 10) +
    (aggWeights.trend ?? 5);
  const totalWeightPct = rawWeightSum <= 1.05 ? rawWeightSum * 100 : rawWeightSum;
  const isWeightsValid = Math.abs(totalWeightPct - 100.0) <= 0.05;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 font-mono">
      <div className="w-full max-w-4xl bg-[#121212] border border-[#2A2A2A] flex flex-col max-h-[90vh] shadow-2xl">
        {/* Header */}
        <div className="px-4 py-3 bg-[#181818] border-b border-[#2A2A2A] flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <span className="text-[#FF9F1A] font-bold text-sm tracking-wider">
              [⚙️ EQUIFORGE QUANT CONFIGURATION]
            </span>
            <span className="text-[11px] bg-[#222222] text-[#8A8A8A] px-2 py-0.5 border border-[#333333]">
              Active Hash: <span className="text-[#EDEDED]">{configHash}</span>
            </span>
          </div>
          <button
            onClick={onClose}
            className="text-[#8A8A8A] hover:text-[#EDEDED] text-xs px-2 py-1 bg-[#1A1A1A] border border-[#333333]"
          >
            ESC / CLOSE [×]
          </button>
        </div>

        {/* Sub-nav Tabs */}
        <div className="flex border-b border-[#2A2A2A] bg-[#0E0E0E] text-xs">
          <button
            onClick={() => setActiveTab('params')}
            className={`px-4 py-2 border-r border-[#2A2A2A] font-bold ${
              activeTab === 'params'
                ? 'bg-[#121212] text-[#FF9F1A] border-b-2 border-b-[#FF9F1A]'
                : 'text-[#8A8A8A] hover:text-[#EDEDED]'
            }`}
          >
            1. PARAMETERS & WEIGHTS
          </button>
          <button
            onClick={() => setActiveTab('diff')}
            className={`px-4 py-2 border-r border-[#2A2A2A] font-bold flex items-center space-x-2 ${
              activeTab === 'diff'
                ? 'bg-[#121212] text-[#FF9F1A] border-b-2 border-b-[#FF9F1A]'
                : 'text-[#8A8A8A] hover:text-[#EDEDED]'
            }`}
          >
            <span>2. DIFF PREVIEW</span>
            {previewResult && (
              <span className="bg-[#1F3A5F] text-[#2D9CFF] text-[10px] px-1.5 py-0.2">
                +{previewResult.diff.entering.length} / -{previewResult.diff.exiting.length}
              </span>
            )}
          </button>
          <button
            onClick={() => setActiveTab('sensitivity')}
            className={`px-4 py-2 border-r border-[#2A2A2A] font-bold ${
              activeTab === 'sensitivity'
                ? 'bg-[#121212] text-[#FF9F1A] border-b-2 border-b-[#FF9F1A]'
                : 'text-[#8A8A8A] hover:text-[#EDEDED]'
            }`}
          >
            3. PARAMETER SENSITIVITY TABLE
          </button>
        </div>

        {/* Tab Content */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs text-[#EDEDED]">
          {loading && (
            <div className="p-4 bg-[#1A1A1A] border border-[#FF9F1A] text-[#FF9F1A] text-center animate-pulse">
              [⚡ PROCESSING QUANTIATIVE ENGINE REBALANCE MATRIX...]
            </div>
          )}

          {statusMsg && !loading && (
            <div className="p-2 bg-[#1A261A] border border-[#00D26A] text-[#00D26A] text-xs">
              {statusMsg}
            </div>
          )}

          {IS_STATIC && (
            <div className="p-2 bg-[#1B150A] border border-[#FF9F1A]/50 text-[#FF9F1A] text-xs">
              Demo mode: precomputed parameters (read-only). Rebuild, refresh, and parameter-apply actions require the live Python backend.
            </div>
          )}

          {/* TAB 1: PARAMETERS */}
          {activeTab === 'params' && config && (
            <div className="space-y-4">
              {/* Mandatory Common Rules */}
              <div className="p-3 bg-[#0E0E0E] border border-[#2A2A2A]">
                <div className="text-[#FF9F1A] font-bold mb-2 uppercase tracking-wide">
                  Common Universe Rules (NSE Midcap 100)
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <div>
                    <label className="block text-[11px] text-[#8A8A8A] mb-1">Target Constituents (N)</label>
                    <input
                      type="number"
                      value={common.n_constituents || 50}
                      disabled
                      className="w-full bg-[#181818] border border-[#2A2A2A] px-2 py-1 text-[#EDEDED] cursor-not-allowed"
                    />
                    <span className="text-[10px] text-[#8A8A8A]">Fixed at 50 stocks</span>
                  </div>
                  <div>
                    <label className="block text-[11px] text-[#8A8A8A] mb-1">Sector Cap (%)</label>
                    <input
                      type="number"
                      step="0.05"
                      value={common.sector_cap_pct || 0.25}
                      onChange={(e) =>
                        setConfig({
                          ...config,
                          common_rules: { ...common, sector_cap_pct: parseFloat(e.target.value) },
                        })
                      }
                      className="w-full bg-[#181818] border border-[#333333] px-2 py-1 text-[#EDEDED] focus:border-[#FF9F1A]"
                    />
                    <span className="text-[10px] text-[#8A8A8A]">Max 12 stocks per sector (25%)</span>
                  </div>
                  <div>
                    <label className="block text-[11px] text-[#8A8A8A] mb-1">Buffer Multiplier</label>
                    <input
                      type="number"
                      step="0.1"
                      value={common.buffer_multiplier || 1.2}
                      onChange={(e) =>
                        setConfig({
                          ...config,
                          common_rules: { ...common, buffer_multiplier: parseFloat(e.target.value) },
                        })
                      }
                      className="w-full bg-[#181818] border border-[#333333] px-2 py-1 text-[#EDEDED] focus:border-[#FF9F1A]"
                    />
                    <span className="text-[10px] text-[#8A8A8A]">
                      Existing rank ≤ {Math.floor((common.n_constituents || 50) * (common.buffer_multiplier || 1.2))} retained
                    </span>
                  </div>
                  <div>
                    <label className="block text-[11px] text-[#8A8A8A] mb-1">Market Cap Range (Cr)</label>
                    <div className="flex items-center space-x-1">
                      <input
                        type="number"
                        value={common.min_mcap_cr || 10000}
                        disabled
                        className="w-1/2 bg-[#181818] border border-[#2A2A2A] px-1 py-1 text-[#8A8A8A] text-[11px]"
                      />
                      <span>-</span>
                      <input
                        type="number"
                        value={common.max_mcap_cr || 100000}
                        disabled
                        className="w-1/2 bg-[#181818] border border-[#2A2A2A] px-1 py-1 text-[#8A8A8A] text-[11px]"
                      />
                    </div>
                    <span className="text-[10px] text-[#8A8A8A]">₹10,000 to ₹1,00,000 Cr</span>
                  </div>
                </div>
              </div>

              {/* Hard Filter Thresholds */}
              <div className="p-3 bg-[#0E0E0E] border border-[#2A2A2A]">
                <div className="text-[#FF9F1A] font-bold mb-2 uppercase tracking-wide">
                  Tier 1 Hurdle Thresholds (Equiforge Aggressive 50)
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <div>
                    <label className="block text-[11px] text-[#8A8A8A] mb-1">Min 1Y Beta vs Nifty 500</label>
                    <input
                      type="number"
                      step="0.05"
                      value={aggHard.beta_min ?? 1.3}
                      onChange={(e) =>
                        setConfig({
                          ...config,
                          aggressive_index: {
                            ...config.aggressive_index,
                            hard_filters: { ...aggHard, beta_min: parseFloat(e.target.value) || 1.3 },
                          },
                        })
                      }
                      className="w-full bg-[#181818] border border-[#333333] px-2 py-1 text-[#EDEDED] focus:border-[#FF9F1A]"
                    />
                    <span className="text-[10px] text-[#8A8A8A]">Current: {Number(aggHard.beta_min ?? 1.3).toFixed(2)}</span>
                  </div>
                  <div>
                    <label className="block text-[11px] text-[#8A8A8A] mb-1">Min Return on Equity (ROE %)</label>
                    <input
                      type="number"
                      step="1"
                      value={aggHard.roe_min ? (aggHard.roe_min > 1 ? aggHard.roe_min : aggHard.roe_min * 100) : 12}
                      onChange={(e) => {
                        const val = parseFloat(e.target.value) || 12;
                        setConfig({
                          ...config,
                          aggressive_index: {
                            ...config.aggressive_index,
                            hard_filters: { ...aggHard, roe_min: val > 1 ? val / 100 : val },
                          },
                        });
                      }}
                      className="w-full bg-[#181818] border border-[#333333] px-2 py-1 text-[#EDEDED] focus:border-[#FF9F1A]"
                    />
                    <span className="text-[10px] text-[#8A8A8A]">Hurdle: &gt; 12%</span>
                  </div>
                  <div>
                    <label className="block text-[11px] text-[#8A8A8A] mb-1">Max Debt / Equity Ratio</label>
                    <input
                      type="number"
                      step="0.1"
                      value={aggHard.max_debt_to_equity ?? 1.5}
                      onChange={(e) =>
                        setConfig({
                          ...config,
                          aggressive_index: {
                            ...config.aggressive_index,
                            hard_filters: {
                              ...aggHard,
                              max_debt_to_equity: parseFloat(e.target.value) || 1.5,
                            },
                          },
                        })
                      }
                      className="w-full bg-[#181818] border border-[#333333] px-2 py-1 text-[#EDEDED] focus:border-[#FF9F1A]"
                    />
                    <span className="text-[10px] text-[#8A8A8A]">Ceiling: &lt; 1.5x</span>
                  </div>
                  <div>
                    <label className="block text-[11px] text-[#8A8A8A] mb-1">Fundamental Filters</label>
                    <div className="flex items-center space-x-2 mt-1">
                      <input
                        type="checkbox"
                        checked={Boolean(aggHard.enforce_fundamentals)}
                        onChange={(e) =>
                          setConfig({
                            ...config,
                            aggressive_index: {
                              ...config.aggressive_index,
                              hard_filters: {
                                ...aggHard,
                                enforce_fundamentals: e.target.checked,
                              },
                            },
                          })
                        }
                        className="accent-[#FF9F1A] w-4 h-4"
                      />
                      <span className="text-[11px] text-[#EDEDED]">Enforce ROE &amp; Sales CAGR</span>
                    </div>
                    <span className="text-[10px] text-[#8A8A8A]">Positive 3Y growth</span>
                  </div>
                </div>
              </div>

              {/* Multi-Factor Weights */}
              <div className="p-3 bg-[#0E0E0E] border border-[#2A2A2A]">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[#FF9F1A] font-bold uppercase tracking-wide">
                    Multi-Factor Cross-Sectional Weights (Aggressive)
                  </span>
                  <span className={`text-[11px] font-bold ${isWeightsValid ? 'text-[#00D26A]' : 'text-[#FF3B30]'}`}>
                    Total: {Math.round(totalWeightPct)}% {isWeightsValid ? '✓' : '(Must be 100%)'}
                  </span>
                </div>

                {!isWeightsValid && (
                  <div className="mb-3 p-2 bg-[#2D1515] border border-[#FF3B30] text-[#FF3B30] text-xs font-bold flex items-center space-x-2">
                    <span>⚠️ Factor weights sum to {Math.round(totalWeightPct)}% — must sum to exactly 100% to save or rebalance!</span>
                  </div>
                )}

                <div className="grid grid-cols-2 md:grid-cols-6 gap-2">
                  {[
                    { key: 'growth', label: 'Growth', defaultVal: 30 },
                    { key: 'quality', label: 'Quality', defaultVal: 25 },
                    { key: 'momentum', label: 'Momentum', defaultVal: 20 },
                    { key: 'value', label: 'Value', defaultVal: 10 },
                    { key: 'risk_beta', label: 'Risk/Beta', defaultVal: 10 },
                    { key: 'trend', label: 'Trend', defaultVal: 5 },
                  ].map((f) => {
                    const rawVal = aggWeights[f.key] ?? f.defaultVal;
                    const displayVal = rawVal <= 1 ? Math.round(rawVal * 100) : Math.round(rawVal);
                    return (
                      <div key={f.key} className="bg-[#141414] p-2 border border-[#222222]">
                        <div className="text-[10px] text-[#8A8A8A] uppercase font-bold">{f.label}</div>
                        <input
                          type="number"
                          step="5"
                          min="0"
                          max="100"
                          value={displayVal}
                          onChange={(e) => {
                            const val = parseFloat(e.target.value) || 0;
                            setConfig({
                              ...config,
                              aggressive_index: {
                                ...config.aggressive_index,
                                factor_weights: {
                                  ...aggWeights,
                                  [f.key]: val,
                                },
                              },
                            });
                          }}
                          className="w-full bg-[#1C1C1C] border border-[#333333] px-1 py-1 text-[#EDEDED] text-xs mt-1 focus:border-[#FF9F1A]"
                        />
                        <div className="text-[9px] text-[#FF9F1A] mt-0.5 text-right font-bold">
                          {displayVal}%
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* ADVANCED: SELECTION BENCHMARK */}
              <div className="p-3 bg-[#0E0E0E] border border-[#2A2A2A]">
                <div className="flex items-center justify-between mb-2">
                  <div className="text-[#FF9F1A] font-bold uppercase tracking-wide flex items-center gap-2">
                    <span>Advanced: Selection Benchmark (Index Construction)</span>
                    <span className="text-[10px] bg-[#1F3A5F] text-[#2D9CFF] px-1.5 py-0.2 font-normal">
                      RECONSTITUTION ENGINE
                    </span>
                  </div>
                </div>
                <div className="p-2.5 bg-[#161616] border border-[#2A2A2A] space-y-2">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <label className="block text-[11px] text-[#EDEDED] font-semibold">
                        Benchmark used for Beta &amp; Relative Strength:
                      </label>
                      <p className="text-[10px] text-[#8A8A8A] mt-0.5">
                        Constituent stock betas, hurdles, and relative-strength momentum are calculated against this benchmark.
                      </p>
                    </div>
                    <select
                      value={config?.data?.selection_benchmark || 'NIFTY500'}
                      onChange={(e) => {
                        const newBm = e.target.value;
                        setConfig({
                          ...config,
                          data: {
                            ...(config.data || {}),
                            selection_benchmark: newBm,
                          },
                        });
                      }}
                      className="bg-[#1C1C1C] border border-[#FF9F1A] text-[#FF9F1A] font-bold text-xs px-2.5 py-1.5 rounded-[2px] focus:outline-none cursor-pointer"
                    >
                      <option value="NIFTY500">Nifty 500 (^CRSLDX) [Default]</option>
                      <option value="NIFTY50">Nifty 50 (^NSEI)</option>
                      <option value="NIFTY_MIDCAP_100">Nifty Midcap 100 (NIFTY_MIDCAP_100.NS)</option>
                      <option value="NIFTY_BANK">Nifty Bank (^NSEBANK)</option>
                      <option value="NIFTY_IT">Nifty IT (^CNXIT)</option>
                    </select>
                  </div>

                  <div className="p-2 bg-[#20180A] border border-[#FF9F1A]/40 text-[#FF9F1A] text-[10px] leading-relaxed">
                    ⚠️ <strong>Notice:</strong> Changing the selection benchmark rebuilds the index constituents, alters the quant config hash, and triggers a full reconstitution calculation upon confirmation. (To only change comparison charts and metrics without changing constituents, use the top bar &quot;Benchmark&quot; dropdown instead).
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: DIFF PREVIEW */}
          {activeTab === 'diff' && (
            <div className="space-y-4">
              {!previewResult ? (
                <div className="p-6 text-center text-[#8A8A8A] border border-dashed border-[#333333]">
                  No preview generated yet. Adjust parameters and click{' '}
                  <span className="text-[#FF9F1A] font-bold">[ PREVIEW CHANGES ]</span> below.
                </div>
              ) : (
                <div className="space-y-4">
                  {/* Summary Bar */}
                  <div className="grid grid-cols-4 gap-2 bg-[#161616] p-3 border border-[#2A2A2A]">
                    <div>
                      <span className="text-[#8A8A8A] text-[10px] uppercase block">Config Hashes</span>
                      <span className="text-xs text-[#EDEDED]">
                        {previewResult.diff.hash_before} →{' '}
                        <b className="text-[#FF9F1A]">{previewResult.diff.hash_after}</b>
                      </span>
                    </div>
                    <div>
                      <span className="text-[#8A8A8A] text-[10px] uppercase block">Tier 1 Champions</span>
                      <span className="text-xs text-[#00D26A] font-bold">
                        {previewResult.t1_count} stocks
                      </span>
                    </div>
                    <div>
                      <span className="text-[#8A8A8A] text-[10px] uppercase block">Tier 2 Safety Net</span>
                      <span className="text-xs text-[#FF9F1A] font-bold">
                        {previewResult.t2_count} stocks
                      </span>
                    </div>
                    <div>
                      <span className="text-[#8A8A8A] text-[10px] uppercase block">Turnover Additions</span>
                      <span className="text-xs text-[#2D9CFF] font-bold">
                        {previewResult.diff.entering.length} New Stocks
                      </span>
                    </div>
                  </div>

                  {/* Entering Stocks */}
                  <div>
                    <div className="text-[#00D26A] font-bold text-xs mb-1 flex items-center space-x-2">
                      <span>▲ ENTERING CONSTITUENTS ({previewResult.diff.entering.length})</span>
                    </div>
                    {previewResult.diff.entering.length === 0 ? (
                      <div className="text-[11px] text-[#8A8A8A] italic">No new additions.</div>
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-1.5 max-h-[160px] overflow-y-auto pr-1">
                        {previewResult.diff.entering.map((s) => (
                          <div
                            key={s.ticker}
                            className="bg-[#142217] border border-[#00D26A]/40 px-2 py-1 flex items-center justify-between text-xs"
                          >
                            <div>
                              <b className="text-[#00D26A]">{s.ticker}</b>{' '}
                              <span className="text-[#8A8A8A] text-[10px]">({s.sector})</span>
                            </div>
                            <span className="text-[10px] bg-[#00D26A]/20 text-[#00D26A] px-1">
                              {s.tier} • Score {s.score}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Exiting Stocks */}
                  <div>
                    <div className="text-[#FF3B30] font-bold text-xs mb-1 flex items-center space-x-2">
                      <span>▼ EXITING CONSTITUENTS ({previewResult.diff.exiting.length})</span>
                    </div>
                    {previewResult.diff.exiting.length === 0 ? (
                      <div className="text-[11px] text-[#8A8A8A] italic">No deletions.</div>
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-1.5 max-h-[160px] overflow-y-auto pr-1">
                        {previewResult.diff.exiting.map((s) => (
                          <div
                            key={s.ticker}
                            className="bg-[#241515] border border-[#FF3B30]/40 px-2 py-1 flex items-center justify-between text-xs"
                          >
                            <div>
                              <b className="text-[#FF3B30]">{s.ticker}</b>{' '}
                              <span className="text-[#8A8A8A] text-[10px]">({s.sector})</span>
                            </div>
                            <span className="text-[10px] bg-[#FF3B30]/20 text-[#FF3B30] px-1">
                              {s.tier} • Score {s.score}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 3: SENSITIVITY TABLE */}
          {activeTab === 'sensitivity' && (
            <div className="space-y-3">
              <div className="text-xs text-[#8A8A8A]">
                Parameter Sensitivity Grid: Evaluates how moving each parameter ±1 step impacts constituent selection. Any parameter with 0 constituent changes is flagged as <span className="text-[#FF3B30] font-bold">NOT WIRED?</span>.
              </div>

              <div className="border border-[#2A2A2A] overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-[#181818] text-[#FF9F1A] border-b border-[#2A2A2A]">
                    <tr>
                      <th className="p-2 border-r border-[#2A2A2A]">PARAMETER</th>
                      <th className="p-2 border-r border-[#2A2A2A] text-right">CURRENT</th>
                      <th className="p-2 border-r border-[#2A2A2A] text-right">-1 STEP</th>
                      <th className="p-2 border-r border-[#2A2A2A] text-right">+1 STEP</th>
                      <th className="p-2 border-r border-[#2A2A2A] text-right">STOCKS SHIFTED</th>
                      <th className="p-2 text-center">STATUS</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#222222]">
                    {sensitivityData.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="p-4 text-center text-[#8A8A8A]">
                          Calculating sensitivity impact matrix across all parameters...
                        </td>
                      </tr>
                    ) : (
                      sensitivityData.map((row) => (
                        <tr key={row.parameter} className="hover:bg-[#1A1A1A]">
                          <td className="p-2 border-r border-[#2A2A2A] text-[#EDEDED] font-bold">
                            {row.label}
                          </td>
                          <td className="p-2 border-r border-[#2A2A2A] text-right text-[#FF9F1A]">
                            {String(row.current_value)}
                          </td>
                          <td className="p-2 border-r border-[#2A2A2A] text-right text-[#8A8A8A]">
                            {String(row.step_down)} ({row.down_change_count} Δ)
                          </td>
                          <td className="p-2 border-r border-[#2A2A2A] text-right text-[#8A8A8A]">
                            {String(row.step_up)} ({row.up_change_count} Δ)
                          </td>
                          <td className="p-2 border-r border-[#2A2A2A] text-right font-bold text-[#EDEDED]">
                            {row.up_change_count + row.down_change_count} stocks
                          </td>
                          <td className="p-2 text-center">
                            {row.status === 'ACTIVE' ? (
                              <span className="px-1.5 py-0.5 bg-[#00D26A]/20 text-[#00D26A] text-[10px] font-bold border border-[#00D26A]/40">
                                ACTIVE
                              </span>
                            ) : (
                              <span className="px-1.5 py-0.5 bg-[#FF3B30]/20 text-[#FF3B30] text-[10px] font-bold border border-[#FF3B30]/40">
                                NOT WIRED?
                              </span>
                            )}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className="px-4 py-3 bg-[#181818] border-t border-[#2A2A2A] flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <button
              onClick={handleReset}
              disabled={loading || refreshing || IS_STATIC}
              className="px-3 py-1.5 text-xs text-[#8A8A8A] hover:text-[#EDEDED] bg-[#141414] border border-[#2A2A2A] disabled:opacity-40 disabled:cursor-not-allowed"
            >
              [ RESET DEFAULTS ]
            </button>
            <button
              onClick={handleRefreshData}
              disabled={loading || refreshing || IS_STATIC}
              className="px-3 py-1.5 text-xs text-[#FF9F1A] hover:bg-[#FF9F1A]/10 bg-[#141414] border border-[#FF9F1A]/50 flex items-center gap-1.5 font-bold tabular-nums disabled:opacity-40 disabled:cursor-not-allowed"
              title={IS_STATIC ? 'Disabled in static demo mode' : 'Incrementally download missing days and update data freshness'}
            >
              <span>{refreshing ? '🔄 REFRESHING DATA...' : '🔄 REFRESH DATA'}</span>
            </button>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={handlePreview}
              disabled={loading || !isWeightsValid || IS_STATIC}
              className={`px-4 py-1.5 text-xs font-bold border ${
                !isWeightsValid || IS_STATIC
                  ? 'bg-[#181818] text-[#555555] border-[#333333] cursor-not-allowed'
                  : 'bg-[#1F3A5F] text-[#2D9CFF] hover:bg-[#254673] border-[#2D9CFF]'
              }`}
              title={IS_STATIC ? 'Disabled in static demo mode' : 'Preview entering/exiting constituents'}
            >
              [ PREVIEW CHANGES ]
            </button>

            {!showConfirm ? (
              <button
                onClick={() => setShowConfirm(true)}
                disabled={loading || !isWeightsValid || IS_STATIC}
                className={`px-4 py-1.5 text-xs font-bold ${
                  !isWeightsValid || IS_STATIC
                    ? 'bg-[#222222] text-[#555555] cursor-not-allowed'
                    : 'bg-[#00D26A] text-black hover:bg-[#00E575]'
                }`}
                title={IS_STATIC ? 'Disabled in static demo mode' : 'Apply parameters and rebuild index'}
              >
                [ APPLY &amp; REBUILD ]
              </button>
            ) : (
              <div className="flex items-center space-x-1">
                <button
                  onClick={handleApply}
                  disabled={loading || IS_STATIC}
                  className="px-3 py-1.5 text-xs font-bold bg-[#FF3B30] text-white animate-pulse disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  CONFIRM REBUILD?
                </button>
                <button
                  onClick={() => setShowConfirm(false)}
                  className="px-2 py-1.5 text-xs text-[#8A8A8A] bg-[#222222]"
                >
                  CANCEL
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
