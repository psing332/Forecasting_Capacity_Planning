"""
Workforce Forecasting & Capacity Planning
Synthetic portfolio case study. No employer/customer data is used.
"""
from __future__ import annotations
import math
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "historical_weekly_demand.csv"
OUTPUT = ROOT / "outputs" / "python_forecast_capacity.csv"

AHT_SECONDS = 410
SHRINKAGE = 0.30
SERVICE_LEVEL_TARGET = 0.80
ANSWER_THRESHOLD_SECONDS = 20
PEAK_FACTOR = 1.25
OPERATING_DAYS = 5
HOURS_PER_DAY = 8
WEEKLY_PAID_HOURS = 37.5
LOADED_HOURLY_COST_GBP = 18.50
AVAILABLE_FTE = 52

def erlang_c(traffic: float, agents: int) -> float:
    """Probability an arriving contact waits, using Erlang C."""
    if agents <= traffic:
        return 1.0
    numerator = (traffic ** agents / math.factorial(agents)) * (agents / (agents - traffic))
    denominator = sum(traffic ** k / math.factorial(k) for k in range(agents)) + numerator
    return numerator / denominator

def service_level(traffic: float, agents: int, aht: float, threshold: float) -> float:
    if agents <= traffic:
        return 0.0
    return 1 - erlang_c(traffic, agents) * math.exp(-(agents - traffic) * threshold / aht)

def required_agents(traffic: float, aht: float, threshold: float, target: float) -> int:
    agents = max(1, math.floor(traffic) + 1)
    while agents < 1000 and service_level(traffic, agents, aht, threshold) < target:
        agents += 1
    if agents >= 1000:
        raise RuntimeError("Staffing search did not converge; inspect inputs.")
    return agents

def build_forecast(history: pd.DataFrame, horizon: int = 13) -> pd.DataFrame:
    """Trend regression with week-of-year seasonal indices."""
    df = history.copy()
    df["week_start"] = pd.to_datetime(df["week_start"])
    df = df.sort_values("week_start").reset_index(drop=True)
    df["t"] = np.arange(len(df))
    slope, intercept = np.polyfit(df["t"], df["contacts_offered"], 1)
    week_num = df["week_start"].dt.isocalendar().week.astype(int)
    seasonal = df.assign(week_num=week_num).groupby("week_num")["contacts_offered"].mean()
    overall = df["contacts_offered"].mean()
    seasonal = seasonal / overall
    last_date = df["week_start"].max()
    last_t = len(df) - 1
    out = []
    for step in range(1, horizon + 1):
        future_date = last_date + pd.Timedelta(weeks=step)
        future_t = last_t + step
        trend = intercept + slope * future_t
        index = float(seasonal.get(int(future_date.isocalendar().week), 1.0))
        base = max(0, trend * index)
        out.append({
            "week_start": future_date.date().isoformat(),
            "forecast_week": step,
            "trend_contacts": round(trend),
            "seasonality_index": index,
            "base_contacts": round(base),
            "upside_contacts": round(base * 1.08),
            "downside_contacts": round(base * 0.93),
        })
    return pd.DataFrame(out)

def build_capacity(forecast: pd.DataFrame) -> pd.DataFrame:
    """Convert weekly forecast to illustrative peak-interval staffing."""
    results = []
    for row in forecast.itertuples(index=False):
        interval_calls = row.base_contacts / (OPERATING_DAYS * HOURS_PER_DAY * 2) * PEAK_FACTOR
        traffic = interval_calls * AHT_SECONDS / 1800
        net_agents = required_agents(traffic, AHT_SECONDS, ANSWER_THRESHOLD_SECONDS, SERVICE_LEVEL_TARGET)
        gross_fte = net_agents / (1 - SHRINKAGE)
        results.append({
            "week_start": row.week_start,
            "base_contacts": row.base_contacts,
            "peak_interval_calls": round(interval_calls, 2),
            "offered_load_erlangs": round(traffic, 2),
            "required_net_agents": net_agents,
            "required_gross_fte": round(gross_fte, 1),
            "available_fte": AVAILABLE_FTE,
            "fte_gap": round(gross_fte - AVAILABLE_FTE, 1),
            "weekly_labour_cost_gbp": round(gross_fte * WEEKLY_PAID_HOURS * LOADED_HOURLY_COST_GBP, 2),
        })
    return pd.DataFrame(results)

def main() -> None:
    history = pd.read_csv(DATA)
    forecast = build_forecast(history)
    capacity = build_capacity(forecast)
    result = forecast.merge(capacity, on=["week_start", "base_contacts"], suffixes=("", "_capacity"))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT, index=False)
    print(result.to_string(index=False))
    print(f"\nSaved: {OUTPUT}")

if __name__ == "__main__":
    main()
