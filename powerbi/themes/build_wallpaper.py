"""Original stained-glass wallpaper for the Doomsday Power BI report (1280x720).

A faint gothic window: two leaded lancets, a rose with foiled tracery, a rune band,
moulded arch, soft rays and a vignette. Everything is drawn at very low contrast so
report visuals stay readable on top. Deterministic (fixed seed).
"""
import math, random, sys

W, H = 1280, 720
CX = 640
rnd = random.Random(1218)

GLASS = ["#0a3a25", "#0f5e3a", "#178a54", "#2fbf78", "#0f5550", "#3f7a1c", "#8ff5c0"]
GLASS_W = [5, 5, 3, 1, 3, 2, 0.4]
TRACERY = "#8ff5c0"


def pointed_arch(xl, xr, y_spring, y_apex):
    """Path for a pointed (two-centred) arch closed down to the bottom of the page."""
    w = (xr - xl) / 2
    h = y_spring - y_apex
    d = (h * h - w * w) / (2 * w)  # centre offset beyond the opposite jamb
    r = w + d
    return r, (f"M{xl:.1f},{H + 2} L{xl:.1f},{y_spring:.1f} "
               f"A{r:.1f},{r:.1f} 0 0 1 {(xl + xr) / 2:.1f},{y_apex:.1f} "
               f"A{r:.1f},{r:.1f} 0 0 1 {xr:.1f},{y_spring:.1f} L{xr:.1f},{H + 2} Z")


def lancet(xl, xr, y_spring, y_apex, y_bottom):
    w = (xr - xl) / 2
    h = y_spring - y_apex
    r = w + (h * h - w * w) / (2 * w)
    return (f"M{xl:.1f},{y_bottom:.1f} L{xl:.1f},{y_spring:.1f} "
            f"A{r:.1f},{r:.1f} 0 0 1 {(xl + xr) / 2:.1f},{y_apex:.1f} "
            f"A{r:.1f},{r:.1f} 0 0 1 {xr:.1f},{y_spring:.1f} L{xr:.1f},{y_bottom:.1f} Z")


def pick():
    return rnd.choices(GLASS, GLASS_W)[0]


def quarries(x0, y0, x1, y1, dx=34, dy=48):
    """Diamond quarry panes covering a box."""
    out = []
    row = 0
    y = y0 - dy
    while y < y1 + dy:
        off = (dx / 2) if row % 2 else 0
        x = x0 - dx + off
        while x < x1 + dx:
            pts = f"{x:.1f},{y - dy / 2:.1f} {x + dx / 2:.1f},{y:.1f} {x:.1f},{y + dy / 2:.1f} {x - dx / 2:.1f},{y:.1f}"
            op = rnd.uniform(0.25, 1.0)
            out.append(f'<polygon points="{pts}" fill="{pick()}" fill-opacity="{op:.2f}" stroke="#010302" stroke-width="2.4"/>')
            x += dx
        y += dy / 2
        row += 1
    return "\n".join(out)


# --- original rune-like glyphs: 2-4 straight strokes in a 10x16 cell -----------------
GLYPHS = [
    "M0,0 L0,16 M0,4 L8,0 M0,9 L8,5",
    "M5,0 L5,16 M0,5 L5,9 L10,5",
    "M0,16 L5,0 L10,16 M2,10 L8,10",
    "M0,0 L0,16 M0,0 L9,6 L0,10",
    "M5,0 L5,16 M0,3 L10,13 M10,3 L0,13",
    "M0,16 L0,0 L10,8 L10,16",
    "M0,0 L10,16 M10,0 L0,16 M5,0 L5,5",
    "M2,0 L2,16 M8,0 L8,16 M2,6 L8,10",
    "M5,0 L0,8 L5,16 L10,8 Z",
    "M0,4 L5,0 L10,4 M5,0 L5,16 M0,12 L10,12",
    "M0,0 L10,0 L0,16 L10,16",
    "M5,0 L5,16 M5,6 L0,2 M5,6 L10,2 M5,12 L10,16",
]


def glyph(i, x, y, s=1.0, rot=0.0):
    g = GLYPHS[i % len(GLYPHS)]
    return (f'<path d="{g}" transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) '
            f'scale({s:.2f}) translate(-5,-8)"/>')


parts = []
add = parts.append
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')

# window geometry
XL, XR, SPRING, APEX = 400, 880, 350, 14
R_OUT, ARCH = pointed_arch(XL, XR, SPRING, APEX)
_, ARCH_IN = pointed_arch(XL + 14, XR - 14, SPRING, APEX + 22)
ROSE_C, ROSE_R = (CX, 200), 118
L1 = lancet(428, 628, 470, 338, 708)
L2 = lancet(652, 852, 470, 338, 708)

