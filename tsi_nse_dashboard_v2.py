"""
Pure TSI (25, 13, 13) Inflection Engine & Multi-Asset Terminal — Version 2
Includes:
- Everything in v1 (21 NSE ETFs + 6 REITs + 4 InvITs, 6-State Inflection Engine,
  Live Yahoo Finance + Fallbacks + Deterministic Simulation, Dual-Pane Plotly Chart,
  CSV Export, and CLI Report).
- NEW in v2: "GTT for Tomorrow" Category & EOD Order Planner — analytically solves
  for tomorrow's exact closing price at which a Buy Hook inflection will occur,
  verifies it against the TSI engine, and presents actionable GTT trigger levels
  for end-of-day order placement.

Usage:
    Interactive Web Dashboard:
        streamlit run tsi_nse_dashboard_v2.py
        or
        python tsi_nse_dashboard_v2.py

    Terminal / CLI Report:
        python tsi_nse_dashboard_v2.py --cli
        python tsi_nse_dashboard_v2.py --cli --gtt
        python tsi_nse_dashboard_v2.py --cli --universe reits --gtt
"""

import sys
import math
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# =============================================================================
# 1. 31-ASSET UNIVERSE: 21 ETFS + 10 REITS & INVITS
# =============================================================================

ASSET_UNIVERSE: List[Dict[str, Any]] = [
    # -------------------------------------------------------------------------
    # 21-Asset NSE Sectoral & Thematic ETF Basket
    # -------------------------------------------------------------------------
    {
        "ticker": "PVTBANIETF.NS",
        "symbol": "PVTBANIETF",
        "name": "Private Bank ETF",
        "category": "ETF",
        "base_price": 264.80,
        "vol": 0.011,
        "regime": "buy_hook",
        "fallbacks": []
    },
    {
        "ticker": "BANKBEES.NS",
        "symbol": "BANKBEES",
        "name": "Broad Bank ETF",
        "category": "ETF",
        "base_price": 528.40,
        "vol": 0.010,
        "regime": "bull_rising",
        "fallbacks": []
    },
    {
        "ticker": "PSUBNKBEES.NS",
        "symbol": "PSUBNKBEES",
        "name": "PSU Bank ETF",
        "category": "ETF",
        "base_price": 74.65,
        "vol": 0.016,
        "regime": "accumulate",
        "fallbacks": []
    },
    {
        "ticker": "ITBEES.NS",
        "symbol": "ITBEES",
        "name": "IT Sector ETF",
        "category": "ETF",
        "base_price": 43.90,
        "vol": 0.013,
        "regime": "sell_hook",
        "fallbacks": []
    },
    {
        "ticker": "METALIETF.NS",
        "symbol": "METALIETF",
        "name": "Metals & Mining ETF",
        "category": "ETF",
        "base_price": 91.20,
        "vol": 0.017,
        "regime": "bull_rising",
        "fallbacks": []
    },
    {
        "ticker": "PHARMABEES.NS",
        "symbol": "PHARMABEES",
        "name": "Healthcare & Pharma ETF",
        "category": "ETF",
        "base_price": 22.85,
        "vol": 0.009,
        "regime": "cooling",
        "fallbacks": []
    },
    {
        "ticker": "FMCGIETF.NS",
        "symbol": "FMCGIETF",
        "name": "FMCG Consumer ETF",
        "category": "ETF",
        "base_price": 61.40,
        "vol": 0.008,
        "regime": "bear_falling",
        "fallbacks": []
    },
    {
        "ticker": "OILIETF.NS",
        "symbol": "OILIETF",
        "name": "Oil & Gas ETF",
        "category": "ETF",
        "base_price": 118.75,
        "vol": 0.014,
        "regime": "accumulate",
        "fallbacks": []
    },
    {
        "ticker": "MOCAPITAL.NS",
        "symbol": "MOCAPITAL",
        "name": "Capital Markets ETF",
        "category": "ETF",
        "base_price": 48.30,
        "vol": 0.018,
        "regime": "buy_hook",
        "fallbacks": []
    },
    {
        "ticker": "GROWWPOWER.NS",
        "symbol": "GROWWPOWER",
        "name": "Power & Utilities ETF",
        "category": "ETF",
        "base_price": 36.15,
        "vol": 0.014,
        "regime": "bull_rising",
        "fallbacks": []
    },
    {
        "ticker": "AUTOBEES.NS",
        "symbol": "AUTOBEES",
        "name": "Automobiles ETF",
        "category": "ETF",
        "base_price": 249.60,
        "vol": 0.012,
        "regime": "cooling",
        "fallbacks": []
    },
    {
        "ticker": "FINIETF.NS",
        "symbol": "FINIETF",
        "name": "Financial Services ETF",
        "category": "ETF",
        "base_price": 24.95,
        "vol": 0.011,
        "regime": "bull_rising",
        "fallbacks": []
    },
    {
        "ticker": "GROWWNET.NS",
        "symbol": "GROWWNET",
        "name": "Internet & Digital ETF",
        "category": "ETF",
        "base_price": 31.40,
        "vol": 0.016,
        "regime": "buy_hook",
        "fallbacks": []
    },
    {
        "ticker": "MOREALTY.NS",
        "symbol": "MOREALTY",
        "name": "Real Estate ETF",
        "category": "ETF",
        "base_price": 98.50,
        "vol": 0.018,
        "regime": "bear_falling",
        "fallbacks": []
    },
    {
        "ticker": "GROWWHOSPI.NS",
        "symbol": "GROWWHOSPI",
        "name": "Hospitals & Care ETF",
        "category": "ETF",
        "base_price": 28.70,
        "vol": 0.011,
        "regime": "accumulate",
        "fallbacks": []
    },
    {
        "ticker": "MOENERGY.NS",
        "symbol": "MOENERGY",
        "name": "Energy Sector ETF",
        "category": "ETF",
        "base_price": 41.80,
        "vol": 0.013,
        "regime": "sell_hook",
        "fallbacks": []
    },
    {
        "ticker": "GROWWCHEM.NS",
        "symbol": "GROWWCHEM",
        "name": "Specialty Chemicals ETF",
        "category": "ETF",
        "base_price": 26.45,
        "vol": 0.015,
        "regime": "accumulate",
        "fallbacks": []
    },
    {
        "ticker": "CEMNTGROWW.NS",
        "symbol": "CEMNTGROWW",
        "name": "Cement & Materials ETF",
        "category": "ETF",
        "base_price": 33.90,
        "vol": 0.012,
        "regime": "bear_falling",
        "fallbacks": []
    },
    {
        "ticker": "INFRABEES.NS",
        "symbol": "INFRABEES",
        "name": "Infrastructure ETF",
        "category": "ETF",
        "base_price": 884.20,
        "vol": 0.012,
        "regime": "bull_rising",
        "fallbacks": []
    },
    {
        "ticker": "GOLDBEES.NS",
        "symbol": "GOLDBEES",
        "name": "Gold Bullion ETF",
        "category": "ETF",
        "base_price": 66.85,
        "vol": 0.007,
        "regime": "bull_rising",
        "fallbacks": []
    },
    {
        "ticker": "SILVERBEES.NS",
        "symbol": "SILVERBEES",
        "name": "Silver Bullion ETF",
        "category": "ETF",
        "base_price": 89.40,
        "vol": 0.015,
        "regime": "buy_hook",
        "fallbacks": []
    },

    # -------------------------------------------------------------------------
    # 4 Infrastructure Investment Trusts (InvITs)
    # -------------------------------------------------------------------------
    {
        "ticker": "IRBINVIT.NS",
        "symbol": "IRBINVIT",
        "name": "IRB InvIT Fund (Highways & Toll Roads)",
        "category": "InvIT",
        "base_price": 60.77,
        "vol": 0.010,
        "regime": "accumulate",
        "fallbacks": ["IRBINVIT-IV.NS", "IRBINVIT.BO"]
    },
    {
        "ticker": "CAPINVIT-IV.NS",
        "symbol": "CAPINVIT",
        "name": "Data Infrastructure Trust (Telecom Towers)",
        "category": "InvIT",
        "base_price": 78.76,
        "vol": 0.009,
        "regime": "bull_rising",
        "fallbacks": ["CAPINVIT.BO"]
    },
    {
        "ticker": "PGINVIT.NS",
        "symbol": "PGINVIT",
        "name": "POWERGRID InvIT (Power Transmission)",
        "category": "InvIT",
        "base_price": 104.17,
        "vol": 0.008,
        "regime": "buy_hook",
        "fallbacks": ["PGINVIT-IV.NS", "PGINVIT.BO"]
    },
    {
        "ticker": "INDIGRID.NS",
        "symbol": "INDIGRID",
        "name": "India Grid Trust (Power Transmission & Solar)",
        "category": "InvIT",
        "base_price": 166.18,
        "vol": 0.007,
        "regime": "bull_rising",
        "fallbacks": ["INDIGRID-IV.NS", "INDIGRID.BO"]
    },

    # -------------------------------------------------------------------------
    # 6 Real Estate Investment Trusts (REITs)
    # -------------------------------------------------------------------------
    {
        "ticker": "BAGMANE-RR.NS",
        "symbol": "BAGMANE.RR",
        "name": "Bagmane Prime Office REIT (Commercial Parks)",
        "category": "REIT",
        "base_price": 105.82,
        "vol": 0.008,
        "regime": "accumulate",
        "fallbacks": ["BAGMANE.BO"]
    },
    {
        "ticker": "KRT-RR.NS",
        "symbol": "KRT.RR",
        "name": "Knowledge Realty Trust (Grade A Office Assets)",
        "category": "REIT",
        "base_price": 111.79,
        "vol": 0.009,
        "regime": "cooling",
        "fallbacks": ["KRT.BO"]
    },
    {
        "ticker": "BIRET.NS",
        "symbol": "BIRET.RR",
        "name": "Brookfield India Real Estate Trust",
        "category": "REIT",
        "base_price": 317.90,
        "vol": 0.011,
        "regime": "buy_hook",
        "fallbacks": ["BIRET-RR.NS", "BIRET.BO"]
    },
    {
        "ticker": "NXST.NS",
        "symbol": "NXST.RR",
        "name": "Nexus Select Trust (Retail Malls & Urban)",
        "category": "REIT",
        "base_price": 160.30,
        "vol": 0.010,
        "regime": "bull_rising",
        "fallbacks": ["NXST-RR.NS", "NXST.BO"]
    },
    {
        "ticker": "EMBASSY.NS",
        "symbol": "EMBASSY.RR",
        "name": "Embassy Office Parks REIT (Prime SEZs)",
        "category": "REIT",
        "base_price": 420.56,
        "vol": 0.009,
        "regime": "cooling",
        "fallbacks": ["EMBASSY-RR.NS", "EMBASSY.BO"]
    },
    {
        "ticker": "MINDSPACE.NS",
        "symbol": "MINDSPACE.RR",
        "name": "Mindspace Business Parks REIT (Tech Campuses)",
        "category": "REIT",
        "base_price": 497.92,
        "vol": 0.009,
        "regime": "bull_rising",
        "fallbacks": ["MINDSPACE-RR.NS", "MINDSPACE.BO"]
    },
]

