"""Fundamental analysis: ratio scoring by category, growth from statements, Piotroski F-score, Altman Z, Graham number."""
import numpy as np
import pandas as pd

FINANCIAL_SECTORS = ("financial", "bank", "insurance", "nbfc")


def num(x):
    try:
        v = float(x)
        return None if np.isnan(v) or np.isinf(v) else v
    except (TypeError, ValueError):
        return None


def fmt_inr(x):
    """Indian style money: crore / lakh crore."""
    v = num(x)
    if v is None:
        return "NA"
    a = abs(v)
    if a >= 1e12:
        return f"₹{v / 1e12:,.2f} L Cr"
    if a >= 1e7:
        return f"₹{v / 1e7:,.0f} Cr"
    if a >= 1e5:
        return f"₹{v / 1e5:,.2f} L"
    return f"₹{v:,.2f}"


# ------------------------------------------------------------------ statement helpers
def srow(df, names, col=0):
    """Value of the first matching row label at column `col` (0 = latest year)."""
    if df is None or len(df) == 0:
        return None
    for n in names:
        if n in df.index:
            s = df.loc[n]
            if isinstance(s, pd.DataFrame):
                s = s.iloc[0]
            if col < len(s):
                return num(s.iloc[col])
    return None


def sseries(df, names):
    """Series (oldest -> newest) for the first matching row label."""
    if df is None or len(df) == 0:
        return pd.Series(dtype=float)
    for n in names:
        if n in df.index:
            s = df.loc[n]
            if isinstance(s, pd.DataFrame):
                s = s.iloc[0]
            s = pd.to_numeric(s, errors="coerce").dropna()
            s.index = pd.to_datetime(s.index)
            return s.sort_index()
    return pd.Series(dtype=float)


REV = ["Total Revenue", "Operating Revenue", "Revenue"]
NI = ["Net Income", "Net Income Common Stockholders", "Net Income From Continuing Operation Net Minority Interest"]
OCF = ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities", "Total Cash From Operating Activities"]
FCF = ["Free Cash Flow"]
CAPEX = ["Capital Expenditure", "Purchase Of PPE"]
TA = ["Total Assets"]
CA = ["Current Assets", "Total Current Assets"]
CL = ["Current Liabilities", "Total Current Liabilities"]
LTD = ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"]
TD = ["Total Debt"]
GP = ["Gross Profit"]
EBIT = ["EBIT", "Operating Income"]
INT = ["Interest Expense", "Interest Expense Non Operating"]
SHARES = ["Ordinary Shares Number", "Share Issued"]
RE = ["Retained Earnings"]
TL = ["Total Liabilities Net Minority Interest", "Total Liabilities"]
EQUITY = ["Stockholders Equity", "Total Equity Gross Minority Interest", "Common Stock Equity"]


def cagr(series, years=None):
    s = series.dropna()
    if len(s) < 2:
        return None
    first, last, n = s.iloc[0], s.iloc[-1], len(s) - 1
    if first <= 0 or last <= 0:
        return None
    return (last / first) ** (1 / n) - 1


