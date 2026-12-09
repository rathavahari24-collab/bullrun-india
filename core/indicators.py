"""Technical indicators in plain pandas/numpy (no external TA library needed)."""
import numpy as np
import pandas as pd


def sma(s, n):
    return s.rolling(n, min_periods=n).mean()


def ema(s, n):
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def rsi(c, n=14):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn)


def stoch(h, l, c, k=14, d=3, smooth=3):
    ll, hh = l.rolling(k).min(), h.rolling(k).max()
    raw = (c - ll) / (hh - ll).replace(0, np.nan) * 100
    kk = raw.rolling(smooth).mean()
    return kk, kk.rolling(d).mean()


def stoch_rsi(c, n=14, k=3, d=3):
    r = rsi(c, n)
    lo, hi = r.rolling(n).min(), r.rolling(n).max()
    raw = (r - lo) / (hi - lo).replace(0, np.nan) * 100
    kk = raw.rolling(k).mean()
    return kk, kk.rolling(d).mean()


def macd(c, fast=12, slow=26, sig=9):
    m = ema(c, fast) - ema(c, slow)
    s = m.ewm(span=sig, adjust=False, min_periods=sig).mean()
    return m, s, m - s


def bollinger(c, n=20, k=2.0):
    mid, sd = c.rolling(n).mean(), c.rolling(n).std(ddof=0)
    up, lo = mid + k * sd, mid - k * sd
    return mid, up, lo, (c - lo) / (up - lo).replace(0, np.nan), (up - lo) / mid


def true_range(h, l, c):
    pc = c.shift()
    return pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)


def atr(h, l, c, n=14):
    return true_range(h, l, c).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def adx(h, l, c, n=14):
    up, dn = h.diff(), -l.diff()
    plus = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=h.index)
    minus = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=h.index)
    a = true_range(h, l, c).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    pdi = 100 * plus.ewm(alpha=1 / n, adjust=False, min_periods=n).mean() / a
    mdi = 100 * minus.ewm(alpha=1 / n, adjust=False, min_periods=n).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False, min_periods=n).mean(), pdi, mdi


def cci(h, l, c, n=20):
    tp = (h + l + c) / 3
    ma = tp.rolling(n).mean()
    md = tp.rolling(n).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
    return (tp - ma) / (0.015 * md.replace(0, np.nan))


def williams_r(h, l, c, n=14):
    hh, ll = h.rolling(n).max(), l.rolling(n).min()
    return -100 * (hh - c) / (hh - ll).replace(0, np.nan)


def roc(c, n=12):
    return c.pct_change(n) * 100


def mfi(h, l, c, v, n=14):
    tp = (h + l + c) / 3
    rmf = tp * v
    pos = rmf.where(tp > tp.shift(), 0.0).rolling(n).sum()
    neg = rmf.where(tp < tp.shift(), 0.0).rolling(n).sum()
    return 100 - 100 / (1 + pos / neg.replace(0, np.nan))


def obv(c, v):
    return (np.sign(c.diff()).fillna(0) * v).cumsum()


def ad_line(h, l, c, v):
    mfm = ((c - l) - (h - c)) / (h - l).replace(0, np.nan)
    return (mfm.fillna(0) * v).cumsum()


def cmf(h, l, c, v, n=20):
    mfm = ((c - l) - (h - c)) / (h - l).replace(0, np.nan)
    return (mfm.fillna(0) * v).rolling(n).sum() / v.rolling(n).sum().replace(0, np.nan)


def vwap(df, intraday):
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    pv, v = tp * df["Volume"], df["Volume"]
    if intraday:
        day = df.index.normalize()
        return pv.groupby(day).cumsum() / v.groupby(day).cumsum().replace(0, np.nan)
    return pv.rolling(20).sum() / v.rolling(20).sum().replace(0, np.nan)


def supertrend(h, l, c, n=10, mult=3.0):
    a = atr(h, l, c, n).values
    hl2 = ((h + l) / 2).values
    cv = c.values
    ub, lb = hl2 + mult * a, hl2 - mult * a
    fub, flb = ub.copy(), lb.copy()
    trend = np.ones(len(cv))
    for i in range(1, len(cv)):
        if np.isnan(a[i]):
            continue
        fub[i] = ub[i] if (ub[i] < fub[i - 1] or cv[i - 1] > fub[i - 1] or np.isnan(fub[i - 1])) else fub[i - 1]
        flb[i] = lb[i] if (lb[i] > flb[i - 1] or cv[i - 1] < flb[i - 1] or np.isnan(flb[i - 1])) else flb[i - 1]
        if trend[i - 1] == -1 and cv[i] > fub[i - 1]:
            trend[i] = 1
        elif trend[i - 1] == 1 and cv[i] < flb[i - 1]:
            trend[i] = -1
        else:
            trend[i] = trend[i - 1]
    st = np.where(trend == 1, flb, fub)
    st[np.isnan(a)] = np.nan
    return pd.Series(st, index=c.index), pd.Series(trend, index=c.index)


