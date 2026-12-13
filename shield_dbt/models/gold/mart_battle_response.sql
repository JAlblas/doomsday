-- If each battle happened today: the nearest active hero base and the Quinjet flight time.
-- Quinjet cruise speed is a fan assumption: 3,000 km/h.
{% set quinjet_kmh = 3000 %}
with pairs as (
    select
        b.battle_id, b.battle_name, b.film_title, b.release_year, b.location_name, b.lat, b.lon,
        base.location_id as base_id,
        base.name        as base_name,
        {{ haversine_km('b.lat', 'b.lon', 'base.lat', 'base.lon') }} as distance_km
    from {{ ref('fct_battle') }} b
    cross join {{ ref('stg_locations') }} base
    where base.is_active_base
)
select
    battle_id, battle_name, film_title, release_year, location_name, lat, lon,
    base_id                                          as nearest_base_id,
    base_name                                        as nearest_base,
    round(distance_km, 0)                            as distance_km,
    round(distance_km / {{ quinjet_kmh }} * 60, 0)   as quinjet_minutes
from pairs
qualify row_number() over (partition by battle_id order by distance_km) = 1
