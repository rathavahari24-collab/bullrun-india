"""All listed companies: NSE equity master list, BSE scrip list, NSE index constituents.
Official CSVs are downloaded once a day and cached on disk. If NSE/BSE blocks the request
the app falls back to the bundled list of 100 large companies and says so in the sidebar."""
import io
import os
import time
from pathlib import Path

import pandas as pd
import streamlit as st

from . import data as D

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "cache"
FALLBACK = ROOT / "data" / "universe_fallback.csv"

NSE_BASE = "https://nsearchives.nseindia.com/content"
NSE_EQUITY_URL = f"{NSE_BASE}/equities/EQUITY_L.csv"
NSE_INDEX_FILES = {
    "NIFTY 50": "ind_nifty50list.csv",
    "NIFTY NEXT 50": "ind_niftynext50list.csv",
    "NIFTY 100": "ind_nifty100list.csv",
    "NIFTY 200": "ind_nifty200list.csv",
    "NIFTY 500": "ind_nifty500list.csv",
    "NIFTY MIDCAP 100": "ind_niftymidcap100list.csv",
    "NIFTY SMALLCAP 100": "ind_niftysmallcap100list.csv",
    "NIFTY BANK": "ind_niftybanklist.csv",
    "NIFTY IT": "ind_niftyitlist.csv",
}
BSE_URL = ("https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w"
           "?Group=&Scripcode=&industry=&segment=Equity&status=Active")
NSE_HEADERS = {**D.UA, "Referer": "https://www.nseindia.com/", "Accept": "text/csv,*/*"}
BSE_HEADERS = {**D.UA, "Referer": "https://www.bseindia.com/", "Origin": "https://www.bseindia.com",
               "Accept": "application/json, text/plain, */*"}


def _disk_cached(name, fetch, max_age_h=24):
    """Return text of a download, cached on disk; falls back to a stale copy if the download fails."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / name
    fresh = path.exists() and (time.time() - path.stat().st_mtime) < max_age_h * 3600
    if fresh:
        return path.read_text(encoding="utf-8", errors="ignore")
    try:
        text = fetch()
        if text and len(text) > 200:
            path.write_text(text, encoding="utf-8")
            return text
    except Exception:
        pass
    return path.read_text(encoding="utf-8", errors="ignore") if path.exists() else None


def _fallback():
    df = pd.read_csv(FALLBACK)
    df["ticker"] = df["symbol"] + ".NS"
    df["exchange"] = "NSE"
    df["source"] = "bundled"
    return df[["symbol", "name", "sector", "ticker", "exchange", "source"]]


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def load_nse_universe():
    """All NSE equities (EQ and BE series) with sector from the NIFTY 500 file where available."""
    text = _disk_cached("EQUITY_L.csv", lambda: D._http_get(NSE_EQUITY_URL, headers=NSE_HEADERS))
    if not text:
        return _fallback()
    try:
        df = pd.read_csv(io.StringIO(text))
        df.columns = [c.strip().upper() for c in df.columns]
        df = df.dropna(subset=["SYMBOL"])
        df = df[df["SERIES"].astype(str).str.strip().isin(["EQ", "BE"])]
        out = pd.DataFrame({"symbol": df["SYMBOL"].astype(str).str.strip(),
                            "name": df["NAME OF COMPANY"].astype(str).str.strip()})
        out["sector"] = "Other"
        n500 = load_index_members("NIFTY 500", with_fallback=False)
        if n500 is not None and len(n500):
            out["sector"] = out["symbol"].map(dict(zip(n500["symbol"], n500["sector"]))).fillna("Other")
        out["ticker"] = out["symbol"] + ".NS"
        out["exchange"], out["source"] = "NSE", "NSE official list"
        return out.drop_duplicates("symbol").reset_index(drop=True)
    except Exception:
        return _fallback()


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def load_bse_universe():
    """BSE active equities (best effort; BSE sometimes blocks automated requests). Returns None on failure."""
    text = _disk_cached("bse_scrips.json", lambda: D._http_get(BSE_URL, headers=BSE_HEADERS, timeout=25))
    if not text:
        return None
    try:
        df = pd.read_json(io.StringIO(text))
        cols = {c.lower(): c for c in df.columns}
        code, nm = cols.get("scrip_cd"), cols.get("scrip_name")
        short = cols.get("scrip_id")
        issuer = cols.get("issuer_name")
        ind = cols.get("industry")
        out = pd.DataFrame({
            "symbol": df[short].astype(str).str.strip() if short else df[code].astype(str),
            "name": (df[issuer] if issuer else df[nm]).astype(str).str.strip(),
            "sector": df[ind].fillna("Other").astype(str) if ind else "Other",
            "ticker": df[code].astype(str).str.strip() + ".BO"})
        out = out[out["ticker"].str.fullmatch(r"\d+\.BO")]
        out["exchange"], out["source"] = "BSE", "BSE official list"
        return out.drop_duplicates("ticker").reset_index(drop=True)
    except Exception:
        return None


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def load_index_members(index_name, with_fallback=True):
    """Constituents of an NSE index as a DataFrame (symbol, name, sector, ticker)."""
    fname = NSE_INDEX_FILES.get(index_name)
    text = _disk_cached(fname, lambda: D._http_get(f"{NSE_BASE}/indices/{fname}", headers=NSE_HEADERS)) if fname else None
    if text:
        try:
            df = pd.read_csv(io.StringIO(text))
            df.columns = [c.strip() for c in df.columns]
            df = df.dropna(subset=["Symbol"])
            df = df[df["Symbol"].astype(str).str.fullmatch(r"[A-Za-z0-9&\-]+")]
            out = pd.DataFrame({"symbol": df["Symbol"].astype(str).str.strip(),
                                "name": df["Company Name"].astype(str).str.strip(),
                                "sector": df["Industry"].astype(str).str.strip()})
            out["ticker"] = out["symbol"] + ".NS"
            return out
        except Exception:
            pass
    if not with_fallback:
        return None
    fb = _fallback()
    n = {"NIFTY 50": 50, "NIFTY 100": 100}.get(index_name, 100)
    return fb.head(n)[["symbol", "name", "sector", "ticker"]].reset_index(drop=True)


def universe_for(exchange):
    """DataFrame for the chosen exchange plus a status message."""
    if exchange == "BSE":
        df = load_bse_universe()
        if df is None or df.empty:
            return load_nse_universe(), "BSE list unavailable right now: showing NSE. You can still type any BSE code like 500325.BO."
        return df, f"{len(df):,} BSE companies loaded from the official list."
    df = load_nse_universe()
    if len(df) and df["source"].iloc[0] == "bundled":
        return df, "Could not reach NSE: using the bundled list of 100 large companies. You can still type any ticker."
    return df, f"{len(df):,} NSE companies loaded from the official list."


def label_of(row):
    return f"{row['symbol']} · {row['name']}"
