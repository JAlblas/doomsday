-- Reality Stone (accuracy): an opening weekend can never exceed the lifetime worldwide gross.
{{ config(tags=['stone_reality']) }}
select film_id, title, opening_weekend_musd, worldwide_gross_musd
from {{ ref('stg_films') }}
where opening_weekend_musd > worldwide_gross_musd
