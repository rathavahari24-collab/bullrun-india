"""⭐ Watchlist, price alerts and portfolio tracker (kept in the browser session; export/import as CSV)."""
import io

import pandas as pd
import streamlit as st

from core import charts as CH, data as D, ui
from . import common


def _add(t):
    wl = st.session_state.setdefault("watchlist", [])
    if t and t not in wl:
        wl.append(t)


def render(c):
    ui.section("⭐", "Watchlist, alerts & portfolio", "Saved for this session. Download the CSV to keep it")
    wl = st.session_state.setdefault("watchlist", ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS"])
    t1, t2 = st.tabs(["⭐ Watchlist & alerts", "💼 Portfolio tracker"])

    with t1:
        a, b, e = st.columns([2, 2, 2])
        a.button(f"➕ Add {c['ticker']}", on_click=_add, args=(c["ticker"],), width="stretch", key="wl_add_cur")
        new = b.text_input("Add ticker", placeholder="e.g. INFY.NS", label_visibility="collapsed", key="wl_new")
        if b.button("Add", key="wl_add_txt") and new:
            _add(new.strip().upper())
            st.rerun()
        up = e.file_uploader("Import watchlist CSV", type="csv", label_visibility="collapsed", key="wl_up")
        if up is not None:
            try:
                for t in pd.read_csv(up).iloc[:, 0].dropna().astype(str).str.upper():
                    _add(t)
            except Exception:
                st.warning("Could not read that CSV (first column should hold tickers).")
        if not wl:
            st.info("Your watchlist is empty.")
        else:
            data = D.get_batch(tuple(wl), "1y", "1d")
            rows = []
            for t in wl:
                r = common.scan_one(t, t, "", data.get(t))
                if r:
                    rows.append({"Ticker": t, "Price": r["Price"], "Change %": r["Change %"], "RSI": r["RSI"], "Tech score": r["Tech score"], "Rating": r["Rating"]})
                else:
                    rows.append({"Ticker": t, "Price": None, "Change %": None, "RSI": None, "Tech score": None, "Rating": "NA"})
            tbl = pd.DataFrame(rows)
            st.dataframe(ui.style_signals(tbl, ["Rating"]).format({"Price": "₹{:,.2f}", "Change %": "{:+.2f}%", "RSI": "{:.1f}", "Tech score": "{:.0f}"}, na_rep="NA"),
                         hide_index=True, width="stretch")
            rem = st.multiselect("Remove from watchlist", wl, key="wl_rem")
            if rem and st.button("Remove selected", key="wl_rm_btn"):
                st.session_state["watchlist"] = [t for t in wl if t not in rem]
                st.rerun()
            st.download_button("Download watchlist (CSV)", pd.DataFrame({"ticker": wl}).to_csv(index=False), "watchlist.csv", "text/csv")

            ui.section("🔔", "Price alerts", "Checked every time the page refreshes")
            default = pd.DataFrame({"Ticker": wl[:3], "Alert above": [None] * len(wl[:3]), "Alert below": [None] * len(wl[:3])})
            al = st.data_editor(st.session_state.get("alerts", default), num_rows="dynamic", width="stretch", key="alert_editor",
                                column_config={"Alert above": st.column_config.NumberColumn(format="%.2f"), "Alert below": st.column_config.NumberColumn(format="%.2f")})
            st.session_state["alerts"] = al
            fired = []
            prices = {r["Ticker"]: r["Price"] for r in rows if r["Price"] is not None}
            for _, r in al.dropna(subset=["Ticker"]).iterrows():
                p = prices.get(str(r["Ticker"]).upper())
                if p is None:
                    continue
                if pd.notna(r["Alert above"]) and p >= r["Alert above"]:
                    fired.append(f"🔔 **{r['Ticker']}** is above ₹{r['Alert above']:,.2f} (now ₹{p:,.2f})")
                if pd.notna(r["Alert below"]) and p <= r["Alert below"]:
                    fired.append(f"🔔 **{r['Ticker']}** is below ₹{r['Alert below']:,.2f} (now ₹{p:,.2f})")
            for f in fired:
                st.success(f)

    with t2:
        st.caption("Enter your holdings. Prices are fetched live; nothing is stored on a server.")
        base = st.session_state.get("holdings", pd.DataFrame({"Ticker": ["RELIANCE.NS", "TCS.NS"], "Qty": [10, 5], "Avg buy price": [2400.0, 3500.0]}))
        h = st.data_editor(base, num_rows="dynamic", width="stretch", key="hold_editor")
        st.session_state["holdings"] = h
        h = h.dropna(subset=["Ticker", "Qty", "Avg buy price"])
        if len(h):
            tk = tuple(h["Ticker"].astype(str).str.upper())
            data = D.get_batch(tk, "5d", "1d")
            out = []
            for _, r in h.iterrows():
                t = str(r["Ticker"]).upper()
                d = data.get(t)
                ltp = float(d["Close"].iloc[-1]) if d is not None and len(d) else None
                inv = r["Qty"] * r["Avg buy price"]
                val = None if ltp is None else r["Qty"] * ltp
                out.append({"Ticker": t, "Qty": r["Qty"], "Avg buy": r["Avg buy price"], "LTP": ltp, "Invested": inv, "Value": val,
                            "P&L": None if val is None else val - inv, "P&L %": None if val is None else (val / inv - 1) * 100})
            pf = pd.DataFrame(out)
            tot_i, tot_v = pf["Invested"].sum(), pf["Value"].sum(min_count=1)
            m1, m2, m3 = st.columns(3)
            m1.metric("Invested", f"₹{tot_i:,.0f}")
            m2.metric("Current value", "NA" if pd.isna(tot_v) else f"₹{tot_v:,.0f}")
            m3.metric("Total P&L", "NA" if pd.isna(tot_v) else f"₹{tot_v - tot_i:,.0f}", None if pd.isna(tot_v) else f"{(tot_v / tot_i - 1) * 100:+.2f}%")
            st.dataframe(pf.style.format({"Avg buy": "₹{:,.2f}", "LTP": "₹{:,.2f}", "Invested": "₹{:,.0f}", "Value": "₹{:,.0f}", "P&L": "₹{:+,.0f}", "P&L %": "{:+.2f}%"}, na_rep="NA"),
                         hide_index=True, width="stretch")
            ok = pf.dropna(subset=["Value"])
            if len(ok) > 1:
                st.plotly_chart(CH.donut(ok["Ticker"].tolist(), ok["Value"].tolist(), "Allocation by current value"), width="stretch", key="pf_donut")
            st.download_button("Download holdings (CSV)", h.to_csv(index=False), "holdings.csv", "text/csv")
