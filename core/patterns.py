"""Candlestick pattern detection (vectorised)."""
import numpy as np
import pandas as pd

# name -> (bias, plain-English meaning)
PATTERN_INFO = {
    "Doji": (0, "Indecision: buyers and sellers are balanced. Often precedes a reversal after a strong move."),
    "Hammer": (1, "Long lower shadow after a fall: sellers pushed price down but buyers recovered it."),
    "Shooting Star": (-1, "Long upper shadow after a rise: buyers failed to hold the highs."),
    "Bullish Engulfing": (1, "A green candle fully covers the previous red one: buyers have taken control."),
    "Bearish Engulfing": (-1, "A red candle fully covers the previous green one: sellers have taken control."),
    "Piercing Line": (1, "Green candle closes above the middle of the prior red candle: bullish reversal hint."),
    "Dark Cloud Cover": (-1, "Red candle closes below the middle of the prior green candle: bearish reversal hint."),
    "Bullish Harami": (1, "Small green candle inside a large red one: selling pressure is fading."),
    "Bearish Harami": (-1, "Small red candle inside a large green one: buying pressure is fading."),
    "Morning Star": (1, "Three-candle bullish reversal: big red, small indecision candle, big green."),
    "Evening Star": (-1, "Three-candle bearish reversal: big green, small indecision candle, big red."),
    "Three White Soldiers": (1, "Three strong green candles in a row: persistent buying."),
    "Three Black Crows": (-1, "Three strong red candles in a row: persistent selling."),
    "Bullish Marubozu": (1, "Long green candle with almost no shadows: strong buying all session."),
    "Bearish Marubozu": (-1, "Long red candle with almost no shadows: strong selling all session."),
}


def detect_patterns(df):
    o, h, l, c = df["Open"], df["High"], df["Low"], df["Close"]
    body, rng = (c - o).abs(), (h - l).replace(0, np.nan)
    upper, lower = h - np.maximum(o, c), np.minimum(o, c) - l
    green, red = c > o, c < o
    down = c < c.rolling(10).mean()
    up = c > c.rolling(10).mean()
    po, pc, pb = o.shift(), c.shift(), body.shift()
    pgreen, pred = green.shift(fill_value=False), red.shift(fill_value=False)
    out = pd.DataFrame(index=df.index)
    out["Doji"] = body <= 0.1 * rng
    out["Hammer"] = (lower >= 2 * body) & (upper <= 0.35 * body.clip(lower=1e-9) + 0.05 * rng) & (body > 0) & down
    out["Shooting Star"] = (upper >= 2 * body) & (lower <= 0.35 * body.clip(lower=1e-9) + 0.05 * rng) & (body > 0) & up
    out["Bullish Engulfing"] = pred & green & (c >= po) & (o <= pc) & (body > pb)
    out["Bearish Engulfing"] = pgreen & red & (o >= pc) & (c <= po) & (body > pb)
    mid_prev = (po + pc) / 2
    out["Piercing Line"] = pred & green & (o < pc) & (c > mid_prev) & (c < po)
    out["Dark Cloud Cover"] = pgreen & red & (o > pc) & (c < mid_prev) & (c > po)
    out["Bullish Harami"] = pred & green & (o > pc) & (c < po) & (body < pb)
    out["Bearish Harami"] = pgreen & red & (o < pc) & (c > po) & (body < pb)
    b1, b2 = body.shift(1), body.shift(2)
    out["Morning Star"] = (red.shift(2, fill_value=False) & (b1 < 0.35 * b2) & green & (c > (o.shift(2) + c.shift(2)) / 2))
    out["Evening Star"] = (green.shift(2, fill_value=False) & (b1 < 0.35 * b2) & red & (c < (o.shift(2) + c.shift(2)) / 2))
    g3 = green & green.shift(fill_value=False) & green.shift(2, fill_value=False)
    r3 = red & red.shift(fill_value=False) & red.shift(2, fill_value=False)
    out["Three White Soldiers"] = g3 & (c > pc) & (pc > c.shift(2)) & (o > po) & (o < pc)
    out["Three Black Crows"] = r3 & (c < pc) & (pc < c.shift(2)) & (o < po) & (o > pc)
    out["Bullish Marubozu"] = green & (body >= 0.9 * rng)
    out["Bearish Marubozu"] = red & (body >= 0.9 * rng)
    return out.fillna(False)


def recent_patterns(df, lookback=10):
    """Table of patterns seen in the last `lookback` bars (newest first)."""
    flags = detect_patterns(df).tail(lookback)
    rows = []
    for ts, r in flags.iloc[::-1].iterrows():
        for name in flags.columns:
            if bool(r[name]):
                bias, text = PATTERN_INFO[name]
                rows.append({"When": ts, "Pattern": name,
                             "Bias": "Bullish" if bias > 0 else "Bearish" if bias < 0 else "Neutral", "Meaning": text})
    return pd.DataFrame(rows)
