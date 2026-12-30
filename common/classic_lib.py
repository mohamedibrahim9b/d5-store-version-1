"""Classic ornaments and plants shared by the halls: capitals, Greek key, palmettes, coves, solid letters, cypress.

A hall imports everything from here:  from classic_lib import *
"""
import json

from fixture_lib import *  # noqa: F401,F403


# ------------------------------------------------------------------ COLUMNS
def fluted_column(col, name, z0, z1, seg=18, lean=False):
    """Slender fluted marble column from z0 up to z1 (metres), Corinthian capital under the entablature.
    Proportions from the Gallery reference: shaft about 0.47 m across for 4.5 m of height.
    lean = about a third fewer triangles, for halls with many columns."""
    b, h = Builder(name, pad=.03), z1 - z0
    square_slab(b, .335, 0, .14, MARBLE_L)
    base_rings(b, .235, .14, 16 if lean else 24, 0, 360, .72, light=True)
    shaft(b, .32, h - .70, .235, .205, seg, 0, 360, light=True)
    rich_capital(b, .205, h - .70, .60, .54, lean)
    square_slab(b, .315, h - .12, h - .07, GOLD, bottom=True)
    square_slab(b, .345, h - .07, h + .012, GOLD, bottom=True)
    ob = b.build(col)
    ob.modifiers.clear()
    return ob


def place(col, src, base, spots):
    """The first copy is the object itself; the others share its mesh."""
    src.modifiers.clear()
    for i, (loc, rot) in enumerate(spots, 1):
        if i == 1:
            src.name, src.location, src.rotation_euler = "%s_01" % base, loc, (0, 0, rot)
        else:
            instance(col, src, "%s_%02d" % (base, i), loc, rot)


def rich_capital(b, r, z, h, k=1.0, lean=False):
    """Corinthian capital: darker bell, two rows of curling leaves in bright gold, big corner scrolls. k = size, 1 for r = 0.46."""
    b.smooth_group()
    b.lathe([(r - .004 * k, z), (r + .045 * k, z + .01 * k), (r + .045 * k, z + .06 * k), (r + .004 * k, z + .07 * k), (r + .01 * k, z + h * .5),
             (r + .07 * k, z + h * .80), (r + .13 * k, z + h)], GOLD_DARK, 12 if lean else 16, flip=True)
    for n, ln, w, curl, lift, off in ((8, .44, .36, .13, .020, 0), (8, .72, .30, .17, .006, .5)):
        for i in range(n):
            d = direction(360 * (i + off) / n)
            o, side = d * (r + .008 * k) + Z * (z + .07 * k), UP.cross(d)
            if lean:
                leaf(b, o, UP, side, d, h * ln, w * .80 * k, .052 * k, GOLD, curl=curl * k, lift=lift * k, shape=ACANTHUS_FAR)
                continue
            leaf(b, o, UP, side, d, h * ln, w * .62 * k, .045 * k, GOLD, curl=curl * k, lift=lift * k, shape=LONG_SOFT)
            for s in (-1, 1):                                         # side lobes give the leaf its acanthus outline
                u = (UP + side * s * .36).normalized()
                leaf(b, o + side * (s * .035 * k), u, d.cross(u), d, h * ln * .74, w * .42 * k, .035 * k, GOLD, curl=curl * .7 * k,
                     lift=(lift - .004) * k, shape=LONG_LIGHT)
    for q in (45, 135, 225, 315):
        d = direction(q)
        side = UP.cross(d)
        for s in (-1, 1):
            c = d * (r + .235 * k) + side * (s * .075 * k) + Z * (z + h * .80)
            pts = [d * (r + .03 * k) + side * (s * .13 * k) + Z * (z + h * .46)] + spiral(c, side * s, UP, .13 * k, .025 * k, 210, -230, 7 if lean else 10)
            ribbon(b, pts, d, .062 * k, .035 * k, GOLD, flat=True)
    for q in (0, 90, 180, 270):                                       # small flower in the middle of each side
        d = direction(q)
        flower(b, d * (r + .15 * k) + Z * (z + h * .88), UP.cross(d), UP, d, .11 * k, 6, .03 * k, GOLD, boss=.3, light=True,
               shape=PETAL_FAR if lean else None)


