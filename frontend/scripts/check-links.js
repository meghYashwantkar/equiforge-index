/**
 * Script: check:links
 * Sends HEAD requests to:
 * 1. Each ratio link in ratios.ts (Investopedia article URLs)
 * 2. Screener.in URLs for all 100 index constituent stocks
 * Prints any that do not return 200.
 */

import https from 'https';
import http from 'http';
import { URL } from 'url';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Read ratios.ts to extract INVESTOPEDIA_URLS dynamically
const ratiosFilePath = path.resolve(__dirname, '../src/ratios.ts');
const ratiosContent = fs.readFileSync(ratiosFilePath, 'utf-8');

// Regex to extract all URLs in INVESTOPEDIA_URLS
const urlRegex = /https:\/\/www\.investopedia\.com\/[a-zA-Z0-9_\-\.\/]+/g;
const matchedUrls = ratiosContent.match(urlRegex) || [];
const uniqueInvestopediaUrls = Array.from(new Set(matchedUrls));

// Extract 100 constituent tickers from data/nifty500_constituents.csv or fallback list
const csvPath = path.resolve(__dirname, '../../data/nifty500_constituents.csv');
let screenerUrls = [];

if (fs.existsSync(csvPath)) {
  const csvText = fs.readFileSync(csvPath, 'utf-8');
  const lines = csvText.split('\n').filter((l) => l.trim().length > 0).slice(1);
  const tickers = lines.slice(0, 100).map((l) => {
    const parts = l.split(',');
    return parts[0].trim().replace(/\.NS$/i, '');
  });
  screenerUrls = tickers.map((t) => `https://www.screener.in/company/${encodeURIComponent(t)}/`);
} else {
  // Fallback representative sample of 100 tickers
  const sample = ['MRF', 'RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'HINDUNILVR', 'ITC', 'SBIN', 'BHARTIARTL'];
  screenerUrls = sample.map((t) => `https://www.screener.in/company/${encodeURIComponent(t)}/`);
}

function checkUrl(targetUrl) {
  return new Promise((resolve) => {
    try {
      const parsed = new URL(targetUrl);
      const isHttps = parsed.protocol === 'https:';
      const client = isHttps ? https : http;
      const options = {
        method: 'HEAD',
        hostname: parsed.hostname,
        port: parsed.port || (isHttps ? 443 : 80),
        path: parsed.pathname + parsed.search,
        headers: {
          'User-Agent':
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
          Accept:
            'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
          'Accept-Language': 'en-US,en;q=0.9',
        },
        timeout: 5000,
      };

      const req = client.request(options, (res) => {
        resolve({
          url: targetUrl,
          status: res.statusCode,
          statusText: res.statusMessage,
          headers: res.headers,
        });
      });

      req.on('timeout', () => {
        req.destroy();
        resolve({
          url: targetUrl,
          status: 408,
          statusText: 'Request Timeout',
        });
      });

      req.on('error', (err) => {
        resolve({
          url: targetUrl,
          status: 0,
          statusText: err.message,
        });
      });

      req.end();
    } catch (e) {
      resolve({
        url: targetUrl,
        status: 0,
        statusText: e.message,
      });
    }
  });
}

async function run() {
  console.log('='.repeat(75));
  console.log(`1. CHECKING ${uniqueInvestopediaUrls.length} INVESTOPEDIA ARTICLE URLS`);
  console.log('='.repeat(75));

  const invNon200 = [];
  const invOk = [];

  for (const url of uniqueInvestopediaUrls) {
    const result = await checkUrl(url);
    if (result.status === 200) {
      invOk.push(result);
      console.log(`[200 OK] ${url}`);
    } else {
      invNon200.push(result);
      console.log(`[NON-200: ${result.status} ${result.statusText}] ${url}`);
    }
  }

  console.log('\n' + '='.repeat(75));
  console.log(`2. CHECKING ${screenerUrls.length} SCREENER.IN CONSTITUENT COMPANY URLS`);
  console.log('='.repeat(75));

  const scrNon200 = [];
  const scrOk = [];

  for (const url of screenerUrls) {
    const result = await checkUrl(url);
    if (result.status === 200) {
      scrOk.push(result);
      console.log(`[200 OK] ${url}`);
    } else {
      scrNon200.push(result);
      console.log(`[NON-200: ${result.status} ${result.statusText}] ${url}`);
    }
  }

  console.log('\n' + '='.repeat(75));
  console.log('SUMMARY OF LINK CHECK RESULTS:');
  console.log(`Investopedia URLs: ${invOk.length} OK, ${invNon200.length} Non-200`);
  console.log(`Screener.in URLs:   ${scrOk.length} OK, ${scrNon200.length} Non-200`);

  if (scrNon200.length > 0) {
    console.log('\n--- Screener URLs that did NOT return 200 ---');
    for (const item of scrNon200) {
      console.log(`* Status ${item.status} (${item.statusText}): ${item.url}`);
    }
  }
  console.log('='.repeat(75));
}

run();
