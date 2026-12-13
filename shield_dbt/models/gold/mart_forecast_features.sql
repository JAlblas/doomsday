-- Model inputs for analysis/forecast.py: one row per film (released + Doomsday).
-- star_power = MCU history the cast brings in, weighted by how big their role is.
select
    f.film_id,
    f.title,
    f.release_date,
    f.release_year,
    f.status,
    f.is_avengers_event,
    f.release_year >= 2020                                       as is_post_2020,
    coalesce(sum(a.prior_appearances * a.role_weight), 0)        as star_power,
    count(a.character_id)                                        as tracked_cast,
    b.opening_weekend_musd
from {{ ref('dim_film') }} f
left join {{ ref('fct_appearance') }} a using (film_id)
left join {{ ref('fct_box_office') }} b using (film_id)
where f.status in ('released', 'upcoming')
group by all
order by f.release_date
