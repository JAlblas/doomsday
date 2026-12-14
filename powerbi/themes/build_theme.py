"""Generate powerbi/themes/DoomsdayPoster.json from the web dashboard tokens."""
import json, sys

# web tokens (dashboard/template.html :root)
VOID_950, VOID_900, VOID_850, VOID_800 = "#020504", "#040907", "#07100C", "#0A1510"
VOID_750, VOID_700, VOID_600, VOID_500 = "#0E1B15", "#14251D", "#1D3429", "#2B4A3B"
MOSS_500, MOSS_400, MOSS_300, MOSS_200 = "#56695F", "#6F8A7C", "#9DB4A7", "#C2D4C9"
PALE_50, PALE_100, PALE_300 = "#EFFCF3", "#DCEFE3", "#B2CDBD"
EM_800, EM_700, EM_600, EM_400, EM_300, EM_200 = "#0B3D27", "#126B43", "#1A9A5E", "#4BE39A", "#8FF5C0", "#C6FFE0"
BLOOD, EMBER_400, EMBER_600, GILT, GLINT = "#FF5A3C", "#FF6B55", "#B8321F", "#EAD38C", "#A9D9FF"
STONES = ["#4F8FF7", "#2FBF6A", "#EC4440", "#A46FF2", "#F0C62E", "#FF8326"]  # space time reality power mind soul
# --panel-line-hi rgb(90 230 160/.28) flattened over void-800 (Power BI borders have no alpha)
HAIRLINE = "#1F4A35"
GRID = "#16291F"  # gridlines: a step above the panel fill, deliberately faint

# WebView2 (Desktop) resolves "Bahnschrift Condensed" and "Bahnschrift SemiBold" but not
# "Bahnschrift SemiBold Condensed", so titles use Condensed + bold, numbers use SemiBold.
CONDENSED = "'Bahnschrift Condensed', Bahnschrift, 'Segoe UI Semibold', sans-serif"
DISPLAY = "'Bahnschrift SemiBold', Bahnschrift, 'Segoe UI Semibold', sans-serif"
BODY = "'Segoe UI', wf_segoe-ui_normal, helvetica, arial, sans-serif"
BODY_SEMI = "'Segoe UI Semibold', wf_segoe-ui_semibold, helvetica, arial, sans-serif"


def c(hex_):
    return {"solid": {"color": hex_}}


