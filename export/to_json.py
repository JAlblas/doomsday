"""Export gold marts + DQ results to JSON and bake them into the dashboard.

dashboard/template.html holds the page; this script writes dashboard/data.json
and dashboard/index.html (the template with the data inlined), so the page
works as a single file anywhere: GitHub Pages, an artifact or opened locally.
"""
from pathlib import Path
from datetime import date, datetime
import json
import sys

import duckdb

import geo

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "shield.duckdb"
DASH = ROOT / "dashboard"
PLACEHOLDER = "/*__SHIELD_DATA__*/null"


def rows(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def default(o):
    if isinstance(o, (date, datetime)):
        return o.isoformat()
    raise TypeError(type(o))


def build_geo(con):
    """Projected map layers: countries, battle sites, bases, Doom's lair and flight arcs."""
    sites = rows(con, """
        select l.location_id, l.name, l.country, l.lat, l.lon, l.is_fictional, l.battle_count,
               list(struct_pack(battle := b.battle_name, film := b.film_title, year := b.release_year,
                                villain := b.villain_name) order by b.release_date) as battles,
               any_value(r.nearest_base) as nearest_base, any_value(r.quinjet_minutes) as quinjet_minutes
        from gold.dim_location l
        join gold.fct_battle b using (location_id)
        left join gold.mart_battle_response r using (battle_id)
        group by all order by l.battle_count desc, l.name""")
    bases = rows(con, """
        select location_id, name, lat, lon, is_active_base, is_fictional
        from gold.dim_location where location_type = 'base'""")
    lair = rows(con, "select name, lat, lon from gold.dim_location where location_type = 'lair'")[0]
    reach = rows(con, "select * from gold.mart_doom_reach order by target_rank")
    for p in sites + bases + [lair] + reach:
        p["x"], p["y"] = geo.project(p["lon"], p["lat"])
    for r in reach:
        r["arc"] = geo.great_circle(lair["lon"], lair["lat"], r["lon"], r["lat"])
    return {
        "width": geo.WIDTH, "height": geo.HEIGHT, "outline": geo.outline(),
        "countries": geo.countries(),
        "country_battles": rows(con, "select * from gold.mart_country_battles order by battles desc, country"),
        "sites": sites, "bases": bases, "lair": lair, "reach": reach,
        "responses": rows(con, "select * from gold.mart_battle_response order by quinjet_minutes desc"),
    }


def main() -> int:
    con = duckdb.connect(str(DB), read_only=True)
    data = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "threat": rows(con, "select * from gold.mart_threat_index")[0],
        "rosters": rows(con, """
            select team_rank, roster, team_score, strength, tech, magic, leadership, cosmic,
                   round(experience, 1) as experience
            from gold.mart_roster_optimizer order by team_rank"""),
        "best_team": rows(con, """
            select c.character_id, c.name, c.team, c.strength, c.tech, c.magic, c.leadership, c.cosmic,
                   c.mcu_appearances
            from gold.dim_character c
            join (select unnest(roster_ids) as character_id from gold.mart_roster_optimizer where team_rank = 1) t
              using (character_id)
            order by c.mcu_appearances desc"""),
        "films": rows(con, """
            select f.film_id, f.title, f.release_date, f.phase, f.is_avengers_event, f.status,
                   b.opening_weekend_musd, b.worldwide_gross_musd, b.budget_musd, b.rt_score
            from gold.dim_film f left join gold.fct_box_office b using (film_id)
            order by f.release_date"""),
        "phases": rows(con, """
            select p.phase, p.phase_label, p.saga, count(b.film_id) as released_films,
                   round(sum(b.worldwide_gross_musd), 1) as worldwide_gross_musd,
                   round(avg(b.rt_score), 0) as avg_rt
            from gold.dim_phase p left join gold.fct_box_office b using (phase)
            group by all order by p.phase"""),
        "leaderboard": rows(con, """
            select character_id, name, alignment, doomsday_status, mcu_appearances, weighted_appearances
            from gold.dim_character where mcu_appearances > 0
            order by mcu_appearances desc, weighted_appearances desc, name limit 12"""),
        "stones": rows(con, """
            with last_run as (
                select invocation_id from tva.dq_results order by run_started_at desc limit 1
            )
            select stone, count(*) as tests,
                   count(*) filter (where status = 'pass') as passed,
                   list(test_name) filter (where status <> 'pass') as nexus_events
            from tva.dq_results where invocation_id = (select invocation_id from last_run)
            group by stone"""),
        "counts": rows(con, """
            select
              (select count(*) from bronze.films)       as films,
              (select count(*) from bronze.characters)  as characters,
              (select count(*) from bronze.appearances) as appearances,
              (select count(*) from bronze.battles)     as battles,
              (select count(*) from bronze.locations)   as locations,
              (select count(*) from information_schema.tables where table_schema in ('silver', 'gold') and table_name <> 'forecast') as models"""
        )[0],
    }
    data["geo"] = build_geo(con)
    data["forecast"] = json.loads((ROOT / "analysis" / "forecast.json").read_text(encoding="utf-8"))
    con.close()
    # Original, hand-drawn SVG portraits (character_id -> markup); the page falls back to initials.
    art_file = DASH / "hero_art.json"
    data["art"] = json.loads(art_file.read_text(encoding="utf-8")) if art_file.exists() else {}

    payload = json.dumps(data, default=default, ensure_ascii=False)
    (DASH / "data.json").write_text(json.dumps(data, default=default, indent=2, ensure_ascii=False), encoding="utf-8")
    template = (DASH / "template.html").read_text(encoding="utf-8")
    if PLACEHOLDER not in template:
        print("template.html is missing the data placeholder", file=sys.stderr)
        return 1
    # "</" would end the inline <script> early.
    html = template.replace(PLACEHOLDER, payload.replace("</", "<\\/"))
    # Inline extras kept as separate source files: the semantic-model diagram
    # (export/model_diagram.py) and DOOMBOT-7's havoc. Missing files inline as nothing.
    def read(rel):
        f = DASH / rel
        return f.read_text(encoding="utf-8") if f.exists() else ""
    html = (html.replace("<!--__SEMANTIC_MODEL__-->", read("semantic_model.svg"))
                .replace("/*__DOOMBOT_CSS__*/", read("doombot/havoc.css").replace("</style", "<\\/style"))
                .replace("/*__DOOMBOT_JS__*/", read("doombot/havoc.js").replace("</script", "<\\/script")))
    (DASH / "index.html").write_text(html, encoding="utf-8")
    print(f"Dashboard built: {DASH / 'index.html'} ({len(html) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
