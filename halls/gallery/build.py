"""Gallery Hall: elongated neoclassical gallery, 11 x 30 x 6.9 m, with exactly four department portals (two per side).

Build it with:  python showroom.py build gallery
The visitor enters at Blender +Y and looks towards -Y (Unity +Z), so the visitor's left is +X.
Portals: 01 left front, 02 right front, 03 left middle, 04 right middle. The far end is a raised landing under its own vault.
The floor stays empty; only potted plants stand against the walls.
"""
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "common").is_dir())
sys.path.insert(0, str(ROOT / "common"))
from classic_lib import *  # noqa: E402,F403

NAME = "GalleryHall"
HW, HL, HF = 5.5, 14.0, 16.0                      # half width, far wall at -HL, front wall at +HF
ZA = 5.30                                         # ceiling of the side aisles = underside of the entablature
ZS = 6.03                                         # shelf of the hidden light, where the vaults start
NX, CXI, YF, YR, YE = 4.0, 1.9, 15.7, -13.7, -9.0  # nave half width / far bay half width / front, rear edge / nave end
BACK_ = .16                                       # the vaults start this far behind the entablature face
PORTALS = ((1, 8.25), (-1, 8.25), (1, -1.05), (-1, -1.05))           # (side, y); side 1 = visitor's left
OPEN_W, OPEN_H, FRAME = 2.1, 2.95, 2.5            # half opening, opening height, half width of the frame
COL_X, PAIRS, GAP = 5.10, (12.85, 3.60, -5.70), .70  # pairs stand along the walls between the portals, clear of the nave
LAND_Y, LAND_Z, STEPS, TREAD = -9.3, .90, 6, .36
configure(__file__, NAME, pad=.06)

ROOM = [(-HW, -HL), (-HW, HF), (HW, HF), (HW, -HL), (-HW, -HL)]                         # clockwise: d points into the room
EDGE = [(-CXI, YR), (-CXI, YE), (-NX, YE), (-NX, YF), (NX, YF), (NX, YE), (CXI, YE), (CXI, YR), (-CXI, YR)]
SIDE = {1: Plane((HW, 0, 0), (0, -1, 0), Z), -1: Plane((-HW, 0, 0), (0, 1, 0), Z)}     # x runs to the viewer's right
FAR, NEAR = Plane((0, -HL, 0), (-1, 0, 0), Z), Plane((0, HF, 0), (1, 0, 0), Z)
Q = math.pi / 2


# ------------------------------------------------------------------ FLOOR
RUN_IN, RUN_OUT, RUN_Y0, RUN_Y1 = 1.44, 1.80, -6.60, 15.00


def build_floor(col):
    """Cream slabs with a harlequin runner: dark diamonds, a border of small diamonds between two gold lines."""
    b, rng = Builder("Floor", pad=.05), np.random.default_rng(31)
    foot = LAND_Y + STEPS * TREAD
    out = cuts(RUN_OUT, HW, 1.57)
    for xs in (out, [-v for v in out[::-1]]):
        floor_field(b, rng, xs, cuts(LAND_Y, HF, 1.66), 0.0)
    for ys in ([foot - .06, RUN_Y0], [RUN_Y1, HF]):
        floor_field(b, rng, [-RUN_OUT, -.6, .6, RUN_OUT], ys, 0.0)

    def put(pts, mat, turn=0, shift=(0, 0)):
        p = [V(x, y, 0) for x, y in pts]
        b.poly(p, pts, mat, "floor", Z, uv1=[slab_uv(q, turn, shift) for q in p])
    rows, g = 18, .045
    w, h = 2 * RUN_IN / 3, (RUN_Y1 - RUN_Y0) / rows
    for r in range(rows):
        for c in range(3):
            x0, y0 = -RUN_IN + c * w, RUN_Y0 + r * h
            mx, my, x1, y1 = x0 + w / 2, y0 + h / 2, x0 + w, y0 + h
            put([(mx, y0), (x1, my), (mx, y1), (x0, my)], MARBLE_D, float(rng.integers(0, 360)), tuple(rng.uniform(0, 4, 2)))
            for t in ([(x0, y0), (mx, y0), (x0, my)], [(mx, y0), (x1, y0), (x1, my)], [(x1, my), (x1, y1), (mx, y1)],
                      [(mx, y1), (x0, y1), (x0, my)]):
                put(t, MARBLE_F, 0, (.7, .4))
    k = rows * 2
    for s in (-1, 1):
        a, c = sorted((s * RUN_IN, s * RUN_OUT))
        for i in range(k):
            y0, y1 = RUN_Y0 + i * h / 2, RUN_Y0 + (i + 1) * h / 2
            for x0, x1 in ((a, a + g), (c - g, c)):
                put([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], GOLD)
            x0, x1, mx, my, e = a + g, c - g, (a + c) / 2, (y0 + y1) / 2, .088
            d = [(mx, my - e), (mx + e, my), (mx, my + e), (mx - e, my)]
            o = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            put(d, MARBLE_D, 30 * i)
            for j in range(4):
                n = (j + 1) % 4
                put([o[j], o[n], d[j]], MARBLE_F, 0, (s * 2, 0))
                put([o[n], d[n], d[j]], MARBLE_F, 0, (s * 2, 0))
    for y0, y1 in ((RUN_Y0 - g, RUN_Y0), (RUN_Y1, RUN_Y1 + g)):      # gold line across both ends, 4 mm proud
        for x0, x1 in ((-RUN_OUT, 0), (0, RUN_OUT)):
            quad(b, [V(x0, y0, .004), V(x1, y0, .004), V(x1, y1, .004), V(x0, y1, .004)], GOLD, Z)
    b.build(col)
    b = Builder("Floor_Under", pad=.05)                               # closes hairlines between slabs
    quad(b, [V(-HW, LAND_Y - .1, -.02), V(HW, LAND_Y - .1, -.02), V(HW, HF, -.02), V(-HW, HF, -.02)], MARBLE_F, Z)
    b.build(col)


