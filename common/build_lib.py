# -*- coding: utf-8 -*-
"""
build_lib.py  -  Shared building blocks for every showroom hall (Blender 4.x / 5.x).

Contains: materials and textures, the lightmap-aware Builder, flat wall facets, ornament
primitives (leaves, flowers, ribbons, spirals), tubes, atlas helpers, material setup,
and the FBX / .blend export.

A hall's build.py imports everything from here, then:
    configure(__file__, "MyHall", radius=6.0)     before building
    make_materials()
    ...                                           build_floor(col), build_walls(col), ...
    finish(col)                                   checks the hall and saves work/<hall>/MyHall.blend
Everything hall-specific (floor layout, doors, ceiling, plants, signs) stays in the hall's build.py.
Units are metres. UV1 "UVMap" is in metres, UV2 "LightmapUV" is packed 0-1 without overlaps.
"""
import bpy
import math
import os
from pathlib import Path

import numpy as np
from mathutils import Vector

COMMON = Path(__file__).resolve().parent
# set by configure()
R = 6.0                   # inner radius, used by Facet and round halls
LM_PAD = 0.15             # gap between UV2 islands in metres
LM_MAX_STRIP = 3.2        # long strips are cut into islands of this length
NAME = "Hall"             # collection and file name
OUT_DIR = None            # work/<hall folder>


def configure(build_file, name, radius=6.0, pad=0.15, max_strip=3.2):
    """Hall settings the shared parts need. Call it before building anything."""
    global R, LM_PAD, LM_MAX_STRIP, NAME, OUT_DIR
    R, LM_PAD, LM_MAX_STRIP, NAME = radius, pad, max_strip, name
    folder = Path(build_file).resolve().parent
    OUT_DIR = COMMON.parent / "work" / folder.name


MARBLE_F, MARBLE_D, MARBLE_W, MARBLE_L, GOLD, PLASTER, LED, PLANTS = (
    "Mat_Marble_Floor", "Mat_Marble_Dark", "Mat_Marble_Wall", "Mat_Marble_Light", "Mat_Gold_Brass",
    "Mat_Ceiling_Plaster", "Mat_LED_Warm", "Mat_Plants")
GOLD_DARK = "Mat_Gold_Antique"
SIGN_PANEL = "Mat_Sign_Panel"
# name: (linear base colour, metallic, roughness, emission strength)
MATERIALS = {
    MARBLE_F: ((0.86, 0.81, 0.75), 0.0, 0.08, 0.0),       # floor
    MARBLE_D: ((0.11, 0.06, 0.03), 0.0, 0.08, 0.0),       # dark floor inlays
    MARBLE_W: ((0.62, 0.52, 0.43), 0.0, 0.24, 0.0),       # walls, one step darker
    MARBLE_L: ((0.87, 0.83, 0.77), 0.0, 0.20, 0.0),       # doors, columns, niches
    GOLD:     ((0.51, 0.31, 0.12), 0.95, 0.26, 0.0),
    PLASTER:  ((0.93, 0.90, 0.86), 0.0, 0.85, 0.0),
    LED:      ((1.00, 0.87, 0.70), 0.0, 0.50, 30.0),
    PLANTS:   ((0.09, 0.13, 0.05), 0.0, 0.55, 0.0),        # drawn from both sides
    GOLD_DARK: ((0.34, 0.20, 0.072), 0.95, 0.30, 0.0),   # slightly darker gold for rails, no texture
    SIGN_PANEL: ((0.069, 0.034, 0.019), 0.0, 0.70, 0.0),  # matte warm brown #4A3426 behind department names
}
# Textures per material: (albedo, normal, metallic-smoothness mask, tile size in metres)
MATERIAL_TEXTURES = {
    MARBLE_F: ("T_Marble_Floor_Albedo", None, None, 3.2),
    MARBLE_D: ("T_Marble_Dark_Albedo", None, None, 1.6),
    MARBLE_W: ("T_Marble_Wall_Albedo", None, None, 3.0),
    MARBLE_L: ("T_Marble_Light_Albedo", None, None, 3.0),
    GOLD:     ("T_Gold_Albedo", "T_Gold_Normal", "T_Gold_MetallicSmoothness", 0.8),
    PLANTS:   ("T_Plants_Albedo", None, None, 1.0),
}


# ------------------------------------------------------------------ TEXTURES
# Ready-made maps from ambientCG (CC0): Marble001, 011, 020, 021 and Metal048A.
def texture_paths():
    names = {n for t in MATERIAL_TEXTURES.values() for n in t[:3] if n}
    paths = {n: str(COMMON / "textures" / (n + ".png")) for n in names}
    missing = [n for n, p in paths.items() if not os.path.isfile(p)]
    if missing:
        raise RuntimeError("Missing textures in common/textures: %s" % missing)
    return paths


# ------------------------------------------------------------------ HELPERS
def direction(deg):
    a = math.radians(deg)
    return Vector((-math.sin(a), -math.cos(a), 0.0))


def polar(deg, r, z=0.0):
    p = direction(deg) * r
    p.z = z
    return p


def cumulative(lengths):
    out = [0.0]
    for v in lengths:
        out.append(out[-1] + v)
    return out


class Facet:
    """Flat wall between two angles. Local axes: x = right, z = up, d = into the room."""

    def __init__(self, a0, a1):
        p0, p1 = polar(a0, R), polar(a1, R)
        self.o, self.w = (p0 + p1) / 2, (p1 - p0).length
        self.x = (p1 - p0).normalized()
        self.n = Vector((self.x.y, -self.x.x, 0.0))
        self.u0 = math.radians((a0 + a1) / 2) * R      # keeps marble UVs continuous

    def p(self, x, z, d=0.0):
        return self.o + self.x * x + self.n * d + Vector((0, 0, z))