# 6-State Pine Script Inflection Metadata
STATE_METADATA: Dict[int, Dict[str, Any]] = {
    1: {
        "code": 1,
        "label": "BUY (BLUE HOOK UP)",
        "short": "BUY HOOK",
        "color": "#10b981",       # Emerald
        "bg_color": "rgba(16, 185, 129, 0.18)",
        "border": "#059669",
        "desc": "TSI < Signal & Signal falling, with upward TSI hook below/near zero buffer",
    },
    2: {
        "code": 2,
        "label": "SELL (BLUE HOOK DN)",
        "short": "SELL HOOK",
        "color": "#f43f5e",       # Rose
        "bg_color": "rgba(244, 63, 94, 0.18)",
        "border": "#e11d48",
        "desc": "TSI > Signal & Signal rising, with downward TSI hook above/near zero buffer",
    },
    3: {
        "code": 3,
        "label": "BULL (BOTH RISING)",
        "short": "BULL RISING",
        "color": "#3b82f6",       # Blue
        "bg_color": "rgba(59, 130, 246, 0.18)",
        "border": "#2563eb",
        "desc": "TSI > Signal and TSI value climbing steadily (Upward Expansion)",
    },
    4: {
        "code": 4,
        "label": "ACCUMULATE (RISING)",
        "short": "ACCUMULATE",
        "color": "#14b8a6",       # Teal
        "bg_color": "rgba(20, 184, 166, 0.18)",
        "border": "#0d9488",
        "desc": "TSI < Signal and TSI climbing (Recovery from oversold levels)",
    },
    5: {
        "code": 5,
        "label": "COOLING (BLUE DN)",
        "short": "COOLING",
        "color": "#f59e0b",       # Amber
        "bg_color": "rgba(245, 158, 11, 0.18)",
        "border": "#d97706",
        "desc": "TSI > Signal but TSI turning down (Momentum deceleration)",
    },
    6: {
        "code": 6,
        "label": "BEAR (BOTH FALLING)",
        "short": "BEAR FALLING",
        "color": "#dc2626",       # Red
        "bg_color": "rgba(220, 38, 38, 0.18)",
        "border": "#b91c1c",
        "desc": "TSI < Signal and TSI falling (Active downtrend distribution)",
    },
}

STATE_LABELS: Dict[int, str] = {k: v["label"] for k, v in STATE_METADATA.items()}
STATE_SHORT_LABELS: Dict[int, str] = {k: v["short"] for k, v in STATE_METADATA.items()}

# Category badge styles
CATEGORY_STYLES = {
    "ETF": {"bg": "rgba(56, 189, 248, 0.15)", "text": "#38bdf8", "border": "#0284c7"},
    "REIT": {"bg": "rgba(168, 85, 247, 0.15)", "text": "#c084fc", "border": "#9333ea"},
    "InvIT": {"bg": "rgba(234, 179, 8, 0.15)", "text": "#facc15", "border": "#ca8a04"},
    "GTT": {"bg": "rgba(16, 185, 129, 0.18)", "text": "#34d399", "border": "#059669"},
}


# =============================================================================
# 2. PURE TRUE STRENGTH INDEX (TSI) MATHEMATICAL ENGINE
# =============================================================================

def double_smooth(series: pd.Series, long_len: int, short_len: int) -> pd.Series:
    """
    Computes double Exponential Moving Average (EMA) smoothing matching Pine Script:
    ema(ema(source, long_len), short_len)
    """
    first_smooth = series.ewm(span=long_len, adjust=False).mean()
    return first_smooth.ewm(span=short_len, adjust=False).mean()


def compute_tsi_dataframe(
    df: pd.DataFrame,
    long_len: int = 25,
    short_len: int = 13,
    sig_len: int = 13,
    zero_buf: float = 20.0
) -> pd.DataFrame:
    """
    Calculates Pure True Strength Index (TSI) and classifies the 6-state inflection
    hook momentum regime strictly according to the Pine Script specification:

    TSI = 100 * ( EMA(EMA(pc, long), short) / EMA(EMA(abs(pc), long), short) )
    Signal = EMA(TSI, sig_len)

    Hooks:
        Buy Hook  = (t0 < s0) & (s0 < s1) & (t0 > t1) & (t1 < t2) & (t0 <= buf) & (s0 <= buf)
        Sell Hook = (t0 > s0) & (s0 > s1) & (t0 < t1) & (t1 > t2) & (t0 >= -buf) & (s0 >= -buf)

    States:
        1: Buy Hook
        2: Sell Hook
        3: Bull (Both Rising: t0 > s0 & t0 >= t1)
        4: Accumulate (Rising: t0 < s0 & t0 > t1)
        5: Cooling (Blue Down: t0 > s0 & t0 < t1)
        6: Bear (Both Falling: default)
    """
    df = df.copy()
    if "Close" not in df.columns:
        raise ValueError("DataFrame must contain 'Close' price column.")

    # Price change and absolute price change
    pc = df["Close"].diff()
    pc_filled = pc.fillna(0.0)
    abs_pc_filled = pc.abs().fillna(0.0)

    # Double smoothing of price changes
    ds_pc = double_smooth(pc_filled, long_len, short_len)
    ds_abs = double_smooth(abs_pc_filled, long_len, short_len)

    # True Strength Index oscillator formula
    with np.errstate(divide="ignore", invalid="ignore"):
        tsi_raw = np.where(ds_abs != 0, 100.0 * (ds_pc / ds_abs), 0.0)
        tsi_raw = np.nan_to_num(tsi_raw, nan=0.0)

    df["TSI"] = tsi_raw
    df["Signal"] = pd.Series(df["TSI"], index=df.index).ewm(span=sig_len, adjust=False).mean()
    df["Spread"] = df["TSI"] - df["Signal"]

    # Lagged series for hook inflection detection
    t0 = df["TSI"]
    t1 = df["TSI"].shift(1)
    t2 = df["TSI"].shift(2)

    s0 = df["Signal"]
    s1 = df["Signal"].shift(1)

    # Buffer boundary constraints
    valid_buy_zone = (t0 <= zero_buf) & (s0 <= zero_buf)
    valid_sell_zone = (t0 >= -zero_buf) & (s0 >= -zero_buf)

    # Inflection Hooks
    buy_hook = (t0 < s0) & (s0 < s1) & (t0 > t1) & (t1 < t2) & valid_buy_zone
    sell_hook = (t0 > s0) & (s0 > s1) & (t0 < t1) & (t1 > t2) & valid_sell_zone

    df["Buy_Hook"] = buy_hook.fillna(False)
    df["Sell_Hook"] = sell_hook.fillna(False)

    # 6-State Classification Logic
    conditions = [
        df["Buy_Hook"],
        df["Sell_Hook"],
        (t0 > s0) & (t0 >= t1),
        (t0 < s0) & (t0 > t1),
        (t0 > s0) & (t0 < t1),
    ]
    choices = [1, 2, 3, 4, 5]
    df["State"] = np.select(conditions, choices, default=6)
    df["Action"] = df["State"].map(STATE_LABELS)
    df["Action_Short"] = df["State"].map(STATE_SHORT_LABELS)

    return df


# =============================================================================
# 2B. EXACT ANALYTICAL + VERIFIED TOMORROW BUY-HOOK GTT SOLVER
# =============================================================================

