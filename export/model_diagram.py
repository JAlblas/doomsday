"""Draw the Power BI semantic model as a theme-able SVG for the web dashboard.

Reads the TMDL in powerbi/Doomsday.SemanticModel/definition/ (read only) and
writes dashboard/semantic_model.svg. Stdlib only.

Layout (generic, nothing about this model is hard-coded):
  * tables are grouped into connected components by relationship; the largest
    component is drawn first, the rest below it;
  * inside a component the fact tables form the centre column, the dimension
    that filters the most facts sits to their left (its own outriggers, such as
    Calendar, further left), and the remaining dimensions and related marts sit
    to the right, aligned with the fact they filter;
  * tables without relationships (standalone marts, helpers) and the
    DataFolder parameter go into a side group; _Measures gets a wide box below.

Styling uses CSS custom properties with dark fallbacks, so an inlined copy
picks up the page palette (--panel, --card, --ink, --muted, --accent, --line).
"""
from __future__ import annotations

import html
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "powerbi" / "Doomsday.SemanticModel"
DEF = MODEL_DIR / "definition"
OUT = ROOT / "dashboard" / "semantic_model.svg"

# ---------------------------------------------------------------- TMDL parsing


def _indent(line: str) -> int:
    n = 0
    for ch in line:
        if ch == "\t":
            n += 1
        else:
            break
    return n


def _read_name(s: str) -> tuple[str, str]:
    """Read a TMDL object name (quoted with '' escapes, or bare) from the start of s."""
    s = s.lstrip()
    if s.startswith("'"):
        i, out = 1, []
        while i < len(s):
            if s[i] == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                return "".join(out), s[i + 1:]
            out.append(s[i])
            i += 1
        return "".join(out), ""
    m = re.match(r"[^\s=.:]+", s)
    if not m:
        return "", s
    return m.group(0), s[m.end():]


def _split_ref(ref: str) -> tuple[str, str]:
    """'Box Office'.'Film ID' -> ('Box Office', 'Film ID')."""
    t, rest = _read_name(ref.strip())
    rest = rest.lstrip()
    if rest.startswith("."):
        c, _ = _read_name(rest[1:])
        return t, c
    return t, ""


def _blocks(lines: list[str], level: int):
    """Yield (header, body_lines) for each object that starts at the given indent."""
    cur, body = None, []
    for ln in lines:
        if not ln.strip():
            if cur is not None:
                body.append(ln)
            continue
        if _indent(ln) == level and not ln.strip().startswith("///"):
            if cur is not None:
                yield cur, body
            cur, body = ln.strip(), []
        elif _indent(ln) < level:
            if cur is not None:
                yield cur, body
            cur, body = None, []
        elif cur is not None:
            body.append(ln)
    if cur is not None:
        yield cur, body


def _props(body: list[str], level: int) -> dict[str, str | bool]:
    props: dict[str, str | bool] = {}
    for ln in body:
        if not ln.strip() or _indent(ln) != level:
            continue
        s = ln.strip()
        m = re.match(r"([A-Za-z_][\w]*)\s*:\s*(.*)$", s)
        if m:
            props[m.group(1)] = m.group(2).strip()
        elif re.fullmatch(r"[A-Za-z_]\w*", s):
            props[s] = True
    return props


def parse_table(path: Path) -> dict:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    table = None
    for header, body in _blocks(lines, 0):
        if header.startswith("table "):
            name, _ = _read_name(header[6:])
            table = {"name": name, "columns": [], "measures": [], "source": "",
                     "props": _props(body, 1)}
            for h, b in _blocks(body, 1):
                if h.startswith("column "):
                    cname, _ = _read_name(h[7:])
                    p = _props(b, 2)
                    table["columns"].append({
                        "name": cname,
                        "hidden": bool(p.get("isHidden")),
                        "isKey": bool(p.get("isKey")),
                        "dataType": p.get("dataType", ""),
                    })
                elif h.startswith("measure "):
                    mname, rest = _read_name(h[8:])
                    expr = rest.split("=", 1)[1].strip() if "=" in rest else ""
                    p = _props(b, 2)
                    if not expr or expr == "```":  # multi-line expression
                        expr_lines = [x.strip() for x in b
                                      if x.strip() and _indent(x) >= 3 and x.strip() != "```"]
                        expr = " ".join(expr_lines)
                    table["measures"].append({
                        "name": mname, "expr": expr,
                        "folder": str(p.get("displayFolder", "") or "").strip("'\""),
                        "hidden": bool(p.get("isHidden")),
                    })
                elif h.startswith("partition "):
                    src = "\n".join(b)
                    m = re.search(r'"([\w\-]+)\.parquet"', src)
                    if m:
                        table["source"] = m.group(1)
                    elif "#table(" in src:
                        table["source"] = "inline #table"
                    elif re.search(r"\b(List\.Dates|CALENDAR)", src):
                        table["source"] = "generated in M"
    return table


