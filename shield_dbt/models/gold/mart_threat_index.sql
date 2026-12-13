-- Multiversal Threat Index (0-100, higher = worse for Earth).
--   villain_power_pct = Doom's average ability score, as a percentage
--   readiness_pct     = best roster score / max possible score (5 skills x 10 + 10 experience)
--   threat_index      = villain_power_pct x (1 - readiness_pct / 200)
-- A perfect roster can halve the threat; it can never erase it. It's Doom.
with villain as (
    select name, threat_level,
           (strength + tech + magic + leadership + cosmic) / 5.0 * 10 as villain_power_pct
    from {{ ref('dim_character') }}
    where character_id = 'doctor_doom'
),
best as (
    select team_score, roster, teams_evaluated
    from {{ ref('mart_roster_optimizer') }}
    where team_rank = 1
)
select
    v.name                                                        as villain,
    v.threat_level,
    round(v.villain_power_pct, 1)                                 as villain_power_pct,
    b.roster                                                      as best_roster,
    b.team_score,
    b.teams_evaluated,
    round(b.team_score / 60.0 * 100, 1)                           as readiness_pct,
    round(v.villain_power_pct * (1 - (b.team_score / 60.0 * 100) / 200), 0) as threat_index,
    case
        when v.villain_power_pct * (1 - (b.team_score / 60.0 * 100) / 200) >= 75 then 'EXTINCTION LEVEL'
        when v.villain_power_pct * (1 - (b.team_score / 60.0 * 100) / 200) >= 50 then 'MULTIVERSAL'
        when v.villain_power_pct * (1 - (b.team_score / 60.0 * 100) / 200) >= 25 then 'PLANETARY'
        else 'STREET LEVEL'
    end                                                           as threat_level_label
from villain v cross join best b