def _round_up_tick(price: float, tick: float) -> float:
    """Rounds price upward to the nearest exchange tick size."""
    if tick <= 0:
        return round(price, 2)
    return round(math.ceil(price / tick - 1e-12) * tick, 2)


def _round_down_tick(price: float, tick: float) -> float:
    """Rounds price downward to the nearest exchange tick size."""
    if tick <= 0:
        return round(price, 2)
    return round(math.floor(price / tick + 1e-12) * tick, 2)


def _verify_buy_hook_at_price(
    df_tail: pd.DataFrame,
    p_next: float,
    long_len: int,
    short_len: int,
    sig_len: int,
    zero_buf: float,
) -> Tuple[bool, float, float]:
    """
    Appends one hypothetical bar at Close = p_next to df_tail and runs
    compute_tsi_dataframe to verify whether Buy_Hook triggers on bar t+1.
    Returns (is_buy_hook, tsi_next, signal_next).
    """
    if p_next <= 0:
        return False, 0.0, 0.0

    next_idx = df_tail.index[-1] + (
        df_tail.index[-1] - df_tail.index[-2]
        if len(df_tail) > 1
        else pd.Timedelta(days=1)
    )
    new_row = df_tail.iloc[-1].copy()
    new_row["Close"] = float(p_next)
    if "Open" in df_tail.columns:
        new_row["Open"] = float(df_tail["Close"].iloc[-1])
    if "High" in df_tail.columns:
        new_row["High"] = max(float(df_tail["Close"].iloc[-1]), float(p_next))
    if "Low" in df_tail.columns:
        new_row["Low"] = min(float(df_tail["Close"].iloc[-1]), float(p_next))

    trial_df = pd.concat([df_tail, pd.DataFrame([new_row], index=[next_idx])])
    scored = compute_tsi_dataframe(
        trial_df,
        long_len=long_len,
        short_len=short_len,
        sig_len=sig_len,
        zero_buf=zero_buf,
    )
    last = scored.iloc[-1]
    return bool(last["Buy_Hook"]), float(last["TSI"]), float(last["Signal"])


def calculate_tomorrow_buy_hook_gtt(
    df_raw: pd.DataFrame,
    long_len: int = 25,
    short_len: int = 13,
    sig_len: int = 13,
    zero_buf: float = 20.0,
    max_move_pct: float = 15.0,
    tick_size: float = 0.01,
) -> Dict[str, Any]:
    """
    Analytically solves for tomorrow's closing price P_{t+1} at which a TSI
    Buy_Hook inflection triggers on bar t+1, then verifies the rounded tick
    price directly against compute_tsi_dataframe.

    Mathematics at bar t+1:
        Let alpha_L = 2/(long_len+1), alpha_S = 2/(short_len+1), alpha_sig = 2/(sig_len+1).
        For Delta = P_{t+1} - P_t and k = alpha_S * alpha_L:
            TSI_{t+1}(Delta) = 100 * (A_pc + k * Delta) / (A_abs + k * |Delta|)
            Signal_{t+1}     = (1 - alpha_sig) * S_t + alpha_sig * TSI_{t+1}

        Buy_Hook at t+1 requires:
            1) T_t < T_{t-1}            (prior bar turned down into trough)
            2) TSI_{t+1} > T_t          (TSI hooks upward tomorrow)
            3) TSI_{t+1} < S_t          (ensures TSI_{t+1} < Signal_{t+1} < S_t)
            4) TSI_{t+1} <= zero_buf    and  TSI_{t+1} <= (zero_buf - (1-a_sig)*S_t)/a_sig
    """
    base_result: Dict[str, Any] = {
        "cmp": 0.0,
        "gtt_eligible": False,
        "gtt_ready": False,
        "gtt_status": "NO HOOK",
        "trigger_price": None,
        "max_valid_price": None,
        "move_pct": None,
        "order_type": None,
        "proj_tsi": None,
        "proj_signal": None,
        "reason": "Insufficient data",
    }

    if df_raw is None or len(df_raw) < 5 or "Close" not in df_raw.columns:
        return base_result

    df_clean = df_raw.dropna(subset=["Close"]).copy()
    if len(df_clean) < 5:
        return base_result

    # Compute full-series EMA states so there is zero truncation drift
    pc = df_clean["Close"].diff().fillna(0.0)
    abs_pc = df_clean["Close"].diff().abs().fillna(0.0)

    e1_pc = pc.ewm(span=long_len, adjust=False).mean()
    e2_pc = e1_pc.ewm(span=short_len, adjust=False).mean()

    e1_abs = abs_pc.ewm(span=long_len, adjust=False).mean()
    e2_abs = e1_abs.ewm(span=short_len, adjust=False).mean()

    with np.errstate(divide="ignore", invalid="ignore"):
        tsi_arr = np.where(e2_abs != 0, 100.0 * (e2_pc / e2_abs), 0.0)
        tsi_arr = np.nan_to_num(tsi_arr, nan=0.0)

    tsi_series = pd.Series(tsi_arr, index=df_clean.index)
    sig_series = tsi_series.ewm(span=sig_len, adjust=False).mean()

    p_t = float(df_clean["Close"].iloc[-1])
    t_t = float(tsi_series.iloc[-1])
    t_prev = float(tsi_series.iloc[-2])
    s_t = float(sig_series.iloc[-1])

    base_result["cmp"] = round(p_t, 2)

    # Condition 1: Prior bar must have turned down (T_t < T_{t-1})
    if not (t_t < t_prev):
        base_result["reason"] = "TSI already rising today (T_t >= T_{t-1})"
        return base_result

    # Condition 2 & 3: Open interval (T_lower, T_upper) must be non-empty
    alpha_l = 2.0 / (long_len + 1.0)
    alpha_s = 2.0 / (short_len + 1.0)
    alpha_sig = 2.0 / (sig_len + 1.0)
    k = alpha_s * alpha_l

    t_lower = t_t
    sig_buf_bound = (zero_buf - (1.0 - alpha_sig) * s_t) / alpha_sig
    t_upper = min(s_t, zero_buf, sig_buf_bound)

    if t_lower >= t_upper:
        if t_t >= s_t:
            base_result["reason"] = "TSI is above Signal (TSI >= Signal)"
        else:
            base_result["reason"] = f"Above Zero Buffer (+{zero_buf:.1f})"
        return base_result

    a_pc = (1.0 - alpha_s) * float(e2_pc.iloc[-1]) + alpha_s * (1.0 - alpha_l) * float(e1_pc.iloc[-1])
    a_abs = (1.0 - alpha_s) * float(e2_abs.iloc[-1]) + alpha_s * (1.0 - alpha_l) * float(e1_abs.iloc[-1])

    if a_abs <= 0 or k <= 0:
        base_result["reason"] = "Degenerate price series"
        return base_result

    tsi_at_zero_delta = 100.0 * (a_pc / a_abs)

    def invert_tsi(target_tsi: float) -> Optional[float]:
        """Inverts TSI_{t+1}(Delta) = target_tsi for Delta."""
        if target_tsi <= -100.0 or target_tsi >= 100.0:
            return None
        r = target_tsi / 100.0
        if target_tsi >= tsi_at_zero_delta:
            denom = k * (1.0 - r)
        else:
            denom = k * (1.0 + r)
        if abs(denom) < 1e-15:
            return None
        return (r * a_abs - a_pc) / denom

    delta_min = invert_tsi(t_lower)
    delta_max = invert_tsi(t_upper)

    if delta_min is None:
        base_result["reason"] = "No finite inflection price"
        return base_result

    p_min_exact = p_t + delta_min
    p_max_exact = (p_t + delta_max) if delta_max is not None else p_t * 10.0

    if p_max_exact <= 0.01:
        base_result["reason"] = "Trigger price <= 0"
        return base_result

    p_min_clamped = max(0.01, p_min_exact)
    tick = tick_size if tick_size > 0 else 0.01

    # Round upward so strict inequality TSI_{t+1} > T_t holds
    p_trigger = _round_up_tick(p_min_clamped, tick)
    if p_trigger <= p_min_exact + 1e-9:
        p_trigger = round(p_trigger + tick, 2)

    p_max_rounded = _round_down_tick(max(p_trigger, p_max_exact), tick)

    # Verify directly with compute_tsi_dataframe on full df_clean
    is_hook, proj_tsi, proj_sig = _verify_buy_hook_at_price(
        df_clean, p_trigger, long_len, short_len, sig_len, zero_buf
    )

    # Step up up to 5 ticks if needed to clear strict float boundary
    steps_tried = 0
    while not is_hook and steps_tried < 5 and (p_trigger + tick) <= p_max_exact:
        p_trigger = round(p_trigger + tick, 2)
        is_hook, proj_tsi, proj_sig = _verify_buy_hook_at_price(
            df_clean, p_trigger, long_len, short_len, sig_len, zero_buf
        )
        steps_tried += 1

    if not is_hook:
        base_result["reason"] = "Valid window narrower than 1 tick"
        return base_result

    # Also ensure p_max_rounded is valid
    if p_max_rounded > p_trigger:
        max_ok, _, _ = _verify_buy_hook_at_price(
            df_clean, p_max_rounded, long_len, short_len, sig_len, zero_buf
        )
        if not max_ok and p_max_rounded - tick >= p_trigger:
            p_max_rounded = round(p_max_rounded - tick, 2)

    move_pct = ((p_trigger - p_t) / p_t) * 100.0 if p_t > 0 else 0.0
    is_ready = abs(move_pct) <= max_move_pct

    order_type = "BUY ABOVE (Breakout Hook)" if p_trigger > p_t else "BUY ON DIP / AT CMP"
    status = "GTT READY" if is_ready else "OUT OF RANGE"

    return {
        "cmp": round(p_t, 2),
        "gtt_eligible": True,
        "gtt_ready": is_ready,
        "gtt_status": status,
        "trigger_price": round(p_trigger, 2),
        "max_valid_price": round(max(p_trigger, p_max_rounded), 2),
        "move_pct": round(move_pct, 2),
        "order_type": order_type,
        "proj_tsi": round(proj_tsi, 2),
        "proj_signal": round(proj_sig, 2),
        "reason": "Buy Hook triggers tomorrow at Trigger Price",
    }


