"""Shared parts for free-standing display fixtures (stands, islands, wall units).

Same Builder, textures and gold as the halls, plus cream lacquer, clear glass, mirror, fabric and a soft light panel.
A fixture stands on z = 0, is centred on x = y = 0 and faces -Y. Units are metres.
Almost every part is a section (d, h) swept along a path; d points away from the path, to its right.
"""
from build_lib import *  # noqa: F401,F403
import build_lib as lib

CREAM, GLASS, MIRROR, FABRIC, PANEL = (
    "Mat_Cream_Lacquer", "Mat_Glass_Clear", "Mat_Mirror", "Mat_Fabric_Cream", "Mat_Light_Panel")
MATERIALS.update({
    CREAM:  ((0.880, 0.835, 0.760), 0.0, 0.22, 0.0),      # #F4EFE6, polished
    GLASS:  ((0.93, 0.97, 0.95), 0.0, 0.03, 0.0),         # transparent in Unity
    MIRROR: ((0.90, 0.90, 0.88), 1.0, 0.02, 0.0),
    FABRIC: ((0.74, 0.66, 0.55), 0.0, 0.85, 0.0),
    PANEL:  ((1.00, 0.91, 0.78), 0.0, 0.50, 1.6),         # empty header light box
})
FRONT = -Y
moulding = lib.sweep                                      # the hall version of sweep: one material, clockwise path

# Soft colours for children's halls
SKY, BLUSH, MINT, BUTTER = "Mat_Pastel_Sky", "Mat_Pastel_Blush", "Mat_Pastel_Mint", "Mat_Pastel_Butter"
PASTELS = {
    SKY:    ((0.420, 0.610, 0.720), 0.0, 0.30, 0.0),
    BLUSH:  ((0.800, 0.470, 0.420), 0.0, 0.30, 0.0),
    MINT:   ((0.460, 0.660, 0.500), 0.0, 0.30, 0.0),
    BUTTER: ((0.850, 0.640, 0.300), 0.0, 0.30, 0.0),
}

# Strong colours for sports halls
CORAL, NAVY, VOLT = "Mat_Sport_Coral", "Mat_Sport_Navy", "Mat_Sport_Volt"
SPORT = {
    CORAL: ((0.780, 0.200, 0.090), 0.0, 0.32, 0.0),
    NAVY:  ((0.035, 0.075, 0.170), 0.0, 0.32, 0.0),
    VOLT:  ((0.550, 0.680, 0.100), 0.0, 0.32, 0.0),
}


# ------------------------------------------------------------------ PATHS (x, y), counter-clockwise = outside on the right
def rrect(w, d, r=0.0, n=6, cx=0.0, cy=0.0):
    """Closed rounded rectangle; r = d / 2 gives capsule ends."""
    if r <= 0:
        p = [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]
        return p + p[:1]
    p = []
    for x, y, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            q = (cx + x * (w / 2 - r) + r * math.cos(t), cy + y * (d / 2 - r) + r * math.sin(t))
            if not p or math.dist(q, p[-1]) > 1e-5:
                p.append(q)
    if math.dist(p[0], p[-1]) < 1e-5:
        p.pop()
    return p + p[:1]


def circle(r, n=40, cx=0.0, cy=0.0):
    return arc(r, -90, 270, n, cx, cy)


