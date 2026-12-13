"""Scaffold the Power BI project (PBIP): a TMDL semantic model over the gold
Parquet files + a 4-page PBIR report.

Run once (or to reset): python export/build_pbip.py
After that, Power BI Desktop owns the files: edit in Desktop, save, commit.
Re-running overwrites powerbi/Doomsday.SemanticModel and powerbi/Doomsday.Report.
"""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import uuid

import duckdb

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / "powerbi"
DATA = PBI / "data"
MODEL = PBI / "Doomsday.SemanticModel"
REPORT = PBI / "Doomsday.Report"
BASE_THEME = "CY24SU10"
BASE_THEME_SRC = Path(r"C:\Program Files\Microsoft Power BI Desktop\bin\WebView2Resources\minerva\sharedresources\BaseThemes")
NS = uuid.UUID("6f0d6f86-1c39-4f2a-9a8e-0b7d3c9a2f11")

# ---------------------------------------------------------------- semantic model

# table name -> (parquet file, {column: extra TMDL properties})
TABLES = {
    "Films": ("dim_film", {"title": ["sortByColumn: 'Film Sequence'"]}),
    "Phases": ("dim_phase", {"phase_label": ["sortByColumn: Phase"]}),
    "Characters": ("dim_character", {}),
    "Locations": ("dim_location", {"lat": ["dataCategory: Latitude"], "lon": ["dataCategory: Longitude"],
                                   "name": ["dataCategory: Place"]}),
    "Appearances": ("fct_appearance", {}),
    "Box Office": ("fct_box_office", {}),
    "Battles": ("fct_battle", {"lat": ["dataCategory: Latitude"], "lon": ["dataCategory: Longitude"]}),
    "Battle Response": ("mart_battle_response", {"lat": ["dataCategory: Latitude"], "lon": ["dataCategory: Longitude"]}),
    "Country Battles": ("mart_country_battles", {"country": ["dataCategory: Country"]}),
    "Doom Reach": ("mart_doom_reach", {"lat": ["dataCategory: Latitude"], "lon": ["dataCategory: Longitude"]}),
    "Rosters": ("mart_roster_optimizer", {}),
    "Threat": ("mart_threat_index", {}),
    "Forecast": ("forecast", {}),
    "DQ Results": ("dq_results", {}),
}

WORDS = {"id": "ID", "rt": "RT", "mcu": "MCU", "musd": "($M)", "pct": "%", "lat": "Latitude", "lon": "Longitude",
         "iso": "ISO", "n3": "N3", "ww": "WW", "dq": "DQ"}


def friendly(col: str) -> str:
    return " ".join(WORDS.get(w, w.capitalize()) for w in col.split("_"))


def q(name: str) -> str:
    """Quote a TMDL object name when needed."""
    return name if name.replace("_", "").isalnum() else "'" + name.replace("'", "''") + "'"


def tmdl_type(duck: str) -> tuple[str, str]:
    d = duck.upper()
    if d in ("VARCHAR",):
        return "string", "none"
    if d in ("INTEGER", "BIGINT", "HUGEINT", "SMALLINT", "TINYINT"):
        return "int64", "sum"
    if d in ("DOUBLE", "FLOAT") or d.startswith("DECIMAL"):
        return "double", "sum"
    if d == "BOOLEAN":
        return "boolean", "none"
    if d in ("DATE", "TIMESTAMP"):
        return "dateTime", "none"
    raise ValueError(f"unmapped type {duck}")


def m_partition(name: str, expr: str) -> str:
    body = "\n".join("\t\t\t\t" + line for line in expr.strip().splitlines())
    return f"\tpartition {q(name)} = m\n\t\tmode: import\n\t\tsource =\n{body}\n"


