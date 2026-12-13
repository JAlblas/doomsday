select
    f.film_id,
    f.title,
    f.release_date,
    f.phase,
    f.is_avengers_event,
    f.budget_musd,
    f.opening_weekend_musd,
    f.worldwide_gross_musd,
    f.rt_score,
    round(f.worldwide_gross_musd / f.budget_musd, 2)              as gross_to_budget,
    round(f.opening_weekend_musd / f.worldwide_gross_musd * 100, 1) as opening_pct_of_ww
from {{ ref('stg_films') }} f
where f.status = 'released'
