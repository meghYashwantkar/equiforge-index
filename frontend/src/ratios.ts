/**
 * Direct Investopedia Article URL mapping, metadata, and helper components for Equiforge Ratios.
 *
 * Core Rules:
 * 1. Direct Investopedia article URLs from a single map (INVESTOPEDIA_URLS).
 * 2. Real anchor tags: <a href={url} target="_blank" rel="noopener noreferrer">Learn more ↗</a>.
 * 3. event.stopPropagation() on anchor click so parent row click handlers cannot block navigation.
 * 4. Fallback to Google Search with console warning if ratio is not in map.
 * 5. Style: amber text (#FF9F1A), "Learn more ↗", underline on hover, visible keyboard focus outline.
 */

import React from 'react';

/**
 * Authoritative Direct Investopedia Article URLs Map
 */
export const INVESTOPEDIA_URLS: Record<string, string> = {
  // --- Table A: Index Risk / Return Ratios ---
  sharpe: 'https://www.investopedia.com/terms/s/sharperatio.asp',
  sortino: 'https://www.investopedia.com/terms/s/sortinoratio.asp',
  calmar: 'https://www.investopedia.com/terms/c/calmarratio.asp',
  info_ratio: 'https://www.investopedia.com/terms/i/informationratio.asp',
  information_ratio: 'https://www.investopedia.com/terms/i/informationratio.asp',
  treynor: 'https://www.investopedia.com/terms/t/treynorratio.asp',
  beta: 'https://www.investopedia.com/terms/b/beta.asp',
  alpha: 'https://www.investopedia.com/terms/j/jensensalpha.asp',
  jensens_alpha: 'https://www.investopedia.com/terms/j/jensensalpha.asp',
  up_capture: 'https://www.investopedia.com/terms/u/up-market-capture-ratio.asp',
  up_market_capture: 'https://www.investopedia.com/terms/u/up-market-capture-ratio.asp',
  down_capture: 'https://www.investopedia.com/terms/d/down-market-capture-ratio.asp',
  down_market_capture: 'https://www.investopedia.com/terms/d/down-market-capture-ratio.asp',
  tracking_error: 'https://www.investopedia.com/terms/t/trackingerror.asp',
  max_drawdown: 'https://www.investopedia.com/terms/m/maximum-drawdown-mdd.asp',
  win_rate_monthly: 'https://www.investopedia.com/terms/w/win-loss-ratio.asp',
  win_rate: 'https://www.investopedia.com/terms/w/win-loss-ratio.asp',

  // --- Table B: Portfolio Fundamentals ---
  pe: 'https://www.investopedia.com/terms/p/price-earningsratio.asp',
  pe_ratio: 'https://www.investopedia.com/terms/p/price-earningsratio.asp',
  pb: 'https://www.investopedia.com/terms/p/price-to-bookratio.asp',
  pb_ratio: 'https://www.investopedia.com/terms/p/price-to-bookratio.asp',
  dividend_yield: 'https://www.investopedia.com/terms/d/dividendyield.asp',
  roe: 'https://www.investopedia.com/terms/r/returnonequity.asp',
  return_on_equity: 'https://www.investopedia.com/terms/r/returnonequity.asp',
  roce: 'https://www.investopedia.com/terms/r/roce.asp',
  return_on_capital_employed: 'https://www.investopedia.com/terms/r/roce.asp',
  debt_to_equity: 'https://www.investopedia.com/terms/d/debtequityratio.asp',
  de_ratio: 'https://www.investopedia.com/terms/d/debtequityratio.asp',
  interest_coverage: 'https://www.investopedia.com/terms/i/interestcoverageratio.asp',
  interest_coverage_ratio: 'https://www.investopedia.com/terms/i/interestcoverageratio.asp',
  net_profit_margin: 'https://www.investopedia.com/terms/n/net_margin.asp',
  eps_growth: 'https://www.investopedia.com/terms/e/eps.asp',
  eps: 'https://www.investopedia.com/terms/e/eps.asp',
  sales_growth: 'https://www.investopedia.com/terms/r/revenue.asp',
  revenue_growth: 'https://www.investopedia.com/terms/r/revenue.asp',
  peg_ratio: 'https://www.investopedia.com/terms/p/pegratio.asp',
  peg: 'https://www.investopedia.com/terms/p/pegratio.asp',

  // --- Stocks Tab Technicals, Fundamentals & Factors ---
  adx: 'https://www.investopedia.com/terms/a/adx.asp',
  rsi: 'https://www.investopedia.com/terms/r/rsi.asp',
  atr: 'https://www.investopedia.com/terms/a/atr.asp',
  atr_pct: 'https://www.investopedia.com/terms/a/atr.asp',
  vol_252d: 'https://www.investopedia.com/terms/v/volatility.asp',
  volatility: 'https://www.investopedia.com/terms/v/volatility.asp',
  dist_52w_high: 'https://www.investopedia.com/terms/f/52-week-high.asp',
  '52w_high': 'https://www.investopedia.com/terms/f/52-week-high.asp',
  momentum: 'https://www.investopedia.com/terms/m/momentum_investing.asp',
  chg_1m: 'https://www.investopedia.com/terms/r/rateofchange.asp',
  chg_12m: 'https://www.investopedia.com/terms/r/rateofchange.asp',
  roc_12_1: 'https://www.investopedia.com/terms/r/rateofchange.asp',
  market_cap: 'https://www.investopedia.com/terms/m/marketcapitalization.asp',
  market_cap_cr: 'https://www.investopedia.com/terms/m/marketcapitalization.asp',
  composite_score: 'https://www.investopedia.com/terms/f/factor-investing.asp',
  factor_score: 'https://www.investopedia.com/terms/f/factor-investing.asp',
  tier: 'https://www.investopedia.com/terms/s/stock-selection.asp',
  growth: 'https://www.investopedia.com/terms/g/growthinvesting.asp',
  quality: 'https://www.investopedia.com/terms/q/quality-investing.asp',
  value: 'https://www.investopedia.com/terms/v/valueinvesting.asp',
  technical_trend: 'https://www.investopedia.com/terms/t/trendanalysis.asp',
  trend: 'https://www.investopedia.com/terms/t/trendanalysis.asp',
  beta_volatility: 'https://www.investopedia.com/terms/v/volatility.asp',
  low_volatility: 'https://www.investopedia.com/terms/l/low-volatility-anomaly.asp',
  safety: 'https://www.investopedia.com/terms/m/marginofsafety.asp',

  // --- How It Works Glossary Terms & Rules ---
  '1y_return': 'https://www.investopedia.com/terms/a/annual-return.asp',
  annual_return: 'https://www.investopedia.com/terms/a/annual-return.asp',
  cagr: 'https://www.investopedia.com/terms/c/cagr.asp',
  yearly_growth: 'https://www.investopedia.com/terms/c/cagr.asp',
  '200_dma': 'https://www.investopedia.com/terms/m/movingaverage.asp',
  '50_dma': 'https://www.investopedia.com/terms/m/movingaverage.asp',
  dma_200: 'https://www.investopedia.com/terms/m/movingaverage.asp',
  moving_average: 'https://www.investopedia.com/terms/m/movingaverage.asp',
  equal_weight: 'https://www.investopedia.com/terms/e/equalweight.asp',
  rebalance: 'https://www.investopedia.com/terms/r/rebalancing.asp',
  rebalancing: 'https://www.investopedia.com/terms/r/rebalancing.asp',
  buffer_rule: 'https://www.investopedia.com/terms/b/bufferrules.asp',
  sector_cap: 'https://www.investopedia.com/terms/s/sector-weightings.asp',
  transaction_cost: 'https://www.investopedia.com/terms/t/transactioncosts.asp',
  liquidity: 'https://www.investopedia.com/terms/l/liquidity.asp',
  survivorship_bias: 'https://www.investopedia.com/terms/s/survivorshipbias.asp',
};

