"""🏦 Fundamental analysis."""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as CH, fundamentals as F, ui
from core.config import GREEN, RED, AMBER, BLUE


def _cat_table(rep, cat):
    t = rep["table"]
    sub = t[t["Category"] == cat][["Metric", "Value", "Rating", "Why it matters"]]
    if len(sub) == 0:
        st.caption("No data for this section from Yahoo Finance.")
        return
    st.dataframe(ui.style_signals(sub, ["Rating"]), hide_index=True, width="stretch")


def _stm_df(df):
    if df is None or len(df) == 0:
        return pd.DataFrame()
    x = df.copy()
    x.columns = [pd.Timestamp(c).strftime("%b %Y") for c in x.columns]
    return (x / 1e7).round(2)


def render(c):
    ticker, company = c["ticker"], c["company"]
    ui.section("🏦", "Fundamental analysis", f"{company}: valuation, profitability, growth, balance-sheet strength")
    q = c.get("quote") or {}
    info, stm, rep = c["info"], c["stm"], c["fund"]
    if rep is None:
        st.warning("Yahoo Finance returned no fundamental data for this ticker (common for new listings, SME or BSE-only stocks).")
        return
    price = q.get("price")
    h = st.columns(6)
    mc = info.get("marketCap")
    h[0].metric("Market cap", F.fmt_inr(mc))
    h[1].metric("P/E (TTM)", "NA" if not info.get("trailingPE") else f"{info['trailingPE']:.1f}")
    h[2].metric("P/B", "NA" if not info.get("priceToBook") else f"{info['priceToBook']:.2f}")
    h[3].metric("ROE", "NA" if info.get("returnOnEquity") is None else f"{info['returnOnEquity'] * 100:.1f}%")
    dy = rep["dividend_yield"]
    h[4].metric("Dividend yield", "NA" if dy is None else f"{dy * 100:.2f}%")
    h[5].metric("Beta", "NA" if not info.get("beta") else f"{info['beta']:.2f}")

    tabs = st.tabs(["🧭 Overview", "💰 Valuation", "📈 Profitability", "🚀 Growth", "🛡️ Financial health", "💵 Cash flow",
                    "🏅 Quality scores", "👥 Ownership & analysts", "📄 Statements"])
    with tabs[0]:
        a, b = st.columns([2, 3])
        with a:
            st.plotly_chart(CH.gauge(rep["overall"], f"Fundamental score · {rep['label'] or 'NA'}"), width="stretch", key="f_gauge")
            if rep["category_scores"]:
                st.plotly_chart(CH.radar(rep["category_scores"]), width="stretch", key="f_radar")
        with b:
            st.markdown(f"**{info.get('longName', company)}**  ·  {info.get('sector', 'NA')}  ·  {info.get('industry', 'NA')}")
            if info.get("longBusinessSummary"):
                st.write(info["longBusinessSummary"][:900] + ("…" if len(info["longBusinessSummary"]) > 900 else ""))
            cs = pd.DataFrame({"Category": list(rep["category_scores"]), "Score": list(rep["category_scores"].values())})
            if len(cs):
                st.dataframe(cs, hide_index=True, width="stretch",
                             column_config={"Score": st.column_config.ProgressColumn("Score /100", min_value=0, max_value=100, format="%.0f")})
            for f in rep["flags"]:
                st.info(f)
            site = info.get("website")
            meta = [f"Employees: {info['fullTimeEmployees']:,}" if info.get("fullTimeEmployees") else None, f"Website: {site}" if site else None]
            st.caption(" · ".join(m for m in meta if m))
    with tabs[1]:
        _cat_table(rep, "Valuation")
        gn = rep["graham"]
        if gn and price:
            mos = (gn / price - 1) * 100
            st.metric("Graham number (intrinsic value estimate)", f"₹{gn:,.2f}", f"{mos:+.1f}% vs current price",
                      help="√(22.5 × EPS × Book value per share). A rough ceiling for what a defensive investor should pay.")
        pe, eps = info.get("trailingPE"), info.get("trailingEps")
        if pe and pe > 0:
            st.caption(f"Earnings yield: {100 / pe:.2f}%  (compare with 10-year G-Sec yield and bank FD rates).")
    with tabs[2]:
        _cat_table(rep, "Profitability")
    with tabs[3]:
        _cat_table(rep, "Growth")
        inc, qi = stm.get("income"), stm.get("q_income")
        g1, g2 = st.columns(2)
        ann = {k: F.sseries(inc, names) for k, names in (("Revenue", F.REV), ("Net profit", F.NI))}
        if any(len(s) for s in ann.values()):
            g1.plotly_chart(CH.bars(ann, "Annual revenue and net profit"), width="stretch", key="g_ann")
        qtr = {k: F.sseries(qi, names) for k, names in (("Revenue", F.REV), ("Net profit", F.NI))}
        if any(len(s) for s in qtr.values()):
            g2.plotly_chart(CH.bars(qtr, "Quarterly revenue and net profit"), width="stretch", key="g_q")
    with tabs[4]:
        _cat_table(rep, "Financial Health")
        z = rep["altman"]
        if z:
            col = {"Safe zone": GREEN, "Grey zone": AMBER, "Distress zone": RED}[z["zone"]]
            st.markdown(f"**Altman Z-score: {z['z']:.2f}** <span style='color:{col}'>● {z['zone']}</span> "
                        "(above 2.99 safe, 1.81–2.99 grey, below 1.81 financial distress risk)", unsafe_allow_html=True)
        elif not rep["is_financial"]:
            st.caption("Altman Z-score needs balance-sheet items that Yahoo did not return for this company.")
        bs = stm.get("balance")
        if bs is not None and len(bs):
            ser = {"Total debt": F.sseries(bs, F.TD), "Equity": F.sseries(bs, F.EQUITY)}
            if any(len(s) for s in ser.values()):
                st.plotly_chart(CH.bars(ser, "Debt versus equity"), width="stretch", key="h_debt")
    with tabs[5]:
        _cat_table(rep, "Cash Flow")
        cf = stm.get("cashflow")
        if cf is not None and len(cf):
            ser = {"Operating cash flow": F.sseries(cf, F.OCF), "Free cash flow": F.sseries(cf, F.FCF)}
            if any(len(s) for s in ser.values()):
                st.plotly_chart(CH.bars(ser, "Operating and free cash flow"), width="stretch", key="c_cf")
        else:
            st.caption("Cash-flow statement unavailable.")
    with tabs[6]:
        pio = rep["piotroski"]
        if pio["available"] >= 5:
            st.markdown(f"### Piotroski F-score: {pio['score']} / {pio['available']}")
            st.caption("9 yes/no tests of profitability, leverage and efficiency. 7+ is strong, 3 or less is weak.")
            tdf = pd.DataFrame([{"Test": n, "Result": "Pass" if ok else "Fail" if ok is not None else "NA"} for n, ok in pio["tests"]])
            tdf["Rating"] = tdf["Result"].map({"Pass": "Good", "Fail": "Weak", "NA": "NA"})
            st.dataframe(ui.style_signals(tdf[["Test", "Rating"]].rename(columns={"Rating": "Result"}), ["Result"]), hide_index=True, width="stretch")
        else:
            st.info("Not enough statement data for the Piotroski score.")
        _cat_table(rep, "Quality")
    with tabs[7]:
        l, r = st.columns(2)
        ins, inst = info.get("heldPercentInsiders"), info.get("heldPercentInstitutions")
        with l:
            if ins is not None and inst is not None:
                other = max(0.0, 1 - ins - inst)
                st.plotly_chart(CH.donut(["Insiders / promoters", "Institutions", "Public & others"], [ins, min(inst, 1), other], "Shareholding (approx.)"), width="stretch", key="own")
            else:
                st.caption("Shareholding split unavailable.")
        an = rep["analyst"]
        with r:
            st.markdown("**Analyst consensus**")
            if an["target_mean"]:
                up = (an["target_mean"] / price - 1) * 100 if price else None
                st.metric("Mean target price", f"₹{an['target_mean']:,.2f}", None if up is None else f"{up:+.1f}% vs current")
                st.caption(f"Range ₹{an['target_low'] or 0:,.0f} – ₹{an['target_high'] or 0:,.0f} · {int(an['n'] or 0)} analysts · view: {(an['key'] or 'NA').replace('_', ' ').title()}")
            else:
                st.caption("No analyst coverage data.")
    with tabs[8]:
        names = {"income": "Income statement", "balance": "Balance sheet", "cashflow": "Cash flow"}
        st.caption("Annual figures in ₹ crore.")
        for k, label in names.items():
            df = _stm_df(stm.get(k))
            with st.expander(label, expanded=(k == "income")):
                if len(df):
                    st.dataframe(df, width="stretch")
                    st.download_button(f"Download {label} (CSV)", df.to_csv(), f"{ticker}_{k}.csv", "text/csv", key=f"dl_{k}")
                else:
                    st.caption("Not available.")
