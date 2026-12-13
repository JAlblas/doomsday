-- Most-attacked countries: battle count per real country (fictional nations have no ISO code).
select
    coalesce(iso_n3, 'fictional')        as iso_n3,
    coalesce(country, 'Fictional nation') as country,
    count(*)                              as battles,
    count(distinct location_id)           as sites,
    string_agg(distinct film_title, '; ' order by film_title) as films
from {{ ref('fct_battle') }}
group by all
order by battles desc