/**
 * Returns direct Investopedia URL if present in map, otherwise falls back to
 * Google Search and emits a console warning.
 */
export function getLearnMoreUrl(ratioIdOrName: string): string {
  const normalizedKey = ratioIdOrName.toLowerCase().trim().replace(/[\s\-_/.]+/g, '_');
  const directUrl =
    INVESTOPEDIA_URLS[normalizedKey] ||
    INVESTOPEDIA_URLS[ratioIdOrName.toLowerCase().trim()] ||
    INVESTOPEDIA_URLS[ratioIdOrName];

  if (directUrl) {
    return directUrl;
  }

  // Fallback requirement: Log warning and fallback to google search
  console.warn(
    `[Equiforge] Warning: No direct Investopedia article URL mapped for ratio "${ratioIdOrName}". Falling back to search.`
  );
  return `https://www.google.com/search?q=${encodeURIComponent(`${ratioIdOrName} investopedia`)}`;
}

/**
 * Standard LearnMoreLink component:
 * - Real anchor tag (<a href={url} target="_blank" rel="noopener noreferrer">Learn more ↗</a>)
 * - Amber text (#FF9F1A)
 * - Underline on hover
 * - Visible keyboard focus outline
 * - Calls event.stopPropagation() on click so parent row click handlers cannot block it
 */
