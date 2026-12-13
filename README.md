# S.H.I.E.L.D. Doomsday Readiness Command Center

> Nick Fury hired me as Chief Data Officer. I had 4 days to build the analytics platform that gets Earth ready for *Avengers: Doomsday* (Dec 18, 2026).

A fan-made, end-to-end data engineering + BI project: raw MCU data → Python ingest → DuckDB → dbt medallion layers → data quality tests themed as Infinity Stones → a regression forecast → a single-page dashboard.

**Live dashboard: https://jalblas.github.io/doomsday/**

![dashboard](docs/dashboard.png)

## What it does

| Marvel theme | The real skill |
|---|---|
| **Sacred Timeline (bronze)** | Python lands the raw CSVs in DuckDB untouched (all varchar, plus load metadata) |
| **Snap-proof pipeline** | Idempotent `CREATE OR REPLACE` loads: delete half the data, re-run, everything comes back |
| **Medallion multiverse** | dbt silver views (typing, cleaning) → gold star schema (`dim_film`, `dim_character`, `dim_phase`, `fct_appearance`, `fct_box_office`) |
| **Infinity Stones of data quality** | 48 dbt tests, each tagged with one dimension: Space = completeness, Time = timeliness, Reality = accuracy, Power = validity, Mind = consistency, Soul = uniqueness |
| **TVA Nexus Events** | An `on-run-end` hook appends every test result to `tva.dq_results`. Failing rows are kept with `store_failures` |
| **Avengers Roster Optimizer** | Brute-force SQL over all 27,132 six-person teams from the confirmed Doomsday cast, scored on skill coverage + MCU experience |
| **Multiversal Threat Index** | Composite KPI: Doom's power × (1 − team readiness / 2) |
| **The Battle Map** | Geo data engineering: a location dimension, a battle fact table, haversine great-circle distances as a dbt macro, a nearest-base "Quinjet response" mart and Doom's reach from Latveria. Natural Earth TopoJSON is decoded and projected in Python, so the map is plain SVG with no map library |
| **Doomsday Box Office Forecast** | OLS regression `log(opening) ~ avengers_event + post_2020 + log1p(star_power)` on 37 released films, with an 80% prediction interval |

## Results (latest run)

- Forecast domestic opening weekend: **$269M** (80% interval $146M to $494M). R² is 0.38, so the range is the real answer.
- Best team: Thor, Bucky Barnes, Loki, Sam Wilson, Scott Lang and Shuri. It scores 55.6 of 60 (92.6% readiness).
- Multiversal Threat Index: **49 / 100, PLANETARY**. A perfect team can halve the threat. It's still Doom.
- 37 battles at 27 places: New York City has been attacked 6 times and the United States 17 times.
- Doom's nearest target: New Asgard (Tønsberg, Norway), 1,701 km from Latveria, or 34 minutes by Quinjet.
- 6 of 6 Infinity Stones stable (48/48 tests).

## Architecture

```
data/raw/*.csv ──► ingest/load_bronze.py ──► DuckDB  bronze.*   (Sacred Timeline)
                                                  │
                                   dbt build      ▼
                                             silver.stg_*        (views)
                                                  │
                                             gold.dim_* / fct_* / mart_*   (tables)
                                                  │        └─► tests tagged stone_* ─► tva.dq_results
                                                  ▼
                       analysis/forecast.py ──► gold.forecast + forecast.json
                                                  │
                       export/to_json.py + geo.py ──► dashboard/index.html (data + projected map inlined, single file)
```

## Run it

Requires Python 3.11+ on Windows (PowerShell). On macOS or Linux, run the four commands in `run_all.ps1` by hand.

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\run_all.ps1
start dashboard\index.html
```

### Try to break it

- **Trigger a Nexus Event:** add a film whose `opening_weekend_musd` is bigger than its `worldwide_gross_musd`, or reuse a `film_id`, then run `.\run_all.ps1`. The Reality or Soul stone goes dark on the dashboard.
- **Snap test:** delete rows from any `bronze.*` table and re-run. Gold row counts come back unchanged.
- **Release day:** from Dec 18, 2026 the Time Stone test `assert_timeline_is_intact` fails on purpose until you set Doomsday's status to `released` and add its actuals.

## Power BI version

The same gold layer also feeds a Power BI report, so one warehouse serves two front ends.

- `export/to_parquet.py` (step 5 of `run_all.ps1`) writes the gold tables and the full test-run history to `powerbi/data/*.parquet`.
- `powerbi/Doomsday.pbip` is a Power BI Project: the semantic model is plain-text **TMDL** (17 tables, 9 relationships, 31 DAX measures) and the report is **PBIR** JSON, so every change shows up as a readable git diff.
- 4 pages: Mission Briefing, Box Office, Battle Map and Infinity Stones (data quality history across every pipeline run).
- `export/build_pbip.py` generated the first version. After that, Power BI Desktop owns the files. Re-run the script only to reset them.

Open `powerbi/Doomsday.pbip` in Power BI Desktop (2.118 or later; built with 2.160). If you cloned the repo somewhere other than `C:\Projects\marvel`, change the **DataFolder** parameter (Transform data → Edit parameters) to your `powerbi\data\` folder, then click **Refresh**. The map visual needs map visuals switched on in Desktop's options (Security → Map and filled map visuals).

## Data

- `data/raw/films.csv`: 37 released MCU films plus *Spider-Man: Brand New Day* (actuals still to add) and *Avengers: Doomsday*. Budget, domestic 3-day opening, worldwide gross and Rotten Tomatoes score are approximate, compiled from public sources (Box Office Mojo, The Numbers, Wikipedia). Check them before quoting.
- `data/raw/characters.csv`: 45 heroes and villains. Ability scores (1–10) and villain threat levels are **fan-assigned**. Doomsday cast status follows the public cast announcements.
- `data/raw/appearances.csv`: 172 character ↔ film links (lead, supporting or cameo).
- `data/raw/locations.csv` + `battles.csv`: 32 places and 37 on-screen battles on Earth. Real places use real coordinates. Fictional ones (Wakanda, Sokovia, Latveria, Puente Antiguo, Gulmira) use approximate, fan-chosen coordinates. The Quinjet speed (3,000 km/h) is an assumption.
- `data/geo/countries-110m.json`: Natural Earth country outlines (public domain) via the world-atlas package.

## After release

Add Doomsday's opening weekend to `films.csv`, set its status to `released`, re-run, and compare the actual figure with the forecast.

---
Unofficial fan project, not affiliated with Marvel Studios or Disney. No official logos or artwork are used.
