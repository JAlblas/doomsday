with released as (
    select fa.character_id, fa.film_id, fa.role_weight, f.release_date
    from {{ ref('fct_appearance') }} fa
    join {{ ref('stg_films') }} f using (film_id)
    where f.status = 'released'
)
select
    c.*,
    count(r.film_id)                                 as mcu_appearances,
    coalesce(sum(r.role_weight), 0)                  as weighted_appearances,
    min(r.release_date)                              as first_appearance,
    c.doomsday_status = 'confirmed'                  as is_doomsday_confirmed
from {{ ref('stg_characters') }} c
left join released r using (character_id)
group by all
