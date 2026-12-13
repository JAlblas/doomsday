-- Avengers Roster Optimizer: brute-force every 6-hero team from the confirmed
-- Doomsday cast and score it on skill coverage (best member per skill) + experience.
with candidates as (
    select
        character_id, name, strength, tech, magic, leadership, cosmic,
        least(10, mcu_appearances * 1.5) as experience,
        row_number() over (order by character_id) as rn
    from {{ ref('dim_character') }}
    where is_doomsday_confirmed and alignment in ('hero', 'antihero')
),
teams as (
    select
        [c1.character_id, c2.character_id, c3.character_id,
         c4.character_id, c5.character_id, c6.character_id] as roster_ids,
        [c1.name, c2.name, c3.name, c4.name, c5.name, c6.name] as roster,
        greatest(c1.strength, c2.strength, c3.strength, c4.strength, c5.strength, c6.strength)             as strength,
        greatest(c1.tech, c2.tech, c3.tech, c4.tech, c5.tech, c6.tech)                                     as tech,
        greatest(c1.magic, c2.magic, c3.magic, c4.magic, c5.magic, c6.magic)                               as magic,
        greatest(c1.leadership, c2.leadership, c3.leadership, c4.leadership, c5.leadership, c6.leadership) as leadership,
        greatest(c1.cosmic, c2.cosmic, c3.cosmic, c4.cosmic, c5.cosmic, c6.cosmic)                         as cosmic,
        (c1.experience + c2.experience + c3.experience + c4.experience + c5.experience + c6.experience) / 6 as experience
    from candidates c1
    join candidates c2 on c2.rn > c1.rn
    join candidates c3 on c3.rn > c2.rn
    join candidates c4 on c4.rn > c3.rn
    join candidates c5 on c5.rn > c4.rn
    join candidates c6 on c6.rn > c5.rn
),
scored as (
    select *, round(strength + tech + magic + leadership + cosmic + experience, 2) as team_score
    from teams
)
select
    row_number() over (order by team_score desc, roster_ids) as team_rank,
    *,
    (select count(*) from teams) as teams_evaluated
from scored
qualify team_rank <= 10