# ------------------------------------------------------------------ WALL AND CEILING ORNAMENTS
def relief_arch(b, f, cx, a, z0, spring, rise, fan=True):
    """Blind arch on a wall: marble field, two gold mouldings and a key ornament. f = upright Flat."""
    n = 18
    path = [(cx + a, z0)] + [(cx + a * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(cx - a, z0)]
    path = [p for i, p in enumerate(path) if i == 0 or math.dist(p, path[i - 1]) > 1e-6]
    fill(b, [f.p(x, z, .012) for x, z in path], MARBLE_L, f.n)
    sweep(b, path, rev([(0, .012, GOLD), (.0, .05, GOLD), (.05, .06, MARBLE_L), (.05, .05, MARBLE_L), (.20, .05, GOLD), (.20, .08, GOLD),
                    (.26, .08, GOLD), (.26, 0, None)]), f)
    inner = offset_path(path, .16)
    inner[0], inner[-1] = (inner[0][0], z0 + .16), (inner[-1][0], z0 + .16)
    sweep(b, inner, rev([(0, .012, GOLD), (.006, .024, GOLD), (.026, .024, GOLD), (.032, .012, None)]), f)
    if fan:
        palmette(b, f, cx, spring + rise + .10, .42)


def palmette(b, f, x, y, r, h=.08, spread=75, n=7):
    """Fan of gold leaves, the shell motif of the fascia corners."""
    for i in range(n):
        t = math.radians(90 + spread * (2 * i / (n - 1) - 1))
        d = f.u * math.cos(t) + f.v * math.sin(t)
        leaf(b, f.p(x, y, h), d, f.n.cross(d), f.n, r * (1 - .28 * abs(2 * i / (n - 1) - 1)), r * .30, .03, GOLD, curl=.03, shape=LONG_LIGHT)


def meander(b, f, u0, u1, z, cell=.05, wide=1.0):
    """Greek key, one flat gold line. f.p(u, z, h). wide = stretch along the wall, for fewer repeats."""
    n = max(1, round((u1 - u0) / (6 * cell * wide)))
    k, chart = (u1 - u0) / (6 * n), None
    for i in range(n):
        if i % 10 == 0:
            chart = b.new_chart()
            b.smooth_group()
        o = u0 + i * 6 * k
        for x0, x1, y0, y1 in ((0, 1, 0, 5), (1, 5, 4, 5), (4, 5, 2, 4), (2, 4, 2, 3), (1, 6, 0, 1)):
            q = [(o + x0 * k, z + y0 * cell), (o + x1 * k, z + y0 * cell), (o + x1 * k, z + y1 * cell), (o + x0 * k, z + y1 * cell)]
            b.poly([f.p(u, v, .010) for u, v in q], q, GOLD, chart, f.n)


def medallion(b, o, u, v, n, r):
    ring = [o + (u * math.cos(2 * math.pi * i / 16) + v * math.sin(2 * math.pi * i / 16)) * r for i in range(17)]
    b.smooth_group()
    sheet(b, [[o + (p - o) * .86 + n * .02 for p in ring], [p + n * .02 for p in ring], [o + (p - o) * 1.05 for p in ring]], GOLD, n)
    flower(b, o + n * .012, u, v, n, r * .80, 8, .02, GOLD, boss=.26, light=True)


def blocks(b, path, z0, z1, depth, w, pitch, mat, inset=0.0, end=.25):
    """Row of small blocks under a cornice; the path runs clockwise. Like dentils, in any material and spacing."""
    for p, q in zip(path, path[1:]):
        p, q = V(p[0], p[1], 0), V(q[0], q[1], 0)
        d = (q - p).normalized()
        n, length = V(d.y, -d.x, 0), (q - p).length - 2 * end
        k = max(1, round(length / pitch))
        for i in range(k + 1):
            c = p + d * (end + length * i / k) + n * inset
            a0, a1 = c - d * w / 2, c + d * w / 2
            f0, f1 = a0 + n * depth, a1 + n * depth
            b.smooth_group()
            quad(b, [f0 + Z * z0, f1 + Z * z0, f1 + Z * z1, f0 + Z * z1], mat, n)
            quad(b, [a0 + Z * z0, a1 + Z * z0, f1 + Z * z0, f0 + Z * z0], mat, -Z)
            quad(b, [a0 + Z * z0, f0 + Z * z0, f0 + Z * z1, a0 + Z * z1], mat, -d)
            quad(b, [a1 + Z * z0, f1 + Z * z0, f1 + Z * z1, a1 + Z * z1], mat, d)


# ------------------------------------------------------------------ SOLID LETTERS
def letters(b, f, path, d0=.052, d1=.105, bevel=.008, glow=.036, face=GOLD):
    """Gold letters standing off the wall, with a light behind them. path = JSON from common/signs/make_letters.py.
    face = material of the flat front only; sides and bevel stay gold (a dark face reads better on cream walls)."""
    from mathutils.geometry import tessellate_polygon
    for s in json.loads(Path(path).read_text(encoding="utf-8"))["shapes"]:
        rings = [s["outer"]] + s["holes"]
        area = lambda r: sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1]))
        rings = [r if (area(r) > 0) == (i == 0) else r[::-1] for i, r in enumerate(rings)]    # solid part always on the left
        inset = [[tuple(p) for p in offset_path(r + r[:1], bevel, True)[:-1]] for r in rings]
        lamp = [[tuple(p) for p in offset_path(r + r[:1], .012, True)[:-1]] for r in rings]         # stays hidden behind the letter
        for ring, small in zip(rings, inset):
            n, run, ch = len(ring), 0.0, b.new_chart()
            deep = d1 - bevel - d0
            for i in range(n):
                p, q, a, c = ring[i], ring[(i + 1) % n], small[i], small[(i + 1) % n]
                w, out = math.dist(p, q), f.x * (q[1] - p[1]) - f.z * (q[0] - p[0])
                if run > .8:                                          # unroll the edge in pieces of about 0.8 m
                    run, ch = 0.0, b.new_chart()
                    b.smooth_group()
                t = [(run, 0), (run + w, 0), (run + w, deep), (run, deep)]
                b.poly([f.p(*p, d0), f.p(*q, d0), f.p(*q, d1 - bevel), f.p(*p, d1 - bevel)], t, GOLD, ch, out)
                t = [(run, deep), (run + w, deep), (run + w, deep + bevel * 1.4), (run, deep + bevel * 1.4)]
                b.poly([f.p(*p, d1 - bevel), f.p(*q, d1 - bevel), f.p(*c, d1), f.p(*a, d1)], t, GOLD, ch, out.normalized() + f.n)
                run += w
        for poly, d, mat, way in ((inset, d1, face, 1),) + (((lamp, glow, LED, -1),) if glow > 0 else ()):   # no backlight face when glow is 0
            flat, ch = [p for r in poly for p in r], b.new_chart()
            b.smooth_group()
            for t in tessellate_polygon([[V(x, y, 0) for x, y in r] for r in poly]):
                b.poly([f.p(*flat[i], d) for i in t], [flat[i] for i in t], mat, ch, f.n * way)


