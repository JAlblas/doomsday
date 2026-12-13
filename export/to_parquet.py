"""Export the gold star schema (+ DQ history) to Parquet for Power BI.

Power BI reads these with Parquet.Document. List columns (rosters) are
flattened to text, because Power BI can't load nested types.
"""
from pathlib import Path
import sys

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "shield.duckdb"
OUT = ROOT / "powerbi" / "data"

TABLES = {
    "dim_film": "select * exclude (days_until_release) from gold.dim_film",
    "dim_phase": "select * from gold.dim_phase",
    "dim_character": "select * exclude (_loaded_at) from gold.dim_character",
    "dim_location": "select * exclude (_loaded_at) from gold.dim_location",
    "fct_appearance": "select * from gold.fct_appearance",
    "fct_box_office": "select * from gold.fct_box_office",
    "fct_battle": "select * from gold.fct_battle",
    "mart_battle_response": "select * from gold.mart_battle_response",
    "mart_country_battles": "select * from gold.mart_country_battles",
    "mart_doom_reach": "select * from gold.mart_doom_reach",
    "mart_roster_optimizer": """
        select team_rank, array_to_string(roster, ', ') as roster, team_score,
               strength, tech, magic, leadership, cosmic, experience, teams_evaluated
        from gold.mart_roster_optimizer""",
    "mart_threat_index": """
        select * replace (array_to_string(best_roster, ', ') as best_roster)
        from gold.mart_threat_index""",
    "forecast": "select * replace (cast(run_at as timestamp) as run_at) from gold.forecast",
    "dq_results": """
        select run_started_at, invocation_id, test_name, stone, status, failures,
               dense_rank() over (order by run_started_at) as run_number
        from tva.dq_results""",
}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    for name, sql in TABLES.items():
        path = (OUT / f"{name}.parquet").as_posix()
        con.execute(f"copy ({sql}) to '{path}' (format parquet, compression snappy)")
        n = con.execute(f"select count(*) from read_parquet('{path}')").fetchone()[0]
        print(f"  powerbi/data/{name + '.parquet':<28} {n:>6} rows")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
