# Kelmarsh Dashboard

Repo 2 of 2. Interactive analytics dashboard for the Kelmarsh Wind Farm (UK, 6 turbines x 2050 kW, 12.3 MW)
built as a single Streamlit app over a DuckDB database file (`kelmarsh.duckdb`, committed via Git LFS).
The database is built and owned by the `kelmarsh-data-pipeline` repo. This repo is a READ-ONLY consumer:
it never creates tables, runs migrations or writes data. To refresh data, replace the whole file from the pipeline.

Items marked (TBD) are undecided. Do not invent answers for them; ask.

## Architecture
```
app.py + views/ + components/   (Streamlit UI)
        |  calls plain Python functions
        v
kelmarsh/                       (data layer: services, metrics; no Streamlit)
        |  SQL, read-only
        v
kelmarsh.duckdb
```
- One Python process, server-hosted (not static hosting). Hosting provider TBD
  (candidates: Hugging Face Spaces, Render, Fly.io). The host must support Git LFS or receive the database file another way.
- Only `kelmarsh/` touches data or SQL. `kelmarsh/` never imports Streamlit, so it can be tested with plain pytest
  and wrapped in an API later if ever needed.
- Views get data only through `components/data.py`, which wraps `kelmarsh` calls in `st.cache_data` / `st.cache_resource`.
- Queries return aggregated or bounded data, never raw full SCADA history.

## Layout
```
app.py                 entry point: page config, theme, sidebar, dispatch to the selected view, footer
views/                 one module per dashboard page: NAME, DESCRIPTION, render(sel, df). Thin: fetch, transform, render
components/
  ui.py                design tokens (colours), theme CSS, HTML helpers (page_header, card_head, kpi, legend, chip),
                       base_layout() / chart() for Plotly
  sidebar.py           page menu + global filters
  filters.py           per-page filter options (period, month, turbine scope) narrowed from the global Selection
  data.py              the only place views get data from (cached wrappers around kelmarsh/)
  assets/wind_map/     terrain.svg: illustrative background of the Wind Map
kelmarsh/
  constants.py         turbines, rated power, states, seasons
  selection.py         Selection (year, turbines, date range) and filtering
  metrics.py           pure pandas calculations (fleet summary, periods, heatmap, power stats, state runs)
  geo.py               compass names, projection of turbine lat/lon to map pixels
  db.py                read-only DuckDB connection, available years, 10-minute loader (scada_usable + states)
  services/            queries on the precomputed tables: events, quality, wind, history, turbines
tests/                 pytest: fixture_db.py builds a small DuckDB; unit tests, AppTest smoke test of every page,
                       test_real_db.py checks our formulas against the official tables (skipped without the file)
docs/                  design/ (Figma exports, the visual spec); planned: schema.md, metrics.md (pipeline copies)
kelmarsh.duckdb        the database (Git LFS)
```
Do not create a `pages/` folder: Streamlit would turn it into its own multipage navigation.

## Commands
```
pip install -r requirements-dev.txt
streamlit run app.py
pytest && ruff check .
```

## Database
- File: `kelmarsh.duckdb`, DuckDB 2.x storage format (DuckDB 1.x cannot open it). Cloning needs `git-lfs`, otherwise the file is a small pointer.
- Path from env var `KELMARSH_DB` (default `kelmarsh.duckdb` at repo root). Always open with `read_only=True`.
  `.env` is gitignored; `.env.example` is committed.
- One connection per process (`st.cache_resource` in `components/data.py`); use `db.cursor(con)` per query
  (never bare `con.cursor()`: DuckDB cursors do not inherit `SET TimeZone` and fall back to local time).