# ------------------------------------------------------------------ PLANTS
BIG_LEAF, BARK, STEM, PEBBLES = (atlas(4, 516, 508, 1020), atlas(516, 516, 764, 1020), atlas(772, 516, 1020, 636),
                                 atlas(772, 644, 1020, 1020))


def pot(b, c, r, h, seg=20):
    """Dark marble planter with brass foot and rim, filled with pebbles."""
    k = r / .27
    b.lathe([(r * .74, 0), (r * .74, .030), (r * .70, .042)], GOLD, seg, centre=c, flip=True)
    b.smooth_group()
    b.lathe([(r * .70, .042), (r * .74, .070), (r * .90, h * .55), (r * .97, h - .055)], MARBLE_D, seg, centre=c, flip=True)
    b.smooth_group()
    b.lathe([(r * .97, h - .055), (r * 1.03, h - .040), (r * 1.03, h - .012), (r, h),
             (r * .92, h), (r * .90, h - .045)], GOLD, seg, centre=c, flip=True)
    b.smooth_group()
    ch, m, rr = b.new_chart(), 14, r * .905
    ring = [(rr * math.cos(2 * math.pi * i / m), rr * math.sin(2 * math.pi * i / m)) for i in range(m)]
    for i in range(m):                                     # slightly domed pebble bed
        p, q = ring[i], ring[(i + 1) % m]
        b.poly([c + Vector((0, 0, h - .012)), c + Vector((*p, h - .038)), c + Vector((*q, h - .038))],
               [(0, 0), p, q], PLANTS, ch, UP,
               uv1=[PEBBLES(.5 + a / rr * .5, .5 + d / rr * .33) for a, d in ((0, 0), p, q)])