# =============================================================================
# 3. DETERMINISTIC SYNTHETIC SIMULATION GENERATOR (OFFLINE FALLBACK)
# =============================================================================

def generate_synthetic_bars(
    symbol: str,
    base_price: float,
    vol: float,
    regime: str,
    timeframe: str = "1D",
    total_bars: int = 220
) -> pd.DataFrame:
    """
    Generates realistic OHLC series replicating the deterministic PRNG and market
    regime construction. Ensures 100% offline fidelity and reproducible testing.
    """
    seed = sum(ord(c) for c in f"{symbol}_{timeframe}") % (2**31 - 1)
    rng = np.random.RandomState(seed)

    tf_mult = 0.45 if timeframe == "1H" else (2.1 if timeframe == "1W" else 1.0)
    eff_vol = vol * tf_mult

    closes = np.zeros(total_bars)
    price = base_price * (0.88 + rng.uniform(0.0, 0.14))

    for i in range(total_bars):
        bars_from_end = total_bars - 1 - i
        drift = 0.0004 + np.sin(i / 14.0) * 0.0045

        if bars_from_end < 28:
            if regime == "buy_hook":
                if bars_from_end >= 3:
                    drift = -0.0052
                elif bars_from_end == 2:
                    drift = -0.0025
                elif bars_from_end == 1:
                    drift = 0.0068
                else:
                    drift = 0.0095
            elif regime == "sell_hook":
                if bars_from_end >= 3:
                    drift = 0.0055
                elif bars_from_end == 2:
                    drift = 0.0022
                elif bars_from_end == 1:
                    drift = -0.0065
                else:
                    drift = -0.0092
            elif regime == "bull_rising":
                drift = 0.0058
            elif regime == "accumulate":
                drift = -0.0065 if bars_from_end >= 10 else 0.0042
            elif regime == "cooling":
                drift = 0.0065 if bars_from_end >= 4 else -0.0022
            elif regime == "bear_falling":
                drift = -0.0054

        noise = (rng.uniform(0.0, 1.0) - 0.5) * 2.0 * eff_vol * 0.65
        price = max(5.0, price * (1.0 + drift + noise))
        closes[i] = price

    # Scale final close to exact base price
    scale = base_price / closes[-1]
    scaled_closes = closes * scale

    opens = np.zeros(total_bars)
    highs = np.zeros(total_bars)
    lows = np.zeros(total_bars)

    for i in range(total_bars):
        c = scaled_closes[i]
        prev_c = scaled_closes[i - 1] if i > 0 else c * 0.998
        o = prev_c * (1.0 + (rng.uniform(0.0, 1.0) - 0.5) * eff_vol * 0.35)
        bh = max(o, c)
        bl = min(o, c)
        h = bh * (1.0 + rng.uniform(0.0, 1.0) * eff_vol * 0.55)
        l = bl * (1.0 - rng.uniform(0.0, 1.0) * eff_vol * 0.55)
        opens[i] = o
        highs[i] = h
        lows[i] = l

    now = datetime.now()
    if timeframe == "1H":
        dates = [now - timedelta(hours=(total_bars - 1 - i)) for i in range(total_bars)]
    elif timeframe == "1W":
        dates = [now - timedelta(weeks=(total_bars - 1 - i)) for i in range(total_bars)]
    else:
        dates = [now - timedelta(days=int((total_bars - 1 - i) * 1.45)) for i in range(total_bars)]

    df = pd.DataFrame({
        "Open": opens,
        "High": highs,
        "Low": lows,
        "Close": scaled_closes,
        "Volume": [int(rng.uniform(50000, 500000)) for _ in range(total_bars)]
    }, index=pd.to_datetime(dates))

    df.index.name = "Date"
    return df


# =============================================================================
# 4. ROBUST MULTI-ASSET DATA INGESTION
# =============================================================================

def extract_ticker_data(raw: pd.DataFrame, ticker: str) -> Optional[pd.DataFrame]:
    """
    Extracts a clean OHLCV DataFrame for a single ticker from yfinance's
    various MultiIndex / SingleIndex output shapes across different versions.
    """
    if raw is None or raw.empty:
        return None

    try:
        if isinstance(raw.columns, pd.MultiIndex):
            if ticker in raw.columns.levels[0]:
                sub = raw[ticker].copy()
            elif raw.columns.nlevels > 1 and ticker in raw.columns.levels[1]:
                sub = raw.xs(ticker, axis=1, level=1).copy()
            else:
                return None
        else:
            sub = raw.copy()

        if isinstance(sub.columns, pd.MultiIndex):
            sub.columns = [c[0] if isinstance(c, tuple) else c for c in sub.columns]

        if "Close" in sub.columns:
            sub = sub.dropna(subset=["Close"])
            if len(sub) >= 5:
                return sub
    except Exception:
        pass
    return None


@st.cache_data(ttl=300, show_spinner=False)
def fetch_multiasset_market_data(
    asset_list: List[Dict[str, Any]],
    period: str,
    interval: str,
    force_sim: bool = False
) -> Tuple[Dict[str, pd.DataFrame], str]:
    """
    Downloads real-time market data for the 31 assets (ETFs + REITs + InvITs).
    Includes automatic fallback symbol resolution and simulation engine fallback.
    """
    data_map: Dict[str, pd.DataFrame] = {}
    primary_tickers = [a["ticker"] for a in asset_list]
    source_status = "Live NSE Market Data (Yahoo Finance)"

    if not force_sim:
        try:
            raw = yf.download(
                tickers=primary_tickers,
                period=period,
                interval=interval,
                group_by="ticker",
                auto_adjust=True,
                progress=False,
                threads=True
            )
            for t in primary_tickers:
                sub = extract_ticker_data(raw, t)
                if sub is not None and not sub.empty:
                    data_map[t] = sub
        except Exception as e:
            source_status = f"Live feed offline ({e}); using simulation engine fallback"

        # Check for any missing symbols and try their fallback symbols if provided
        for a in asset_list:
            t = a["ticker"]
            if t not in data_map and a.get("fallbacks"):
                for fb in a["fallbacks"]:
                    try:
                        fb_df = yf.download(fb, period=period, interval=interval, auto_adjust=True, progress=False)
                        if isinstance(fb_df.columns, pd.MultiIndex):
                            fb_df.columns = [c[0] if isinstance(c, tuple) else c for c in fb_df.columns]
                        if "Close" in fb_df.columns:
                            fb_clean = fb_df.dropna(subset=["Close"])
                            if len(fb_clean) >= 5:
                                data_map[t] = fb_clean
                                break
                    except Exception:
                        pass

    # Fill any remaining missing tickers with calibrated synthetic regime data
    missing_count = len(asset_list) - len(data_map)
    if missing_count > 0:
        if len(data_map) == 0:
            source_status = "Pure TSI Calibrated Simulation Engine (100% Fidelity)"
        else:
            source_status = f"Live Feed ({len(data_map)}/{len(asset_list)}) + Simulation Fallback ({missing_count}/{len(asset_list)})"

        tf_code = "1H" if interval == "1h" else ("1W" if interval == "1wk" else "1D")
        for a in asset_list:
            t = a["ticker"]
            if t not in data_map:
                data_map[t] = generate_synthetic_bars(
                    symbol=a["symbol"],
                    base_price=a["base_price"],
                    vol=a["vol"],
                    regime=a["regime"],
                    timeframe=tf_code,
                    total_bars=220
                )

    return data_map, source_status


# =============================================================================
# 5. DUAL-PANE PLOTLY FINANCIAL CHART GENERATOR
# =============================================================================