# ------------------------------------------------------------------ LANDING, STAIRS, BALUSTRADES
def flare(y):
    """Half width of the stairs: they open out towards the visitor."""
    t = max(0, min(1, (y - LAND_Y) / (STEPS * TREAD)))
    return 2.25 + .85 * t ** 2.3


def build_landing(col):
    b, rng = Builder("Landing_Stairs", pad=.05), np.random.default_rng(8)
    floor_field(b, rng, cuts(-HW, HW, 1.62), cuts(-HL, LAND_Y, 1.57), LAND_Z)
    top = flare(LAND_Y)
    for s in (-1, 1):
        xs = cuts(*sorted((s * top, s * HW)), 2.2)
        for x0, x1 in zip(xs, xs[1:]):
            quad(b, [V(x0, LAND_Y, 0), V(x1, LAND_Y, 0), V(x1, LAND_Y, LAND_Z), V(x0, LAND_Y, LAND_Z)], MARBLE_L, Y)
            box(b, x0, x1, LAND_Y, LAND_Y + .03, LAND_Z - .07, LAND_Z - .02, GOLD, skip=("-y", "-x", "+x"))
    rise = LAND_Z / STEPS
    for i in range(STEPS):
        y0 = LAND_Y + TREAD * (STEPS - i)
        y1, z0, z1, w0, w1 = y0 - TREAD, rise * i, rise * (i + 1), flare(y0), flare(y0 - TREAD)
        for k in range(3):
            a, c = -1 + 2 * k / 3, -1 + 2 * (k + 1) / 3
            b.smooth_group()
            quad(b, [V(a * w0, y0, z0), V(c * w0, y0, z0), V(c * w0, y0, z1 - .035), V(a * w0, y0, z1 - .035)], MARBLE_W, Y)
            b.smooth_group()                                          # rounded nosing, then the tread
            sec = [(y0, z1 - .035), (y0 + .022, z1 - .028), (y0 + .022, z1 - .008), (y0 + .012, z1)]
            for (p0, q0), (p1, q1) in zip(sec, sec[1:]):
                quad(b, [V(a * w0, p0, q0), V(c * w0, p0, q0), V(c * w0, p1, q1), V(a * w0, p1, q1)], MARBLE_F, V(0, 1, .3 if q1 > z1 - .01 else -.1))
            b.smooth_group()
            tread = [V(a * w0, y0 + .012, z1), V(c * w0, y0 + .012, z1), V(c * w1, y1, z1), V(a * w1, y1, z1)]
            quad(b, tread, MARBLE_F, Z, uv1=[slab_uv(p, 0, (0, .37 * i)) for p in tread])      # each step is one stone
    b.build(col)


BALUSTER = ((.050, 0), (.050, .06), (.026, .10), (.058, .30), (.046, .42), (.024, .62), (.024, .72), (.046, .80), (.046, 1.0))


def balustrade(b, path, foot, curb, spots):
    """Stone balustrade. path = [(x, y)], foot / curb = height of the bottom and top of the base at every point."""
    n = len(path)
    off = {d: offset_path(path, d) for d in (-.13, -.105, -.085, .085, .105, .13)}
    # base, then the handrail: closed sections carried along the path
    P = [[V(*off[d][i], foot[i] if low else curb[i]) for i in range(n)] for d, low in ((-.13, 1), (-.13, 0), (.13, 0), (.13, 1))]
    side = V(P[0][1].y - P[0][0].y, P[0][0].x - P[0][1].x, 0)
    side = side if side.dot(P[0][0] - P[3][0]) > 0 else -side
    b.smooth_group()
    sheet(b, P, MARBLE_L, side)
    R = [[V(*off[d][i], curb[i] + h) for i in range(n)] for d, h in
         ((-.085, .74), (-.105, .77), (-.13, .79), (-.13, .84), (-.085, .89), (.085, .89), (.13, .84), (.13, .79), (.105, .77), (.085, .74), (-.085, .74))]
    b.smooth_group()
    sheet(b, R, MARBLE_L, side - Z * .3)
    run = lengths(path)
    for u in spots:
        i = max(k for k in range(n - 1) if run[k] <= u + 1e-6)
        t = (u - run[i]) / (run[i + 1] - run[i])
        x, y = (path[i][k] + (path[i + 1][k] - path[i][k]) * t for k in (0, 1))
        z = curb[i] + (curb[i + 1] - curb[i]) * t
        b.smooth_group()
        b.lathe([(r, h * .76) for r, h in BALUSTER], MARBLE_L, 7, centre=(x, y, z), flip=True)


def newel(b, x, y, z0, z1, w=.17):
    cube(b, x - w, x + w, y - w, y + w, z0, z1 - .10, MARBLE_L, ("-z",))
    cube(b, x - w - .02, x + w + .02, y - w - .02, y + w + .02, z0, z0 + .10, MARBLE_L, ("-z",))
    cube(b, x - w - .03, x + w + .03, y - w - .03, y + w + .03, z1 - .10, z1, MARBLE_L)
    cube(b, x - w - .012, x + w + .012, y - w - .012, y + w + .012, z1 - .15, z1 - .10, GOLD, ("+z",))


def build_balustrades(col):
    b = Builder("Balustrades", pad=.03)
    y_top, foot = LAND_Y - .14, LAND_Y + STEPS * TREAD
    slope = lambda y: LAND_Z * max(0, min(1, (foot - y) / (STEPS * TREAD)))
    for s in (-1, 1):
        ys = [y_top + (foot + .02 - y_top) * i / 9 for i in range(10)]
        path = [(s * (flare(y) + .02), y) for y in ys]
        total = lengths(path)[-1]
        balustrade(b, path, [0.0] * 10, [slope(y) + .16 for y in ys], [.30 + (total - .60) * i / 8 for i in range(9)])
        newel(b, s * (flare(foot) + .03), foot + .12, 0, 1.16)
        newel(b, s * 2.27, y_top, LAND_Z, LAND_Z + 1.12)
        xs = [2.27, 3.4, 4.45, 5.5, HW]
        balustrade(b, [(s * x, y_top) for x in xs], [LAND_Z] * 5, [LAND_Z + .12] * 5, [.34 + (HW - 2.27 - .50) * i / 15 for i in range(16)])
    b.build(col)