export interface LearnMoreLinkProps {
  ratioId: string;
  ratioName?: string;
  className?: string;
}

export const LearnMoreLink: React.FC<LearnMoreLinkProps> = ({
  ratioId,
  ratioName,
  className = '',
}) => {
  const url = getLearnMoreUrl(ratioId || ratioName || '');

  return React.createElement(
    'a',
    {
      href: url,
      target: '_blank',
      rel: 'noopener noreferrer',
      onClick: (e: React.MouseEvent<HTMLAnchorElement>) => {
        e.stopPropagation();
      },
      className: `inline-flex items-center gap-1 font-mono text-[#FF9F1A] hover:underline focus:outline-none focus:ring-1 focus:ring-[#FF9F1A] focus:ring-offset-1 focus:ring-offset-[#121212] transition-colors whitespace-nowrap cursor-pointer select-none ${className}`,
      title: `Learn more about ${ratioName || ratioId} on Investopedia`,
    },
    React.createElement('span', null, 'Learn more'),
    React.createElement('span', { className: 'text-[10px] select-none ml-0.5' }, '↗')
  );
};

export interface RatioDefinition {
  id: string;
  name: string;
  symbol: string;
  oneLineMeaning: string;
  higherIsBetter: boolean;
  unit: string;
  decimals: number;
  investopediaQuery: string;
  learnMoreUrl: string;
}

/**
 * Table A: Index Risk/Return Ratios
 */