def parquet_table(name: str, file: str, extras: dict, con) -> str:
    cols = con.execute(f"describe select * from read_parquet('{(DATA / (file + '.parquet')).as_posix()}')").fetchall()
    out = [f"table {q(name)}\n"]
    for col, duck, *_ in cols:
        dtype, summ = tmdl_type(duck)
        if col.endswith("_id") or col in ("phase", "release_year", "film_sequence", "team_rank", "target_rank",
                                          "run_number", "appearance_key", "iso_n3", "invocation_id", "lat", "lon"):
            summ = "none"
        lines = [f"\tcolumn {q(friendly(col))}", f"\t\tdataType: {dtype}"]
        if dtype == "dateTime" and duck.upper() == "DATE":
            lines.append("\t\tformatString: dd mmm yyyy")
        if col.endswith("_id") or col in ("appearance_key", "invocation_id"):
            lines.append("\t\tisHidden")
        lines += [f"\t\tsummarizeBy: {summ}", f"\t\tsourceColumn: {col}"]
        lines += [f"\t\t{e}" for e in extras.get(col, [])]
        out.append("\n".join(lines) + "\n")
    out.append(m_partition(name, f"""
let
    Source = Parquet.Document(File.Contents(DataFolder & "{file}.parquet"))
in
    Source"""))
    return "\n".join(out)


CALENDAR = """table Calendar
	dataCategory: Time

	column Date
		dataType: dateTime
		isKey
		formatString: dd mmm yyyy
		summarizeBy: none
		sourceColumn: Date

	column Year
		dataType: int64
		summarizeBy: none
		sourceColumn: Year

	column Month
		dataType: string
		summarizeBy: none
		sourceColumn: Month
		sortByColumn: 'Month Number'

	column 'Month Number'
		dataType: int64
		isHidden
		summarizeBy: none
		sourceColumn: Month Number

""" + m_partition("Calendar", """
let
    Start = #date(2008, 1, 1),
    End = #date(2026, 12, 31),
    Dates = List.Dates(Start, Duration.Days(End - Start) + 1, #duration(1, 0, 0, 0)),
    AsTable = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}),
    Typed = Table.TransformColumnTypes(AsTable, {{"Date", type date}}),
    Year = Table.AddColumn(Typed, "Year", each Date.Year([Date]), Int64.Type),
    Month = Table.AddColumn(Year, "Month", each Date.ToText([Date], "MMM", "en-US"), type text),
    MonthNumber = Table.AddColumn(Month, "Month Number", each Date.Month([Date]), Int64.Type)
in
    MonthNumber""")

STONES = """table Stones

	column Stone
		dataType: string
		isHidden
		summarizeBy: none
		sourceColumn: Stone

	column 'Stone Name'
		dataType: string
		summarizeBy: none
		sourceColumn: Stone Name
		sortByColumn: 'Sort Order'

	column Dimension
		dataType: string
		summarizeBy: none
		sourceColumn: Dimension

	column Color
		dataType: string
		summarizeBy: none
		sourceColumn: Color

	column 'Sort Order'
		dataType: int64
		isHidden
		summarizeBy: none
		sourceColumn: Sort Order

""" + m_partition("Stones", """
#table(
    type table [Stone = text, #"Stone Name" = text, Dimension = text, Color = text, #"Sort Order" = Int64.Type],
    {
        {"space", "Space", "Completeness", "#2F6FDB", 1},
        {"time", "Time", "Timeliness", "#1F9D55", 2},
        {"reality", "Reality", "Accuracy", "#D0262F", 3},
        {"power", "Power", "Validity", "#7B3FC6", 4},
        {"mind", "Mind", "Consistency", "#E2B100", 5},
        {"soul", "Soul", "Uniqueness", "#EF7A1A", 6}
    }
)""")