class Builder:
    """Collects faces with UV1 and UV2 islands, then writes one Blender object."""

    def __init__(self, name, origin=(0, 0, 0), pad=None):
        self.name, self.origin = name, Vector(origin)
        self.pad = LM_PAD if pad is None else pad          # gap between UV2 islands
        self.verts, self.faces, self.mats, self.uv1, self.charts = [], [], [], [], {}
        self.weld, self.group = {}, 0

    def smooth_group(self):
        self.group += 1           # no welding / smoothing across groups

    def vert(self, p):
        key = (self.group, round(p[0], 5), round(p[1], 5), round(p[2], 5))
        if key not in self.weld:
            self.weld[key] = len(self.verts)
            self.verts.append(Vector(p) - self.origin)
        return self.weld[key]

    def face(self, pts, uvs, mat, chart, uv1_off=(0.0, 0.0), uv1=None):
        idx, uv, tex = [], [], []
        for p, t, x in zip(pts, uvs, uv1 or uvs):
            i = self.vert(p)
            if i not in idx:
                idx.append(i)
                uv.append(t)
                tex.append(x)
        if len(idx) < 3:
            return
        self.charts.setdefault(chart, []).append((len(self.faces), uv))
        self.faces.append(idx)
        self.mats.append(mat)
        self.uv1.append([(t[0] + uv1_off[0], t[1] + uv1_off[1]) for t in tex])

    def poly(self, pts, uvs, mat, chart, toward, uv1=None):
        """Face turned to look towards the given direction."""
        n = Vector((0, 0, 0))
        for p, q in zip(pts, pts[1:] + pts[:1]):
            n += (p - pts[0]).cross(q - pts[0])
        if n.dot(toward) < 0:
            pts, uvs, uv1 = pts[::-1], uvs[::-1], uv1[::-1] if uv1 else None
        self.face(pts, uvs, mat, chart, uv1=uv1)

    def new_chart(self):
        self.count = getattr(self, "count", 0) + 1
        return "c%d" % self.count

    def grid(self, P, mat, flip=False, uv=None, chart=None, off=(0.0, 0.0)):
        """Quad grid P[row][col]. Unrolled by arc length unless uv[row][col] is given."""
        rows, cols = len(P), len(P[0])
        breaks = [0, cols - 1]
        if uv is None:
            us = cumulative([sum((P[r][c + 1] - P[r][c]).length for r in range(rows)) / rows
                             for c in range(cols - 1)])
            vs = cumulative([sum((P[r + 1][c] - P[r][c]).length for c in range(cols)) / cols
                             for r in range(rows - 1)])
            uv = [[(us[c], vs[r]) for c in range(cols)] for r in range(rows)]
            parts = min(cols - 1, max(1, math.ceil(us[-1] / LM_MAX_STRIP - 1e-6)))
            breaks = [round(i * (cols - 1) / parts) for i in range(parts + 1)]
        for b0, b1 in zip(breaks, breaks[1:]):
            ch = chart or self.new_chart()
            for c in range(b0, b1):
                for r in range(rows - 1):
                    q = [(r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)]
                    if flip:
                        q.reverse()
                    self.face([P[i][j] for i, j in q], [uv[i][j] for i, j in q], mat, ch, off)

    def lathe(self, profile, mat, segs, a0=0.0, a1=360.0, centre=None, flip=False,
              planar=False, chart=None, planar_scale=1.0):
        """Revolve (r, z). Ceilings/floors: list points so the face looks into the room.
        Columns: bottom to top with flip=True."""
        c = Vector(centre or (0, 0, 0))
        angles = [a0 + (a1 - a0) * i / segs for i in range(segs + 1)]
        P = [[c + polar(a, r, z) for a in angles] for r, z in profile]
        uv = [[(p.x * planar_scale, p.y * planar_scale) for p in row] for row in P] if planar else None
        self.grid(P, mat, flip, uv, chart)

    def panel(self, f, cx, z0, w, h, rings, fill):
        """Nested rectangles: rings = [(inset, depth, material to next ring), ...]."""
        dist = [0.0]
        for a, b in zip(reversed(rings[:-1]), reversed(rings[1:])):
            dist.insert(0, dist[0] + math.hypot(a[0] - b[0], a[1] - b[1]))
        ins = rings[-1][0]
        cz, ch = z0 + h / 2, self.new_chart()

        def loop(hx, hz):
            return [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)]
        L = [[f.p(cx + x, cz + z, d) for x, z in loop(w / 2 - i, h / 2 - i)] for i, d, _ in rings]
        T = [loop(w / 2 - ins + e, h / 2 - ins + e) for e in dist]
        off = (f.u0 + cx, cz)
        for k in range(len(rings) - 1):
            for i in range(4):
                j = (i + 1) % 4
                self.face([L[k][i], L[k][j], L[k + 1][j], L[k + 1][i]],
                          [T[k][i], T[k][j], T[k + 1][j], T[k + 1][i]], rings[k][2], ch, off)
        self.face(L[-1], T[-1], fill, ch, off)

    def rect(self, f, x0, x1, z0, z1, mat, d=0.0):
        self.panel(f, (x0 + x1) / 2, z0, x1 - x0, z1 - z0, [(0, d, mat)], mat)

    def sweep_facet(self, f, path, profile, mat):
        """Mitred trim on a facet. path = (x, z) left foot > top > right foot,
        profile = (outward offset, depth) listed from the opening outwards."""
        self.grid([[f.p(x, z, d) for x, z in offset_path(path, o)] for o, d in profile], mat)

    def sweep_plan(self, path, profile, mat, closed=False):
        """Mitred trim along the wall footprint. profile = (inward offset, z), bottom to top."""
        self.grid([[Vector((x, y, z)) for x, y in offset_path(path, -o, closed)]
                   for o, z in profile], mat)

    def pack_uv2(self):
        """Shelf-pack all islands into the 0-1 square at one uniform scale."""
        items = []
        for faces in self.charts.values():
            us = [t[0] for _, uv in faces for t in uv]
            vs = [t[1] for _, uv in faces for t in uv]
            u0, v0, w, h = min(us), min(vs), max(us) - min(us), max(vs) - min(vs)
            items.append((max(w, h) + self.pad, min(w, h) + self.pad, h > w, u0, v0, faces))
        items.sort(key=lambda i: (-i[1], -i[0]))
        area, best = sum(i[0] * i[1] for i in items), None
        base = max(max(i[0] for i in items), math.sqrt(area))
        for step in range(60):
            width, shelves, placed, top = base * (1 + step * 0.02), [], [], 0.0
            for w, h, *_ in items:
                shelf = next((s for s in shelves if s[1] + w <= width + 1e-9), None)
                if shelf is None:
                    shelf = [top, 0.0]
                    shelves.append(shelf)
                    top += h
                placed.append((shelf[1], shelf[0]))
                shelf[1] += w
            side = max(width, top)
            if best is None or side < best[0]:
                best = (side, placed)
        side, placed = best
        out, m = [None] * len(self.faces), self.pad / 2
        for (w, h, turned, u0, v0, faces), (x, y) in zip(items, placed):
            for fi, uv in faces:
                out[fi] = [((x + m + (v - v0 if turned else u - u0)) / side,
                            (y + m + (u - u0 if turned else v - v0)) / side) for u, v in uv]
        return out

    def build(self, collection):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        slots = sorted(set(self.mats), key=list(MATERIALS).index)
        for s in slots:
            me.materials.append(bpy.data.materials[s])
        uv2 = self.pack_uv2()
        l1, l2 = me.uv_layers.new(name="UVMap"), me.uv_layers.new(name="LightmapUV")
        for poly in me.polygons:
            poly.use_smooth = True
            poly.material_index = slots.index(self.mats[poly.index])
            for k, li in enumerate(poly.loop_indices):
                l1.data[li].uv = self.uv1[poly.index][k]
                l2.data[li].uv = uv2[poly.index][k]
        me.uv_layers.active = l1
        l1.active_render = True
        # Bevels stay soft (45 deg), real corners stay sharp.
        if hasattr(me, "set_sharp_from_angle"):
            me.set_sharp_from_angle(angle=math.radians(50))
        else:
            me.use_auto_smooth, me.auto_smooth_angle = True, math.radians(50)
        ob = bpy.data.objects.new(self.name, me)
        ob.location = self.origin
        collection.objects.link(ob)
        mod = ob.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
        mod.keep_sharp = True
        return ob


