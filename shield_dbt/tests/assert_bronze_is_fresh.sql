-- Time Stone (timeliness): bronze must have been loaded in the last 24 hours.
{{ config(tags=['stone_time']) }}
select 'films' as tbl, max(_loaded_at) as last_loaded
from {{ ref('stg_films') }}
having max(_loaded_at) < current_timestamp - interval 24 hour
