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

const BASE_URL = import.meta.env.VITE_API_URL || '';

export async function fetchMeta(): Promise<MetaResponse> {
  const res = await fetch(`${BASE_URL}/api/meta`);
  if (!res.ok) throw new Error('Failed to fetch metadata');
  return res.json();
}

export async function fetchBenchmarks(): Promise<BenchmarksResponse> {
  const res = await fetch(`${BASE_URL}/api/benchmarks`);
  if (!res.ok) throw new Error('Failed to fetch benchmarks');
  return res.json();
}

export async function fetchBenchmarkCompareSeries(): Promise<CompareSeriesResponse> {
  const res = await fetch(`${BASE_URL}/api/benchmarks/series`);
  if (!res.ok) throw new Error('Failed to fetch benchmark compare series');
  return res.json();
}

export async function refreshMarketData(): Promise<any> {
  const res = await fetch(`${BASE_URL}/api/data/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });
  if (!res.ok) throw new Error('Failed to refresh data');
  return res.json();
}

export async function fetchStatus(displayBenchmark?: string): Promise<TerminalStatus> {
  const q = displayBenchmark ? `?display_benchmark=${encodeURIComponent(displayBenchmark)}` : '';
  const res = await fetch(`${BASE_URL}/api/status${q}`);
  if (!res.ok) throw new Error('Failed to fetch status');
  return res.json();
}

export async function fetchIndexData(indexType: string, mode: string = 'high', displayBenchmark?: string): Promise<IndexData> {
  const bmParam = displayBenchmark ? `&display_benchmark=${encodeURIComponent(displayBenchmark)}` : '';
  const res = await fetch(`${BASE_URL}/api/index/${indexType}?mode=${mode}${bmParam}`);
  if (!res.ok) throw new Error(`Failed to fetch index data for ${indexType}`);
  return res.json();
}

export async function fetchConstituents(indexType: string = 'aggressive', mode: string = 'high'): Promise<ConstituentsResponse> {
  const res = await fetch(`${BASE_URL}/api/constituents?index_type=${indexType}&mode=${mode}`);
  if (!res.ok) throw new Error('Failed to fetch constituents');
  return res.json();
}

export async function fetchStockDetail(ticker: string): Promise<StockDetail> {
  const res = await fetch(`${BASE_URL}/api/stock/${ticker}`);
  if (!res.ok) throw new Error(`Failed to fetch stock detail for ${ticker}`);
  return res.json();
}

export async function fetchConfig(): Promise<{ config: any; config_hash: string }> {
  const res = await fetch(`${BASE_URL}/api/config`);
  if (!res.ok) throw new Error('Failed to fetch config');
  return res.json();
}

export async function previewConfigChanges(candidateConfig: any, indexType: string = 'aggressive', mode: string = 'high'): Promise<ConfigPreviewResponse> {
  const res = await fetch(`${BASE_URL}/api/config/preview?index_type=${indexType}&mode=${mode}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(candidateConfig),
  });
  if (!res.ok) throw new Error('Failed to preview config changes');
  return res.json();
}

export async function applyConfigChanges(newConfig: any, indexType: string = 'aggressive', mode: string = 'high'): Promise<any> {
  const res = await fetch(`${BASE_URL}/api/config/apply?index_type=${indexType}&mode=${mode}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(newConfig),
  });
  if (!res.ok) throw new Error('Failed to apply config changes');
  return res.json();
}

export async function fetchSensitivityGrid(indexType: string = 'aggressive'): Promise<{ parameters: SensitivityItem[]; config_hash: string }> {
  const res = await fetch(`${BASE_URL}/api/sensitivity?index_type=${indexType}`);
  if (!res.ok) throw new Error('Failed to fetch parameter sensitivity');
  return res.json();
}

export async function fetchValidationData(indexType: string = 'aggressive', mode: string = 'high', displayBenchmark?: string): Promise<ValidationData> {
  const bmParam = displayBenchmark ? `&display_benchmark=${encodeURIComponent(displayBenchmark)}` : '';
  const res = await fetch(`${BASE_URL}/api/validation?index_type=${indexType}&mode=${mode}${bmParam}`);
  if (!res.ok) throw new Error('Failed to fetch validation data');
  return res.json();
}

export async function downloadStockSnapshotMarkdown(ticker: string): Promise<string> {
  const res = await fetch(`${BASE_URL}/api/stock/${ticker}/snapshot.md`);
  if (!res.ok) throw new Error(`Failed to download snapshot for ${ticker}`);
  return res.text();
}
