"""BullRun India: NSE & BSE stock analysis app (technical + fundamental + AI suggestion + live news)."""
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BullRun India · NSE & BSE Stock Analyzer", page_icon="🐂", layout="wide", initial_sidebar_state="expanded")

from core import data as D, universe as U, ui
from core.config import APP_NAME, TIMEFRAMES, INTRADAY, DISCLAIMER
from views import common, market, chart, technical, fundamental, suggestion, news, screener, watchlist, learn

ui.inject_css()

# ------------------------------------------------------------------ sidebar: stock + timeframe selection
status_text, status_kind = D.market_status()
with st.sidebar:
    st.markdown(f"## 🐂 {APP_NAME}")
    exchange = st.radio("Exchange", ["NSE", "BSE"], horizontal=True)
    uni, uni_msg = U.universe_for(exchange)
    st.caption(uni_msg)
    labels = (uni["symbol"] + " · " + uni["name"]).tolist()
    default_label = next((l for l in labels if l.startswith("RELIANCE ·") or l.startswith("TCS ·")), labels[0])
    label = st.selectbox(f"Company ({len(labels):,} listed)", labels, index=labels.index(default_label), key="company_pick")
    row = uni.iloc[labels.index(label)]
    ticker, company = row["ticker"], row["name"]
    with st.expander("Not in the list? Search or type a ticker"):
        q = st.text_input("Search by company name", key="sym_search")
        if q:
            hits = D.search_symbols(q)
            if hits:
                opts = {f"{h['name']} ({h['ticker']})": h for h in hits}
                choice = st.selectbox("Search results", ["(keep selection above)"] + list(opts), key="sym_hits")
                if choice != "(keep selection above)":
                    ticker, company = opts[choice]["ticker"], opts[choice]["name"]
            else:
                st.caption("No NSE/BSE matches found.")
        custom = st.text_input("Or type a ticker", placeholder="TATAMOTORS.NS · 500325.BO · AAPL", key="custom_ticker")
        if custom.strip():
            ticker, company = custom.strip().upper(), custom.strip().upper()
    st.divider()
    st.markdown("### ⏱️ Timeframe & live mode")
    default_tf = list(TIMEFRAMES).index("5 min") if status_kind == "open" else list(TIMEFRAMES).index("1 day")
    tf_label = st.selectbox("Candle size", list(TIMEFRAMES), index=default_tf)
    interval, periods, defp = TIMEFRAMES[tf_label]
    period = st.selectbox("History", periods, index=periods.index(defp))
    chart_type = st.selectbox("Chart type", ["Candles", "Heikin Ashi", "OHLC bars", "Line", "Area"])
    live = st.toggle("Live auto-refresh", value=(status_kind == "open"), help="Refreshes the chart, suggestion and news automatically.")
    refresh = st.select_slider("Refresh every (seconds)", [15, 30, 60, 120], value=30, disabled=not live)
    st.caption("Yahoo Finance data: near-live, may be delayed up to ~15 min.")
    st.divider()
    st.caption("Educational tool. Not investment advice.")

st.session_state["last_ticker"] = ticker

# ------------------------------------------------------------------ header
now = pd.Timestamp.now(tz="Asia/Kolkata")
ui.hero(status_text, status_kind, now.strftime("%a, %d %b %Y · %H:%M"))
ui.ticker_tape(D.get_index_quotes())

# ------------------------------------------------------------------ shared context
quote = D.get_quote(ticker)
ctx = common.compute(ticker, interval, period)
info, stm, fund = common.fundamentals_for(ticker, quote.get("price") if quote else None)
c = {"ticker": ticker, "company": company, "label": label, "labels": labels, "uni": uni, "exchange": exchange,
     "tf_label": tf_label, "interval": interval, "period": period, "chart_type": chart_type, "live": live,
     "refresh": refresh, "status_kind": status_kind, "ctx": ctx, "quote": quote, "info": info, "stm": stm, "fund": fund}

tabs = st.tabs(["🏠 Market", "📈 Live chart", "🛠️ Technical", "🏦 Fundamental", "🎯 AI suggestion", "📰 News",
                "🔎 Screener & compare", "⭐ Watchlist & portfolio", "🧰 Learn & tools"])
for tab, view in zip(tabs, [market, chart, technical, fundamental, suggestion, news, screener, watchlist, learn]):
    with tab:
        view.render(c)

ui.disclaimer(DISCLAIMER)
