-- Reality Stone (accuracy): no battle is on record at Doom's lair (yet). The film hasn't happened.
{{ config(tags=['stone_reality']) }}
select b.battle_id, l.location_id
from {{ ref('stg_battles') }} b
join {{ ref('stg_locations') }} l using (location_id)
where l.location_type = 'lair'
