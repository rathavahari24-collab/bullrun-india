"""Calculators for investors: SIP, lumpsum, position sizing."""
import numpy as np
import pandas as pd


def sip_projection(monthly, annual_rate, years, step_up=0.0):
    """Month-by-month SIP value; step_up = yearly increase in the SIP amount (fraction)."""
    r = annual_rate / 12          # nominal monthly rate, as most Indian SIP calculators use
    value, invested, rows = 0.0, 0.0, []
    amt = monthly
    for m in range(1, int(years * 12) + 1):
        if m > 1 and (m - 1) % 12 == 0:
            amt *= (1 + step_up)
        value = (value + amt) * (1 + r)
        invested += amt
        if m % 12 == 0:
            rows.append({"Year": m // 12, "Invested": invested, "Value": value})
    return pd.DataFrame(rows)


def lumpsum(amount, annual_rate, years):
    return amount * (1 + annual_rate) ** years


def position_size(capital, risk_pct, entry, stop):
    risk_cash = capital * risk_pct / 100
    per_share = abs(entry - stop)
    if per_share <= 0:
        return {"qty": 0, "risk_cash": risk_cash, "exposure": 0.0}
    qty = int(risk_cash // per_share)
    return {"qty": qty, "risk_cash": risk_cash, "exposure": qty * entry}
