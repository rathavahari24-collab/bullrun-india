"""Look and feel: CSS theme, hero banner, scrolling ticker tape, cards and chips."""
import html
import random
from datetime import date

import pandas as pd
import streamlit as st

from .config import APP_NAME, TAGLINE, QUOTES, GREEN, RED, AMBER, MUTED

CSS = """
<style>
:root { --green:#00c087; --red:#ff5252; --amber:#ffb020; --card:#131a2a; --line:#1f2a44; --muted:#8b98a9; }
.stApp { background: radial-gradient(1100px 520px at 12% -8%, #12233f 0%, #0b0f19 58%) fixed; }
.block-container { padding-top: 1.1rem; max-width: 1500px; }
header[data-testid="stHeader"] { background: transparent; }
h1,h2,h3 { letter-spacing: -0.01em; }
section[data-testid="stSidebar"] { background: #0e1424; border-right: 1px solid var(--line); }
.hero { background: linear-gradient(115deg,#0f2a43 0%,#0b6b5c 58%,#00c087 130%); border-radius: 20px; padding: 22px 28px;
        color:#fff; box-shadow: 0 10px 40px rgba(0,192,135,.15); position:relative; overflow:hidden; }
.hero:after { content:"📈"; position:absolute; right:22px; top:8px; font-size:5.2rem; opacity:.16; }
.hero h1 { margin:0; font-size:2.05rem; font-weight:800; }
.hero .tag { opacity:.92; font-size:1.02rem; margin-top:2px; }
.hero .quote { margin-top:12px; font-style:italic; opacity:.95; font-size:.98rem; border-left:3px solid rgba(255,255,255,.55); padding-left:12px; }
.tape { overflow:hidden; white-space:nowrap; background:#0e1424; border:1px solid var(--line); border-radius:12px; padding:9px 0; margin:12px 0 6px 0; }
.tape-inner { display:inline-block; padding-left:100%; animation: scroll 55s linear infinite; }
.tape:hover .tape-inner { animation-play-state: paused; }
@keyframes scroll { 0% {transform: translateX(0);} 100% {transform: translateX(-100%);} }
.tape-item { display:inline-block; margin:0 26px; font-weight:600; font-size:.93rem; }
.tape-item small { color: var(--muted); font-weight:500; margin-right:6px; }
.up { color: var(--green); } .down { color: var(--red); } .flat { color: var(--muted); }
.card { background: var(--card); border:1px solid var(--line); border-radius:16px; padding:14px 18px; height:100%; }
.card .lbl { color: var(--muted); font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; }
.card .val { font-size:1.55rem; font-weight:750; line-height:1.25; }
.card .sub { font-size:.86rem; }
.stockhead { display:flex; align-items:baseline; gap:14px; flex-wrap:wrap; }
.stockhead .nm { font-size:1.5rem; font-weight:800; } .stockhead .px { font-size:2rem; font-weight:800; }
.pill { display:inline-block; padding:3px 12px; border-radius:999px; font-size:.78rem; font-weight:700; margin-right:6px; }
.pill.buy { background:rgba(0,192,135,.16); color:#34d399; } .pill.sell { background:rgba(255,82,82,.16); color:#fb7185; }
.pill.neu { background:rgba(139,152,169,.18); color:#cbd5e1; } .pill.amber { background:rgba(255,176,32,.16); color:#fbbf24; }
.verdict { border-radius:22px; padding:26px 30px; border:1px solid var(--line);
           background: linear-gradient(135deg, rgba(19,26,42,1) 0%, rgba(14,20,36,1) 100%); }
.verdict .act { font-size:2.8rem; font-weight:900; letter-spacing:.01em; line-height:1.1; }
.verdict .meta { color: var(--muted); font-size:.95rem; margin-top:4px; }
.bar { height:10px; border-radius:99px; background:#1f2937; overflow:hidden; margin-top:8px; }
.bar > span { display:block; height:100%; border-radius:99px; }
.sec { display:flex; align-items:center; gap:10px; margin:6px 0 10px 0; }
.sec .ic { font-size:1.35rem; } .sec .t { font-size:1.22rem; font-weight:750; } .sec .s { color:var(--muted); font-size:.88rem; margin-left:6px; }
.news { background: var(--card); border:1px solid var(--line); border-radius:14px; padding:12px 16px; margin-bottom:10px; }
.news a { color:#e6edf3; text-decoration:none; font-weight:650; } .news a:hover { color: var(--green); }
.news .meta { color: var(--muted); font-size:.8rem; margin-top:4px; }
.stTabs [data-baseweb="tab-list"] { gap:6px; flex-wrap:wrap; border-bottom:none; }
.stTabs [data-baseweb="tab"] { background: var(--card); border:1px solid var(--line); border-radius:11px; padding:8px 14px; height:auto; }
.stTabs [aria-selected="true"] { background: linear-gradient(90deg,#00c087,#0a8f6a); color:#fff !important; border-color:transparent; }
.stTabs [data-baseweb="tab-highlight"] { display:none; }
.disclaimer { color:#7c8aa0; font-size:.78rem; border-top:1px solid var(--line); margin-top:30px; padding-top:12px; }
.mind { background: linear-gradient(135deg,#102a2f,#131a2a); border:1px solid #1d4b47; border-radius:16px; padding:16px 20px; height:100%; }
.mind .big { font-size:1.9rem; } .mind b { color:#34d399; }
div[data-testid="stMetric"] { background: var(--card); border:1px solid var(--line); border-radius:14px; padding:10px 14px; }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def quote_of_the_day():
    rnd = random.Random(date.today().toordinal())
    return rnd.choice(QUOTES)


def hero(status_text, status_kind, now_text):
    q, a = quote_of_the_day()
    dot = {"open": GREEN, "pre": AMBER, "closed": RED}.get(status_kind, MUTED)
    st.markdown(f"""
