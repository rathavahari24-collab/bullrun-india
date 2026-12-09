"""Plotly figures: live candlestick chart with overlays/oscillators, gauges, heatmap, fundamentals charts."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import GREEN, RED, AMBER, BLUE, PURPLE, CARD, GRID, MUTED
from .config import INTRADAY

TEMPLATE = dict(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#d6deea"), margin=dict(l=10, r=10, t=40, b=10))
OVERLAYS = ["SMA 20", "SMA 50", "SMA 200", "EMA 10", "EMA 20", "EMA 50", "Bollinger Bands", "VWAP", "Supertrend",
            "Parabolic SAR", "Ichimoku Cloud", "Keltner Channel", "Donchian Channel", "Support / Resistance", "Fibonacci"]
PANELS = ["RSI", "MACD", "Stochastic", "Stoch RSI", "ADX / DI", "CCI", "MFI", "Williams %R", "OBV", "CMF", "ATR", "ROC"]
MA_COLORS = {"SMA 20": AMBER, "SMA 50": BLUE, "SMA 200": PURPLE, "EMA 10": "#f472b6", "EMA 20": "#fb923c", "EMA 50": "#22d3ee"}


def _rangebreaks(df, interval):
    idx = pd.DatetimeIndex(df.index)
    if len(idx) < 2:
        return []
    days = pd.date_range(idx.min().normalize(), idx.max().normalize(), freq="B")
    missing = [d.strftime("%Y-%m-%d") for d in days if d not in set(idx.normalize())]
    rb = [dict(bounds=["sat", "mon"])]
    if missing and interval in ("1d", "60m", "30m", "15m", "5m", "1m"):
        rb.append(dict(values=missing))
    if interval in INTRADAY:
        rb.append(dict(bounds=[15.5, 9.25], pattern="hour"))
    return rb if interval not in ("1wk", "1mo") else []


def price_chart(df, interval, chart_type="Candles", overlays=(), panels=(), levels=None, title="", height=None, show_volume=True):
    n_pan = len(panels)
    rows = 1 + (1 if show_volume else 0) + n_pan
    heights = [0.52] + ([0.13] if show_volume else []) + [0.35 / max(n_pan, 1)] * n_pan
    heights = [h / sum(heights) for h in heights]
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.02, row_heights=heights)
    x = df.index
    if chart_type == "Candles":
        fig.add_trace(go.Candlestick(x=x, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"], name="Price",
                                     increasing_line_color=GREEN, increasing_fillcolor=GREEN,
                                     decreasing_line_color=RED, decreasing_fillcolor=RED), row=1, col=1)
    elif chart_type == "Heikin Ashi":
        ha_c = (df["Open"] + df["High"] + df["Low"] + df["Close"]) / 4
        ha_o = ha_c.copy()
        ha_o.iloc[0] = (df["Open"].iloc[0] + df["Close"].iloc[0]) / 2
        for i in range(1, len(df)):
            ha_o.iloc[i] = (ha_o.iloc[i - 1] + ha_c.iloc[i - 1]) / 2
        ha_h, ha_l = pd.concat([df["High"], ha_o, ha_c], axis=1).max(axis=1), pd.concat([df["Low"], ha_o, ha_c], axis=1).min(axis=1)
        fig.add_trace(go.Candlestick(x=x, open=ha_o, high=ha_h, low=ha_l, close=ha_c, name="Heikin Ashi",
                                     increasing_line_color=GREEN, decreasing_line_color=RED), row=1, col=1)
    elif chart_type == "OHLC bars":
        fig.add_trace(go.Ohlc(x=x, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"], name="Price",
                              increasing_line_color=GREEN, decreasing_line_color=RED), row=1, col=1)
    elif chart_type == "Area":
        fig.add_trace(go.Scatter(x=x, y=df["Close"], name="Price", line=dict(color=GREEN, width=2), fill="tozeroy",
                                 fillcolor="rgba(0,192,135,0.10)"), row=1, col=1)
        fig.update_yaxes(range=[df["Close"].min() * 0.995, df["Close"].max() * 1.005], row=1, col=1)
    else:
        fig.add_trace(go.Scatter(x=x, y=df["Close"], name="Price", line=dict(color=GREEN, width=2)), row=1, col=1)

    line = lambda col, name, color, dash=None, width=1.2: fig.add_trace(
        go.Scatter(x=x, y=df[col], name=name, line=dict(color=color, width=width, dash=dash), hoverinfo="y+name"), row=1, col=1)
    for o in overlays:
        if o in MA_COLORS:
            line(o.replace(" ", "_"), o, MA_COLORS[o])
        elif o == "Bollinger Bands":
            fig.add_trace(go.Scatter(x=x, y=df["BB_UP"], name="BB upper", line=dict(color="#94a3b8", width=1)), row=1, col=1)
            fig.add_trace(go.Scatter(x=x, y=df["BB_LOW"], name="BB lower", line=dict(color="#94a3b8", width=1), fill="tonexty",
                                     fillcolor="rgba(148,163,184,0.08)"), row=1, col=1)
            line("BB_MID", "BB mid", "#94a3b8", "dot", 1)
        elif o == "VWAP":
            line("VWAP", "VWAP", "#facc15", None, 1.5)
        elif o == "Supertrend":
            up, dn = df["ST"].where(df["ST_DIR"] == 1), df["ST"].where(df["ST_DIR"] == -1)
            fig.add_trace(go.Scatter(x=x, y=up, name="Supertrend ↑", line=dict(color=GREEN, width=2)), row=1, col=1)
            fig.add_trace(go.Scatter(x=x, y=dn, name="Supertrend ↓", line=dict(color=RED, width=2)), row=1, col=1)
        elif o == "Parabolic SAR":
            fig.add_trace(go.Scatter(x=x, y=df["PSAR"], name="PSAR", mode="markers",
                                     marker=dict(size=3, color=np.where(df["PSAR_DIR"] == 1, GREEN, RED))), row=1, col=1)
        elif o == "Ichimoku Cloud":
            fig.add_trace(go.Scatter(x=x, y=df["ICH_A"], name="Span A", line=dict(color="rgba(0,192,135,0.5)", width=1)), row=1, col=1)
            fig.add_trace(go.Scatter(x=x, y=df["ICH_B"], name="Span B", line=dict(color="rgba(255,82,82,0.5)", width=1), fill="tonexty",
                                     fillcolor="rgba(120,120,180,0.12)"), row=1, col=1)
            line("ICH_TENKAN", "Tenkan", "#38bdf8", None, 1)
            line("ICH_KIJUN", "Kijun", "#f97316", None, 1)
        elif o == "Keltner Channel":
            line("KC_UP", "KC upper", "#22d3ee", "dash", 1)
            line("KC_LOW", "KC lower", "#22d3ee", "dash", 1)
        elif o == "Donchian Channel":
            line("DC_UP", "DC upper", "#a3e635", "dot", 1)
            line("DC_LOW", "DC lower", "#a3e635", "dot", 1)
    if levels:
        for lab, val, color in levels:
            fig.add_hline(y=val, line=dict(color=color, width=1, dash="dot"), annotation_text=lab, annotation_position="right",
                          annotation_font=dict(size=10, color=color), row=1, col=1)
    last = float(df["Close"].iloc[-1])
    fig.add_hline(y=last, line=dict(color="#e5e7eb", width=0.6, dash="dot"), annotation_text=f"{last:,.2f}",
                  annotation_position="right", row=1, col=1)

    r = 2
    if show_volume:
        colors = np.where(df["Close"] >= df["Open"], GREEN, RED)
        fig.add_trace(go.Bar(x=x, y=df["Volume"], marker_color=colors, name="Volume", opacity=0.7), row=r, col=1)
        fig.update_yaxes(title_text="Vol", row=r, col=1)
        r += 1
    for p in panels:
        s = lambda col, name, color, row=r: fig.add_trace(go.Scatter(x=x, y=df[col], name=name, line=dict(color=color, width=1.4)), row=row, col=1)
        hl = lambda y, color="#64748b", row=r: fig.add_hline(y=y, line=dict(color=color, width=0.8, dash="dot"), row=row, col=1)
        if p == "RSI":
            s("RSI_14", "RSI 14", PURPLE); hl(70, RED); hl(30, GREEN)
        elif p == "MACD":
            fig.add_trace(go.Bar(x=x, y=df["MACD_HIST"], name="Histogram", marker_color=np.where(df["MACD_HIST"] >= 0, GREEN, RED), opacity=0.6), row=r, col=1)
            s("MACD", "MACD", BLUE); s("MACD_SIGNAL", "Signal", AMBER)
        elif p == "Stochastic":
            s("STOCH_K", "%K", BLUE); s("STOCH_D", "%D", AMBER); hl(80, RED); hl(20, GREEN)
        elif p == "Stoch RSI":
            s("STOCHRSI_K", "StochRSI %K", BLUE); s("STOCHRSI_D", "%D", AMBER); hl(80, RED); hl(20, GREEN)
        elif p == "ADX / DI":
            s("ADX", "ADX", "#e5e7eb"); s("PDI", "+DI", GREEN); s("MDI", "-DI", RED); hl(20)
        elif p == "CCI":
            s("CCI_20", "CCI 20", AMBER); hl(100, RED); hl(-100, GREEN)
        elif p == "MFI":
            s("MFI_14", "MFI 14", "#22d3ee"); hl(80, RED); hl(20, GREEN)
        elif p == "Williams %R":
            s("WILLR_14", "Williams %R", "#f472b6"); hl(-20, RED); hl(-80, GREEN)
        elif p == "OBV":
            s("OBV", "OBV", GREEN); s("OBV_EMA20", "OBV EMA20", AMBER)
        elif p == "CMF":
            fig.add_trace(go.Bar(x=x, y=df["CMF_20"], name="CMF 20", marker_color=np.where(df["CMF_20"] >= 0, GREEN, RED), opacity=0.7), row=r, col=1)
        elif p == "ATR":
            s("ATR_14", "ATR 14", AMBER)
        elif p == "ROC":
            s("ROC_12", "ROC 12", BLUE); hl(0)
        fig.update_yaxes(title_text=p, row=r, col=1)
        r += 1

    fig.update_layout(**TEMPLATE, title=dict(text=title, x=0.01, font=dict(size=15)), height=height or (460 + 150 * (rows - 1)),
                      xaxis_rangeslider_visible=False, hovermode="x unified", legend=dict(orientation="h", y=1.02, x=0, font=dict(size=10)),
                      dragmode="pan", uirevision=title)
    fig.update_xaxes(showgrid=True, gridcolor=GRID, rangebreaks=_rangebreaks(df, interval))
    fig.update_yaxes(showgrid=True, gridcolor=GRID)
    for i in range(1, rows):
        fig.update_xaxes(rangeslider_visible=False, row=i, col=1)
    return fig


def mini_line(df, cols_colors, title="", height=260, hlines=()):
    fig = go.Figure()
    for col, name, color in cols_colors:
        fig.add_trace(go.Scatter(x=df.index, y=df[col], name=name, line=dict(color=color, width=1.6)))
    for y, color in hlines:
        fig.add_hline(y=y, line=dict(color=color, width=0.8, dash="dot"))
    fig.update_layout(**TEMPLATE, title=dict(text=title, x=0.01, font=dict(size=13)), height=height,
                      legend=dict(orientation="h", y=1.15, font=dict(size=10)))
    fig.update_xaxes(gridcolor=GRID)
    fig.update_yaxes(gridcolor=GRID)
    return fig


def gauge(value, title, height=210):
    v = 50 if value is None else float(value)
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=v, number=dict(font=dict(size=34), suffix=""),
        title=dict(text=title, font=dict(size=14)),
        gauge=dict(axis=dict(range=[0, 100], tickwidth=0, tickfont=dict(size=9)), bar=dict(color="#e5e7eb", thickness=0.22),
                   bgcolor="rgba(0,0,0,0)", borderwidth=0,
                   steps=[dict(range=[0, 30], color="#7f1d1d"), dict(range=[30, 42], color="#b45309"), dict(range=[42, 58], color="#4b5563"),
                          dict(range=[58, 70], color="#15803d"), dict(range=[70, 100], color="#047857")])))
    fig.update_layout(**{**TEMPLATE, "margin": dict(l=20, r=20, t=40, b=5)}, height=height)
    return fig


def heatmap(df):
    """df columns: ticker, name, sector, change_pct, turnover."""
    d = df.dropna(subset=["change_pct", "turnover"]).copy()
    d = d[d["turnover"] > 0]
    d["label"] = d["name"].str.slice(0, 18)
    fig = go.Figure(go.Treemap(
        labels=d["label"], parents=d["sector"], values=d["turnover"], customdata=np.c_[d["change_pct"], d["ticker"]],
        marker=dict(colors=d["change_pct"], colorscale=[[0, "#b91c1c"], [0.5, "#1f2937"], [1, "#059669"]], cmid=0, cmin=-4, cmax=4,
                    line=dict(width=1, color="#0b0f19")),
        texttemplate="<b>%{label}</b><br>%{customdata[0]:+.2f}%", hovertemplate="%{label}<br>%{customdata[0]:+.2f}%<br>%{customdata[1]}<extra></extra>",
        textfont=dict(size=13), pathbar=dict(visible=False)))
    fig.update_layout(**{**TEMPLATE, "margin": dict(l=0, r=0, t=10, b=0)}, height=520)
    return fig


def radar(cat_scores, height=330):
    cats = list(cat_scores)
    vals = [cat_scores[c] for c in cats]
    fig = go.Figure(go.Scatterpolar(r=vals + vals[:1], theta=cats + cats[:1], fill="toself", line=dict(color=GREEN),
                                    fillcolor="rgba(0,192,135,0.25)"))
    fig.update_layout(**TEMPLATE, polar=dict(radialaxis=dict(range=[0, 100], gridcolor=GRID, tickfont=dict(size=9)),
                                              angularaxis=dict(gridcolor=GRID), bgcolor="rgba(0,0,0,0)"), height=height, showlegend=False)
    return fig


def bars(series_dict, title, height=300, unit_div=1e7, unit="₹ Cr"):
    fig = go.Figure()
    palette = [BLUE, GREEN, AMBER, PURPLE]
    for i, (name, s) in enumerate(series_dict.items()):
        if len(s):
            fig.add_trace(go.Bar(x=s.index.strftime("%b %Y"),
                                 y=s.values / unit_div, name=name, marker_color=palette[i % 4]))
    fig.update_layout(**TEMPLATE, barmode="group", title=dict(text=f"{title} ({unit})", x=0.01, font=dict(size=13)), height=height,
                      legend=dict(orientation="h", y=1.15))
    fig.update_yaxes(gridcolor=GRID)
    return fig


def compare_lines(frames, title="Performance (rebased to 100)", height=420):
    fig = go.Figure()
    for name, s in frames.items():
        s = s.dropna()
        if len(s):
            fig.add_trace(go.Scatter(x=s.index, y=s / s.iloc[0] * 100, name=name, line=dict(width=2)))
    fig.update_layout(**TEMPLATE, title=dict(text=title, x=0.01, font=dict(size=14)), height=height, hovermode="x unified",
                      legend=dict(orientation="h", y=1.1))
    fig.update_yaxes(gridcolor=GRID)
    fig.update_xaxes(gridcolor=GRID)
    return fig


def donut(labels, values, title="", height=280):
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.55, textinfo="label+percent",
                           marker=dict(colors=[GREEN, BLUE, AMBER, PURPLE, RED, "#22d3ee", "#f472b6"])))
    fig.update_layout(**TEMPLATE, title=dict(text=title, x=0.01, font=dict(size=13)), height=height, showlegend=False)
    return fig