def piotroski(stm):
    inc, bal, cf = stm.get("income"), stm.get("balance"), stm.get("cashflow")
    tests = []

    def ratio(a, b):
        return None if a is None or b in (None, 0) else a / b

    ni0, ni1 = srow(inc, NI, 0), srow(inc, NI, 1)
    ta0, ta1 = srow(bal, TA, 0), srow(bal, TA, 1)
    cfo0 = srow(cf, OCF, 0)
    roa0, roa1 = ratio(ni0, ta0), ratio(ni1, ta1)
    tests.append(("Positive return on assets", None if roa0 is None else roa0 > 0))
    tests.append(("Positive operating cash flow", None if cfo0 is None else cfo0 > 0))
    tests.append(("Return on assets improving", None if roa0 is None or roa1 is None else roa0 > roa1))
    tests.append(("Cash flow exceeds net income (earnings quality)", None if cfo0 is None or ni0 is None else cfo0 > ni0))
    d0 = srow(bal, LTD, 0) if srow(bal, LTD, 0) is not None else srow(bal, TD, 0)
    d1 = srow(bal, LTD, 1) if srow(bal, LTD, 1) is not None else srow(bal, TD, 1)
    lev0, lev1 = ratio(d0, ta0), ratio(d1, ta1)
    tests.append(("Leverage falling", None if lev0 is None or lev1 is None else lev0 < lev1))
    cr0, cr1 = ratio(srow(bal, CA, 0), srow(bal, CL, 0)), ratio(srow(bal, CA, 1), srow(bal, CL, 1))
    tests.append(("Current ratio improving", None if cr0 is None or cr1 is None else cr0 > cr1))
    sh0, sh1 = srow(bal, SHARES, 0), srow(bal, SHARES, 1)
    tests.append(("No new shares issued", None if sh0 is None or sh1 is None else sh0 <= sh1 * 1.005))
    rev0, rev1 = srow(inc, REV, 0), srow(inc, REV, 1)
    gm0, gm1 = ratio(srow(inc, GP, 0), rev0), ratio(srow(inc, GP, 1), rev1)
    tests.append(("Gross margin improving", None if gm0 is None or gm1 is None else gm0 > gm1))
    at0, at1 = ratio(rev0, ta0), ratio(rev1, ta1)
    tests.append(("Asset turnover improving", None if at0 is None or at1 is None else at0 > at1))
    avail = [t for t in tests if t[1] is not None]
    score = sum(1 for t in avail if t[1])
    return {"score": score, "available": len(avail), "tests": tests}


def altman_z(stm, info):
    inc, bal = stm.get("income"), stm.get("balance")
    ta = srow(bal, TA)
    if not ta:
        return None
    wc = None
    ca, cl = srow(bal, CA), srow(bal, CL)
    if ca is not None and cl is not None:
        wc = ca - cl
    re_, ebit, sales, tl = srow(bal, RE), srow(inc, EBIT), srow(inc, REV), srow(bal, TL)
    mve = num(info.get("marketCap"))
    if None in (wc, re_, ebit, sales, tl, mve) or not tl:
        return None
    z = 1.2 * wc / ta + 1.4 * re_ / ta + 3.3 * ebit / ta + 0.6 * mve / tl + 1.0 * sales / ta
    zone = "Safe zone" if z > 2.99 else "Grey zone" if z > 1.81 else "Distress zone"
    return {"z": z, "zone": zone}


def graham_number(info):
    eps, bv = num(info.get("trailingEps")), num(info.get("bookValue"))
    if eps and bv and eps > 0 and bv > 0:
        return float(np.sqrt(22.5 * eps * bv))
    return None


# ------------------------------------------------------------------ rule table
# (category, label, key, kind, good_fn, bad_fn, note)
def _pct(v):
    return v * 100