# name -> (DAX, formatString)
MEASURES = {
    "Films Released": ('CALCULATE(COUNTROWS(Films), Films[Status] = "released")', "0"),
    "Total Worldwide Gross ($M)": ("SUM('Box Office'[Worldwide Gross ($M)])", "#,0"),
    "Total Opening ($M)": ("SUM('Box Office'[Opening Weekend ($M)])", "#,0.0"),
    "Avg Opening ($M)": ("AVERAGE('Box Office'[Opening Weekend ($M)])", "#,0.0"),
    "Total Budget ($M)": ("SUM('Box Office'[Budget ($M)])", "#,0"),
    "Return on Budget": ("DIVIDE([Total Worldwide Gross ($M)], [Total Budget ($M)])", "0.00"),
    "Avg RT Score": ("AVERAGE('Box Office'[RT Score])", "0"),
    "Forecast Opening ($M)": ("MAX(Forecast[Forecast ($M)])", "#,0"),
    "Forecast Low ($M)": ("MAX(Forecast[Low 80])", "#,0"),
    "Forecast High ($M)": ("MAX(Forecast[High 80])", "#,0"),
    "Doomsday Actual ($M)": ("CALCULATE(SUM('Box Office'[Opening Weekend ($M)]), 'Box Office'[Film ID] = \"doom\")", "#,0.0"),
    "Forecast Error %": ("IF(ISBLANK([Doomsday Actual ($M)]), BLANK(), DIVIDE([Doomsday Actual ($M)] - [Forecast Opening ($M)], [Forecast Opening ($M)]))", "0.0%"),
    "Days to Doomsday": ("MAX(0, DATEDIFF(TODAY(), DATE(2026, 12, 18), DAY))", "0"),
    "Multiversal Threat Index": ("MAX(Threat[Threat Index])", "0"),
    "Threat Status": ("SELECTEDVALUE(Threat[Threat Level Label])", None),
    "Team Readiness %": ("DIVIDE(MAX(Threat[Readiness %]), 100)", "0.0%"),
    "Total Teams Evaluated": ("MAX(Threat[Teams Evaluated])", "#,0"),
    "Top Roster": ("SELECTEDVALUE(Threat[Best Roster])", None),
    "Battles Fought": ("COUNTROWS(Battles)", "0"),
    "Avg Quinjet Minutes": ("AVERAGE('Battle Response'[Quinjet Minutes])", "0"),
    "Quinjet Minutes from Latveria": ("MIN('Doom Reach'[Quinjet Minutes])", "0"),
    "Latest Run": ("CALCULATE(MAX('DQ Results'[Run Number]), ALL('DQ Results'))", "0"),
    "Tests (latest run)": ("VAR r = [Latest Run] RETURN CALCULATE(COUNTROWS('DQ Results'), 'DQ Results'[Run Number] = r) + 0", "0"),
    "Tests Passed (latest run)": ("VAR r = [Latest Run] RETURN CALCULATE(COUNTROWS('DQ Results'), 'DQ Results'[Run Number] = r, 'DQ Results'[Status] = \"pass\") + 0", "0"),
    "Pass Rate (latest run)": ("DIVIDE([Tests Passed (latest run)], [Tests (latest run)])", "0%"),
    "Stones Stable (of 6)": ("COUNTROWS(FILTER(VALUES(Stones[Stone]), [Tests (latest run)] > 0 && [Tests Passed (latest run)] = [Tests (latest run)])) + 0", "0"),
    "Stone Status": ('IF([Tests (latest run)] = 0, "No tests", IF([Tests Passed (latest run)] = [Tests (latest run)], "Stable", "Nexus event"))', None),
    "Nexus Events (all runs)": ("CALCULATE(COUNTROWS('DQ Results'), 'DQ Results'[Status] <> \"pass\") + 0", "0"),
    "Pipeline Runs": ("DISTINCTCOUNT('DQ Results'[Run Number])", "0"),
    "Pass Rate by Run": ("DIVIDE(CALCULATE(COUNTROWS('DQ Results'), 'DQ Results'[Status] = \"pass\"), COUNTROWS('DQ Results'))", "0%"),
    "Total Appearances": ('CALCULATE(COUNTROWS(Appearances), Films[Status] = "released")', "0"),
}


def measures_table() -> str:
    out = ["table _Measures\n"]
    for name, (dax, fmt) in MEASURES.items():
        lines = [f"\tmeasure {q(name)} = {dax}"]
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        out.append("\n".join(lines) + "\n")
    out.append("\tcolumn Placeholder\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: Placeholder\n")
    out.append(m_partition("_Measures", '#table(type table [Placeholder = text], {})'))
    return "\n".join(out)


# (from table, from column, to table, to column): many-to-one
RELATIONSHIPS = [
    ("Box Office", "Film ID", "Films", "Film ID"),
    ("Appearances", "Film ID", "Films", "Film ID"),
    ("Appearances", "Character ID", "Characters", "Character ID"),
    ("Films", "Phase", "Phases", "Phase"),
    ("Films", "Release Date", "Calendar", "Date"),
    ("Battles", "Film ID", "Films", "Film ID"),
    ("Battles", "Location ID", "Locations", "Location ID"),
    ("Battle Response", "Battle ID", "Battles", "Battle ID"),
    ("DQ Results", "Stone", "Stones", "Stone"),
]


