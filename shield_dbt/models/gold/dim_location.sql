select
    l.*,
    count(b.battle_id) as battle_count
from {{ ref('stg_locations') }} l
left join {{ ref('stg_battles') }} b using (location_id)
group by all