def arc(r, a0, a1, n, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def line(x0, x1, y=0.0):
    return [(x0, y), (x1, y)]


class Flat:
    """Where a 2D path lives. The default is the ground; wall(y) stands upright and faces the front."""

    def __init__(self, o=(0, 0, 0), u=X, v=Y, n=Z):
        self.o, self.u, self.v, self.n = Vector(o), Vector(u), Vector(v), Vector(n)

    def p(self, x, y, h=0.0):
        return self.o + self.u * x + self.v * y + self.n * h


GROUND = Flat()


def wall(y):
    return Flat((0, y, 0), X, Z, FRONT)


# ------------------------------------------------------------------ SWEEPS
def fill(b, pts, mat, toward, chart=None):
    n = Vector(toward).normalized()
    u = (X - n * n.x) if abs(n.x) < .7 else (Y - n * n.y)
    u.normalize()
    v = n.cross(u)
    b.poly(list(pts), [(p.dot(u), p.dot(v)) for p in pts], mat, chart or b.new_chart(), n)


def cover(b, path, off, h, mat, up=1, flat=GROUND):
    """Fill a closed path, moved outwards by off, at height h."""
    fill(b, [flat.p(x, y, h) for x, y in offset_path(path, -off, True)[:-1]], mat, flat.n * up)


def sweep(b, path, sec, flat=GROUND, closed=False, loop=False, caps=None):
    """sec = [(d, h, material up to the next point)], outside on the right. loop = closed section, None = no face."""
    pts = list(sec) + ([sec[0]] if loop else [])
    ring = {d: offset_path(path, -d, closed) for d, *_ in pts}
    b.smooth_group()
    i = 0
    while i < len(pts) - 1:
        j, mat = i + 1, pts[i][2]
        while j < len(pts) - 1 and pts[j][2] == mat:
            j += 1
        if mat:
            rows = [[flat.p(x, y, h) for x, y in ring[d]] for d, h, *_ in pts[i:j + 1]]
            (d0, h0), (d1, h1) = pts[i][:2], pts[i + 1][:2]
            k = max(range(len(path) - 1), key=lambda k: math.dist(path[k], path[k + 1]))   # longest piece decides the side
            t = Vector((path[k + 1][0] - path[k][0], path[k + 1][1] - path[k][1], 0)).normalized()
            want = (flat.u * t.y - flat.v * t.x) * (h1 - h0) - flat.n * (d1 - d0)
            q = rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]
            b.grid(rows, mat, (q[2] - q[0]).cross(q[3] - q[1]).dot(want) < 0)
        i = j
    if caps:
        for k, s in ((0, -1), (-1, 1)):
            a, c = path[0 if k == 0 else -2], path[1 if k == 0 else -1]
            out = (flat.u * (c[0] - a[0]) + flat.v * (c[1] - a[1])) * s
            b.smooth_group()
            fill(b, [flat.p(*ring[d][k], h) for d, h, *_ in sec], caps, out)


def rev(sec):
    """The same section drawn the other way round: needed for frames that are listed from the opening outwards."""
    mats = [m for *_, m in sec[:-1]][::-1] + [None]
    return [(d, h, m) for (d, h, *_), m in zip(sec[::-1], mats)]


def slab_sec(d0, d1, h0, h1, mat, bevel=0.0):
    """Rectangular section; bevel softens the two outer edges."""
    if not bevel:
        return [(d0, h0, mat), (d1, h0, mat), (d1, h1, mat), (d0, h1, mat)]
    return [(d0, h0, mat), (d1 - bevel, h0, mat), (d1, h0 + bevel, mat), (d1, h1 - bevel, mat), (d1 - bevel, h1, mat),
            (d0, h1, mat)]


def shelf(b, path, depth, z, t=.028, lip=.040, guard=.004, led=None, mat=CREAM, caps=True, back=None):
    """Shelf along a path: gold front edge (guard = height above the shelf) and a light strip underneath."""
    g, f = .012, depth - .012
    sweep(b, path, [(0, z - t, mat), (f, z - t, GOLD), (f, z - lip, GOLD), (depth, z - lip, GOLD),
                    (depth, z + guard, GOLD), (f, z + guard, GOLD), (f, z, mat), (0, z, back)],
          loop=True, caps=mat if caps else None)
    if led:
        strip(b, path, led, led + .022, z - t - .002)


def strip(b, path, d0, d1, z, closed=False):
    """Light strip looking down."""
    sweep(b, path, [(d0, z, LED), (d1, z, None)], closed=closed)


def glass_shelf(b, x0, x1, y, depth, z, t=.010):
    """Clear glass with a thin gold front edge, y = back edge."""
    sweep(b, line(x0, x1, y), slab_sec(0, depth - .008, z - t, z, GLASS), loop=True, caps=GLASS)
    sweep(b, line(x0, x1, y), slab_sec(depth - .008, depth, z - t - .006, z + .003, GOLD), loop=True, caps=GOLD)


def tier(b, path, z0, z1, kick=0.0, band=.045, over=.016, led=True, top=CREAM, body=CREAM, guard=0.0):
    """One closed step: optional gold plinth, body, light under the edge, gold band, top."""
    sec = [(-.025, z0, GOLD), (-.025, z0 + kick, body), (0, z0 + kick, body)] if kick else [(0, z0, body)]
    e = z1 + guard
    sec += [(0, z1 - band, LED if led else GOLD), (over, z1 - band, GOLD), (over, e - .004, GOLD), (over - .004, e, GOLD),
            (over - .016, e, GOLD if guard else None), (over - .016, z1, None)][:None if guard else -1]
    sweep(b, path, sec, closed=True)
    cover(b, path, over - .016, z1, top)