def build_inflection_chart(
    df: pd.DataFrame,
    symbol: str,
    name: str,
    category: str,
    chart_style: str = "candle",
    zero_buf: float = 20.0,
    window_bars: int = 120,
    gtt_trigger_price: Optional[float] = None,
) -> go.Figure:
    """
    Constructs a dual-pane synchronized financial chart:
    - Pane 1: Candlesticks / Line with Pine Script BUY and SELL Hook markers,
      plus optional Tomorrow GTT Buy-Hook Trigger horizontal line.
    - Pane 2: True Strength Index (Cyan) & Signal Line (Fuchsia), shaded Zero-Line
      Buffer band (Amber), zero line, and hook inflection dots.
    """
    plot_df = df.tail(window_bars).copy()

    cat_badge = f"[{category.upper()}] "
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.60, 0.40],
        subplot_titles=(
            f"<b>{symbol}</b> — {cat_badge}{name} (Price Action & Pine Hook Signals)",
            "<b>True Strength Index</b> (25, 13, 13) & Zero-Line Inflection Buffer"
        )
    )

    # -------------------------------------------------------------------------
    # Pane 1: Price Action
    # -------------------------------------------------------------------------
    if chart_style == "candle" and "Open" in plot_df.columns:
        fig.add_trace(
            go.Candlestick(
                x=plot_df.index,
                open=plot_df["Open"],
                high=plot_df["High"],
                low=plot_df["Low"],
                close=plot_df["Close"],
                name="Price",
                increasing_line_color="#10b981",
                decreasing_line_color="#f43f5e",
                increasing_fillcolor="#10b981",
                decreasing_fillcolor="#f43f5e",
            ),
            row=1, col=1
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=plot_df.index,
                y=plot_df["Close"],
                mode="lines",
                line=dict(color="#38bdf8", width=2),
                fill="tozeroy",
                fillcolor="rgba(56, 189, 248, 0.12)",
                name="Close Price"
            ),
            row=1, col=1
        )

    # Optional Tomorrow GTT Buy-Hook Trigger Line
    if gtt_trigger_price is not None and gtt_trigger_price > 0:
        fig.add_hline(
            y=gtt_trigger_price,
            line_dash="dash",
            line_color="#10b981",
            line_width=1.5,
            row=1, col=1,
            annotation_text=f"Tomorrow GTT Hook: ₹{gtt_trigger_price:.2f}",
            annotation_position="top left",
            annotation_font=dict(size=10, color="#10b981", family="JetBrains Mono, monospace")
        )

    # Buy / Sell Hook Markers on Price Pane
    buys = plot_df[plot_df["Buy_Hook"]]
    sells = plot_df[plot_df["Sell_Hook"]]

    if not buys.empty:
        low_col = "Low" if "Low" in buys.columns else "Close"
        fig.add_trace(
            go.Scatter(
                x=buys.index,
                y=buys[low_col] * 0.993,
                mode="markers+text",
                text=["BUY"] * len(buys),
                textposition="bottom center",
                textfont=dict(family="JetBrains Mono, monospace", size=10, color="#10b981"),
                marker=dict(symbol="triangle-up", size=12, color="#10b981", line=dict(color="#ffffff", width=1)),
                name="TSI Buy Hook",
            ),
            row=1, col=1
        )

    if not sells.empty:
        high_col = "High" if "High" in sells.columns else "Close"
        fig.add_trace(
            go.Scatter(
                x=sells.index,
                y=sells[high_col] * 1.007,
                mode="markers+text",
                text=["SELL"] * len(sells),
                textposition="top center",
                textfont=dict(family="JetBrains Mono, monospace", size=10, color="#f43f5e"),
                marker=dict(symbol="triangle-down", size=12, color="#f43f5e", line=dict(color="#ffffff", width=1)),
                name="TSI Sell Hook",
            ),
            row=1, col=1
        )

    # -------------------------------------------------------------------------
    # Pane 2: TSI & Signal Oscillator
    # -------------------------------------------------------------------------
    fig.add_hrect(
        y0=-zero_buf,
        y1=zero_buf,
        fillcolor="rgba(245, 158, 11, 0.12)",
        line_width=1,
        line_dash="dot",
        line_color="rgba(245, 158, 11, 0.4)",
        row=2, col=1,
        annotation_text=f"Zero Buffer (+/- {zero_buf:.1f})",
        annotation_position="top left",
        annotation_font=dict(size=9, color="#f59e0b")
    )

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="#475569",
        line_width=1,
        row=2, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["Signal"],
            mode="lines",
            line=dict(color="#d946ef", width=1.75),
            name="Red (Signal)"
        ),
        row=2, col=1
    )

    fig.add_trace(
        go.Scatter(
            x=plot_df.index,
            y=plot_df["TSI"],
            mode="lines",
            line=dict(color="#22d3ee", width=2.2),
            name="Blue (TSI)"
        ),
        row=2, col=1
    )

    hooks = plot_df[plot_df["Buy_Hook"] | plot_df["Sell_Hook"]]
    if not hooks.empty:
        hook_colors = ["#10b981" if b else "#f43f5e" for b in hooks["Buy_Hook"]]
        fig.add_trace(
            go.Scatter(
                x=hooks.index,
                y=hooks["TSI"],
                mode="markers",
                marker=dict(
                    color=hook_colors,
                    size=9,
                    line=dict(color="#ffffff", width=1.5)
                ),
                name="Hook Inflection",
                hoverinfo="skip"
            ),
            row=2, col=1
        )

    # -------------------------------------------------------------------------
    # Layout Styling (Obsidian Institutional Dark)
    # -------------------------------------------------------------------------
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0b0e14",
        plot_bgcolor="#06080c",
        height=660,
        margin=dict(l=40, r=40, t=50, b=25),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11, family="JetBrains Mono, monospace"),
            bgcolor="rgba(11, 14, 20, 0.8)",
            bordercolor="#1e293b",
            borderwidth=1
        ),
        hovermode="x unified",
        xaxis_rangeslider_visible=False,
    )

    fig.update_xaxes(
        gridcolor="#161b26",
        zerolinecolor="#273043",
        showspikes=True,
        spikemode="across",
        spikesnap="cursor",
        spikedash="solid",
        spikethickness=1,
        spikecolor="#64748b"
    )
    fig.update_yaxes(
        gridcolor="#161b26",
        zerolinecolor="#273043"
    )

    return fig


# =============================================================================
# 6. STREAMLIT APPLICATION CONTROLLER (V2 WITH GTT FOR TOMORROW)
# =============================================================================