def offset_path(path, o, closed=False):
    """Offset a 2D polyline to its left by o, with mitred corners."""
    pts = [Vector(p[:2]) for p in path]
    n, out = len(pts), []
    for i, p in enumerate(pts):
        if closed:                                   # last point repeats the first
            a, b = pts[(i - 1) % (n - 1)], pts[(i + 1) % (n - 1)]
        else:
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        t1 = (p - a) if (p - a).length > 1e-7 else (b - p)
        t2 = (b - p) if (b - p).length > 1e-7 else (p - a)
        t1, t2 = t1.normalized(), t2.normalized()
        n1, n2 = Vector((-t1.y, t1.x)), Vector((-t2.y, t2.x))
        m = (n1 + n2) / (1 + n1.dot(n2))
        out.append(tuple(p + m * o))
    return out


def slab_uv(p, turn, shift):
    """Each stone slab shows its own part of the marble, turned its own way."""
    a = math.radians(turn)
    return (p[0] * math.cos(a) - p[1] * math.sin(a) + shift[0], p[0] * math.sin(a) + p[1] * math.cos(a) + shift[1])


UP, DOWN = Vector((0, 0, 1)), Vector((0, 0, -1))


PETAL = ((0, .42), (.55, 1.0), (.88, .72), (1, .0))                       # round tip
LONG = ((0, .40), (.30, .82), (.62, 1.0), (.86, .74), (.965, .36), (1, .0))   # longer, soft tip
# Same outlines with fewer rows, for the light=True ornaments
PETAL_LIGHT = ((0, .42), (.66, 1.0), (1, .0))                             # pointed: small corner leaves only
PETAL_BLUNT = ((0, .42), (.58, 1.0), (.94, .60))                          # keeps the round look of a flower
LONG_LIGHT = ((0, .45), (.50, 1.0), (.88, .66), (1, .0))
PETAL_FAR = ((0, .42), (.60, 1.0), (1, .0))                               # fewer rows: ornaments seen from several metres away
LEAF_FAR = ((0, .45), (.52, 1.0), (1, .0))
PETAL_INNER_FAR = ((0, .40), (.93, .97))                                  # one row: only for the small flower inside a bigger one
ACANTHUS_FAR = ((0, .50), (.30, 1.0), (.47, .68), (.70, .94), (1, .0))    # one leaf with the lobed outline of three
LONG_SOFT = ((0, .40), (.32, .84), (.64, 1.0), (.92, .62), (1, .0))       # one row less than LONG, same round tip


