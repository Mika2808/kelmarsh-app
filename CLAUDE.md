# Kelmarsh Dashboard

Repo 2 of 2. Interactive analytics dashboard for the Kelmarsh Wind Farm (UK, 6 turbines x 2050 kW, 12.3 MW)
built with Streamlit over a DuckDB database file (`kelmarsh.duckdb`, committed via Git LFS).
The database is built and owned by the `kelmarsh-data-pipeline` repo. This repo is a READ-ONLY consumer:
it never creates tables, runs migrations or writes data. To refresh data, replace the whole file from the pipeline.

Items marked (TBD) are undecided. Do not invent answers for them; ask.

## Architecture
```
Streamlit (frontend)  --HTTP-->  FastAPI (backend)  --SQL-->  kelmarsh.duckdb (read-only)
```
- Server-hosted Python app (not static hosting). Hosting provider TBD (candidates: Hugging Face Spaces, Render, Fly.io).
  The host must support Git LFS or receive the database file another way.
- Streamlit never opens the database. All data goes through the API. All SQL lives in `backend/app/db/` + `services/`.
- The API returns aggregated or bounded data, never raw full SCADA history.

## Layout
Current state: a single-file prototype (`app.py`, `src/data.py` synthetic data, `components/wind_map.*`).
Target layout:
```
backend/app/
  main.py          app factory, lifespan (open/close DuckDB connection)
  api/             routers, one per dashboard page
  services/        query + business logic
  db/              connection, SQL files or query builders
  schemas/         Pydantic v2 response models
backend/tests/
frontend/
  app.py           entry point, global sidebar filters
  pages/           one file per dashboard page
  components/      reusable chart / KPI components
  api_client.py    the only place that fetches data
docs/design/       exported Figma wireframes (visual spec)
docs/schema.md     copy of the schema contract (source of truth: pipeline repo, notebook 05)
docs/metrics.md    copy of metric definitions (source of truth: pipeline repo, notebook 06)
kelmarsh.duckdb    the database (Git LFS)
```

## Commands (planned, update when they exist)
```
uvicorn app.main:app --reload --app-dir backend     # API
streamlit run frontend/app.py                       # UI
pytest && ruff check .
```
Current prototype: `streamlit run app.py`, tests with `python -m unittest discover -s tests`.

## Database
- File: `kelmarsh.duckdb`, DuckDB 1.x/2.x format. Cloning needs `git-lfs`, otherwise the file is a small pointer.
- Path from env var `KELMARSH_DB` (default `kelmarsh.duckdb` at repo root). Always open with `read_only=True`.
- One connection opened in the FastAPI lifespan, closed on shutdown; use a cursor per request (`con.cursor()`).
- Frontend config: `API_URL` env var (default `http://localhost:8000`). `.env` is gitignored; `.env.example` is committed.
- Data range: 2016-01-03 to 2024-12-31, 10-minute resolution, turbines 1 to 6.
- Timestamps (`ts`, `start_ts`) are `TIMESTAMP WITH TIME ZONE`; set the session to UTC (`SET TimeZone='UTC'`)
  and return ISO 8601 UTC. Period columns (`period_start`, `day`, `month`) are `DATE`.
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
- Validate turbine ids against the `turbine` table; reject bad input (422 in the API).
- Do not recompute metrics (capacity factor, availability) differently from `metric_definition` / `docs/metrics.md`.
- If a query is slow, propose a new aggregate table in the pipeline repo. Do not work around it in the app.
- Schema changes arrive from the pipeline repo: update `docs/schema.md`, then adjust queries and tests.

Proposed endpoints (confirm before building):
```
GET /turbines
GET /farm/summary?year=
GET /farm/monthly?year=
GET /timeseries?granularity=daily|monthly|yearly&turbines=&start=&end=&metric=
GET /replay?date=YYYY-MM-DD
GET /compare?turbines=&start=&end=
GET /events?turbine=&start=&end=&category=
GET /wind/rose?turbine=&season=
GET /wind/power-curve?turbine=&year=
```

## Frontend rules
Six pages: Farm Overview, Interactive Wind Map, Historical Analysis, Turbine Comparison,
Events & Performance, Wind & Seasonal Analysis.
- Global filters (year, turbine multi-select, date) in the sidebar, kept in `st.session_state`.
  Year options come from the data (2016 to 2024), not hard-coded.
- Fetch through `api_client.py` and wrap calls in `st.cache_data(ttl=...)`.
- Keep page files thin: fetch, transform, render.
- Charts with Plotly. One shared constant maps turbine id to colour, used on every page.
- Map (TBD): Plotly for the animated 10-minute replay (slider or animation frame); Folium via streamlit-folium for a static turbine location map only.
- Layout uses only columns, tabs, containers and expanders, so designs must be buildable that way.
- Handle empty or partial data with a visible message and a data-completeness note, not an exception.
- Label units on every axis and KPI (kW, m/s, MWh, %).
- Visual spec: exported frames in `docs/design/`. Do not depend on the Figma MCP server.
- Attribution on every page footer: Kelmarsh wind farm data, Cubico / Charlie Plumley, Zenodo, CC BY 4.0.

## Testing
- Backend tests use FastAPI's TestClient against a small fixture DuckDB (a few days x 6 turbines)
  built in a pytest fixture, not against the full `kelmarsh.duckdb`. No Docker needed.
- Test each endpoint for: valid request, empty range, bad turbine id, range over the limit.

## Working agreement
- Run `pytest` and `ruff check .` before saying a task is done.
- Keep this file under 200 lines. Put detail in `docs/`.
