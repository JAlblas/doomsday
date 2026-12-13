-- Silver: places on Earth. Fictional places (Wakanda, Sokovia, Latveria) carry approximate coordinates.
select
    lower(trim(location_id))            as location_id,
    trim(name)                          as name,
    nullif(trim(country), '')           as country,
    nullif(trim(iso_n3), '')            as iso_n3,
    cast(lat as double)                 as lat,
    cast(lon as double)                 as lon,
    lower(trim(location_type))          as location_type,
    cast(is_fictional as boolean)       as is_fictional,
    cast(is_active_base as boolean)     as is_active_base,
    _loaded_at
from {{ source('sacred_timeline', 'locations') }}