def cypress(col, name, c, seed, tall=1.62, wide=.185, count=860, size=1.0, pot_seg=20):
    """Potted cypress; tall = height of the foliage, wide = its radius, size = leaf size."""
    rng, b, h = np.random.default_rng(seed), Builder(name, c, pad=0.04), .42
    pot(b, c, max(.20, wide * .82), h, pot_seg)
    b.smooth_group()
    tube(b, [c + Vector((0, 0, h - .05)), c + Vector((.004, 0, h + .10)), c + Vector((0, 0, h + .24))],
         [.026, .021, .019], 6, BARK, PLANTS)
    z0 = h + .13

    def radius(t):                                         # full near the bottom, long taper to the tip
        return wide * min(1.0, (t / .10) ** .55) * (1 - max(0.0, (t - .16) / .84) ** 1.55) + .006
    b.smooth_group()
    ch, dark, rows = b.new_chart(), atlas(2 * 128 + 20, 60, 2 * 128 + 50, 420), []
    ts = (0, .05, .16, .36, .58, .78, .92, 1)
    for t in ts:
        rows.append([c + Vector((math.cos(2 * math.pi * k / 8) * radius(t) * .74, math.sin(2 * math.pi * k / 8)
                                 * radius(t) * .74, z0 + tall * t * .985)) for k in range(9)])
    for j, (r0, r1) in enumerate(zip(rows, rows[1:])):
        for k in range(8):
            q = [r0[k], r0[k + 1], r1[k + 1], r1[k]]
            t = [(k * .12, ts[j] * 1.6), (k * .12 + .12, ts[j] * 1.6), (k * .12 + .12, ts[j + 1] * 1.6), (k * .12, ts[j + 1] * 1.6)]
            mid = sum(q, Vector()) / 4
            b.poly(q, t, PLANTS, ch, Vector((mid.x - c.x, mid.y - c.y, .02)), uv1=[dark(u, v / 1.7) for u, v in t])
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(count):
        t = ((i + .5) / count) ** 1.18                     # denser towards the wide part
        a, rad = i * golden + rng.uniform(-.2, .2), radius(t) * rng.uniform(.70, .93)
        d = Vector((math.cos(a), math.sin(a), 0))
        o = c + d * rad + Vector((0, 0, z0 + tall * t * .94 + rng.uniform(-.03, .02)))
        side = UP.cross(d)
        u = (UP * rng.uniform(.80, 1.0) + d * rng.uniform(.18, .42) + side * rng.uniform(-.34, .34)).normalized()
        n = (d + side * rng.uniform(-.5, .5) + UP * .15)
        n = (n - u * n.dot(u)).normalized()
        ln = rng.uniform(.095, .140) * (1 - .30 * t) * size
        small_leaf(b, o, u, n, ln, ln * rng.uniform(.30, .38), int(rng.choice((0, 2, 2, 4, 6))))
    return b.build(col)


def strelitzia(col, name, c, seed, pot_seg=20):
    """Potted bird-of-paradise plant: a few large arching leaves."""
    rng, b, h = np.random.default_rng(seed), Builder(name, c, pad=0.05), .50
    pot(b, c, .29, h, pot_seg)
    count = 17
    for i in range(count):
        a = i * 2.399 + rng.uniform(-.2, .2)
        ring = i / (count - 1)                             # inner leaves stand up, outer ones lean out
        d = Vector((math.cos(a), math.sin(a), 0))
        lean, tall = .10 + .34 * ring, 1.52 - .80 * ring + rng.uniform(-.06, .06)
        p0 = c + d * (.03 + .08 * ring) + Vector((0, 0, h - .05))
        p2 = c + d * (.05 + lean) + Vector((0, 0, h + tall * .62))
        p1 = (p0 + p2) / 2 - d * (.06 * lean / .4) + Vector((0, 0, .05))
        b.smooth_group()
        tube(b, [p0, p1, p2], [.013, .010, .007], 4, STEM, PLANTS)
        # blade: bends over towards the tip, slightly folded
        b.smooth_group()
        ln, wd, ch = rng.uniform(.56, .72), rng.uniform(.23, .29), b.new_chart()
        pitch, bend, pos, rows = math.atan2(tall * .62, lean) , math.radians(62 + 38 * ring), p2.copy(), []
        side, steps = Vector((0, 0, 1)).cross(d).normalized(), 5
        prof = (.10, .72, 1.0, .88, .52, 0)
        for k in range(steps + 1):
            t = k / steps
            g = pitch - bend * t
            f = d * math.cos(g) + UP * math.sin(g)
            nn = d * -math.sin(g) + UP * math.cos(g)
            if k:
                pos = pos + f * (ln / steps)
            w = wd / 2 * prof[k]
            rows.append(([pos - side * w + nn * (w * .30), pos.copy(), pos + side * w + nn * (w * .30)], t, w, nn))
        for (r0, t0, w0, n0), (r1, t1, w1, n1) in zip(rows, rows[1:]):
            for k in (0, 1):
                q = [r0[k], r1[k], r1[k + 1], r0[k + 1]]
                s0, s1 = [(j - 1) * w0 for j in (k, k + 1)], [(j - 1) * w1 for j in (k, k + 1)]
                tx = [(.5 + s0[0] / wd, t0), (.5 + s1[0] / wd, t1), (.5 + s1[1] / wd, t1), (.5 + s0[1] / wd, t0)]
                b.poly(q, [(s0[0], t0 * ln), (s1[0], t1 * ln), (s1[1], t1 * ln), (s0[1], t0 * ln)], PLANTS, ch,
                       n0 + n1, uv1=[BIG_LEAF(u, v) for u, v in tx])
    return b.build(col)
