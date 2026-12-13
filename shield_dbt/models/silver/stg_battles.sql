select
    lower(trim(battle_id))                      as battle_id,
    lower(trim(film_id))                        as film_id,
    lower(trim(location_id))                    as location_id,
    trim(name)                                  as name,
    nullif(lower(trim(villain_id)), '')         as villain_id,
    _loaded_at
from {{ source('sacred_timeline', 'battles') }}
