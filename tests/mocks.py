"""Synthetic stand-ins for Yahoo Finance / NSE / BSE / RSS so the whole app can be exercised offline."""
import json, sys, tempfile
import numpy as np, pandas as pd
import pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from core import data as D, universe as U

IST = "Asia/Kolkata"
NOW = pd.Timestamp("2026-12-04 14:20", tz=IST)          # a Friday afternoon, market open

def _seed(t): return abs(hash(t)) % (2**32)

def make_hist(ticker, interval, period):
    rng = np.random.default_rng(_seed(ticker) % 100000)
    base = 50 + (_seed(ticker) % 2000)
    if interval in ("1m", "5m", "15m", "30m", "60m"):
        step = {"1m": 1, "5m": 5, "15m": 15, "30m": 30, "60m": 60}[interval]
        days = {"1d": 1, "5d": 5, "1mo": 21, "2mo": 42, "3mo": 63, "6mo": 126, "1y": 250}.get(period, 5)
        idx = []
        for d in pd.bdate_range(end=NOW.tz_localize(None).normalize(), periods=days):
            day = pd.date_range(d.tz_localize(IST) + pd.Timedelta(hours=9, minutes=15), d.tz_localize(IST) + pd.Timedelta(hours=15, minutes=29), freq=f"{step}min")
            idx += [x for x in day if x <= NOW]
        idx = pd.DatetimeIndex(idx)
    else:
        n = {"1mo": 22, "3mo": 63, "6mo": 126, "1y": 250, "2y": 500, "5y": 1250, "10y": 2500, "max": 3000}.get(period, 250)
        if interval == "1wk": n = max(n // 5, 60)
        if interval == "1mo": n = max(n // 21, 36)
        freq = {"1d": "B", "1wk": "W-FRI", "1mo": "BME"}[interval]
        idx = pd.date_range(end=NOW.tz_localize(None).normalize(), periods=n, freq=freq).tz_localize(IST)
    n = len(idx)
    c = base * np.exp(np.cumsum(rng.normal(0.0003, 0.012 if interval == "1d" else 0.004, n)))
    h = c * (1 + rng.uniform(0, .008, n)); l = c * (1 - rng.uniform(0, .008, n)); o = np.r_[c[0], c[:-1]]
    v = rng.integers(2e5, 3e6, n).astype(float)
    return pd.DataFrame({"Open": o, "High": np.maximum.reduce([h, o, c]), "Low": np.minimum.reduce([l, o, c]), "Close": c, "Volume": v,
                         "Dividends": 0.0, "Stock Splits": 0.0}, index=idx)

def fast(t):
    d = make_hist(t, "1d", "1mo"); p, pc = float(d.Close.iloc[-1]), float(d.Close.iloc[-2])
    return {"last_price": p, "previous_close": pc, "open": float(d.Open.iloc[-1]), "day_high": float(d.High.iloc[-1]), "day_low": float(d.Low.iloc[-1]),
            "year_high": float(d.High.max()), "year_low": float(d.Low.min()), "last_volume": float(d.Volume.iloc[-1]), "market_cap": 1.8e12, "currency": "INR"}

def info(t):
    if t.startswith("^"): return {}
    bank = t.startswith("HDFCBANK")
    return {"longName": t.replace(".NS", "").title() + " Ltd", "sector": "Financial Services" if bank else "Technology", "industry": "Banks - Regional" if bank else "Information Technology Services",
            "marketCap": 1.8e12, "currentPrice": 2500.0, "trailingPE": 22.5, "forwardPE": 20.1, "priceToBook": 2.8, "priceToSalesTrailing12Months": 2.4,
            "trailingPegRatio": 1.4, "enterpriseToEbitda": 12.0, "returnOnEquity": 0.19, "returnOnAssets": 0.09, "profitMargins": 0.14, "operatingMargins": 0.2,
            "grossMargins": 0.4, "revenueGrowth": 0.09, "earningsGrowth": 0.12, "earningsQuarterlyGrowth": 0.08, "debtToEquity": 45.0, "currentRatio": 1.8,
            "quickRatio": 1.2, "dividendRate": 20.0, "trailingEps": 111.0, "bookValue": 890.0, "beta": 0.9, "heldPercentInsiders": 0.5, "heldPercentInstitutions": 0.3,
            "recommendationKey": "buy", "recommendationMean": 2.1, "targetMeanPrice": 2900.0, "targetHighPrice": 3300.0, "targetLowPrice": 2200.0, "numberOfAnalystOpinions": 28,
            "fullTimeEmployees": 120000, "website": "https://example.com", "longBusinessSummary": "A large diversified Indian company. " * 12}

def statements(t):
    yrs = pd.to_datetime(["2025-03-31", "2024-03-31", "2023-03-31", "2022-03-31"])        # newest first, like yfinance
    def df(rows): return pd.DataFrame(rows, index=yrs).T
    inc = df({"Total Revenue": [9.0e11, 8.2e11, 7.4e11, 6.5e11], "Gross Profit": [3.6e11, 3.2e11, 2.8e11, 2.5e11], "Net Income": [1.25e11, 1.1e11, 9.6e10, 8.0e10],
              "EBIT": [1.8e11, 1.6e11, 1.4e11, 1.2e11], "Interest Expense": [1.5e10, 1.6e10, 1.5e10, 1.4e10]})
    bal = df({"Total Assets": [1.4e12, 1.3e12, 1.2e12, 1.1e12], "Current Assets": [5e11, 4.6e11, 4.2e11, 3.9e11], "Current Liabilities": [2.7e11, 2.7e11, 2.6e11, 2.5e11],
              "Long Term Debt": [2.0e11, 2.2e11, 2.3e11, 2.4e11], "Total Debt": [3.0e11, 3.2e11, 3.3e11, 3.4e11], "Ordinary Shares Number": [6.7e9, 6.7e9, 6.7e9, 6.7e9],
              "Retained Earnings": [6e11, 5.3e11, 4.7e11, 4.1e11], "Total Liabilities Net Minority Interest": [7e11, 6.9e11, 6.8e11, 6.7e11], "Stockholders Equity": [7e11, 6.1e11, 5.2e11, 4.3e11]})
    cf = df({"Operating Cash Flow": [1.6e11, 1.4e11, 1.2e11, 1.0e11], "Free Cash Flow": [7e10, 5e10, 4e10, 3e10], "Capital Expenditure": [-9e10, -9e10, -8e10, -7e10]})
    q = pd.DataFrame({pd.Timestamp(d): [2.3e11 + i * 5e9, 3.2e10 + i * 1e9] for i, d in enumerate(["2025-12-31", "2025-09-30", "2025-06-30", "2025-03-31"][::-1])}, index=["Total Revenue", "Net Income"])
    return {"income": inc, "balance": bal, "cashflow": cf, "q_income": q[sorted(q.columns, reverse=True)]}

def batch(tickers, period, interval):
    frames = {t: make_hist(t, interval, period) for t in tickers}
    return pd.concat(frames, axis=1)                                # columns (ticker, field)

def news(t):
    return [{"content": {"title": "TCS shares surge after strong quarterly results beat estimates", "summary": "Profit jumps 12%.", "pubDate": "2026-12-04T05:10:00Z",
                         "provider": {"displayName": "Reuters"}, "canonicalUrl": {"url": "https://example.com/a"}}},
            {"title": "Brokerage downgrades stock on weak demand concerns", "publisher": "Mint", "link": "https://example.com/b", "providerPublishTime": 1764830000}]

def rss(title_prefix):
    items = "".join(f"<item><title>{title_prefix} {w}</title><link>https://example.com/{i}</link><pubDate>Fri, 04 Dec 2026 0{i}:30:00 +0530</pubDate><description>&lt;p&gt;desc {i}&lt;/p&gt;</description></item>"
                    for i, w in enumerate(["Sensex rallies 400 points as banks gain", "Nifty falls on global sell-off fears", "FIIs turn net buyers; market outlook positive", "Rupee slides against dollar"]))
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>{items}</channel></rss>'

NSE_EQ = "SYMBOL,NAME OF COMPANY, SERIES, DATE OF LISTING, PAID UP VALUE, MARKET LOT, ISIN NUMBER, FACE VALUE\n" + "\n".join(
    f"{s},{n},EQ,01-JAN-2000,1,1,INE{i:06d}01,1" for i, (s, n) in enumerate([("RELIANCE", "Reliance Industries Limited"), ("TCS", "Tata Consultancy Services Limited"), ("HDFCBANK", "HDFC Bank Limited"),
        ("INFY", "Infosys Limited"), ("ITC", "ITC Limited"), ("SBIN", "State Bank of India"), ("WIPRO", "Wipro Limited"), ("MARUTI", "Maruti Suzuki India Limited")] + [(f"SMALL{i}", f"Small Cap Co {i} Limited") for i in range(40)])) + "\nSME1,SME Co,SM,01-JAN-2020,1,1,INE999999999,1\n" + "x" * 200

def index_csv(syms):
    rows = [("Reliance Industries Ltd.", "Oil Gas & Consumable Fuels", "RELIANCE"), ("Tata Consultancy Services Ltd.", "Information Technology", "TCS"), ("HDFC Bank Ltd.", "Financial Services", "HDFCBANK"),
            ("Infosys Ltd.", "Information Technology", "INFY"), ("ITC Ltd.", "Fast Moving Consumer Goods", "ITC"), ("State Bank of India", "Financial Services", "SBIN"),
            ("Wipro Ltd.", "Information Technology", "WIPRO"), ("Maruti Suzuki India Ltd.", "Automobile and Auto Components", "MARUTI")]
    return "Company Name,Industry,Symbol,Series,ISIN Code\n" + "\n".join(f"{a},{b},{c},EQ,INE000" for a, b, c in rows) + "\n" + "#" * 200

def http_get(url, timeout=15, headers=None):
    if "EQUITY_L" in url: return NSE_EQ
    if "/indices/" in url: return index_csv(None)
    if "bseindia" in url: return json.dumps([{"SCRIP_CD": 500325, "Scrip_Name": "RELIANCE", "scrip_id": "RELIANCE", "Status": "Active", "INDUSTRY": "Refineries", "Issuer_Name": "Reliance Industries Ltd"},
                                              {"SCRIP_CD": 532540, "Scrip_Name": "TCS", "scrip_id": "TCS", "Status": "Active", "INDUSTRY": "IT", "Issuer_Name": "Tata Consultancy Services Ltd"}] * 1 + [{"SCRIP_CD": 500000 + i, "scrip_id": f"BSE{i}", "INDUSTRY": "Other", "Issuer_Name": f"BSE Co {i}", "Scrip_Name": f"B{i}"} for i in range(20)])
    if "google" in url: return rss("Google:")
    if "rss" in url or "feed" in url or "xml" in url or "cms" in url: return rss("Feed:")
    raise RuntimeError("blocked " + url)

def install(tmpdir=None):
    D._yf_history, D._yf_fast, D._yf_info, D._yf_statements = make_hist, fast, info, statements
    D._yf_news, D._yf_batch, D._http_get = news, batch, http_get
    D._yf_search = lambda q: [{"symbol": "TATAMOTORS.NS", "longname": "Tata Motors Limited"}, {"symbol": "TATAMOTORS.BO", "shortname": "TATA MOTORS"}, {"symbol": "TSLA", "shortname": "Tesla"}]
    U.CACHE_DIR = __import__("pathlib").Path(tmpdir or tempfile.mkdtemp())
