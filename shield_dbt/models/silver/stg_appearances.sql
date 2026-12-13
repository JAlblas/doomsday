-- Silver: character <-> film bridge.
select
    lower(trim(character_id)) || '__' || lower(trim(film_id)) as appearance_key,
    lower(trim(character_id))   as character_id,
    lower(trim(film_id))        as film_id,
    lower(trim(role_type))      as role_type,
    _loaded_at
from {{ source('sacred_timeline', 'appearances') }}
