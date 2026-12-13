select
    b.battle_id,
    b.name                  as battle_name,
    b.film_id,
    f.title                 as film_title,
    f.release_date,
    f.release_year,
    f.phase,
    f.saga,
    b.location_id,
    l.name                  as location_name,
    l.country,
    l.iso_n3,
    l.lat,
    l.lon,
    l.is_fictional,
    b.villain_id,
    c.name                  as villain_name
from {{ ref('stg_battles') }} b
join {{ ref('dim_film') }} f using (film_id)
join {{ ref('stg_locations') }} l using (location_id)
left join {{ ref('stg_characters') }} c on c.character_id = b.villain_id
