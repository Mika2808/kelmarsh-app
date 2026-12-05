# Kelmarsh Wind Farm Analytics

Interactive analytics dashboard for the Kelmarsh Wind Farm (UK, 6 turbines x 2.05 MW, 12.3 MW).
A single Streamlit app with a separate data layer, reading a DuckDB database of real SCADA data (2016 to 2024).

```
Streamlit UI (app.py, views/, components/)  -->  data layer (kelmarsh/)  -->  kelmarsh.duckdb (read-only)
```

## Status

- **Working now:** all six pages on the **real data** in `kelmarsh.duckdb`, styled after the Figma prototype
  (`docs/design/`). Events, data quality, wind and yearly history read the pipeline's precomputed tables; the other
  views calculate from one year of 10-minute data, and their energy, capacity factor, wind speed and availability
  match the official tables.
- **Next:** move the remaining views to the precomputed daily / monthly tables.
- **Not decided:** where the app is hosted (candidates: Hugging Face Spaces, Render, Fly.io).

## Getting the code

The database is stored with [Git LFS](https://git-lfs.com). Install it **before** cloning, otherwise
`kelmarsh.duckdb` is only a small pointer file:

```sh
sudo apt install git-lfs      # or: brew install git-lfs
git lfs install
git clone https://gitlab.com/sree9164645/kelmarsh-app.git
```

If you already cloned without LFS, run `git lfs pull` inside the repo.

## Run locally

Python 3.11+ recommended. From the repository directory:

```sh
python3 -m venv .venv
source .venv/bin/activate     # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt   # requirements.txt alone if you only run the app
python -m streamlit run app.py
```

Open the URL printed by Streamlit (normally http://localhost:8501).

The database path comes from the `KELMARSH_DB` environment variable (default `kelmarsh.duckdb` at the repo root).
The file is in DuckDB 2.x format, so `duckdb` 2.x is required (DuckDB 1.x cannot open it).

## Pages

- **Farm Overview:** fleet KPIs with change against the previous year, monthly energy and ranking.
- **Wind Map:** turbines at their true positions on an illustrative terrain, 144 ten-minute steps per day with
  playback, per-turbine wind arrows; click a turbine for its measurements and last 6 hours of power.
- **Historical Analysis:** daily, monthly and yearly metrics against the previous year, and a daily generation calendar.
- **Turbine Comparison:** rankings, monthly heatmap, box plots and a sortable table.
- **Events & Performance:** state timeline per day, event counts and durations, monthly data completeness and the
  validation rules.
- **Wind & Seasonal:** wind rose, wind speed histogram, power curve and monthly profile.

Global filters in the sidebar (year, turbines, date range) apply to all pages; each page adds its own filters
(period, metric, season, ...) inside that selection.

## Data

`kelmarsh.duckdb` (about 320 MB) is produced by the `kelmarsh-data-pipeline` repository. This repo only reads it.
To refresh the data, replace the file with a new export from the pipeline and commit it (it goes through LFS automatically).

- 10-minute SCADA for 6 turbines, 2016-01-03 to 2024-12-31, timestamps in UTC.
- Precomputed daily, monthly and yearly tables per turbine and for the whole farm.
- Events, turbine states, wind rose and histogram counts, power curve samples and data quality tables.
- Units are kW and kWh in the database. The dashboard converts to MW, MWh or GWh for display.
- Metric definitions (capacity factor, availability, coverage) are in the `metric_definition` table.

Missing data is shown as missing, not zero.

## Project layout

```
app.py                   entry point: sidebar, page dispatch, footer
views/                   one module per dashboard page
components/              shared UI: design tokens, theme and chart helpers, sidebar, page filters, cached data access
kelmarsh/                data layer, no Streamlit: database access, constants, filters, metrics, map geometry
kelmarsh/services/       queries on the precomputed tables (events, quality, wind, yearly history, turbines)
docs/design/             exported Figma frames: the visual spec
tests/                   pytest: unit tests on a small generated database, every-page smoke test, real-data check
kelmarsh.duckdb          the database (Git LFS)
CLAUDE.md                architecture and rules for contributors
```

## Tests

```sh
pytest && ruff check .
```

## Data attribution

Kelmarsh wind farm data, Cubico / Charlie Plumley, Zenodo, CC BY 4.0.