RULES = [
    ("Valuation", "P/E (trailing)", "trailingPE", "x", lambda v: 0 < v < 25, lambda v: v <= 0 or v > 45, "Price paid per rupee of profit. Compare within the sector."),
    ("Valuation", "P/E (forward)", "forwardPE", "x", lambda v: 0 < v < 22, lambda v: v <= 0 or v > 40, "P/E on expected earnings."),
    ("Valuation", "Price / Book", "priceToBook", "x", lambda v: 0 < v < 3, lambda v: v > 7, "Price versus accounting net worth."),
    ("Valuation", "Price / Sales", "priceToSalesTrailing12Months", "x", lambda v: 0 < v < 3, lambda v: v > 10, "Price versus revenue."),
    ("Valuation", "PEG ratio", "trailingPegRatio", "x", lambda v: 0 < v < 1.5, lambda v: v > 3 or v < 0, "P/E relative to growth. Below 1.5 is reasonable."),
    ("Valuation", "EV / EBITDA", "enterpriseToEbitda", "x", lambda v: 0 < v < 14, lambda v: v > 25 or v < 0, "Company value versus operating profit."),
    ("Profitability", "Return on equity", "returnOnEquity", "%", lambda v: v > 0.15, lambda v: v < 0.08, "Profit generated on shareholders' money. Above 15% is strong."),
    ("Profitability", "Return on assets", "returnOnAssets", "%", lambda v: v > 0.07, lambda v: v < 0.02, "Profit generated on total assets."),
    ("Profitability", "Net profit margin", "profitMargins", "%", lambda v: v > 0.10, lambda v: v < 0.03, "Profit kept from each rupee of sales."),
    ("Profitability", "Operating margin", "operatingMargins", "%", lambda v: v > 0.15, lambda v: v < 0.05, "Profit from core business."),
    ("Profitability", "Gross margin", "grossMargins", "%", lambda v: v > 0.35, lambda v: v < 0.15, "Pricing power."),
    ("Growth", "Revenue growth (YoY)", "revenueGrowth", "%", lambda v: v > 0.10, lambda v: v < 0, "Sales growth."),
    ("Growth", "Earnings growth (YoY)", "earningsGrowth", "%", lambda v: v > 0.10, lambda v: v < 0, "Profit growth."),
    ("Growth", "Quarterly earnings growth", "earningsQuarterlyGrowth", "%", lambda v: v > 0.10, lambda v: v < 0, "Latest quarter profit growth."),
    ("Financial Health", "Debt / Equity (%)", "debtToEquity", "num", lambda v: v < 100, lambda v: v > 200, "Borrowings versus equity. Not meaningful for banks/NBFCs."),
    ("Financial Health", "Current ratio", "currentRatio", "x", lambda v: v > 1.5, lambda v: v < 1.0, "Ability to pay short-term dues."),
    ("Financial Health", "Quick ratio", "quickRatio", "x", lambda v: v > 1.0, lambda v: v < 0.6, "Liquidity excluding inventory."),
]
BANK_SKIP = {"Debt / Equity (%)", "Current ratio", "Quick ratio", "Gross margin", "Operating margin", "EV / EBITDA", "Price / Sales"}


def _fmt(v, kind):
    if v is None:
        return "NA"
    return f"{v * 100:.1f}%" if kind == "%" else f"{v:.2f}x" if kind == "x" else f"{v:,.1f}"


def dividend_yield(info):
    rate, price = num(info.get("dividendRate")), num(info.get("currentPrice") or info.get("regularMarketPrice"))
    if rate is not None and price:
        return rate / price
    y = num(info.get("dividendYield"))
    if y is None:
        return None
    return y / 100 if y > 0.2 else y


def analyst_view(info):
    return {"key": info.get("recommendationKey"), "mean": num(info.get("recommendationMean")),
            "target_mean": num(info.get("targetMeanPrice")), "target_high": num(info.get("targetHighPrice")),
            "target_low": num(info.get("targetLowPrice")), "n": num(info.get("numberOfAnalystOpinions"))}


