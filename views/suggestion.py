"""🎯 AI suggestion: combines technical, fundamental, ML, news and market trend into one decision."""
import io

import numpy as np
import pandas as pd
import streamlit as st

from core import charts as CH, fundamentals as F, levels as LV, ml as ML, news as N, signals as S, suggestion as SG, tools as T, ui
from core.config import GREEN, RED
from . import common


def _report_xlsx(c, ctx, sug, fund, plan, info):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame({"Item": ["Stock", "Ticker", "Timeframe", "Suggestion", "Overall score", "Confidence %", "Generated (IST)"],
                      "Value": [c["company"], c["ticker"], c["tf_label"], sug["action"], sug["score"], sug["confidence"],
                                str(pd.Timestamp.now(tz="Asia/Kolkata").strftime("%Y-%m-%d %H:%M:%S"))]}).to_excel(xw, sheet_name="Summary", index=False)
        pd.DataFrame([{"Component": k, "Score": v, "Weight": SG.WEIGHTS[k]} for k, v in sug["components"].items()]).to_excel(xw, sheet_name="Score_Breakdown", index=False)
        pd.DataFrame({"Level": ["Entry", "Stop-loss", "Target 1", "Target 2", "Target 3"], "Price": [plan["entry"], plan["stop"], *plan["targets"]]}).to_excel(xw, sheet_name="Trade_Plan", index=False)
        ctx["tech"]["table"].to_excel(xw, sheet_name="Technical_Signals", index=False)
        if fund:
            fund["table"].drop(columns=["_raw"], errors="ignore").to_excel(xw, sheet_name="Fundamentals", index=False)
        ctx["d"].reset_index().to_excel(xw, sheet_name="Price_Indicators", index=False)
    return buf.getvalue()


def render(c):
    ui.section("🎯", "AI suggestion", "One clear call built from 5 independent signals, with entry, stop-loss and targets")

    def block():
        ctx = common.compute(c["ticker"], c["interval"], c["period"])
        if ctx is None:
            common.no_data(c["ticker"])
            return
        d, tech = ctx["d"], ctx["tech"]
        q = c.get("quote") or {}
        price = float(d["Close"].iloc[-1])
        info, stm, fund = c["info"], c["stm"], c["fund"]
        # AI model: use the chart timeframe if it has enough bars, otherwise daily
        mdf, horizon_lbl = (d, f"next 5 bars ({c['tf_label']})") if len(d) >= 300 else (ctx["daily"], "next 5 trading days")
        ml = ML.predict_direction(mdf, 5) if mdf is not None and len(mdf) >= 200 else {"ok": False, "message": "Not enough bars for the AI model."}
        nws = N.stock_news(c["ticker"], c["company"])
        news_score = N.sentiment_score(nws)
        sug = SG.build_suggestion(tech, fund, ml, news_score, common.market_trend_score(), ctx["daily"] if ctx["daily"] is not None else d, info,
                                  f"{c['tf_label']} chart · {'intraday / short swing' if ctx['intraday'] else 'swing trade (days to weeks)'}")
        direction = 1 if sug["score"] >= 50 else -1
        sup, res = LV.swing_levels(d)
        plan = S.trade_plan(d, direction, sup[0][0] if sup else None, res[0][0] if res else None)

        a, b = st.columns([2, 3])
        with a:
            ui.verdict_card(sug["action"], sug["color"], sug["score"], sug["confidence"], sug["horizon"], sug["note"])
            st.caption(f"{c['company']} · ₹{price:,.2f} · updated {pd.Timestamp.now(tz='Asia/Kolkata'):%H:%M:%S} IST")
        with b:
            comps = sug["components"]
            gcols = st.columns(5)
            for col, (name, v) in zip(gcols, comps.items()):
                col.plotly_chart(CH.gauge(v, name, height=170), width="stretch", key=f"sg_{name}")

        bd = pd.DataFrame([{"Component": k, "Score": (None if v is None else round(v, 1)), "Weight": f"{SG.WEIGHTS[k] * 100:.0f}%",
                            "Reading": ("Not available" if v is None else "Bullish" if v >= 58 else "Bearish" if v <= 42 else "Neutral")}
                           for k, v in comps.items()])
        st.dataframe(ui.style_signals(bd, ["Reading"]), hide_index=True, width="stretch")

        ui.section("📐", "Trade plan", f"{plan['side']} idea based on ATR ({plan['atr']:,.2f}) and nearby support / resistance")
        tp = pd.DataFrame({"Level": ["Entry (current price)", "Stop-loss", "Target 1", "Target 2", "Target 3"],
                           "Price": [plan["entry"], plan["stop"], *plan["targets"]],
                           "vs entry %": [0.0, (plan["stop"] / plan["entry"] - 1) * 100, *[(t / plan["entry"] - 1) * 100 for t in plan["targets"]]],
                           "Risk : reward": ["-", "1 : 0", *[f"1 : {r}" for r in plan["rr"]]]})
        p1, p2 = st.columns([3, 2])
        with p1:
            st.dataframe(tp.style.format({"Price": "₹{:,.2f}", "vs entry %": "{:+.2f}%"}), hide_index=True, width="stretch")
            if direction < 0:
                st.caption("Bearish call: if you hold the stock, consider exiting or tightening the stop. The short levels above apply only to F&O / intraday short sellers.")
        with p2:
            st.markdown("**Position-size calculator**")
            cap = st.number_input("Trading capital (₹)", 10000, 100000000, 200000, step=10000, key="ps_cap")
            rk = st.slider("Risk per trade (% of capital)", 0.25, 3.0, 1.0, 0.25, key="ps_risk")
            ps = T.position_size(cap, rk, plan["entry"], plan["stop"])
            st.metric("Quantity to buy", f"{ps['qty']:,}", f"Capital at risk ₹{ps['risk_cash']:,.0f}")
            st.caption(f"Exposure ₹{ps['exposure']:,.0f} ({ps['exposure'] / cap * 100:.0f}% of capital)")

        l, r = st.columns(2)
        with l:
            st.markdown("#### ✅ Why it could go up")
            for t in sug["bullish"][:8] or ["No strong bullish signals right now."]:
                st.markdown(f"- {t}")
        with r:
            st.markdown("#### ❌ Why it could go down")
            for t in sug["bearish"][:8] or ["No strong bearish signals right now."]:
                st.markdown(f"- {t}")
        if sug["risks"]:
            st.markdown("#### ⚠️ Risk flags")
            for t in sug["risks"]:
                st.warning(t)
        with st.expander("🤖 How reliable is the AI model for this stock?"):
            if ml.get("ok"):
                m1, m2, m3, m4 = st.columns(4)
                m1.metric(f"P(higher in {horizon_lbl})", f"{ml['prob_up']:.0%}")
                m2.metric("Hold-out accuracy", f"{ml['accuracy']:.0%}")
                m3.metric("'Always guess' baseline", f"{ml['baseline']:.0%}")
                m4.metric("ROC-AUC", "NA" if np.isnan(ml["auc"]) else f"{ml['auc']:.2f}")
                st.caption(f"Trained on {ml['n_train']} bars, tested on the most recent {ml['n_test']} bars it had never seen. "
                           "If accuracy is not clearly above the baseline, treat the AI vote as noise. Markets are hard to predict.")
            else:
                st.info(ml.get("message", "Unavailable"))
        st.download_button("⬇️ Download full analysis (Excel)", _report_xlsx(c, ctx, sug, fund, plan, info),
                           f"{c['ticker']}_analysis_{pd.Timestamp.now():%Y%m%d_%H%M}.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="dl_report")

    common.run_live(block, c["live"], max(c["refresh"], 30))