def cube(b, x0, x1, y0, y1, z0, z1, mat, skip=()):
    box(b, x0, x1, y0, y1, z0, z1, mat, skip)


# ------------------------------------------------------------------ DOORS AND DRAWERS (flat front)
def front(y):
    return Plane((0, y, 0), X, Z)


def drawer(b, y, x0, x1, z0, z1, pull=.12, proud=.012, gap=.003, face=None):
    f = face or front(y)
    b.smooth_group()
    b.panel(f, (x0 + x1) / 2, z0 + gap, x1 - x0 - 2 * gap, z1 - z0 - 2 * gap,
            [(0, 0, CREAM), (0, proud - .003, CREAM), (.003, proud, CREAM)], CREAM)
    if pull:
        c, z = (x0 + x1) / 2, z1 - min(.05, (z1 - z0) * .3)
        box_on(b, f, c - pull / 2, c + pull / 2, z - .006, z + .006, proud, proud + .020, GOLD)


def door(b, y, x0, x1, z0, z1, knob=0, face=None):
    """Classic framed door; knob = -1 / 1 for the side of the handle."""
    f = face or front(y)
    b.smooth_group()
    b.panel(f, (x0 + x1) / 2, z0 + .003, x1 - x0 - .006, z1 - z0 - .006,
            [(0, 0, CREAM), (0, .015, CREAM), (.055, .015, GOLD), (.062, .009, CREAM), (.085, .009, CREAM),
             (.100, .014, CREAM)], CREAM)
    if knob:
        x = x1 - .028 if knob > 0 else x0 + .028
        z = z1 - (z1 - z0) * .28
        box_on(b, f, x - .006, x + .006, z - .05, z + .05, .015, .036, GOLD)


# ------------------------------------------------------------------ CLASSIC PARTS
def pilaster(b, cx, w, y, dep, z0, z1, flutes=5, cap=.22, back=None):
    """Fluted pilaster on a plane y (front face at y - dep) with a gold leaf capital."""
    x0, x1, yb = cx - w / 2, cx + w / 2, y if back is None else back
    for g, a, c in ((.030, 0, .10), (.018, .10, .125)):
        cube(b, x0 - g, x1 + g, y - dep - g, yb, z0 + a, z0 + c, CREAM if g > .02 else GOLD, ("-z", "+y"))
    s0, s1 = z0 + .125, z1 - cap
    m, k = .022, (w - .044) / flutes
    xs, ds = [x0, x0 + m], [0, 0]
    for i in range(flutes):
        a = x0 + m + i * k
        xs += [a + k * .14, a + k * .32, a + k * .68, a + k * .86, a + k]
        ds += [0, .75, .75, 0, 0]
    xs.append(x1), ds.append(0)
    b.smooth_group()
    grid = [[V(x, y - dep + .019 * d * q, z) for x, d in zip(xs, ds)]
            for z, q in ((s0, 0), (s0 + .035, 0), (s0 + .060, 1), (s1 - .060, 1), (s1 - .035, 0), (s1, 0))]
    b.grid(grid, CREAM)
    for x, n in ((x0, -X), (x1, X)):
        b.smooth_group()
        quad(b, [V(x, y - dep, s0), V(x, yb, s0), V(x, yb, s1), V(x, y - dep, s1)], CREAM, n)
    leaf_capital(b, x0, x1, y - dep, yb, s1, z1)


def leaf_capital(b, x0, x1, yf, yb, z0, z1):
    """Square Corinthian capital: bead, bell, two rows of leaves, corner scrolls and a slab."""
    h, w, c = z1 - z0, x1 - x0, (x0 + x1) / 2
    cube(b, x0 - .012, x1 + .012, yf - .012, yb, z0, z0 + .018, GOLD, ("+y",))
    path = [(x0, yb), (x0, yf), (x1, yf), (x1, yb)]
    sweep(b, path, [(-.004, z0 + .018, GOLD), (-.002, z0 + h * .55, GOLD), (.022, z0 + h * .84, None)])
    sweep(b, path, [(.022, z0 + h * .84, GOLD), (.036, z0 + h * .84, GOLD), (.036, z1, GOLD), (-.02, z1, None)])
    for row, (n, ln, dz, wd) in enumerate(((4, .50, .018, .30), (3, .74, .018, .27))):
        for i in range(n):
            x = x0 + w * (i + .5) / n
            leaf(b, V(x, yf - .001 - .003 * row, z0 + dz), Z, X, FRONT, h * ln, w * wd, .016, GOLD, curl=.028,
                 shape=LONG_SOFT)
    for s in (-1, 1):
        o = V(c + s * (w / 2 - .012), yf - .024, z0 + h * .72)
        ribbon(b, [V(c + s * w * .16, yf - .010, z0 + h * .52)] + spiral(o, X * s, Z, .030, .008, 150, -240, 9),
               FRONT, .020, .012, GOLD, flat=True)


