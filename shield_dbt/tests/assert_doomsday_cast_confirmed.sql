-- Mind Stone (consistency): anyone listed in Avengers: Doomsday must be flagged as confirmed cast.
{{ config(tags=['stone_mind']) }}
select a.character_id, c.doomsday_status
from {{ ref('stg_appearances') }} a
join {{ ref('stg_characters') }} c using (character_id)
where a.film_id = 'doom' and c.doomsday_status <> 'confirmed'
