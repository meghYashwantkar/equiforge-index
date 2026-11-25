import os
import sys
import json
import yaml

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_DIR)

from src.data_loader import load_all_market_data
from src.backtest import BacktestEngine

def main():
    config_path = os.path.join(ROOT_DIR, "config.yaml")
    with open(config_path, "r") as f:
        cfg = yaml.safe_load(f)

    print("Loading market data...")
    stock_dfs, bench_df, bench_ticker, universe_df, fundamentals = load_all_market_data(cfg)
    engine = BacktestEngine(cfg, stock_dfs, bench_df, bench_ticker, universe_df, fundamentals)

    results = {}

    for idx_type in ["aggressive", "volatile"]:
        print(f"\nComputing sensitivity matrix for {idx_type}...")
        records = []
        for n in [20, 30, 50]:
            for dma in [100, 200]:
                for roc_h in [6, 12]:
                    print(f"  > Index: {idx_type} | N: {n} | DMA: {dma} | ROC: {roc_h}M")
                    params = {"n_constituents": n, "dma_window": dma, "roc_horizon_months": roc_h}
                    bt = engine.run_backtest(idx_type, custom_params=params)
                    m = bt["metrics"]
                    records.append({
                        "Constituents (N)": n,
                        "DMA Window": f"{dma}-DMA",
                        "ROC Horizon": f"{roc_h}M",
                        "CAGR (Gross)": f"{m['cagr_gross']*100:.2f}%",
                        "CAGR (Net)": f"{m['cagr_net']*100:.2f}%",
                        "Volatility": f"{m['volatility_gross']*100:.2f}%",
                        "Sharpe Ratio": f"{m['sharpe_gross']:.2f}",
                        "Sortino Ratio": f"{m['sortino_gross']:.2f}",
                        "Max Drawdown": f"{m['max_drawdown_gross']*100:.2f}%",
                        "Annual Turnover": f"{m['annual_turnover_pct']:.1f}%"
                    })
        results[idx_type] = records

    out_file = os.path.join(ROOT_DIR, "data", "sensitivity_cache.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n[DONE] Saved sensitivity matrix to {out_file}!")

if __name__ == "__main__":
    main()

