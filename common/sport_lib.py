"""Sneaker themed parts: giant laces, bows, eyelets, stitching, sole prints and a sneaker relief of our own design.

A hall imports everything from here:  from sport_lib import *   (and MATERIALS.update(SPORT) for the colours)
"""

from fixture_lib import *  # noqa: F401,F403
from mathutils.geometry import tessellate_polygon  # noqa: E402  (available once bpy is loaded)


def smooth(pts, n=4, closed=False):
    """Catmull-Rom curve through 2D points or Vectors."""
    pts = [Vector(p) for p in pts]
    m, out = len(pts), []
    for i in range(m if closed else m - 1):
        g = (lambda k: pts[k % m]) if closed else (lambda k: pts[max(0, min(m - 1, k))])
        a, p, q, c = g(i - 1), g(i), g(i + 1), g(i + 2)
        for j in range(n):
            t = j / n
            out.append(.5 * (2 * p + (q - a) * t + (2 * a - 5 * p + 4 * q - c) * t * t + (3 * p - a - 3 * q + c) * t ** 3))
    return out if closed else out + [pts[-1]]


def fill2d(b, f, pts, h, mat):
    """Fill any outline, also a concave one. f = Flat, pts = (x, y)."""
    pts = [tuple(p)[:2] for p in pts]
    ch = b.new_chart()
    b.smooth_group()
    for tri in tessellate_polygon([[V(x, y, 0) for x, y in pts]]):
        q = [pts[i] for i in tri]
        if abs((q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0])) > 1e-9:
            b.poly([f.p(x, y, h) for x, y in q], q, mat, ch, f.n)


def plate(b, f, pts, h0, h1, mat):
    """Raised flat shape: front face and its edge. pts = open list, counter-clockwise."""
    pts = [tuple(p)[:2] for p in pts]
    sweep(b, pts + pts[:1], [(0, h0, mat), (0, h1, None)], f, closed=True)
    fill2d(b, f, pts, h1, mat)


# ------------------------------------------------------------------ LACES
def lace(b, pts, sides, w, t, mat):
    """Flat shoelace along 3D points; sides = one direction across the lace, or one per point."""
    if isinstance(sides, Vector):
        sides = [sides] * len(pts)
    rows = {k: [] for k in ((-1, -1), (1, -1), (1, 1), (-1, 1))}
    for i, (p, s) in enumerate(zip(pts, sides)):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = (s - d * s.dot(d)).normalized()
        n = d.cross(s)
        for (a, c), row in rows.items():
            row.append(p + s * (a * w / 2) + n * (c * t / 2))
    ring = list(rows.values())
    d = (pts[1] - pts[0]).normalized()
    s = (sides[0] - d * sides[0].dot(d)).normalized()
    n = d.cross(s)
    for k, toward in enumerate((-n, s, n, -s)):
        b.smooth_group()
        sheet(b, [ring[k], ring[(k + 1) % 4]], mat, toward)


def aglet(b, p, d, r=.045, h=.20):
    """Gold tip at the end of a lace that hangs down along d (straight down)."""
    b.smooth_group()
    b.lathe([(0, -h), (r * .7, -h), (r, -h + .02), (r, 0), (r * .5, .015), (0, .015)], GOLD, 10, centre=p, flip=True)


def eyelet(b, f, x, y, r=.10, h=.03):
    """Gold ring with a dark hole."""
    p = circle(r, 16, x, y)
    sweep(b, p, [(0, 0, GOLD), (0, h * .6, GOLD), (-r * .22, h, GOLD), (-r * .45, h * .5, None)], f, closed=True)
    cover(b, p, -r * .45, h * .5, NAVY, 1, f)


def stitches(b, at, u0, u1, mat, pitch=.13, fill_=.62, w=.014):
    """Dashed seam. at(u, off) = 3D point on the surface, off metres across the seam; needs at.n(u) for the direction."""
    n = max(1, int((u1 - u0) / pitch))
    step = (u1 - u0) / n
    for i in range(n):
        a, c = u0 + (i + .5 - fill_ / 2) * step, u0 + (i + .5 + fill_ / 2) * step
        b.smooth_group()
        quad(b, [at(a, -w / 2), at(c, -w / 2), at(c, w / 2), at(a, w / 2)], mat, at.n(a))