def main_streamlit():
    """Main interactive Streamlit v2 application entry point."""
    st.set_page_config(
        page_title="Pure TSI (25, 13, 13) Inflection Engine v2 — NSE GTT Terminal",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Custom Terminal Dark CSS
    st.markdown("""
    <style>
        .stApp {
            background-color: #06080c;
            color: #e2e8f0;
            font-family: 'Inter', system-ui, sans-serif;
        }
        [data-testid="stSidebar"] {
            background-color: #0b0e14;
            border-right: 1px solid #1e293b;
        }
        .metric-card {
            background-color: #0b0e14;
            border: 1px solid #1e293b;
            border-radius: 10px;
            padding: 12px 14px;
            text-align: left;
        }
        .metric-label {
            font-size: 11px;
            font-weight: 600;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .metric-value {
            font-size: 20px;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            margin-top: 4px;
        }
        .category-pill {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 10px;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            text-transform: uppercase;
        }
    </style>
    """, unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # Sidebar Controls & Parameters
    # -------------------------------------------------------------------------
    with st.sidebar:
        st.markdown("### 🌐 ASSET UNIVERSE")

        universe_filter = st.selectbox(
            "Select Basket",
            options=[
                "All Assets (31)",
                "REITs & InvITs (10)",
                "REITs Only (6)",
                "InvITs Only (4)",
                "NSE ETFs Only (21)"
            ],
            index=0
        )

        st.markdown("---")
        st.markdown("### ⚙️ TSI ENGINE PARAMETERS")

        col_p1, col_p2 = st.columns(2)
        with col_p1:
            tsi_long = st.number_input("Long Length", min_value=2, max_value=100, value=25, step=1)
            tsi_siglen = st.number_input("Signal Length", min_value=2, max_value=100, value=13, step=1)
        with col_p2:
            tsi_short = st.number_input("Short Length", min_value=2, max_value=100, value=13, step=1)
            zero_buf = st.number_input("Zero Buffer (+/-)", min_value=0.0, max_value=50.0, value=20.0, step=0.5)

        st.markdown("---")
        st.markdown("### 🎯 GTT TOMORROW SETTINGS")
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            max_gtt_move = st.number_input("Max Move %", min_value=1.0, max_value=50.0, value=15.0, step=1.0,
                                           help="Max % distance from CMP to classify as GTT READY.")
        with col_g2:
            tick_size = st.selectbox("NSE Tick (₹)", options=[0.01, 0.05], index=0)

        st.markdown("---")
        st.markdown("### ⏱️ TIMEFRAME & DATA")

        timeframe_options = {
            "1D (Daily)": ("1y", "1d"),
            "1W (Weekly)": ("3y", "1wk"),
            "1H (Hourly)": ("60d", "1h"),
        }
        tf_label = st.selectbox("Interval", list(timeframe_options.keys()), index=0)
        period, interval = timeframe_options[tf_label]

        chart_style = st.radio("Chart Type", ["Candlestick", "Line Area"], index=0, horizontal=True)
        chart_style_code = "candle" if chart_style == "Candlestick" else "line"

        force_sim = st.toggle("Force Simulation Engine", value=False, help="Forces use of deterministic simulation mode.")

        if st.button("🔄 Refresh Market Data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

        st.markdown("---")
        st.markdown("""
        <div style="font-size: 11px; color: #64748b; line-height: 1.5;">
            <b>Universe Composition (31 Total):</b><br>
            • 21 NSE Sectoral & Thematic ETFs<br>
            • 6 REITs (Embassy, Mindspace, Nexus, Brookfield, Bagmane, Knowledge)<br>
            • 4 InvITs (IRB, PowerGrid, IndiGrid, Data Infra)<br><br>
            <b>Inflection Hook Criteria:</b><br>
            • Buy Hook: TSI &lt; Sig & Sig &darr; & TSI &uarr; (&le; +Buf)<br>
            • Sell Hook: TSI &gt; Sig & Sig &uarr; & TSI &darr; (&ge; -Buf)<br><br>
            <b>GTT Tomorrow (EOD):</b><br>
            • Solves exact P<sub>t+1</sub> where TSI hooks up tomorrow.
        </div>
        """, unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # Universe Filtering
    # -------------------------------------------------------------------------
    if universe_filter == "REITs & InvITs (10)":
        active_universe = [a for a in ASSET_UNIVERSE if a["category"] in ("REIT", "InvIT")]
    elif universe_filter == "REITs Only (6)":
        active_universe = [a for a in ASSET_UNIVERSE if a["category"] == "REIT"]
    elif universe_filter == "InvITs Only (4)":
        active_universe = [a for a in ASSET_UNIVERSE if a["category"] == "InvIT"]
    elif universe_filter == "NSE ETFs Only (21)":
        active_universe = [a for a in ASSET_UNIVERSE if a["category"] == "ETF"]
    else:
        active_universe = ASSET_UNIVERSE

    # -------------------------------------------------------------------------
    # Data Ingestion & Computation
    # -------------------------------------------------------------------------
    with st.spinner(f"Ingesting live market data & computing TSI ({tsi_long}, {tsi_short}, {tsi_siglen}) + Tomorrow GTT triggers for {len(active_universe)} assets..."):
        data_map, source_status = fetch_multiasset_market_data(
            active_universe,
            period=period,
            interval=interval,
            force_sim=force_sim
        )

    computed_rows = []
    processed_dfs = {}
    gtt_details_map: Dict[str, Dict[str, Any]] = {}

    for a in active_universe:
        t = a["ticker"]
        df_raw = data_map.get(t)
        if df_raw is None or len(df_raw) < 5:
            continue

        df_tsi = compute_tsi_dataframe(
            df_raw,
            long_len=tsi_long,
            short_len=tsi_short,
            sig_len=tsi_siglen,
            zero_buf=zero_buf
        )
        processed_dfs[t] = df_tsi

        gtt_info = calculate_tomorrow_buy_hook_gtt(
            df_raw,
            long_len=tsi_long,
            short_len=tsi_short,
            sig_len=tsi_siglen,
            zero_buf=zero_buf,
            max_move_pct=max_gtt_move,
            tick_size=tick_size,
        )
        gtt_details_map[t] = gtt_info

        last = df_tsi.iloc[-1]
        prev = df_tsi.iloc[-2] if len(df_tsi) > 1 else last
        pct_change = ((last["Close"] - prev["Close"]) / prev["Close"]) * 100.0 if prev["Close"] != 0 else 0.0

        computed_rows.append({
            "Ticker": t,
            "Symbol": a["symbol"],
            "Name": a["name"],
            "Category": a["category"],
            "CMP (INR)": round(float(last["Close"]), 2),
            "Change %": round(float(pct_change), 2),
            "Blue (TSI)": round(float(last["TSI"]), 2),
            "Red (Signal)": round(float(last["Signal"]), 2),
            "Spread": round(float(last["Spread"]), 2),
            "State Code": int(last["State"]),
            "TSI Action": last["Action"],
            "Short Action": last["Action_Short"],
            "GTT Status": gtt_info["gtt_status"],
            "GTT Eligible": gtt_info["gtt_eligible"],
            "GTT Ready": gtt_info["gtt_ready"],
            "GTT Trigger (INR)": gtt_info["trigger_price"],
            "GTT Max (INR)": gtt_info["max_valid_price"],
            "GTT Move %": gtt_info["move_pct"],
            "GTT Order Type": gtt_info["order_type"] or "—",
        })

    summary_df = pd.DataFrame(computed_rows)
    if summary_df.empty:
        st.error("Unable to load basket data. Please verify network or click Refresh.")
        st.stop()

    # -------------------------------------------------------------------------
    # Header Banner & Telemetry
    # -------------------------------------------------------------------------
    total_in_universe = len(active_universe)
    gtt_ready_count = int(summary_df["GTT Ready"].sum())
    gtt_eligible_count = int(summary_df["GTT Eligible"].sum())

    st.markdown(f"""
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; margin-bottom: 12px;">
        <div>
            <h2 style="margin: 0; font-size: 22px; font-weight: 800; letter-spacing: -0.02em; text-transform: uppercase;">
                Pure TSI ({tsi_long}, {tsi_short}, {tsi_siglen}) Inflection Engine <span style="color:#10b981; font-size: 14px;">v2 • GTT</span>
            </h2>
            <div style="font-size: 12px; color: #94a3b8; margin-top: 2px;">
                Basket: <b style="color: #ffffff;">{universe_filter}</b> &nbsp;|&nbsp;
                <span style="color: #38bdf8; font-family: monospace;">Zero Buffer: &plusmn;{zero_buf:.1f}</span> &nbsp;|&nbsp;
                <span style="color: #10b981; font-family: monospace;">Feed: {source_status}</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # Top KPI Breadth Strip (6 States + GTT Tomorrow Category Card)
    # -------------------------------------------------------------------------
    counts = summary_df["State Code"].value_counts().to_dict()
    kpi_cols = st.columns(7)

    for i in range(1, 7):
        meta = STATE_METADATA[i]
        cnt = counts.get(i, 0)
        with kpi_cols[i - 1]:
            st.markdown(f"""
            <div class="metric-card" style="border-left: 3px solid {meta['color']};">
                <div class="metric-label">{meta['short']}</div>
                <div class="metric-value" style="color: {meta['color']};">
                    {cnt} <span style="font-size: 11px; color: #64748b; font-weight: 400;">/ {total_in_universe}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

    with kpi_cols[6]:
        st.markdown(f"""
        <div class="metric-card" style="border-left: 3px solid #34d399; background: linear-gradient(135deg, rgba(16,185,129,0.10), #0b0e14);">
            <div class="metric-label" style="color:#34d399;">GTT TOMORROW</div>
            <div class="metric-value" style="color: #34d399;">
                {gtt_ready_count} <span style="font-size: 11px; color: #64748b; font-weight: 400;">/ {gtt_eligible_count} elig.</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # Navigation Tabs: Full Terminal vs. GTT for Tomorrow Category
    # -------------------------------------------------------------------------
    tab_matrix, tab_gtt = st.tabs([
        f"📊 Full Multi-Asset Terminal ({total_in_universe})",
        f"🎯 GTT for Tomorrow ({gtt_ready_count} Ready / {gtt_eligible_count} Eligible)"
    ])

    # =========================================================================
    # TAB 1: FULL MULTI-ASSET MATRIX & DUAL-PANE CHART (ALL V1 FEATURES + GTT)
    # =========================================================================
    with tab_matrix:
        col_matrix, col_chart = st.columns([1.22, 1.0], gap="large")

        with col_matrix:
            st.markdown(f"#### 📊 Multi-Asset Matrix ({total_in_universe} Instruments)")

            f_col1, f_col2, f_col3 = st.columns([1.1, 1.0, 0.85])
            with f_col1:
                search_query = st.text_input(
                    "Search symbol or name",
                    placeholder="Search symbol (e.g. EMBASSY, IRBINVIT, BANK)...",
                    label_visibility="collapsed"
                ).strip().lower()

            with f_col2:
                state_filter = st.multiselect(
                    "Filter by Action State",
                    options=list(STATE_LABELS.values()),
                    default=[],
                    label_visibility="collapsed",
                    placeholder="Filter by State..."
                )

            with f_col3:
                only_gtt_tomorrow = st.toggle("🎯 GTT Tomorrow", value=False,
                                              help="Filter matrix to assets with a valid Buy Hook GTT for tomorrow.")

            filtered_df = summary_df.copy()
            if search_query:
                filtered_df = filtered_df[
                    filtered_df["Symbol"].str.lower().str.contains(search_query) |
                    filtered_df["Name"].str.lower().str.contains(search_query) |
                    filtered_df["Category"].str.lower().str.contains(search_query)
                ]
            if state_filter:
                filtered_df = filtered_df[filtered_df["TSI Action"].isin(state_filter)]
            if only_gtt_tomorrow:
                filtered_df = filtered_df[filtered_df["GTT Ready"]]

            display_cols = [
                "Symbol", "Category", "Name", "CMP (INR)", "Change %",
                "Blue (TSI)", "Red (Signal)", "Spread", "TSI Action",
                "GTT Trigger (INR)", "GTT Move %"
            ]
            st.dataframe(
                filtered_df[display_cols],
                use_container_width=True,
                hide_index=True,
                height=620,
                column_config={
                    "Symbol": st.column_config.TextColumn("Symbol", width="medium"),
                    "Category": st.column_config.TextColumn("Type", width="small"),
                    "Name": st.column_config.TextColumn("Asset Name & Sector", width="large"),
                    "CMP (INR)": st.column_config.NumberColumn("CMP (₹)", format="%.2f"),
                    "Change %": st.column_config.NumberColumn("Chg %", format="%.2f%%"),
                    "Blue (TSI)": st.column_config.NumberColumn("TSI (Blue)", format="%.2f"),
                    "Red (Signal)": st.column_config.NumberColumn("Signal (Red)", format="%.2f"),
                    "Spread": st.column_config.NumberColumn("Spread", format="%.2f"),
                    "TSI Action": st.column_config.TextColumn("TSI Action State", width="large"),
                    "GTT Trigger (INR)": st.column_config.NumberColumn("GTT Trig (₹)", format="%.2f"),
                    "GTT Move %": st.column_config.NumberColumn("GTT Move %", format="%.2f%%"),
                }
            )

            csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Export Matrix to CSV",
                data=csv_bytes,
                file_name=f"tsi_v2_matrix_{universe_filter.replace(' ', '_').lower()}_{interval}.csv",
                mime="text/csv",
                use_container_width=True
            )

        with col_chart:
            st.markdown("#### 📈 Dual-Pane Inflection Chart")

            ticker_lookup = {r["Ticker"]: r for r in summary_df.to_dict("records")}
            available_tickers = summary_df["Ticker"].tolist()

            selected_ticker = st.selectbox(
                "Select Active Asset",
                options=available_tickers,
                format_func=lambda t: f"[{ticker_lookup[t]['Category']}] {ticker_lookup[t]['Symbol']} — {ticker_lookup[t]['Name']}",
                label_visibility="collapsed"
            )

            active_asset = ticker_lookup[selected_ticker]
            active_gtt = gtt_details_map[selected_ticker]
            meta = STATE_METADATA[active_asset["State Code"]]
            cat_style = CATEGORY_STYLES.get(active_asset["Category"], CATEGORY_STYLES["ETF"])

            spread_sign = "+" if active_asset["Spread"] >= 0 else ""
            chg_sign = "+" if active_asset["Change %"] >= 0 else ""
            chg_color = "#10b981" if active_asset["Change %"] >= 0 else "#f43f5e"

            gtt_badge_html = ""
            if active_gtt["gtt_eligible"]:
                mv_sign = "+" if active_gtt["move_pct"] >= 0 else ""
                gtt_badge_html = (
                    f"<div style='font-family: JetBrains Mono, monospace; font-size: 11px; color: #34d399; margin-top: 4px;'>"
                    f"🎯 Tomorrow GTT Hook: <b>₹{active_gtt['trigger_price']:.2f}</b> "
                    f"({mv_sign}{active_gtt['move_pct']:.2f}% | {active_gtt['order_type']})"
                    f"</div>"
                )
            else:
                gtt_badge_html = (
                    f"<div style='font-family: JetBrains Mono, monospace; font-size: 11px; color: #64748b; margin-top: 4px;'>"
                    f"🎯 Tomorrow GTT: No Buy Hook tomorrow ({active_gtt['reason']})"
                    f"</div>"
                )

            st.markdown(f"""
            <div style="background-color: #0b0e14; border: 1px solid #1e293b; border-radius: 8px; padding: 10px 14px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                <div>
                    <span class="category-pill" style="background-color: {cat_style['bg']}; color: {cat_style['text']}; border: 1px solid {cat_style['border']}; margin-right: 6px;">
                        {active_asset['Category']}
                    </span>
                    <span style="font-size: 15px; font-weight: 800; font-family: 'JetBrains Mono', monospace; color: #ffffff;">{active_asset['Symbol']}</span>
                    <span style="font-size: 12px; color: #94a3b8; margin-left: 6px;">{active_asset['Name']}</span>
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 13px; margin-top: 3px;">
                        <span style="color: #ffffff; font-weight: 700;">₹{active_asset['CMP (INR)']:.2f}</span>
                        <span style="color: {chg_color}; margin-left: 8px;">{chg_sign}{active_asset['Change %']:.2f}%</span>
                        <span style="color: #475569; margin: 0 6px;">|</span>
                        <span style="color: #22d3ee;">TSI: {active_asset['Blue (TSI)']:.2f}</span>
                        <span style="color: #d946ef; margin-left: 6px;">Sig: {active_asset['Red (Signal)']:.2f}</span>
                        <span style="color: #e2e8f0; margin-left: 6px;">({spread_sign}{active_asset['Spread']:.2f})</span>
                    </div>
                    {gtt_badge_html}
                </div>
                <div style="padding: 6px 12px; border-radius: 6px; background-color: {meta['bg_color']}; border: 1px solid {meta['border']}; color: {meta['color']}; font-size: 11px; font-weight: 700; font-family: 'JetBrains Mono', monospace;">
                    {active_asset['TSI Action']}
                </div>
            </div>
            """, unsafe_allow_html=True)

            active_df = processed_dfs[selected_ticker]
            fig = build_inflection_chart(
                df=active_df,
                symbol=active_asset["Symbol"],
                name=active_asset["Name"],
                category=active_asset["Category"],
                chart_style=chart_style_code,
                zero_buf=zero_buf,
                window_bars=120,
                gtt_trigger_price=active_gtt["trigger_price"] if active_gtt["gtt_eligible"] else None,
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "scrollZoom": False})

    # =========================================================================
    # TAB 2: GTT FOR TOMORROW (EOD ORDER PLANNER)
    # =========================================================================
    with tab_gtt:
        st.markdown("#### 🎯 GTT for Tomorrow — End-of-Day Buy-Hook Inflection Planner")
        st.caption(
            f"Shows instruments currently in a falling TSI trough where tomorrow's closing price "
            f"can trigger an exact Pine Script Buy Hook (≤ ±{zero_buf:.1f} buffer). "
            f"Note: Broker GTTs trigger on intraday LTP, while TSI finalizes at bar close."
        )

        show_out_of_range = st.toggle(
            f"Include Out-of-Range Candidates (> ±{max_gtt_move:.1f}% move)",
            value=False,
            help="Show assets where a Buy Hook is mathematically possible tomorrow, even if the required % move exceeds Max Move %."
        )

        gtt_df = summary_df[summary_df["GTT Eligible"]].copy()
        if not show_out_of_range:
            gtt_df = gtt_df[gtt_df["GTT Ready"]]

        if gtt_df.empty:
            st.info(
                f"No instruments in **{universe_filter}** qualify for a Buy-Hook GTT tomorrow "
                f"within ±{max_gtt_move:.1f}% (Zero Buffer: ±{zero_buf:.1f}). "
                f"Toggle 'Include Out-of-Range Candidates' or switch universe/interval."
            )
        else:
            gtt_df["Abs Move %"] = gtt_df["GTT Move %"].abs()
            gtt_df = gtt_df.sort_values("Abs Move %", ascending=True)

            gtt_col_left, gtt_col_right = st.columns([1.25, 1.0], gap="large")

            with gtt_col_left:
                gtt_cols = [
                    "Symbol", "Category", "CMP (INR)", "GTT Trigger (INR)",
                    "GTT Max (INR)", "GTT Move %", "GTT Order Type",
                    "Blue (TSI)", "Red (Signal)", "GTT Status"
                ]
                st.dataframe(
                    gtt_df[gtt_cols],
                    use_container_width=True,
                    hide_index=True,
                    height=520,
                    column_config={
                        "Symbol": st.column_config.TextColumn("Symbol", width="medium"),
                        "Category": st.column_config.TextColumn("Type", width="small"),
                        "CMP (INR)": st.column_config.NumberColumn("Today CMP (₹)", format="%.2f"),
                        "GTT Trigger (INR)": st.column_config.NumberColumn("GTT Trigger (₹)", format="%.2f"),
                        "GTT Max (INR)": st.column_config.NumberColumn("Window Max (₹)", format="%.2f"),
                        "GTT Move %": st.column_config.NumberColumn("Move Needed %", format="%.2f%%"),
                        "GTT Order Type": st.column_config.TextColumn("Order Type", width="medium"),
                        "Blue (TSI)": st.column_config.NumberColumn("Today TSI", format="%.2f"),
                        "Red (Signal)": st.column_config.NumberColumn("Today Sig", format="%.2f"),
                        "GTT Status": st.column_config.TextColumn("Status", width="small"),
                    }
                )

                gtt_csv = gtt_df[gtt_cols + ["Name", "Ticker"]].to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="📥 Export Tomorrow GTT Orders CSV",
                    data=gtt_csv,
                    file_name=f"tsi_gtt_tomorrow_{interval}.csv",
                    mime="text/csv",
                    use_container_width=True
                )

            with gtt_col_right:
                gtt_lookup = {r["Ticker"]: r for r in gtt_df.to_dict("records")}
                gtt_tickers = gtt_df["Ticker"].tolist()

                sel_gtt_ticker = st.selectbox(
                    "Inspect GTT Order Ticket",
                    options=gtt_tickers,
                    format_func=lambda t: f"[{gtt_lookup[t]['Category']}] {gtt_lookup[t]['Symbol']} — Trigger ₹{gtt_lookup[t]['GTT Trigger (INR)']:.2f} ({gtt_lookup[t]['GTT Move %']:+.2f}%)",
                )

                g_row = gtt_lookup[sel_gtt_ticker]
                g_det = gtt_details_map[sel_gtt_ticker]
                suggested_limit = _round_up_tick(g_det["trigger_price"] * 1.002, tick_size)

                st.markdown(f"""
                <div style="background-color: #0b0e14; border: 1px solid #059669; border-radius: 10px; padding: 14px 16px; margin-bottom: 12px;">
                    <div style="font-size: 11px; color: #34d399; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em;">
                        EOD GTT Order Ticket — {g_row['Symbol']} ({g_row['Category']})
                    </div>
                    <div style="font-size: 13px; color: #94a3b8; margin-top: 2px;">{g_row['Name']}</div>
                    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 12px; font-family: 'JetBrains Mono', monospace;">
                        <div>
                            <div style="font-size: 10px; color: #64748b;">TODAY CLOSE (CMP)</div>
                            <div style="font-size: 16px; font-weight: 700; color: #ffffff;">₹{g_det['cmp']:.2f}</div>
                        </div>
                        <div>
                            <div style="font-size: 10px; color: #34d399;">GTT TRIGGER PRICE</div>
                            <div style="font-size: 16px; font-weight: 800; color: #10b981;">₹{g_det['trigger_price']:.2f}</div>
                        </div>
                        <div>
                            <div style="font-size: 10px; color: #64748b;">SUGGESTED LIMIT (+0.2%)</div>
                            <div style="font-size: 16px; font-weight: 700; color: #38bdf8;">₹{suggested_limit:.2f}</div>
                        </div>
                    </div>
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #cbd5e1; margin-top: 10px; padding-top: 8px; border-top: 1px solid #1e293b;">
                        Move Needed: <b>{g_det['move_pct']:+.2f}%</b> &nbsp;|&nbsp;
                        Valid Window: <b>₹{g_det['trigger_price']:.2f} – ₹{g_det['max_valid_price']:.2f}</b><br>
                        Projected Tomorrow: <span style="color:#22d3ee;">TSI {g_det['proj_tsi']:.2f}</span> vs
                        <span style="color:#d946ef;">Signal {g_det['proj_signal']:.2f}</span> (Buy Hook Confirmed)
                    </div>
                </div>
                """, unsafe_allow_html=True)

                g_fig = build_inflection_chart(
                    df=processed_dfs[sel_gtt_ticker],
                    symbol=g_row["Symbol"],
                    name=g_row["Name"],
                    category=g_row["Category"],
                    chart_style=chart_style_code,
                    zero_buf=zero_buf,
                    window_bars=90,
                    gtt_trigger_price=g_det["trigger_price"],
                )
                g_fig.update_layout(height=430)
                st.plotly_chart(g_fig, use_container_width=True, config={"displayModeBar": False})


# =============================================================================
# 7. COMMAND-LINE (CLI) REPORT GENERATOR
# =============================================================================

def run_cli():
    """Generates a formatted terminal report when executed with --cli."""
    parser = argparse.ArgumentParser(description="Pure TSI (25, 13, 13) Multi-Asset Terminal v2 (with Tomorrow GTT)")
    parser.add_argument("--cli", action="store_true", help="Run in CLI mode")
    parser.add_argument("--gtt", action="store_true", help="Filter CLI report to GTT Tomorrow Buy-Hook candidates")
    parser.add_argument("--max-move", type=float, default=15.0, help="Max %% move for GTT Ready status (default: 15.0)")
    parser.add_argument("--tick", type=float, default=0.01, help="Price tick size for GTT rounding (default: 0.01)")
    parser.add_argument("--universe", type=str, default="all", choices=["all", "reits", "invits", "etfs", "reit_invit"],
                        help="Filter asset basket: all, reits, invits, etfs, reit_invit")
    parser.add_argument("--long", type=int, default=25, help="TSI Long Length (default: 25)")
    parser.add_argument("--short", type=int, default=13, help="TSI Short Length (default: 13)")
    parser.add_argument("--sig", type=int, default=13, help="TSI Signal Length (default: 13)")
    parser.add_argument("--buf", type=float, default=20.0, help="Zero Buffer (default: 20.0)")
    parser.add_argument("--interval", type=str, default="1d", choices=["1d", "1wk", "1h"], help="Timeframe interval")
    parser.add_argument("--period", type=str, default="1y", help="Historical period (default: 1y)")
    parser.add_argument("--sim", action="store_true", help="Force simulation mode")
    args = parser.parse_args()

    # Filter Universe
    if args.universe == "reits":
        universe = [a for a in ASSET_UNIVERSE if a["category"] == "REIT"]
        title_suffix = "6 REITS BASKET"
    elif args.universe == "invits":
        universe = [a for a in ASSET_UNIVERSE if a["category"] == "InvIT"]
        title_suffix = "4 INVITS BASKET"
    elif args.universe == "reit_invit":
        universe = [a for a in ASSET_UNIVERSE if a["category"] in ("REIT", "InvIT")]
        title_suffix = "10 REITS & INVITS BASKET"
    elif args.universe == "etfs":
        universe = [a for a in ASSET_UNIVERSE if a["category"] == "ETF"]
        title_suffix = "21 NSE ETFS BASKET"
    else:
        universe = ASSET_UNIVERSE
        title_suffix = "31 TOTAL ASSETS (21 ETFS + 6 REITS + 4 INVITS)"

    print("\n" + "=" * 120)
    print(f" PURE TSI ({args.long}, {args.short}, {args.sig}) INFLECTION ENGINE v2 — {title_suffix}")
    print(f" Zero Buffer: +/- {args.buf:.1f} | Interval: {args.interval} | Period: {args.period} | GTT Max Move: +/- {args.max_move:.1f}%")
    print("=" * 120)

    data_map, source = fetch_multiasset_market_data(universe, args.period, args.interval, force_sim=args.sim)
    print(f" Data Source: {source}\n")

    rows = []
    counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0}
    gtt_ready_cnt = 0
    gtt_elig_cnt = 0

    for a in universe:
        t = a["ticker"]
        df_raw = data_map.get(t)
        if df_raw is None or len(df_raw) < 5:
            continue
        df_tsi = compute_tsi_dataframe(df_raw, args.long, args.short, args.sig, args.buf)
        gtt = calculate_tomorrow_buy_hook_gtt(
            df_raw, args.long, args.short, args.sig, args.buf,
            max_move_pct=args.max_move, tick_size=args.tick
        )
        last = df_tsi.iloc[-1]
        state = int(last["State"])
        counts[state] += 1
        if gtt["gtt_eligible"]:
            gtt_elig_cnt += 1
        if gtt["gtt_ready"]:
            gtt_ready_cnt += 1

        if args.gtt and not gtt["gtt_eligible"]:
            continue

        rows.append({
            "Symbol": a["symbol"],
            "Type": a["category"],
            "Name": a["name"][:24],
            "CMP": f"{float(last['Close']):.2f}",
            "TSI": f"{float(last['TSI']):.2f}",
            "Signal": f"{float(last['Signal']):.2f}",
            "Spread": f"{float(last['Spread']):+.2f}",
            "Action": last["Action_Short"],
            "GTT_Trig": f"{gtt['trigger_price']:.2f}" if gtt["gtt_eligible"] else "-",
            "GTT_Move": f"{gtt['move_pct']:+.2f}%" if gtt["gtt_eligible"] else "-",
            "GTT_Status": gtt["gtt_status"],
            "_abs_move": abs(gtt["move_pct"]) if gtt["gtt_eligible"] else 9999.0,
        })

    if args.gtt:
        rows.sort(key=lambda r: r["_abs_move"])

    # Summary Breadth
    print(f"{'STATE BREADTH DISTRIBUTION:':<30}")
    for st_code, meta in STATE_METADATA.items():
        print(f"  [{st_code}] {meta['short']:<14}: {counts[st_code]:>2} / {len(universe)}")
    print(f"  [GTT] TOMORROW HOOK: {gtt_ready_cnt:>2} ready ({gtt_elig_cnt} mathematically eligible) / {len(universe)}")
    print("-" * 120)

    # Table
    header = (
        f"{'SYMBOL':<13} {'TYPE':<6} {'NAME / SECTOR':<25} {'CMP':>9} "
        f"{'TSI':>7} {'SIGNAL':>7} {'SPREAD':>7} {'ACTION':<13} "
        f"{'GTT TRIG':>9} {'MOVE %':>8} {'GTT STATUS':<12}"
    )
    print(header)
    print("-" * 120)
    if not rows:
        print("  No matching rows.")
    for r in rows:
        print(
            f"{r['Symbol']:<13} {r['Type']:<6} {r['Name']:<25} {r['CMP']:>9} "
            f"{r['TSI']:>7} {r['Signal']:>7} {r['Spread']:>7} {r['Action']:<13} "
            f"{r['GTT_Trig']:>9} {r['GTT_Move']:>8} {r['GTT_Status']:<12}"
        )
    print("=" * 120 + "\n")


# =============================================================================
# 8. PROCESS ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    import streamlit.runtime
    if streamlit.runtime.exists():
        main_streamlit()
    else:
        if "--cli" in sys.argv or "--help" in sys.argv or "-h" in sys.argv:
            run_cli()
        else:
            from streamlit.web import cli as stcli
            print("Starting Streamlit Interactive Web Terminal v2...")
            sys.argv = ["streamlit", "run", sys.argv[0]]
            sys.exit(stcli.main())
