# Kelmarsh Wind Farm Analytics

Interactive analytics dashboard for the Kelmarsh Wind Farm (UK, 6 turbines x 2.05 MW, 12.3 MW).
A single Streamlit app with a separate data layer, reading a DuckDB database of real SCADA data (2016 to 2024).

```
Streamlit UI (app.py, views/, components/)  -->  data layer (kelmarsh/)  -->  kelmarsh.duckdb (read-only)
```

## Status

All six dashboard pages are operational using real Kelmarsh
wind farm SCADA data.

## Run locally

Install dependencies and launch the application:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://localhost:8501.

The application automatically connects to the existing
kelmarsh.duckdb database in the project directory.
An alternative path can be set using KELMARSH_DB.

No authentication keys are required for local execution.

## Streamlit Cloud deployment

The online application is deployed from the GitHub mirror:
https://github.com/Forenzo/kelmarsh-app

- Branch: main
- Entry point: app.py
- Dependencies: requirements.txt
- Database release: data-v1.0
- Database retrieval: kelmarsh/release_data.py
- Authentication: KELMARSH_GITHUB_TOKEN

Cloud authentication is configured privately in Streamlit
Secrets. The GitLab version uses the existing local database
and does not require these credentials.

## Pages

- **Farm Overview:** fleet KPIs, monthly energy and ranking.
- **Wind Map:** schematic map, 144 ten-minute steps per day, playback, selected rotor, measurements and power history.
- **Historical Analysis:** daily, monthly and yearly energy, and a daily generation calendar.
- **Turbine Comparison:** rankings, monthly heatmap, box plots and a sortable table.
- **Events & Performance:** event timeline, event counts and durations, data completeness.
- **Wind & Seasonal:** wind rose, wind speed histogram, power curve and monthly profile.

Global filters in the sidebar (year, turbines, date range) apply to all pages.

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
components/              shared UI: theme and chart helpers, sidebar, cached data access, wind map (HTML/SVG/JS)
kelmarsh/                data layer, no Streamlit: database access, constants, filters, metrics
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
