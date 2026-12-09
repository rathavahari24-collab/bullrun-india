"""🛠 Technical analysis: summary, trend, momentum, volatility, volume, support/resistance, candlestick patterns."""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as CH, levels as LV, patterns as PT, signals as S, ui
from core.config import GREEN, RED, AMBER, BLUE, PURPLE
from . import common


def _table(t, group):
    sub = t[t["Group"] == group][["Indicator", "Value", "Signal", "What it means"]]
    if len(sub) == 0:
        st.caption("No readings available yet (not enough bars for these indicators).")
        return
    st.dataframe(ui.style_signals(sub, ["Signal"]), hide_index=True, width="stretch")


def _pick(t, names):
    sub = t[t["Indicator"].isin(names)][["Indicator", "Value", "Signal", "What it means"]]
    if len(sub):
        st.dataframe(ui.style_signals(sub, ["Signal"]), hide_index=True, width="stretch")


def render(c):
    ctx = c["ctx"]
    ui.section("🛠️", "Technical analysis", f"{c['company']} on the {c['tf_label']} chart · tuned for short-term investors")
    if ctx is None:
        common.no_data(c["ticker"])
        return
    d, t, tech = ctx["d"], ctx["tech"]["table"], ctx["tech"]
    r = d.iloc[-1]
    tabs = st.tabs(["📊 Summary", "📈 Trend", "⚡ Momentum", "🌊 Volatility", "📦 Volume", "🧱 Support & Resistance", "🕯️ Candlesticks"])

    # ---------------------------------------------------------------- summary
    with tabs[0]:
        g = tech["groups"]
        cols = st.columns(4)
        scores = [("Overall technical", tech["score"]),
                  ("Moving averages", None if g["Moving Averages"]["w"] is None else (g["Moving Averages"]["w"] + 1) * 50),
                  ("Oscillators", None if g["Oscillators"]["w"] is None else (g["Oscillators"]["w"] + 1) * 50),
                  ("Volume & flow", None if g["Volume & Flow"]["w"] is None else (g["Volume & Flow"]["w"] + 1) * 50)]
        for col, (title, v) in zip(cols, scores):
            col.plotly_chart(CH.gauge(v, title), width="stretch", key=f"tg_{title}")
        st.markdown(f"### Verdict on this timeframe: {ui.pill(tech['label'])}", unsafe_allow_html=True)
        k1, k2, k3 = st.columns(3)
        k1.metric("Buy signals", tech["buy"])
        k2.metric("Neutral", tech["neutral"])
        k3.metric("Sell signals", tech["sell"])
        ui.section("⏱️", "Multi-timeframe view", "Do short and long timeframes agree?")
        mt = common.mtf_table(c["ticker"])
        if len(mt):
            st.dataframe(ui.style_signals(mt, ["Rating"]), hide_index=True, width="stretch")
            agree = mt["Score"].mean()
            st.caption("Higher timeframes (1 day, 1 week) set the direction; lower ones (5/15 min) time the entry. "
                       f"Average score across timeframes: {agree:.0f}/100.")
        else:
            st.caption("Multi-timeframe data unavailable.")

    # ---------------------------------------------------------------- trend
    with tabs[1]:
        ctxf = S.trend_context(d)
        a, b, cc, e = st.columns(4)
        a.metric("Trend strength (ADX)", ctxf["trend_strength"], None if pd.isna(r["ADX"]) else f"ADX {r['ADX']:.1f}")
        b.metric("SMA 50 vs 200", "Bullish (50 > 200)" if ctxf["sma50_gt_sma200"] else "Bearish (50 < 200)")
        cc.metric("Golden cross (10 bars)", "Yes ✅" if ctxf["golden_cross_recent"] else "No")
        e.metric("Death cross (10 bars)", "Yes ⚠️" if ctxf["death_cross_recent"] else "No")
        _table(t, "Moving Averages")
        left, right = st.columns(2)
        left.plotly_chart(CH.mini_line(d.tail(250), [("ADX", "ADX", "#e5e7eb"), ("PDI", "+DI", GREEN), ("MDI", "-DI", RED)],
                                       "ADX with +DI / -DI (trend strength)", hlines=[(20, "#64748b")]), width="stretch", key="tr_adx")
        left_cols = [("Close", "Close", "#e5e7eb"), ("SMA_20", "SMA 20", AMBER), ("SMA_50", "SMA 50", BLUE), ("SMA_200", "SMA 200", PURPLE)]
        right.plotly_chart(CH.mini_line(d.tail(250), left_cols, "Price with key moving averages"), width="stretch", key="tr_ma")

    # ---------------------------------------------------------------- momentum
    with tabs[2]:
        _table(t, "Oscillators")
        m1, m2, m3 = st.columns(3)
        m1.plotly_chart(CH.mini_line(d.tail(200), [("RSI_14", "RSI 14", PURPLE)], "RSI (14)", hlines=[(70, RED), (30, GREEN)]), width="stretch", key="mo_rsi")
        m2.plotly_chart(CH.mini_line(d.tail(200), [("MACD", "MACD", BLUE), ("MACD_SIGNAL", "Signal", AMBER)], "MACD (12,26,9)", hlines=[(0, "#64748b")]), width="stretch", key="mo_macd")
        m3.plotly_chart(CH.mini_line(d.tail(200), [("STOCH_K", "%K", BLUE), ("STOCH_D", "%D", AMBER)], "Stochastic (14,3)", hlines=[(80, RED), (20, GREEN)]), width="stretch", key="mo_stoch")
        m4, m5, m6 = st.columns(3)
        m4.plotly_chart(CH.mini_line(d.tail(200), [("CCI_20", "CCI 20", AMBER)], "CCI (20)", hlines=[(100, RED), (-100, GREEN)]), width="stretch", key="mo_cci")
        m5.plotly_chart(CH.mini_line(d.tail(200), [("MFI_14", "MFI 14", "#22d3ee")], "Money Flow Index", hlines=[(80, RED), (20, GREEN)]), width="stretch", key="mo_mfi")
        m6.plotly_chart(CH.mini_line(d.tail(200), [("WILLR_14", "Williams %R", "#f472b6")], "Williams %R", hlines=[(-20, RED), (-80, GREEN)]), width="stretch", key="mo_wr")

    # ---------------------------------------------------------------- volatility
    with tabs[3]:
        bars_per_year = {"1m": 375 * 250, "5m": 75 * 250, "15m": 25 * 250, "30m": 12.5 * 250, "60m": 6 * 250, "1d": 250, "1wk": 52, "1mo": 12}.get(ctx["interval"], 250)
        hv = d["Close"].pct_change().tail(30).std() * np.sqrt(bars_per_year) * 100
        v1, v2, v3, v4 = st.columns(4)
        v1.metric("ATR (14)", "NA" if pd.isna(r["ATR_14"]) else f"₹{r['ATR_14']:,.2f}", None if pd.isna(r["ATR_PCT"]) else f"{r['ATR_PCT']:.2f}% of price")
        v2.metric("Bollinger %B", "NA" if pd.isna(r["BB_PCT"]) else f"{r['BB_PCT']:.2f}", "0 = lower band, 1 = upper band")
        v3.metric("Band width", "NA" if pd.isna(r["BB_WIDTH"]) else f"{r['BB_WIDTH'] * 100:.1f}%")
        v4.metric("Annualised volatility", f"{hv:.1f}%")
        ctxf = S.trend_context(d)
        if ctxf["squeeze"]:
            st.success("🔥 **Volatility squeeze**: Bollinger Bands are inside the Keltner Channel. A sharp move (breakout) often follows; wait for direction.")
        rows = [("Bollinger upper / lower", f"{r['BB_UP']:,.2f} / {r['BB_LOW']:,.2f}"), ("Keltner upper / lower", f"{r['KC_UP']:,.2f} / {r['KC_LOW']:,.2f}"),
                ("Donchian 20 high / low", f"{r['DC_UP']:,.2f} / {r['DC_LOW']:,.2f}")]
        st.dataframe(pd.DataFrame(rows, columns=["Channel", "Upper / Lower"]), hide_index=True, width="stretch")
        w1, w2 = st.columns(2)
        w1.plotly_chart(CH.mini_line(d.tail(200), [("Close", "Close", "#e5e7eb"), ("BB_UP", "Upper", "#94a3b8"), ("BB_LOW", "Lower", "#94a3b8"), ("BB_MID", "Mid", AMBER)], "Bollinger Bands (20, 2)"), width="stretch", key="vo_bb")
        w2.plotly_chart(CH.mini_line(d.tail(200), [("ATR_14", "ATR 14", AMBER)], "Average True Range"), width="stretch", key="vo_atr")

    # ---------------------------------------------------------------- volume
    with tabs[4]:
        _table(t, "Volume & Flow")
        x1, x2, x3 = st.columns(3)
        x1.metric("Relative volume", "NA" if pd.isna(r["REL_VOL"]) else f"{r['REL_VOL']:.2f}x", "vs 20-bar average")
        x2.metric("VWAP", "NA" if pd.isna(r["VWAP"]) else f"₹{r['VWAP']:,.2f}", "Price above VWAP" if r["Close"] > r["VWAP"] else "Price below VWAP")
        x3.metric("Chaikin Money Flow", "NA" if pd.isna(r["CMF_20"]) else f"{r['CMF_20']:.3f}")
        y1, y2 = st.columns(2)
        y1.plotly_chart(CH.mini_line(d.tail(200), [("OBV", "OBV", GREEN), ("OBV_EMA20", "OBV EMA 20", AMBER)], "On-Balance Volume"), width="stretch", key="vl_obv")
        y2.plotly_chart(CH.mini_line(d.tail(200), [("AD", "Accumulation / Distribution", BLUE)], "Accumulation / Distribution line"), width="stretch", key="vl_ad")
        spikes = d[d["REL_VOL"] >= 2].tail(8)[["Close", "Volume", "REL_VOL"]].iloc[::-1]
        if len(spikes):
            st.markdown("**Recent volume spikes (2x or more above average)**")
            sp = spikes.rename(columns={"REL_VOL": "x average"}).reset_index()
            st.dataframe(sp, hide_index=True, width="stretch")

    # ---------------------------------------------------------------- support & resistance
    with tabs[5]:
        price = float(r["Close"])
        prev = common.prev_daily_bar(ctx["daily"], c["status_kind"])
        left, right = st.columns([3, 2])
        with left:
            if prev is not None:
                st.markdown(f"**Pivot points** (from the last completed daily candle, {prev.name:%d %b %Y})")
                pv = LV.pivot_points(float(prev["High"]), float(prev["Low"]), float(prev["Close"]))
                st.dataframe(pv.style.format("{:,.2f}"), width="stretch")
            else:
                st.caption("Daily data unavailable for pivot points.")
        with right:
            sup, res = LV.swing_levels(d)
            st.markdown("**Nearest swing levels** (price zones that held before)")
            rows = [{"Type": "Resistance", "Level": v, "Distance %": (v / price - 1) * 100, "Touches": n} for v, n in res[:3][::-1]]
            rows += [{"Type": "Support", "Level": v, "Distance %": (v / price - 1) * 100, "Touches": n} for v, n in sup[:3]]
            if rows:
                st.dataframe(pd.DataFrame(rows).style.format({"Level": "{:,.2f}", "Distance %": "{:+.2f}%"}), hide_index=True, width="stretch")
            else:
                st.caption("Not enough history to detect swing levels.")
        fb = LV.fib_levels(d)
        st.markdown(f"**Fibonacci retracement** · {'uptrend' if fb['uptrend'] else 'downtrend'} swing {fb['low']:,.2f} → {fb['high']:,.2f}")
        fdf = pd.DataFrame({"Level": [f"{k * 100:.1f}%" for k in fb["levels"]], "Price": list(fb["levels"].values())})
        fdf["Distance %"] = (fdf["Price"] / price - 1) * 100
        st.dataframe(fdf.style.format({"Price": "{:,.2f}", "Distance %": "{:+.2f}%"}), hide_index=True, width="stretch")
        dd = ctx["daily"]
        if dd is not None:
            hi, lo = float(dd["High"].tail(252).max()), float(dd["Low"].tail(252).min())
            st.caption(f"52-week range: ₹{lo:,.2f} – ₹{hi:,.2f}. Price is {abs(price / hi - 1) * 100:.1f}% below the high and {(price / lo - 1) * 100:.1f}% above the low.")
        lines = [(f"S{i + 1}", v, GREEN) for i, (v, _) in enumerate(sup[:3])] + [(f"R{i + 1}", v, RED) for i, (v, _) in enumerate(res[:3])]
        st.plotly_chart(CH.price_chart(d.tail(150), ctx["interval"], "Candles", ["SMA 20"], [], lines, title="Chart with support (green) and resistance (red)", height=430, show_volume=False),
                        width="stretch", key="sr_chart")

    # ---------------------------------------------------------------- candlesticks
    with tabs[6]:
        pat = PT.recent_patterns(d, 12)
        if len(pat):
            st.dataframe(ui.style_signals(pat, ["Bias"]), hide_index=True, width="stretch",
                         column_config={"When": st.column_config.DatetimeColumn(format="DD MMM, HH:mm")})
        else:
            st.info("No classic candlestick patterns in the last 12 candles.")
        st.caption("Candlestick patterns work best at support/resistance and when volume confirms. Treat them as a hint, never a standalone signal.")
