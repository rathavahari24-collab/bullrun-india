"""Turns indicator values into Buy / Sell / Neutral readings, an overall technical rating and a trade plan."""
import numpy as np
import pandas as pd

LABELS = [(0.5, "Strong Buy"), (0.1, "Buy"), (-0.1, "Neutral"), (-0.5, "Sell"), (-9, "Strong Sell")]
GROUPS = ["Moving Averages", "Oscillators", "Volume & Flow"]
WEIGHTS = {"Moving Averages": 0.45, "Oscillators": 0.40, "Volume & Flow": 0.15}

EXPLAIN = {
    "SMA/EMA": "Price above a moving average = uptrend for that period; below = downtrend. Shorter averages react faster.",
    "VWAP": "Volume-weighted average price. Institutions use it as the 'fair price' of the day: above is bullish.",
    "Supertrend": "ATR-based trend line. Green/up = bullish trend, red/down = bearish trend.",
    "Parabolic SAR": "Trailing stop dots. Dots below price = uptrend; above = downtrend.",
    "Ichimoku": "Price above the cloud = bullish, below = bearish, inside = no clear trend.",
    "RSI": "Momentum from 0-100. Below 30 = oversold (bounce likely), above 70 = overbought (pullback risk).",
    "Stochastic": "Where the close sits in the recent range. <20 oversold, >80 overbought; %K crossing %D gives timing.",
    "Stoch RSI": "Stochastic applied to RSI: a faster, more sensitive overbought/oversold gauge.",
    "MACD": "Difference of two EMAs. MACD above its signal line = bullish momentum.",
    "CCI": "Distance of price from its average. Below -100 oversold, above +100 overbought.",
    "ADX / DI": "ADX measures trend strength (>20 trending, >40 very strong). +DI above -DI = buyers in control.",
    "Williams %R": "Like Stochastic inverted. Below -80 oversold, above -20 overbought.",
    "ROC": "Percentage price change over 12 bars: positive = upward momentum.",
    "Momentum": "Price now minus price 10 bars ago.",
    "MFI": "Volume-weighted RSI (money flow). <20 oversold, >80 overbought.",
    "Bollinger %B": "Position inside Bollinger Bands. Near 0 = at lower band (cheap short-term), near 1 = upper band.",
    "OBV": "On-Balance Volume. OBV above its average = volume flowing into the stock.",
    "CMF": "Chaikin Money Flow. Above +0.05 = accumulation (buying), below -0.05 = distribution (selling).",
    "Volume surge": "Volume well above average on a green candle = strong demand; on a red candle = strong supply.",
}


def label_from_w(w):
    for th, name in LABELS:
        if w >= th:
            return name
    return "Strong Sell"


def _name(s):
    return {1: "Buy", -1: "Sell", 0: "Neutral"}[int(s)]


