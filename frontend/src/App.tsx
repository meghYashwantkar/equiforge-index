import React, { useState, useEffect, useCallback } from 'react';
import { fetchStatus, fetchIndexData, fetchConstituents, fetchMeta, fetchBenchmarks } from './api';
import { TerminalStatus, IndexData, ConstituentsResponse, MetaResponse, BenchmarkItem } from './types';
import { TopBar } from './components/TopBar';
import { Footer } from './components/Footer';
import { OverviewTab } from './screens/OverviewTab';
import { StocksTab } from './screens/StocksTab';
import { RatiosTab } from './screens/RatiosTab';
import { ValidationTab } from './screens/ValidationTab';
import { HowItWorksTab } from './screens/HowItWorksTab';
import { SettingsModal } from './components/SettingsModal';

type TabType = 'OVERVIEW' | 'STOCKS' | 'RATIOS' | 'VALIDATION' | 'HOW IT WORKS';

export const App: React.FC = () => {
  const getInitialTab = (): TabType => {
    const h = window.location.hash.replace('#', '').toUpperCase();
    if (h === 'STOCKS') return 'STOCKS';
    if (h === 'RATIOS') return 'RATIOS';
    if (h === 'VALIDATION') return 'VALIDATION';
    if (h === 'HOW-IT-WORKS' || h === 'HOWITWORKS') return 'HOW IT WORKS';
    return 'OVERVIEW';
  };

  const getInitialBm = (): string => {
    const params = new URLSearchParams(window.location.search);
    return params.get('bm') || 'NIFTY500';
  };

  const [selectedIndex, setSelectedIndex] = useState<'aggressive' | 'volatile'>('aggressive');
  const [volatileMode, setVolatileMode] = useState<'high' | 'low'>('high');
  const [activeTab, setActiveTab] = useState<TabType>(getInitialTab);
  const [displayBenchmark, setDisplayBenchmark] = useState<string>(getInitialBm);
  const [benchmarksList, setBenchmarksList] = useState<BenchmarkItem[]>([]);
  const [isSettingsOpen, setIsSettingsOpen] = useState<boolean>(() => {
    const h = window.location.hash.toLowerCase();
    return h === '#settings' || h === '#sensitivity' || h === '#diff';
  });

  const [status, setStatus] = useState<TerminalStatus | null>(null);
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [indexData, setIndexData] = useState<IndexData | null>(null);
  const [constituents, setConstituents] = useState<ConstituentsResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Load benchmark catalog on mount
  useEffect(() => {
    fetchBenchmarks()
      .then((res) => {
        if (res && res.benchmarks) {
          setBenchmarksList(res.benchmarks);
        }
      })
      .catch((err) => console.warn('Failed to load benchmarks list:', err));
  }, []);

  const handleSelectBenchmark = (bmKey: string) => {
    setDisplayBenchmark(bmKey);
    const url = new URL(window.location.href);
    url.searchParams.set('bm', bmKey);
    window.history.replaceState(null, '', url.toString());
  };

  useEffect(() => {
    const handleHash = () => {
      const h = window.location.hash.toLowerCase();
      if (h === '#settings' || h === '#sensitivity' || h === '#diff') {
        setIsSettingsOpen(true);
      } else {
        setActiveTab(getInitialTab());
      }
    };
    window.addEventListener('hashchange', handleHash);
    return () => window.removeEventListener('hashchange', handleHash);
  }, []);

  const loadData = useCallback(() => {
    setLoading(true);
    setError(null);

    const effectiveMode = selectedIndex === 'volatile' ? volatileMode : 'high';

    Promise.all([
      fetchStatus(displayBenchmark),
      fetchMeta(),
      fetchIndexData(selectedIndex, effectiveMode, displayBenchmark),
      fetchConstituents(selectedIndex, effectiveMode),
    ])
      .then(([statusRes, metaRes, idxRes, constRes]) => {
        setStatus(statusRes);
        setMeta(metaRes);
        setIndexData(idxRes);
        setConstituents(constRes);
      })
      .catch((err) => {
        console.error('Data fetch error:', err);
        setError(err.message || 'Failed to load index data');
      })
      .finally(() => {
        setLoading(false);
      });
  }, [selectedIndex, volatileMode, displayBenchmark]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeBm = benchmarksList.find((b) => b.key === displayBenchmark);
  const benchmarkName = activeBm ? activeBm.name : (status?.benchmark_name || 'Nifty 500');

  return (
    <div className="h-screen w-screen flex flex-col bg-[#0B0B0B] text-[#EDEDED] font-mono overflow-hidden select-none">
      {/* 1. TOP BAR */}
      <TopBar
        status={status}
        selectedIndex={selectedIndex}
        volatileMode={volatileMode}
        onSelectIndex={(idx) => setSelectedIndex(idx)}
        onSelectVolatileMode={(mode) => setVolatileMode(mode)}
        onOpenSettings={() => setIsSettingsOpen(true)}
        activeTab={activeTab}
        displayBenchmark={displayBenchmark}
        benchmarksList={benchmarksList}
        onSelectBenchmark={handleSelectBenchmark}
      />

      {/* 2. FIVE TABS NAVIGATION */}
      <div className="h-[38px] bg-[#0E0E0E] border-b border-[#2A2A2A] px-4 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-1 h-full">
          {(['OVERVIEW', 'STOCKS', 'RATIOS', 'VALIDATION', 'HOW IT WORKS'] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => {
                setActiveTab(tab);
                window.location.hash = tab.toLowerCase().replace(/\s+/g, '-');
              }}
              className={`h-full px-4 text-[12px] font-semibold tracking-wide transition-colors relative ${
                activeTab === tab
                  ? 'text-[#2D9CFF]'
                  : 'text-[#8A8A8A] hover:text-[#EDEDED]'
              }`}
            >
              <span>{tab}</span>
              {activeTab === tab && (
                <div className="absolute bottom-0 left-0 right-0 h-[2px] bg-[#2D9CFF]" />
              )}
            </button>
          ))}
        </div>

        {/* Small T1/T2 active indicator + Config Stamp */}
        <div className="text-[11px] text-[#8A8A8A] hidden sm:flex items-center gap-3">
          {constituents && (
            <div className="flex items-center gap-1.5">
              <span>Holdings:</span>
              <span className="text-[#00D26A] font-bold">T1: {constituents.t1_count}</span>
              <span>/</span>
              <span className="text-[#FF9F1A] font-bold">T2: {constituents.t2_count}</span>
            </div>
          )}
          <span className="text-[#333333]">|</span>
          <span className="text-[10px] text-[#8A8A8A]">
            Hash: <b className="text-[#EDEDED]">{status?.config_hash || '74001d4f'}</b>
          </span>
        </div>
      </div>

      {/* 3. MAIN TAB CONTENT */}
      <main className="flex-1 flex flex-col overflow-hidden min-h-0 bg-[#0B0B0B]">
        {activeTab === 'OVERVIEW' && (
          <OverviewTab
            data={indexData}
            loading={loading}
            error={error}
            benchmarkName={benchmarkName}
            displayBenchmark={displayBenchmark}
          />
        )}

        {activeTab === 'STOCKS' && (
          <StocksTab
            constituents={constituents ? constituents.constituents : []}
            t1Count={constituents ? constituents.t1_count : 0}
            t2Count={constituents ? constituents.t2_count : 0}
            loading={loading}
          />
        )}

        {activeTab === 'RATIOS' && (
          <RatiosTab
            indexData={indexData}
            loading={loading}
            benchmarkName={benchmarkName}
          />
        )}

        {activeTab === 'VALIDATION' && (
          <ValidationTab
            indexType={selectedIndex}
            mode={selectedIndex === 'volatile' ? volatileMode : 'high'}
            displayBenchmark={displayBenchmark}
            benchmarkName={benchmarkName}
          />
        )}

        {activeTab === 'HOW IT WORKS' && (
          <HowItWorksTab />
        )}
      </main>

      {/* 4. SLIM FOOTER */}
      <Footer status={status} meta={meta} onRefreshData={loadData} />

      {/* 5. QUANT SETTINGS MODAL */}
      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        indexType={selectedIndex}
        mode={volatileMode}
        onRebuilt={() => loadData()}
      />
    </div>
  );
};

export default App;