def relationships() -> str:
    out = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rid = uuid.uuid5(NS, f"{ft}.{fc}->{tt}.{tc}")
        out.append(f"relationship {rid}\n\tfromColumn: {q(ft)}.{q(fc)}\n\ttoColumn: {q(tt)}.{q(tc)}\n")
    return "\n".join(out)


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n").replace("\n", "\r\n"), encoding="utf-8", newline="")


def wjson(path: Path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_model(con):
    if MODEL.exists():
        shutil.rmtree(MODEL)
    d = MODEL / "definition"
    wjson(MODEL / "definition.pbism", {"version": "4.1", "settings": {}})
    write(d / "database.tmdl", "database Doomsday\n\tcompatibilityLevel: 1567\n")
    order = list(TABLES) + ["Calendar", "Stones", "_Measures"]
    write(d / "model.tmdl", "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
          "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
          "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
          + "".join(f"ref table {q(t)}\n" for t in order))
    folder = str(DATA) + "\\"
    write(d / "expressions.tmdl",
          f'expression DataFolder = "{folder}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')
    write(d / "relationships.tmdl", relationships())
    for name, (file, extras) in TABLES.items():
        write(d / "tables" / f"{name}.tmdl", parquet_table(name, file, extras, con))
    write(d / "tables" / "Calendar.tmdl", CALENDAR)
    write(d / "tables" / "Stones.tmdl", STONES)
    write(d / "tables" / "_Measures.tmdl", measures_table())


# ---------------------------------------------------------------- report

VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json"
PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.4.0/schema.json"


def uid(*parts) -> str:
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:20]


def lit(v) -> dict:
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + str(v).replace("'", "''") + "'"}}}


def col(table, column, active=None):
    p = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}},
         "queryRef": f"{table}.{column}", "nativeQueryRef": column}
    if active is not None:
        p["active"] = active
    return p


def avg(table, column):
    return {"field": {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": table}},
                                                                "Property": column}}, "Function": 1}},
            "queryRef": f"Avg({table}.{column})", "nativeQueryRef": f"Average of {column}"}


def mea(name):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}},
            "queryRef": f"_Measures.{name}", "nativeQueryRef": name}


def visual(page, key, vtype, x, y, w, h, roles=None, title=None, sort=None, objects=None, z=0):
    v = {"visualType": vtype}
    if roles:
        v["query"] = {"queryState": {role: {"projections": projs} for role, projs in roles.items()}}
        if sort:
            field, direction = sort
            v["query"]["sortDefinition"] = {"sort": [{"field": field["field"], "direction": direction}]}
    if objects:
        v["objects"] = objects
    if title:
        v["visualContainerObjects"] = {"title": [{"properties": {"show": lit(True), "text": lit(title)}}]}
    v["drillFilterOtherVisuals"] = True
    return {"$schema": VC, "name": uid(page, key),
            "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z}, "visual": v}


def textbox(page, key, x, y, w, h, title, subtitle):
    runs = [{"textRuns": [{"value": title, "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "24pt",
                                                         "color": "#A8131C"}}]}]
    if subtitle:
        runs.append({"textRuns": [{"value": subtitle, "textStyle": {"fontSize": "11pt", "color": "#62595A"}}]})
    return visual(page, key, "textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": runs}}]})


def card(page, key, x, y, w, h, measure):
    return visual(page, key, "card", x, y, w, h, roles={"Values": [mea(measure)]}, title=measure)


