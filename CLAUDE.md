# Kelmarsh Dashboard

Repo 2 of 2. Interactive analytics dashboard for the Kelmarsh Wind Farm (UK, 6 turbines, 12.3 MW):
a Streamlit frontend and a FastAPI backend over a PostgreSQL + TimescaleDB database.
The database is built and owned by the `kelmarsh-data-pipeline` repo. This repo is a READ-ONLY consumer:
it never creates tables, runs migrations or writes data.

Items marked (TBD) are undecided. Do not invent answers for them; ask.

## Architecture
```
Streamlit (frontend)  --HTTP-->  FastAPI (backend)  --SQL-->  PostgreSQL + TimescaleDB (read-only role)
```
- Streamlit never connects to the database directly. All data goes through the API.
- The API returns aggregated or bounded data, never raw full SCADA history.

## Layout
```
backend/app/
  main.py          app factory, lifespan (create/dispose DB engine)
  api/             routers, one per dashboard page
  services/        query + business logic
  db/              engine, session, SQL files or query builders
  schemas/         Pydantic v2 response models
backend/tests/
frontend/
  app.py           entry point, global sidebar filters
  pages/           one file per dashboard page
  components/      reusable chart / KPI components
  api_client.py    the only place that calls the backend
docs/design/       exported Figma wireframes (visual spec)
docs/schema.md     copy of the schema contract (source of truth: pipeline repo, notebook 05)
docs/metrics.md    copy of metric definitions (source of truth: pipeline repo, notebook 06)
```

## Commands (planned, update when they exist)
```
uvicorn app.main:app --reload --app-dir backend     # API
streamlit run frontend/app.py                       # UI
pytest && ruff check .
```

## Backend rules
- SQLAlchemy 2.0 with psycopg 3 (driver choice TBD if async is needed). Use `text()` with bound parameters for time-series SQL (`time_bucket`, aggregates). Never build SQL with f-strings.
- ORM only for small static tables (`turbine`).
- Daily, monthly and yearly views read `scada_daily` / `scada_monthly`. Only the replay, power curve and wind rose endpoints read `scada_10min`.
- Every endpoint enforces a maximum date range (replay = 1 day = 6 turbines x 144 rows). Exact limits TBD.
- Validate turbine ids against the `turbine` table; return 422 for bad input.
- Pydantic v2 models for every response. Timestamps returned as ISO 8601 UTC.
- Do not recompute metrics (capacity factor, availability) differently from `docs/metrics.md`.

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

## Database connection
- Config from environment: `DATABASE_URL` pointing at a read-only DB role. `.env` is gitignored; `.env.example` is committed.
- One engine created at startup via FastAPI lifespan, disposed on shutdown. Small, fixed pool size; set a statement timeout.
- Local DB comes from the pipeline repo's docker compose. Do not add a second DB definition here.
- If a query is slow, propose an index or aggregate in the pipeline repo. Do not work around it in the app.
- Schema changes arrive from the pipeline repo: update `docs/schema.md`, then adjust queries and tests.

## Frontend rules
Six pages: Farm Overview, Interactive Wind Map, Historical Analysis, Turbine Comparison,
Events & Performance, Wind & Seasonal Analysis.
- Global filters (year, turbine multi-select, date) in the sidebar, kept in `st.session_state`.
- Fetch through `api_client.py` and wrap calls in `st.cache_data(ttl=...)`.
- Keep page files thin: fetch, transform, render.
- Charts with Plotly. One shared constant maps turbine id to colour, used on every page.
- Map (TBD): Plotly for the animated 10-minute replay (slider or animation frame); Folium via streamlit-folium for a static turbine location map only.
- Layout uses only columns, tabs, containers and expanders, so designs must be buildable that way.
- Handle empty or partial data with a visible message and a data-completeness note, not an exception.
- Label units on every axis and KPI (kW, m/s, MWh, %).
- Visual spec: exported frames in `docs/design/`. Do not depend on the Figma MCP server.

## Testing
- Backend integration tests need Postgres + TimescaleDB in Docker with a small seeded fixture (a few days x 6 turbines).
- Test each endpoint for: valid request, empty range, bad turbine id, range over the limit.

## Working agreement
- Run `pytest` and `ruff check .` before saying a task is done.
- Keep this file under 200 lines. Put detail in `docs/`.
