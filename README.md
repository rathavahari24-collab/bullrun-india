# 🐂 BullRun India: NSE & BSE Stock Analyzer

A Streamlit app for Indian investors that combines **technical analysis, fundamental analysis, an AI direction model and live news**
into one ready-made suggestion (Strong Buy / Buy / Hold / Sell / Strong Sell) with entry, stop-loss and targets.

## Features
| Section | What you get |
|---|---|
| 🏠 Market | Index cards (NIFTY, SENSEX, BANK NIFTY, VIX...), scrolling ticker tape, sector heat map, breadth, top gainers/losers |
| 📈 Live chart | Candles / Heikin Ashi / OHLC / line / area, 15 overlays, 12 indicator panels, auto-refresh, 1 min to 1 month |
| 🛠️ Technical | Summary gauges + multi-timeframe table, trend, momentum, volatility, volume, pivots / swing S&R / Fibonacci, 15 candlestick patterns |
| 🏦 Fundamental | Valuation, profitability, growth, health, cash flow, Piotroski F-score, Altman Z, Graham number, ownership, analyst targets, statements |
| 🎯 AI suggestion | Weighted score (Technical 45, AI 20, Fundamental 20, News 10, Market 5), reasons, risk flags, trade plan, position sizing, Excel report |
| 📰 News | Live headlines (ET, Moneycontrol, Mint, Business Standard, FE, Google News) with sentiment |
| 🔎 Screener & compare | 13 pre-built scans over NIFTY 50/100/500 or the **entire NSE**, side-by-side stock comparison |
| ⭐ Watchlist & portfolio | Watchlist, price alerts, P&L tracker, CSV import/export |
| 🧰 Learn & tools | SIP / lumpsum / risk-reward calculators, indicator guide, investor mindset |

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
Offline self-test (no internet): `python tests/smoke_test.py`

## Deploy free
Push this folder to GitHub, open https://share.streamlit.io, choose the repo and `app.py`.

## Data and limits (please read)
* Prices, fundamentals and statements come from **Yahoo Finance** (`yfinance`): near-live, can be **delayed up to ~15 minutes**, and may be rate limited.
* Company lists come from NSE's official archive files; the BSE list is fetched best-effort and the app falls back gracefully.
* For true tick-by-tick data use a broker API (Zerodha Kite Connect, Angel One SmartAPI, Upstox, Fyers). All network calls are in `core/data.py`.
* Intraday history limits (Yahoo): 1 min = 7 days, 5-30 min = 60 days, 1 hour = 730 days.

## Structure
```
app.py            main layout and sidebar
core/             data, universe, indicators, signals, fundamentals, ml, news, suggestion, charts, ui
views/            one file per tab
tests/            offline mocks + smoke test
data/             bundled fallback company list
```

## Disclaimer
Educational tool, **not investment advice**. Signals come from rules and statistical models and can be wrong. Consult a SEBI-registered
adviser before investing. If you plan to publish buy/sell recommendations publicly or commercially, check SEBI's regulations for investment
advisers and research analysts.
