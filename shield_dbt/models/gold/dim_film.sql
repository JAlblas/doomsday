select
    f.film_id,
    f.title,
    f.release_date,
    f.release_year,
    f.phase,
    p.phase_label,
    f.saga,
    f.runtime_min,
    f.rt_score,
    f.is_avengers_event,
    f.status,
    row_number() over (order by f.release_date)    as film_sequence,
    f.release_date - current_date                  as days_until_release
from {{ ref('stg_films') }} f
join {{ ref('dim_phase') }} p using (phase)
