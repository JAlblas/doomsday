-- Reality Stone (accuracy): a real place needs a country and a 3-digit ISO code; only fictional places may lack one.
{{ config(tags=['stone_reality']) }}
select location_id, country, iso_n3, is_fictional
from {{ ref('stg_locations') }}
where not is_fictional
  and (country is null or iso_n3 is null or not regexp_full_match(iso_n3, '[0-9]{3}'))
