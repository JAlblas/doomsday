-- Silver: typed, trimmed films. Box office figures are in millions of USD.
select
    lower(trim(film_id))                         as film_id,
    trim(title)                                  as title,
    cast(release_date as date)                   as release_date,
    year(cast(release_date as date))             as release_year,
    cast(phase as integer)                       as phase,
    trim(saga)                                   as saga,
    cast(runtime_min as integer)                 as runtime_min,
    cast(budget_musd as double)                  as budget_musd,
    cast(opening_weekend_musd as double)         as opening_weekend_musd,
    cast(worldwide_gross_musd as double)         as worldwide_gross_musd,
    cast(rt_score as integer)                    as rt_score,
    cast(is_avengers_event as boolean)           as is_avengers_event,
    lower(trim(status))                          as status,
    _loaded_at
from {{ source('sacred_timeline', 'films') }}
