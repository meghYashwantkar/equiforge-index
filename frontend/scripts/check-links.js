/**
 * Script: check:links
 * Sends a HEAD request to each URL in the Investopedia ratio map
 * and prints any that do not return 200.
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
const uniqueUrls = Array.from(new Set(matchedUrls));

console.log('='.repeat(70));
console.log(`CHECKING ${uniqueUrls.length} INVESTOPEDIA ARTICLE URLS VIA HTTP HEAD REQUEST`);
console.log('='.repeat(70));

function checkUrl(targetUrl) {
  return new Promise((resolve) => {
    try {
      const parsed = new URL(targetUrl);
      const options = {
        method: 'HEAD',
        hostname: parsed.hostname,
        path: parsed.pathname + parsed.search,
        headers: {
          'User-Agent':
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
          Accept:
            'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
          'Accept-Language': 'en-US,en;q=0.9',
        },
        timeout: 8000,
      };

      const req = https.request(options, (res) => {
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
  const non200List = [];
  const okList = [];

  for (const url of uniqueUrls) {
    const result = await checkUrl(url);
    if (result.status === 200) {
      okList.push(result);
      console.log(`[200 OK] ${url}`);
    } else {
      non200List.push(result);
      console.log(`[NON-200: ${result.status} ${result.statusText}] ${url}`);
    }
  }

  console.log('\n' + '='.repeat(70));
  console.log('SUMMARY OF HEAD REQUEST RESULTS:');
  console.log(`Total URLs Checked: ${uniqueUrls.length}`);
  console.log(`Status 200 OK:     ${okList.length}`);
  console.log(`Non-200 Responses: ${non200List.length}`);

  if (non200List.length > 0) {
    console.log('\n--- URLs that did NOT return 200 ---');
    for (const item of non200List) {
      console.log(`* Status ${item.status} (${item.statusText}): ${item.url}`);
    }
    console.log('\nNote: Automated bot requests to investopedia.com often receive Cloudflare HTTP 403 challenge blocks in headless/CLI environments, while opening natively in user browsers.');
  }
  console.log('='.repeat(70));
}

run();

