"""
Institutional Indian Equity Index Platform & Quantitative Backtesting Terminal.
Constructs, attribution-analyzes, and backtests two equal-weighted equity indices on NSE:
1. NMAG30: Nifty Midcap Aggressive Growth & Momentum 30
2. NMHI30 / NMLO30: Nifty Midcap Volatile 30 (High-Volatility & Low-Volatility Modes)
"""

import os
import sys

# Add project root to sys.path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import io
import copy
import yaml
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from src.data_loader import load_all_market_data, SURVIVORSHIP_BIAS_WARNING
from src.backtest import BacktestEngine
from src.metrics import format_metrics_table, calculate_drawdown_series, calculate_rolling_returns

# ------------------------------------------------------------------------------
# PAGE CONFIGURATION & INSTITUTIONAL THEME
# ------------------------------------------------------------------------------
st.set_page_config(
    page_title="NSE Quantitative Index Platform | NMAG30 & NMHI30",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Institutional CSS
st.markdown("""
<style>
    /* Global Background and Typography */
    .main {
        background-color: #0b0f19;
        color: #f1f5f9;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    
    /* Top Banner */
    .platform-header {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 24px 30px;
        margin-bottom: 25px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4);
    }
    .platform-title {
        font-size: 28px;
        font-weight: 800;
        letter-spacing: -0.5px;
        color: #ffffff;
        margin: 0;
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .platform-subtitle {
        font-size: 14px;
        color: #94a3b8;
        margin-top: 6px;
        margin-bottom: 0px;
    }
    .platform-badge {
        background: #0284c7;
        color: #ffffff;
        font-size: 11px;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 6px;
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }

    /* KPI Metric Cards */
    .kpi-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
        gap: 14px;
        margin-bottom: 25px;
    }
    .kpi-card {
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 10px;
        padding: 16px;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .kpi-card:hover {
        border-color: #3b82f6;
        transform: translateY(-2px);
    }
    .kpi-label {
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: #94a3b8;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 22px;
        font-weight: 800;
        color: #ffffff;
        font-feature-settings: "tnum";
    }
    .kpi-sub {
        font-size: 11px;
        margin-top: 4px;
        font-weight: 600;
    }
    .val-positive { color: #10b981; }
    .val-negative { color: #ef4444; }
    .val-neutral { color: #38bdf8; }

    /* Survivorship Bias Banner */
    .survivorship-banner {
        background: rgba(245, 158, 11, 0.08);
        border: 1px solid rgba(245, 158, 11, 0.3);
        border-radius: 8px;
        padding: 12px 18px;
        font-size: 12px;
        color: #fde68a;
        margin-bottom: 24px;
        display: flex;
        align-items: center;
        gap: 10px;
    }

    /* Streamlit overrides */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #111827;
        border-radius: 6px 6px 0px 0px;
        border: 1px solid #1f2937;
        border-bottom: none;
        padding: 10px 18px;
        font-weight: 600;
        font-size: 13px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1e293b !important;
        border-color: #38bdf8 !important;
        color: #38bdf8 !important;
    }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------------------
# CACHED DATA & SIMULATION ENGINE INITIALIZATION
# ------------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading Indian Equity Universe and 10Y Price History...")
def get_market_data():
    with open("config.yaml", "r") as f:
        config = yaml.safe_load(f)
    stock_dfs, bench_df, bench_ticker, universe_df, fundamentals = load_all_market_data(config)
    return config, stock_dfs, bench_df, bench_ticker, universe_df, fundamentals


@st.cache_data(show_spinner="Simulating Rules-Based Factor Construction & Attribution...")
def run_simulation(index_type: str, volatile_mode: str, custom_params: dict):
    config, stock_dfs, bench_df, bench_ticker, universe_df, fundamentals = get_market_data()
    engine = BacktestEngine(
        config=config,
        stock_dfs=stock_dfs,
        benchmark_df=bench_df,
        benchmark_ticker=bench_ticker,
        universe_df=universe_df,
        fundamentals=fundamentals
    )
    results = engine.run_backtest(
        index_type=index_type,
        volatile_mode=volatile_mode,
        custom_params=custom_params
    )
    return results, config, universe_df


# ------------------------------------------------------------------------------
# SIDEBAR PARAMETERS & RECONSTITUTION CONTROLS
# ------------------------------------------------------------------------------
config, stock_dfs, bench_df, bench_ticker, universe_df, fundamentals = get_market_data()

with st.sidebar:
    st.markdown("### 🏛️ Index Methodology & Settings")
    st.markdown("Configure quantitative parameters and execute rebalancing.")

    # Index Selection
    index_choice = st.selectbox(
        "Target Index Methodology",
        [
            "Nifty Midcap Aggressive Growth & Momentum 30 (NMAG30)",
            "Nifty Midcap Volatile 30 - High Volatility Mode (NMHI30)",
            "Nifty Midcap Volatile 30 - Low Volatility Mode (NMLO30)"
        ],
        index=0
    )

    if "Aggressive" in index_choice:
        index_type = "aggressive"
        volatile_mode = "high"
        index_label = "Nifty Midcap Aggressive Growth 30"
        index_ticker = "NMAG30"
    elif "High Volatility" in index_choice:
        index_type = "volatile"
        volatile_mode = "high"
        index_label = "Nifty Midcap High Volatility 30"
        index_ticker = "NMHI30"
    else:
        index_type = "volatile"
        volatile_mode = "low"
        index_label = "Nifty Midcap Low Volatility 30"
        index_ticker = "NMLO30"

    st.markdown("---")
    st.markdown("#### 📐 Construction Hyperparameters")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        n_constituents = st.slider("Constituents (N)", min_value=15, max_value=50, value=30, step=5)
    with col_s2:
        sector_cap_pct = st.slider("Sector Cap", min_value=0.15, max_value=0.40, value=0.25, step=0.05, format="%d%%",
                                   help="Max allowed weight in any single sector. Excess stocks replaced by next ranked non-breaching sector.")

    col_s3, col_s4 = st.columns(2)
    with col_s3:
        buffer_multiplier = st.slider("Buffer Multiplier", min_value=1.0, max_value=2.0, value=1.5, step=0.1,
                                      help="Existing constituents remain unless rank > Buffer * N (e.g. 1.5 * 30 = 45).")
    with col_s4:
        tx_cost_bps = st.slider("Turnover Cost (bps)", min_value=0, max_value=50, value=20, step=5,
                                help="One-way transaction cost per rebalance turnover (default 20 bps = 0.2%).")

    risk_free_rate_pct = st.slider("Risk-Free Rate (%)", min_value=4.0, max_value=8.5, value=6.5, step=0.25,
                                   help="Annual risk-free benchmark rate for Sharpe and Sortino ratios.")

    # Strategy-specific toggles
    st.markdown("---")
    st.markdown("#### ⚙️ Factor & Technical Regimes")

    if index_type == "aggressive":
        dma_window = st.radio("Trend Regime Window", [200, 100], index=0, format_func=lambda x: f"{x}-Day Moving Average")
        roc_horizon = st.radio("Momentum Horizon", [12, 6], index=0, format_func=lambda x: f"{x}-Month Horizon" if x == 6 else "12-1 Month ROC (Standard Quant)")
        enforce_fund = st.checkbox("Enforce Fundamentals (ROE > 12%, Sales/Profit > 0)", value=False)
        rsi_toggle = st.checkbox("RSI(14) Momentum Band [55, 75]", value=False)
        vol_toggle = st.checkbox("Volume > 50-DMA Volume", value=False)
        custom_params = {
            "n_constituents": n_constituents,
            "sector_cap_pct": sector_cap_pct,
            "buffer_multiplier": buffer_multiplier,
            "transaction_cost_pct": tx_cost_bps / 10000.0,
            "risk_free_rate": risk_free_rate_pct / 100.0,
            "dma_window": dma_window,
            "roc_horizon_months": roc_horizon,
            "enforce_fundamentals": enforce_fund,
            "rsi_filter_enabled": rsi_toggle,
            "volume_gt_50dma": vol_toggle
        }
    else:
        custom_params = {
            "n_constituents": n_constituents,
            "sector_cap_pct": sector_cap_pct,
            "buffer_multiplier": buffer_multiplier,
            "transaction_cost_pct": tx_cost_bps / 10000.0,
            "risk_free_rate": risk_free_rate_pct / 100.0
        }

    st.markdown("---")
    st.caption("Data Universe: NSE Midcaps (₹10,000 Cr – ₹1,00,000 Cr MCap)")
    st.caption("Rebalance Schedule: Last trading day of Mar, Jun, Sep, Dec (T-1 Close Data)")


# ------------------------------------------------------------------------------
# RUN SIMULATION
# ------------------------------------------------------------------------------
bt_results, raw_config, universe_df = run_simulation(index_type, volatile_mode, custom_params)

daily_df = bt_results["daily_index"]
metrics = bt_results["metrics"]
rebal_history = bt_results["rebalance_history"]
latest_constituents = bt_results["latest_constituents"]
actual_bench = bt_results["benchmark_ticker"]

# ------------------------------------------------------------------------------
# HEADER & DISCLOSURES
# ------------------------------------------------------------------------------
st.markdown(f"""
<div class="platform-header">
    <div style="display: flex; justify-content: space-between; align-items: center;">
        <div>
            <h1 class="platform-title">
                <span>⚡ {index_label}</span>
                <span class="platform-badge">{index_ticker}</span>
            </h1>
            <p class="platform-subtitle">
                Institutional Systematic Equal-Weighted Index Engine | NSE-Listed Equities | Quarterly Reconstituted
            </p>
        </div>
        <div style="text-align: right;">
            <span style="font-size: 12px; color: #64748b; font-weight: 600;">BENCHMARK</span><br>
            <span style="font-size: 16px; color: #38bdf8; font-weight: 700;">{actual_bench} (Nifty 500)</span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Survivorship Bias Institutional Disclosure
st.markdown("""
<div class="survivorship-banner">
    <span style="font-size: 18px;">⚠️</span>
    <span>
        <strong>Survivorship Bias Disclosure:</strong>
        This backtest evaluates index construction rules against historical data of current Nifty 500 constituents.
        Securities delisted, acquired, or restructured prior to the current universe date are absent from earlier selection pools,
        creating an intrinsic survivorship bias. Results demonstrate theoretical factor efficacy and should be interpreted as an indicative upper-bound.
    </span>
</div>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------------------
# TOP KPI METRICS RIBBON
# ------------------------------------------------------------------------------
cagr_spread = (metrics["cagr_gross"] - metrics["cagr_benchmark"]) * 100.0
cagr_net_pct = metrics["cagr_net"] * 100.0
cagr_gross_pct = metrics["cagr_gross"] * 100.0
vol_gross_pct = metrics["volatility_gross"] * 100.0
bench_cagr_pct = metrics["cagr_benchmark"] * 100.0
mdd_pct = metrics["max_drawdown_gross"] * 100.0
alpha_pct = metrics["alpha"] * 100.0

st.markdown(f"""
<div class="kpi-container">
    <div class="kpi-card">
        <div class="kpi-label">Gross CAGR</div>
        <div class="kpi-value">{cagr_gross_pct:.2f}%</div>
        <div class="kpi-sub {'val-positive' if cagr_spread >= 0 else 'val-negative'}">
            {cagr_spread:+.2f}% vs Bench ({bench_cagr_pct:.2f}%)
        </div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Cost-Adjusted Net CAGR</div>
        <div class="kpi-value">{cagr_net_pct:.2f}%</div>
        <div class="kpi-sub val-neutral">
            Net of {tx_cost_bps} bps turnover costs
        </div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Annualized Volatility</div>
        <div class="kpi-value">{vol_gross_pct:.2f}%</div>
        <div class="kpi-sub val-neutral">
            Bench Vol: {metrics['volatility_benchmark']*100:.2f}%
        </div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Sharpe Ratio (Gross)</div>
        <div class="kpi-value">{metrics['sharpe_gross']:.2f}</div>
        <div class="kpi-sub {'val-positive' if metrics['sharpe_gross'] > metrics['sharpe_benchmark'] else 'val-negative'}">
            Net Sharpe: {metrics['sharpe_net']:.2f} (Bench {metrics['sharpe_benchmark']:.2f})
        </div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Sortino Ratio</div>
        <div class="kpi-value">{metrics['sortino_gross']:.2f}</div>
        <div class="kpi-sub val-neutral">
            Downside Dev Risk-Adj
        </div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Max Drawdown</div>
        <div class="kpi-value">{mdd_pct:.2f}%</div>
        <div class="kpi-sub val-neutral">
            Bench MDD: {metrics['max_drawdown_benchmark']*100:.2f}%
        </div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Jensen's Alpha</div>
        <div class="kpi-value {'val-positive' if alpha_pct >= 0 else 'val-negative'}">{alpha_pct:+.2f}%</div>
        <div class="kpi-sub val-neutral">
            Beta: {metrics['beta']:.2f} vs Nifty 500
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------------------
# TABS INTERFACE
# ------------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📈 Performance Attribution",
    "🛡️ Risk Tear-Sheet & Drawdowns",
    "📋 Constituents & Sector Allocation",
    "🔄 Reconstitution & Turnover Log",
    "🔬 Robustness & Sensitivity Matrix",
    "💾 Export & Methodology Specs"
])

# ------------------------------------------------------------------------------
# TAB 1: PERFORMANCE ATTRIBUTION
# ------------------------------------------------------------------------------
with tab1:
    st.subheader("Historical Cumulative Total Return vs Benchmark (Base = 1,000)")

    fig_perf = go.Figure()

    # Total Return Index (Gross)
    fig_perf.add_trace(go.Scatter(
        x=daily_df.index,
        y=daily_df["tri_index"],
        mode="lines",
        name=f"{index_ticker} Total Return (Gross)",
        line=dict(color="#10b981", width=2.5)
    ))

    # Cost-Adjusted Net Index
    fig_perf.add_trace(go.Scatter(
        x=daily_df.index,
        y=daily_df["net_index"],
        mode="lines",
        name=f"{index_ticker} Net (Cost-Adjusted)",
        line=dict(color="#06b6d4", width=2.0, dash="dot")
    ))

    # Price Return Index
    fig_perf.add_trace(go.Scatter(
        x=daily_df.index,
        y=daily_df["pri_index"],
        mode="lines",
        name=f"{index_ticker} Price Return (PRI)",
        line=dict(color="#f59e0b", width=1.5, dash="dash")
    ))

    # Benchmark
    fig_perf.add_trace(go.Scatter(
        x=daily_df.index,
        y=daily_df["benchmark_index"],
        mode="lines",
        name=f"Benchmark: {actual_bench} (Nifty 500)",
        line=dict(color="#94a3b8", width=1.8)
    ))

    fig_perf.update_layout(
        template="plotly_dark",
        plot_bgcolor="#0b0f19",
        paper_bgcolor="#0b0f19",
        hovermode="x unified",
        margin=dict(l=40, r=40, t=20, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        yaxis=dict(title="Index Value (Base 1,000)", showgrid=True, gridcolor="#1e293b", type="log"),
        xaxis=dict(showgrid=True, gridcolor="#1e293b")
    )
    st.plotly_chart(fig_perf, use_container_width=True)

    # Rolling 1-Year Returns Chart
    st.markdown("#### Rolling 1-Year (252-Trading-Day) Return Comparison")
    roll_strat = calculate_rolling_returns(daily_df["tri_index"], 252) * 100.0
    roll_bench = calculate_rolling_returns(daily_df["benchmark_index"], 252) * 100.0

    fig_roll = go.Figure()
    fig_roll.add_trace(go.Scatter(
        x=roll_strat.index,
        y=roll_strat,
        mode="lines",
        name=f"{index_ticker} 1Y Rolling Return",
        line=dict(color="#10b981", width=2.0)
    ))
    fig_roll.add_trace(go.Scatter(
        x=roll_bench.index,
        y=roll_bench,
        mode="lines",
        name="Nifty 500 1Y Rolling Return",
        line=dict(color="#64748b", width=1.5)
    ))
    fig_roll.add_hline(y=0.0, line_dash="dash", line_color="#475569")
    fig_roll.update_layout(
        template="plotly_dark",
        plot_bgcolor="#0b0f19",
        paper_bgcolor="#0b0f19",
        hovermode="x unified",
        margin=dict(l=40, r=40, t=20, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        yaxis=dict(title="Rolling 1Y Return (%)", showgrid=True, gridcolor="#1e293b"),
        xaxis=dict(showgrid=True, gridcolor="#1e293b")
    )
    st.plotly_chart(fig_roll, use_container_width=True)


# ------------------------------------------------------------------------------
# TAB 2: RISK TEAR-SHEET & DRAWDOWNS
# ------------------------------------------------------------------------------
with tab2:
    st.subheader("Underwater Peak-to-Trough Drawdown Analysis")

    dd_strat = calculate_drawdown_series(daily_df["tri_index"]) * 100.0
    dd_bench = calculate_drawdown_series(daily_df["benchmark_index"]) * 100.0

    fig_dd = go.Figure()
    fig_dd.add_trace(go.Scatter(
        x=dd_strat.index,
        y=dd_strat,
        mode="lines",
        name=f"{index_ticker} Drawdown",
        fill="tozeroy",
        fillcolor="rgba(16, 185, 129, 0.15)",
        line=dict(color="#10b981", width=1.8)
    ))
    fig_dd.add_trace(go.Scatter(
        x=dd_bench.index,
        y=dd_bench,
        mode="lines",
        name="Benchmark Drawdown",
        fill="tozeroy",
        fillcolor="rgba(148, 163, 184, 0.10)",
        line=dict(color="#94a3b8", width=1.5, dash="dash")
    ))
    fig_dd.update_layout(
        template="plotly_dark",
        plot_bgcolor="#0b0f19",
        paper_bgcolor="#0b0f19",
        hovermode="x unified",
        margin=dict(l=40, r=40, t=20, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        yaxis=dict(title="Percentage Drawdown (%)", showgrid=True, gridcolor="#1e293b", range=[min(dd_strat.min(), dd_bench.min()) * 1.1, 2.0]),
        xaxis=dict(showgrid=True, gridcolor="#1e293b")
    )
    st.plotly_chart(fig_dd, use_container_width=True)

    st.markdown("#### Comprehensive Quantitative Risk & Performance Metrics")
    metrics_tbl = format_metrics_table(metrics, strategy_label=f"{index_ticker} (Strategy)", benchmark_label=f"{actual_bench} (Nifty 500)")
    st.dataframe(metrics_tbl, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------------------
# TAB 3: CONSTITUENTS & SECTOR ALLOCATION
# ------------------------------------------------------------------------------
with tab3:
    col_c1, col_c2 = st.columns([3, 2])

    with col_c1:
        st.subheader(f"Latest Constituent Portfolio (N={len(latest_constituents)})")
        if not latest_constituents.empty:
            display_const = latest_constituents.copy()
            display_const["weight_pct"] = (display_const["weight"] * 100.0).round(2).astype(str) + "%"
            display_const["market_cap_inr_cr"] = display_const["market_cap_cr"].apply(lambda x: f"₹{x:,.0f} Cr")
            st.dataframe(
                display_const[["rank", "ticker", "name", "sector", "weight_pct", "composite_score", "market_cap_inr_cr"]],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "rank": st.column_config.NumberColumn("Rank", width="small"),
                    "ticker": st.column_config.TextColumn("Ticker", width="small"),
                    "name": st.column_config.TextColumn("Company Name", width="medium"),
                    "sector": st.column_config.TextColumn("Sector", width="medium"),
                    "weight_pct": st.column_config.TextColumn("Target Weight", width="small"),
                    "composite_score": st.column_config.ProgressColumn("Composite Score", min_value=0, max_value=100, format="%.1f"),
                    "market_cap_inr_cr": st.column_config.TextColumn("Market Cap", width="small")
                }
            )
        else:
            st.info("No constituent snapshots available.")

    with col_c2:
        st.subheader("Sector Exposure vs 25% Concentration Cap")
        if not latest_constituents.empty:
            sec_counts = latest_constituents["sector"].value_counts(normalize=True) * 100.0
            sec_df = pd.DataFrame({"Sector": sec_counts.index, "Weight_Pct": sec_counts.values})

            fig_sec = px.pie(
                sec_df,
                values="Weight_Pct",
                names="Sector",
                hole=0.55,
                color_discrete_sequence=px.colors.qualitative.Dark24
            )
            fig_sec.update_traces(textposition="inside", textinfo="percent+label")
            fig_sec.update_layout(
                template="plotly_dark",
                plot_bgcolor="#0b0f19",
                paper_bgcolor="#0b0f19",
                margin=dict(l=20, r=20, t=20, b=20),
                legend=dict(orientation="v", y=0.5)
            )
            st.plotly_chart(fig_sec, use_container_width=True)

            # Cap check table
            sec_df["Within 25% Cap?"] = sec_df["Weight_Pct"].apply(lambda x: "✅ Pass" if x <= (sector_cap_pct * 100.0 + 0.1) else "❌ Breached")
            sec_df["Weight_Pct"] = sec_df["Weight_Pct"].round(2).astype(str) + "%"
            st.dataframe(sec_df, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------------------
# TAB 4: RECONSTITUTION & TURNOVER LOG
# ------------------------------------------------------------------------------
with tab4:
    st.subheader("Quarterly Rebalance & Constituent Migration History")

    if not rebal_history.empty:
        col_t1, col_t2 = st.columns([3, 1])

        with col_t1:
            fig_to = go.Figure()
            fig_to.add_trace(go.Bar(
                x=rebal_history["rebalance_date"].astype(str),
                y=rebal_history["turnover_pct"],
                name="One-Way Turnover (%)",
                marker_color="#38bdf8"
            ))
            fig_to.update_layout(
                template="plotly_dark",
                plot_bgcolor="#0b0f19",
                paper_bgcolor="#0b0f19",
                margin=dict(l=40, r=40, t=20, b=40),
                yaxis=dict(title="Turnover (%)", showgrid=True, gridcolor="#1e293b"),
                xaxis=dict(title="Quarterly Rebalance Date", tickangle=-45, showgrid=True, gridcolor="#1e293b")
            )
            st.plotly_chart(fig_to, use_container_width=True)

        with col_t2:
            st.markdown(f"""
            <div class="kpi-card" style="margin-top: 15px;">
                <div class="kpi-label">Average Turnover per Rebalance</div>
                <div class="kpi-value">{metrics['avg_quarterly_turnover_pct']:.1f}%</div>
                <div class="kpi-sub val-neutral">
                    Annualized: {metrics['annual_turnover_pct']:.1f}%
                </div>
            </div>
            <div class="kpi-card" style="margin-top: 15px;">
                <div class="kpi-label">Total Rebalances</div>
                <div class="kpi-value">{len(rebal_history)}</div>
                <div class="kpi-sub val-neutral">
                    Quarterly Frequency
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("#### Complete Rebalance Audit Log")
        log_df = rebal_history.copy()
        log_df["turnover_pct"] = log_df["turnover_pct"].round(1).astype(str) + "%"
        log_df["transaction_cost_pct"] = log_df["transaction_cost_pct"].round(2).astype(str) + "%"
        log_df["top_sector_weight_pct"] = log_df["top_sector_weight_pct"].round(1).astype(str) + "%"
        st.dataframe(
            log_df[["rebalance_date", "n_constituents", "turnover_pct", "transaction_cost_pct", "additions_count", "deletions_count", "additions", "deletions", "top_sector", "top_sector_weight_pct"]],
            use_container_width=True,
            hide_index=True
        )


# ------------------------------------------------------------------------------
# TAB 5: ROBUSTNESS & SENSITIVITY MATRIX
# ------------------------------------------------------------------------------
with tab5:
    st.subheader("Parameter Grid Robustness & Sensitivity Testing")
    st.markdown("""
    Systematic quant strategies must remain robust to parameter perturbation. 
    Below is the performance matrix across:
    - **DMA Trend Windows**: 100-DMA vs 200-DMA
    - **Momentum Horizons**: 6-Month vs 12-Month Rate of Change
    - **Constituent Count (N)**: 20 vs 30 vs 50 securities
    """)

    if st.button("🚀 Run Parameter Grid Sensitivity Matrix"):
        with st.spinner("Computing sensitivity matrix across all parameter combinations..."):
            engine = BacktestEngine(
                config=config,
                stock_dfs=stock_dfs,
                benchmark_df=bench_df,
                benchmark_ticker=bench_ticker,
                universe_df=universe_df,
                fundamentals=fundamentals
            )
            sens_df = engine.run_sensitivity_analysis(
                index_type=index_type,
                dma_windows=[100, 200],
                roc_horizons_months=[6, 12],
                constituent_sizes=[20, 30, 50]
            )
            st.session_state["sens_df"] = sens_df

    if "sens_df" in st.session_state:
        st.dataframe(st.session_state["sens_df"], use_container_width=True, hide_index=True)
    else:
        st.info("Click the button above to execute the multi-factor sensitivity grid.")


# ------------------------------------------------------------------------------
# TAB 6: DATA EXPORT & METHODOLOGY SPECS
# ------------------------------------------------------------------------------
with tab6:
    st.subheader("Data Export & Audit Downloads")

    col_e1, col_e2, col_e3 = st.columns(3)

    with col_e1:
        csv_const = latest_constituents.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Download Latest Constituents (CSV)",
            data=csv_const,
            file_name=f"{index_ticker}_constituents_{pd.Timestamp.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col_e2:
        csv_daily = daily_df.reset_index().to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Download Daily Index History (CSV)",
            data=csv_daily,
            file_name=f"{index_ticker}_daily_series.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col_e3:
        # Excel Export
        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
            daily_df.reset_index().to_excel(writer, sheet_name="Daily_Index_Levels", index=False)
            latest_constituents.to_excel(writer, sheet_name="Latest_Constituents", index=False)
            rebal_history.to_excel(writer, sheet_name="Rebalance_History", index=False)
            metrics_tbl.to_excel(writer, sheet_name="Performance_Metrics", index=False)
        excel_data = excel_buffer.getvalue()

        st.download_button(
            label="📊 Download Complete Excel Model (.xlsx)",
            data=excel_data,
            file_name=f"{index_ticker}_quantitative_model.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    st.markdown("---")
    st.markdown("### 📚 Methodology & Factor Construction Specifications")
    st.markdown(r"""
    #### 1. Universal Eligibility Screen
    - **Market Capitalization**: Strictly between ₹10,000 Crore and ₹1,00,000 Crore at rebalance date $T-1$.
    - **Liquidity**: 3-month average daily turnover $\ge$ ₹5 Crore.
    - **Trading History**: $\ge$ 252 trading sessions.

    #### 2. NMAG30 Factor Model
    - **Hard Filters**: Close > 200-DMA, 50-DMA > 200-DMA (Golden Cross), ADX(14) > 20, Close within 15% of 52-week High, 1Y Beta vs Benchmark > 1.10.
    - **Composite Z-Score Weighting**:
      - 12-1 Month ROC (excluding recent month): **40%**
      - 6-Month Relative Strength vs Nifty 500: **25%**
      - 3-Year Earnings Growth: **15%**
      - ADX(14) Trend Strength: **10%**
      - ATR(14) / Price: **10%**

    #### 3. NMHI30 / NMLO30 Volatility Model
    - **High Mode Weights**: 252d Volatility 35%, ATR% 25%, Bollinger Band Width 15%, Beta 15%, Gap Frequency (>2.5%) 10%.
    - **Low Mode**: Reverse ranking plus filters (Close > 200-DMA, 2Y Max Drawdown > -35%, Downside deviation in lowest quartile).

    #### 4. Portfolio Construction & Reconstitution Rules
    - **Equal Weighting**: Target weight $w_i = 1/N$ ($3.33\%$ for $N=30$).
    - **Buffer Rule**: Existing constituents retained if their rank $\le 1.5 \times N$ (rank $\le 45$).
    - **Single Sector Concentration Cap**: Max 25% single sector weight. If breached, lowest-ranked constituent in that sector is dropped and replaced with the next highest-scoring candidate from a non-breaching sector.
    - **Transaction Costs**: 0.20% (20 bps) per one-way turnover deducted from net index levels at each rebalance.
    """)