add("""<defs>
  <radialGradient id="glow" cx="50%" cy="26%" r="62%">
    <stop offset="0" stop-color="#27c47b" stop-opacity=".10"/>
    <stop offset=".45" stop-color="#126b43" stop-opacity=".045"/>
    <stop offset="1" stop-color="#040907" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="vignette" cx="50%" cy="45%" r="75%">
    <stop offset=".55" stop-color="#000" stop-opacity="0"/>
    <stop offset="1" stop-color="#000" stop-opacity=".62"/>
  </radialGradient>
  <linearGradient id="ray" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#8ff5c0" stop-opacity=".034"/>
    <stop offset="1" stop-color="#8ff5c0" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity="1"/>
    <stop offset=".78" stop-color="#fff" stop-opacity=".75"/>
    <stop offset="1" stop-color="#fff" stop-opacity=".25"/>
  </linearGradient>
  <mask id="fadeMask"><rect width="1280" height="720" fill="url(#fade)"/></mask>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="7" stitchTiles="stitch"/>
    <feColorMatrix values="0 0 0 0 .55  0 0 0 0 1  0 0 0 0 .75  0 0 0 .05 0"/>
  </filter>""")
add(f'  <clipPath id="l1"><path d="{L1}"/></clipPath>')
add(f'  <clipPath id="l2"><path d="{L2}"/></clipPath>')
add(f'  <clipPath id="rose"><circle cx="{ROSE_C[0]}" cy="{ROSE_C[1]}" r="{ROSE_R}"/></clipPath>')
add(f'  <clipPath id="spandrel"><path clip-rule="evenodd" d="{ARCH_IN} M{ROSE_C[0] - ROSE_R - 6},{ROSE_C[1]} a{ROSE_R + 6},{ROSE_R + 6} 0 1 0 {2 * ROSE_R + 12},0 a{ROSE_R + 6},{ROSE_R + 6} 0 1 0 -{2 * ROSE_R + 12},0 Z M{XL + 14},340 H{XR - 14} V720 H{XL + 14} Z"/></clipPath>')
add("</defs>")

# ground
add('<rect width="1280" height="720" fill="#040907"/>')

# stone coursing outside the window (ashlar), barely there
add('<g stroke="#8ff5c0" stroke-opacity=".022" stroke-width="1" fill="none">')
y, row = 0, 0
while y < H:
    add(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}"/>')
    off = 0 if row % 2 else 70
    for x in range(-off, W, 140):
        add(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y + 60}"/>')
    y += 60
    row += 1
add("</g>")
# mask the coursing away inside the window opening
add(f'<path d="{ARCH}" fill="#040907"/>')

# soft backlight + rays fanning from the rose
add('<rect width="1280" height="720" fill="url(#glow)"/>')
add('<g fill="url(#ray)">')
for i in range(9):
    a = math.radians(-58 + i * 14.5)
    spread = math.radians(3.2)
    x0, y0 = ROSE_C
    L = 900
    p1 = (x0 + L * math.sin(a - spread), y0 + L * math.cos(a - spread))
    p2 = (x0 + L * math.sin(a + spread), y0 + L * math.cos(a + spread))
    add(f'<polygon points="{x0},{y0} {p1[0]:.0f},{p1[1]:.0f} {p2[0]:.0f},{p2[1]:.0f}"/>')
add("</g>")

# the glass, faded toward the bottom
add('<g mask="url(#fadeMask)" opacity=".2">')
add(f'<g clip-path="url(#l1)">{quarries(420, 330, 640, 710)}</g>')
add(f'<g clip-path="url(#l2)">{quarries(645, 330, 860, 710)}</g>')
# rose: radial panes (rings x sectors)
add('<g clip-path="url(#rose)">')
cx, cy = ROSE_C
rings = [0, 24, 52, 86, ROSE_R + 2]
for ri in range(len(rings) - 1):
    n = [1, 8, 16, 24][ri]
    r0, r1 = rings[ri], rings[ri + 1]
    for k in range(n):
        a0 = 2 * math.pi * k / n + (math.pi / n if ri % 2 else 0)
        a1 = a0 + 2 * math.pi / n
        op = rnd.uniform(0.35, 1.0)
        if n == 1:
            add(f'<circle cx="{cx}" cy="{cy}" r="{r1}" fill="#8ff5c0" fill-opacity=".9"/>')
            continue
        pts = [(cx + r0 * math.cos(a0), cy + r0 * math.sin(a0)), (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0)),
               (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1)), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1))]
        d = (f"M{pts[0][0]:.1f},{pts[0][1]:.1f} L{pts[1][0]:.1f},{pts[1][1]:.1f} "
             f"A{r1},{r1} 0 0 1 {pts[2][0]:.1f},{pts[2][1]:.1f} L{pts[3][0]:.1f},{pts[3][1]:.1f} "
             f"A{r0},{r0} 0 0 0 {pts[0][0]:.1f},{pts[0][1]:.1f} Z")
        add(f'<path d="{d}" fill="{pick()}" fill-opacity="{op:.2f}" stroke="#010302" stroke-width="2.4"/>')