def psar(h, l, step=0.02, mx=0.2):
    hv, lv = h.values, l.values
    n = len(hv)
    ps, dirn = np.full(n, np.nan), np.ones(n)
    if n < 3:
        return pd.Series(ps, index=h.index), pd.Series(dirn, index=h.index)
    bull, af, ep = True, step, hv[0]
    ps[0] = lv[0]
    for i in range(1, n):
        new = ps[i - 1] + af * (ep - ps[i - 1])
        if bull:
            new = min(new, lv[i - 1], lv[i - 2] if i > 1 else lv[i - 1])
            if lv[i] < new:
                bull, new, ep, af = False, ep, lv[i], step
            elif hv[i] > ep:
                ep, af = hv[i], min(af + step, mx)
        else:
            new = max(new, hv[i - 1], hv[i - 2] if i > 1 else hv[i - 1])
            if hv[i] > new:
                bull, new, ep, af = True, ep, hv[i], step
            elif lv[i] < ep:
                ep, af = lv[i], min(af + step, mx)
        ps[i], dirn[i] = new, (1 if bull else -1)
    return pd.Series(ps, index=h.index), pd.Series(dirn, index=h.index)


def ichimoku(h, l, c):
    tenkan = (h.rolling(9).max() + l.rolling(9).min()) / 2
    kijun = (h.rolling(26).max() + l.rolling(26).min()) / 2
    span_a = ((tenkan + kijun) / 2).shift(26)
    span_b = ((h.rolling(52).max() + l.rolling(52).min()) / 2).shift(26)
    return tenkan, kijun, span_a, span_b


def add_indicators(df, intraday=False):
    """Return a copy of an OHLCV frame with every indicator the app uses added as columns."""
    d = df.copy()
    o, h, l, c, v = d["Open"], d["High"], d["Low"], d["Close"], d["Volume"].astype(float)
    for n in (5, 10, 20, 50, 100, 200):
        d[f"SMA_{n}"], d[f"EMA_{n}"] = sma(c, n), ema(c, n)
    d["RSI_14"] = rsi(c)
    d["STOCH_K"], d["STOCH_D"] = stoch(h, l, c)
    d["STOCHRSI_K"], d["STOCHRSI_D"] = stoch_rsi(c)
    d["MACD"], d["MACD_SIGNAL"], d["MACD_HIST"] = macd(c)
    d["BB_MID"], d["BB_UP"], d["BB_LOW"], d["BB_PCT"], d["BB_WIDTH"] = bollinger(c)
    d["ATR_14"] = atr(h, l, c)
    d["ATR_PCT"] = d["ATR_14"] / c * 100
    d["ADX"], d["PDI"], d["MDI"] = adx(h, l, c)
    d["CCI_20"] = cci(h, l, c)
    d["WILLR_14"] = williams_r(h, l, c)
    d["ROC_12"] = roc(c)
    d["MOM_10"] = c - c.shift(10)
    d["MFI_14"] = mfi(h, l, c, v)
    d["OBV"] = obv(c, v)
    d["OBV_EMA20"] = d["OBV"].ewm(span=20, adjust=False).mean()
    d["CMF_20"] = cmf(h, l, c, v)
    d["AD"] = ad_line(h, l, c, v)
    d["VWAP"] = vwap(d, intraday)
    d["ST"], d["ST_DIR"] = supertrend(h, l, c)
    d["PSAR"], d["PSAR_DIR"] = psar(h, l)
    d["ICH_TENKAN"], d["ICH_KIJUN"], d["ICH_A"], d["ICH_B"] = ichimoku(h, l, c)
    kc_mid = ema(c, 20)
    kc_atr = atr(h, l, c, 10)
    d["KC_MID"], d["KC_UP"], d["KC_LOW"] = kc_mid, kc_mid + 2 * kc_atr, kc_mid - 2 * kc_atr
    d["DC_UP"], d["DC_LOW"] = h.rolling(20).max(), l.rolling(20).min()
    d["DC_MID"] = (d["DC_UP"] + d["DC_LOW"]) / 2
    d["VOL_AVG20"] = v.rolling(20).mean()
    d["REL_VOL"] = v / d["VOL_AVG20"].replace(0, np.nan)
    return d