<div class="hero">
  <h1>🐂 {html.escape(APP_NAME)}</h1>
  <div class="tag">{html.escape(TAGLINE)}</div>
  <div class="tag" style="margin-top:8px;font-size:.9rem"><span style="color:{dot}">●</span> {html.escape(status_text)} &nbsp;·&nbsp; {html.escape(now_text)} IST</div>
  <div class="quote">“{html.escape(q)}” <b>- {html.escape(a)}</b></div>
</div>""", unsafe_allow_html=True)


def ticker_tape(df):
    if df is None or len(df) == 0:
        return
    items = []
    for _, r in df.iterrows():
        cls = "up" if r["Change %"] > 0 else "down" if r["Change %"] < 0 else "flat"
        arrow = "▲" if r["Change %"] > 0 else "▼" if r["Change %"] < 0 else "■"
        items.append(f'<span class="tape-item"><small>{html.escape(r["Name"])}</small>{r["Price"]:,.2f} '
                     f'<span class="{cls}">{arrow} {r["Change %"]:+.2f}%</span></span>')
    body = "".join(items) * 2
    st.markdown(f'<div class="tape"><div class="tape-inner">{body}</div></div>', unsafe_allow_html=True)


def section(icon, title, sub=""):
    st.markdown(f'<div class="sec"><span class="ic">{icon}</span><span class="t">{html.escape(title)}</span>'
                f'<span class="s">{html.escape(sub)}</span></div>', unsafe_allow_html=True)


def card(label, value, sub="", sub_class=""):
    st.markdown(f'<div class="card"><div class="lbl">{html.escape(label)}</div><div class="val">{value}</div>'
                f'<div class="sub {sub_class}">{sub}</div></div>', unsafe_allow_html=True)


def pill(text):
    cls = {"Buy": "buy", "Strong Buy": "buy", "Bullish": "buy", "Good": "buy", "Sell": "sell", "Strong Sell": "sell",
           "Bearish": "sell", "Weak": "sell", "Neutral": "neu", "Average": "amber"}.get(text, "neu")
    return f'<span class="pill {cls}">{html.escape(text)}</span>'


def chg_class(v):
    return "up" if v > 0 else "down" if v < 0 else "flat"


def style_signals(df, cols):
    """pandas Styler colouring Buy/Sell/Good/Weak cells."""
    def colour(v):
        s = str(v)
        if s in ("Buy", "Strong Buy", "Bullish", "Good"):
            return "background-color: rgba(0,192,135,.18); color:#34d399; font-weight:700"
        if s in ("Sell", "Strong Sell", "Bearish", "Weak"):
            return "background-color: rgba(255,82,82,.18); color:#fb7185; font-weight:700"
        if s in ("Neutral", "Average", "NA"):
            return "background-color: rgba(139,152,169,.15); color:#cbd5e1"
        return ""
    sty = df.style
    fn = getattr(sty, "map", None) or getattr(sty, "applymap")
    return fn(colour, subset=cols)


def verdict_card(action, color, score, confidence, horizon, note=None):
    extra = f'<div style="margin-top:10px;color:#fbbf24">⚠ {html.escape(note)}</div>' if note else ""
    st.markdown(f"""
<div class="verdict" style="box-shadow: 0 0 0 1px {color}55, 0 14px 50px {color}22;">
  <div class="meta">AI SUGGESTION · {html.escape(horizon)}</div>
  <div class="act" style="color:{color}">{html.escape(action)}</div>
  <div class="meta">Overall score <b style="color:#e5e7eb">{score:.0f}/100</b> &nbsp;·&nbsp; Confidence <b style="color:#e5e7eb">{confidence}%</b></div>
  <div class="bar"><span style="width:{score:.0f}%;background:linear-gradient(90deg,#ff5252,#ffb020,#00c087)"></span></div>
  {extra}
</div>""", unsafe_allow_html=True)


def news_card(r):
    s = {1: pill("Bullish"), -1: pill("Bearish"), 0: pill("Neutral")}[int(r["sent"])]
    when = "" if pd.isna(r["published"]) else r["published"].strftime("%d %b, %H:%M")
    link = html.escape(r["link"] or "#")
    summ = f'<div style="color:#aab6c8;font-size:.85rem;margin-top:4px">{html.escape(r["summary"])}</div>' if r.get("summary") else ""
    st.markdown(f'<div class="news">{s} <a href="{link}" target="_blank">{html.escape(r["title"])}</a>{summ}'
                f'<div class="meta">{html.escape(str(r["source"]))} · {when}</div></div>', unsafe_allow_html=True)


def disclaimer(text):
    st.markdown(f'<div class="disclaimer">⚠️ {html.escape(text)}</div>', unsafe_allow_html=True)