def leaf(b, o, u, v, n, length, width, h, mat, curl=0.0, shape=LONG, lift=0.0):
    """Low relief leaf / petal: o = root, u = along, v = across, n = towards the viewer."""
    ch, rows = b.new_chart(), []
    for t, k in shape:
        w = width / 2 * k
        c = o + u * (length * t) + n * (lift + curl * t * t)
        top = h * (0.45 + 0.55 * math.sin(math.pi * min(1.0, 0.1 + t))) if k else 0.0
        rows.append(([c - v * w, c + n * top, c + v * w], [(length * t, -w), (length * t, 0), (length * t, w)]))
    for (p0, t0), (p1, t1) in zip(rows, rows[1:]):
        for k in (0, 1):
            b.poly([p0[k], p1[k], p1[k + 1], p0[k + 1]], [t0[k], t1[k], t1[k + 1], t0[k + 1]], mat, ch, n)


def flower(b, o, u, v, n, r, petals, h, mat, boss=0.24, turn=0.0, light=False, shape=None):
    for i in range(petals):
        a = turn + 2 * math.pi * i / petals
        d, e = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
        leaf(b, o + d * (r * 0.10), d, e, n, r * 0.90, 1.75 * r * math.sin(math.pi / petals), h, mat,
             shape=shape or (PETAL_BLUNT if light else PETAL))
    if shape and not boss:
        return
    k, ch = 6 if light else 8, b.new_chart()
    ring = [o + (u * math.cos(2 * math.pi * i / k) + v * math.sin(2 * math.pi * i / k)) * (r * boss) + n * h * .5
            for i in range(k)]
    tip, flat = o + n * h * 1.8, [(math.cos(2 * math.pi * i / k) * r * boss, math.sin(2 * math.pi * i / k) * r * boss)
                                  for i in range(k)]
    for i in range(k):
        j = (i + 1) % k
        b.poly([ring[i], ring[j], tip], [flat[i], flat[j], (0, 0)], mat, ch, n)


def ribbon(b, pts, n, width, h, mat, flat=False):
    """Raised strip along a curve that lies in the plane facing n; tapers at both ends."""
    ch, m, rows, run = b.new_chart(), len(pts), [], 0.0
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]).normalized()
        side = n.cross(d)
        w = width / 2 * (0.25 + 0.75 * math.sin(math.pi * (0.08 + 0.84 * i / (m - 1))))
        run += (p - pts[i - 1]).length if i else 0.0
        if flat:                                     # no ridge along the middle: half the triangles
            rows.append(([p - side * w + n * h * .5, p + side * w + n * h * .5], [(run, -w), (run, w)]))
        else:
            rows.append(([p - side * w, p + n * h, p + side * w], [(run, -w), (run, 0), (run, w)]))
    for (p0, t0), (p1, t1) in zip(rows, rows[1:]):
        for k in range(len(p0) - 1):
            b.poly([p0[k], p1[k], p1[k + 1], p0[k + 1]], [t0[k], t1[k], t1[k + 1], t0[k + 1]], mat, ch, n)


def spiral(centre, u, v, r0, r1, a0, a1, steps):
    out = []
    for i in range(steps + 1):
        t = i / steps
        a, r = math.radians(a0 + (a1 - a0) * t), r0 + (r1 - r0) * t
        out.append(centre + u * (r * math.cos(a)) + v * (r * math.sin(a)))
    return out


def atlas(x0, y0, x1, y1):
    """Pixel box in the 1024 atlas, y down, as (u, v) corner functions."""
    return lambda s, t: ((x0 + (x1 - x0) * s) / 1024, 1 - (y1 + (y0 - y1) * t) / 1024)


def tube(b, pts, radii, sides, region, mat, v_scale=1.0):
    """Closed-around tube along a path."""
    ch, rows, run, ref = b.new_chart(), [], 0.0, Vector((0.31, 0.95, 0.05))
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        x = d.cross(ref).normalized()
        y = d.cross(x)
        run += (p - pts[i - 1]).length if i else 0.0
        rows.append(([p + (x * math.cos(2 * math.pi * k / sides) + y * math.sin(2 * math.pi * k / sides)) * radii[i]
                      for k in range(sides + 1)], run, p))
    big = max(radii) * 2 * math.pi
    for (r0, s0, c0), (r1, s1, c1) in zip(rows, rows[1:]):
        for k in range(sides):
            q = [r0[k], r0[k + 1], r1[k + 1], r1[k]]
            t = [(k / sides, s0 * v_scale), ((k + 1) / sides, s0 * v_scale), ((k + 1) / sides, s1 * v_scale),
                 (k / sides, s1 * v_scale)]
            b.poly(q, [(k / sides * big, s0), ((k + 1) / sides * big, s0), ((k + 1) / sides * big, s1),
                       (k / sides * big, s1)], mat, ch, sum(q, Vector()) / 4 - (c0 + c1) / 2,
                   uv1=[region(a, min(v, 1.0)) for a, v in t])


def fillet(pts, radius, steps=10):
    """Polyline with every inner corner rounded; radius = distance cut back along each leg."""
    out = [pts[0]]
    for a, p, c in zip(pts, pts[1:], pts[2:]):
        start = p + (a - p).normalized() * radius
        end = p + (c - p).normalized() * radius
        for i in range(steps + 1):
            t = i / steps
            out.append((1 - t) ** 2 * start + 2 * (1 - t) * t * p + t * t * end)
    out.append(pts[-1])
    return out