- Pages read `services/` for events, data quality, wind rose, speed histogram, power curve and the yearly history.
  KPIs, monthly bars, calendar, comparison and the replay still use one year of 10-minute data from `db.load_year`
  (MW / MWh, NaN where the pipeline's `*_ok` quality flags fail) with metrics in `kelmarsh/metrics.py`, which must
  keep matching the official tables (enforced by `tests/test_real_db.py`). Move these to services when practical.
- Data range: 2016-01-03 to 2024-12-31, 10-minute resolution, turbines 1 to 6.
- Timestamps (`ts`, `start_ts`) are `TIMESTAMP WITH TIME ZONE`; set the session to UTC (`SET TimeZone='UTC'`).
  Period columns (`period_start`, `day`, `month`) are `DATE`.
- Units are kW / kWh in the database. Convert to MW / MWh / GWh only at display time.
- Main tables:
  - `turbine`: metadata, rated power, hub height, lat/lon.
  - `scada_10min` (2.8M rows) and view `scada_usable`: raw 10-minute SCADA.
  - `scada_daily` / `scada_monthly` / `scada_yearly`: per-turbine aggregates.
  - `farm_daily` / `farm_monthly` / `farm_yearly`, `farm_meter_10min`: farm level.
  - `turbine_event`, `turbine_state_10min`, `event_monthly`: events and states.
  - `wind_rose_daily`, `wind_speed_hist_daily`, `wind_season`, `power_curve_sample`, `power_quantiles_*`: wind & performance.
  - `quality_monthly`, `data_quality_log`, `quality_flag_def`: data quality.
  - `metric_definition`, `signal_catalog`, `compass_sector`: reference.

## Query rules
- Use bound parameters (`?` / `$name`). Never build SQL with f-strings from user input.
- Daily, monthly and yearly views read the precomputed `scada_*` / `farm_*` tables.
  Only the replay, event timeline and power curve read 10-minute tables.
- Wind rose and speed histogram sum the precomputed `wind_rose_daily` / `wind_speed_hist_daily` counts.
- Every query enforces a maximum date range (replay = 1 day = 6 turbines x 144 rows). Exact limits TBD.
- Validate turbine ids against the `turbine` table; raise `ValueError` for bad input, shown by the view with `st.error`.
- Services return pandas DataFrames with documented columns.
- Do not recompute metrics (capacity factor, availability) differently from `metric_definition` / `docs/metrics.md`.
- If a query is slow, propose a new aggregate table in the pipeline repo. Do not work around it in the app.
- Schema changes arrive from the pipeline repo: update `docs/schema.md`, then adjust queries and tests.

Built: `events.summary`, `quality.month` / `rules`, `wind.rose` / `speed_histogram` / `power_curve`,
`history.yearly`, `turbines.turbines`. Every ranged query is capped at `services.MAX_DAYS` (400).
Originally proposed (confirm before building the rest):
```
turbines()
farm_summary(year)
farm_monthly(year)
timeseries(granularity, turbines, start, end, metric)    granularity = daily | monthly | yearly
replay(date)
compare(turbines, start, end)
events(turbine, start, end, category)
wind_rose(turbine, season)
power_curve(turbine, year)
```

## Frontend rules
Six pages: Farm Overview, Wind Map, Historical Analysis, Turbine Comparison,
Events & Performance, Wind & Seasonal.
- Global filters (year, turbine multi-select, date) in the sidebar, kept in `st.session_state`.
  Year options come from the data (2016 to 2024), not hard-coded.
- Keep view files thin: fetch, transform, render. Put calculations in `kelmarsh/metrics.py`.
- Charts with Plotly via `components/ui.chart()`. One shared constant maps turbine id to colour, used on every page.
- Wind Map: Plotly scatter over the illustrative terrain SVG, turbines at their true lat/lon, click to select,
  playback via `st.fragment(run_every=...)`. Folium is not used.
- Layout uses only columns, tabs, containers and expanders, so designs must be buildable that way.
- Handle empty or partial data with a visible message and a data-completeness note, not an exception.
- Label units on every axis and KPI (kW, m/s, MWh, %).
- Visual spec: exported frames in `docs/design/` (00 component sheet, 01-06 pages, 1440x900). Reuse the tokens and
  helpers in `components/ui.py`; cards are `st.container(key='card_...')`. The Figma MCP server is an optional helper,
  never a dependency.
- Attribution on every page footer: Kelmarsh wind farm data, Cubico / Charlie Plumley, Zenodo, CC BY 4.0.

## Testing
- `kelmarsh/` services are tested against a small fixture DuckDB (2 days x 6 turbines) built in a pytest
  fixture (`tests/fixture_db.py`, precomputed tables derived in SQL), not against the full `kelmarsh.duckdb`.
- Test each service for: valid request, empty range, bad turbine id, range over the limit.
- `tests/test_app.py` runs every page with Streamlit's AppTest and fails on any exception.

## Working agreement
- Run `pytest` and `ruff check .` before saying a task is done.
- Keep this file under 200 lines. Put detail in `docs/`.
