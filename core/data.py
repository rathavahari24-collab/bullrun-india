"""Data access layer (Yahoo Finance). Every network call is isolated in a small `_yf_*` / `_http_get`
function so you can swap the provider (for example a broker API such as Zerodha Kite Connect,
Angel One SmartAPI or Upstox) without touching the rest of the app."""
from datetime import time as dtime

import numpy as np
import pandas as pd
import requests
import streamlit as st
import yfinance as yf

from .config import IST, INDICES, INTRADAY

UA = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                     "Chrome/124.0 Safari/537.36"),
      "Accept": "*/*", "Accept-Language": "en-IN,en;q=0.9"}


# ----------------------------------------------------------------------------- raw fetchers
def _http_get(url, timeout=15, headers=None):
    r = requests.get(url, headers=headers or UA, timeout=timeout)
    r.raise_for_status()
    return r.text


def _yf_history(ticker, interval, period):
    return yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=True, prepost=False)


def _yf_fast(ticker):
    fi = yf.Ticker(ticker).fast_info
    out = {}
    for k in ["last_price", "previous_close", "open", "day_high", "day_low", "year_high", "year_low",
              "last_volume", "market_cap", "currency"]:
        try:
            out[k] = fi[k]
        except Exception:
            out[k] = None
    return out


def _yf_info(ticker):
    return yf.Ticker(ticker).info


def _yf_statements(ticker):
    t = yf.Ticker(ticker)
    return {"income": t.financials, "balance": t.balance_sheet, "cashflow": t.cashflow,
            "q_income": t.quarterly_financials}


def _yf_news(ticker):
    return yf.Ticker(ticker).news


def _yf_batch(tickers, period, interval):
    return yf.download(list(tickers), period=period, interval=interval, group_by="ticker",
                       auto_adjust=True, progress=False, threads=True)


def _yf_search(query):
    return yf.Search(query, max_results=12).quotes


# ----------------------------------------------------------------------------- helpers
def clean_history(df):
    """Standardise a price frame: OHLCV only, tz-naive IST index, sorted, no duplicates."""
    if df is None or len(df) == 0:
        return pd.DataFrame()
    df = df.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(-1)
    cols = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
    df = df[cols]
    if "Volume" not in df:
        df["Volume"] = 0
    df = df.dropna(subset=["Close"])
    idx = pd.DatetimeIndex(df.index)
    if idx.tz is not None:
        idx = idx.tz_convert(IST).tz_localize(None)
    df.index = idx
    df.index.name = "Date"
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df["Volume"] = df["Volume"].fillna(0)
    return df.dropna(subset=["Open", "High", "Low"])


def split_batch(raw, tickers):
    """yfinance batch download -> {ticker: clean DataFrame}."""
    out = {}
    if raw is None or len(raw) == 0:
        return out
    if isinstance(raw.columns, pd.MultiIndex):
        lvl0 = set(raw.columns.get_level_values(0))
        for t in tickers:
            if isinstance(t, str) and t in lvl0:
                d = clean_history(raw[t])
                if len(d):
                    out[t] = d
    elif len(tickers) == 1:
        d = clean_history(raw)
        if len(d):
            out[tickers[0]] = d
    return out


def market_status(now=None):
    now = now if now is not None else pd.Timestamp.now(tz=IST)
    if now.weekday() >= 5:
        return "Closed (weekend)", "closed"
    t = now.time()
    if dtime(9, 0) <= t < dtime(9, 15):
        return "Pre-open session", "pre"
    if dtime(9, 15) <= t <= dtime(15, 30):
        return "Market open (live)", "open"
    return "Market closed", "closed"


# ----------------------------------------------------------------------------- cached public API
@st.cache_data(ttl=15, show_spinner=False)
def _hist_fast(ticker, interval, period):
    return clean_history(_yf_history(ticker, interval, period))


@st.cache_data(ttl=900, show_spinner=False)
def _hist_slow(ticker, interval, period):
    return clean_history(_yf_history(ticker, interval, period))


