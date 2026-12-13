-- Reality Stone (accuracy): every villain needs a threat level between 0 and 10; heroes must not have one.
{{ config(tags=['stone_reality']) }}
select character_id, alignment, threat_level
from {{ ref('stg_characters') }}
where (alignment = 'villain' and (threat_level is null or threat_level not between 0 and 10))
   or (alignment <> 'villain' and threat_level is not null)