def technical_rating(d):
    """d: frame from add_indicators. Returns dict with readings table, group scores, overall score/label."""
    r = d.iloc[-1]
    prev = d.iloc[-2] if len(d) > 1 else r
    c = float(r["Close"])
    rows = []

    def add(group, name, value, s, note, key):
        rows.append({"Group": group, "Indicator": name, "Value": value, "Signal": _name(s), "_s": int(s),
                     "What it means": EXPLAIN.get(key, note)})

    ok = lambda x: x is not None and not (isinstance(x, float) and np.isnan(x))
    # ---- moving averages & trend
    for n in (5, 10, 20, 50, 100, 200):
        for kind in ("SMA", "EMA"):
            m = r.get(f"{kind}_{n}")
            if ok(m):
                add("Moving Averages", f"{kind} {n}", f"{m:,.2f}", 1 if c > m else -1, "", "SMA/EMA")
    if ok(r.get("VWAP")):
        add("Moving Averages", "VWAP", f"{r['VWAP']:,.2f}", 1 if c > r["VWAP"] else -1, "", "VWAP")
    if ok(r.get("ST")):
        add("Moving Averages", "Supertrend (10,3)", f"{r['ST']:,.2f}", int(r["ST_DIR"]), "", "Supertrend")
    if ok(r.get("PSAR")):
        add("Moving Averages", "Parabolic SAR", f"{r['PSAR']:,.2f}", int(r["PSAR_DIR"]), "", "Parabolic SAR")
    if ok(r.get("ICH_A")) and ok(r.get("ICH_B")):
        top, bot = max(r["ICH_A"], r["ICH_B"]), min(r["ICH_A"], r["ICH_B"])
        s = 1 if c > top else -1 if c < bot else 0
        add("Moving Averages", "Ichimoku cloud", f"{bot:,.1f} - {top:,.1f}", s, "", "Ichimoku")
    # ---- oscillators
    x = r.get("RSI_14")
    if ok(x):
        s = 1 if x < 30 else -1 if x > 70 else 0
        add("Oscillators", "RSI (14)", f"{x:.1f}", s, "", "RSI")
    k, dd = r.get("STOCH_K"), r.get("STOCH_D")
    if ok(k) and ok(dd):
        s = 1 if (k < 20 and k > dd) else -1 if (k > 80 and k < dd) else 0
        add("Oscillators", "Stochastic %K (14,3)", f"{k:.1f}", s, "", "Stochastic")
    k = r.get("STOCHRSI_K")
    if ok(k):
        add("Oscillators", "Stochastic RSI", f"{k:.1f}", 1 if k < 20 else -1 if k > 80 else 0, "", "Stoch RSI")
    if ok(r.get("MACD")) and ok(r.get("MACD_SIGNAL")):
        add("Oscillators", "MACD (12,26,9)", f"{r['MACD']:.3f}", 1 if r["MACD"] > r["MACD_SIGNAL"] else -1, "", "MACD")
    x = r.get("CCI_20")
    if ok(x):
        pc = prev.get("CCI_20")
        s = 1 if (x < -100 and x > pc) else -1 if (x > 100 and x < pc) else 0
        add("Oscillators", "CCI (20)", f"{x:.1f}", s, "", "CCI")
    if ok(r.get("ADX")):
        s = 1 if (r["ADX"] > 20 and r["PDI"] > r["MDI"]) else -1 if (r["ADX"] > 20 and r["MDI"] > r["PDI"]) else 0
        add("Oscillators", "ADX (14) / DI", f"{r['ADX']:.1f}", s, "", "ADX / DI")
    x = r.get("WILLR_14")
    if ok(x):
        add("Oscillators", "Williams %R", f"{x:.1f}", 1 if x < -80 else -1 if x > -20 else 0, "", "Williams %R")
    x = r.get("ROC_12")
    if ok(x):
        add("Oscillators", "Rate of change (12)", f"{x:.2f}%", 1 if x > 0 else -1 if x < 0 else 0, "", "ROC")
    x = r.get("MOM_10")
    if ok(x):
        add("Oscillators", "Momentum (10)", f"{x:.2f}", 1 if x > 0 else -1 if x < 0 else 0, "", "Momentum")
    x = r.get("MFI_14")
    if ok(x):
        add("Oscillators", "Money Flow Index", f"{x:.1f}", 1 if x < 20 else -1 if x > 80 else 0, "", "MFI")
    x = r.get("BB_PCT")
    if ok(x):
        add("Oscillators", "Bollinger %B", f"{x:.2f}", 1 if x < 0.05 else -1 if x > 0.95 else 0, "", "Bollinger %B")
    # ---- volume & flow
    if ok(r.get("OBV")) and ok(r.get("OBV_EMA20")):
        add("Volume & Flow", "On-Balance Volume", f"{r['OBV']:,.0f}", 1 if r["OBV"] > r["OBV_EMA20"] else -1, "", "OBV")
    x = r.get("CMF_20")
    if ok(x):
        add("Volume & Flow", "Chaikin Money Flow", f"{x:.3f}", 1 if x > 0.05 else -1 if x < -0.05 else 0, "", "CMF")
    rv = r.get("REL_VOL")
    if ok(rv):
        green = r["Close"] >= r["Open"]
        s = (1 if green else -1) if rv >= 1.5 else 0
        add("Volume & Flow", "Volume surge (x avg)", f"{rv:.2f}x", s, "", "Volume surge")

    table = pd.DataFrame(rows)
    g = {}
    for grp in GROUPS:
        sub = table[table["Group"] == grp]["_s"] if len(table) else pd.Series(dtype=int)
        n = len(sub)
        g[grp] = {"buy": int((sub > 0).sum()), "sell": int((sub < 0).sum()), "neutral": int((sub == 0).sum()),
                  "w": float(sub.mean()) if n else None}
    parts = {k: v["w"] for k, v in g.items() if v["w"] is not None}
    tw = sum(WEIGHTS[k] for k in parts)
    w = sum(WEIGHTS[k] * v for k, v in parts.items()) / tw if tw else 0.0
    return {"table": table.drop(columns="_s") if len(table) else table, "groups": g, "w": w,
            "score": round((w + 1) * 50, 1), "label": label_from_w(w),
            "buy": int((table["_s"] > 0).sum()) if len(table) else 0,
            "sell": int((table["_s"] < 0).sum()) if len(table) else 0,
            "neutral": int((table["_s"] == 0).sum()) if len(table) else 0}