def fundamental_report(info, stm, price=None):
    sector = (info.get("sector") or "").lower()
    is_fin = any(k in sector for k in FINANCIAL_SECTORS) or any(k in (info.get("industry") or "").lower() for k in ("bank", "insurance", "credit"))
    price = price or num(info.get("currentPrice") or info.get("regularMarketPrice"))
    rows, cat_pts = [], {}
    for cat, label, key, kind, good, bad, note in RULES:
        if is_fin and label in BANK_SKIP:
            continue
        v = num(info.get(key))
        if v is None:
            rows.append({"Category": cat, "Metric": label, "Value": "NA", "Rating": "NA", "Why it matters": note, "_raw": None})
            continue
        p = 1 if good(v) else -1 if bad(v) else 0
        cat_pts.setdefault(cat, []).append(p)
        rows.append({"Category": cat, "Metric": label, "Value": _fmt(v, kind), "Rating": {1: "Good", 0: "Average", -1: "Weak"}[p],
                     "Why it matters": note, "_raw": v})
    pio = piotroski(stm)
    if pio["available"] >= 5:
        cat_pts.setdefault("Quality", []).append(1 if pio["score"] >= 7 else -1 if pio["score"] <= 3 else 0)
    # statement growth (3-year CAGR)
    rev_s, ni_s = sseries(stm.get("income"), REV), sseries(stm.get("income"), NI)
    rev_cagr, ni_cagr = cagr(rev_s), cagr(ni_s)
    for lab, g, thr in (("Revenue CAGR (annual statements)", rev_cagr, 0.10), ("Net profit CAGR (annual statements)", ni_cagr, 0.10)):
        if g is not None:
            p = 1 if g > thr else -1 if g < 0 else 0
            cat_pts.setdefault("Growth", []).append(p)
            rows.append({"Category": "Growth", "Metric": lab, "Value": f"{g * 100:.1f}%", "Rating": {1: "Good", 0: "Average", -1: "Weak"}[p],
                         "Why it matters": "Compounded yearly growth over the available years.", "_raw": g})
    # interest coverage
    ebit, intr = srow(stm.get("income"), EBIT), srow(stm.get("income"), INT)
    icr = (ebit / abs(intr)) if (ebit is not None and intr not in (None, 0)) else None
    if icr is not None and not is_fin:
        p = 1 if icr > 4 else -1 if icr < 1.5 else 0
        cat_pts.setdefault("Financial Health", []).append(p)
        rows.append({"Category": "Financial Health", "Metric": "Interest coverage", "Value": f"{icr:.1f}x", "Rating": {1: "Good", 0: "Average", -1: "Weak"}[p],
                     "Why it matters": "Operating profit divided by interest cost. Above 4x is comfortable.", "_raw": icr})
    # free cash flow yield
    fcf = srow(stm.get("cashflow"), FCF)
    mcap = num(info.get("marketCap"))
    fcf_yield = fcf / mcap if (fcf is not None and mcap) else None
    if fcf_yield is not None:
        p = 1 if fcf_yield > 0.04 else -1 if fcf_yield < 0 else 0
        cat_pts.setdefault("Cash Flow", []).append(p)
        rows.append({"Category": "Cash Flow", "Metric": "Free cash flow yield", "Value": f"{fcf_yield * 100:.1f}%", "Rating": {1: "Good", 0: "Average", -1: "Weak"}[p],
                     "Why it matters": "Free cash flow divided by market cap. Positive and rising is healthy.", "_raw": fcf_yield})
    # analysts
    an = analyst_view(info)
    if an["target_mean"] and price:
        up = an["target_mean"] / price - 1
        cat_pts.setdefault("Analysts", []).append(1 if up > 0.10 else -1 if up < -0.05 else 0)
    # graham
    gn = graham_number(info)
    if gn and price:
        cat_pts.setdefault("Valuation", []).append(1 if price < gn else -1 if price > 1.8 * gn else 0)

    weights = {"Valuation": 0.25, "Profitability": 0.25, "Growth": 0.20, "Financial Health": 0.15, "Cash Flow": 0.05, "Quality": 0.05, "Analysts": 0.05}
    cat_scores = {c: round((np.mean(v) + 1) * 50, 1) for c, v in cat_pts.items() if len(v)}
    tw = sum(weights[c] for c in cat_scores)
    overall = round(sum(weights[c] * s for c, s in cat_scores.items()) / tw, 1) if tw else None
    label = (None if overall is None else "Fundamentally Strong" if overall >= 68 else "Good" if overall >= 55
             else "Average" if overall >= 42 else "Weak" if overall >= 30 else "Poor")
    flags = []
    if is_fin:
        flags.append("Financial company: debt/equity and current ratio are not used (they are not meaningful for lenders).")
    if overall is None:
        flags.append("Yahoo Finance returned no fundamental ratios for this ticker.")
    table = pd.DataFrame(rows)
    return {"table": table, "category_scores": cat_scores, "overall": overall, "label": label, "piotroski": pio,
            "altman": None if is_fin else altman_z(stm, info), "graham": gn, "analyst": an, "flags": flags,
            "dividend_yield": dividend_yield(info), "is_financial": is_fin, "rev_cagr": rev_cagr, "ni_cagr": ni_cagr,
            "icr": icr, "fcf_yield": fcf_yield}
