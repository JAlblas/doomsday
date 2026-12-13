"""Doomsday Box Office Forecast.

OLS on every released MCU film:
    log(opening_weekend) ~ 1 + is_avengers_event + is_post_2020 + log1p(star_power)

star_power comes from dbt (gold.mart_forecast_features): the MCU history the
tracked cast brings in, weighted by role size. The result is written back to
the warehouse (gold.forecast) and to analysis/forecast.json.
"""
from pathlib import Path
import json
import sys

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "shield.duckdb"
OUT = ROOT / "analysis" / "forecast.json"
FEATURES = ["intercept", "is_avengers_event", "is_post_2020", "log_star_power"]
T_80 = 1.31  # two-sided 80% t critical value for ~33 degrees of freedom


def design(rows):
    return np.array(
        [[1.0, float(r["is_avengers_event"]), float(r["is_post_2020"]), np.log1p(r["star_power"])] for r in rows]
    )


def main() -> int:
    con = duckdb.connect(str(DB))
    df = con.execute("select * from gold.mart_forecast_features").fetchall()
    cols = [d[0] for d in con.description]
    rows = [dict(zip(cols, r)) for r in df]
    train = [r for r in rows if r["status"] == "released"]
    target = next(r for r in rows if r["film_id"] == "doom")

    X, y = design(train), np.log(np.array([r["opening_weekend_musd"] for r in train]))
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    n, k = X.shape
    s2 = resid @ resid / (n - k)
    r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))
    xtx_inv = np.linalg.inv(X.T @ X)

    x0 = design([target])[0]
    mu = x0 @ beta
    se_pred = np.sqrt(s2 * (1 + x0 @ xtx_inv @ x0))
    point, low, high = (float(np.exp(v)) for v in (mu, mu - T_80 * se_pred, mu + T_80 * se_pred))

    fitted = [
        {"film_id": r["film_id"], "title": r["title"], "release_year": r["release_year"],
         "is_avengers_event": bool(r["is_avengers_event"]), "star_power": r["star_power"],
         "actual": r["opening_weekend_musd"], "fitted": round(float(np.exp(f)), 1)}
        for r, f in zip(train, X @ beta)
    ]
    result = {
        "film": target["title"],
        "release_date": str(target["release_date"]),
        "star_power": target["star_power"],
        "forecast_musd": round(point, 1),
        "interval_80_musd": [round(low, 1), round(high, 1)],
        "r_squared": round(float(r2), 3),
        "n_training_films": n,
        "coefficients": dict(zip(FEATURES, (round(float(b), 4) for b in beta))),
        "model": "OLS: log(opening) ~ avengers_event + post_2020 + log1p(star_power)",
        "fitted": fitted,
    }
    OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")

    con.execute(
        """create or replace table gold.forecast as
           select ? as film, ? as forecast_musd, ? as low_80, ? as high_80, ? as r_squared, current_timestamp as run_at""",
        [result["film"], result["forecast_musd"], low, high, result["r_squared"]],
    )
    con.close()

    print(f"Doomsday domestic opening-weekend forecast: ${point:,.1f}M "
          f"(80% interval ${low:,.1f}M to ${high:,.1f}M), R^2 = {r2:.2f} on {n} films")
    return 0


if __name__ == "__main__":
    sys.exit(main())