def get_history(ticker, interval="1d", period="1y"):
    try:
        fn = _hist_fast if interval in INTRADAY else _hist_slow
        return fn(ticker, interval, period)
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=10, show_spinner=False)
def _quote_cached(ticker):
    return _yf_fast(ticker)


def get_quote(ticker):
    """Latest price snapshot. Falls back to daily history when fast_info is unavailable."""
    q = {}
    try:
        q = _quote_cached(ticker) or {}
    except Exception:
        q = {}
    price, prev = q.get("last_price"), q.get("previous_close")
    if price is None or prev is None or (isinstance(price, float) and np.isnan(price)):
        d = get_history(ticker, "1d", "1mo")
        if len(d) >= 2:
            price, prev = float(d["Close"].iloc[-1]), float(d["Close"].iloc[-2])
            q.update({"open": float(d["Open"].iloc[-1]), "day_high": float(d["High"].iloc[-1]),
                      "day_low": float(d["Low"].iloc[-1]), "last_volume": float(d["Volume"].iloc[-1])})
        elif len(d) == 1:
            price = prev = float(d["Close"].iloc[-1])
    if price is None:
        return {}
    prev = prev if prev else price
    q["price"], q["prev_close"] = float(price), float(prev)
    q["change"] = q["price"] - q["prev_close"]
    q["change_pct"] = q["change"] / q["prev_close"] * 100 if q["prev_close"] else 0.0
    return q


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def get_info(ticker):
    try:
        return dict(_yf_info(ticker) or {})
    except Exception:
        return {}


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def get_statements(ticker):
    try:
        s = _yf_statements(ticker)
        return {k: (v if isinstance(v, pd.DataFrame) else pd.DataFrame()) for k, v in s.items()}
    except Exception:
        return {"income": pd.DataFrame(), "balance": pd.DataFrame(), "cashflow": pd.DataFrame(),
                "q_income": pd.DataFrame()}


@st.cache_data(ttl=120, show_spinner=False)
def get_raw_news(ticker):
    try:
        return _yf_news(ticker) or []
    except Exception:
        return []


@st.cache_data(ttl=180, show_spinner=False)
def get_batch(tickers, period="5d", interval="1d"):
    """{ticker: DataFrame} for many tickers in one request (tickers must be a tuple for caching)."""
    try:
        return split_batch(_yf_batch(tickers, period, interval), list(tickers))
    except Exception:
        return {}


def get_batch_chunked(tickers, period="1y", interval="1d", chunk=80, progress=None):
    """Download a large list in chunks (used by the full-market screener)."""
    tickers = list(tickers)
    out = {}
    for i in range(0, len(tickers), chunk):
        part = tuple(tickers[i:i + chunk])
        out.update(get_batch(part, period, interval))
        if progress:
            progress(min(1.0, (i + chunk) / len(tickers)), f"Downloaded {min(i + chunk, len(tickers))}/{len(tickers)}")
    return out


@st.cache_data(ttl=30, show_spinner=False)
def get_index_quotes():
    """DataFrame of index / macro quotes (name, price, change, change%)."""
    tick = tuple(INDICES.values())
    data = get_batch(tick, "5d", "1d")
    rows = []
    for name, t in INDICES.items():
        d = data.get(t)
        if d is not None and len(d) >= 2:
            p, pc = float(d["Close"].iloc[-1]), float(d["Close"].iloc[-2])
            rows.append({"Name": name, "Ticker": t, "Price": p, "Change": p - pc, "Change %": (p / pc - 1) * 100})
    return pd.DataFrame(rows)


@st.cache_data(ttl=3600, show_spinner=False)
def search_symbols(query):
    """Yahoo symbol search, limited to NSE (.NS) and BSE (.BO) listings."""
    try:
        res = _yf_search(query) or []
    except Exception:
        return []
    out = []
    for r in res:
        s = r.get("symbol", "")
        if s.endswith(".NS") or s.endswith(".BO"):
            out.append({"ticker": s, "name": r.get("longname") or r.get("shortname") or s,
                        "exchange": "NSE" if s.endswith(".NS") else "BSE"})
    return out
