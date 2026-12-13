-- Doom's reach: distance from Latveria to every active hero base, closest first.
{% set quinjet_kmh = 3000 %}
with doom as (
    select lat, lon from {{ ref('stg_locations') }} where location_id = 'latveria'
)
select
    b.location_id                                                            as base_id,
    b.name                                                                   as base_name,
    b.lat,
    b.lon,
    round({{ haversine_km('d.lat', 'd.lon', 'b.lat', 'b.lon') }}, 0)          as distance_km,
    round({{ haversine_km('d.lat', 'd.lon', 'b.lat', 'b.lon') }} / {{ quinjet_kmh }} * 60, 0) as quinjet_minutes,
    row_number() over (order by {{ haversine_km('d.lat', 'd.lon', 'b.lat', 'b.lon') }}) as target_rank
from {{ ref('stg_locations') }} b
cross join doom d
where b.is_active_base
