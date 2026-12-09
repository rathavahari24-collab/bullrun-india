"""Shared helpers for all views."""
import numpy as np
import pandas as pd
import streamlit as st

from core import data as D, indicators as IND, signals as S
from core.config import INTRADAY, TIMEFRAMES


def compute(ticker, interval, period):
    """Fetch price data and compute indicators + technical rating. Returns None if there is no usable data."""
    raw = D.get_history(ticker, interval, period)
    if raw is None or len(raw) < 30:
        return None
    intraday = interval in INTRADAY
    d = IND.add_indicators(raw, intraday)
    daily_raw = raw if interval == "1d" else D.get_history(ticker, "1d", "2y")
    daily = IND.add_indicators(daily_raw) if daily_raw is not None and len(daily_raw) >= 30 else None
    return {"raw": raw, "d": d, "tech": S.technical_rating(d), "intraday": intraday, "daily": daily,
            "interval": interval, "period": period}


def run_live(fn, live, refresh):
    """Run `fn` as a Streamlit fragment, auto-refreshing every `refresh` seconds when live mode is on."""
    frag = st.fragment(run_every=float(refresh))(fn) if live else st.fragment(fn)
    frag()


def no_data(ticker):
    st.warning(f"No price data returned for **{ticker}**. Check the symbol (NSE: SYMBOL.NS, BSE: CODE.BO), "
               "pick a longer period, or try again in a moment (Yahoo Finance may be rate limiting).")


@st.cache_data(ttl=300, show_spinner=False)
def market_trend_score():
    """Technical score of the NIFTY 50 on the daily chart (used as a market-wide input)."""
    raw = D.get_history("^NSEI", "1d", "1y")
    if raw is None or len(raw) < 60:
        return None
    return S.technical_rating(IND.add_indicators(raw))["score"]


def fundamentals_for(ticker, price=None):
    from core import fundamentals as F
    info, stm = D.get_info(ticker), D.get_statements(ticker)
    rep = F.fundamental_report(info, stm, price) if (info or any(len(v) for v in stm.values())) else None
    return info, stm, rep


@st.cache_data(ttl=60, show_spinner=False)
def mtf_table(ticker):
    """Technical rating across several timeframes (like the multi-timeframe panel on pro platforms)."""
    rows = []
    for label in ["5 min", "15 min", "1 hour", "1 day", "1 week"]:
        interval, _, period = TIMEFRAMES[label]
        raw = D.get_history(ticker, interval, period)
        if raw is None or len(raw) < 40:
            continue
        x = IND.add_indicators(raw, interval in INTRADAY)
        r = S.technical_rating(x)
        rows.append({"Timeframe": label, "Rating": r["label"], "Score": r["score"], "Buy": r["buy"], "Neutral": r["neutral"], "Sell": r["sell"],
                     "RSI": round(float(x["RSI_14"].iloc[-1]), 1) if pd.notna(x["RSI_14"].iloc[-1]) else None})
    return pd.DataFrame(rows)


def prev_daily_bar(daily, status_kind):
    """The last COMPLETED daily bar (used for pivot points)."""
    if daily is None or len(daily) < 2:
        return None
    today = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None).normalize()
    last_is_today = daily.index[-1].normalize() == today
    if last_is_today and status_kind in ("open", "pre"):
        return daily.iloc[-2]
    return daily.iloc[-1]


def scan_one(ticker, name, sector, d):
    """One row of screener output from a daily OHLCV frame (all flags computed in one pass)."""
    if d is None or len(d) < 60:
        return None
    x = IND.add_indicators(d)
    r = x.iloc[-1]
    rt = S.technical_rating(x)
    ctx = S.trend_context(x)
    hi52 = float(d["High"].tail(252).max())
    chg = (float(r["Close"]) / float(d["Close"].iloc[-2]) - 1) * 100
    return {"Ticker": ticker, "Company": name, "Sector": sector, "Price": float(r["Close"]), "Change %": chg,
            "RSI": float(r["RSI_14"]) if pd.notna(r["RSI_14"]) else np.nan, "Tech score": rt["score"], "Rating": rt["label"],
            "Rel. volume": float(r["REL_VOL"]) if pd.notna(r["REL_VOL"]) else np.nan,
            "From 52W high %": (float(r["Close"]) / hi52 - 1) * 100,
            "_golden": ctx["golden_cross_recent"], "_death": ctx["death_cross_recent"], "_macd_bull": ctx["macd_bull_cross"],
            "_squeeze": ctx["squeeze"], "_above200": ctx["above_sma200"]}
