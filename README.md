# Kelmarsh Wind Farm Analytics

Interactive analytics dashboard for the Kelmarsh Wind Farm (UK, 6 turbines x 2.05 MW, 12.3 MW).
A Streamlit frontend talks to a FastAPI backend, which reads a DuckDB database of real SCADA data (2016 to 2024).

```
Streamlit (frontend)  --HTTP-->  FastAPI (backend)  --SQL-->  kelmarsh.duckdb (read-only)
```

## Status

- **Working now:** a Streamlit prototype (`app.py`) with all six pages, running on **synthetic sample data** from `src/data.py`.
- **In progress:** the FastAPI backend and connecting the pages to the real data in `kelmarsh.duckdb`.
- **Not decided:** where the app is hosted (candidates: Hugging Face Spaces, Render, Fly.io).

Until the frontend uses the real data, every number shown is illustrative only. Do not use it for operational decisions.

## Getting the code

The database is stored with [Git LFS](https://git-lfs.com). Install it **before** cloning, otherwise
`kelmarsh.duckdb` is only a small pointer file:

```sh
sudo apt install git-lfs      # or: brew install git-lfs
git lfs install
git clone https://gitlab.com/sree9164645/kelmarsh-app.git
```

If you already cloned without LFS, run `git lfs pull` inside the repo.

## Run locally (current prototype)

Python 3.11+ recommended. From the repository directory:

```sh
python3 -m venv .venv
source .venv/bin/activate     # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the URL printed by Streamlit (normally http://localhost:8501).

Once the backend exists, local development runs two processes:

```sh
uvicorn app.main:app --reload --app-dir backend   # API on http://localhost:8000
streamlit run frontend/app.py                     # UI on http://localhost:8501
```

Configuration comes from environment variables (see `.env.example` once added):
`KELMARSH_DB` (database path, default `kelmarsh.duckdb`) and `API_URL` (default `http://localhost:8000`).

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
app.py                   current single-file Streamlit prototype
src/data.py              synthetic sample data (to be replaced by the API)
components/wind_map.*    browser-side turbine animation (HTML/SVG/JS)
tests/                   prototype tests
reference/               approved demos and design mockups
kelmarsh.duckdb          the database (Git LFS)
CLAUDE.md                architecture, rules and target layout for contributors
```

The target layout (`backend/`, `frontend/`, `docs/`) is described in `CLAUDE.md`.

## Tests

```sh
python -m unittest discover -s tests    # current prototype
pytest && ruff check .                  # once the backend exists
```

## Data attribution

Kelmarsh wind farm data, Cubico / Charlie Plumley, Zenodo, CC BY 4.0.
