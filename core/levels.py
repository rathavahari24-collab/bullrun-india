"""Support / resistance: pivot points, swing levels, Fibonacci retracement."""
import numpy as np
import pandas as pd


def pivot_points(high, low, close):
    p = (high + low + close) / 3
    rng = high - low
    classic = {"R3": high + 2 * (p - low), "R2": p + rng, "R1": 2 * p - low, "Pivot": p,
               "S1": 2 * p - high, "S2": p - rng, "S3": low - 2 * (high - p)}
    fib = {"R3": p + rng, "R2": p + 0.618 * rng, "R1": p + 0.382 * rng, "Pivot": p,
           "S1": p - 0.382 * rng, "S2": p - 0.618 * rng, "S3": p - rng}
    cam = {"R3": close + rng * 1.1 / 4, "R2": close + rng * 1.1 / 6, "R1": close + rng * 1.1 / 12, "Pivot": p,
           "S1": close - rng * 1.1 / 12, "S2": close - rng * 1.1 / 6, "S3": close - rng * 1.1 / 4}
    return pd.DataFrame({"Classic": classic, "Fibonacci": fib, "Camarilla": cam}).loc[["R3", "R2", "R1", "Pivot", "S1", "S2", "S3"]]


def swing_levels(df, window=5, lookback=160, tol=0.006, max_levels=4):
    """Cluster swing highs / lows into support and resistance zones around the current price."""
    seg = df.tail(lookback)
    if len(seg) < 2 * window + 3:
        return [], []
    hi, lo = seg["High"], seg["Low"]
    piv_hi = hi[hi == hi.rolling(2 * window + 1, center=True).max()].dropna()
    piv_lo = lo[lo == lo.rolling(2 * window + 1, center=True).min()].dropna()
    pts = sorted(list(piv_hi.values) + list(piv_lo.values))
    clusters = []
    for p in pts:
        if clusters and abs(p - np.mean(clusters[-1])) / p <= tol:
            clusters[-1].append(p)
        else:
            clusters.append([p])
    levels = [(float(np.mean(c)), len(c)) for c in clusters]
    price = float(df["Close"].iloc[-1])
    sup = sorted([x for x in levels if x[0] < price], key=lambda x: -x[0])[:max_levels]
    res = sorted([x for x in levels if x[0] > price], key=lambda x: x[0])[:max_levels]
    return sup, res


def fib_levels(df, lookback=100):
    seg = df.tail(lookback)
    hi_ts, lo_ts = seg["High"].idxmax(), seg["Low"].idxmin()
    hi, lo = float(seg["High"].max()), float(seg["Low"].min())
    uptrend = hi_ts > lo_ts            # low came first, then the high
    ratios = [0.0, 0.236, 0.382, 0.5, 0.618, 0.786, 1.0]
    lv = {r: (hi - r * (hi - lo)) if uptrend else (lo + r * (hi - lo)) for r in ratios}
    return {"high": hi, "low": lo, "uptrend": uptrend, "levels": lv}
