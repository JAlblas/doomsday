{#
  on-run-end hook: append every test result to tva.dq_results, tagged with its
  Infinity Stone. Any result that is not a pass is a TVA Nexus Event.
#}
{% macro log_infinity_stones(results) %}
  {% if execute %}
    {% do run_query("create schema if not exists tva") %}
    {% do run_query("
      create table if not exists tva.dq_results (
        run_started_at timestamp,
        invocation_id  varchar,
        test_name      varchar,
        stone          varchar,
        status         varchar,
        failures       integer,
        message        varchar
      )") %}
    {% set rows = [] %}
    {% for r in results if r.node.resource_type == 'test' %}
      {% set ns = namespace(stone='unassigned') %}
      {% for t in r.node.tags if t.startswith('stone_') %}{% set ns.stone = t[6:] %}{% endfor %}
      {% set stone = ns.stone %}
      {% set msg = (r.message or '') | replace("'", "''") %}
      {% do rows.append("(cast('" ~ run_started_at.strftime('%Y-%m-%d %H:%M:%S') ~ "' as timestamp), '" ~ invocation_id ~ "', '"
          ~ r.node.name ~ "', '" ~ stone ~ "', '" ~ r.status ~ "', "
          ~ (r.failures if r.failures is not none else 'null') ~ ", '" ~ msg ~ "')") %}
    {% endfor %}
    {% if rows %}
      {% do run_query("insert into tva.dq_results values " ~ rows | join(", ")) %}
    {% endif %}
  {% endif %}
  select 1
{% endmacro %}
