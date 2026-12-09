"""🧰 Tools, indicator guide, investor mindset, data sources."""
import pandas as pd
import streamlit as st

from core import charts as CH, signals as S, tools as T, ui
from core.config import QUOTES, DISCLAIMER


def render(c):
    ui.section("🧰", "Investor toolkit", "Calculators, learning guide and mindset")
    t1, t2, t3, t4 = st.tabs(["💰 SIP & wealth calculators", "📚 Indicator guide", "💪 Investor mindset", "ℹ️ About & data"])

    with t1:
        a, b = st.columns(2)
        with a:
            st.markdown("#### SIP calculator")
            m = st.number_input("Monthly investment (₹)", 500, 1000000, 10000, step=500, key="sip_m")
            r = st.slider("Expected return (% per year)", 4.0, 25.0, 12.0, 0.5, key="sip_r")
            y = st.slider("Years", 1, 40, 15, key="sip_y")
            su = st.slider("Yearly step-up in SIP (%)", 0, 20, 5, key="sip_s")
            proj = T.sip_projection(m, r / 100, y, su / 100)
            fv, inv = proj["Value"].iloc[-1], proj["Invested"].iloc[-1]
            k1, k2, k3 = st.columns(3)
            k1.metric("Invested", f"₹{inv:,.0f}")
            k2.metric("Future value", f"₹{fv:,.0f}")
            k3.metric("Wealth gained", f"₹{fv - inv:,.0f}", f"{(fv / inv - 1) * 100:.0f}%")
            import plotly.graph_objects as go
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=proj["Year"], y=proj["Invested"], name="Invested", fill="tozeroy", line=dict(color="#4da3ff")))
            fig.add_trace(go.Scatter(x=proj["Year"], y=proj["Value"], name="Value", fill="tonexty", line=dict(color="#00c087")))
            fig.update_layout(**CH.TEMPLATE, height=300, legend=dict(orientation="h", y=1.12), title=dict(text="Your money over time", x=0.01, font=dict(size=13)))
            st.plotly_chart(fig, width="stretch", key="sip_fig")
            st.caption("Projection only; actual returns vary and are not guaranteed.")
        with b:
            st.markdown("#### Lumpsum calculator")
            amt = st.number_input("Amount (₹)", 1000, 100000000, 100000, step=5000, key="ls_a")
            lr = st.slider("Expected return (% per year)", 4.0, 25.0, 12.0, 0.5, key="ls_r")
            ly = st.slider("Years", 1, 40, 10, key="ls_y")
            st.metric("Value after period", f"₹{T.lumpsum(amt, lr / 100, ly):,.0f}", f"{(T.lumpsum(amt, lr / 100, ly) / amt - 1) * 100:.0f}% growth")
            st.markdown("#### Rule of 72")
            st.write(f"At {lr:.1f}% a year your money doubles in about **{72 / lr:.1f} years**.")
            st.markdown("#### Risk-reward checker")
            e = st.number_input("Entry price", 1.0, 1000000.0, 100.0, key="rr_e")
            s_ = st.number_input("Stop-loss", 0.5, 1000000.0, 95.0, key="rr_s")
            tg = st.number_input("Target", 1.0, 1000000.0, 112.0, key="rr_t")
            if e > s_:
                rr = (tg - e) / (e - s_)
                st.metric("Risk : reward", f"1 : {rr:.2f}", "Good (1:2 or better)" if rr >= 2 else "Weak: aim for at least 1:2")

    with t2:
        st.caption("Plain-English guide to every indicator used in this app.")
        for name, text in S.EXPLAIN.items():
            with st.expander(name):
                st.write(text)
        with st.expander("Fundamental ratios"):
            st.markdown("""
- **P/E**: price per rupee of annual profit. Lower is cheaper, but compare with the sector and growth.
- **P/B**: price versus net worth. Banks are usually judged on P/B.
- **ROE / ROA**: how efficiently the company turns capital into profit. ROE above 15% is strong.
- **Debt/Equity**: borrowings versus shareholder money. High values raise risk when interest rates rise.
- **Current ratio**: short-term assets divided by short-term dues. Below 1 can signal liquidity stress.
- **Free cash flow**: cash left after running and investing in the business. Real profit that can be paid out or reinvested.
- **Piotroski F-score**: 9-point checklist of financial strength.
- **Altman Z-score**: bankruptcy risk model for non-financial companies.
- **Graham number**: a conservative fair-value ceiling from earnings and book value.""")

    with t3:
        st.markdown("### Build wealth like a pro")
        cols = st.columns(4)
        cards = [("🌱", "Start early", "A ₹10,000 monthly SIP at 12% grows to roughly ₹1 crore in about 20 years. Time does the heavy lifting."),
                 ("🛡️", "Protect capital", "Risk 1% of capital per trade. Ten bad trades in a row then cost only about 10%, not your account."),
                 ("🧭", "Follow the plan", "Decide entry, stop-loss and target before you buy. Emotions are the most expensive thing in the market."),
                 ("🔁", "Stay consistent", "Review weekly, not every minute. The best investors are patient and boring.")]
        for col, (ic, t, tx) in zip(cols, cards):
            col.markdown(f'<div class="mind"><div class="big">{ic}</div><b>{t}</b><br><span style="color:#aab6c8">{tx}</span></div>', unsafe_allow_html=True)
        st.write("")
        for q, a in QUOTES:
            st.markdown(f"> *“{q}”* **- {a}**")

    with t4:
        st.markdown("""
**Data sources**
- Prices, fundamentals, statements: Yahoo Finance (via `yfinance`) for NSE (`.NS`) and BSE (`.BO`). Quotes are near-live but can be **delayed by up to ~15 minutes**.
- Company lists and index constituents: NSE's official archive files (downloaded daily); BSE scrip list when BSE allows it.
- News: public RSS feeds of Indian business media, Google News and Yahoo Finance.

**Tick-by-tick real-time data** needs a broker or exchange feed (Zerodha Kite Connect, Angel One SmartAPI, Upstox, Fyers, or NSE's paid data products). All network calls are isolated in `core/data.py`, so you can plug one in without touching the rest of the app.

**How the suggestion is built:** Technical 45% + AI model 20% + Fundamental 20% + News 10% + Market trend 5%. Missing components are dropped and the rest re-weighted.
""")
        st.warning(DISCLAIMER)
