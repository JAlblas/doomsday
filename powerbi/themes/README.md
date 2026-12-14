# Doomsday Poster theme for Power BI

These files give the Power BI report the same Doom-green stained-glass look as the web dashboard. The colours come from the `:root` tokens in `dashboard/template.html`.

| File | What it is |
|---|---|
| `DoomsdayPoster.json` | Report theme. Validated against the official `reportThemeSchema-2.160.json` (matches Desktop 2.160) |
| `wallpaper-stained-glass.png` | 1280x720 page background (original art, deliberately low contrast) |
| `wallpaper-stained-glass.svg` | Vector source of the wallpaper |
| `build_theme.py`, `build_wallpaper.py` | Generators. Run `python build_theme.py DoomsdayPoster.json` / `python build_wallpaper.py wallpaper-stained-glass.svg`, then re-export the PNG with headless Chrome at 1280x720 |

## 1. Already applied to the report

These are now applied straight in the PBIP files, so there is nothing to import by hand. Close Desktop before re-running any of this, and never run `export/build_pbip.py` (it re-scaffolds the old look).

| What | Where |
|---|---|
| Custom theme | `DoomsdayPoster.json` is copied to `Doomsday.Report/StaticResources/RegisteredResources/` and registered in `report.json` (`themeCollection.customTheme` plus a `CustomTheme` item in the `RegisteredResources` package). The old `DoomsdayTheme.json` is removed |
| Canvas background | `wallpaper-stained-glass.png` is registered as an `Image` item and set as the **Canvas background** image on all 4 pages (`page.json` → `objects.background`: image with **Fit** scaling, 0% transparency). The wallpaper (outspace) keeps the theme's `#020504` |
| Page headers | The 4 header text boxes use Bahnschrift SemiBold 24pt `#EFFCF3` in upper case for the title, and `#9DB4A7` for the subtitle |
| Film bar colours | *Domestic opening weekend by film* (Box Office) fills each column from the `[Film Bar Colour]` measure (`_Measures`, folder *Formatting*): `#FF5A3C` for Avengers: Doomsday, `#4BE39A` for other Avengers events, `#56695F` for the rest |
| Stone bar colours | *Pass rate per stone* (Infinity Stones) fills each column from `[Stone Bar Colour]`, which reads `Stones[Color]` |
| Stone palette | `Stones[Color]` holds the web stone colours (see below). `Stones` is an inline M table in `Stones.tmdl`, not Parquet; the same rows live in `export/build_pbip.py` |

After reopening, click **Refresh** once so the `Stones` table and the two new measures are recalculated.

If you change the wallpaper, replace the PNG in `RegisteredResources/` with the same file name. If you change the theme, re-run `build_theme.py` and copy the output over `RegisteredResources/DoomsdayPoster.json` (or import it via **View → Themes → Browse for themes**).

## 2. What the theme sets

- **Page:** near-black green canvas `#040907`, darker outspace `#020504`, dark filter pane.
- **Every visual:** dark-green glass `#0A1510` at 18% transparency, a 1px `#1F4A35` hairline border, 8px radius, no shadow, and a dark header and tooltip.
- **Titles:** Bahnschrift Condensed bold, pale moss. **Body:** Segoe UI in pale green-white.
- **Axes:** moss labels. Value gridlines are dotted `#16291F`, and category gridlines are off.
- **Cards and KPI:** 30pt emerald `#4BE39A` callouts in Bahnschrift SemiBold.
- **Tables, matrices and slicers:** dark headers with emerald-300 text, an emerald underline, banded dark rows, and emerald totals.
- **Map:** the `canvasDark` style with emerald bubbles.
- **dataColors (in order):** emerald `#4BE39A` (accent, Avengers events), moss `#56695F` (other films), blood-orange `#FF5A3C` (Doomsday/Doom), the six stones (space `#4F8FF7`, time `#2FBF6A`, reality `#EC4440`, power `#A46FF2`, mind `#F0C62E`, soul `#FF8326`), deep danger red `#B8321F`, pale gold `#EAD38C` (stable), then spares.
- **Sentiment and gradient colours:** good = pale gold `#EAD38C`, neutral = moss, bad = ember `#FF6B55`. The gradient runs from `#0B3D27` (minimum) through `#1A9A5E` (center) to `#8FF5C0` (maximum).

## 3. What the theme can't do

- Power BI has no letter-spacing setting, so the poster's *spaced* capitals aren't reproduced. The header titles are upper case only; visual titles stay in sentence case (type them in capitals in **Format → Title** if you want them to match).
- New visuals or text boxes you add later take theme colours, but text box runs you type keep whatever font and colour the toolbar had.

### Typography

- Desktop resolves `Bahnschrift Condensed` and `Bahnschrift SemiBold`, but not `Bahnschrift SemiBold Condensed`. That's why titles use Condensed plus bold.
- Bahnschrift ships with Windows but isn't a Power BI Service web font. In the browser the theme falls back to Segoe UI Semibold.

### Other limits

- Themes can't set alpha on borders, gradients, inner highlights or glows. The emerald hairline is the panel line colour pre-blended onto the panel fill.
- The `canvasDark` map style needs map visuals to be allowed (**File → Options → Security**).