export const RISK_RETURN_RATIOS: RatioDefinition[] = [
  {
    id: 'sharpe',
    name: 'Risk-Adjusted Return (Sharpe Ratio)',
    symbol: 'Sharpe',
    oneLineMeaning:
      'Measures excess return earned above the 6.5% bank fixed-deposit rate per unit of total risk (>1.0 is strong).',
    higherIsBetter: true,
    unit: '',
    decimals: 2,
    investopediaQuery: 'Sharpe Ratio',
    learnMoreUrl: getLearnMoreUrl('sharpe'),
  },
  {
    id: 'sortino',
    name: 'Downside Risk-Adjusted Return (Sortino Ratio)',
    symbol: 'Sortino',
    oneLineMeaning:
      'Like Sharpe, but penalizes only harmful downside volatility while ignoring upside volatility.',
    higherIsBetter: true,
    unit: '',
    decimals: 2,
    investopediaQuery: 'Sortino Ratio',
    learnMoreUrl: getLearnMoreUrl('sortino'),
  },
  {
    id: 'calmar',
    name: 'Drawdown Recovery Ratio (Calmar Ratio)',
    symbol: 'Calmar',
    oneLineMeaning:
      'Annualized growth rate divided by the worst historical drawdown; reveals return relative to peak pain.',
    higherIsBetter: true,
    unit: '',
    decimals: 2,
    investopediaQuery: 'Calmar Ratio',
    learnMoreUrl: getLearnMoreUrl('calmar'),
  },
  {
    id: 'info_ratio',
    name: 'Active Manager Skill (Information Ratio)',
    symbol: 'IR',
    oneLineMeaning:
      'Measures consistency of beating the benchmark per unit of relative tracking volatility.',
    higherIsBetter: true,
    unit: '',
    decimals: 2,
    investopediaQuery: 'Information Ratio',
    learnMoreUrl: getLearnMoreUrl('info_ratio'),
  },
  {
    id: 'treynor',
    name: 'Systematic Risk Return (Treynor Ratio)',
    symbol: 'Treynor',
    oneLineMeaning:
      'Excess return earned per unit of market non-diversifiable systematic risk (Beta).',
    higherIsBetter: true,
    unit: '',
    decimals: 2,
    investopediaQuery: 'Treynor Ratio',
    learnMoreUrl: getLearnMoreUrl('treynor'),
  },
  {
    id: 'beta',
    name: 'Market Sensitivity (Beta)',
    symbol: 'Beta',
    oneLineMeaning:
      'Sensitivity to market swings. Beta > 1.0 amplifies bull market gains but also market falls.',
    higherIsBetter: true,
    unit: 'x',
    decimals: 2,
    investopediaQuery: 'Beta Stock',
    learnMoreUrl: getLearnMoreUrl('beta'),
  },
  {
    id: 'alpha',
    name: "Excess Risk-Adjusted Return (Jensen's Alpha)",
    symbol: 'Alpha',
    oneLineMeaning:
      'Annualized percentage gain generated above what the CAPM model predicted for this level of risk.',
    higherIsBetter: true,
    unit: '%',
    decimals: 2,
    investopediaQuery: "Jensen's Alpha",
    learnMoreUrl: getLearnMoreUrl('alpha'),
  },
  {
    id: 'up_capture',
    name: 'Up-Market Capture Ratio',
    symbol: 'Up Capture',
    oneLineMeaning:
      'Percentage of benchmark returns captured when the market is rising (>100% means beating rallies).',
    higherIsBetter: true,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Up-Market Capture Ratio',
    learnMoreUrl: getLearnMoreUrl('up_capture'),
  },
  {
    id: 'down_capture',
    name: 'Down-Market Capture Ratio',
    symbol: 'Down Capture',
    oneLineMeaning:
      'Percentage of market drop suffered during sell-offs (<100% cushions capital during falls).',
    higherIsBetter: false,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Down-Market Capture Ratio',
    learnMoreUrl: getLearnMoreUrl('down_capture'),
  },
  {
    id: 'tracking_error',
    name: 'Benchmark Deviation (Tracking Error)',
    symbol: 'TE',
    oneLineMeaning:
      'Annualized volatility of excess returns; reflects how closely or actively the portfolio moves vs index.',
    higherIsBetter: false,
    unit: '%',
    decimals: 2,
    investopediaQuery: 'Tracking Error',
    learnMoreUrl: getLearnMoreUrl('tracking_error'),
  },
  {
    id: 'max_drawdown',
    name: 'Biggest Peak-to-Trough Fall (Max Drawdown)',
    symbol: 'Max DD',
    oneLineMeaning:
      'The worst peak-to-trough decline experienced by an investor during major market corrections.',
    higherIsBetter: false,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Maximum Drawdown',
    learnMoreUrl: getLearnMoreUrl('max_drawdown'),
  },
  {
    id: 'win_rate_monthly',
    name: 'Monthly Win Rate (% Positive Months)',
    symbol: 'Win Rate',
    oneLineMeaning:
      'Percentage of historical calendar months that finished with a positive total return.',
    higherIsBetter: true,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Win Rate Trading',
    learnMoreUrl: getLearnMoreUrl('win_rate_monthly'),
  },
];

/**
 * Table B: Portfolio Fundamentals (Equal-Weighted Average of 100 Stocks vs Benchmark)
 */
