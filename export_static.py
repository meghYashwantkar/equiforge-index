"""
Export static JSON payloads from Equiforge FastAPI endpoints into frontend/public/data/
so the React dashboard can run standalone on GitHub Pages without a Python backend.

Usage:
  python export_static.py          # Export all endpoints to frontend/public/data/
  python export_static.py --check  # Verify exported files exist, are valid JSON, and total < 50 MB
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, Set, Tuple

ROOT_DIR = Path(__file__).resolve().parent
DATA_OUT_DIR = ROOT_DIR / "frontend" / "public" / "data"
MAX_TOTAL_MB = 50.0


def verify_static_export(out_dir: Path = DATA_OUT_DIR) -> Tuple[int, float]:
    """Validate exported JSON files exist, parse cleanly, and fit under 50 MB."""
    if not out_dir.exists():
        raise FileNotFoundError(f"Static export directory missing: {out_dir}")

    required_files = [
        "meta.json",
        "benchmarks.json",
        "benchmarks_series.json",
        "config.json",
        "how_it_works.json",
        "sensitivity_aggressive.json",
        "sensitivity_volatile.json",
    ]
    for rf in required_files:
        p = out_dir / rf
        if not p.exists():
            raise FileNotFoundError(f"Required static export file missing: {p}")

    with open(out_dir / "benchmarks.json", "r", encoding="utf-8") as f:
        bms = json.load(f).get("benchmarks", [])
    bm_keys = [b["key"] for b in bms]
    if not bm_keys:
        raise ValueError("benchmarks.json contains no benchmarks")

    combos = [("aggressive", "high"), ("volatile", "high"), ("volatile", "low")]
    for bm in bm_keys:
        if not (out_dir / f"status_{bm}.json").exists():
            raise FileNotFoundError(f"Missing status_{bm}.json")

    expected_tickers: Set[str] = set()
    for idx_type, mode in combos:
        c_path = out_dir / f"constituents_{idx_type}_{mode}.json"
        if not c_path.exists():
            raise FileNotFoundError(f"Missing {c_path.name}")
        with open(c_path, "r", encoding="utf-8") as f:
            c_data = json.load(f)
        for c in c_data.get("constituents", []):
            expected_tickers.add(c["ticker"])

        for bm in bm_keys:
            for prefix in ("index", "validation"):
                p = out_dir / f"{prefix}_{idx_type}_{mode}_{bm}.json"
                if not p.exists():
                    raise FileNotFoundError(f"Missing {p.name}")

    for t in sorted(expected_tickers):
        sp = out_dir / f"stock_{t}.json"
        if not sp.exists():
            raise FileNotFoundError(f"Missing stock detail JSON: {sp.name}")

    json_files = sorted(out_dir.glob("*.json"))
    total_bytes = 0
    for jf in json_files:
        total_bytes += jf.stat().st_size
        with open(jf, "r", encoding="utf-8") as f:
            json.load(f)

    total_mb = total_bytes / (1024.0 * 1024.0)
    if total_mb >= MAX_TOTAL_MB:
        raise ValueError(f"Static export size {total_mb:.2f} MB exceeds {MAX_TOTAL_MB:.0f} MB limit")

    print(
        f"EXPORT CHECK PASSED: {len(json_files)} JSON files validated, "
        f"{len(bm_keys)} benchmarks, {len(expected_tickers)} unique stock drawers, "
        f"total size = {total_mb:.2f} MB (< {MAX_TOTAL_MB:.0f} MB)."
    )
    return len(json_files), total_mb


def run_export(out_dir: Path = DATA_OUT_DIR) -> None:
    """Invoke every Equiforge FastAPI endpoint via TestClient and persist JSON payloads."""
    if str(ROOT_DIR) not in sys.path:
        sys.path.insert(0, str(ROOT_DIR))

    from fastapi.testclient import TestClient
    import yaml
    from server import app, get_market_state

    out_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale files before writing fresh snapshot
    for old_f in out_dir.glob("*.json"):
        old_f.unlink()

    print("Warming FastAPI market state...", flush=True)
    get_market_state()
    client = TestClient(app)

    def fetch_and_save(route: str, filename: str) -> Dict:
        resp = client.get(route)
        if resp.status_code != 200:
            raise RuntimeError(f"GET {route} failed ({resp.status_code}): {resp.text[:200]}")
        payload = resp.json()
        out_path = out_dir / filename
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, separators=(",", ":"), ensure_ascii=False)
        return payload

    meta = fetch_and_save("/api/meta", "meta.json")
    bms_payload = fetch_and_save("/api/benchmarks", "benchmarks.json")
    fetch_and_save("/api/benchmarks/series", "benchmarks_series.json")
    cfg_payload = fetch_and_save("/api/config", "config.json")
    fetch_and_save("/api/sensitivity?index_type=aggressive", "sensitivity_aggressive.json")
    fetch_and_save("/api/sensitivity?index_type=volatile", "sensitivity_volatile.json")

    with open(ROOT_DIR / "config.yaml", "r", encoding="utf-8") as f:
        raw_cfg = yaml.safe_load(f)

    how_it_works = {
        "config_hash": meta.get("config_hash"),
        "app_name": raw_cfg.get("app_name", "Equiforge"),
        "version": raw_cfg.get("version", "3.0.0"),
        "common_rules": raw_cfg.get("common_rules", {}),
        "aggressive_index": raw_cfg.get("aggressive_index", {}),
        "volatile_index": raw_cfg.get("volatile_index", {}),
        "benchmarks": bms_payload.get("benchmarks", []),
        "disclaimer": "Educational research project, not investment advice.",
    }
    with open(out_dir / "how_it_works.json", "w", encoding="utf-8") as f:
        json.dump(how_it_works, f, indent=2, ensure_ascii=False)

    bm_keys = [b["key"] for b in bms_payload.get("benchmarks", [])]
    for bm in bm_keys:
        fetch_and_save(f"/api/status?display_benchmark={bm}", f"status_{bm}.json")

    combos = [("aggressive", "high"), ("volatile", "high"), ("volatile", "low")]
    unique_tickers: Set[str] = set()

    for idx_type, mode in combos:
        c_res = fetch_and_save(
            f"/api/constituents?index_type={idx_type}&mode={mode}",
            f"constituents_{idx_type}_{mode}.json",
        )
        for c in c_res.get("constituents", []):
            unique_tickers.add(c["ticker"])

        for bm in bm_keys:
            fetch_and_save(
                f"/api/index/{idx_type}?mode={mode}&display_benchmark={bm}",
                f"index_{idx_type}_{mode}_{bm}.json",
            )
            fetch_and_save(
                f"/api/validation?index_type={idx_type}&mode={mode}&display_benchmark={bm}",
                f"validation_{idx_type}_{mode}_{bm}.json",
            )

    print(f"Exporting {len(unique_tickers)} unique constituent stock details...", flush=True)
    for t in sorted(unique_tickers):
        fetch_and_save(f"/api/stock/{t}", f"stock_{t}.json")

    verify_static_export(out_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export static JSON files for Equiforge GitHub Pages.")
    parser.add_argument("--check", action="store_true", help="Verify existing frontend/public/data export without running backend.")
    args = parser.parse_args()

    if args.check:
        verify_static_export()
    else:
        run_export()


if __name__ == "__main__":
    main()
