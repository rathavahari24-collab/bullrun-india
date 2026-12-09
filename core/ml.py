"""Short-horizon direction model: will the close be higher after `horizon` bars?
Trained on the stock's own history with a time-ordered split, so no future data leaks into training."""
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["rsi", "stoch_k", "bb_pct", "macd_pct", "atr_pct", "ret_1", "ret_3", "ret_5", "ret_10", "vol_20",
            "rel_vol", "d_sma10", "d_sma20", "d_sma50", "adx", "di_diff", "cci", "mfi", "cmf", "willr", "roc"]


def make_features(d):
    c = d["Close"]
    x = pd.DataFrame(index=d.index)
    x["rsi"], x["stoch_k"], x["bb_pct"] = d["RSI_14"], d["STOCH_K"], d["BB_PCT"]
    x["macd_pct"], x["atr_pct"] = d["MACD_HIST"] / c, d["ATR_PCT"]
    for n in (1, 3, 5, 10):
        x[f"ret_{n}"] = c.pct_change(n)
    x["vol_20"] = c.pct_change().rolling(20).std()
    x["rel_vol"] = d["REL_VOL"]
    for n in (10, 20, 50):
        x[f"d_sma{n}"] = c / d[f"SMA_{n}"] - 1
    x["adx"], x["di_diff"] = d["ADX"], d["PDI"] - d["MDI"]
    x["cci"], x["mfi"], x["cmf"], x["willr"], x["roc"] = d["CCI_20"], d["MFI_14"], d["CMF_20"], d["WILLR_14"], d["ROC_12"]
    return x.replace([np.inf, -np.inf], np.nan)[FEATURES]


@st.cache_data(ttl=300, show_spinner=False, hash_funcs={pd.DataFrame: lambda df: (len(df), str(df.index[-1]), float(df["Close"].iloc[-1]))})
def predict_direction(d, horizon=5):
    """Returns dict(prob_up, accuracy, auc, baseline, n_train, n_test, ok, message)."""
    X = make_features(d)
    future = d["Close"].shift(-horizon)
    valid_x = X.notna().all(axis=1)
    lab = valid_x & future.notna()
    Xl, y = X[lab], (future[lab] > d["Close"][lab]).astype(int)
    if len(Xl) < 150 or y.nunique() < 2:
        return {"ok": False, "message": "Not enough history for the ML model on this timeframe (need about 150+ labelled bars)."}
    split = int(len(Xl) * 0.8)
    tr_end = max(split - horizon, 50)                       # gap so labels never overlap the test period
    Xtr, ytr, Xte, yte = Xl.iloc[:tr_end], y.iloc[:tr_end], Xl.iloc[split:], y.iloc[split:]
    if len(Xte) < 20 or ytr.nunique() < 2:
        return {"ok": False, "message": "Not enough history for a reliable hold-out test."}
    models = {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=0.3)),
        "Random Forest": RandomForestClassifier(n_estimators=150, max_depth=5, min_samples_leaf=15, random_state=7, n_jobs=-1),
    }
    probs, per_model = [], {}
    for name, m in models.items():
        m.fit(Xtr, ytr)
        p = m.predict_proba(Xte)[:, 1]
        probs.append(p)
        per_model[name] = float(accuracy_score(yte, (p >= 0.5).astype(int)))
    pe = np.mean(probs, axis=0)
    acc = float(accuracy_score(yte, (pe >= 0.5).astype(int)))
    try:
        auc = float(roc_auc_score(yte, pe))
    except ValueError:
        auc = float("nan")
    baseline = float(max(yte.mean(), 1 - yte.mean()))
    latest = X[valid_x].iloc[[-1]]
    final_probs = []
    for m in models.values():
        m.fit(Xl, y)
        final_probs.append(m.predict_proba(latest)[0, 1])
    return {"ok": True, "prob_up": float(np.mean(final_probs)), "accuracy": acc, "auc": auc, "baseline": baseline,
            "n_train": int(len(Xtr)), "n_test": int(len(Xte)), "per_model": per_model, "horizon": horizon,
            "edge": acc - baseline,
            "message": ""}