# ------------------------------------------------------------------ WALLS
def at_y(s, *ys):
    """Wall x of the side s for positions along the room."""
    return sorted(-s * y for y in ys)


def build_walls(col):
    orn = Builder("Wall_Corners", pad=.02)
    for tag, s in (("Left", 1), ("Right", -1)):
        b, f = Builder("Wall_" + tag, pad=.06), SIDE[s]
        ys = [HF] + [v for p, y in PORTALS if p == s for v in (y + OPEN_W, y - OPEN_W)] + [LAND_Y]
        for y0, y1, e0, e1 in ((ys[0], ys[1], .45, .95), (ys[2], ys[3], .95, .95), (ys[4], ys[5], .95, .45)):
            a, c = at_y(s, y0, y1)
            p, q = at_y(s, y0 - e0, y1 + e1)
            wall_with_panels(b, orn, f, a, c, 0, ZA, [(p, q, .48, 3.90)], light=True)
        a, c = at_y(s, LAND_Y, -HL)
        p, q = at_y(s, LAND_Y - 1.0, -HL + .55)
        wall_with_panels(b, orn, f, a, c, LAND_Z, ZA, [(p, q, LAND_Z + .45, 3.90)], light=True)
        b.build(col)
    for i, (s, y) in enumerate(PORTALS, 1):                          # wall behind each name: a mesh of its own gets finer light
        b = Builder("Wall_Sign_%02d" % i, pad=.06)
        a, c = at_y(s, y - OPEN_W, y + OPEN_W)
        b.rect(SIDE[s], a, (a + c) / 2, OPEN_H, ZA, MARBLE_W)
        b.rect(SIDE[s], (a + c) / 2, c, OPEN_H, ZA, MARBLE_W)
        b.build(col)

    b = Builder("Wall_Front", pad=.06)                               # behind the visitor: panels and a blind arch, no door
    for x0, x1, ps in ((-HW, -2.1, [(-5.2, -4.45, .48, 3.90), (-4.05, -2.5, .48, 3.90)]), (-2.1, 2.1, []),
                       (2.1, HW, [(2.5, 4.05, .48, 3.90), (4.45, 5.2, .48, 3.90)])):
        wall_with_panels(b, orn, NEAR, x0, x1, 0, ZA, ps, light=True)
    relief_arch(b, Flat((0, HF, 0), X, Z, -Y), 0, 1.45, .32, 2.55, 1.25, fan=False)
    b.build(col)

    b = Builder("Wall_Far", pad=.06)
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.9, s * HW))
        ps = [(*sorted((s * a, s * c)), LAND_Z + .45, 3.90) for a, c in ((2.2, 3.6), (4.1, 5.2))]
        wall_with_panels(b, orn, FAR, x0, x1, LAND_Z, ZA, ps, light=True)
    niche(b)
    b.build(col)
    orn.build(col)


def niche(b, a=1.10, spring=2.72, top=4.0, depth=-.42, n=16):
    """Round-headed niche: the end point of the whole view."""
    f, fl = FAR, Flat((0, -HL, 0), -X, Z, Y)
    arc_ = [(a * math.cos(math.pi * i / n), spring + a * math.sin(math.pi * i / n)) for i in range(n + 1)]
    b.rect(f, -1.9, 1.9, top, ZA, MARBLE_W)
    for x0, x1 in ((-1.9, -a), (a, 1.9)):
        b.rect(f, x0, x1, LAND_Z, spring, MARBLE_W)
        b.rect(f, x0, x1, spring, top, MARBLE_W)
    ch = b.new_chart()
    b.smooth_group()
    for (x0, z0), (x1, z1) in zip(arc_, arc_[1:]):
        q = [(x0, z0), (x1, z1), (x1, top), (x0, top)]
        b.poly([f.p(x, z) for x, z in q], q, MARBLE_W, ch, f.n)
    path = [(a, LAND_Z)] + arc_ + [(-a, LAND_Z)]
    fill(b, [f.p(x, z, depth) for x, z in path], MARBLE_L, f.n)
    b.smooth_group()                                                  # reveal, seen from inside the opening
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        if math.dist((x0, z0), (x1, z1)) > 1e-6:
            quad(b, [f.p(x0, z0), f.p(x1, z1), f.p(x1, z1, depth), f.p(x0, z0, depth)], MARBLE_L,
                 f.p(0, spring if z0 + z1 > 2 * spring else (z0 + z1) / 2) - f.p((x0 + x1) / 2, (z0 + z1) / 2))
    quad(b, [f.p(-a, LAND_Z), f.p(a, LAND_Z), f.p(a, LAND_Z, depth), f.p(-a, LAND_Z, depth)], MARBLE_F, Z)
    path = [p for i, p in enumerate(path) if i == 0 or math.dist(p, path[i - 1]) > 1e-6]
    sweep(b, path, rev([(0, 0, GOLD), (0, .04, GOLD), (.04, .055, MARBLE_L), (.04, .045, MARBLE_L), (.20, .045, GOLD), (.20, .075, GOLD),
                        (.25, .075, GOLD), (.25, 0, None)]), fl)
    inner = [(x * .78, spring + (z - spring) * .78) if z > spring else (x * .78, max(z, LAND_Z + .28)) for x, z in path]
    sweep(b, inner, rev([(0, depth, GOLD), (.006, depth + .014, GOLD), (.026, depth + .014, GOLD), (.032, depth, None)]), fl)
    for i, w in ((-1, 0), (0, 0), (1, 0)):                            # key ornament over the arch
        t = math.radians(90 + 32 * i)
        d = f.x * math.cos(t) + f.z * math.sin(t)
        leaf(b, f.p(0, 3.84, .075), d, f.n.cross(d), f.n, .24, .11, .03, GOLD, shape=LONG_LIGHT)