export const PORTFOLIO_FUNDAMENTALS: RatioDefinition[] = [
  {
    id: 'pe',
    name: 'Price to Earnings Multiple (P/E Ratio)',
    symbol: 'P/E',
    oneLineMeaning:
      'Stock price divided by annual earnings per share; lower indicates more value per rupee of profit.',
    higherIsBetter: false,
    unit: 'x',
    decimals: 1,
    investopediaQuery: 'Price-to-Earnings Ratio',
    learnMoreUrl: getLearnMoreUrl('pe'),
  },
  {
    id: 'pb',
    name: 'Price to Book Value (P/B Ratio)',
    symbol: 'P/B',
    oneLineMeaning: 'Market capitalization divided by company net accounting book value.',
    higherIsBetter: false,
    unit: 'x',
    decimals: 2,
    investopediaQuery: 'Price-to-Book Ratio',
    learnMoreUrl: getLearnMoreUrl('pb'),
  },
  {
    id: 'dividend_yield',
    name: 'Annual Cash Dividend Yield',
    symbol: 'Div Yield',
    oneLineMeaning: 'Annual cash dividends paid as a percentage of current share price.',
    higherIsBetter: true,
    unit: '%',
    decimals: 2,
    investopediaQuery: 'Dividend Yield',
    learnMoreUrl: getLearnMoreUrl('dividend_yield'),
  },
  {
    id: 'roe',
    name: 'Return on Equity (ROE)',
    symbol: 'ROE',
    oneLineMeaning:
      'Net profit generated per rupee of shareholders equity capital (>15% indicates quality).',
    higherIsBetter: true,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Return on Equity',
    learnMoreUrl: getLearnMoreUrl('roe'),
  },
  {
    id: 'roce',
    name: 'Return on Capital Employed (ROCE)',
    symbol: 'ROCE',
    oneLineMeaning:
      'Operating profit generated per rupee of total capital employed (equity + debt).',
    higherIsBetter: true,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Return on Capital Employed',
    learnMoreUrl: getLearnMoreUrl('roce'),
  },
  {
    id: 'debt_to_equity',
    name: 'Financial Leverage (Debt to Equity)',
    symbol: 'D/E',
    oneLineMeaning:
      'Total company debt divided by shareholders equity (<1.0 indicates a conservative balance sheet).',
    higherIsBetter: false,
    unit: 'x',
    decimals: 2,
    investopediaQuery: 'Debt-to-Equity Ratio',
    learnMoreUrl: getLearnMoreUrl('debt_to_equity'),
  },
  {
    id: 'interest_coverage',
    name: 'Debt Servicing Ability (Interest Coverage)',
    symbol: 'ICR',
    oneLineMeaning:
      'Operating profit divided by interest expense; how easily debt interest can be paid from operations.',
    higherIsBetter: true,
    unit: 'x',
    decimals: 1,
    investopediaQuery: 'Interest Coverage Ratio',
    learnMoreUrl: getLearnMoreUrl('interest_coverage'),
  },
  {
    id: 'net_profit_margin',
    name: 'Net Profit Margin (%)',
    symbol: 'NPM',
    oneLineMeaning: 'Percentage of total sales revenue converted into net bottom-line profit.',
    higherIsBetter: true,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Net Profit Margin',
    learnMoreUrl: getLearnMoreUrl('net_profit_margin'),
  },
  {
    id: 'eps_growth',
    name: 'Earnings Per Share 3-Year CAGR',
    symbol: 'EPS Growth',
    oneLineMeaning: 'Annualized growth rate in earnings per share over the past 3 fiscal years.',
    higherIsBetter: true,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Compound Annual Growth Rate',
    learnMoreUrl: getLearnMoreUrl('eps_growth'),
  },
  {
    id: 'sales_growth',
    name: 'Sales Revenue 3-Year CAGR',
    symbol: 'Sales Growth',
    oneLineMeaning:
      'Annualized percentage growth in top-line sales turnover over the past 3 fiscal years.',
    higherIsBetter: true,
    unit: '%',
    decimals: 1,
    investopediaQuery: 'Revenue Growth',
    learnMoreUrl: getLearnMoreUrl('sales_growth'),
  },
  {
    id: 'peg_ratio',
    name: 'Price/Earnings to Growth (PEG Ratio)',
    symbol: 'PEG',
    oneLineMeaning:
      'P/E multiple divided by earnings growth rate (<1.0 suggests an undervalued growth stock).',
    higherIsBetter: false,
    unit: 'x',
    decimals: 2,
    investopediaQuery: 'PEG Ratio',
    learnMoreUrl: getLearnMoreUrl('peg_ratio'),
  },
];
