-- One row per character per film, with how much MCU history the character had walking in.
with a as (
    select
        a.appearance_key,
        a.character_id,
        a.film_id,
        a.role_type,
        case a.role_type when 'lead' then 3 when 'supporting' then 2 else 1 end as role_weight,
        f.release_date
    from {{ ref('stg_appearances') }} a
    join {{ ref('stg_films') }} f using (film_id)
)
select
    *,
    -- appearances in films released before this one (cameos included)
    count(*) over (partition by character_id order by release_date
                   rows between unbounded preceding and 1 preceding) as prior_appearances
from a