# ------------------------------------------------------------------ SOLE PRINT
_HALF = ((0, .30), (.05, .66), (.14, .82), (.26, .80), (.42, .64), (.58, .82), (.72, 1.0), (.85, .92), (.94, .64), (1, .28))
_MID = ((0, 0), (.3, 0), (.5, .010), (.72, .030), (.9, .012), (1, -.010))


def _at(table, t):
    for (a, x), (c, y) in zip(table, table[1:]):
        if t <= c:
            return x + (y - x) * (t - a) / (c - a)
    return table[-1][1]


def sole_print(b, f, size, mat, left=False, h=.003):
    """Shoe print made of chevron tread bars; f.p(0, 0) = middle, toe towards f.v."""
    s, edges = (-1 if left else 1), []
    for t0, t1, n in ((0, .34, 5), (.45, 1.0, 8)):
        for i in range(n):
            a = t0 + (t1 - t0) * i / n
            edges.append((a, a + (t1 - t0) / n * .74))
    for a, c in edges:
        for k in (-1, 1):
            q = []
            for t, inner in ((a, 1), (a, 0), (c, 0), (c, 1)):
                m, w = _at(_MID, t) * size * s, _at(_HALF, t) * .175 * size
                lift = 0 if inner else -.035 * size * min(1, (t + .02) * 6) * (.4 if t > .93 else 1)
                q.append((m + (0 if inner else k * w), (t - .5) * size + lift))
            b.poly([f.p(x, y, h) for x, y in q], q, mat, b.new_chart(), f.n)


# ------------------------------------------------------------------ SNEAKER RELIEF (side view, length 1, toe at +x)
_UPPER = [(.475, .085), (.485, .125), (.445, .172), (.345, .200), (.235, .228), (.13, .285), (.035, .365), (-.045, .450), (-.10, .470),
          (-.145, .395), (-.235, .350), (-.345, .365), (-.445, .435), (-.480, .400), (-.470, .300), (-.488, .200), (-.478, .085)]
_SOLE = [(-.485, .100), (-.505, .045), (-.470, .004), (-.30, 0), (0, .004), (.30, 0), (.42, .010), (.500, .055), (.505, .105), (.40, .098),
         (.15, .088), (-.15, .092), (-.35, .108)]


def sneaker(b, f, size, main, second, accent, flip=False):
    """Layered low-top sneaker on a wall: sole, upper, toe cap, heel counter, eyestay, laces and vent holes."""
    k = -1 if flip else 1

    def out(pts):
        q = [(x * size * k, y * size) for x, y in (tuple(p)[:2] for p in pts)]
        return q[::-1] if flip else q
    upper = [tuple(p) for p in smooth(_UPPER, 4)]
    plate(b, f, out(upper), -.05, .030, main)
    toe = [p for p in upper if p[0] > .27 and p[1] > .084]
    plate(b, f, out(toe + [(.262, .19), (.235, .15), (.225, .085)]), .030, .044, second)
    heel = [p for p in upper if p[0] < -.36 and p[1] < .41]
    plate(b, f, out([(-.30, .085), (-.285, .18), (-.325, .27), (-.385, .33)] + heel), .030, .044, second)
    stay = [(.250, .205), (.150, .262), (.050, .340), (-.040, .432), (-.105, .372), (-.040, .270), (.075, .190), (.195, .150)]
    plate(b, f, out(smooth(stay, 3, True)), .030, .044, accent)
    plate(b, f, out(smooth(_SOLE, 3, True)), -.05, .060, CREAM)
    plate(b, f, out([(-.470, .030), (.455, .030), (.470, .048), (-.482, .048)]), .060, .066, accent)
    for i in range(5):                                                # laces lie across the eyestay
        t = i / 4
        x, y = .165 - .200 * t, .238 + .150 * t
        d, n = (.050, .046), (.012, -.013)
        q = [(x - d[0], y - d[1]), (x - d[0] + n[0], y - d[1] + n[1]), (x + d[0] + n[0], y + d[1] + n[1]), (x + d[0], y + d[1])]
        plate(b, f, out(q), .044, .060, CREAM)
    for i in range(4):                                                # vent holes on the side
        for j in range(3):
            c = (-.235 + i * .045 + j * .020, .150 + j * .042)
            fill2d(b, f, out([(c[0] + .009 * math.cos(math.pi * a / 3), c[1] + .009 * math.sin(math.pi * a / 3)) for a in range(6)]), .032, CREAM)
