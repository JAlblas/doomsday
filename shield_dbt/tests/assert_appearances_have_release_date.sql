-- Mind Stone (consistency): every appearance must point at a film with a release date.
{{ config(tags=['stone_mind']) }}
select a.appearance_key
from {{ ref('stg_appearances') }} a
left join {{ ref('stg_films') }} f using (film_id)
where f.release_date is null
