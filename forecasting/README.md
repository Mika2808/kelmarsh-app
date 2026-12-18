# Chronos-2 experiments (v0.1)

Offline CPU-only, zero-shot forecasting. No changes to the Streamlit app,
historical database, or deployment dependencies.

## Install

Python 3.12 recommended. From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
# Linux x86-64 CPU wheel compatible with AutoGluon 1.6.1:
python -m pip install 'torch>=2.10,<2.14' --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r forecasting/requirements.txt
```

On macOS, omit the Linux PyTorch index command; the standard PyTorch package
supports CPU. No GPU or account with a model provider is required. The model
weights are downloaded from Hugging Face on first use.

## Prepare and inspect actual coverage

```bash
python -m forecasting.prepare --db /path/to/kelmarsh.duckdb
# Or omit --db to use the existing release downloader (KELMARSH_GITHUB_TOKEN).
```

Uses DuckDB 2.x and the existing read-only connection. The app documentation
reports six turbines and ten-minute SCADA from 2016-01-03 to 2024-12-31.
The command records actual schema, timestamp bounds, counts by turbine and year,
and hourly valid counts in `data/forecasting/coverage.json`. It writes
`hourly.parquet`, a regular UTC hour-start grid (timezone-naive timestamps only
for AutoGluon). Wind speed is in m/s and mean active power is in kW.
By default all six quality-approved finite ten-minute values are required per
signal. Incomplete hours are retained with null targets and sample counts;
true zero power is retained. The optional --min-samples relaxes the threshold.
No interpolation or data from the future is used in evaluation.

## Run historical evaluation

```bash
python -m forecasting.validate --target wind_ms --origin 2024-10-01 --horizon 48
python -m forecasting.validate --target power_kw --origin 2024-10-01 --horizon 48
```

Omit --origin to evaluate four quarterly origins in 2024. Repeat --origin
for a custom rolling-origin evaluation. The model uses the other physical
signal as a past-only covariate and joint predictions across turbines.
The weather measurements in the holdout are never supplied to the model.
AutoGluon registers the pretrained amazon/chronos-2 checkpoint without any
fine-tuning. Use --context 8192 for the maximum model context or --context 2048
(the default) for faster CPU results; the default checkpoint is pinned, and --revision can override it.
The model sees only recent context; earlier historical data instead contributes
to the month/hour climatology baseline. Weekly naive uses only the seven days
before each origin, repeated across longer horizons; missing baseline values
fall back to historical climatology.

Outputs per target: forecasts.parquet (actual values, Chronos point forecast
and P10/P50/P90, baselines, origin), metrics.csv (MAE, RMSE, bias, observed hours,
empirical interval coverage), run.json (configuration), and an AutoGluon predictor.
Metric rows are pooled across observed turbine-hours and also broken out by turbine.
A wider interval does not imply skill, and quantiles are marginal, not simultaneous
annual uncertainty bounds.

## CPU GitHub Actions

The branch-only workflow runs unit tests and the release-backed preparation
and runs a 48-hour October 2024 comparison for both targets. The built-in
read-only repository token retrieves the pinned private release asset using the
existing checksum-verifying downloader. The workflow retains coverage, metrics,
predictions and configuration as private repository artifacts, not git commits.
If the release fetch is blocked, run locally with a downloaded database.

## Future annual experiment

Short-range validation is an initial implementation check, not evidence that
hour-by-hour wind can be predicted a year ahead. Do not recursively fill 2025
from point forecasts and call it a measured or reliable weather trajectory.
Next compare long-horizon seasonal/daily baselines, validate withheld full years,
and generate an explicitly labeled probabilistic annual scenario. No 2025
observations are required for this prototype. Historical measurements are
attributed to Kelmarsh wind farm data, Cubico / Charlie Plumley, Zenodo, CC BY 4.0.
