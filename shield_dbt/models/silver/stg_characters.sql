-- Silver: typed characters. Ability scores (1-10) and threat levels are fan-assigned.
select
    lower(trim(character_id))       as character_id,
    trim(name)                      as name,
    lower(trim(alignment))          as alignment,
    nullif(trim(team), '')          as team,
    lower(trim(doomsday_status))    as doomsday_status,
    cast(strength as integer)       as strength,
    cast(tech as integer)           as tech,
    cast(magic as integer)          as magic,
    cast(leadership as integer)     as leadership,
    cast(cosmic as integer)         as cosmic,
    cast(threat_level as double)    as threat_level,
    _loaded_at
from {{ source('sacred_timeline', 'characters') }}
