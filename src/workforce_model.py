"""Synthetic Workforce Forecasting & Capacity Planning portfolio model."""
from pathlib import Path
import math
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "historical_weekly_demand.csv"
OUT = ROOT / "outputs" / "forecast_capacity_output.csv"
AHT, SHRINKAGE, TARGET, THRESHOLD = 410, 0.30, 0.80, 20
PEAK_FACTOR, DAYS, HOURS = 1.25, 5, 8
PAID_HOURS, HOURLY_COST, AVAILABLE_FTE = 37.5, 18.50, 52

def make_history():
    rng = np.random.default_rng(42)
    dates = pd.date_range("2024-01-01", periods=104, freq="W-MON")
    t = np.arange(len(dates))
    season = 1 + 0.07 * np.sin(2 * np.pi * t / 52)
    demand = np.maximum(1000, 15000 + 18*t + rng.normal(0, 650, len(t))) * season
    return pd.DataFrame({
        "week_start": dates,
        "contacts_offered": np.round(demand).astype(int),
        "aht_seconds": np.round(rng.normal(410, 8, len(t)), 1),
        "abandonment_rate": np.round(rng.uniform(.02, .05, len(t)), 4),
        "actual_staffed_hours": np.round(demand * 410 / 3600 / 0.82, 1),
    })

def erlang_c(load, agents):
    if agents <= load:
        return 1.0
    numerator = (load**agents / math.factorial(agents)) * agents/(agents-load)
    denominator = sum(load**k/math.factorial(k) for k in range(agents)) + numerator
    return numerator/denominator

def service_level(load, agents):
    if agents <= load:
        return 0.0
    return 1 - erlang_c(load, agents) * math.exp(-(agents-load)*THRESHOLD/AHT)

def required_agents(load):
    agents = max(1, math.floor(load)+1)
    while agents < 1000 and service_level(load, agents) < TARGET:
        agents += 1
    if agents >= 1000:
        raise RuntimeError("Staffing calculation did not converge.")
    return agents

def forecast(history, horizon=13):
    df = history.copy()
    df["week_start"] = pd.to_datetime(df["week_start"])
    df = df.sort_values("week_start").reset_index(drop=True)
    df["t"] = np.arange(len(df))
    slope, intercept = np.polyfit(df["t"], df["contacts_offered"], 1)
    df["week_num"] = df["week_start"].dt.isocalendar().week.astype(int)
    seasonal = df.groupby("week_num")["contacts_offered"].mean() / df["contacts_offered"].mean()
    rows = []
    for step in range(1, horizon+1):
        date = df["week_start"].max() + pd.Timedelta(weeks=step)
        trend = intercept + slope*(len(df)-1+step)
        index = float(seasonal.get(int(date.isocalendar().week), 1.0))
        base = max(0, round(trend*index))
        interval_calls = base/(DAYS*HOURS*2)*PEAK_FACTOR
        load = interval_calls*AHT/1800
        net = required_agents(load)
        gross = net/(1-SHRINKAGE)
        rows.append({
            "week_start": date.date().isoformat(), "forecast_week": step,
            "trend_contacts": round(trend), "seasonality_index": round(index,4),
            "base_contacts": base, "upside_contacts": round(base*1.08),
            "downside_contacts": round(base*.93),
            "peak_interval_calls": round(interval_calls,2),
            "offered_load_erlangs": round(load,2), "required_net_agents": net,
            "required_gross_fte": round(gross,1), "available_fte": AVAILABLE_FTE,
            "fte_gap": round(gross-AVAILABLE_FTE,1),
            "weekly_labour_cost_gbp": round(gross*PAID_HOURS*HOURLY_COST,2)
        })
    return pd.DataFrame(rows)

def main():
    if not DATA.exists():
        DATA.parent.mkdir(parents=True, exist_ok=True)
        make_history().to_csv(DATA, index=False)
    history = pd.read_csv(DATA)
    result = forecast(history)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT, index=False)
    print(result.to_string(index=False))
    print(f"\\nSaved: {OUT}")

if __name__ == "__main__":
    main()