add("</g>")
# spandrel panes between the rose and the arch head
add(f'<g clip-path="url(#spandrel)">{quarries(XL, APEX, XR, 372, 46, 60)}</g>')
add("</g>")

# tracery: stone mullions, rose foils, mouldings (pale green hairlines, very faint)
add(f'<g fill="none" stroke="{TRACERY}" stroke-linejoin="round">')
add(f'<path d="{ARCH}" stroke-opacity=".11" stroke-width="2"/>')
add(f'<path d="{ARCH_IN}" stroke-opacity=".08" stroke-width="1.2"/>')
_, outer2 = pointed_arch(XL - 22, XR + 22, SPRING, APEX - 26)
_, outer3 = pointed_arch(XL - 40, XR + 40, SPRING, APEX - 50)
add(f'<path d="{outer2}" stroke-opacity=".06" stroke-width="1"/>')
add(f'<path d="{outer3}" stroke-opacity=".035" stroke-width="6"/>')
add(f'<path d="{L1}" stroke-opacity=".10" stroke-width="1.6"/>')
add(f'<path d="{L2}" stroke-opacity=".10" stroke-width="1.6"/>')
add(f'<circle cx="{cx}" cy="{cy}" r="{ROSE_R}" stroke-opacity=".12" stroke-width="2"/>')
add(f'<circle cx="{cx}" cy="{cy}" r="{ROSE_R + 22}" stroke-opacity=".07" stroke-width="1"/>')
add(f'<circle cx="{cx}" cy="{cy}" r="24" stroke-opacity=".12" stroke-width="1.4"/>')
# twelve foils (trefoil-ish lobes) around the rose
for k in range(12):
    a = 2 * math.pi * k / 12
    fx, fy = cx + 82 * math.cos(a), cy + 82 * math.sin(a)
    add(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="27" stroke-opacity=".075" stroke-width="1.1"/>')
    x1, y1 = cx + 24 * math.cos(a), cy + 24 * math.sin(a)
    x2, y2 = cx + ROSE_R * math.cos(a), cy + ROSE_R * math.sin(a)
    add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke-opacity=".09" stroke-width="1.4"/>')
# quatrefoil between lancet heads
qx, qy = CX, 362
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    add(f'<circle cx="{qx + 11 * math.cos(a):.1f}" cy="{qy + 11 * math.sin(a):.1f}" r="11" stroke-opacity=".08" stroke-width="1"/>')
# central mullion and transom
add(f'<line x1="{CX}" y1="420" x2="{CX}" y2="{H}" stroke-opacity=".08" stroke-width="5"/>')
for yy in (560,):
    add(f'<line x1="428" y1="{yy}" x2="628" y2="{yy}" stroke-opacity=".07" stroke-width="2"/>')
    add(f'<line x1="652" y1="{yy}" x2="852" y2="{yy}" stroke-opacity=".07" stroke-width="2"/>')
add("</g>")

# runes: a ring around the rose and a band along the springline
add(f'<g fill="none" stroke="{TRACERY}" stroke-opacity=".13" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round">')
n = 28
for k in range(n):
    a = 2 * math.pi * k / n - math.pi / 2
    rx, ry = cx + (ROSE_R + 11) * math.cos(a), cy + (ROSE_R + 11) * math.sin(a)
    add(glyph(rnd.randrange(len(GLYPHS)), rx, ry, 0.62, math.degrees(a) + 90))
band_y = SPRING + 14
add(f'<line x1="{XL - 60}" y1="{band_y - 12}" x2="{XR + 60}" y2="{band_y - 12}" stroke-opacity=".06"/>')
add(f'<line x1="{XL - 60}" y1="{band_y + 12}" x2="{XR + 60}" y2="{band_y + 12}" stroke-opacity=".06"/>')
x = XL - 50
while x < XR + 56:
    if not (XL + 30 < x < XR - 30):  # runes only on the jambs, the glass stays clean
        add(glyph(rnd.randrange(len(GLYPHS)), x, band_y, 0.85))
    x += 20
add("</g>")

# small corner runes, almost invisible, to frame the page
add(f'<g fill="none" stroke="{TRACERY}" stroke-opacity=".05" stroke-width="1.2" stroke-linecap="round">')
for i, (x, y) in enumerate([(36, 36), (1244, 36), (36, 684), (1244, 684)]):
    add(glyph(i * 3, x, y, 1.1))
add("</g>")

add('<rect width="1280" height="720" filter="url(#grain)"/>')
add('<rect width="1280" height="720" fill="url(#vignette)"/>')
add("</svg>")

with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(parts) + "\n")
print("wrote", sys.argv[1])