def parse_relationships(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rels = []
    for header, body in _blocks(path.read_text(encoding="utf-8-sig").splitlines(), 0):
        if not header.startswith("relationship "):
            continue
        p = _props(body, 1)
        ft, fc = _split_ref(str(p.get("fromColumn", "")))
        tt, tc = _split_ref(str(p.get("toColumn", "")))
        rels.append({
            "from": ft, "fromCol": fc, "to": tt, "toCol": tc,
            "fromCard": str(p.get("fromCardinality", "many")),
            "toCard": str(p.get("toCardinality", "one")),
            "both": str(p.get("crossFilteringBehavior", "")).lower() == "bothdirections",
            "active": str(p.get("isActive", "true")).lower() != "false",
        })
    return rels


def parse_model(path: Path) -> tuple[list[str], dict[str, str]]:
    order, ann = [], {}
    if path.exists():
        for ln in path.read_text(encoding="utf-8-sig").splitlines():
            s = ln.strip()
            if s.startswith("ref table "):
                order.append(_read_name(s[10:])[0])
            m = re.match(r"annotation\s+(\S+)\s*=\s*(.*)$", s)
            if m:
                ann[m.group(1)] = m.group(2)
    return order, ann


def parse_parameters(path: Path) -> list[dict]:
    params = []
    if not path.exists():
        return params
    for header, _ in _blocks(path.read_text(encoding="utf-8-sig").splitlines(), 0):
        if header.startswith("expression "):
            name, rest = _read_name(header[11:])
            if "IsParameterQuery=true" in rest.replace(" ", ""):
                t = re.search(r'Type="(\w+)"', rest)
                params.append({"name": name, "type": t.group(1) if t else ""})
    return params


# ---------------------------------------------------------------- semantics


def assign_roles(tables: dict[str, dict], rels: list[dict]) -> None:
    one_side, many_side = set(), set()
    for r in rels:
        for t, card in ((r["from"], r["fromCard"]), (r["to"], r["toCard"])):
            (one_side if card == "one" else many_side).add(t)
    for t in tables.values():
        visible_cols = [c for c in t["columns"] if not c["hidden"]]
        src = t["source"]
        if t["measures"] and not visible_cols:
            role = "measures"
        elif t["props"].get("dataCategory") == "Time":
            role = "date"
        elif src.startswith(("fct_", "fact_")):
            role = "fact"
        elif src.startswith("dim_"):
            role = "dimension"
        elif src.startswith("mart_"):
            role = "mart"
        elif t["name"] in many_side and t["name"] not in one_side:
            role = "fact"
        elif t["name"] in one_side:
            role = "dimension"
        else:
            role = "mart"
        t["role"] = role
        rel_cols = {}
        for r in rels:
            if r["from"] == t["name"]:
                rel_cols[r["fromCol"]] = "PK" if r["fromCard"] == "one" else "FK"
            if r["to"] == t["name"]:
                rel_cols.setdefault(r["toCol"], "PK" if r["toCard"] == "one" else "FK")
        keys = []
        for c in t["columns"]:
            if c["name"] in rel_cols:
                keys.append((rel_cols[c["name"]], c["name"]))
            elif c["isKey"] or re.search(r"(\bID|\bKey)$", c["name"]):
                keys.append(("key", c["name"]))
        order = {"PK": 0, "FK": 1, "key": 2}
        keys.sort(key=lambda k: order[k[0]])
        t["keys"] = keys
        t["other_cols"] = len([c for c in t["columns"]]) - len(keys)


def measure_folders(tables: dict[str, dict]) -> list[tuple[str, list[str]]]:
    """Group measures by display folder; fall back to the table they mostly read."""
    measures = [m for t in tables.values() for m in t["measures"]]
    by_name = {m["name"]: m for m in measures}
    names = sorted(tables, key=len, reverse=True)
    home: dict[str, str] = {}

    def table_refs(expr: str) -> list[str]:
        refs = []
        # 'Quoted Name' or bare identifiers, with or without a [column] after them
        bare = re.sub(r'"[^"]*"', " ", re.sub(r"\[[^\]]*\]", " ", expr))
        for m in re.finditer(r"'((?:[^']|'')+)'|\b([A-Za-z_]\w*)\b", bare):
            n = (m.group(1) or m.group(2)).replace("''", "'")
            if n in tables:
                refs.append(n)
        return refs

    def resolve(name: str, seen=()) -> str:
        if name in home:
            return home[name]
        m = by_name[name]
        if m["folder"]:
            home[name] = m["folder"]
            return m["folder"]
        cnt: Counter = Counter()
        first: dict[str, int] = {}
        for i, t in enumerate(table_refs(m["expr"])):
            cnt[t] += 1
            first.setdefault(t, i)
        stripped = re.sub(r"'(?:[^']|'')+'\s*\[[^\]]*\]|\b\w+\s*\[[^\]]*\]", "", m["expr"])
        for j, ref in enumerate(re.findall(r"\[([^\]]+)\]", stripped)):
            if ref in by_name and ref != name and ref not in seen:
                t = resolve(ref, seen + (name,))
                cnt[t] += 1
                first.setdefault(t, 1000 + j)
        if not cnt:
            home[name] = "Other"
        else:
            home[name] = max(cnt, key=lambda k: (cnt[k], -first[k]))
        return home[name]

    groups: dict[str, list[str]] = defaultdict(list)
    for m in measures:
        if not m["hidden"]:
            groups[resolve(m["name"])].append(m["name"])
    ordered = sorted(groups.items(), key=lambda kv: (kv[0] == "Other", -len(kv[1]), kv[0]))
    return ordered


# ---------------------------------------------------------------- geometry

W_CANVAS = 1200
MARGIN = 24
BOX_W = 190
COL_GAP = 52
TOP = 104
HEAD_H = 46
ROW_H = 19
PAD_B = 10
SIDE_X = MARGIN + 4 * BOX_W + 3 * COL_GAP + 20  # 960
SIDE_W = W_CANVAS - MARGIN - SIDE_X


def text_w(s: str, size: float, bold: bool = False, mono: bool = False) -> float:
    return len(s) * size * (0.6 if mono else 0.58 if bold else 0.54)


def box_height(t: dict) -> int:
    rows = len(t["keys"]) + (1 if t["other_cols"] else 0)
    return HEAD_H + rows * ROW_H + PAD_B


def col_x(c: int) -> int:
    return MARGIN + c * (BOX_W + COL_GAP)


def layout_components(tables, rels, order):
    rank = {n: i for i, n in enumerate(order)}
    adj: dict[str, set] = defaultdict(set)
    for r in rels:
        if r["from"] in tables and r["to"] in tables:
            adj[r["from"]].add(r["to"])
            adj[r["to"]].add(r["from"])
    seen, comps = set(), []
    for n in sorted(adj, key=lambda x: rank.get(x, 999)):
        if n in seen:
            continue
        stack, comp = [n], []
        seen.add(n)
        while stack:
            x = stack.pop()
            comp.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        comps.append(sorted(comp, key=lambda x: rank.get(x, 999)))
    comps.sort(key=lambda c: (-len(c), rank.get(c[0], 999)))

    pos: dict[str, tuple[int, int, int, int]] = {}
    col_of: dict[str, int] = {}
    y0 = TOP
    for comp in comps:
        centre = [n for n in comp if tables[n]["role"] == "fact"]
        if not centre:  # dimension-only cluster: use pure many-side tables as centre
            ones = {r["to"] for r in rels if r["toCard"] == "one"} | \
                   {r["from"] for r in rels if r["fromCard"] == "one"}
            centre = [n for n in comp if n not in ones] or comp[:1]
        cols = {n: 2 for n in centre}
        rest = [n for n in comp if n not in cols]
        links = {n: len(adj[n] & set(centre)) for n in rest}
        adjacent = [n for n in rest if links[n]]
        if adjacent:
            hub = max(adjacent, key=lambda n: (links[n], -rank.get(n, 999)))
            for n in adjacent:
                cols[n] = 1 if (n == hub or links[n] >= 2) else 3
        frontier = [n for n in rest if n not in cols]
        parent: dict[str, str] = {}
        while frontier:
            progressed = False
            for n in list(frontier):
                placed = [p for p in adj[n] if p in cols]
                if placed:
                    p = min(placed, key=lambda q: cols[q])
                    parent[n] = p
                    cols[n] = 0 if cols[p] <= 1 else 3
                    frontier.remove(n)
                    progressed = True
            if not progressed:
                for n in frontier:
                    cols[n] = 3
                break

        heights = {n: box_height(tables[n]) for n in comp}
        cy: dict[str, float] = {}
        tops: dict[str, float] = {}

        def stack_col(names, desired):
            y = y0
            for n in sorted(names, key=lambda n: (desired[n], rank.get(n, 999))):
                top = max(y, desired[n] - heights[n] / 2)
                tops[n] = top
                cy[n] = top + heights[n] / 2
                y = top + heights[n] + 22

        # centre column: plain stack
        stack_col([n for n in comp if cols[n] == 2],
                  {n: i for i, n in enumerate(n for n in comp if cols[n] == 2)})
        # if the centre is shorter than the left hub stack, it still starts at y0
        for c in (3, 1):
            names = [n for n in comp if cols[n] == c]
            desired = {}
            for n in names:
                ref = [cy[p] for p in adj[n] if p in cy and cols[p] == 2]
                desired[n] = sum(ref) / len(ref) if ref else y0 + heights[n] / 2
            stack_col(names, desired)
        # outriggers: stacked as a group centred on their parent
        names0 = [n for n in comp if cols[n] == 0]
        groups = defaultdict(list)
        for n in names0:
            groups[parent.get(n, "")].append(n)
        desired = {}
        for p, kids in groups.items():
            total = sum(heights[k] for k in kids) + 22 * (len(kids) - 1)
            start = (cy.get(p, y0) - total / 2)
            # spread outriggers a little further than the parent so lines angle cleanly
            for k in kids:
                desired[k] = start + heights[k] / 2
                start += heights[k] + 22
        stack_col(names0, desired)
        # centre a lone left hub so its fact links fan out symmetrically
        bottom = 0
        for n in comp:
            pos[n] = (col_x(cols[n]), int(round(tops[n])), BOX_W, heights[n])
            col_of[n] = cols[n]
            bottom = max(bottom, tops[n] + heights[n])
        y0 = int(bottom) + 46
    return pos, col_of, comps, y0


# ---------------------------------------------------------------- SVG output

CSS = """
.sm-bg{fill:var(--panel,#0f1a14)}
.sm-box{fill:var(--card,#13231a);stroke:var(--line,#2a4434);stroke-width:1.2}
.sm-box.fact{stroke:var(--accent,#3ddc84);stroke-width:1.8}
.sm-box.mart{stroke-dasharray:5 4}
.sm-box.measures{stroke:var(--accent,#3ddc84);stroke-width:1.4}
.sm-box.parameter{stroke-dasharray:2 4}
.sm-head{fill:var(--ink,#e8f2ea);fill-opacity:.05}
.sm-head.fact,.sm-head.measures{fill:var(--accent,#3ddc84);fill-opacity:.16}
.sm-head.dimension,.sm-head.date{fill:var(--ink,#e8f2ea);fill-opacity:.08}
.sm-name{fill:var(--ink,#e8f2ea);font-size:15px;font-weight:700}
.sm-role{fill:var(--muted,var(--mute,#8fae98));font-size:10.5px;font-weight:600;letter-spacing:.09em;text-transform:uppercase}
.sm-role.fact,.sm-role.measures{fill:var(--accent,#3ddc84)}
.sm-src{fill:var(--muted,var(--mute,#8fae98));font-size:10.5px;font-family:ui-monospace,"Cascadia Mono",Consolas,Menlo,monospace}
.sm-col{fill:var(--ink,#e8f2ea);font-size:12.5px}
.sm-col.key{fill:var(--muted,var(--mute,#8fae98))}
.sm-tag{font-size:9.5px;font-weight:700;letter-spacing:.06em;fill:var(--accent,#3ddc84)}
.sm-tag.key{fill:var(--muted,var(--mute,#8fae98))}
.sm-more{fill:var(--muted,var(--mute,#8fae98));font-size:12px;font-style:italic}
.sm-rel{fill:none;stroke:var(--muted,var(--mute,#8fae98));stroke-width:1.6;stroke-linejoin:round}
.sm-rel.inactive{stroke-dasharray:6 5}
.sm-arrow{fill:var(--accent,#3ddc84)}
.sm-card{fill:var(--ink,#e8f2ea);font-size:12px;font-weight:700}
.sm-title{fill:var(--ink,#e8f2ea);font-size:20px;font-weight:700}
.sm-sub{fill:var(--muted,var(--mute,#8fae98));font-size:12.5px}
.sm-group{fill:none;stroke:var(--line,#2a4434);stroke-width:1;stroke-dasharray:3 5}
.sm-glabel{fill:var(--muted,var(--mute,#8fae98));font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.sm-fold{fill:var(--accent,#3ddc84);font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.sm-meas{fill:var(--ink,#e8f2ea);font-size:12.5px}
.sm-leg{fill:var(--muted,var(--mute,#8fae98));font-size:11.5px}
"""

FONT = 'system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif'


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def fit(s: str, size: float, width: float, bold=False, mono=False) -> str:
    if text_w(s, size, bold, mono) <= width:
        return s
    while s and text_w(s + "…", size, bold, mono) > width:
        s = s[:-1]
    return s.rstrip() + "…"


ROLE_LABEL = {"fact": "fact", "dimension": "dimension", "date": "date dimension",
              "mart": "mart", "measures": "measures", "parameter": "parameter"}


def draw_box(out, t, x, y, w, h):
    role = t["role"]
    out.append(f'<g class="sm-table" data-role="{role}">')
    out.append(f'<rect class="sm-box {role}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>')
    out.append(f'<path class="sm-head {role}" d="M{x} {y + 8}a8 8 0 0 1 8-8h{w - 16}a8 8 0 0 1 8 8v{HEAD_H - 10}h{-w}z"/>')
    out.append(f'<text class="sm-role {role}" x="{x + 10}" y="{y + 15}">{esc(ROLE_LABEL[role])}</text>')
    src = t["source"]
    if src and not src.startswith(("inline", "generated")):
        role_w = text_w(ROLE_LABEL[role], 10.5, True) * 1.18 + 16
        s = fit(src, 10.5, w - role_w - 10, mono=True)
        out.append(f'<text class="sm-src" x="{x + w - 9}" y="{y + 15}" text-anchor="end">{esc(s)}</text>')
    out.append(f'<text class="sm-name" x="{x + 10}" y="{y + 35}">{esc(fit(t["name"], 15, w - 20, True))}</text>')
    yy = y + HEAD_H + 15
    for tag, col in t["keys"]:
        cls = "key" if tag == "key" else ""
        out.append(f'<text class="sm-tag {cls}" x="{x + 10}" y="{yy}">{tag}</text>')
        out.append(f'<text class="sm-col {cls}" x="{x + 40}" y="{yy}">{esc(fit(col, 12.5, w - 50))}</text>')
        yy += ROW_H
    if t["other_cols"]:
        n = t["other_cols"]
        out.append(f'<text class="sm-more" x="{x + 10}" y="{yy}">+ {n} more column{"s" if n != 1 else ""}</text>')
    out.append("</g>")


def route_relationships(rels, pos, col_of):
    """Orthogonal connectors between facing box edges, with lanes in each gap."""
    ends = []  # (table, side, rel index, other table)
    plan = []
    for i, r in enumerate(rels):
        a, b = r["to"], r["from"]  # draw from the 'one' end when it is the to-side
        if r["fromCard"] == "one" and r["toCard"] != "one":
            a, b = r["from"], r["to"]
        if a not in pos or b not in pos:
            continue
        ax, bx = pos[a][0], pos[b][0]
        if ax < bx:
            sa, sb = "R", "L"
        elif ax > bx:
            sa, sb = "L", "R"
        else:
            sa = sb = "R"
        plan.append((i, a, b, sa, sb))
        ends.append((a, sa, i, b))
        ends.append((b, sb, i, a))
    # port y per edge
    port: dict[tuple[int, str], float] = {}
    by_edge = defaultdict(list)
    for t, side, i, other in ends:
        by_edge[(t, side)].append((i, other))
    for (t, side), items in by_edge.items():
        x, y, w, h = pos[t]
        lo, hi = y + HEAD_H / 2 + 4, y + h - 12
        items.sort(key=lambda it: pos[it[1]][1] + pos[it[1]][3] / 2)
        desired = [min(hi, max(lo, pos[o][1] + pos[o][3] / 2)) for _, o in items]
        gap = 20
        ys = []
        for d in desired:
            ys.append(max(d, ys[-1] + gap) if ys else d)
        overflow = ys[-1] - hi
        if overflow > 0:
            ys = [v - overflow for v in ys]
            for k in range(1, len(ys)):
                ys[k] = max(ys[k], ys[k - 1] + gap)
        for (i, _), v in zip(items, ys):
            port[(i, t)] = v
    # straighten: if both ends could share a y, use it
    for i, a, b, sa, sb in plan:
        ya, yb = port[(i, a)], port[(i, b)]
        if abs(ya - yb) < 1:
            continue
        ea, eb = by_edge[(a, sa)], by_edge[(b, sb)]
        if len(eb) == 1:
            bx, by, bw, bh = pos[b]
            if by + HEAD_H / 2 + 4 <= ya <= by + bh - 12:
                port[(i, b)] = ya
        elif len(ea) == 1:
            ax_, ay, aw, ah = pos[a]
            if ay + HEAD_H / 2 + 4 <= yb <= ay + ah - 12:
                port[(i, a)] = yb
    # lanes for elbows within each gap
    segs = []
    for i, a, b, sa, sb in plan:
        ax, ay_, aw, ah = pos[a]
        bx, by_, bw, bh = pos[b]
        p1 = (ax + aw if sa == "R" else ax, port[(i, a)])
        p2 = (bx + bw if sb == "R" else bx, port[(i, b)])
        segs.append([i, p1, p2, sa, sb, None])
    gaps = defaultdict(list)
    for s in segs:
        i, p1, p2, sa, sb, _ = s
        if abs(p1[1] - p2[1]) >= 1:
            key = round(min(p1[0], p2[0])) if sa != sb else ("loop", round(p1[0]))
            gaps[key].append(s)
    for key, ss in gaps.items():
        ss.sort(key=lambda s: min(s[1][1], s[2][1]))
        lanes: list[float] = []
        assign = []
        for s in ss:
            lo, hi = sorted((s[1][1], s[2][1]))
            for li, end in enumerate(lanes):
                if lo > end + 8:
                    lanes[li] = hi
                    assign.append(li)
                    break
            else:
                lanes.append(hi)
                assign.append(len(lanes) - 1)
        n = len(lanes)
        for s, li in zip(ss, assign):
            if s[3] == s[4]:
                s[5] = s[1][0] + 24 + li * 12
            else:
                mid = (s[1][0] + s[2][0]) / 2
                s[5] = mid + (li - (n - 1) / 2) * 12
    return {s[0]: s for s in segs}


def arrow(cx, cy, dx, dy, size=6.5):
    # triangle pointing along (dx, dy)
    px, py = -dy, dx
    tip = (cx + dx * size, cy + dy * size)
    b1 = (cx - dx * size + px * size * 0.8, cy - dy * size + py * size * 0.8)
    b2 = (cx - dx * size - px * size * 0.8, cy - dy * size - py * size * 0.8)
    return f'<path class="sm-arrow" d="M{tip[0]:.1f} {tip[1]:.1f}L{b1[0]:.1f} {b1[1]:.1f}L{b2[0]:.1f} {b2[1]:.1f}z"/>'


def draw_rel(out, r, seg):
    i, p1, p2, sa, sb, lane = seg
    if abs(p1[1] - p2[1]) < 1:
        pts = [p1, p2]
    else:
        pts = [p1, (lane, p1[1]), (lane, p2[1]), p2]
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    cls = "sm-rel" + ("" if r["active"] else " inactive")
    out.append(f'<path class="{cls}" d="{d}"/>')
    # cardinality: p1 is the 'one' end (filter source) unless the rel is 1:1 / m:m
    a_is_from = not (r["fromCard"] == "one" and r["toCard"] != "one")
    card_a = r["toCard"] if a_is_from else r["fromCard"]
    card_b = r["fromCard"] if a_is_from else r["toCard"]
    sym = {"one": "1", "many": "*"}
    for (x, y), side, card in ((p1, sa, card_a), (p2, sb, card_b)):
        tx = x + 7 if side == "R" else x - 7
        anchor = "start" if side == "R" else "end"
        dy = -5 if card == "one" else 2  # '*' sits high in the glyph box
        size = "" if card == "one" else ' style="font-size:15px"'
        out.append(f'<text class="sm-card" x="{tx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}"{size}>{sym.get(card, "?")}</text>')
    # filter-direction arrow(s) at the midpoint of the path, pointing towards p2
    segs = list(zip(pts, pts[1:]))
    lengths = [abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in segs]
    half = sum(lengths) / 2
    for (a, b), L in zip(segs, lengths):
        if half <= L:
            t = half / L if L else 0
            cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            dx = (b[0] - a[0]) / L if L else 1
            dy = (b[1] - a[1]) / L if L else 0
            break
        half -= L
    if r["both"]:
        out.append(arrow(cx + dx * 7, cy + dy * 7, dx, dy))
        out.append(arrow(cx - dx * 7, cy - dy * 7, -dx, -dy))
    else:
        out.append(arrow(cx, cy, dx, dy))


def build_svg() -> tuple[str, dict]:
    order, ann = parse_model(DEF / "model.tmdl")
    tables = {}
    for p in sorted((DEF / "tables").glob("*.tmdl")):
        t = parse_table(p)
        if t:
            tables[t["name"]] = t
    order = [n for n in order if n in tables] + sorted(n for n in tables if n not in order)
    rels = parse_relationships(DEF / "relationships.tmdl")
    params = parse_parameters(DEF / "expressions.tmdl")
    assign_roles(tables, rels)
    n_measures = sum(len(t["measures"]) for t in tables.values())

    pos, col_of, comps, main_bottom = layout_components(tables, rels, order)
    related = {n for c in comps for n in c}
    measure_tables = [n for n in order if tables[n]["role"] == "measures"]
    side = [n for n in order if n not in related and n not in measure_tables]

    out: list[str] = []
    body: list[str] = []

    # side group: standalone marts / helpers + parameters, as compact boxes
    sy = TOP + 22
    side_boxes = []
    for n in side:
        t = tables[n]
        h = HEAD_H + ROW_H + PAD_B - 2
        side_boxes.append((t, SIDE_X + 12, sy, SIDE_W - 24, h))
        sy += h + 12
    for p in params:
        t = {"name": p["name"], "role": "parameter", "source": "", "keys": [],
             "other_cols": 0, "ptype": p["type"]}
        h = HEAD_H + ROW_H + PAD_B - 2
        side_boxes.append((t, SIDE_X + 12, sy + 26, SIDE_W - 24, h))
        sy += h + 26
    side_bottom = sy + 4

    # measures box, full width of the star area
    groups = measure_folders(tables)
    m_x, m_w = MARGIN, 4 * BOX_W + 3 * COL_GAP
    m_y = max(main_bottom, side_bottom + 30)
    ncols = 4
    lines_total = sum(len(v) + 1 for _, v in groups) + len(groups) - 1
    target = -(-lines_total // ncols)
    columns: list[list] = [[]]
    used = 0
    for g in groups:
        need = len(g[1]) + 1
        if columns[-1] and used + need > target + 1 and len(columns) < ncols:
            columns.append([])
            used = 0
        columns[-1].append(g)
        used += need + 1
    col_lines = [sum(len(v) + 2 for _, v in c) - 1 for c in columns]
    m_h = HEAD_H + 14 + max(col_lines) * 18 + 6

    height = m_y + m_h + MARGIN
    if measure_tables:
        mt = tables[measure_tables[0]]
    title = (f"Semantic model: {len(tables)} tables · {len(rels)} relationships · "
             f"{n_measures} measures")
    tint = ann.get("__PBI_TimeIntelligenceEnabled", "")
    sub_bits = [MODEL_DIR.name.replace(".SemanticModel", "") + " semantic model",
                "import from Parquet" + (f" via {params[0]['name']}" if params else "")]
    if tint == "0":
        sub_bits.append("Auto date/time off")
    desc = ("Diagram of the Power BI semantic model. Fact tables "
            + ", ".join(n for n in order if tables[n]["role"] == "fact")
            + " sit in the centre; dimensions "
            + ", ".join(n for n in order if tables[n]["role"] in ("dimension", "date"))
            + " filter them through one-to-many relationships. Standalone marts: "
            + (", ".join(side) or "none") + f". {n_measures} measures live in "
            + (", ".join(measure_tables) or "no measure table") + ".")

    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_CANVAS} {height}" '
               f'width="100%" preserveAspectRatio="xMidYMin meet" role="img" '
               f'aria-labelledby="sm-title sm-desc" font-family=\'{FONT}\' '
               f'style="max-width:{W_CANVAS}px;height:auto;display:block">')
    out.append(f'<title id="sm-title">{esc(title)}</title>')
    out.append(f'<desc id="sm-desc">{esc(desc)}</desc>')
    out.append(f"<style>{CSS}</style>")
    out.append(f'<rect class="sm-bg" width="{W_CANVAS}" height="{height}" rx="12"/>')
    out.append(f'<text class="sm-title" x="{MARGIN}" y="40">{esc(title)}</text>')
    out.append(f'<text class="sm-sub" x="{MARGIN}" y="62">{esc(" · ".join(sub_bits))}</text>')

    # legend (top right)
    lx, ly = SIDE_X - 340, 34
    out.append('<g class="sm-legend">')
    out.append(f'<path class="sm-rel" d="M{lx} {ly}h56"/>')
    out.append(f'<text class="sm-card" x="{lx + 2}" y="{ly - 5}">1</text>')
    out.append(f'<text class="sm-card" x="{lx + 46}" y="{ly + 2}" style="font-size:15px">*</text>')
    out.append(arrow(lx + 28, ly, 1, 0))
    out.append(f'<text class="sm-leg" x="{lx + 64}" y="{ly + 4}">one-to-many, filter flows 1 → *</text>')
    ly2 = ly + 22
    out.append(f'<path class="sm-rel inactive" d="M{lx} {ly2}h56"/>')
    out.append(f'<text class="sm-leg" x="{lx + 64}" y="{ly2 + 4}">inactive</text>')
    out.append(f'<path class="sm-rel" d="M{lx + 130} {ly2}h56"/>')
    out.append(arrow(lx + 151, ly2, -1, 0, 5.5))
    out.append(arrow(lx + 165, ly2, 1, 0, 5.5))
    out.append(f'<text class="sm-leg" x="{lx + 194}" y="{ly2 + 4}">bidirectional</text>')
    out.append(f'<text class="sm-tag" x="{lx + 300}" y="{ly - 0}">PK</text>')
    out.append(f'<text class="sm-leg" x="{lx + 322}" y="{ly + 0}">key on the 1 side</text>')
    out.append(f'<text class="sm-tag" x="{lx + 300}" y="{ly2 + 4}">FK</text>')
    out.append(f'<text class="sm-leg" x="{lx + 322}" y="{ly2 + 4}">key on the * side</text>')
    out.append("</g>")

    # relationships first, boxes on top
    segs = route_relationships(rels, pos, col_of)
    for i, r in enumerate(rels):
        if i in segs:
            draw_rel(body, r, segs[i])
    for n in order:
        if n in pos:
            draw_box(body, tables[n], *pos[n])

    # component captions (small label above any extra clusters)
    for comp in comps[1:]:
        top = min(pos[n][1] for n in comp)
        facts = [n for n in comp if tables[n]["role"] == "fact"] or comp
        x = min(pos[n][0] for n in comp)
        body.append(f'<text class="sm-glabel" x="{x}" y="{top - 14}">separate star · {esc(", ".join(facts))}</text>')
    if comps:
        top = min(pos[n][1] for n in comps[0])
        body.append(f'<text class="sm-glabel" x="{MARGIN}" y="{top - 14}">star schema · facts centre, dimensions filter inwards</text>')

    # side group frame + boxes
    if side_boxes:
        body.append(f'<rect class="sm-group" x="{SIDE_X}" y="{TOP - 10}" width="{SIDE_W}" '
                    f'height="{side_bottom - TOP + 10}" rx="10"/>')
        body.append(f'<text class="sm-glabel" x="{SIDE_X + 12}" y="{TOP + 10}">standalone marts</text>')
        param_label_done = False
        for t, x, y, w, h in side_boxes:
            if t["role"] == "parameter" and not param_label_done:
                body.append(f'<text class="sm-glabel" x="{x}" y="{y - 10}">parameter (not a table)</text>')
                param_label_done = True
            body.append(f'<g class="sm-table" data-role="{t["role"]}">')
            body.append(f'<rect class="sm-box {t["role"]}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>')
            body.append(f'<path class="sm-head {t["role"]}" d="M{x} {y + 8}a8 8 0 0 1 8-8h{w - 16}a8 8 0 0 1 8 8v{HEAD_H - 10}h{-w}z"/>')
            body.append(f'<text class="sm-role {t["role"]}" x="{x + 10}" y="{y + 15}">{ROLE_LABEL[t["role"]]}</text>')
            if t["source"] and not t["source"].startswith(("inline", "generated")):
                body.append(f'<text class="sm-src" x="{x + w - 9}" y="{y + 15}" text-anchor="end">{esc(fit(t["source"], 10.5, w - text_w(ROLE_LABEL[t["role"]], 10.5, True) * 1.18 - 36, mono=True))}</text>')
            body.append(f'<text class="sm-name" x="{x + 10}" y="{y + 35}">{esc(t["name"])}</text>')
            if t["role"] == "parameter":
                info = f'{t.get("ptype") or "text"} · folder for the Parquet files'
            else:
                n = len(t["columns"])
                info = f'{n} column{"s" if n != 1 else ""}'
            body.append(f'<text class="sm-more" x="{x + 10}" y="{y + HEAD_H + 15}">{esc(info)}</text>')
            body.append("</g>")

    # measures box
    if measure_tables:
        mname = measure_tables[0]
        foldered = any(m["folder"] for t in tables.values() for m in t["measures"])
        body.append('<g class="sm-table" data-role="measures">')
        body.append(f'<rect class="sm-box measures" x="{m_x}" y="{m_y}" width="{m_w}" height="{m_h}" rx="8"/>')
        body.append(f'<path class="sm-head measures" d="M{m_x} {m_y + 8}a8 8 0 0 1 8-8h{m_w - 16}a8 8 0 0 1 8 8v{HEAD_H - 10}h{-m_w}z"/>')
        body.append(f'<text class="sm-role measures" x="{m_x + 10}" y="{m_y + 15}">measures table</text>')
        body.append(f'<text class="sm-name" x="{m_x + 10}" y="{m_y + 35}">{esc(mname)}</text>')
        note = (f"{n_measures} explicit measures · grouped by display folder" if foldered else
                f"{n_measures} explicit measures · grouped by the table each one reads")
        body.append(f'<text class="sm-sub" x="{m_x + m_w - 12}" y="{m_y + 30}" text-anchor="end">{esc(note)}</text>')
        cw = (m_w - 20) / ncols
        for ci, col in enumerate(columns):
            x = m_x + 14 + ci * cw
            y = m_y + HEAD_H + 22
            for gname, names in col:
                body.append(f'<text class="sm-fold" x="{x}" y="{y}">{esc(gname)} · {len(names)}</text>')
                y += 18
                for nm in names:
                    body.append(f'<text class="sm-meas" x="{x}" y="{y}">{esc(fit(nm, 12.5, cw - 14))}</text>')
                    y += 18
                y += 18
        body.append("</g>")

    out.extend(body)
    out.append("</svg>")
    stats = {"tables": len(tables), "relationships": len(rels), "measures": n_measures,
             "roles": {n: tables[n]["role"] for n in order}, "groups": groups}
    return "\n".join(out) + "\n", stats


def main() -> int:
    svg, stats = build_svg()
    OUT.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {stats['tables']} tables, "
          f"{stats['relationships']} relationships, {stats['measures']} measures")
    for n, r in stats["roles"].items():
        print(f"  {r:<10} {n}")
    for g, names in stats["groups"]:
        print(f"  [{g}] {len(names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
