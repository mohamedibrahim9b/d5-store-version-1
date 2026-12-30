"""The 12 empty display fixtures: sneakers (1-4), cosmetics (5-8), detergents (9-12).

python fixtures/build.py       builds work/fixtures/Fixtures.blend, one object per fixture, pivot at the bottom centre
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common"))
from fixture_lib import *  # noqa: E402,F403
from mathutils import Matrix  # noqa: E402


# ================================================================== SNEAKERS
def curved_wall_rack(b):
    """1. 4.5 x 2.2 m, 0.6 m deep, sweeping around the visitor."""
    back, cy, half = 4.877, -4.877 + .54, 27.47
    segs = 20

    inner = half - .74                                     # everything between the end towers

    def path(r, a0=-inner, a1=inner, n=segs):               # left to right seen from the front, so d points to the visitor
        return arc(r, 90 - a0, 90 - a1, n, 0, cy)
    rf = back - .60
    sweep(b, path(back), [(.06, 0, None), (.57, 0, GOLD), (.57, .09, CREAM), (.585, .09, CREAM), (.585, .40, None)])
    for i in range(10):                                    # curved base panels with real joints
        a0, a1 = -inner + 2 * inner * i / 10 + .13, -inner + 2 * inner * (i + 1) / 10 - .13
        sweep(b, path(back, a0, a1, 2), [(.585, .095, CREAM), (.600, .095, CREAM), (.600, .392, CREAM), (.585, .392, None)],
              caps=CREAM)
    shelf(b, path(back), .612, .44, t=.04, lip=.045, led=None, caps=False)
    sweep(b, path(back), [(.04, .44, CREAM), (.04, 1.96, None)])                       # lit back
    sweep(b, path(back), [(0, 2.2, CREAM), (0, 0, None)])                              # rear side
    for i in range(1, 6):
        shelf(b, path(back - .04), .40, .44 + i * .253, led=.045, caps=False)
    sweep(b, path(back), [(.04, 1.96, CREAM), (.50, 1.96, GOLD), (.512, 1.96, GOLD), (.512, 1.985, CREAM), (.50, 1.985, CREAM),
                          (.50, 2.165, GOLD), (.518, 2.165, GOLD), (.518, 2.2, GOLD), (.49, 2.2, CREAM), (0, 2.2, None)])
    strip(b, path(back), .085, .107, 1.958)
    for s in (-1, 1):                                      # end towers
        a = path(back, s * half - (.75 if s > 0 else 0), s * half + (0 if s > 0 else .75), 1)
        sweep(b, a, [(0, 0, None), (.625, 0, GOLD), (.625, .09, CREAM), (.620, .09, CREAM), (.620, 2.165, GOLD),
                     (.632, 2.165, GOLD), (.632, 2.2, CREAM), (0, 2.2, CREAM)], loop=True, caps=CREAM)
        e = path(back - .620, s * half - (.15 if s > 0 else 0), s * half + (0 if s > 0 else .15), 1)
        sweep(b, e, [(0, .09, GOLD), (.006, .09, GOLD), (.006, 2.165, GOLD), (0, 2.165, None)], caps=GOLD)


def stepped_island(b):
    """2. 3.5 x 1.8 x 1.2 m with a bench on the front."""
    cy = .19
    tier(b, rrect(3.468, 1.388, .69, 10, 0, cy), 0, .48, kick=.08)
    tier(b, rrect(2.45, .94, .47, 9, 0, cy), .48, .86)
    tier(b, rrect(1.50, .52, .26, 8, 0, cy), .86, 1.20)
    w, y0, y1 = .80, -.90, cy - .694
    path = [(-w, y1), (-w, y0), (w, y0), (w, y1)]
    sweep(b, path, [(-.02, 0, GOLD), (-.02, .08, CREAM), (0, .08, CREAM), (0, .32, GOLD), (.006, .32, GOLD), (.006, .335, GOLD),
                    (-.02, .335, None)])
    for i in range(2):                                     # two seat cushions with soft edges
        x0, x1 = -w + i * w + .004, -w + (i + 1) * w - .004
        cy2, d = (y0 + y1) / 2, y1 - y0 - .004
        p = rrect(x1 - x0 - .03, d - .03, .03, 3, (x0 + x1) / 2, cy2)
        sweep(b, p, [(.006, .335, FABRIC), (.015, .350, FABRIC), (.015, .405, FABRIC), (.004, .428, FABRIC), (-.03, .440, None)],
              closed=True)
        cover(b, p, -.03, .440, FABRIC)


def geometric_gondola(b):
    """3. 2.2 x 0.8 x 1.6 m open gold frame, cream platforms at staggered heights."""
    t, W, D, H = .030, 1.1, .4, 1.6
    levels = ((.10, .54, .92, 1.30), (.10, .36, .73, 1.11))
    for x in (-W, -t / 2, W - t):
        for y in (-D, D - t):
            cube(b, x, x + t, y, y + t, 0, H, GOLD, ("-z",))
    for y in (-D, D - t):
        for x0, x1 in ((-W + t, -t / 2), (t / 2, W - t)):
            cube(b, x0, x1, y, y + t, H - t, H, GOLD, ("-x", "+x"))
    for x in (-W, -t / 2, W - t):
        cube(b, x, x + t, -D + t, D - t, H - t, H, GOLD, ("-y", "+y"))
    for (x0, x1), zs in zip(((-W + t, -t / 2), (t / 2, W - t)), levels):
        for z in zs:
            for y in (-D, D - t):
                cube(b, x0, x1, y, y + t, z - t, z, GOLD, ("-x", "+x"))
            for x in (x0, x1 - .02):
                cube(b, x, x + .02, -D + t, D - t, z - t, z - .004, GOLD, ("-y", "+y"))
            a, c = (x0 + .002, 0) if x0 < -t else (0, x1 - .002)               # platforms meet in the middle
            cube(b, a, c, -D + t, D - t, z - .022, z + .004, CREAM, ())


def column_rack(b):
    """4. 1.8 x 0.5 x 2.4 m footwear bay between two pilasters."""
    yb, yf, w = .25, -.124, .23
    X1 = .814
    xi = X1 - w
    z1 = 2.16
    for s in (-1, 1):
        pilaster(b, s * (X1 - w / 2), w, yf + .02, .06, 0, z1, back=yb)
    quad(b, [V(-xi, yb - .04, .1), V(xi, yb - .04, .1), V(xi, yb - .04, z1), V(-xi, yb - .04, z1)], CREAM, FRONT)
    quad(b, [V(-X1, yb, 0), V(X1, yb, 0), V(X1, yb, 2.4), V(-X1, yb, 2.4)], CREAM, Y)
    # frieze and crown
    cube(b, -xi, xi, yf - .02, yb - .04, 2.02, z1, CREAM, ("+y", "+z", "-x", "+x"))
    sweep(b, line(-xi, xi, yf - .02), [(0, 2.02, GOLD), (.010, 2.02, GOLD), (.010, 2.04, GOLD), (0, 2.04, None)])
    cornice(b, -X1, X1, yf - .04, yb, z1, 2.40)
    fill(b, [V(-X1, yf - .04, z1), V(X1, yf - .04, z1), V(X1, yb, z1), V(-X1, yb, z1)], CREAM, -Z)
    for x in (-.40, 0, .40):
        spot(b, x, -.02, 2.018)
    # slanted shelves
    y0, d, drop = yb - .04, .34, .10
    for i in range(4):
        z = .74 + i * .335
        sec = [(0, z - .026, CREAM), (d, z - drop - .026, GOLD), (d + .012, z - drop - .030, GOLD), (d + .012, z - drop + .030, GOLD),
               (d, z - drop + .030, GOLD), (d, z - drop, CREAM), (0, z, None)]
        sweep(b, line(-xi, xi, y0), sec, loop=True)
        sweep(b, line(-xi + .02, xi - .02, y0), [(.05, z - .044, LED), (.072, z - .0505, None)])
    # angled mirror at foot level
    sweep(b, line(-xi, xi, yf - .04), [(0, 0, GOLD), (0, .10, GOLD), (-.012, .10, None)])
    lo, hi = V(0, yf - .045, .10), V(0, yf + .12, .46)
    n = X.cross(hi - lo).normalized()
    m = Flat(lo, X, (hi - lo).normalized(), n)
    h = (hi - lo).length
    p = [(-xi, 0), (xi, 0), (xi, h), (-xi, h), (-xi, 0)]
    sweep(b, p, [(0, .0, GOLD), (0, .014, GOLD), (-.022, .014, GOLD), (-.022, .004, None)], m, closed=True)
    cover(b, p, -.022, .004, MIRROR, 1, m)
    fill(b, [V(-xi, hi.y, .46), V(xi, hi.y, .46), V(xi, y0, .46), V(-xi, y0, .46)], CREAM, Z)
    strip(b, line(-xi + .02, xi - .02, y0), .05, .072, 2.018)


# ================================================================== COSMETICS
def backlit_gondola(b):
    """5. 2.4 x 0.9 x 1.6 m, two sides, glass shelves, light boxes on top."""
    W, D, zt = 1.2, .45, 1.32
    p = rrect(2 * W - .03, 2 * D - .03)
    sweep(b, p, [(-.02, 0, GOLD), (-.02, .08, CREAM), (0, .08, CREAM), (0, .345, GOLD), (.015, .345, GOLD), (.015, .378, GOLD),
                 (.012, .381, GOLD), (-.01, .381, None)], closed=True)
    cover(b, p, -.01, .381, CREAM)
    back = Plane((0, D - .015, 0), -X, Z)
    for face in (front(-D + .015), back):
        for i in range(3):
            x = -W + .03 + i * (2 * W - .06) / 3
            drawer(b, 0, x, x + (2 * W - .06) / 3, .09, .338, face=face)
    xb = .93
    cube(b, -xb, xb, -.03, .03, .381, zt, CREAM, ("-z",))               # lit spine
    for x in (-xb, -.0125, xb - .025):                                  # gold uprights, both sides
        for s in (-1, 1):
            y0, y1 = sorted((s * .03, s * .34))
            cube(b, x, x + .025, min(s * .315, s * .34), max(s * .315, s * .34), .381, zt, GOLD, ("-z",))
            cube(b, x, x + .025, *sorted((s * .03, s * .315)), zt - .025, zt, GOLD, ("-y", "+y"))
    for s in (-1, 1):
        for x0, x1 in ((-xb + .025, -.0125), (.0125, xb - .025)):
            cube(b, x0, x1, *sorted((s * .315, s * .34)), zt - .025, zt, GOLD, ("-x", "+x"))
            for z in (.62, .85, 1.08):
                if s < 0:
                    glass_shelf(b, x0, x1, -.03, .30, z)
                else:
                    sweep(b, [(x1, .03), (x0, .03)], slab_sec(0, .292, z - .010, z, GLASS), loop=True, caps=GLASS)
                    sweep(b, [(x1, .03), (x0, .03)], slab_sec(.292, .30, z - .016, z + .003, GOLD), loop=True, caps=GOLD)
            path = line(x0 + .01, x1 - .01, -.03) if s < 0 else [(x1 - .01, .03), (x0 + .01, .03)]
            sweep(b, path, [(.004, zt - .012, LED), (.026, zt - .012, None)])
            for z in (.62, .85, 1.08):
                sweep(b, path, [(.003, z - .012, LED), (.016, z - .012, None)])
            sweep(b, path, [(.022, .384, LED), (.004, .384, None)])
    for s in (-1, 1):                                                   # end shelves
        x = s * xb
        path = [(x, .27), (x, -.27)] if s < 0 else [(x, -.27), (x, .27)]
        for z in (.62, .85, 1.08):
            shelf(b, path, W - xb, z, t=.018, lip=.026, led=.02)
        cube(b, *sorted((x - s * .003, x - s * .022)), -.31, .31, .381, zt - .026, CREAM, ("-z",))
    for x in (-.47, .47):
        light_box(b, x - .33, x + .33, 1.40, 1.60, 0)
        for d in (-.22, .22):
            cube(b, x + d - .008, x + d + .008, -.008, .008, zt, 1.40, GOLD, ("-z", "+z"))


def fragrance_island(b):
    """6. 2.8 x 1.4 x 1.3 m, four rounded tiers."""
    tier(b, rrect(2.768, 1.368, .684, 10), 0, .74, kick=.09, band=.05)
    tier(b, rrect(2.10, .98, .49, 9), .74, .95, band=.032)
    tier(b, rrect(1.52, .64, .32, 8), .95, 1.13, band=.032)
    tier(b, rrect(.98, .32, .16, 7), 1.13, 1.30, band=.032)
    for face in (front(-.684), Plane((0, .684, 0), -X, Z)):
        for i in range(3):
            z = .115 + i * .185
            drawer(b, 0, -.66, .66, z, z + .180, pull=.30, face=face)


def arch_front(b, cx, w, a, z0, zs, z1, y, dep, n=14):
    """Wall panel with an arched niche. a = half width of the opening. Returns the outline of the opening."""
    ch, uv = b.new_chart(), lambda q: [(p.x, p.z) for p in q]
    b.smooth_group()

    def put(*q):
        q = [V(cx + x, y, z) for x, z in q]
        b.poly(q, uv(q), CREAM, ch, FRONT)
    top = [(a * math.cos(math.pi * i / n), zs + a * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for s in (-1, 1):
        put((s * a, z0), (s * w / 2, z0), (s * w / 2, zs), (s * a, zs))
        put((s * a, zs), (s * w / 2, zs), (s * w / 2, z1), (s * a, z1))
    for p, q in zip(top, top[1:]):
        put(p, q, (q[0], z1), (p[0], z1))
    path = [(cx + x, z) for x, z in [(a, z0)] + top + [(-a, z0)]]
    f = wall(y)
    sweep(b, path, [(0, 0, CREAM), (0, -dep, None)], f)          # sides of the niche, then its back
    fill(b, [V(x, y + dep, z) for x, z in path], CREAM, FRONT)
    sweep(b, path, rev([(0, 0, GOLD), (0, .014, GOLD), (.012, .020, GOLD), (.030, .014, CREAM), (.052, .010, CREAM), (.052, 0, None)]), f)
    return path


def arched_wall_bay(b):
    """7. 4.2 x 0.5 x 2.5 m, three arched niches, mirror in the middle."""
    yb, y, dep, w = .25, -.05, .24, .25
    xs = [-2.014 + w / 2 + i * (4.028 - w) / 3 for i in range(4)]
    zc, z1 = .86, 2.22
    quad(b, [V(-2.014, yb, 0), V(2.014, yb, 0), V(2.014, yb, 2.5), V(-2.014, yb, 2.5)], CREAM, Y)
    for x in xs:
        pilaster(b, x, w, y, .055, 0, z1, back=yb if abs(x) > 1.5 else y)
        z = 1.62                                           # small wall lamp
        b.smooth_group()
        box_on(b, front(y - .055), x - .018, x + .018, z - .10, z + .02, 0, .012, GOLD)
        box_on(b, front(y - .055), x - .006, x + .006, z - .06, z - .048, .012, .055, GOLD)
        b.smooth_group()
        c = V(x, y - .055 - .055, 0)
        b.lathe([(.006, z - .075), (.022, z - .060), (.024, z - .040)], GOLD, 10, centre=c, flip=True)
        b.smooth_group()
        b.lathe([(.034, z - .040), (.027, z + .055), (0, z + .055)], PANEL, 10, centre=c, flip=True)
    for i in range(3):
        x0, x1 = xs[i] + w / 2, xs[i + 1] - w / 2
        cx, bw = (x0 + x1) / 2, x1 - x0
        a, zs = .405, 1.64
        path = arch_front(b, cx, bw, a, zc, zs, z1, y, dep)
        f = wall(y)
        inner = offset_path(path, .004)
        sweep(b, inner, [(0, -.035, LED), (0, -.055, None)], f)          # light line around the niche
        if i == 1:
            p = offset_path(path, .030)
            m = [V(x, y + dep - .012, z) for x, z in p]
            m[0].z = m[-1].z = zc + .03
            fill(b, m, MIRROR, FRONT)
            q = [(v.x, v.z) for v in m]
            sweep(b, q + q[:1], [(.018, -dep, GOLD), (.018, -dep + .020, GOLD), (0, -dep + .020, GOLD), (0, -dep + .012, None)], f,
                  closed=True)
        else:
            for z in (1.12, 1.36, 1.60):
                glass_shelf(b, cx - a, cx + a, y + dep, .17, z)
        # counter and cabinet
        sweep(b, line(x0, x1, y), [(0, zc - .055, CREAM), (.13, zc - .055, GOLD), (.142, zc - .050, GOLD), (.142, zc - .035, MARBLE_L),
                                   (.150, zc - .035, MARBLE_L), (.150, zc - .004, MARBLE_L), (.146, zc, MARBLE_L), (0, zc, None)],
              caps=MARBLE_L)
        fill(b, [V(cx - a, y, zc), V(cx + a, y, zc), V(cx + a, y + dep, zc), V(cx - a, y + dep, zc)], MARBLE_L, Z)
        yc = y - .10
        cube(b, x0 + .02, x1 - .02, yc, y, .08, zc - .055, CREAM, ("+y", "-z", "+z"))
        cube(b, x0 + .035, x1 - .035, yc + .015, y, 0, .08, GOLD, ("+y", "-z", "+z"))
        quad(b, [V(x0, y, 0), V(x1, y, 0), V(x1, y, zc - .055), V(x0, y, zc - .055)], CREAM, FRONT)
        drawer(b, yc, x0 + .03, x1 - .03, .625, .795, pull=.14)
        door(b, yc, x0 + .03, cx, .09, .622, knob=1)
        door(b, yc, cx, x1 - .03, .09, .622, knob=-1)
        # keystone
        zt = zs + a
        fill(b, [V(cx - .030, y - .030, zt - .015), V(cx + .030, y - .030, zt - .015), V(cx + .045, y - .034, zt + .11),
                 V(cx - .045, y - .034, zt + .11)], GOLD, FRONT)
        for s in (-1, 1):
            quad(b, [V(cx + s * .030, y - .030, zt - .015), V(cx + s * .030, y, zt - .015), V(cx + s * .045, y, zt + .11),
                     V(cx + s * .045, y - .034, zt + .11)], GOLD, X * s)
        quad(b, [V(cx - .045, y - .034, zt + .11), V(cx + .045, y - .034, zt + .11), V(cx + .045, y, zt + .11),
                 V(cx - .045, y, zt + .11)], GOLD, Z)
    cornice(b, -2.014, 2.014, y - .075, yb, z1, 2.50, dentils=True)
    fill(b, [V(-2.014, y - .075, z1), V(2.014, y - .075, z1), V(2.014, y, z1), V(-2.014, y, z1)], CREAM, -Z)


def tester_island(b):
    """8. 2.0 m round counter, 1.6 m high, three oval mirrors."""
    n, R0 = 48, .90
    c = circle(R0, n)
    sweep(b, c, [(-.03, 0, GOLD), (-.03, .09, CREAM), (0, .09, None)], closed=True)
    sweep(b, circle(.88, n), [(0, .09, CREAM), (0, .36, None)], closed=True)
    for i in range(6):                                     # curved drawers
        a0, a1 = i * 60 - 90 + .35 - 30, i * 60 - 90 + 60 - .35 - 30
        sweep(b, arc(.88, a0, a1, 8), [(0, .095, CREAM), (.02, .095, CREAM), (.02, .352, CREAM), (0, .352, None)], caps=CREAM)
        sweep(b, arc(.90, (a0 + a1) / 2 - 4, (a0 + a1) / 2 + 4, 2), slab_sec(0, .020, .30, .312, GOLD), loop=True, caps=GOLD)
    cover(b, circle(R0, n), 0, .36, CREAM)
    sweep(b, circle(.50, 32), [(0, .36, CREAM), (0, .80, None)], closed=True)          # core of the open compartments
    for i in range(3):
        a = -90 + 60 + i * 120
        sweep(b, arc(.50, a - 24, a + 24, 6), [(0, .36, None), (.40, .36, CREAM), (.40, .80, None), (0, .80, None)], loop=True,
              caps=CREAM)
        o = -90 + i * 120                                  # shelf of the open part
        sweep(b, arc(.50, o - 36, o + 36, 9), [(0, .565, CREAM), (.36, .565, GOLD), (.372, .560, GOLD), (.372, .592, GOLD), (.36, .592, GOLD),
                                               (.36, .588, CREAM), (0, .588, None)], loop=True)
        strip(b, arc(.50, o - 35, o + 35, 9), .06, .082, .795)
    # counter top with a thick gold edge
    sweep(b, circle(1.0, n), [(-.50, .80, CREAM), (-.02, .80, GOLD), (-.004, .80, GOLD), (0, .804, GOLD), (0, .876, GOLD), (-.004, .88, GOLD),
                              (-.018, .88, None)], closed=True)
    cover(b, circle(1.0, n), -.018, .88, MARBLE_L)
    tier(b, circle(.64, 36), .88, .97, band=.026, over=.012)
    # pillar
    k = 30
    b.smooth_group()
    b.lathe([(.38, .97), (.38, 1.00), (.36, 1.01)], GOLD, k, flip=True)
    b.smooth_group()
    b.lathe([(.36, 1.01), (.36, 1.50)], CREAM, k, flip=True)
    for i in range(12):
        d = polar(i * 30, .36)
        s = UP.cross(d).normalized() * .006
        o = d.normalized() * .008
        if i % 4 != 0:
            b.smooth_group()
            q = [d - s + o, d + s + o]
            quad(b, [q[0] + Z * 1.01, q[1] + Z * 1.01, q[1] + Z * 1.50, q[0] + Z * 1.50], GOLD, d)
            for e in (-1, 1):
                quad(b, [d + s * e + o + Z * 1.01, d + s * e - o + Z * 1.01, d + s * e - o + Z * 1.5, d + s * e + o + Z * 1.5], GOLD, s * e)
    sweep(b, circle(.42, 32), [(-.06, 1.50, CREAM), (-.01, 1.50, GOLD), (.02, 1.515, GOLD), (.02, 1.575, GOLD), (.012, 1.585, GOLD),
                               (-.03, 1.585, None)], closed=True)
    cover(b, circle(.42, 32), -.03, 1.585, CREAM)
    b.smooth_group()
    b.lathe([(.05, 1.585), (.035, 1.592), (0, 1.60)], GOLD, 12, flip=True)
    for i in range(3):
        d = direction(i * 120)
        f = Flat(d * .385 + Z * 1.262, UP.cross(d), Z, d)
        e = [(.170 * math.cos(2 * math.pi * j / 28), .222 * math.sin(2 * math.pi * j / 28)) for j in range(28)]
        e.append(e[0])
        sweep(b, e, [(0, -.03, GOLD), (.014, -.03, GOLD), (.014, .016, GOLD), (0, .016, LED), (-.012, .014, None)], f, closed=True)
        cover(b, e, -.012, .014, MIRROR, 1, f)
        cover(b, e, .014, -.03, GOLD, -1, f)


# ================================================================== DETERGENTS
def bracket(b, x, y, s, z, ln, h=.10, t=.004):
    """Triangular shelf arm; s = side (-1 front, 1 rear)."""
    p = [V(0, y, z), V(0, y + s * ln, z), V(0, y + s * ln, z - .018), V(0, y, z - h)]
    for e in (-1, 1):
        fill(b, [q + X * (x + e * t) for q in p], GOLD, X * e)
    quad(b, [p[2] + X * (x - t), p[2] + X * (x + t), p[3] + X * (x + t), p[3] + X * (x - t)], GOLD, -Z)


def heavy_gondola(b):
    """9. 2.5 x 1.0 x 1.8 m, two sides, six tiers a side."""
    W, D = 1.25, .50
    p = rrect(2 * W - .02, 2 * D - .02)
    sweep(b, p, [(-.03, 0, GOLD), (-.03, .06, CREAM), (0, .06, CREAM), (0, .115, GOLD), (.010, .115, GOLD), (.010, .160, GOLD),
                 (-.004, .160, GOLD), (-.004, .155, None)], closed=True)
    cover(b, p, -.004, .155, CREAM)
    cube(b, -W + .03, W - .03, -.025, .025, .155, 1.585, CREAM, ("-z",))
    for x in (-W + .005, -.02, W - .045):
        cube(b, x, x + .04, -.045, .045, .155, 1.80 if abs(x) > .1 else 1.585, GOLD, ("-z",))
    for s in (-1, 1):
        for x0, x1 in ((-W + .047, -.022), (.022, W - .047)):
            path = line(x0, x1, -.025) if s < 0 else [(x1, .025), (x0, .025)]
            for i in range(1, 6):
                z = .155 + i * .252
                d = .40 - (i - 1) * .015
                shelf(b, path, d, z, t=.030, lip=.048, guard=.006)
                for x in (x0 + .012, x1 - .012):
                    bracket(b, x, s * .025, s, z - .030, d * .80)
    light_box(b, -W + .046, W - .046, 1.60, 1.795, 0, t=.07)


def end_cap(b):
    """10. 1.2 x 0.6 x 1.7 m half-round end of an aisle, five tiers stepping back."""
    y, yb = .27, .30

    def half(r, n=18):
        return arc(r, 180, 360, n, 0, y)
    r0 = .57
    p = half(r0)
    sweep(b, p, [(-.03, 0, GOLD), (-.03, .08, CREAM), (0, .08, CREAM), (0, .20, LED), (.018, .20, GOLD), (.018, .270, GOLD), (.006, .270, GOLD),
                 (.006, .245, None)])
    fill(b, [V(x, yy, .245) for x, yy in offset_path(p, -.006)], CREAM, Z)
    for i in range(1, 5):
        z, r = .245 + i * .29, r0 - i * .035
        q = half(r)
        sweep(b, q, [(-.004, z - .034, GOLD), (-.004, z - .050, GOLD), (.012, z - .050, GOLD), (.012, z + .025, GOLD), (0, z + .025, GOLD),
                     (0, z, None)])
        fill(b, [V(x, yy, z) for x, yy in q], CREAM, Z)
        fill(b, [V(x, yy, z - .034) for x, yy in offset_path(q, .004)], CREAM, -Z)
        strip(b, half(r - .05), 0, .022, z - .036)
    # back board with a rounded gold frame
    w, h, c = .585, 1.685, .30
    out = [(w, 0), (w, h - c)] + [(w - c + c * math.cos(math.radians(a)), h - c + c * math.sin(math.radians(a))) for a in range(15, 90, 15)]
    out += [(w - c, h)]
    out = out + [(-x, z) for x, z in reversed(out)]
    f = wall(y)
    fill(b, [V(x, y, z) for x, z in out], CREAM, FRONT)
    fill(b, [V(x, yb - .006, z) for x, z in out], CREAM, Y)
    sweep(b, out, [(0, -.03, GOLD), (.015, -.03, GOLD), (.015, .022, GOLD), (-.022, .022, GOLD), (-.022, 0, None)], f)
    sweep(b, out, [(-.022, -.024, GOLD), (-.022, -.030, GOLD), (0, -.030, None)], f)


def column_island(b):
    """11. 2.2 m round, 1.5 m high, four steps around a fluted column."""
    for r, z0, z1, k, n in ((1.084, 0, .29, .08, 48), (.88, .29, .50, 0, 42), (.67, .50, .69, 0, 36), (.46, .69, .85, 0, 30)):
        tier(b, circle(r, n), z0, z1, kick=k, band=.036, guard=.022)
    r = .250
    b.smooth_group()
    b.lathe([(r + .05, .85), (r + .05, .875), (r + .03, .885), (r + .035, .90), (r + .02, .915), (r, .92)], GOLD, 28, flip=True)
    k, ph = 18, ((0, 0), (.17, .72), (.5, 1.1), (.83, .72))
    cols = [(360 * (i + p) / k, s) for i in range(k) for p, s in ph] + [(360, 0)]
    b.smooth_group()
    b.grid([[polar(a, r - .021 * s * q, z) for a, s in cols] for z, q in ((.92, 0), (.945, 1), (1.275, 1), (1.30, 0))], CREAM, flip=True)
    b.smooth_group()
    b.lathe([(r, 1.30), (r + .014, 1.303), (r + .014, 1.318), (r, 1.322), (r + .002, 1.39), (r + .035, 1.455)], GOLD, 28, flip=True)
    for row, (n, ln, w, off) in enumerate(((14, .085, .088, 0), (14, .130, .070, .5))):
        for i in range(n):
            d = direction(360 * (i + off) / n)
            leaf(b, d * (r + .004 + .002 * row) + Z * 1.320, UP, UP.cross(d), d, ln, w, .014, GOLD, curl=.030, shape=LONG_LIGHT)
    b.smooth_group()
    b.lathe([(r + .02, 1.455), (r + .055, 1.455), (r + .055, 1.492), (r + .047, 1.50)], GOLD, 28, flip=True)
    cover(b, circle(r + .047, 28), 0, 1.50, CREAM)


def wall_shelving(b):
    """12. 3.2 x 0.6 x 2.3 m, five deep shelves between two pilasters."""
    yb, yf, w, z1 = .30, -.19, .28, 2.06
    X1 = 1.514
    xi = X1 - w
    for s in (-1, 1):
        pilaster(b, s * (X1 - w / 2), w, yf + .02, .06, 0, z1, back=yb)
    y0 = yb - .04
    quad(b, [V(-xi, y0, .1), V(xi, y0, .1), V(xi, y0, z1), V(-xi, y0, z1)], CREAM, FRONT)
    quad(b, [V(-X1, yb, 0), V(X1, yb, 0), V(X1, yb, 2.3), V(-X1, yb, 2.3)], CREAM, Y)
    # base deck is the first shelf
    d = y0 - yf
    sweep(b, line(-xi, xi, y0), [(d - .03, 0, GOLD), (d - .03, .08, CREAM), (d, .08, CREAM), (d, .16, GOLD), (d + .012, .16, GOLD),
                                 (d + .012, .206, GOLD), (d, .206, GOLD), (d, .20, CREAM), (0, .20, None)])
    for i in range(1, 5):
        z = .20 + i * .325
        shelf(b, line(-xi, xi, y0), .42, z, t=.034, lip=.050, guard=.006, led=.05, caps=False)
        for x in (-xi / 3, xi / 3):
            bracket(b, x, y0, -1, z - .034, .32)
    for x in (-xi / 3, xi / 3):
        cube(b, x - .015, x + .015, y0 - .014, y0, .20, 1.80, GOLD, ("+y", "-z", "+z"))
    # header light boxes
    cube(b, -xi, xi, yf + .03, y0, 1.80, z1, CREAM, ("+y", "+z", "-x", "+x"))
    strip(b, line(-xi, xi, y0), .05, .072, 1.798)
    for i in range(3):
        x = -xi + (i + .5) * 2 * xi / 3
        light_box(b, x - xi / 3 + .02, x + xi / 3 - .02, 1.825, z1 - .025, yf + .012, t=.036, both=False)
    cornice(b, -X1, X1, yf - .04, yb, z1, 2.30, dentils=True)
    fill(b, [V(-X1, yf - .04, z1), V(X1, yf - .04, z1), V(X1, yf + .03, z1), V(-X1, yf + .03, z1)], CREAM, -Z)


# name, builder, size in the brief (w, d, h)
FIXTURES = [
    ("Fix_01_Curved_Wall_Rack", curved_wall_rack, (4.5, .6, 2.2)),
    ("Fix_02_Stepped_Island", stepped_island, (3.5, 1.8, 1.2)),
    ("Fix_03_Geometric_Gondola", geometric_gondola, (2.2, .8, 1.6)),
    ("Fix_04_Column_Footwear_Rack", column_rack, (1.8, .5, 2.4)),
    ("Fix_05_Backlit_Gondola", backlit_gondola, (2.4, .9, 1.6)),
    ("Fix_06_Fragrance_Island", fragrance_island, (2.8, 1.4, 1.3)),
    ("Fix_07_Arched_Wall_Bay", arched_wall_bay, (4.2, .5, 2.5)),
    ("Fix_08_Tester_Island", tester_island, (2.0, 2.0, 1.6)),
    ("Fix_09_Heavy_Gondola", heavy_gondola, (2.5, 1.0, 1.8)),
    ("Fix_10_End_Cap", end_cap, (1.2, .6, 1.7)),
    ("Fix_11_Column_Island", column_island, (2.2, 2.2, 1.5)),
    ("Fix_12_Wall_Shelving", wall_shelving, (3.2, .6, 2.3)),
]


def main():
    configure(__file__, "Fixtures", pad=.03)
    fixture_materials()
    col = fresh_collection()
    for name, make, size in FIXTURES:
        b = Builder(name)
        make(b)
        o = b.build(col)
        box_ = [[f(v.co[i] for v in o.data.vertices) for i in range(3)] for f in (min, max)]
        o.data.transform(Matrix.Translation((-(box_[0][0] + box_[1][0]) / 2, -(box_[0][1] + box_[1][1]) / 2, -box_[0][2])))
        lo = [min(v.co[i] for v in o.data.vertices) for i in range(3)]
        hi = [max(v.co[i] for v in o.data.vertices) for i in range(3)]
        print("%-28s %s  brief %s  z0 %.3f  centre %.3f %.3f  materials %d" % (
            name, " x ".join("%.2f" % (h - k) for h, k in zip(hi, lo)), size, lo[2], (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2,
            len(o.data.materials)))
    finish(col)


if __name__ == "__main__":
    main()