def rail_tube(b, pts, radius, sides, mat):
    """Round handrail along a path; the frame is carried along so bends never twist or pinch."""
    b.smooth_group()
    ch, rows, run, x = b.new_chart(), [], 0.0, None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if x is None:
            x = d.orthogonal().normalized()
        x = (x - d * x.dot(d)).normalized()
        y = d.cross(x)
        run += (p - pts[i - 1]).length if i else 0.0
        rows.append(([p + (x * math.cos(2 * math.pi * k / sides) + y * math.sin(2 * math.pi * k / sides)) * radius
                      for k in range(sides + 1)], run, p))
    big = radius * 2 * math.pi
    for (r0, s0, c0), (r1, s1, c1) in zip(rows, rows[1:]):
        for k in range(sides):
            q = [r0[k], r0[k + 1], r1[k + 1], r1[k]]
            uv = [(k / sides * big, s0), ((k + 1) / sides * big, s0), ((k + 1) / sides * big, s1),
                  (k / sides * big, s1)]
            b.poly(q, uv, mat, ch, sum(q, Vector()) / 4 - (c0 + c1) / 2)


def small_leaf(b, o, u, n, length, width, variant):
    """Two triangles folded along the middle."""
    v = n.cross(u).normalized()
    n = u.cross(v)
    mid = o + u * (length * .46)
    tip, l, r = o + u * length, mid - v * (width / 2) + n * (width * .16), mid + v * (width / 2) + n * (width * .16)
    reg, ch, q = atlas(variant * 128 + 6, 8, variant * 128 + 122, 504), b.new_chart(), .055
    b.poly([o, r, tip], [(0, 0), (q, 0), (q, q)], PLANTS, ch, n, uv1=[reg(.5, 0), reg(1, .46), reg(.5, 1)])
    b.poly([o, tip, l], [(0, 0), (q, q), (0, q)], PLANTS, ch, n, uv1=[reg(.5, 0), reg(.5, 1), reg(0, .46)])


# ------------------------------------------------------------------ SCENE / EXPORT
def make_materials():
    tex = texture_paths()
    for name, (rgb, metal, rough, emit) in MATERIALS.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        m.diffuse_color, m.metallic, m.roughness = (*rgb, 1), metal, rough
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        p = nt.nodes.new('ShaderNodeBsdfPrincipled')
        out.location, p.location = (400, 0), (100, 0)
        nt.links.new(p.outputs[0], out.inputs["Surface"])
        p.inputs["Base Color"].default_value = (*rgb, 1)
        p.inputs["Metallic"].default_value = metal
        p.inputs["Roughness"].default_value = rough
        if emit:
            key = "Emission Color" if "Emission Color" in p.inputs else "Emission"
            p.inputs[key].default_value = (*rgb, 1)
            p.inputs["Emission Strength"].default_value = emit
        if name not in MATERIAL_TEXTURES:
            continue
        albedo, normal, mask, tile = MATERIAL_TEXTURES[name]
        uv = nt.nodes.new('ShaderNodeUVMap')
        uv.uv_map, uv.location = "UVMap", (-900, 0)
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.location = (-700, 0)
        mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1)
        nt.links.new(uv.outputs[0], mp.inputs[0])

        def image(key, noncolor, y):
            img = bpy.data.images.load(tex[key], check_existing=True)
            img.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image, t.location = img, (-400, y)
            nt.links.new(mp.outputs[0], t.inputs[0])
            return t
        nt.links.new(image(albedo, False, 300).outputs["Color"], p.inputs["Base Color"])
        if mask:
            inv = nt.nodes.new('ShaderNodeMath')
            inv.operation, inv.location = 'SUBTRACT', (-120, -50)
            inv.inputs[0].default_value = 1.0
            nt.links.new(image(mask, True, 0).outputs["Alpha"], inv.inputs[1])
            nt.links.new(inv.outputs[0], p.inputs["Roughness"])
        if normal:
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nm.uv_map, nm.location = "UVMap", (-120, -300)
            nm.inputs["Strength"].default_value = 0.6
            nt.links.new(image(normal, True, -300).outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs[0], p.inputs["Normal"])


def fresh_collection():
    """Rebuild only our own collection; anything else in an open file is left alone."""
    old = bpy.data.collections.get(NAME)
    if old:
        for ob in list(old.objects):
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data and data.users == 0:
                bpy.data.meshes.remove(data)
        bpy.data.collections.remove(old)
    if bpy.app.background and not bpy.data.filepath:       # default cube, camera, light
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0
    col = bpy.data.collections.new(NAME)
    bpy.context.scene.collection.children.link(col)
    return col


def finish(col):
    """Report, check the light UVs and save the hall for the next stages."""
    total = 0
    for ob in sorted((o for o in col.objects if o.type == 'MESH'), key=lambda o: o.name):
        ob.data.calc_loop_triangles()
        n = len(ob.data.loop_triangles)
        total += n
        print("    %-26s %6d" % (ob.name, n))
        uv = np.empty(len(ob.data.loops) * 2, 'f')
        ob.data.uv_layers["LightmapUV"].data.foreach_get('uv', uv)
        if uv.min() < -1e-5 or uv.max() > 1 + 1e-5:
            raise RuntimeError("LightmapUV outside 0-1 on " + ob.name)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    blend = OUT_DIR / (NAME + ".blend")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    print("[%s] %d triangles, %d objects -> %s" % (NAME, total, len(col.objects), blend))
    return total


# ------------------------------------------------------------------ COMMON HALL PARTS
# Reusable blocks: planes, quads, boxes, column parts, wall-panel corners,
# portal boxes, coffers, rosettes and light discs.

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def V(x, y, z):
    return Vector((x, y, z))


class Plane:
    """Wall / ceiling frame for Builder.panel: x along, z up the plane, d towards the room."""

    def __init__(self, o, x, z):
        self.o, self.x, self.z = Vector(o), Vector(x), Vector(z)
        self.n = self.x.cross(self.z)
        self.u0 = self.o.dot(self.x)

    def p(self, x, z, d=0.0):
        return self.o + self.x * x + self.z * z + self.n * d