def pages_spec():
    p1, p2, p3, p4 = "briefing", "boxoffice", "battlemap", "stones"
    cw, gap = 236, 12
    briefing = [
        textbox(p1, "title", 20, 8, 1240, 70, "S.H.I.E.L.D. Doomsday Readiness Command Center",
                "Same DuckDB + dbt gold layer as the web dashboard, served to Power BI as Parquet."),
        *[card(p1, f"card{i}", 20 + i * (cw + gap), 90, cw, 120, m) for i, m in enumerate(
            ["Days to Doomsday", "Multiversal Threat Index", "Forecast Opening ($M)", "Stones Stable (of 6)", "Team Readiness %"])],
        visual(p1, "gross", "clusteredColumnChart", 20, 225, 610, 480,
               roles={"Category": [col("Phases", "Phase Label", True)], "Y": [mea("Total Worldwide Gross ($M)")]},
               title="Worldwide gross by phase ($M)", sort=(col("Phases", "Phase Label"), "Ascending")),
        visual(p1, "rosters", "tableEx", 650, 225, 610, 480,
               roles={"Values": [col("Rosters", "Team Rank"), col("Rosters", "Roster"), col("Rosters", "Team Score")]},
               title="Top 10 Avengers rosters (27,132 teams scored in SQL)", sort=(col("Rosters", "Team Rank"), "Ascending")),
    ]
    boxoffice = [
        textbox(p2, "title", 20, 8, 1240, 60, "Box office and the Doomsday forecast", None),
        visual(p2, "saga", "slicer", 20, 75, 280, 100, roles={"Values": [col("Phases", "Saga", True)]}, title="Saga"),
        *[card(p2, f"card{i}", 320 + i * (230 + gap), 75, 230, 100, m) for i, m in enumerate(
            ["Forecast Opening ($M)", "Forecast Low ($M)", "Forecast High ($M)", "Avg RT Score"])],
        visual(p2, "opening", "clusteredColumnChart", 20, 190, 1240, 300,
               roles={"Category": [col("Films", "Title", True)], "Y": [mea("Total Opening ($M)")]},
               title="Domestic opening weekend by film, in release order ($M)", sort=(col("Films", "Title"), "Ascending")),
        visual(p2, "roi", "clusteredBarChart", 20, 505, 610, 200,
               roles={"Category": [col("Phases", "Phase Label", True)], "Y": [mea("Return on Budget")]},
               title="Worldwide gross / budget by phase", sort=(col("Phases", "Phase Label"), "Ascending")),
        visual(p2, "films", "tableEx", 650, 505, 610, 200,
               roles={"Values": [col("Films", "Title"), col("Films", "Release Date"), mea("Total Opening ($M)"),
                                 mea("Total Worldwide Gross ($M)"), mea("Avg RT Score")]},
               title="Films", sort=(col("Films", "Release Date"), "Ascending")),
    ]
    battlemap = [
        textbox(p3, "title", 20, 8, 1240, 60, "Battle map: where Earth gets attacked",
                "Fictional places (Wakanda, Sokovia, Latveria) use approximate coordinates."),
        visual(p3, "map", "map", 20, 80, 820, 625,
               roles={"Category": [col("Locations", "Name", True)], "Y": [avg("Locations", "Latitude")],
                      "X": [avg("Locations", "Longitude")], "Size": [mea("Battles Fought")]},
               title="Battles by location (bubble size = battles)"),
        visual(p3, "reach", "clusteredBarChart", 860, 80, 400, 290,
               roles={"Category": [col("Doom Reach", "Base Name", True)], "Y": [mea("Quinjet Minutes from Latveria")]},
               title="Doom's reach: Quinjet minutes from Latveria",
               sort=(mea("Quinjet Minutes from Latveria"), "Ascending")),
        visual(p3, "response", "tableEx", 860, 385, 400, 320,
               roles={"Values": [col("Battle Response", "Battle Name"), col("Battle Response", "Nearest Base"),
                                 col("Battle Response", "Quinjet Minutes")]},
               title="Nearest base for every battle", sort=(col("Battle Response", "Quinjet Minutes"), "Descending")),
    ]
    sw = 236
    stones = [
        textbox(p4, "title", 20, 8, 1240, 60, "The Infinity Stones of data quality",
                "Every dbt test result, logged by an on-run-end hook. A failed test is a Nexus Event."),
        *[card(p4, f"card{i}", 20 + i * (sw + gap), 80, sw, 120, m) for i, m in enumerate(
            ["Stones Stable (of 6)", "Tests (latest run)", "Pass Rate (latest run)", "Nexus Events (all runs)", "Pipeline Runs"])],
        visual(p4, "stones", "clusteredColumnChart", 20, 215, 610, 490,
               roles={"Category": [col("Stones", "Stone Name", True)], "Y": [mea("Pass Rate (latest run)")]},
               title="Pass rate per stone, latest run", sort=(col("Stones", "Stone Name"), "Ascending")),
        visual(p4, "history", "lineChart", 650, 215, 610, 235,
               roles={"Category": [col("DQ Results", "Run Number", True)], "Y": [mea("Pass Rate by Run")]},
               title="Pass rate by pipeline run", sort=(col("DQ Results", "Run Number"), "Ascending")),
        visual(p4, "table", "tableEx", 650, 465, 610, 240,
               roles={"Values": [col("Stones", "Stone Name"), col("Stones", "Dimension"), mea("Tests (latest run)"),
                                 mea("Tests Passed (latest run)"), mea("Stone Status")]},
               title="Stone status", sort=(col("Stones", "Stone Name"), "Ascending")),
    ]
    return [(p1, "Mission Briefing", briefing), (p2, "Box Office", boxoffice),
            (p3, "Battle Map", battlemap), (p4, "Infinity Stones", stones)]