def trend_context(d):
    """Short list of trend facts used on dashboards (golden cross etc.)."""
    r = d.iloc[-1]
    facts = {}
    for n in (20, 50, 200):
        m = r.get(f"SMA_{n}")
        facts[f"above_sma{n}"] = bool(pd.notna(m) and r["Close"] > m)
    s50, s200 = d["SMA_50"], d["SMA_200"]
    cross = (s50 > s200).astype(float).diff()
    recent = cross.tail(10)
    facts["golden_cross_recent"] = bool((recent == 1).any())
    facts["death_cross_recent"] = bool((recent == -1).any())
    facts["sma50_gt_sma200"] = bool(pd.notna(s50.iloc[-1]) and pd.notna(s200.iloc[-1]) and s50.iloc[-1] > s200.iloc[-1])
    m_hist = (d["MACD"] > d["MACD_SIGNAL"]).astype(float).diff().tail(3)
    facts["macd_bull_cross"] = bool((m_hist == 1).any())
    facts["macd_bear_cross"] = bool((m_hist == -1).any())
    facts["squeeze"] = bool(pd.notna(r.get("BB_UP")) and pd.notna(r.get("KC_UP")) and r["BB_UP"] < r["KC_UP"] and r["BB_LOW"] > r["KC_LOW"])
    adx = r.get("ADX")
    facts["trend_strength"] = ("No data" if pd.isna(adx) else "Very strong" if adx > 40 else "Strong" if adx > 25
                               else "Developing" if adx > 20 else "Weak / sideways")
    return facts


def trade_plan(d, direction, support=None, resistance=None, atr_mult=1.5):
    """ATR-based entry / stop-loss / targets. direction: +1 long idea, -1 exit/short idea."""
    price = float(d["Close"].iloc[-1])
    a = float(d["ATR_14"].iloc[-1]) if pd.notna(d["ATR_14"].iloc[-1]) else price * 0.02
    risk = atr_mult * a
    if direction >= 0:
        stop = price - risk
        if support is not None and price - 3 * a < support < price:       # tuck the stop just under a nearby support
            stop = max(stop, support - 0.25 * a)
        stop = min(stop, price - 0.5 * a)
        risk = price - stop
        t1, t2, t3 = price + 1.5 * risk, price + 2.5 * risk, price + 4 * risk
        side = "LONG"
    else:
        stop = price + risk
        if resistance is not None and price < resistance < price + 3 * a:
            stop = min(stop, resistance + 0.25 * a)
        stop = max(stop, price + 0.5 * a)
        risk = stop - price
        t1, t2, t3 = price - 1.5 * risk, price - 2.5 * risk, price - 4 * risk
        side = "SHORT / EXIT"
    return {"side": side, "entry": price, "stop": stop, "risk_per_share": risk, "atr": a,
            "targets": [t1, t2, t3], "rr": [1.5, 2.5, 4.0]}
