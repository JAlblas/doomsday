"""Bronze layer: land the raw CSVs in DuckDB exactly as they arrived.

Snap-proof by design: every table is rebuilt with CREATE OR REPLACE, so a
re-run always restores the full dataset no matter what happened to it.
"""
from pathlib import Path
import sys

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "warehouse" / "shield.duckdb"

TABLES = ["films", "characters", "appearances", "locations", "battles"]


def main() -> int:
    DB.parent.mkdir(exist_ok=True)
    con = duckdb.connect(str(DB))
    con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
    print("S.H.I.E.L.D. ingest: landing raw data in the Sacred Timeline (bronze)")
    for name in TABLES:
        path = (RAW / f"{name}.csv").as_posix()
        # all_varchar: bronze keeps the source untouched; typing happens in silver.
        con.execute(
            f"""
            CREATE OR REPLACE TABLE bronze.{name} AS
            SELECT *, current_timestamp AS _loaded_at, '{name}.csv' AS _source_file
            FROM read_csv('{path}', header = true, all_varchar = true)
            """
        )
        rows = con.execute(f"SELECT count(*) FROM bronze.{name}").fetchone()[0]
        expected = sum(1 for _ in open(RAW / f"{name}.csv", encoding="utf-8")) - 1
        status = "OK" if rows == expected else "MISMATCH"
        print(f"  bronze.{name:<12} {rows:>4} rows (csv: {expected}) {status}")
        if rows != expected:
            return 1
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