THEME = {
    "name": "Doomsday",
    "dataColors": ["#C8202A", "#7D8794", "#137A4B", "#E2B100", "#2F6FDB", "#7B3FC6", "#EF7A1A", "#1F9D55"],
    "foreground": "#1A1414",
    "background": "#FFFFFF",
    "tableAccent": "#A8131C",
    "good": "#0AAC23", "neutral": "#FBB315", "bad": "#DC3C3D",
    "textClasses": {
        "callout": {"fontFace": "Segoe UI Semibold", "color": "#A8131C"},
        "title": {"fontFace": "Segoe UI Semibold", "color": "#1A1414"},
        "header": {"fontFace": "Segoe UI Semibold", "color": "#1A1414"},
        "label": {"fontFace": "Segoe UI", "color": "#62595A"},
    },
}


def build_report():
    if REPORT.exists():
        shutil.rmtree(REPORT)
    wjson(REPORT / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": "../Doomsday.SemanticModel"}}})
    d = REPORT / "definition"
    wjson(d / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"})
    wjson(d / "report.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/1.3.0/schema.json",
        "layoutOptimization": "None",
        "themeCollection": {
            "baseTheme": {"name": BASE_THEME, "reportVersionAtImport": "5.61", "type": "SharedResources"},
            "customTheme": {"name": "DoomsdayTheme.json", "reportVersionAtImport": "5.61", "type": "RegisteredResources"},
        },
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "DoomsdayTheme.json", "path": "DoomsdayTheme.json", "type": "CustomTheme"}]},
        ],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "useEnhancedTooltips": True},
    })
    base = BASE_THEME_SRC / f"{BASE_THEME}.json"
    target = REPORT / "StaticResources" / "SharedResources" / "BaseThemes" / f"{BASE_THEME}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base, target)
    wjson(REPORT / "StaticResources" / "RegisteredResources" / "DoomsdayTheme.json", THEME)

    pages = pages_spec()
    wjson(d / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [uid("page", p) for p, _, _ in pages], "activePageName": uid("page", pages[0][0])})
    for p, display, visuals in pages:
        pid = uid("page", p)
        pdir = d / "pages" / pid
        wjson(pdir / "page.json", {"$schema": PAGE, "name": pid, "displayName": display,
                                   "displayOption": "FitToPage", "height": 720, "width": 1280})
        for i, v in enumerate(visuals):
            v["position"]["z"] = v["position"]["tabOrder"] = (i + 1) * 1000
            wjson(pdir / "visuals" / v["name"] / "visual.json", v)


def main() -> int:
    if not (DATA / "dim_film.parquet").exists():
        print("Run export/to_parquet.py first.", file=sys.stderr)
        return 1
    con = duckdb.connect()
    build_model(con)
    build_report()
    wjson(PBI / "Doomsday.pbip", {"version": "1.0", "artifacts": [{"report": {"path": "Doomsday.Report"}}],
                                  "settings": {"enableAutoRecovery": True}})
    write(PBI / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    n_vis = sum(len(v) for _, _, v in pages_spec())
    print(f"Power BI project written: {PBI / 'Doomsday.pbip'} "
          f"({len(TABLES) + 3} tables, {len(MEASURES)} measures, {len(RELATIONSHIPS)} relationships, 4 pages, {n_vis} visuals)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
