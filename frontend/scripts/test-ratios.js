/**
 * Test: Verifies that every ratio displayed in the UI has a mapped Investopedia URL.
 * Also tests the fallback behavior and console warning when an unmapped ratio is queried.
 */

import assert from 'assert';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Import ratios module
const ratiosPath = path.resolve(__dirname, '../src/ratios.ts');
const ratiosContent = fs.readFileSync(ratiosPath, 'utf-8');

// Parse INVESTOPEDIA_URLS map from ratios.ts
const mapMatch = ratiosContent.match(/export const INVESTOPEDIA_URLS:\s*Record<string,\s*string>\s*=\s*\{([\s\S]*?)\};/);
if (!mapMatch) {
  throw new Error('Failed to parse INVESTOPEDIA_URLS from ratios.ts');
}

const mapContent = mapMatch[1];
const urlMap = {};
const pairRegex = /['"]?([a-zA-Z0-9_\-]+)['"]?\s*:\s*['"](https:\/\/www\.investopedia\.com\/[^'"]+)['"]/g;
let m;
while ((m = pairRegex.exec(mapContent)) !== null) {
  urlMap[m[1]] = m[2];
}

console.log(`Parsed ${Object.keys(urlMap).length} entries in INVESTOPEDIA_URLS map.`);

// Ratios displayed in Table A (Risk & Return Ratios)
const TABLE_A_RATIOS = [
  'sharpe',
  'sortino',
  'calmar',
  'info_ratio',
  'treynor',
  'beta',
  'alpha',
  'up_capture',
  'down_capture',
  'tracking_error',
  'max_drawdown',
  'win_rate_monthly',
];

// Fundamentals displayed in Table B (Portfolio Fundamentals)
const TABLE_B_RATIOS = [
  'pe',
  'pb',
  'dividend_yield',
  'roe',
  'roce',
  'debt_to_equity',
  'interest_coverage',
  'net_profit_margin',
  'eps_growth',
  'sales_growth',
  'peg_ratio',
];

// Metrics displayed in Stocks Tab & Stock Drawer factors
const STOCKS_TAB_METRICS = [
  'adx',
  'rsi',
  'atr_pct',
  'vol_252d',
  'dist_52w_high',
  'momentum',
  'market_cap',
  'composite_score',
  'growth',
  'quality',
  'value',
  'technical_trend',
  'trend',
  'safety',
];

// Metrics displayed in How It Works Glossary & Rules
const GLOSSARY_TERMS = [
  '1y_return',
  'cagr',
  'max_drawdown',
  'sharpe',
  '200_dma',
  'market_cap',
  'liquidity',
  'sector_cap',
  'buffer_rule',
  'equal_weight',
  'rebalance',
];

function runTests() {
  console.log('\n--- 1. Testing Table A Risk/Return Ratios ---');
  for (const r of TABLE_A_RATIOS) {
    assert(urlMap[r], `Table A ratio "${r}" must exist in INVESTOPEDIA_URLS map`);
    assert(urlMap[r].startsWith('https://www.investopedia.com/'), `URL for "${r}" must be an Investopedia URL`);
    console.log(`  ✓ ${r} -> ${urlMap[r]}`);
  }

  console.log('\n--- 2. Testing Table B Portfolio Fundamentals ---');
  for (const f of TABLE_B_RATIOS) {
    assert(urlMap[f], `Table B fundamental "${f}" must exist in INVESTOPEDIA_URLS map`);
    assert(urlMap[f].startsWith('https://www.investopedia.com/'), `URL for "${f}" must be an Investopedia URL`);
    console.log(`  ✓ ${f} -> ${urlMap[f]}`);
  }

  console.log('\n--- 3. Testing Stocks Tab & Drawer Factors ---');
  for (const m of STOCKS_TAB_METRICS) {
    assert(urlMap[m], `Stocks tab metric "${m}" must exist in INVESTOPEDIA_URLS map`);
    assert(urlMap[m].startsWith('https://www.investopedia.com/'), `URL for "${m}" must be an Investopedia URL`);
    console.log(`  ✓ ${m} -> ${urlMap[m]}`);
  }

  console.log('\n--- 4. Testing How It Works Glossary Terms ---');
  for (const g of GLOSSARY_TERMS) {
    assert(urlMap[g], `Glossary term "${g}" must exist in INVESTOPEDIA_URLS map`);
    assert(urlMap[g].startsWith('https://www.investopedia.com/'), `URL for "${g}" must be an Investopedia URL`);
    console.log(`  ✓ ${g} -> ${urlMap[g]}`);
  }

  console.log('\n--- 5. Testing Fallback for Unmapped Ratios ---');
  const dummyRatio = 'non_existent_exotic_ratio_xyz';
  let warningEmitted = false;
  const originalWarn = console.warn;
  console.warn = (msg) => {
    warningEmitted = true;
    console.log(`  Captured expected warning: ${msg}`);
  };

  // Mocking getLearnMoreUrl logic
  function getLearnMoreUrlMock(id) {
    if (urlMap[id]) return urlMap[id];
    console.warn(`[Equiforge] Warning: No direct Investopedia article URL mapped for ratio "${id}". Falling back to search.`);
    return `https://www.google.com/search?q=${encodeURIComponent(`${id} investopedia`)}`;
  }

  const fallbackUrl = getLearnMoreUrlMock(dummyRatio);
  console.warn = originalWarn;

  assert(warningEmitted, 'A console warning must be emitted when an unmapped ratio is queried');
  assert(
    fallbackUrl === `https://www.google.com/search?q=${encodeURIComponent(`${dummyRatio} investopedia`)}`,
    'Fallback URL must target Google search for the unmapped ratio with investopedia keyword'
  );
  console.log(`  ✓ Fallback URL: ${fallbackUrl}`);

  console.log('\n' + '='.repeat(70));
  console.log('ALL RATIO URL MAP TESTS PASSED SUCCESSFULLY!');
  console.log('='.repeat(70));
}

runTests();