def build_trims(col):
    b = Builder("Trim_Skirting", pad=.04)
    sec = [(.045, 0), (.045, .17), (.028, .20), (0, .23)]
    for s in (-1, 1):
        ys = [HF] + [v for p, y in PORTALS if p == s for v in (y + FRAME, y - FRAME)] + [LAND_Y]
        for y0, y1 in zip(ys[::2], ys[1::2]):
            path = [(s * HW, y0), (s * HW, y1)]
            moulding(b, path if s > 0 else path[::-1], sec, MARBLE_L)
        path = [(s * HW, LAND_Y), (s * HW, -HL)]
        moulding(b, path if s > 0 else path[::-1], [(d, z + LAND_Z) for d, z in sec], MARBLE_L)
        path = [(s * HW, -HL), (s * 1.36, -HL)]
        moulding(b, path if s > 0 else path[::-1], [(d, z + LAND_Z) for d, z in sec], MARBLE_L)
        path = [(s * 1.72, HF), (s * HW, HF)]
        moulding(b, path if s > 0 else path[::-1], sec, MARBLE_L)
    b.build(col)
    b = Builder("Trim_Cornice", pad=.04)                              # under the aisle ceiling, all round the room
    for pts, mat in (([(0, 4.22), (.02, 4.23), (.02, 4.27), (.008, 4.28)], GOLD), ([(.008, 4.28), (.008, 4.42)], PLASTER),
                     ([(.008, 4.42), (.08, 4.44), (.08, 4.47)], GOLD), ([(.08, 4.47), (.11, 4.52)], PLASTER),
                     ([(.11, 4.52), (.14, 4.53), (.14, ZA)], GOLD)):
        moulding(b, ROOM, pts, mat, True)
    b.build(col)
    b = Builder("Trim_Cornice_Blocks", pad=.02)
    blocks(b, ROOM, 4.30, 4.405, .045, .13, .305, GOLD, .008, .20)
    b.build(col)


# ------------------------------------------------------------------ ENTABLATURE AND VAULTS
def build_entablature(col):
    b, path = Builder("Entablature", pad=.05), loop_points(EDGE, 3.0)
    sweep(b, path, [(0, ZA, GOLD), (.035, ZA, GOLD), (.04, ZA + .07, GOLD), (.015, ZA + .09, MARBLE_L), (.015, 5.695, GOLD), (.05, 5.705, GOLD),
                    (.05, 5.755, GOLD), (.03, 5.765, PLASTER), (.03, 5.915, GOLD), (.17, 5.925, GOLD), (.17, 5.955, PLASTER), (.21, 6.005, PLASTER),
                    (.23, 6.025, GOLD), (.25, 6.035, GOLD), (.25, 6.095, PLASTER), (.20, 6.095, PLASTER), (.20, ZS, PLASTER), (-BACK_, ZS, None)],
          closed=True)
    b.build(col)
    key, blk = Builder("Entablature_Greek_Key", pad=.02), Builder("Entablature_Blocks", pad=.02)
    for p, q in zip(EDGE, EDGE[1:]):
        d = V(q[0] - p[0], q[1] - p[1], 0)
        n = V(d.y, -d.x, 0).normalized()
        meander(key, Flat(V(*p, 0) + n * .015, d.normalized(), Z, n), .06, d.length - .06, 5.45, .043, 1.2)
    key.build(col)
    blocks(blk, EDGE, 5.78, 5.900, .115, .11, .46, GOLD, .03, .12)
    blk.build(col)
    led = Builder("LED_Cove", pad=.02)
    sweep(led, path, [(.10, ZS + .008, LED), (-.08, ZS + .008, None)], closed=True)
    led.build(col)


class Vault:
    """Flat elliptical barrel vault along y. s = distance along the curve from +x to -x, e = depth into the ceiling."""

    def __init__(self, a, rise, z, cols, edge, gap, n=3):
        self.a, self.r, self.z, steps = a, rise, z, 720
        self.th = [math.pi * i / steps for i in range(steps + 1)]
        self.run = lengths([(a * math.cos(t), rise * math.sin(t)) for t in self.th])
        self.length, self.n = self.run[-1], n
        w = (self.length - 2 * edge - (cols - 1) * gap) / cols
        self.cells = [(edge + i * (w + gap), edge + i * (w + gap) + w) for i in range(cols)]
        # every part of the vault bends at the same places, so there are no gaps between ribs, frames, coffers and end walls
        self.ss = sorted({0.0, self.length} | {round(p + (q - p) * j / n, 5) for p, q in self.cells for j in range(n + 1)}
                         | {edge / 3, edge * 2 / 3, self.length - edge / 3, self.length - edge * 2 / 3})

    def angle(self, s):
        return float(np.interp(s, self.run, self.th))

    def normal(self, s):
        t = self.angle(s)
        return V(-math.cos(t) * self.r, 0, -math.sin(t) * self.a).normalized()

    def p(self, s, y, e=0.0):
        t = self.angle(s)
        return V(self.a * math.cos(t), y, self.z + self.r * math.sin(t)) - self.normal(s) * e


COFFER_RINGS = [(0, 0, GOLD), (.028, -.022, GOLD), (.057, 0, PLASTER), (.125, 0, PLASTER), (.150, .085, PLASTER), (.195, .085, GOLD),
                (.219, .066, GOLD), (.244, .085, PLASTER)]
# Each gold line is one flat face. With a ridge in the middle it was two sloping faces of 2-3 cm, one light and one dark: from the
# floor each is about a pixel wide, so the line looked like a twisted rope and crawled when the visitor moved. The baked light
# was made with the ridges, so they still count for the place of every face in the light map.
COFFER_RIDGES = 1, 6


