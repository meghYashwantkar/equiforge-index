export interface MetaResponse {
  app_name: string;
  config_hash: string;
  data_version: string;
  data_date: string;
  data_date_formatted: string;
  is_stale: boolean;
  stale_warning: string | null;
  calendar_days_gap: number;
  trading_days_gap: number;
  last_rebalance: string;
  last_rebalance_formatted: string;
  next_rebalance: string;
  next_rebalance_formatted: string;
  today: string;
  today_formatted: string;
  built_time: string;
  ist_time: string;
  survivorship_warning: string;
}

export interface TerminalStatus {
  app_name?: string;
  ist_time: string;
  market_status: string;
  market_session: string;
  benchmark_ticker: string;
  benchmark_name: string;
  benchmark_price: number;
  benchmark_change_pct: number;
  universe_size: number;
  last_rebalance: string;
  last_rebalance_formatted?: string;
  next_rebalance: string;
  next_rebalance_formatted?: string;
  data_version?: string;
  data_date?: string;
  data_date_formatted?: string;
  is_stale?: boolean;
  stale_warning?: string | null;
  backtest_range: string;
  survivorship_warning: string;
  config_hash?: string;
  built_time?: string;
}

export interface IndexSeriesPoint {
  time: string;
  value: number;
  benchmark: number;
  pri: number;
  net: number;
}

export interface DrawdownPoint {
  time: string;
  value: number;
  benchmark: number;
}

export interface SectorExposureItem {
  sector: string;
  weight_pct: number;
  count: number;
  cap_stocks?: number;
  cap_pct?: number;
  breached?: boolean;
}

export interface StatTileItem {
  title: string;
  value: string;
  numeric: number;
  positive: boolean;
  help: string;
}

export interface IndexHealth {
  n_constituents: number;
  t1_count: number;
  t2_count: number;
  eligible_universe_size: number;
  next_rebalance_turnover: number;
  amber_warning: boolean;
  warning_message: string | null;
  config_hash?: string;
  built_time?: string;
}

export interface RatiosComparisonData {
  risk_return: Record<string, { index: number; benchmark: number }>;
  fundamentals: {
    index: Record<string, number>;
    benchmark: Record<string, number>;
  };
}

export interface AnalyticsData {
  monthly_returns: Record<string, Record<string, number>>;
  rolling_metrics: Array<{ time: string; roll_return: number; roll_vol: number }>;
  factor_radar: {
    index: Record<string, number>;
    benchmark: Record<string, number>;
  };
  scatter_points: Array<{
    ticker: string;
    name: string;
    sector: string;
    beta: number;
    momentum: number;
    market_cap_cr: number;
    tier: string;
  }>;
  mcap_distribution: Array<{ bin: string; count: number }>;
  turnover_history: Array<{ date: string; turnover_pct: number }>;
  tier_history: Array<{ date: string; t1_count: number; t2_count: number }>;
  sector_treemap: Array<{ name: string; value: number; return_12m: number }>;
  top_gainers: Array<{ rank: number; ticker: string; name: string; sector: string; chg_12m: number; tier: string }>;
  top_losers: Array<{ rank: number; ticker: string; name: string; sector: string; chg_12m: number; tier: string }>;
}

export interface IndexData {
  config_hash: string;
  built_time: string;
  info: {
    name: string;
    ticker: string;
    benchmark_ticker: string;
    base_value: number;
    n_constituents: number;
    start_date: string;
    end_date: string;
    duration_years: number;
  };
  metrics: Record<string, any>;
  stat_tiles: {
    ret_1y: StatTileItem;
    cagr: StatTileItem;
    max_drawdown: StatTileItem;
    sharpe: StatTileItem;
  };
  health: IndexHealth;
  series: IndexSeriesPoint[];
  drawdowns: DrawdownPoint[];
  sector_exposure: SectorExposureItem[];
  rebalance_dates: string[];
  ratios_data?: RatiosComparisonData;
  analytics?: AnalyticsData;
}

export interface ConstituentItem {
  rank: number;
  ticker: string;
  full_ticker: string;
  name: string;
  sector: string;
  market_cap_cr: number;
  price: number;
  chg_1d: number;
  chg_1m: number;
  chg_6m: number;
  chg_12m: number;
  roc_12_1: number;
  beta: number;
  adx: number;
  rsi: number;
  atr_pct: number;
  vol_252d: number;
  composite_score: number;
  weight_pct: number;
  tier: 'T1' | 'T2' | string;
  why_here: string;
  dist_52w_high: number;
  sparkline: number[];
  // Fundamental Ratios
  pe?: number;
  pb?: number;
  dividend_yield?: number;
  roe?: number;
  roce?: number;
  debt_to_equity?: number;
  interest_coverage?: number;
  net_profit_margin?: number;
  eps_growth?: number;
  sales_growth?: number;
  peg_ratio?: number;
  rebalance_label?: string;
  as_of_date?: string;
  as_of_date_formatted?: string;
}

export interface ConstituentsResponse {
  total: number;
  t1_count: number;
  t2_count: number;
  config_hash?: string;
  data_version?: string;
  built_time?: string;
  rebalance_label?: string;
  as_of_date?: string;
  as_of_date_formatted?: string;
  constituents: ConstituentItem[];
}

export interface CandlestickItem {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  sma_50: number | null;
  sma_200: number | null;
  rsi: number;
}

export interface StockDetail {
  ticker: string;
  full_ticker: string;
  name: string;
  sector: string;
  market_cap_cr: number;
  price: number;
  tier: string;
  why_here: string;
  roe?: number;
  sales_cagr_3y?: number;
  profit_cagr_3y?: number;
  candlesticks: CandlestickItem[];
  factors: Array<{ factor: string; value: number; weight: string; unit: string }>;
}

export interface SensitivityItem {
  parameter: string;
  label: string;
  current_value: any;
  step_down: any;
  step_up: any;
  down_change_count: number;
  up_change_count: number;
  status: 'ACTIVE' | 'NOT WIRED?';
  status_color: string;
}

export interface ConfigDiff {
  entering: Array<{ ticker: string; name: string; sector: string; tier: string; score: number }>;
  exiting: Array<{ ticker: string; name: string; sector: string; tier: string; score: number }>;
  promoted_to_t1: string[];
  demoted_to_t2: string[];
  t1_diff: number;
  t2_diff: number;
  hash_before: string;
  hash_after: string;
}

export interface ConfigPreviewResponse {
  config_hash: string;
  t1_count: number;
  t2_count: number;
  diff: ConfigDiff;
}
