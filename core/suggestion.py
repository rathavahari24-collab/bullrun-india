"""Combines technical, fundamental, ML, news and market-trend signals into one actionable suggestion."""
import numpy as np

WEIGHTS = {"Technical": 0.45, "AI model": 0.20, "Fundamental": 0.20, "News": 0.10, "Market trend": 0.05}
ACTIONS = [(70, "STRONG BUY", "#00c087"), (58, "BUY", "#34d399"), (42, "HOLD / WAIT", "#ffb020"),
           (30, "SELL / AVOID", "#fb7185"), (-1, "STRONG SELL", "#ff5252")]


def action_for(score):
    for th, name, col in ACTIONS:
        if score >= th:
            return name, col
    return "STRONG SELL", "#ff5252"


def build_suggestion(tech, fund, ml, news_score, market_score, daily_ind, info, horizon_label):
    comps = {"Technical": tech["score"]}
    comps["AI model"] = ml["prob_up"] * 100 if ml and ml.get("ok") else None
    comps["Fundamental"] = fund["overall"] if fund else None
    comps["News"] = news_score
    comps["Market trend"] = market_score
    used = {k: v for k, v in comps.items() if v is not None}
    tw = sum(WEIGHTS[k] for k in used)
    score = sum(WEIGHTS[k] * v for k, v in used.items()) / tw
    action, color = action_for(score)
    spread = float(np.std(list(used.values()))) if len(used) > 1 else 25.0
    confidence = float(np.clip(95 - 1.6 * spread - (6 - len(used)) * 3, 25, 95))

    # ---- reasons
    t = tech["table"]
    bull, bear, risks = [], [], []
    if len(t):
        pick = lambda sig, n: t[t["Signal"] == sig].head(n)
        ma = t[t["Group"] == "Moving Averages"]
        nb, ns = (ma["Signal"] == "Buy").sum(), (ma["Signal"] == "Sell").sum()
        if nb + ns:
            (bull if nb >= ns else bear).append(f"{max(nb, ns)} of {nb + ns} moving-average / trend signals are {'bullish' if nb >= ns else 'bearish'}.")
        for _, r in t[(t["Group"] != "Moving Averages") & (t["Signal"] == "Buy")].head(4).iterrows():
            bull.append(f"{r['Indicator']} = {r['Value']}: {r['What it means'].split('.')[0]}.")
        for _, r in t[(t["Group"] != "Moving Averages") & (t["Signal"] == "Sell")].head(4).iterrows():
            bear.append(f"{r['Indicator']} = {r['Value']}: {r['What it means'].split('.')[0]}.")
    if ml and ml.get("ok"):
        p = ml["prob_up"]
        (bull if p >= 0.55 else bear if p <= 0.45 else []).append(
            f"AI model gives a {p:.0%} chance of a higher close after {ml['horizon']} bars "
            f"(hold-out accuracy {ml['accuracy']:.0%} vs {ml['baseline']:.0%} for always guessing the common outcome).")
    if fund and fund["overall"] is not None:
        (bull if fund["overall"] >= 55 else bear if fund["overall"] < 42 else []).append(
            f"Fundamental score {fund['overall']:.0f}/100 ({fund['label']}).")
        pio = fund["piotroski"]
        if pio["available"] >= 5:
            (bull if pio["score"] >= 7 else bear if pio["score"] <= 3 else []).append(f"Piotroski F-score {pio['score']}/{pio['available']}.")
    if news_score is not None:
        (bull if news_score >= 58 else bear if news_score <= 42 else []).append(f"Recent news tone is {'positive' if news_score >= 58 else 'negative'}.")
    if market_score is not None:
        (bull if market_score >= 58 else bear if market_score <= 42 else []).append(
            f"Broad market (NIFTY 50) technical trend is {'supportive' if market_score >= 58 else 'weak'}.")

    # ---- risk flags
    r = daily_ind.iloc[-1] if daily_ind is not None and len(daily_ind) else None
    if r is not None:
        if r.get("ATR_PCT", 0) and r["ATR_PCT"] > 4:
            risks.append(f"High volatility: average daily range is about {r['ATR_PCT']:.1f}% of price. Use smaller position size.")
        if r.get("RSI_14", 50) > 75:
            risks.append("RSI above 75: very overbought. Buying here has a poor risk/reward; wait for a pullback.")
        if r.get("RSI_14", 50) < 25:
            risks.append("RSI below 25: very oversold. Bounces are common but falling-knife risk is high; wait for confirmation.")
        if r.get("VOL_AVG20") is not None and r["VOL_AVG20"] and r["VOL_AVG20"] < 50000:
            risks.append("Low traded volume: it may be hard to enter or exit at your price (liquidity risk).")
        hi52 = daily_ind["High"].tail(252).max()
        if hi52 and r["Close"] >= 0.97 * hi52:
            risks.append("Trading within 3% of its 52-week high: could break out or meet strong resistance.")
    if fund and fund["overall"] is not None and fund["overall"] < 40:
        risks.append("Weak fundamentals: suitable at most for very short-term trades, not for holding.")
    if info.get("debtToEquity") and info["debtToEquity"] > 200 and not (fund and fund["is_financial"]):
        risks.append("High debt compared with equity.")
    if ml and ml.get("ok") and ml.get("edge", 0) < 0.01:
        risks.append("The AI model's hold-out accuracy is no better than guessing for this stock, so its vote deserves little trust.")

    overbought = r is not None and r.get("RSI_14", 50) > 75
    note = None
    if action in ("STRONG BUY", "BUY") and overbought:
        note = "Wait for a pullback before entering: the stock is already stretched."
    return {"score": round(float(score), 1), "action": action, "color": color, "confidence": round(confidence),
            "components": comps, "weights": WEIGHTS, "bullish": bull, "bearish": bear, "risks": risks,
            "horizon": horizon_label, "note": note}
