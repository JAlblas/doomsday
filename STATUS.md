# Project status: Doomsday Readiness Command Center

_Last updated: 2026-12-13. Avengers: Doomsday releases 2026-12-18._

A fan-made MCU data project for a 4-day LinkedIn series: Python → DuckDB → dbt (medallion + "Infinity Stone" data quality tests) → forecast → a single-file web dashboard **and** a Power BI report on the same gold layer.

- Repo: https://github.com/JAlblas/doomsday (public, `main`)
- Live web dashboard (once GitHub Pages is on): https://jalblas.github.io/doomsday/
- Private claude.ai copy of the dashboard: https://claude.ai/artifact/FoHBjFadmbMw1P5xme8oLS

## What's done

| Area | State |
|---|---|
| Data | `data/raw/*.csv`: 39 films, 45 characters, 172 appearances, 32 locations, 37 battles. Box office figures approximate; ability scores, threat levels and fictional coordinates fan-assigned |
| Pipeline | `run_all.ps1`: (1) bronze ingest, (2) dbt build, (3) forecast, (4) web dashboard, (5) Parquet for Power BI. 48 dbt tests, all passing |
| dbt | silver `stg_*`, gold dims/facts/marts incl. roster optimizer, threat index, battle response, Doom's reach. Macros: `haversine_km`, `value_between`, `log_infinity_stones` (on-run-end → `tva.dq_results`) |
| Forecast | Doomsday opening $268.5M (80% interval $146M to $494M), R² 0.38 |
| Web dashboard | `dashboard/template.html` + `export/to_json.py` → `dashboard/index.html`. Countdown, threat gauge, 6 stones, forecast chart, 3-view battle map (pure SVG, Natural Earth projection in `export/geo.py`), roster with original SVG hero portraits (`dashboard/hero_art.json`), leaderboard with avatars |
| Power BI | `powerbi/Doomsday.pbip`: TMDL model (17 tables, 9 relationships, 31 measures in `_Measures`) + 4-page PBIR report. Opens in Desktop 2.160; the user reviewed it ("looks great") |
| GitHub | All work pushed to `main` (pipeline, dashboard, maps, portraits, Power BI, README, this file) |
| LinkedIn | Drafts in `linkedin/posts.md` (git-ignored on purpose): Day 1–4 posts, a maps post, a "forecast vs reality" bonus |

## Open items / next steps

1. **Reopen `powerbi/Doomsday.pbip` once to confirm it still loads cleanly**, then click Refresh. The auto date/time tables Desktop added were removed by hand while Desktop was closed, so the model hasn't been reopened since that edit.
2. ~~GitHub Pages~~ Live since 2026-12-14 at https://jalblas.github.io/doomsday/ (deploys from `main` / root).
3. **Power BI polish:** load the data (Refresh), allow map visuals (Options → Security), check layout, take screenshots for the "same warehouse, two front ends" post.
4. **Release day (Dec 18):** the Time Stone test `assert_timeline_is_intact` fails on purpose. Set Doomsday's `status` to `released` in `data/raw/films.csv`, add its actual opening weekend, worldwide gross etc., re-run, and write the "forecast vs reality" post. The `Doomsday Actual ($M)` / `Forecast Error %` measures light up then.
5. Spider-Man: Brand New Day (2026-07-31) is in `films.csv` as `awaiting_data`: add its actuals and set it to `released`.
6. Possibly update the README screenshot (`docs/dashboard.png`) to show the portraits.

## Conventions and decisions (keep these)

- **Original art only.** No Marvel/Disney images, logos, emblems or actor likenesses (the repo is public). Hero portraits are hand-made SVG with generic props.
- Fictional places (Wakanda, Sokovia, Latveria, Puente Antiguo, Gulmira) use approximate coordinates and are labelled as such. Quinjet speed is an assumed 3,000 km/h.
- Bronze loads are `CREATE OR REPLACE` (the "snap-proof" story). Don't make them incremental.
- The web dashboard is one self-contained HTML file (data + map baked in by `export/to_json.py`). No runtime fetches, no map library.
- `linkedin/` and `shield_dbt/.user.yml` stay out of git.
- The web dashboard inlines three extra source files at build time (`export/to_json.py`): `dashboard/semantic_model.svg` (generated from the TMDL by `export/model_diagram.py`, step 4 of `run_all.ps1`) and DOOMBOT-7's `dashboard/doombot/havoc.css` / `havoc.js`. Edit those files, not `index.html`.
- Theme: Doom-green stained-glass poster look (2026-12-14). Easter eggs are tagged `fun:` (S.H.I.E.L.D.) and `DOOMBOT` (Latveria; type `doom` for the red Broadcast). Agents for this live in `.claude/agents/`.

## Gotchas learned

- **Power BI:** a table can't be named `Measures` (reserved), so it's `_Measures`. A measure can't share a name with any column or table (hence names like "Total Opening ($M)", "Battles Fought"). `report.json` on schema 1.3.0 needs `layoutOptimization`. Validate PBIR JSON against the schemas linked in each file's `$schema` before opening. After the first save, **Desktop owns `powerbi/`**: edit in Desktop. `export/build_pbip.py` only re-scaffolds from scratch, and it overwrites everything.
- Keep Auto date/time off (`__PBI_TimeIntelligenceEnabled = 0` in `model.tmdl`). Otherwise Desktop adds a hidden LocalDateTable per date column.
- The Power BI `DataFolder` parameter is an absolute path (`C:\Projects\marvel\powerbi\data\`). Clones elsewhere must edit it.
- Headless Chrome can't go narrower than about 500px, so check phone layouts at 520px.
- The dbt profile path is relative to the repo root: run dbt from the root with `--project-dir shield_dbt --profiles-dir shield_dbt` (as `run_all.ps1` does).
- Environment: Python venv at `.venv` (duckdb 2.0.1, dbt-duckdb 1.11.1, numpy). Power BI Desktop upgraded to 2.160 via winget. The GitHub CLI isn't installed; pushes use plain `git`.
