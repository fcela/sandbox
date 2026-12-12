# chronos-experiments

Weekly year-to-date revenue forecasting with [Chronos-3](https://github.com/amazon-science/chronos-forecasting)
(`chronos-forecasting` 3.0), on synthetic data for a fictional leisure and events operator with 14 revenue lines.

Every week one new data point arrives per line. The notebook re-runs the model and produces, for each line:

* quantile forecasts for every remaining week of the year,
* the distribution of the year-to-date total at every remaining quarter end and at year end,
* the probability of clearing any level (for example the plan), read from joint sample paths, so weekly,
  quarterly and annual numbers are consistent with each other.

It then replays every week of 2025 to show the bands tightening and to check calibration, compares three ways of
using a leading indicator whose future values are unknown, and ends with the current week's view for 2026.

## Results

[View the rendered 2025 backtest results](results/README.md), including four quarter-start charts and December totals for all 14 revenue segments.

## Files

| File | What it holds |
| --- | --- |
| `chronos3_cumulative_forecast.ipynb` | The walkthrough. |
| `cumulative.py` | Chronos-3 and seasonal-naive back ends, path building (copula + reconciliation to the aggregation head), scoring. |
| `venue_data.py` | The synthetic data generator: 14 lines, calendar covariates known in advance, a bookings pipeline for the event lines. |
| `requirements.txt` | Python packages. |

## Run

```bash
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace chronos3_cumulative_forecast.ipynb
```

The notebook downloads `amazon/chronos-3-base` from Hugging Face on first use. On a laptop CPU the full 2025
backtest (52 weekly re-runs for two models, plus the pipeline comparison) takes a while; switch `MODEL_ID` to a
smaller size for a quicker pass.

`CHRONOS_DRY_RUN=1` swaps in a randomly initialised model with the same architecture, which checks that every cell
runs without downloading weights. Its forecasts are meaningless.

## The method in one paragraph

Chronos-3 returns quantiles per week, not sample paths, and adding weekly quantiles does not give quantiles of the
total. So: (1) forecast each remaining week's quantiles; (2) ask Chronos-3's aggregation head for the quantiles of
the sum from now to each remaining quarter end; (3) sample paths from the weekly marginals with a Gaussian AR(1)
copula whose correlation makes the sampled year total as wide as the aggregation head says; (4) rank-map each path's
running total at every quarter end onto the aggregation head's quantiles, spreading the change over that quarter's
weeks. All outputs come from those paths.
