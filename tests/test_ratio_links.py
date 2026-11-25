import os
import re
import unittest

class TestRatioLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ratios_file = os.path.join(os.path.dirname(__file__), "..", "frontend", "src", "ratios.ts")
        with open(ratios_file, "r", encoding="utf-8") as f:
            cls.content = f.read()

        # Parse map
        m = re.search(r"export const INVESTOPEDIA_URLS:\s*Record<string,\s*string>\s*=\s*\{([\s\S]*?)\};", cls.content)
        cls.url_map = {}
        if m:
            pairs = re.findall(r"['\"]?([a-zA-Z0-9_\-]+)['\"]?\s*:\s*['\"](https://www\.investopedia\.com/[^'\"]+)['\"]", m.group(1))
            for k, v in pairs:
                cls.url_map[k] = v

    def test_map_not_empty(self):
        """Map must have extensive entries."""
        self.assertGreater(len(self.url_map), 30)

    def test_table_a_ratios_have_urls(self):
        """Every Table A risk/return ratio must have a direct Investopedia URL."""
        expected = [
            "sharpe", "sortino", "calmar", "info_ratio", "treynor",
            "beta", "alpha", "up_capture", "down_capture", "tracking_error",
            "max_drawdown", "win_rate_monthly"
        ]
        for r in expected:
            self.assertIn(r, self.url_map, f"Missing Table A ratio: {r}")
            self.assertTrue(self.url_map[r].startswith("https://www.investopedia.com/terms/"))

    def test_sortino_ratio_exact_url(self):
        """Sortino must specifically match https://www.investopedia.com/terms/s/sortinoratio.asp."""
        self.assertEqual(
            self.url_map.get("sortino"),
            "https://www.investopedia.com/terms/s/sortinoratio.asp"
        )

    def test_table_b_fundamentals_have_urls(self):
        """Every Table B fundamental must have a direct Investopedia URL."""
        expected = [
            "pe", "pb", "dividend_yield", "roe", "roce",
            "debt_to_equity", "interest_coverage", "net_profit_margin",
            "eps_growth", "sales_growth", "peg_ratio"
        ]
        for f in expected:
            self.assertIn(f, self.url_map, f"Missing Table B fundamental: {f}")
            self.assertTrue(self.url_map[f].startswith("https://www.investopedia.com/terms/"))

    def test_glossary_and_stocks_metrics_have_urls(self):
        """Key metrics in Stocks Tab and Glossary must be mapped."""
        expected = [
            "1y_return", "cagr", "200_dma", "equal_weight", "rebalance",
            "adx", "rsi", "atr", "vol_252d", "dist_52w_high", "momentum",
            "market_cap", "sector_cap", "buffer_rule"
        ]
        for m in expected:
            self.assertIn(m, self.url_map, f"Missing metric/glossary entry: {m}")
            self.assertTrue(self.url_map[m].startswith("https://www.investopedia.com/terms/"))


if __name__ == "__main__":
    unittest.main()