def cornice(b, x0, x1, yf, yb, z0, z1, dentils=False):
    """Stepped crown on three sides: cream mouldings with two gold lines."""
    path, h = [(x0, yb), (x0, yf), (x1, yf), (x1, yb)], z1 - z0
    sec = [(0, z0, GOLD), (.012, z0, GOLD), (.012, z0 + h * .10, CREAM), (.020, z0 + h * .12, CREAM),
           (.020, z0 + h * .40, CREAM), (.034, z0 + h * .48, CREAM), (.060, z0 + h * .66, CREAM), (.066, z0 + h * .70, GOLD),
           (.078, z0 + h * .72, GOLD), (.078, z0 + h * .82, CREAM), (.086, z0 + h * .84, CREAM), (.086, z1, CREAM),
           (0, z1, None)]
    sweep(b, path, sec)
    fill(b, [V(x0, yf, z1), V(x1, yf, z1), V(x1, yb, z1), V(x0, yb, z1)], CREAM, Z)
    if dentils:
        n = int((x1 - x0) / .075)
        for i in range(n):
            x = x0 + (x1 - x0) * (i + .5) / n
            box_on(b, front(yf), x - .019, x + .019, z0 + h * .18, z0 + h * .38, .020, .046, GOLD)


def spot(b, x, y, z):
    """Small recessed down light."""
    disc_light(b, x, y, z, b.new_chart(), light=True)


def light_box(b, x0, x1, z0, z1, y, t=.05, both=True):
    """Empty header panel in a gold frame, y = middle."""
    path = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    f = wall(y)
    sweep(b, path, [(0, -t / 2, GOLD), (0, t / 2, GOLD), (-.016, t / 2, GOLD), (-.016, t / 2 - .008, None)], f, closed=True)
    cover(b, path, -.016, t / 2 - .008, PANEL, 1, f)
    if both:
        sweep(b, path, [(-.016, -t / 2 + .008, GOLD), (-.016, -t / 2, GOLD), (0, -t / 2, None)], f, closed=True)
        cover(b, path, -.016, -t / 2 + .008, PANEL, -1, f)


