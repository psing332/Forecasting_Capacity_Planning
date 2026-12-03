# Workforce Forecasting & Capacity Planning

An end-to-end workforce planning portfolio case study covering demand forecasting, Erlang C staffing, shrinkage gross-up, scenario analysis and management reporting.

## Project objective
Demonstrate how a workforce/business analyst translates demand history into a forward-looking staffing and cost view, identifies capacity risk and frames operational decisions.

## Project structure
- `src/workforce_model.py` — reproducible Python model with synthetic data generation, trend/seasonality forecast and Erlang C staffing.
- `requirements.txt` — Python dependencies.
- `PROJECT_PLAN.md` — development roadmap.

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python src/workforce_model.py
```
The script creates synthetic weekly history under `data/` and forecast/capacity output under `outputs/`.

## Method
1. Generate 104 weeks of synthetic weekly contact demand.
2. Estimate a linear trend and week-of-year seasonal indices.
3. Produce a 13-week base forecast with +8% upside and -7% downside sensitivities.
4. Translate weekly demand into an illustrative peak 30-minute interval.
5. Use Erlang C to estimate net agents for an 80% service level within 20 seconds.
6. Gross up for 30% shrinkage and estimate weekly labour cost.

## Illustrative assumptions
AHT 410 seconds; shrinkage 30%; peak factor 1.25; 5 operating days; 8 hours/day; 37.5 paid hours/FTE/week; loaded hourly cost £18.50; available staffing 52 FTE. These are demonstration assumptions, not employer benchmarks.

## Limitations
This is a portfolio prototype, not a production workforce scheduling engine. It simplifies weekly demand into a peak interval and does not model intraday arrival profiles, skills/queues, multi-skill routing, schedule efficiency, breaks or interval-level staffing. Validate forecast performance with rolling-origin backtesting (WAPE, bias and horizon-level error) before operational use.

## Data ethics
All data is synthetic. No confidential American Express, customer, colleague or employer information is included.

## Roadmap
See [PROJECT_PLAN.md](PROJECT_PLAN.md). Next priorities are forecast backtesting, interval-level demand modelling and a Power BI executive dashboard.
