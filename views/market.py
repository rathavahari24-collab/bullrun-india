"""🏠 Market dashboard: indices, VIX, breadth, sector heatmap, top movers."""
import numpy as np
import pandas as pd
import streamlit as st

from core import data as D, universe as U, charts as CH, ui
from core.config import GREEN, RED, AMBER


def _snapshot(members, data):
    rows = []
    for _, m in members.iterrows():
        d = data.get(m["ticker"])
        if d is None or len(d) < 2:
            continue
        p, pc = float(d["Close"].iloc[-1]), float(d["Close"].iloc[-2])
        rows.append({"ticker": m["ticker"], "name": m["name"], "sector": m.get("sector", "Other") or "Other", "price": p,
                     "change_pct": (p / pc - 1) * 100, "turnover": p * float(d["Volume"].iloc[-1]), "volume": float(d["Volume"].iloc[-1])})
    return pd.DataFrame(rows)


def render(ctx):
    ui.section("🏠", "Market pulse", "Indices, sentiment, breadth and sector heat map")
    iq = D.get_index_quotes()
    if iq is None or len(iq) == 0:
        st.warning("Could not load index data right now (Yahoo Finance may be unreachable or rate limiting). Try again in a moment.")
    else:
        main = iq.head(6)
        cols = st.columns(len(main))
        for col, (_, r) in zip(cols, main.iterrows()):
            with col:
                cls = ui.chg_class(r["Change %"])
                ui.card(r["Name"], f"{r['Price']:,.2f}", f"{'▲' if r['Change'] > 0 else '▼'} {r['Change']:+,.2f} ({r['Change %']:+.2f}%)", cls)
        st.write("")
        vix = iq[iq["Name"] == "INDIA VIX"]
        if len(vix):
            v = float(vix["Price"].iloc[0])
            mood, col = (("Calm: low fear, trends tend to be steady", GREEN) if v < 14 else
                         ("Normal volatility", AMBER) if v < 20 else ("Fearful: expect big swings, use smaller positions", RED))
            st.markdown(f"**India VIX {v:.2f}** &nbsp; <span style='color:{col}'>● {mood}</span>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    for col, (name, tk) in zip((c1, c2), (("NIFTY 50", "^NSEI"), ("SENSEX", "^BSESN"))):
        with col:
            d = D.get_history(tk, "5m", "1d")
            if d is not None and len(d) > 5:
                st.plotly_chart(CH.price_chart(d, "5m", "Area", title=f"{name} · intraday (5 min)", height=290, show_volume=False),
                                width="stretch", key=f"mk_{name}")
            else:
                st.caption(f"{name}: intraday data unavailable.")

    ui.section("🗺️", "Sector heat map", "Box size = traded value, colour = today's change")
    idx_name = st.radio("Universe", ["NIFTY 50", "NIFTY 100", "NIFTY 500"], horizontal=True, key="hm_universe")
    members = U.load_index_members(idx_name)
    if members is None or len(members) == 0:
        st.info("Index list unavailable.")
        return
    with st.spinner(f"Loading {len(members)} stocks..."):
        data = D.get_batch_chunked(members["ticker"].tolist(), "5d", "1d", chunk=100)
    snap = _snapshot(members, data)
    if len(snap) == 0:
        st.info("No price data available for this universe right now.")
        return
    st.plotly_chart(CH.heatmap(snap), width="stretch", key="heatmap")

    adv, dec = int((snap["change_pct"] > 0).sum()), int((snap["change_pct"] < 0).sum())
    b1, b2, b3 = st.columns([1, 1, 2])
    b1.metric("Advancers", adv)
    b2.metric("Decliners", dec)
    with b3:
        st.caption(f"Market breadth ({adv / max(adv + dec, 1):.0%} of stocks are up)")
        st.progress(adv / max(adv + dec, 1))

    g1, g2, g3 = st.columns(3)
    show = lambda df: df[["name", "price", "change_pct"]].rename(columns={"name": "Company", "price": "Price", "change_pct": "Change %"})
    cfg = {"Price": st.column_config.NumberColumn(format="%.2f"), "Change %": st.column_config.NumberColumn(format="%+.2f%%")}
    with g1:
        st.markdown("**🟢 Top gainers**")
        st.dataframe(show(snap.nlargest(7, "change_pct")), hide_index=True, width="stretch", column_config=cfg)
    with g2:
        st.markdown("**🔴 Top losers**")
        st.dataframe(show(snap.nsmallest(7, "change_pct")), hide_index=True, width="stretch", column_config=cfg)
    with g3:
        st.markdown("**🔥 Most active (by value)**")
        st.dataframe(show(snap.nlargest(7, "turnover")), hide_index=True, width="stretch", column_config=cfg)

    sec = snap.groupby("sector").agg(change=("change_pct", "mean"), stocks=("ticker", "size")).sort_values("change")
    sec = sec[sec["stocks"] >= 2]
    if len(sec):
        import plotly.graph_objects as go
        fig = go.Figure(go.Bar(x=sec["change"], y=sec.index, orientation="h", marker_color=np.where(sec["change"] >= 0, GREEN, RED)))
        fig.update_layout(**{**CH.TEMPLATE, "margin": dict(l=10, r=10, t=40, b=10)}, title=dict(text="Average change by sector (%)", x=0.01, font=dict(size=14)),
                          height=max(280, 24 * len(sec)))
        fig.update_xaxes(gridcolor=CH.GRID)
        st.plotly_chart(fig, width="stretch", key="sector_bar")
