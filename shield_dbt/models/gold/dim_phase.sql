select
    phase,
    any_value(saga)                     as saga,
    count(*)                            as film_count,
    min(release_date)                   as first_release,
    max(release_date)                   as last_release,
    'Phase ' || phase                   as phase_label
from {{ ref('stg_films') }}
group by phase
