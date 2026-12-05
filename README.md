# Kelmarsh Wind Farm Analytics

Streamlit front end for the Kelmarsh Applied IT project. This first prototype follows the six-page Figma design and includes the approved browser-side turbine animation. All measurements are synthetic; do not use them for operational decisions.

## Run locally

Python 3.11+ recommended. From the repository directory:

```sh
python3 -m venv .venv
source .venv/bin/activate  # macOS/Linux
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Open the URL printed by Streamlit (normally http://localhost:8501).

## Pages

- Farm Overview: fleet KPIs, monthly energy and ranking.
- Wind Map: illustrative map, 144 daily ten-minute steps, playback, selected rotor, measurements and up to six hours of power history (within selected day).
- Historical Analysis: aggregation and daily generation calendar.
- Turbine Comparison: rankings, monthly heatmap, box plots and sortable table.
- Events & Performance: synthetic timeline, event counts/durations and completeness.
- Wind & Seasonal: wind rose, histogram, power curve and monthly profile.

Global filters apply to all pages. The 2024 and 2025 datasets are deterministic synthetic samples, not downloaded SCADA data. The real-data range and schema will be determined by the processing team. No database or credentials are required. The map is schematic and not georeferenced. Rotor playback is visual; it is not a physical dynamic simulation. Missing data is shown as missing, not zero. Energy sums represent recorded intervals; capacity factor uses expected intervals; illustrative availability excludes missing records and counts standby/curtailment as available. Definitions must be approved against the real dataset before publication.

`src/data.py` defines a replaceable sample data provider; `components/wind_map.py` embeds a local HTML/SVG/JS visualization. The original approved demos and design mockup are preserved in `reference/`. Sidebar and colors approximate the Figma screenshots; the complete UI has not been visually regression-tested. The prototype does not implement all mockup filters, previous-year comparison, or real event validation yet.

## Data integration (planned)

The separate `kelmarsh-data-processing` repository prepares the validated data. Add a read-only PostgreSQL/TimescaleDB provider when the schema is agreed; a local DuckDB provider can also be evaluated separately. Query only the selected time range and signals, using database-side aggregation for long time spans. Never commit data, credentials or `.env` files. Store database connection settings outside source control.

## Tests

```sh
python -m unittest discover -s tests
```

Dataset attribution for the planned real-data connection: Kelmarsh wind farm data, Cubico / Charlie Plumley, Zenodo, CC BY 4.0, as described in the companion repository. No actual Zenodo data is bundled here.
