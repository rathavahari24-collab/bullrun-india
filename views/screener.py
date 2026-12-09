"""🔎 Screener (scan hundreds of stocks) and ⚖️ Compare."""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as CH, data as D, fundamentals as F, universe as U, ui
from . import common

PRESETS = {
    "Oversold (RSI below 30)": lambda d: d[d["RSI"] < 30].sort_values("RSI"),
    "Overbought (RSI above 70)": lambda d: d[d["RSI"] > 70].sort_values("RSI", ascending=False),
    "Strong technical BUY": lambda d: d[d["Tech score"] >= 75].sort_values("Tech score", ascending=False),
    "Strong technical SELL": lambda d: d[d["Tech score"] <= 25].sort_values("Tech score"),
    "Golden cross (last 10 days)": lambda d: d[d["_golden"]].sort_values("Tech score", ascending=False),
    "Death cross (last 10 days)": lambda d: d[d["_death"]].sort_values("Tech score"),
    "MACD bullish crossover (3 days)": lambda d: d[d["_macd_bull"]].sort_values("Tech score", ascending=False),
    "Near 52-week high (within 3%)": lambda d: d[d["From 52W high %"] >= -3].sort_values("From 52W high %", ascending=False),
    "Volume surge (2x+) with price up": lambda d: d[(d["Rel. volume"] >= 2) & (d["Change %"] > 0)].sort_values("Rel. volume", ascending=False),
    "Bollinger squeeze (breakout setup)": lambda d: d[d["_squeeze"]].sort_values("Tech score", ascending=False),
    "Top gainers today": lambda d: d.sort_values("Change %", ascending=False).head(25),
    "Top losers today": lambda d: d.sort_values("Change %").head(25),
    "Uptrend + not overbought": lambda d: d[d["_above200"] & (d["RSI"] < 65) & (d["Tech score"] >= 60)].sort_values("Tech score", ascending=False),
}


def _jump(ticker):
    st.session_state["custom_ticker"] = ticker


def render(c):
    ui.section("🔎", "Screener & compare", "Scan the market for set-ups, or compare stocks side by side")
    t_scan, t_cmp = st.tabs(["🔎 Market screener", "⚖️ Compare stocks"])

    with t_scan:
        a, b = st.columns([2, 1])
        scope = a.selectbox("Universe to scan", ["NIFTY 50", "NIFTY 100", "NIFTY 500", "Entire NSE (slow: 1,500+ stocks)", "My watchlist"], index=1, key="scan_scope")
        run = b.button("▶ Run scan", type="primary", width="stretch")
        st.caption("Uses daily candles (1 year) for every stock. NIFTY 100 takes ~20 s, NIFTY 500 ~1-2 min, the entire NSE a few minutes. Results are cached for 3 minutes.")
        if run:
            if scope == "My watchlist":
                wl = st.session_state.get("watchlist", [])
                members = pd.DataFrame({"ticker": wl, "name": wl, "sector": "Watchlist"})
            elif scope.startswith("Entire"):
                u = U.load_nse_universe()
                members = u[["ticker", "name", "sector"]]
            else:
                members = U.load_index_members(scope)[["ticker", "name", "sector"]]
            if len(members) == 0:
                st.warning("Nothing to scan.")
            else:
                bar = st.progress(0.0, text="Starting...")
                data = D.get_batch_chunked(members["ticker"].tolist(), "1y", "1d", chunk=80, progress=lambda p, m: bar.progress(min(p, 1.0) * 0.8, text=m))
                rows, n = [], len(members)
                for i, (_, m) in enumerate(members.iterrows()):
                    row = common.scan_one(m["ticker"], m["name"], m["sector"], data.get(m["ticker"]))
                    if row:
                        rows.append(row)
                    if i % 25 == 0:
                        bar.progress(0.8 + 0.2 * i / n, text=f"Analysing {i}/{n}")
                bar.empty()
                st.session_state["scan_df"] = pd.DataFrame(rows)
                st.session_state["scan_time"] = pd.Timestamp.now(tz="Asia/Kolkata")
        df = st.session_state.get("scan_df")
        if df is None or len(df) == 0:
            st.info("Pick a universe and click **Run scan**. Then choose a pre-built scan below.")
        else:
            st.caption(f"{len(df)} stocks analysed · {st.session_state['scan_time']:%d %b %H:%M} IST")
            preset = st.selectbox("Scan", list(PRESETS), key="scan_preset")
            res = PRESETS[preset](df)
            show = res[["Ticker", "Company", "Sector", "Price", "Change %", "RSI", "Tech score", "Rating", "Rel. volume", "From 52W high %"]]
            st.markdown(f"**{len(show)} matches**")
            st.dataframe(ui.style_signals(show, ["Rating"]).format({"Price": "₹{:,.2f}", "Change %": "{:+.2f}%", "RSI": "{:.1f}", "Tech score": "{:.0f}",
                                                                      "Rel. volume": "{:.2f}x", "From 52W high %": "{:+.1f}%"}),
                         hide_index=True, width="stretch", height=420)
            if len(show):
                x, y = st.columns([3, 1])
                pick = x.selectbox("Open a result in the analysis tabs", show["Ticker"].tolist(), key="scan_pick")
                y.button("Open ➜", on_click=_jump, args=(pick,), key="scan_open", width="stretch")
                st.download_button("Download results (CSV)", show.to_csv(index=False), "scan_results.csv", "text/csv")

    with t_cmp:
        labels = c["labels"]
        default = [c["label"]] if c["label"] in labels else []
        sel = st.multiselect("Choose up to 5 companies", labels, default=default, max_selections=5, key="cmp_sel")
        per = st.select_slider("Period", ["1mo", "3mo", "6mo", "1y", "2y", "5y"], value="1y", key="cmp_per")
        if len(sel) < 2:
            st.info("Select at least two companies.")
        else:
            uni = c["uni"]
            tick = {l: uni.iloc[labels.index(l)]["ticker"] for l in sel}
            frames, rows = {}, []
            for l, t in tick.items():
                h = D.get_history(t, "1d", per)
                if len(h):
                    frames[l.split(" · ")[0]] = h["Close"]
                info = D.get_info(t)
                ctx = common.compute(t, "1d", "1y")
                rows.append({"Company": l.split(" · ")[0], "Price": None if not len(h) else float(h["Close"].iloc[-1]),
                             "Return %": None if not len(h) else (float(h["Close"].iloc[-1]) / float(h["Close"].iloc[0]) - 1) * 100,
                             "Market cap": F.fmt_inr(info.get("marketCap")), "P/E": info.get("trailingPE"), "P/B": info.get("priceToBook"),
                             "ROE %": None if info.get("returnOnEquity") is None else info["returnOnEquity"] * 100,
                             "Net margin %": None if info.get("profitMargins") is None else info["profitMargins"] * 100,
                             "Debt/Equity": info.get("debtToEquity"), "Tech rating": None if ctx is None else ctx["tech"]["label"],
                             "Tech score": None if ctx is None else ctx["tech"]["score"]})
            if frames:
                st.plotly_chart(CH.compare_lines(frames), width="stretch", key="cmp_chart")
            tbl = pd.DataFrame(rows)
            st.dataframe(ui.style_signals(tbl, ["Tech rating"]).format({"Price": "₹{:,.2f}", "Return %": "{:+.1f}%", "P/E": "{:.1f}", "P/B": "{:.2f}",
                                                                          "ROE %": "{:.1f}", "Net margin %": "{:.1f}", "Debt/Equity": "{:.0f}", "Tech score": "{:.0f}"}, na_rep="NA"),
                         hide_index=True, width="stretch")

