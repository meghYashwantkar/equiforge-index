import {
  TerminalStatus,
  MetaResponse,
  IndexData,
  ConstituentsResponse,
  StockDetail,
  SensitivityItem,
  ConfigPreviewResponse,
  ValidationData,
  BenchmarksResponse,
  CompareSeriesResponse
} from './types';

export const IS_STATIC = import.meta.env.VITE_STATIC === 'true';
const BASE_URL = import.meta.env.VITE_API_URL || '';

async function fetchJson<T>(url: string, errMsg: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(errMsg);
  return res.json();
}

export async function fetchMeta(): Promise<MetaResponse> {
  if (IS_STATIC) return fetchJson('data/meta.json', 'Failed to fetch static metadata');
  return fetchJson(`${BASE_URL}/api/meta`, 'Failed to fetch metadata');
}

export async function fetchBenchmarks(): Promise<BenchmarksResponse> {
  if (IS_STATIC) return fetchJson('data/benchmarks.json', 'Failed to fetch static benchmarks');
  return fetchJson(`${BASE_URL}/api/benchmarks`, 'Failed to fetch benchmarks');
}

export async function fetchBenchmarkCompareSeries(): Promise<CompareSeriesResponse> {
  if (IS_STATIC) return fetchJson('data/benchmarks_series.json', 'Failed to fetch static benchmark series');
  return fetchJson(`${BASE_URL}/api/benchmarks/series`, 'Failed to fetch benchmark compare series');
}

export async function refreshMarketData(): Promise<any> {
  if (IS_STATIC) throw new Error('Refresh data is disabled in static demo mode.');
  const res = await fetch(`${BASE_URL}/api/data/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });
  if (!res.ok) throw new Error('Failed to refresh data');
  return res.json();
}

export async function fetchStatus(displayBenchmark?: string): Promise<TerminalStatus> {
  const bm = displayBenchmark || 'NIFTY500';
  if (IS_STATIC) return fetchJson(`data/status_${encodeURIComponent(bm)}.json`, 'Failed to fetch static status');
  const q = displayBenchmark ? `?display_benchmark=${encodeURIComponent(displayBenchmark)}` : '';
  return fetchJson(`${BASE_URL}/api/status${q}`, 'Failed to fetch status');
}

export async function fetchIndexData(indexType: string, mode: string = 'high', displayBenchmark?: string): Promise<IndexData> {
  const bm = displayBenchmark || 'NIFTY500';
  if (IS_STATIC) {
    return fetchJson(
      `data/index_${encodeURIComponent(indexType)}_${encodeURIComponent(mode)}_${encodeURIComponent(bm)}.json`,
      `Failed to fetch static index data for ${indexType}`
    );
  }
  const bmParam = displayBenchmark ? `&display_benchmark=${encodeURIComponent(displayBenchmark)}` : '';
  return fetchJson(`${BASE_URL}/api/index/${indexType}?mode=${mode}${bmParam}`, `Failed to fetch index data for ${indexType}`);
}

export async function fetchConstituents(indexType: string = 'aggressive', mode: string = 'high'): Promise<ConstituentsResponse> {
  if (IS_STATIC) {
    return fetchJson(
      `data/constituents_${encodeURIComponent(indexType)}_${encodeURIComponent(mode)}.json`,
      'Failed to fetch static constituents'
    );
  }
  return fetchJson(`${BASE_URL}/api/constituents?index_type=${indexType}&mode=${mode}`, 'Failed to fetch constituents');
}

export async function fetchStockDetail(ticker: string): Promise<StockDetail> {
  if (IS_STATIC) {
    const cleanTicker = ticker.replace(/\.NS$/i, '');
    return fetchJson(`data/stock_${encodeURIComponent(cleanTicker)}.json`, `Failed to fetch static stock detail for ${ticker}`);
  }
  return fetchJson(`${BASE_URL}/api/stock/${ticker}`, `Failed to fetch stock detail for ${ticker}`);
}

export async function fetchConfig(): Promise<{ config: any; config_hash: string }> {
  if (IS_STATIC) return fetchJson('data/config.json', 'Failed to fetch static config');
  return fetchJson(`${BASE_URL}/api/config`, 'Failed to fetch config');
}

export async function previewConfigChanges(candidateConfig: any, indexType: string = 'aggressive', mode: string = 'high'): Promise<ConfigPreviewResponse> {
  if (IS_STATIC) throw new Error('Parameter preview is disabled in static demo mode.');
  const res = await fetch(`${BASE_URL}/api/config/preview?index_type=${indexType}&mode=${mode}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(candidateConfig),
  });
  if (!res.ok) throw new Error('Failed to preview config changes');
  return res.json();
}

export async function applyConfigChanges(newConfig: any, indexType: string = 'aggressive', mode: string = 'high'): Promise<any> {
  if (IS_STATIC) throw new Error('Applying parameters and rebuilding is disabled in static demo mode.');
  const res = await fetch(`${BASE_URL}/api/config/apply?index_type=${indexType}&mode=${mode}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(newConfig),
  });
  if (!res.ok) throw new Error('Failed to apply config changes');
  return res.json();
}

export async function fetchSensitivityGrid(indexType: string = 'aggressive'): Promise<{ parameters: SensitivityItem[]; config_hash: string }> {
  if (IS_STATIC) {
    return fetchJson(`data/sensitivity_${encodeURIComponent(indexType)}.json`, 'Failed to fetch static parameter sensitivity');
  }
  return fetchJson(`${BASE_URL}/api/sensitivity?index_type=${indexType}`, 'Failed to fetch parameter sensitivity');
}

export async function fetchValidationData(indexType: string = 'aggressive', mode: string = 'high', displayBenchmark?: string): Promise<ValidationData> {
  const bm = displayBenchmark || 'NIFTY500';
  if (IS_STATIC) {
    return fetchJson(
      `data/validation_${encodeURIComponent(indexType)}_${encodeURIComponent(mode)}_${encodeURIComponent(bm)}.json`,
      'Failed to fetch static validation data'
    );
  }
  const bmParam = displayBenchmark ? `&display_benchmark=${encodeURIComponent(displayBenchmark)}` : '';
  return fetchJson(`${BASE_URL}/api/validation?index_type=${indexType}&mode=${mode}${bmParam}`, 'Failed to fetch validation data');
}

export async function downloadStockSnapshotMarkdown(ticker: string): Promise<string> {
  if (IS_STATIC) throw new Error('Live markdown snapshot route is disabled in static mode; use local download button.');
  const res = await fetch(`${BASE_URL}/api/stock/${ticker}/snapshot.md`);
  if (!res.ok) throw new Error(`Failed to download snapshot for ${ticker}`);
  return res.text();
}