def coffer(b, gold, v, s0, s1, y0, y1, n, k=1.0):
    """Sunk panel on the curve with a gold line outside, another inside and a rosette."""
    rings = [(i * k, e * k, m) for i, e, m in COFFER_RINGS]
    dist = [0.0]
    for p, q in zip(reversed(rings[:-1]), reversed(rings[1:])):
        dist.insert(0, dist[0] + math.hypot(p[0] - q[0], p[1] - q[1]))

    def loop(i):
        ss = [round(s0 + i + (s1 - s0 - 2 * i) * j / n, 5) for j in range(n + 1)]
        return [(s, y0 + i) for s in ss] + [(s, y1 - i) for s in ss[::-1]]
    T = [loop(rings[-1][0] - d) for i, d in enumerate(dist) if i not in COFFER_RIDGES]
    rings = [r for i, r in enumerate(rings) if i not in COFFER_RIDGES]
    L = [[v.p(s, y, e) for s, y in loop(i)] for i, e, _ in rings]
    ch, m = b.new_chart(), 2 * n + 2
    b.smooth_group()
    for q in range(len(rings) - 1):
        for j in range(m):
            i = (j + 1) % m
            mid = ((T[q][j][0] + T[q][i][0]) / 2, 0)
            b.poly([L[q][j], L[q][i], L[q + 1][i], L[q + 1][j]], [T[q][j], T[q][i], T[q + 1][i], T[q + 1][j]], rings[q][2], ch, v.normal(mid[0]))
    for j in range(n):
        i = [j, j + 1, m - 2 - j, m - 1 - j]
        b.poly([L[-1][x] for x in i], [T[-1][x] for x in i], PLASTER, ch, v.normal((T[-1][j][0] + T[-1][j + 1][0]) / 2))
    s, y = (s0 + s1) / 2, (y0 + y1) / 2
    nn = v.normal(s)
    u, o, r = nn.cross(Y), v.p(s, y, rings[-1][1] - .012), min(s1 - s0, y1 - y0) * .5 - .30 * k
    flower(gold, o, u, Y, nn, r, 8, .040, GOLD, boss=0, light=True, shape=PETAL_BLUNT)
    flower(gold, o + nn * .028, u, Y, nn, r * .56, 6, .035, GOLD, boss=.30, turn=.2, light=True, shape=PETAL_INNER_FAR)


def rib(b, gold, v, y0, y1):
    """Raised band across the vault: gold mouldings at the edges and a garland along the middle."""
    ss = v.ss
    for sec, mat, way in (([(y0, 0), (y0, -.06), (y0 + .05, -.085), (y0 + .10, -.06), (y0 + .11, -.045)], GOLD, -Y),
                          ([(y0 + .11, -.045), (y1 - .11, -.045)], PLASTER, -X),
                          ([(y1 - .11, -.045), (y1 - .10, -.06), (y1 - .05, -.085), (y1, -.06), (y1, 0)], GOLD, -X)):
        b.smooth_group()
        sheet(b, [[v.p(s, y, e) for s in ss] for y, e in sec], mat, way)
    mid, k = (y0 + y1) / 2, round(v.length / .24)
    for i in range(k):
        s = v.length * (i + .5) / k
        nn, o = v.normal(s), v.p(s, mid, -.047)
        t = nn.cross(Y)
        for side in (-1, 1):
            d = (t * .80 + Y * side * .60).normalized()
            leaf(gold, o, d, nn.cross(d), nn, .32, .105, .022, GOLD, shape=LEAF_FAR)