def quad(b, pts, mat, toward, chart=None, uv1=None):
    """One flat quad with UVs in metres. uv1 = its place in the stone, when the veins must run on into the next quad."""
    e1 = (pts[1] - pts[0])
    u = e1.normalized()
    n = e1.cross(pts[-1] - pts[0]).normalized()
    if n.length < 0.5:                  # first and last corner coincide (tapered end): use another corner
        n = e1.cross(pts[2] - pts[0]).normalized()
    v = n.cross(u)
    uv = [((p - pts[0]).dot(u), (p - pts[0]).dot(v)) for p in pts]
    b.poly(list(pts), uv, mat, chart or b.new_chart(), toward, uv1)


def box(b, x0, x1, y0, y1, z0, z1, mat, skip=("-z",)):
    b.smooth_group()
    sides = {
        "-x": ([V(x0, y1, z0), V(x0, y0, z0), V(x0, y0, z1), V(x0, y1, z1)], -X),
        "+x": ([V(x1, y0, z0), V(x1, y1, z0), V(x1, y1, z1), V(x1, y0, z1)], X),
        "-y": ([V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, z1), V(x0, y0, z1)], -Y),
        "+y": ([V(x1, y1, z0), V(x0, y1, z0), V(x0, y1, z1), V(x1, y1, z1)], Y),
        "-z": ([V(x0, y0, z0), V(x0, y1, z0), V(x1, y1, z0), V(x1, y0, z0)], -Z),
        "+z": ([V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)], Z),
    }
    for k, (pts, n) in sides.items():
        if k not in skip:
            quad(b, pts, mat, n)


def cuts(a, c, step, extra=()):
    n = max(1, int(round((c - a) / step)))
    s = {round(a + (c - a) * i / n, 4) for i in range(n + 1)}
    s |= {round(e, 4) for e in extra if a <= e <= c}
    return sorted(s)


PANEL_RINGS = [(0, 0, GOLD), (0.012, 0.022, GOLD), (0.048, 0.022, GOLD), (0.062, -0.012, MARBLE_W),
               (0.13, -0.012, GOLD), (0.142, -0.004, GOLD), (0.156, -0.02, MARBLE_W), (0.19, -0.03, MARBLE_L)]


def corner_ornament(b, f, cx, cz, sx, sz, light=False):
    """Three small gilded petals in the corner of a panel field."""
    o = f.p(cx, cz, -0.028)
    u, v = f.x * sx, f.z * sz
    for d, length in (((u + v).normalized(), .20), (u, .15), (v, .15)):
        e = f.n.cross(d)
        leaf(b, o, d, e, f.n, length, .07, .018, GOLD, shape=PETAL_LIGHT if light else PETAL)


def square_slab(b, half, z0, z1, mat, bevel=0.015, bottom=False):
    b.smooth_group()
    rings = [(half, z0), (half, z1 - bevel), (half - bevel, z1)]
    for (h0, a), (h1, c) in zip(rings, rings[1:]):
        k0 = [V(-h0, -h0, a), V(h0, -h0, a), V(h0, h0, a), V(-h0, h0, a)]
        k1 = [V(-h1, -h1, c), V(h1, -h1, c), V(h1, h1, c), V(-h1, h1, c)]
        for i in range(4):
            j = (i + 1) % 4
            quad(b, [k0[i] + b.origin, k0[j] + b.origin, k1[j] + b.origin, k1[i] + b.origin], mat,
                 (k0[i] + k0[j]) / 2 - V(0, 0, a) + Z * (0.01 if h0 != h1 else 0))
    h = half - bevel
    quad(b, [V(-h, -h, z1), V(h, -h, z1), V(h, h, z1), V(-h, h, z1)], mat, Z)
    if bottom:                                       # seen from below (capital abacus)
        b.smooth_group()
        quad(b, [V(-half, -half, z0), V(half, -half, z0), V(half, half, z0), V(-half, half, z0)], mat, -Z)


def shaft(b, z0, z1, r0, r1, flutes, a0, a1, light=False):
    phase = (0.0, 0.14, 0.32, 0.50, 0.68, 0.86)
    shape = [0 if p == 0 else math.sqrt(max(0.0, 1 - ((p - 0.5) / 0.40) ** 2)) for p in phase]
    if light:                                        # four strips per flute, a touch deeper so the ribs read the same
        phase, shape = (0.0, 0.17, 0.50, 0.83), (0.0, 0.72, 1.10, 0.72)
    colsA = [(a0 + (a1 - a0) * (i + p) / flutes, s) for i in range(flutes) for p, s in zip(phase, shape)]
    colsA.append((a1, 0))
    h = z1 - z0
    rows = [(z0, 0.0), (z0 + 0.10, 0.0), (z0 + 0.20, 1.0), (z0 + h * 0.5, 1.0), (z1 - 0.20, 1.0),
            (z1 - 0.10, 0.0), (z1, 0.0)]
    if light:
        rows = [(z0, 0.0), (z0 + 0.17, 1.0), (z1 - 0.17, 1.0), (z1, 0.0)]
    grid = []
    for z, s in rows:
        r = r0 + (r1 - r0) * ((z - z0) / h) ** 1.6
        grid.append([polar(t, r - r * 0.075 * s * k, z) for t, k in colsA])
    b.smooth_group()
    b.grid(grid, MARBLE_L, flip=True)


