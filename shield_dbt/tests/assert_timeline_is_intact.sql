-- Time Stone (timeliness): released films must be in the past and upcoming films in the future.
-- On release day Avengers: Doomsday trips this test: the TVA tells you to update the data.
{{ config(tags=['stone_time']) }}
select film_id, title, status, release_date
from {{ ref('stg_films') }}
where (status = 'released' and release_date > current_date)
   or (status = 'upcoming' and release_date <= current_date)