theme = {
    "$schema": "https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Theme%20JSON%20Schema/reportThemeSchema-2.160.json",
    "name": "Doomsday Poster",
    # 1 emerald (accent / Avengers), 2 moss (other films), 3 blood-orange (Doomsday / Doom),
    # 4-9 the six stones, 10 deep danger red, 11 pale gold (stable), then spares
    "dataColors": [EM_400, MOSS_500, BLOOD, *STONES, EMBER_600, GILT, EM_300, EM_600, MOSS_300, GLINT],
    "background": VOID_900,
    "secondaryBackground": VOID_750,
    "foreground": PALE_100,
    "foregroundNeutralSecondary": MOSS_300,
    "foregroundNeutralTertiary": MOSS_400,
    "backgroundLight": VOID_700,
    "backgroundNeutral": VOID_600,
    "backgroundDark": VOID_950,
    "firstLevelElements": PALE_100,
    "secondLevelElements": MOSS_300,
    "thirdLevelElements": VOID_600,
    "fourthLevelElements": MOSS_400,
    "accent": EM_400,
    "tableAccent": EM_400,
    "hyperlink": GLINT,
    "visitedHyperlink": EM_200,
    "disabledText": MOSS_500,
    "shapeStroke": HAIRLINE,
    "mapPushpin": EM_400,
    "good": GILT,
    "neutral": MOSS_300,
    "bad": EMBER_400,
    "maximum": EM_300,
    "center": EM_600,
    "minimum": EM_800,
    "null": VOID_500,
    "textClasses": {
        "callout": {"fontFace": DISPLAY, "fontSize": 30, "color": EM_400},
        "largeTitle": {"fontFace": DISPLAY, "fontSize": 24, "color": PALE_50},
        "title": {"fontFace": CONDENSED, "fontSize": 13, "color": MOSS_200},
        "header": {"fontFace": CONDENSED, "fontSize": 12, "color": EM_300},
        "label": {"fontFace": BODY, "fontSize": 10, "color": PALE_300},
        "semiboldLabel": {"fontFace": BODY_SEMI, "fontSize": 10, "color": PALE_100},
        "lightLabel": {"fontFace": BODY, "fontSize": 10, "color": MOSS_300},
        "smallLabel": {"fontFace": BODY, "fontSize": 9, "color": MOSS_300},
    },
    "visualStyles": {
        "page": {"*": {
            "background": [{"color": c(VOID_900), "transparency": 0}],
            "outspace": [{"color": c(VOID_950), "transparency": 0}],
            "outspacePane": [{"backgroundColor": c(VOID_850), "foregroundColor": c(PALE_100),
                              "borderColor": c(HAIRLINE), "inputBoxColor": c(VOID_800),
                              "checkboxAndApplyColor": c(EM_400), "fontFamily": BODY, "transparency": 0}],
            "filterCard": [{"$id": "Available", "backgroundColor": c(VOID_800), "foregroundColor": c(PALE_100),
                            "borderColor": c(HAIRLINE), "inputBoxColor": c(VOID_850), "transparency": 0},
                           {"$id": "Applied", "backgroundColor": c(EM_800), "foregroundColor": c(PALE_50),
                            "borderColor": c(EM_700), "inputBoxColor": c(VOID_850), "transparency": 0}],
        }},
        "*": {"*": {
            "background": [{"show": True, "color": c(VOID_800), "transparency": 18}],
            "border": [{"show": True, "color": c(HAIRLINE), "width": 1, "radius": 8}],
            "dropShadow": [{"show": False}],
            "title": [{"show": True, "fontColor": c(MOSS_200), "fontFamily": CONDENSED, "fontSize": 13,
                       "bold": True, "alignment": "left", "titleWrap": True}],
            "visualHeader": [{"background": c(VOID_800), "foreground": c(MOSS_300), "border": c(HAIRLINE), "transparency": 0}],
            "visualTooltip": [{"type": "Default", "background": c(VOID_750), "titleFontColor": c(MOSS_300),
                               "valueFontColor": c(PALE_50), "actionFontColor": c(EM_400), "fontFamily": BODY,
                               "fontSize": 10, "transparency": 0}],
            "categoryAxis": [{"labelColor": c(MOSS_300), "titleColor": c(MOSS_300), "fontFamily": BODY, "fontSize": 9,
                              "titleFontFamily": CONDENSED, "gridlineShow": False, "gridlineColor": c(GRID)}],
            "valueAxis": [{"labelColor": c(MOSS_300), "titleColor": c(MOSS_300), "fontFamily": BODY, "fontSize": 9,
                           "titleFontFamily": CONDENSED, "gridlineShow": True, "gridlineColor": c(GRID),
                           "gridlineStyle": "dotted", "gridlineThickness": 1}],
            "legend": [{"labelColor": c(PALE_300), "fontFamily": BODY, "fontSize": 9}],
            "labels": [{"color": c(PALE_100), "fontFamily": BODY, "fontSize": 9}],
            "plotArea": [{"transparency": 100}],
        }},
        # legacy card (used on every page): big emerald callout, small moss category label
        "card": {"*": {
            "labels": [{"color": c(EM_400), "fontFamily": DISPLAY, "fontSize": 30}],
            "categoryLabels": [{"show": True, "color": c(MOSS_300), "fontFamily": BODY, "fontSize": 9}],
        }},
        # new card visual, in case cards are swapped to it
        "cardVisual": {"*": {
            "value": [{"fontColor": c(EM_400), "fontFamily": DISPLAY, "fontSize": 30}],
            "label": [{"fontColor": c(MOSS_300), "fontFamily": BODY, "fontSize": 9}],
            "accentBar": [{"show": True, "color": c(EM_400), "width": 2}],
        }},
        "multiRowCard": {"*": {
            "dataLabels": [{"color": c(EM_400), "fontFamily": DISPLAY}],
            "categoryLabels": [{"color": c(MOSS_300), "fontFamily": BODY}],
        }},
        "kpi": {"*": {
            "indicator": [{"fontColor": c(EM_400), "fontFamily": DISPLAY, "fontSize": 30}],
            "goals": [{"goalFontColor": c(MOSS_300), "distanceFontColor": c(MOSS_300), "goalFontFamily": BODY, "distanceFontFamily": BODY}],
            "status": [{"goodColor": c(GILT), "neutralColor": c(MOSS_300), "badColor": c(EMBER_400)}],
        }},
        "tableEx": {"*": {
            "columnHeaders": [{"backColor": c(VOID_850), "fontColor": c(EM_300), "fontFamily": CONDENSED, "fontSize": 11,
                               "bold": True, "outlineColor": c(EM_700), "outlineStyle": 2}],
            "values": [{"fontColorPrimary": c(PALE_100), "backColorPrimary": c(VOID_800),
                        "fontColorSecondary": c(PALE_100), "backColorSecondary": c(VOID_750),
                        "fontFamily": BODY, "fontSize": 9}],
            "grid": [{"gridHorizontal": True, "gridHorizontalColor": c(GRID), "gridVertical": False,
                      "outlineColor": c(HAIRLINE), "rowPadding": 3}],
            "total": [{"backColor": c(EM_800), "fontColor": c(EM_200), "fontFamily": CONDENSED}],
        }},
        "pivotTable": {"*": {
            "columnHeaders": [{"backColor": c(VOID_850), "fontColor": c(EM_300), "fontFamily": CONDENSED, "fontSize": 11,
                               "bold": True, "outlineColor": c(EM_700), "outlineStyle": 2}],
            "rowHeaders": [{"backColor": c(VOID_850), "fontColor": c(PALE_100), "fontFamily": BODY, "fontSize": 9}],
            "values": [{"fontColorPrimary": c(PALE_100), "backColorPrimary": c(VOID_800),
                        "fontColorSecondary": c(PALE_100), "backColorSecondary": c(VOID_750),
                        "fontFamily": BODY, "fontSize": 9}],
            "grid": [{"gridHorizontal": True, "gridHorizontalColor": c(GRID), "gridVertical": False, "outlineColor": c(HAIRLINE)}],
            "subTotals": [{"backColor": c(EM_800), "fontColor": c(EM_200)}],
        }},
        "slicer": {"*": {
            "header": [{"fontColor": c(EM_300), "background": c(VOID_850), "fontFamily": CONDENSED, "textSize": 12, "bold": True}],
            "items": [{"fontColor": c(PALE_100), "background": c(VOID_800), "fontFamily": BODY, "textSize": 10}],
            "searchBox": [{"background": c(VOID_850), "borderColor": c(HAIRLINE)}],
        }},
        "map": {"*": {
            "mapStyles": [{"mapTheme": "canvasDark", "showLabels": True}],
            "dataPoint": [{"defaultColor": c(EM_400), "transparency": 20}],
        }},
        "lineChart": {"*": {
            "lineStyles": [{"strokeWidth": 3, "showMarker": True, "markerSize": 5}],
        }},
        "textbox": {"*": {
            "background": [{"show": False}],
            "border": [{"show": False}],
        }},
    },
}

out = sys.argv[1]
with open(out, "w", encoding="utf-8", newline="\n") as f:
    json.dump(theme, f, indent=2, ensure_ascii=False)
    f.write("\n")
print("wrote", out)