def base_rings(b, r, z, segs, a0, a1, scale=1.0, light=False):
    s = scale
    b.smooth_group()
    neck = [] if light else [(r + .05 * s, z + .14 * s)]
    b.lathe([(r + .13 * s, z), (r + .13 * s, z + .05 * s), (r + .10 * s, z + .085 * s),
             (r + .055 * s, z + .10 * s), *neck, (r + .085 * s, z + .17 * s),
             (r + .085 * s, z + .20 * s), (r + .045 * s, z + .235 * s), (r - .005, z + .26 * s)],
            GOLD, segs, a0, a1, flip=True)


def capital(b, r, z, h, segs, a0, a1, leaves, full, light=False):
    """Corinthian capital: bell, necking, two rows of acanthus, corner volutes."""
    b.smooth_group()
    bell = [(r - .004, z), (r + .035, z + .01), (r + .035, z + .05), (r + .004, z + .06),
            (r + .006, z + h * .45), (r + .05, z + h * .72), (r + .14, z + h * .90), (r + .16, z + h)]
    if light:
        bell = bell[:5] + [(r + .07, z + h * .76), bell[7]]
    b.lathe(bell, GOLD, segs, a0, a1, flip=True)
    n = leaves
    for row, (dz, length, width, curl, off) in enumerate(((0.06, h * .46, .66, .10, 0.0),
                                                          (0.06, h * .70, .50, .14, 0.5))):
        for i in range(n):
            t = a0 + (a1 - a0) * (i + 0.25 + off) / n
            d = direction(t)
            leaf(b, d * (r + .008 + row * .002) + Z * (z + dz), UP, UP.cross(d), d, length,
                 width * 2 * math.pi * r / (n * 360 / (a1 - a0)), .022, GOLD,
                 curl=curl * (r / .45), lift=row * -.004, shape=LONG_LIGHT if light else LONG)
    if full:
        for q in (45, 135, 225, 315):
            d = direction(q)
            side = UP.cross(d)
            for s in (-1, 1):
                c = d * (r + .19) + side * (s * .055) + Z * (z + h * .80)
                pts = spiral(c, side * s, UP, .095, .02, 210, -190, 11)
                pts = [d * (r + .02) + side * (s * .10) + Z * (z + h * .50)] + pts
                ribbon(b, pts, d, .045, .028, GOLD, flat=light)


def box_on(b, f, x0, x1, z0, z1, d0, d1, mat):
    """Box standing on a wall plane (no back face)."""
    b.smooth_group()
    k = lambda x, z, d: f.p(x, z, d)
    quad(b, [k(x0, z0, d1), k(x1, z0, d1), k(x1, z1, d1), k(x0, z1, d1)], mat, f.n)
    quad(b, [k(x0, z0, d0), k(x0, z0, d1), k(x0, z1, d1), k(x0, z1, d0)], mat, -f.x)
    quad(b, [k(x1, z0, d0), k(x1, z0, d1), k(x1, z1, d1), k(x1, z1, d0)], mat, f.x)
    quad(b, [k(x0, z1, d0), k(x1, z1, d0), k(x1, z1, d1), k(x0, z1, d1)], mat, Z)
    quad(b, [k(x0, z0, d0), k(x1, z0, d0), k(x1, z0, d1), k(x0, z0, d1)], mat, -Z)


def recess(x0, x1, y0, y1):
    return dict(x0=x0, x1=x1, y0=y0, y1=y1)


COFFER = [(0, 0, GOLD), (0.035, -0.012, GOLD), (0.06, 0.0, PLASTER), (0.10, -0.10, GOLD),
          (0.13, -0.11, PLASTER), (0.22, -0.11, PLASTER), (0.24, -0.20, GOLD), (0.27, -0.21, PLASTER)]
COFFER_LIGHT = [(0, 0, GOLD)] + COFFER[2:]           # without the 12 mm bead on the outer gold line
# central bays: a hidden shelf holds the warm cove strip
COVE = [(0, 0, GOLD), (0.04, -0.015, GOLD), (0.07, 0.0, PLASTER), (0.12, -0.16, GOLD), (0.15, -0.17, PLASTER),
        (0.36, -0.17, GOLD), (0.37, -0.23, PLASTER), (0.17, -0.23, PLASTER), (0.17, -0.42, PLASTER),
        (0.34, -0.45, GOLD), (0.39, -0.47, PLASTER), (0.56, -0.47, GOLD), (0.59, -0.55, PLASTER)]


def disc_light(b, x, y, z, tag, light=False):
    c = V(x, y, z)
    b.smooth_group()
    if light:                                        # eight sides, one flat lens
        k = 8
        b.lathe([(.117, 0), (.075, -.014)], GOLD, k, centre=c)
        ring = [c + polar(360 * i / k, .075, -.014) for i in range(k)]
        b.smooth_group()
        return b.poly(ring, [(p.x, p.y) for p in ring], LED, tag, -Z)
    b.lathe([(.115, 0), (.105, -.016), (.082, -.018), (.075, -.010)], GOLD, 10, centre=c)
    b.smooth_group()
    b.lathe([(.075, -.010), (0, -.010)], LED, 10, centre=c, planar=True, chart=tag)


def rosette(b, x, y, z, r, light=False):
    c = V(x, y, z)
    b.smooth_group()
    ring = [(r + .16, 0), (r + .13, -.05), (r + .09, -.06), (r + .05, -.02), (r, -.015), (r - .03, -.04), (r - .07, 0)]
    b.lathe(ring, GOLD, 40 if light else 56, centre=c)
    b.smooth_group()
    flower(b, c + V(0, 0, -.004), X, -Y, -Z, r - .10, 16, .035, GOLD, boss=.0)
    flower(b, c + V(0, 0, -.030), X, -Y, -Z, r * .52, 12, .035, PLASTER, boss=.0, turn=math.pi / 12)
    flower(b, c + V(0, 0, -.060), X, -Y, -Z, r * .26, 8, .030, GOLD, boss=.30)