def vault_field(b, gold, v, y0, y1, rows, gap, size=1.0, deep=None):
    """Stretch of vault between two ribs with rows of coffers."""
    d = deep or (y1 - y0 - rows * gap) / rows
    side, S, ss = (y1 - y0 - rows * d - (rows - 1) * gap) / 2, v.cells, v.ss
    T = [(y0 + side + i * (d + gap), y0 + side + i * (d + gap) + d) for i in range(rows)]
    ys = sorted({y0, y1} | {t for q in T for t in q})
    b.smooth_group()
    for s0, s1 in zip(ss, ss[1:]):
        for t0, t1 in zip(ys, ys[1:]):
            ms, mt = (s0 + s1) / 2, (t0 + t1) / 2
            if any(a < ms < c for a, c in S) and any(a < mt < c for a, c in T):
                continue
            b.poly([v.p(s0, t0), v.p(s1, t0), v.p(s1, t1), v.p(s0, t1)], [(s0, t0), (s1, t0), (s1, t1), (s0, t1)], PLASTER,
                   "v%d %d %.1f" % (ms // 2.9, (mt - y0) // 2.9, y0), v.normal(ms))
    for a, c in S:
        for t0, t1 in T:
            coffer(b, gold, v, a, c, t0, t1, v.n, size)


MAIN, SMALL = Vault(NX + BACK_, 1.62, ZS, 5, .80, .30), Vault(CXI + BACK_, 1.12, ZS, 3, .50, .22)


def lunette(b, v, y, way, mat, inner=None):
    """End wall under a vault; inner = smaller vault that opens in it."""
    outer = [(v.angle(x), v.p(x, y)) for x in v.ss]
    low = [(inner.angle(x), inner.p(x, y)) for x in inner.ss] if inner else [(t, V(p.x, y, v.z)) for t, p in outer]
    i = j = 0
    b.smooth_group()
    while i < len(outer) - 1 or j < len(low) - 1:                     # zip both curves together
        step = j >= len(low) - 1 or (i < len(outer) - 1 and outer[i + 1][0] <= low[j + 1][0])
        tri = [outer[i][1], low[j][1], outer[i + 1][1] if step else low[j + 1][1]]
        t = outer[i][0]
        i, j = (i + 1, j) if step else (i, j + 1)
        if (tri[1] - tri[0]).cross(tri[2] - tri[0]).length > 1e-7:
            b.poly(tri, [(p.x, p.z) for p in tri], mat, "l%.1f %d" % (y, min(3, t * 4 // math.pi)), Y * way)


def build_vaults(col):
    b, gold = Builder("Vault_Main", pad=.05), Builder("Vault_Rosettes", pad=.02)
    ribs = [(y - .55, y + .55) for y in PAIRS]
    end = YE - BACK_
    for y0, y1 in ribs:
        rib(b, gold, MAIN, y0, y1)
    for y0, y1, rows, deep in ((ribs[0][1], YF + BACK_, 1, 1.72), (ribs[1][1], ribs[0][0], 4, None), (ribs[2][1], ribs[1][0], 4, None), (end, ribs[2][0], 1, 1.72)):
        vault_field(b, gold, MAIN, y0, y1, rows, .30, deep=deep)
    b.build(col)

    b = Builder("Vault_Far", pad=.05)
    vault_field(b, gold, SMALL, YR - BACK_, end, 3, .22, size=.75)
    b.build(col)
    b = Builder("Vault_Ends", pad=.05)
    lunette(b, MAIN, end, 1, PLASTER, SMALL)
    lunette(b, MAIN, YF + BACK_, -1, PLASTER)
    lunette(b, SMALL, YR - BACK_, 1, MARBLE_L)
    b.build(col)
    # carved ends
    f = Flat((0, end, 0), -X, Z, Y)
    outline = lambda v, k, n=32: [(v.a * k * math.cos(math.pi * i / n), v.z + v.r * k * math.sin(math.pi * i / n)) for i in range(n + 1)]
    line = lambda w, h: rev([(0, 0, GOLD), (.008, h, GOLD), (w - .008, h, GOLD), (w, 0, None)])
    sweep(gold, outline(SMALL, 1.015), line(.085, .05), f)
    sweep(gold, outline(SMALL, 1.10), line(.03, .02), f)
    for i in range(-2, 3):                                            # key ornament on top of the opening
        t = math.radians(90 + 30 * i)
        d = f.u * math.cos(t) + f.v * math.sin(t)
        leaf(gold, f.p(0, ZS + SMALL.r + .02, .05), d, f.n.cross(d), f.n, .30 - .05 * abs(i), .10, .03, GOLD, curl=.03, shape=LONG_LIGHT)
    f = Flat((0, YR - BACK_, 0), -X, Z, Y)
    sweep(gold, outline(SMALL, .80), line(.05, .035), f)
    palmette(gold, f, 0, ZS + .10, .66, .02, 88, 11)
    flower(gold, f.p(0, ZS + .12, .05), f.u, f.v, f.n, .15, 8, .04, GOLD, boss=.3, light=True)
    f = Flat((0, YF + BACK_, 0), X, Z, -Y)
    sweep(gold, outline(MAIN, .80), line(.05, .035), f)
    palmette(gold, f, 0, ZS + .10, .90, .02, 88, 11)
    gold.build(col)


def build_aisle_ceiling(col):
    b, down = Builder("Ceiling_Aisles", pad=.05), Builder("Downlights_Aisles", pad=.02)
    holes = [recess(-NX, NX, YE, YF), recess(-CXI, CXI, YR, YE)]
    xs = sorted({-HW, HW} | {v for r in holes for v in (r["x0"], r["x1"])})
    ys = sorted(set(cuts(-HL, HF, 2.8, (YE, YF, YR))))
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if any(r["x0"] < mx < r["x1"] and r["y0"] < my < r["y1"] for r in holes):
                continue
            b.smooth_group()
            quad(b, [V(x0, y0, ZA), V(x1, y0, ZA), V(x1, y1, ZA), V(x0, y1, ZA)], PLASTER, -Z)
    b.build(col)
    spots = [(s * 4.75, y + d) for s in (-1, 1) for y in (8.25, -1.05) for d in (-2.3, 0, 2.3)]
    spots += [(s * x, -11.5) for s in (-1, 1) for x in (3.0, 4.5)]
    for i, (x, y) in enumerate(spots):
        disc_light(down, x, y, ZA, "d%d" % i, light=True)
    down.build(col)


# ------------------------------------------------------------------ COLUMNS
def build_columns(col):
    place(col, fluted_column(col, "Column", 0, ZA, seg=14, lean=True), "Column", [((s * COL_X, y + d * GAP, 0), 0) for y in PAIRS for d in (1, -1) for s in (1, -1)])
    place(col, fluted_column(col, "Column_Landing", LAND_Z, ZA, seg=14, lean=True), "Column_Landing", [((s * x, -9.98, LAND_Z), 0) for x in (2.30, COL_X) for s in (1, -1)])
    b, r, h = Builder("Pilaster", pad=.02), .17, 4.22 - LAND_Z         # half columns on the far wall
    b.smooth_group()
    b.lathe([(r + .10, 0), (r + .10, .12), (r + .07, .14)], MARBLE_L, 9, 90, 270, flip=True)
    base_rings(b, r, .14, 10, 90, 270, .75, light=True)
    shaft(b, .32, h - .38, r, r - .02, 6, 90, 270, light=True)
    capital(b, r - .02, h - .38, .34, 8, 90, 270, 4, False, light=True)
    b.smooth_group()
    b.lathe([(r + .09, h - .05), (r + .12, h - .04), (r + .12, h + .02)], GOLD, 9, 90, 270, flip=True)
    place(col, b.build(col), "Pilaster", [((s * x, -HL, LAND_Z), 0) for x in (1.72, 4.70) for s in (1, -1)])


# ------------------------------------------------------------------ PORTALS (built once, facing +Y; the other three share the meshes)
LOCAL = Plane((0, 0, 0), (-1, 0, 0), Z)
LEAF_D, LEAF_T = -.10, .05


def portal_frame(col):
    b, f, w, h, back = Builder("Portal_Frame", pad=.04), LOCAL, OPEN_W, OPEN_H, -.24
    for a, c, n in (((-w, 0), (-w, h), f.x), ((w, h), (w, 0), -f.x), ((-w, h), (w, h), -Z)):
        b.smooth_group()
        quad(b, [f.p(*a, 0), f.p(*c, 0), f.p(*c, back), f.p(*a, back)], MARBLE_L, n)
    b.smooth_group()
    b.rect(f, -w, 0, 0, h, MARBLE_W, back)
    b.rect(f, 0, w, 0, h, MARBLE_W, back)
    quad(b, [f.p(-w, 0, 0), f.p(w, 0, 0), f.p(w, 0, back), f.p(-w, 0, back)], MARBLE_D, Z)
    b.smooth_group()                                                  # gilded edge round the opening
    first = len(b.verts)
    b.sweep_facet(f, [(-w, 0), (-w, h), (w, h), (w, 0)], [(0, -.03), (0, .055), (.012, .075), (.038, .075), (.05, .055), (.05, .04)], GOLD)
    for v in b.verts[first:]:                                         # 3 mm in front of the marble reveal, moved after its light UVs are set
        p = v + b.origin
        if abs(abs(p.x) - w) < 1e-4:
            v.x -= math.copysign(.003, p.x)
        if abs(p.z - h) < 1e-4:
            v.z -= .003
    for s in (-1, 1):                                                 # marble jambs with a thin gold frame
        a, c = sorted((s * (w + .05), s * FRAME))
        box_on(b, f, a, c, 0, 3.02, 0, .05, MARBLE_L)
        box_on(b, f, a - (.012 if s < 0 else 0), c + (.012 if s > 0 else 0), 0, .20, 0, .075, MARBLE_L)
        q = [(a + .07, .34), (c - .07, .34), (c - .07, 2.90), (a + .07, 2.90), (a + .07, .34)]
        sweep(b, q, [(0, .05, GOLD), (0, .062, GOLD), (-.018, .062, GOLD), (-.018, .05, None)], Flat((0, 0, 0), -X, Z, Y), closed=True)
    box_on(b, f, -FRAME, FRAME, 3.02, 3.44, 0, .06, MARBLE_L)          # lintel with the Greek key
    for z0, z1, d in ((3.02, 3.05, .08), (3.405, 3.44, .09)):
        box_on(b, f, -FRAME - .012, FRAME + .012, z0, z1, 0, d, GOLD)
    meander(b, Flat((0, .06, 0), -X, Z, Y), -FRAME + .42, FRAME - .42, 3.108, .048)
    for s in (-1, 1):
        x = s * (FRAME - .20)
        q = [(x - .14, 3.09), (x + .14, 3.09), (x + .14, 3.37), (x - .14, 3.37), (x - .14, 3.09)]
        sweep(b, q, [(0, .06, GOLD), (0, .074, GOLD), (-.018, .074, GOLD), (-.018, .06, None)], Flat((0, 0, 0), -X, Z, Y), closed=True)
        flower(b, f.p(x, 3.23, .06), f.x, f.z, f.n, .105, 8, .022, GOLD, boss=.3, light=True)
    for z0, z1, e, d in ((3.44, 3.475, .04, .12), (3.475, 3.515, .08, .17), (3.515, 3.55, .10, .20)):   # cornice shelf
        box_on(b, f, -FRAME - e, FRAME + e, z0, z1, 0, d, MARBLE_L)
    fl = Flat((0, 0, 0), -X, Z, Y)
    for s in (-1, 1):                                                 # palmette and scroll at each end of the name
        palmette(b, fl, s * 2.24, 3.60, .46, .012, 72, 7)
        flower(b, f.p(s * 2.24, 3.61, .03), f.x, f.z, f.n, .07, 6, .03, GOLD, boss=.3, light=True)
        o, q = f.p(s * 2.10, 3.60, .012), f.x * -s
        c = o + q * .20 + Z * .055
        ribbon(b, [o, o + q * .09 + Z * -.012] + spiral(c, q, UP, .062, .014, -100, 300, 11), f.n, .034, .022, GOLD)
        leaf(b, o + q * .05, (q + Z * .10).normalized(), f.n.cross((q + Z * .10).normalized()), f.n, .30, .06, .02, GOLD, shape=LONG_LIGHT)
    return b.build(col)


def door_leaf(col, name, side):
    """One wide leaf, two panels across: tall panels above, low ones below, pull handle near the middle. Turns on its outer edge."""
    f, gap = LOCAL, .004
    hinge = f.p(side * OPEN_W, 0, LEAF_D - LEAF_T)
    b = Builder(name, hinge, pad=.04)
    a, c = sorted((side * gap, side * (OPEN_W - gap)))
    z0, z1, m = .008, OPEN_H - gap, (a + c) / 2
    line = [(0, LEAF_D, PLASTER), (.115, LEAF_D, GOLD), (.122, LEAF_D + .014, GOLD), (.146, LEAF_D + .014, GOLD), (.153, LEAF_D, PLASTER),
            (.175, LEAF_D - .012, PLASTER), (.205, LEAF_D - .012, PLASTER), (.235, LEAF_D - .002, PLASTER)]
    b.smooth_group()
    for x0, x1 in ((a, m), (m, c)):
        for e0, e1 in ((z0, .96), (.96, z1)):
            b.panel(f, (x0 + x1) / 2, e0, x1 - x0, e1 - e0, line, PLASTER)
    b.smooth_group()
    b.rect(Plane((0, 0, 0), (1, 0, 0), Z), -c, -a, z0, z1, PLASTER, -(LEAF_D - LEAF_T))      # back of the leaf
    d0, d1 = LEAF_D - LEAF_T, LEAF_D
    for p, q, n in (((a, z0), (a, z1), -f.x), ((c, z0), (c, z1), f.x), ((a, z1), (c, z1), Z), ((a, z0), (c, z0), -Z)):
        b.smooth_group()
        quad(b, [f.p(*p, d0), f.p(*q, d0), f.p(*q, d1), f.p(*p, d1)], PLASTER, n)
    box_on(b, f, m - .005, m + .005, z0, z1, LEAF_D, LEAF_D + .006, GOLD)
    x = side * .075                                                   # tall gold pull
    bar(b, f.p(x, .80, LEAF_D + .075), f.p(x, 2.00, LEAF_D + .075), .021, GOLD, 8)
    for z in (1.06, 1.78):
        bar(b, f.p(x, z, LEAF_D), f.p(x, z, LEAF_D + .075), .010, GOLD, 6)
    for z in (.80, 2.00):
        c_ = f.p(x, z, LEAF_D + .075)
        b.smooth_group()
        b.lathe([(0, -.014), (.027, -.012), (.027, .012), (0, .014)], GOLD, 8, centre=c_, flip=True)
    return b.build(col), hinge


def build_portals(col):
    walls = [((s * HW, y, 0), s * Q) for s, y in PORTALS]
    frame = portal_frame(col)
    place(col, frame, "Portal_Frame", walls)
    for tag, side in (("L", -1), ("R", 1)):
        leaf_, hinge = door_leaf(col, "Door", side)
        spots = []
        for loc, rot in walls:
            c, s = math.cos(rot), math.sin(rot)
            spots.append((V(loc[0] + hinge.x * c - hinge.y * s, loc[1] + hinge.x * s + hinge.y * c, 0), rot))
        leaf_.modifiers.clear()
        for i, (loc, rot) in enumerate(spots, 1):
            if i == 1:
                leaf_.name, leaf_.location, leaf_.rotation_euler = "Door_01_" + tag, loc, (0, 0, rot)
            else:
                instance(col, leaf_, "Door_%02d_%s" % (i, tag), loc, rot)


SIGN_Z, SIGN_HW, SIGN_HH = 3.89, 1.78, .29        # panel between the portal cornice (3.55) and the wall trim (4.22); clear of the scrolls
SIGN_T, RIM_W, RIM_T = .025, .030, .036            # panel thickness, gold frame width and how far it stands off the wall
LINE_IN, LINE_W, LINE_T, NOTCH = .045, .010, .006, .065   # inner gold line: inset, width, relief, size of the notched corners


def sign_border(b, f):
    """Classic inner border: a thin gold line with notched (re-entrant) corners and a small rosette in each notch."""
    a, c, n = SIGN_HW - LINE_IN, SIGN_HH - LINE_IN, NOTCH
    pts = [(-a + n, c), (a - n, c), (a - n, c - n), (a, c - n), (a, -c + n), (a - n, -c + n), (a - n, -c),
           (-a + n, -c), (-a + n, -c + n), (-a, -c + n), (-a, c - n), (-a + n, c - n)]
    h, d0, d1 = LINE_W / 2, SIGN_T, SIGN_T + LINE_T
    for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):                 # each straight run, overlapping at the corners
        box_on(b, f, min(x0, x1) - h, max(x0, x1) + h, min(z0, z1) - h, max(z0, z1) + h, d0, d1, GOLD)
    for sx in (-1, 1):
        for sz in (-1, 1):
            flower(b, f.p(sx * a, sz * c, SIGN_T), f.x, f.z, f.n, .030, 6, .008, GOLD, boss=.3, light=True)


def build_signs(col):
    """Sign_Dept_01 .. 04: gold letters on a matte warm-brown panel with a thin gold frame and a classic inner border,
    one object per name, so a name (panel included) can be hidden or replaced in Unity on its own."""
    for i, (s, y) in enumerate(PORTALS, 1):
        w = SIDE[s]
        o = V(s * HW, y, SIGN_Z)
        f = Plane(o, w.x, Z)
        b = Builder("Sign_Dept_%02d" % i, o, pad=.012)
        box_on(b, f, -SIGN_HW, SIGN_HW, -SIGN_HH, SIGN_HH, 0, SIGN_T, SIGN_PANEL)
        x0, x1, z0, z1 = -SIGN_HW - RIM_W, SIGN_HW + RIM_W, -SIGN_HH - RIM_W, SIGN_HH + RIM_W
        for a, c, d, e in ((x0, x1, z0, -SIGN_HH), (x0, x1, SIGN_HH, z1),            # bottom, top
                           (x0, -SIGN_HW, -SIGN_HH, SIGN_HH), (SIGN_HW, x1, -SIGN_HH, SIGN_HH)):   # left, right
            box_on(b, f, a, c, d, e, 0, RIM_T, GOLD)
        sign_border(b, f)
        letters(b, f, Path(__file__).parent / "signs" / ("Sign_Dept_%02d.json" % i),
                d0=SIGN_T, d1=SIGN_T + .035, glow=0)                              # letters sit on the panel, no backlight
        b.build(col)


# ------------------------------------------------------------------ SCONCES AND PLANTS
def build_sconces(col):
    f, b = FAR, Builder("Sconces", pad=.02)
    for n, cx in enumerate((-3.3, 3.3)):
        z = 2.75
        o = f.p(cx, z, -.02)
        for d, length, width in ((UP, .30, .15), (-UP, .42, .12)):
            leaf(b, o, d, f.x, f.n, length, width, .045, GOLD)
        for k, s in enumerate((-1, 0, 1)):
            r = .22 * s
            pts = [f.p(cx, z - .06, .02), f.p(cx + r * .4, z - .15, .10), f.p(cx + r * .8, z - .13, .15 + .05 * (s == 0)),
                   f.p(cx + r, z - .03, .16 + .06 * (s == 0)), f.p(cx + r, z + .05, .16 + .06 * (s == 0))]
            b.smooth_group()
            tube(b, pts, [.014] * 5, 5, lambda a, t: (a * .2, t * .2), GOLD)
            c = pts[-1]
            b.smooth_group()
            b.lathe([(.012, 0), (.046, .022), (.050, .032), (.020, .040)], GOLD, 10, centre=c, flip=True)
            b.smooth_group()
            b.lathe([(.015, .040), (.015, .16), (0, .162)], PLASTER, 8, centre=c, flip=True)
            b.smooth_group()
            b.lathe([(0, .165), (.018, .195), (.012, .23), (0, .27)], LED, 6, centre=c, flip=True, chart="flame%d%d" % (n, k))
    b.build(col)


def build_plants(col):
    src = cypress(col, "Plant_Cypress", V(0, 0, 0), 3, tall=1.80, wide=.30, count=240, size=1.70, pot_seg=14)
    spots = [((s * 5.1, y, 0), 1.3 * i + (s > 0)) for i, y in enumerate((11.36, 5.06, -4.28)) for s in (1, -1)]
    place(col, src, "Plant_Cypress", spots)
    src = strelitzia(col, "Plant_Leafy", V(0, 0, 0), 9, pot_seg=14)
    place(col, src, "Plant_Leafy", [((s * 4.7, -8.72, 0), .8 * s) for s in (1, -1)])


def main():
    col = fresh_collection()
    make_materials()
    build_floor(col)
    build_landing(col)
    build_balustrades(col)
    build_walls(col)
    build_trims(col)
    build_entablature(col)
    build_vaults(col)
    build_aisle_ceiling(col)
    build_columns(col)
    build_portals(col)
    build_signs(col)
    build_sconces(col)
    build_plants(col)
    finish(col)


if __name__ == "__main__":
    main()
