"""📈 Live chart tab (auto-refreshing fragment)."""
import pandas as pd
import streamlit as st

from core import data as D, charts as CH, levels as LV, ui
from core.config import GREEN, RED, AMBER, BLUE, PURPLE, INTRADAY
from . import common


def _quote_header(ticker, company, q, interval):
    if not q:
        st.markdown(f"### {company}")
        return
    cls = ui.chg_class(q["change"])
    arrow = "▲" if q["change"] > 0 else "▼" if q["change"] < 0 else "■"
    st.markdown(f'<div class="stockhead"><span class="nm">{company}</span><span class="px">₹{q["price"]:,.2f}</span>'
                f'<span class="{cls}" style="font-size:1.15rem;font-weight:700">{arrow} {q["change"]:+,.2f} ({q["change_pct"]:+.2f}%)</span>'
                f'<span style="color:#8b98a9">{ticker}</span></div>', unsafe_allow_html=True)
    cols = st.columns(6)
    items = [("Open", q.get("open")), ("Day high", q.get("day_high")), ("Day low", q.get("day_low")), ("Prev close", q.get("prev_close")),
             ("52W high", q.get("year_high")), ("52W low", q.get("year_low"))]
    for c, (lab, v) in zip(cols, items):
        c.metric(lab, "NA" if v is None else f"₹{float(v):,.2f}")


def render(c):
    ticker, company, interval, period = c["ticker"], c["company"], c["interval"], c["period"]

    def block():
        ctx = common.compute(ticker, interval, period)
        if ctx is None:
            common.no_data(ticker)
            return
        q = D.get_quote(ticker)
        _quote_header(ticker, company, q, interval)
        d = ctx["d"]
        with st.expander("⚙️ Chart settings: indicators, levels, chart type", expanded=False):
            a, b = st.columns(2)
            default_over = ["SMA 20", "SMA 50", "Bollinger Bands"] + (["VWAP"] if ctx["intraday"] else [])
            overlays = a.multiselect("Overlays on price", CH.OVERLAYS, default=default_over, key="ov_sel")
            panels = b.multiselect("Indicator panels below", CH.PANELS, default=["RSI", "MACD"], key="pn_sel")
            ctype = st.radio("Chart type", ["Candles", "Heikin Ashi", "OHLC bars", "Line", "Area"], horizontal=True,
                             index=["Candles", "Heikin Ashi", "OHLC bars", "Line", "Area"].index(c["chart_type"]), key="ct_sel")
            show_vol = st.checkbox("Show volume", True, key="vol_sel")
        levels = []
        if "Support / Resistance" in overlays:
            sup, res = LV.swing_levels(d)
            levels += [(f"S {v:,.1f}", v, GREEN) for v, _ in sup[:3]] + [(f"R {v:,.1f}", v, RED) for v, _ in res[:3]]
        if "Fibonacci" in overlays:
            fb = LV.fib_levels(d)
            levels += [(f"Fib {r:.3f}", v, AMBER) for r, v in fb["levels"].items()]
        fig = CH.price_chart(d, interval, ctype, overlays, panels, levels, title=f"{company} · {c['tf_label']}", show_volume=show_vol)
        st.plotly_chart(fig, width="stretch", key="live_chart", config={"scrollZoom": True, "displaylogo": False})
        t = ctx["tech"]
        st.markdown(f"**Technical rating on {c['tf_label']}:** {ui.pill(t['label'])} "
                    f"<span style='color:#8b98a9'>&nbsp;{t['buy']} buy · {t['neutral']} neutral · {t['sell']} sell &nbsp;|&nbsp; "
                    f"last candle {d.index[-1]:%d %b %H:%M} IST · refreshed {pd.Timestamp.now(tz='Asia/Kolkata'):%H:%M:%S}</span>",
                    unsafe_allow_html=True)

    ui.section("📈", "Live chart", "Scroll to zoom, drag to pan. Auto-refreshes when Live mode is on")
    common.run_live(block, c["live"], c["refresh"])
