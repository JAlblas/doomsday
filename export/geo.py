"""Turn Natural Earth country outlines (world-atlas TopoJSON) into ready-to-draw SVG paths.

Projection: Natural Earth I (the same formula as d3.geoNaturalEarth1), cropped to
84°N–58°S (no Antarctica). Points, rings and great-circle arcs are projected here,
so the dashboard needs no mapping library and works as a single file.
"""
from pathlib import Path
import json
import math

TOPO = Path(__file__).resolve().parents[1] / "data" / "geo" / "countries-110m.json"
SCALE = 160
LAT_TOP, LAT_BOTTOM = 84.0, -58.0
ANTARCTICA = "010"


def _raw(lon, lat):
    lam, phi = math.radians(lon), math.radians(lat)
    p2 = phi * phi
    p4 = p2 * p2
    x = lam * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)))
    y = phi * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))
    return x, y


_XMAX = _raw(180, 0)[0]
_YTOP = _raw(0, LAT_TOP)[1]
_YBOT = _raw(0, LAT_BOTTOM)[1]
WIDTH = round(2 * _XMAX * SCALE)
HEIGHT = round((_YTOP - _YBOT) * SCALE)


def project(lon, lat):
    x, y = _raw(lon, lat)
    return round((x + _XMAX) * SCALE, 1), round((_YTOP - y) * SCALE, 1)


def _unwrap(coords):
    """Keep a ring continuous across the antimeridian. The overflow is clipped by the outline."""
    out, offset, prev = [], 0.0, None
    for lon, lat in coords:
        if prev is not None:
            d = lon + offset - prev
            if d > 180:
                offset -= 360
            elif d < -180:
                offset += 360
        prev = lon + offset
        out.append((prev, lat))
    return out


def _path(rings):
    parts = []
    for ring in rings:
        pts = [project(lon, lat) for lon, lat in _unwrap(ring)]
        parts.append("M" + "L".join(f"{x},{y}" for x, y in pts) + "Z")
    return "".join(parts)


def outline():
    """The projected edge of the cropped globe: used as ocean fill and clip path."""
    right = [(180, lat) for lat in range(int(LAT_TOP), int(LAT_BOTTOM) - 1, -2)]
    left = [(-180, lat) for lat in range(int(LAT_BOTTOM), int(LAT_TOP) + 1, 2)]
    pts = [project(lon, lat) for lon, lat in right + left]
    return "M" + "L".join(f"{x},{y}" for x, y in pts) + "Z"


def great_circle(lon1, lat1, lon2, lat2, steps=64):
    """Points along the shortest path on the sphere (slerp), as one SVG path."""
    def vec(lon, lat):
        l, p = math.radians(lon), math.radians(lat)
        return (math.cos(p) * math.cos(l), math.cos(p) * math.sin(l), math.sin(p))
    a, b = vec(lon1, lat1), vec(lon2, lat2)
    omega = math.acos(max(-1.0, min(1.0, sum(i * j for i, j in zip(a, b)))))
    pts = []
    for i in range(steps + 1):
        t = i / steps
        if omega == 0:
            v = a
        else:
            s1, s2 = math.sin((1 - t) * omega) / math.sin(omega), math.sin(t * omega) / math.sin(omega)
            v = tuple(s1 * i_ + s2 * j_ for i_, j_ in zip(a, b))
        pts.append((math.degrees(math.atan2(v[1], v[0])), math.degrees(math.asin(v[2]))))
    proj = [project(lon, lat) for lon, lat in _unwrap(pts)]
    return "M" + "L".join(f"{x},{y}" for x, y in proj)


def countries():
    topo = json.loads(TOPO.read_text(encoding="utf-8"))
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:  # delta-decode quantized arcs
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(indexes):
        pts = []
        for i in indexes:
            seg = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.extend(seg if not pts else seg[1:])
        return pts

    out = []
    for g in topo["objects"]["countries"]["geometries"]:
        if g.get("id") == ANTARCTICA or g["type"] not in ("Polygon", "MultiPolygon"):
            continue
        polys = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
        rings = [ring(r) for poly in polys for r in poly]
        out.append({"id": g.get("id"), "name": g["properties"]["name"], "d": _path(rings)})
    return out
