"""Live market news (RSS feeds + Google News + Yahoo) with a transparent keyword sentiment score."""
import html
import re
from datetime import datetime, timezone
from urllib.parse import quote_plus

import feedparser
import pandas as pd
import streamlit as st

from . import data as D
from .config import IST

FEEDS = {
    "Economic Times · Markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "Economic Times · Stocks": "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",
    "Moneycontrol · Market reports": "https://www.moneycontrol.com/rss/marketreports.xml",
    "Moneycontrol · Business": "https://www.moneycontrol.com/rss/business.xml",
    "Livemint · Markets": "https://www.livemint.com/rss/markets",
    "Business Standard · Markets": "https://www.business-standard.com/rss/markets-106.rss",
    "Financial Express · Market": "https://www.financialexpress.com/market/feed/",
}
POS = ["surge", "rally", "jump", "gain", "soar", "record high", "all-time high", "beat", "upgrade", "outperform", "strong",
       "rises", "rise ", "buy", "bullish", "order win", "bags order", "wins order", "dividend", "bonus", "expansion", "growth",
       "rebound", "recovery", "approval", "52-week high", "raises", "profit up", "profit jumps", "boost", "positive", "top pick"]
NEG = ["fall", "plunge", "slump", "crash", "tumble", "slide", "drop", "loss", "miss", "downgrade", "underperform", "weak",
       "bearish", "probe", "fraud", "penalty", "fine ", "default", "resign", "sell-off", "selloff", "cut ", "lawsuit", "raid",
       "decline", "52-week low", "warning", "slows", "concern", "negative", "selling", "slumps", "sinks", "tanks"]


def sentiment(text):
    t = (text or "").lower()
    pos = sum(1 for w in POS if w in t)
    neg = sum(1 for w in NEG if w in t)
    s = pos - neg
    return (1 if s > 0 else -1 if s < 0 else 0)


def _clean(txt):
    return html.unescape(re.sub(r"<[^>]+>", "", txt or "")).strip()


def _when(entry):
    for k in ("published_parsed", "updated_parsed"):
        tp = entry.get(k)
        if tp:
            return pd.Timestamp(datetime(*tp[:6], tzinfo=timezone.utc)).tz_convert(IST).tz_localize(None)
    return pd.NaT


def _parse_feed(text, source):
    feed = feedparser.parse(text)
    rows = []
    for e in feed.entries[:40]:
        title = _clean(e.get("title"))
        if not title:
            continue
        rows.append({"title": title, "link": e.get("link", ""), "source": source, "published": _when(e),
                     "summary": _clean(e.get("summary"))[:240], "sent": sentiment(title + " " + _clean(e.get("summary")))})
    return rows


@st.cache_data(ttl=120, show_spinner=False)
def market_news():
    """Returns (DataFrame of headlines, list of feeds that loaded, list of feeds that failed)."""
    rows, ok, bad = [], [], []
    for name, url in FEEDS.items():
        try:
            rows += _parse_feed(D._http_get(url, timeout=12), name)
            ok.append(name)
        except Exception:
            bad.append(name)
    df = pd.DataFrame(rows)
    if len(df):
        df = df.drop_duplicates("title").sort_values("published", ascending=False, na_position="last").reset_index(drop=True)
    return df, ok, bad


def _yahoo_items(raw):
    rows = []
    for n in raw or []:
        c = n.get("content") if isinstance(n.get("content"), dict) else None
        if c:                                           # newer yfinance structure
            title = c.get("title")
            link = ((c.get("canonicalUrl") or {}).get("url")) or ((c.get("clickThroughUrl") or {}).get("url")) or ""
            src = (c.get("provider") or {}).get("displayName", "Yahoo Finance")
            ts = pd.to_datetime(c.get("pubDate"), utc=True, errors="coerce")
            summ = _clean(c.get("summary"))[:240]
        else:                                           # older structure
            title, link, src = n.get("title"), n.get("link", ""), n.get("publisher", "Yahoo Finance")
            ts = pd.to_datetime(n.get("providerPublishTime"), unit="s", utc=True, errors="coerce")
            summ = ""
        if title:
            rows.append({"title": _clean(title), "link": link, "source": src,
                         "published": (ts.tz_convert(IST).tz_localize(None) if pd.notna(ts) else pd.NaT),
                         "summary": summ, "sent": sentiment(title + " " + summ)})
    return rows


@st.cache_data(ttl=120, show_spinner=False)
def stock_news(ticker, company_name):
    rows = _yahoo_items(D.get_raw_news(ticker))
    try:
        q = quote_plus(f"{company_name} share price OR stock")
        url = f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
        rows += _parse_feed(D._http_get(url, timeout=12), "Google News")
    except Exception:
        pass
    df = pd.DataFrame(rows)
    if len(df):
        df = df.drop_duplicates("title").sort_values("published", ascending=False, na_position="last").reset_index(drop=True)
    return df


def sentiment_score(df, n=15):
    """0-100 score (50 = neutral) from the latest n headlines, or None if there are none."""
    if df is None or len(df) == 0:
        return None
    m = df["sent"].head(n).mean()
    return float(50 + 40 * m)
