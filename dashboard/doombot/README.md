# DOOMBOT havoc

DOOMBOT-7 left some parody pranks for the Doomsday dashboard. They're all harmless. None of them changes data, and everything resets on reload. Reduced motion is respected. All of the art is original (a hex-hulled drone and the "D-7" crest), and the code loads nothing from outside the page.

- `havoc.js` is one block, `/* DOOMBOT havoc */ { ... }`. Paste it inside the template's `<script>`, after the `fun:` toast helper.
- `havoc.css` holds the styles. Every selector starts with `doombot-`. Paste it inside the template's `<style>`.

## The pranks

| Prank | Trigger | What happens | Reduced motion |
|---|---|---|---|
| Doom's audit | Automatic. The first run is 20 to 35 s after load. After that it runs every 55 to 95 s, or every 15 to 25 s while the Latverian Broadcast is on | A small drone flies to a KPI or stone card that's fully on screen. It stamps the card "REVIEWED BY DOOM" with a verdict and flies off. The stamp fades and is removed after about 4 s. It doesn't block clicks (`pointer-events: none`) | There's no drone, only the stamp |
| Idle takeover | 45 s with no input | The page dims and a decree card slides in. The decrees rotate every 6.5 s. The D-7 crest bounces around like an old DVD logo, and if it hits a corner exactly, Doom takes credit. Any mouse move, click, key, wheel, touch or scroll dismisses it, and a "welcome back" toast says how long Doom stood guard. It never captures clicks | No bounce or slide. The crest stays in a corner |
| Doom approves? | Hovering a roster hero card or a leaderboard row | Doom comments on that hero by name in a toast. The name is read from the DOM. It fires on about 1 in 6 hovers, or 1 in 2 during the broadcast, and at most once every 15 s | Same |
| Countdown sabotage | Automatic. The first run is 45 to 90 s after load, then every 3 to 5 min. You can also double-click the countdown | For 5 s the seconds count **up** in red, past 59 if they get that far. Then the toast "Doom has been corrected by S.H.I.E.L.D." appears. It's purely visual: the real `#cd-s` is hidden and keeps ticking, and a decoy `<b>` beside it is removed afterwards | Same (nothing moves) |
| Latveria tilt | Type `latveria` | The whole page leans 1.6° toward Doom and straightens again within about 2.6 s. A toast appears afterwards | No tilt, only a toast |

## Removal

1. Delete the `/* DOOMBOT havoc */ { ... }` block from the template's `<script>`.
2. Delete the `/* DOOMBOT ... */` comments and every `.doombot-*` rule (plus `:root.doombot-tilt`) from its `<style>`.
3. Delete this folder.
4. Regenerate the page with `.venv\Scripts\python.exe export\to_json.py`.

To find any leftovers, run `git grep -n -i doombot`.