# ------------------------------------------------------------------ FLOORS, WALLS AND MOULDINGS
def slab(b, pts, mat, turn, shift, chart="floor"):
    """Floor polygon; fans from the middle when it has extra edge points."""
    def put(tri):
        b.face(tri, [(p.x, p.y) for p in tri], mat, chart, uv1=[slab_uv(p, turn, shift) for p in tri])
    if len(pts) <= 4:
        return put(pts)
    c = sum(pts, Vector()) / len(pts)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        put([c, p, q])


def floor_field(b, rng, xs, ys, z, side_cuts=None, joint=0.006):
    """Large stone slabs with thin joints. side_cuts = {x: [y...]} extra points on an edge."""
    h = joint / 2
    for i, (x0, x1) in enumerate(zip(xs, xs[1:])):
        for y0, y1 in zip(ys, ys[1:]):
            turn = float(rng.integers(0, 4)) * 90 + float(rng.uniform(-6, 6))
            shift = tuple(rng.uniform(0, 6, 2))
            # inner slab inside a joint frame (frame shares all vertices, so no cracks)
            o = [V(x0, y0, z), V(x1, y0, z), V(x1, y1, z), V(x0, y1, z)]
            n = [V(x0 + h, y0 + h, z), V(x1 - h, y0 + h, z), V(x1 - h, y1 - h, z), V(x0 + h, y1 - h, z)]
            slab(b, n, MARBLE_F, turn, shift)
            for k in range(4):
                j = (k + 1) % 4
                edge = [o[k], o[j]]
                if side_cuts and k in (1, 3) and o[k].x in side_cuts:
                    lo, hi = sorted((o[k].y, o[j].y))
                    mid = sorted([y for y in side_cuts[o[k].x] if lo + 1e-4 < y < hi - 1e-4], reverse=k == 3)
                    edge = [o[k]] + [V(o[k].x, y, z) for y in mid] + [o[j]]
                slab(b, edge + [n[j], n[k]], MARBLE_W, 0, (0, 0))


def wall_with_panels(b, orn, f, u0, u1, z0, z1, panels, light=False):
    """Flat wall u0..u1 with recessed framed panels [(a, c, bottom, top)], one shared grid."""
    us = sorted({u0, u1} | {v for p in panels for v in p[:2]})
    zs = sorted({z0, z1} | {v for p in panels for v in p[2:]})
    for a, c in zip(us, us[1:]):
        for lo, hi in zip(zs, zs[1:]):
            if any(a >= p[0] - 1e-6 and c <= p[1] + 1e-6 and lo >= p[2] - 1e-6 and hi <= p[3] + 1e-6
                   for p in panels):
                continue
            b.rect(f, a, c, lo, hi, MARBLE_W)
    for a, c, lo, hi in panels:
        b.panel(f, (a + c) / 2, lo, c - a, hi - lo, PANEL_RINGS, MARBLE_L)
        ins = 0.215
        for x, sx in ((a + ins, 1), (c - ins, -1)):
            for z, sz in ((lo + ins, 1), (hi - ins, -1)):
                corner_ornament(orn, f, x, z, sx, sz, light)


def loop_points(path, step=3.0):
    out = [path[0]]
    for p, q in zip(path, path[1:]):
        n = max(1, int(math.ceil(math.hypot(q[0] - p[0], q[1] - p[1]) / step)))
        out += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(1, n + 1)]
    return out


def sweep(b, path, profile, mat, closed=False, step=3.0):
    """Moulding along the walls; path runs clockwise, profile = (inward offset, z) bottom to top."""
    b.smooth_group()
    pts = loop_points(path, step)
    b.sweep_plan(pts, profile, mat, closed)


def dentils(b, path, z0, z1, depth, w=0.095, pitch=0.235, inset=0.0):
    for p, q in zip(path, path[1:]):
        p, q = V(p[0], p[1], 0), V(q[0], q[1], 0)
        d = (q - p).normalized()
        n = V(d.y, -d.x, 0)                       # into the room for a clockwise path
        length = (q - p).length - 0.5
        k = int(length / pitch)
        for i in range(k + 1):
            c = p + d * (0.25 + (length - k * pitch) / 2 + i * pitch) + n * inset
            a0, a1 = c - d * w / 2, c + d * w / 2
            f0, f1 = a0 + n * depth, a1 + n * depth
            b.smooth_group()
            quad(b, [f0 + Z * z0, f1 + Z * z0, f1 + Z * z1, f0 + Z * z1], PLASTER, n)
            quad(b, [a0 + Z * z0, a1 + Z * z0, f1 + Z * z0, f0 + Z * z0], PLASTER, -Z)
            quad(b, [a0 + Z * z0, f0 + Z * z0, f0 + Z * z1, a0 + Z * z1], PLASTER, -d)
            quad(b, [a1 + Z * z0, f1 + Z * z0, f1 + Z * z1, a1 + Z * z1], PLASTER, d)


def instance(col, source, name, loc, rot=0.0):
    """Another copy of a finished object; shares its mesh, so it costs no extra memory."""
    ob = bpy.data.objects.new(name, source.data)
    ob.location, ob.rotation_euler = loc, (0, 0, rot)
    col.objects.link(ob)
    return ob


def bar(b, p, q, r, mat, sides=6):
    """Straight round rod between two points."""
    b.smooth_group()
    tube(b, [p, q], [r, r], sides, lambda s, t: (s * .2, t * .2), mat)