def fixture_materials():
    make_materials()
    m = bpy.data.materials[GLASS]
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    clear, mix = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    clear.inputs[0].default_value = (.95, .985, .965, 1)
    mix.inputs[0].default_value = .14                      # same look as the transparent URP material
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(p.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


# ------------------------------------------------------------------ ROOMS WITH ANY OUTLINE
# The outline runs clockwise, so the d of every section is the distance from the wall into the room.
def lengths(path):
    return cumulative([math.dist(p, q) for p, q in zip(path, path[1:])])


def piece(path, u0, u1):
    """Part of a path between two distances along it. A closed path may be passed beyond its end."""
    total = lengths(path)[-1]
    if u0 < 0:
        u0, u1 = u0 + total, u1 + total
    if u1 > total:
        path = path + path[1:]
    run, out = lengths(path), []
    for (a, c), s0, s1 in zip(zip(path, path[1:]), run, run[1:]):
        for u in (u0, u1):
            if s0 - 1e-9 <= u < s1 - 1e-9 or (u == u1 and abs(u - s1) < 1e-9 and u1 >= run[-1] - 1e-9):
                t = (u - s0) / (s1 - s0)
                out.append((u, (a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t)))
    out += [(s, p) for s, p in zip(run, path) if u0 + 2e-3 < s < u1 - 2e-3]
    clean = []
    for u, p in sorted(out):
        if not clean or math.dist(p, clean[-1]) > 1e-6:
            clean.append(p)
    return clean


def nearest(path, x, y):
    """Distance along the path of its point closest to (x, y)."""
    best, run = (1e9, 0), lengths(path)
    for (a, c), s0 in zip(zip(path, path[1:]), run):
        e = (c[0] - a[0], c[1] - a[1])
        t = max(0, min(1, ((x - a[0]) * e[0] + (y - a[1]) * e[1]) / (e[0] ** 2 + e[1] ** 2)))
        q = (a[0] + e[0] * t, a[1] + e[1] * t)
        best = min(best, (math.dist(q, (x, y)), s0 + math.hypot(*e) * t))
    return best[1]


def post(b, path, u, w, d0, d1, z0, z1, mat, ends=None):
    """Upright or board: w wide around u, from d0 to d1 off the wall."""
    p = piece(path, u - w / 2, u + w / 2)
    sweep(b, [p[0], p[-1]], slab_sec(d0, d1, z0, z1, mat), loop=True, caps=ends or mat)


def frame_at(path, u, d=0.0, z=0.0):
    """Upright plane that touches the path at u: x along the path, y up, h into the room."""
    p = piece(path, u - .01, u + .01)
    t = Vector((p[-1][0] - p[0][0], p[-1][1] - p[0][1], 0)).normalized()
    n = Vector((t.y, -t.x, 0))
    return Flat(Vector(((p[0][0] + p[-1][0]) / 2, (p[0][1] + p[-1][1]) / 2, z)) + n * d, t, Z, n)


def sheet(b, P, mat, toward, chart=None, uv=None):
    """Quad grid turned to look towards a direction or away from / to a point function."""
    q = P[0][0], P[0][1], P[1][1], P[1][0]
    b.grid(P, mat, (q[2] - q[0]).cross(q[3] - q[1]).dot(toward) < 0, uv, chart)


def clip(poly, outline):
    """Part of a convex polygon inside a convex counter-clockwise outline (2D points)."""
    for a, c in zip(outline, outline[1:]):
        side = [(c[0] - a[0]) * (p[1] - a[1]) - (c[1] - a[1]) * (p[0] - a[0]) for p in poly]
        out = []
        for i, p in enumerate(poly):
            q, s, r = poly[(i + 1) % len(poly)], side[i], side[(i + 1) % len(poly)]
            if s >= -1e-9:
                out.append(p)
            if (s > 1e-9) != (r > 1e-9) and abs(s - r) > 1e-12 and min(abs(s), abs(r)) > 1e-9:
                t = s / (s - r)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def floor_inside(b, rng, outline, step, z=0.0, mat=MARBLE_F, chart="floor"):
    """Marble slabs cut to a convex outline (closed, counter-clockwise)."""
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    for x0, x1 in zip(cuts(min(xs), max(xs), step), cuts(min(xs), max(xs), step)[1:]):
        for y0, y1 in zip(cuts(min(ys), max(ys), step), cuts(min(ys), max(ys), step)[1:]):
            p = clip([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], outline)
            if p:
                turn, shift = float(rng.integers(0, 4)) * 90 + float(rng.uniform(-6, 6)), tuple(rng.uniform(0, 6, 2))
                pts = [V(x, y, z) for x, y in p]
                b.poly(pts, p, mat, chart, Z, uv1=[slab_uv(q, turn, shift) for q in p])


def floor_ring(b, rng, inner, outer, mat, z=0.0, every=2, chart="floor"):
    """Floor between two outlines with the same number of points; marble changes every few points."""
    turn, shift = 0.0, (0, 0)
    for i in range(len(inner) - 1):
        if i % every == 0:
            turn, shift = float(rng.integers(0, 4)) * 90 + float(rng.uniform(-6, 6)), tuple(rng.uniform(0, 6, 2))
        q = [inner[i], inner[i + 1], outer[i + 1], outer[i]]
        b.poly([V(x, y, z) for x, y in q], q, mat, chart, Z, uv1=[slab_uv(p, turn, shift) for p in q])


def star(b, f, x, y, r, mat, h=.02, points=5, turn=90, inner=.46):
    """Faceted star on an upright plane."""
    p = [(x + r * k * math.cos(math.radians(turn + 180 * i / points)), y + r * k * math.sin(math.radians(turn + 180 * i / points)))
         for i, k in ((i, 1 if i % 2 == 0 else inner) for i in range(2 * points))]
    ch, c = b.new_chart(), f.p(x, y, h)
    b.smooth_group()
    for q, s in zip(p, p[1:] + p[:1]):
        b.smooth_group()
        b.poly([f.p(*q, .002), f.p(*s, .002), c], [q, s, (x, y)], mat, ch, f.n)
