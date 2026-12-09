"""📰 Live market news and stock news with sentiment."""
import pandas as pd
import streamlit as st

from core import charts as CH, news as N, ui
from . import common


def _list(df, n=25):
    if df is None or len(df) == 0:
        st.info("No headlines available right now.")
        return
    for _, r in df.head(n).iterrows():
        ui.news_card(r)


def render(c):
    ui.section("📰", "Live market news", "Headlines from Economic Times, Moneycontrol, Livemint, Business Standard, Financial Express and Google News")

    def block():
        mkt, ok, bad = N.market_news()
        stk = N.stock_news(c["ticker"], c["company"])
        s1, s2 = N.sentiment_score(mkt), N.sentiment_score(stk)
        g1, g2, g3 = st.columns([1, 1, 2])
        g1.plotly_chart(CH.gauge(s1, "Market news mood", height=190), width="stretch", key="nm")
        g2.plotly_chart(CH.gauge(s2, f"{c['company'][:18]} news mood", height=190), width="stretch", key="ns")
        with g3:
            st.caption(f"Updated {pd.Timestamp.now(tz='Asia/Kolkata'):%H:%M:%S} IST · auto-refresh every 2 minutes")
            st.caption("News mood is a transparent keyword score of the latest headlines (50 = neutral). It is a rough indicator, not a verdict.")
            if bad:
                st.caption("Feeds unavailable right now: " + ", ".join(bad))
        left, right = st.columns(2)
        with left:
            st.markdown("### 🌐 Market headlines")
            if len(mkt):
                srcs = st.multiselect("Sources", sorted(mkt["source"].unique()), default=[], key="news_src", placeholder="All sources")
                tone = st.radio("Tone", ["All", "Bullish", "Bearish"], horizontal=True, key="news_tone")
                df = mkt
                if srcs:
                    df = df[df["source"].isin(srcs)]
                if tone != "All":
                    df = df[df["sent"] == (1 if tone == "Bullish" else -1)]
                _list(df)
            else:
                st.info("Could not load any news feed (network blocked or feeds temporarily down).")
        with right:
            st.markdown(f"### 🏢 {c['company']} news")
            _list(stk)

    common.run_live(block, True, 120)
