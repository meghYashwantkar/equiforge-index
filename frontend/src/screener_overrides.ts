/**
 * Screener.in URL Generator & Symbol Overrides
 *
 * Rules:
 * 1. Strip '.NS' suffix from ticker symbols.
 * 2. Encode special characters in symbol with encodeURIComponent (e.g., 'M&M' -> 'M%26M').
 * 3. Consult SCREENER_OVERRIDES for any symbol where Screener's slug differs from NSE ticker.
 * 4. Optional config toggle to append '/consolidated/'.
 *
 * Target URL structure: https://www.screener.in/company/<slug>/[consolidated/]
 */

export interface ScreenerUrlOptions {
  consolidated?: boolean;
}

// Override map for symbols whose Screener slug differs from the standard NSE ticker
export const SCREENER_OVERRIDES: Record<string, string> = {
  // Example overrides if Screener uses distinct slugs:
  // 'MCDOWELL-N': 'UNITDSPR',
};

/**
 * Extracts and cleans the ticker symbol for Screener.in lookup.
 * Strips '.NS' case-insensitively and returns trimmed symbol.
 */
export function cleanTickerSymbol(ticker: string): string {
  if (!ticker) return '';
  return ticker.replace(/\.NS$/i, '').trim();
}

/**
 * Resolves the Screener.in company slug for a given NSE ticker symbol.
 * Checks SCREENER_OVERRIDES first; otherwise uses encodeURIComponent on the clean symbol.
 */
export function getScreenerSlug(ticker: string): string {
  const clean = cleanTickerSymbol(ticker);
  if (!clean) return '';
  if (SCREENER_OVERRIDES[clean]) {
    return SCREENER_OVERRIDES[clean];
  }
  return encodeURIComponent(clean);
}

/**
 * Generates the full canonical Screener.in URL for an NSE stock ticker.
 *
 * @param ticker - e.g. "MRF.NS", "MRF", "M&M.NS", "TATAMOTORS"
 * @param options - optional configuration (e.g. { consolidated: true })
 * @returns Fully formatted URL e.g. "https://www.screener.in/company/MRF/" or "https://www.screener.in/company/M%26M/"
 */
export function screenerUrl(ticker: string, options?: ScreenerUrlOptions): string {
  const slug = getScreenerSlug(ticker);
  const suffix = options?.consolidated ? 'consolidated/' : '';
  return `https://www.screener.in/company/${slug}/${suffix}`;
}

