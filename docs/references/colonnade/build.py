"""Colonnade Hall: empty rectangular neoclassical hall, 20 x 30 x 7 m.

Build it with:  python showroom.py build colonnade
The portal wall is at Blender -Y (Unity +Z).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "common"))
from build_lib import *  # noqa: E402,F403  shared materials, Builder and ornaments

NAME = "ColonnadeHall"
HW, HL = 10.0, 15.0            # half width / half length
ZB, ZT = 6.40, 7.00            # beam underside / coffer top
COL_X, COL_Y = 5.0, (5.5, -0.5, -6.5)
BEAM_Y = (-11.0, -6.5, -0.5, 5.5, 11.5)
LAND_Y, LAND_Z = -11.0, 0.85
STAIR_HW, STEPS, TREAD = 2.0, 5, 0.32
RUN_IN, RUN_OUT, RUN_Y0, RUN_Y1 = 1.45, 1.79, -8.2, 13.2
configure(__file__, NAME)

BACK = Plane((0, -HL, 0), (-1, 0, 0), Z)
FRONT = Plane((0, HL, 0), (1, 0, 0), Z)
LEFT = Plane((-HW, 0, 0), (0, 1, 0), Z)        # wall at -X
RIGHT = Plane((HW, 0, 0), (0, -1, 0), Z)       # wall at +X
CEIL = Plane((0, 0, ZB), (1, 0, 0), (0, -1, 0))


# ------------------------------------------------------------------ FLOOR
def build_floor(col):
    b, rng = Builder("Floor"), np.random.default_rng(11)
    ys = cuts(LAND_Y, HL, 1.65, (RUN_Y0, RUN_Y1))
    band_y = cuts(RUN_Y0, RUN_Y1, 0.42, ys)
    g = 0.045                                      # gold line width
    xs_mid = [-RUN_IN, 0.0, RUN_IN]
    xs_out = cuts(RUN_OUT, HW, 1.65)
    side = {v: band_y for v in (-RUN_OUT, -RUN_IN, RUN_IN, RUN_OUT)}
    for xs in (xs_mid, xs_out, [-v for v in xs_out[::-1]]):
        floor_field(b, rng, [round(v, 4) for v in xs], ys, 0.0, side)

    def q(x0, x1, y0, y1, mat):
        slab(b, [V(x0, y0, 0), V(x1, y0, 0), V(x1, y1, 0), V(x0, y1, 0)], mat, 0, (0, 0))

    for s in (-1, 1):
        a, c = sorted((s * RUN_IN, s * RUN_OUT))
        for y0, y1 in zip(band_y, band_y[1:]):
            q(a, a + g, y0, y1, GOLD)
            q(c - g, c, y0, y1, GOLD)
            mx, my = (a + c) / 2, (y0 + y1) / 2
            r = min(0.095, (y1 - y0) * 0.36)
            x0, x1 = a + g, c - g
            d = [V(mx, my - r, 0), V(mx + r, my, 0), V(mx, my + r, 0), V(mx - r, my, 0)]
            o = [V(x0, y0, 0), V(x1, y0, 0), V(x1, y1, 0), V(x0, y1, 0)]
            slab(b, d, MARBLE_D, 0, (0, 0))
            for k in range(4):
                j = (k + 1) % 4
                for tri in ([o[k], o[j], d[k]], [o[j], d[j], d[k]]):
                    slab(b, tri, MARBLE_F, 0, (s * 2.0, 0))
        for y0, y1 in zip(ys, ys[1:]):             # the floor before and after the runner
            if y1 <= RUN_Y0 + 1e-4 or y0 >= RUN_Y1 - 1e-4:
                q(a, c, y0, y1, MARBLE_F)
    for yy in (RUN_Y0, RUN_Y1):                    # cross lines closing the rectangle
        w = 0.05 if yy == RUN_Y0 else -0.05
        for x0, x1 in ((-RUN_IN, 0.0), (0.0, RUN_IN)):
            slab(b, [V(x0, yy, .0015), V(x1, yy, .0015), V(x1, yy + w, .0015), V(x0, yy + w, .0015)]
                 if w > 0 else
                 [V(x0, yy + w, .0015), V(x1, yy + w, .0015), V(x1, yy, .0015), V(x0, yy, .0015)],
                 GOLD, 0, (0, 0), "cross%d" % (yy > 0))
    b.build(col)


# ------------------------------------------------------------------ LANDING, STAIRS, RAILS
def build_landing(col):
    b, rng = Builder("Landing_Stairs"), np.random.default_rng(5)
    xs = cuts(-HW, HW, 1.65, (-STAIR_HW, STAIR_HW))
    floor_field(b, rng, xs, cuts(-HL, LAND_Y, 1.33), LAND_Z)
    for x0, x1 in zip(xs, xs[1:]):                 # front face of the landing, left and right of the stairs
        if x1 <= -STAIR_HW + 1e-4 or x0 >= STAIR_HW - 1e-4:
            quad(b, [V(x0, LAND_Y, 0), V(x1, LAND_Y, 0), V(x1, LAND_Y, LAND_Z), V(x0, LAND_Y, LAND_Z)],
                 MARBLE_L, Y)
    rise = LAND_Z / STEPS
    steps_x = [v for v in xs if -STAIR_HW - 1e-4 <= v <= STAIR_HW + 1e-4]
    for i in range(STEPS):
        y0 = LAND_Y + TREAD * (STEPS - i)
        y1, z0, z1 = y0 - TREAD, rise * i, rise * (i + 1)
        b.smooth_group()
        for x0, x1 in zip(steps_x, steps_x[1:]):
            quad(b, [V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, z1), V(x0, y0, z1)], MARBLE_W, Y)   # risers one shade darker
            b.smooth_group()
            quad(b, [V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)], MARBLE_F, Z)
            b.smooth_group()
        for x, n in ((-STAIR_HW, -X), (STAIR_HW, X)):
            quad(b, [V(x, y0, 0), V(x, y1, 0), V(x, y1, z1), V(x, y0, z1)], MARBLE_L, n)
    for s in (-1, 1):                              # gold nosing along the landing edge
        a, c = sorted((s * STAIR_HW, s * HW))
        xx = cuts(a, c, 2.7)
        for x0, x1 in zip(xx, xx[1:]):
            box(b, x0, x1, LAND_Y, LAND_Y + 0.035, LAND_Z - 0.06, LAND_Z - 0.01, GOLD,
                skip=("-y", "-x", "+x"))
    b.build(col)


def build_rails(col):
    """One continuous dark-gold handrail per side: floor post, up the stairs, soft turn, along the landing."""
    b = Builder("Rails_Balustrades", pad=0.04)
    y = LAND_Y - 0.12
    H = LAND_Z + 0.945                               # handrail centre on the landing
    R_TURN, R_FOOT = 0.34, 0.20
    for s in (-1, 1):
        x = s * (STAIR_HW - 0.10)
        foot = V(x, LAND_Y + TREAD * STEPS + 0.12, 0.0)
        newel = V(x, foot.y, 0.945)
        corner = V(x, y, H)
        end = V(s * HW, y, H)                        # runs into the side wall
        path = fillet([foot, newel, corner], R_FOOT, 5)[:-1]
        turn = fillet([newel, corner, end], R_TURN, 6)
        rail_tube(b, path + turn[1:], .030, 8, GOLD_DARK)

        # landing: lower rail and balusters, starting where the turn ends
        x0 = x + s * R_TURN
        lo, hi = sorted((x0, s * HW))
        xx = cuts(lo, hi, 2.6)
        for p0, p1 in zip(xx, xx[1:]):
            box(b, p0, p1, y - .022, y + .022, LAND_Z + .10, LAND_Z + .135, GOLD_DARK, skip=("-x", "+x"))
        n = int(abs(s * HW - x0) / 0.12)
        for i in range(n):
            px = x0 + s * 0.12 * i
            r = .022 if i % 16 == 0 else .010        # a few stronger posts
            bar(b, V(px, y, LAND_Z), V(px, y, H), r, GOLD_DARK, 4 if r > .01 else 3)

        # stairs: slim balusters from the treads up to the sloping rail
        top = corner + (newel - corner).normalized() * R_TURN
        low = newel + (corner - newel).normalized() * R_FOOT
        for i in range(8):
            q = low.lerp(top, (i + 0.5) / 8)
            step = max(0, int((LAND_Y + TREAD * STEPS - q.y) / TREAD))
            base = min(LAND_Z, LAND_Z / STEPS * (step + 1))
            bar(b, V(x, q.y, base), q, .010, GOLD_DARK, 3)
    b.build(col)


# ------------------------------------------------------------------ WALLS
LOW, HIGH = (0.48, 2.82), (3.46, 5.70)


def stacked(a, c, floor=0.0):
    return [(a, c, LOW[0] + floor, LOW[1]), (a, c, HIGH[0], HIGH[1])]


def build_walls(col):
    orn = Builder("Orn_Wall_Corners", pad=0.02)
    ys = (-HL, -11.0, -6.5, -0.5, 5.5, 11.5, HL)
    for tag, f, sgn in (("Left", LEFT, 1), ("Right", RIGHT, -1)):
        b = Builder("Wall_" + tag)
        for y0, y1 in zip(ys, ys[1:]):
            a, c = sorted((sgn * y0, sgn * y1))
            landing = y1 <= LAND_Y + 1e-6
            wall_with_panels(b, orn, f, a, c, LAND_Z if landing else 0.0, ZB,
                             stacked(a + 0.70, c - 0.70, LAND_Z if landing else 0.0), light=True)
        b.build(col)
    b = Builder("Wall_Front")
    for a, c in ((-HW, -5.0), (-5.0, 0.0), (0.0, 5.0), (5.0, HW)):
        wall_with_panels(b, orn, FRONT, a, c, 0.0, ZB, stacked(a + 0.6, c - 0.6), light=True)
    b.build(col)

    b = Builder("Wall_Back")
    for s in (-1, 1):
        def seg(a, c, panels):
            lo, hi = sorted((s * a, s * c))
            ps = []
            for p0, p1, z0, z1 in panels:
                q0, q1 = sorted((s * p0, s * p1))
                ps.append((q0, q1, z0, z1))
            wall_with_panels(b, orn, BACK, lo, hi, LAND_Z, ZB, ps, light=True)
        seg(2.30, 5.0, [(2.65, 4.55, 1.30, 5.70)])
        seg(5.0, HW, stacked(5.6, 9.4, LAND_Z))
    # wall behind the portal ornaments (between the door opening and the side bays)
    dw, dt = DOOR_HW, DOOR_TOP
    for a, c, z0, z1 in ((-2.30, -dw, LAND_Z, dt), (-2.30, -dw, dt, ZB), (-dw, dw, dt, ZB),
                         (dw, 2.30, LAND_Z, dt), (dw, 2.30, dt, ZB)):
        b.rect(BACK, a, c, z0, z1, MARBLE_W)
    b.build(col)
    orn.build(col)


def build_trims(col):
    loop = [(-HW, -HL), (-HW, HL), (HW, HL), (HW, -HL), (-HW, -HL)]
    band = [(-5.0, -HL), (-HW, -HL), (-HW, HL), (HW, HL), (HW, -HL), (5.0, -HL)]
    floorline = [(-HW, LAND_Y), (-HW, HL), (HW, HL), (HW, LAND_Y)]

    b = Builder("Trim_Skirting")
    sweep(b, floorline, [(0.045, 0.0), (0.045, 0.17), (0.028, 0.20), (0.0, 0.23)], MARBLE_L, step=5.0)
    b.build(col)

    b = Builder("Trim_Band")                       # dentil band between the two panel rows
    sweep(b, band, [(0.0, 2.97), (0.045, 2.99), (0.045, 3.03), (0.015, 3.04)], GOLD, step=5.0)
    sweep(b, band, [(0.015, 3.04), (0.015, 3.20)], PLASTER, step=5.0)
    sweep(b, band, [(0.015, 3.20), (0.07, 3.22), (0.07, 3.27), (0.0, 3.31)], GOLD, step=5.0)
    b.build(col)

    b = Builder("Trim_Cornice")
    sweep(b, loop, [(0.0, 5.84), (0.03, 5.86), (0.03, 5.92), (0.012, 5.93)], GOLD, True, step=5.0)
    sweep(b, loop, [(0.012, 5.93), (0.012, 6.10)], PLASTER, True, step=5.0)
    sweep(b, loop, [(0.012, 6.10), (0.09, 6.12), (0.09, 6.17)], GOLD, True, step=5.0)
    sweep(b, loop, [(0.09, 6.17), (0.15, 6.26), (0.17, 6.30)], PLASTER, True, step=5.0)
    sweep(b, loop, [(0.17, 6.30), (0.22, 6.32), (0.22, 6.37), (0.20, ZB)], GOLD, True, step=5.0)
    b.build(col)

    b = Builder("Trim_Dentils", pad=0.02)
    dentils(b, band, 3.06, 3.18, 0.05, inset=0.015)
    dentils(b, loop, 5.95, 6.08, 0.06, inset=0.012)
    b.build(col)


# ------------------------------------------------------------------ COLUMNS AND PILASTERS
def column_mesh(col):
    b = Builder("Column_1", pad=0.03)
    square_slab(b, 0.66, 0.0, 0.20, MARBLE_L)
    square_slab(b, 0.62, 0.20, 0.25, MARBLE_L)
    base_rings(b, 0.46, 0.25, 28, 0, 360, 1.15, light=True)
    shaft(b, 0.55, 5.50, 0.45, 0.39, 18, 0, 360, light=True)
    capital(b, 0.39, 5.50, 0.70, 20, 0, 360, 8, True, light=True)
    square_slab(b, 0.57, 6.20, 6.27, GOLD, bottom=True)
    b.smooth_group()
    for h0, h1, z0, z1 in ((0.55, 0.63, 6.27, 6.32), (0.63, 0.63, 6.32, ZB)):
        k0 = [V(-h0, -h0, z0), V(h0, -h0, z0), V(h0, h0, z0), V(-h0, h0, z0)]
        k1 = [V(-h1, -h1, z1), V(h1, -h1, z1), V(h1, h1, z1), V(-h1, h1, z1)]
        for i in range(4):
            j = (i + 1) % 4
            quad(b, [k0[i], k0[j], k1[j], k1[i]], GOLD, V(k0[i].x + k0[j].x, k0[i].y + k0[j].y, -0.02))
    return b.build(col)


def pilaster_mesh(col, name, zfoot):
    """Engaged half column facing +Y, origin on the wall at floor level of its own base."""
    b, h = Builder(name, pad=0.02), 5.84 - zfoot
    r = 0.25
    b.smooth_group()
    b.lathe([(r + .12, 0), (r + .12, .14), (r + .09, .16)], MARBLE_L, 9, 90, 270, flip=True)
    base_rings(b, r, 0.16, 11, 90, 270, 0.85, light=True)
    shaft(b, 0.38, h - 0.46, r, r - 0.025, 6, 90, 270, light=True)
    capital(b, r - 0.025, h - 0.46, 0.40, 8, 90, 270, 4, False, light=True)
    b.smooth_group()
    b.lathe([(r + .135, h - .06), (r + .15, h - .05), (r + .15, h)], GOLD, 9, 90, 270, flip=True)
    ob = b.build(col)
    return ob


def build_columns(col):
    first = column_mesh(col)
    first.modifiers.clear()
    spots = [(s * COL_X, y) for s in (-1, 1) for y in COL_Y]
    first.location = (*spots[0], 0)
    for i, (x, y) in enumerate(spots[1:], 2):
        instance(col, first, "Column_%d" % i, (x, y, 0))

    def place(src, base, locs):
        src.modifiers.clear()
        for i, (loc, rot) in enumerate(locs):
            if i == 0:
                src.location, src.rotation_euler = loc, (0, 0, rot)
            else:
                instance(col, src, "%s_%d" % (base, i + 1), loc, rot)

    q = math.pi / 2
    floor_p = [((-HW, y, 0), -q) for y in (-6.5, -0.5, 5.5, 11.5)] + [((HW, y, 0), q) for y in (-6.5, -0.5, 5.5, 11.5)] \
        + [((x, HL, 0), math.pi) for x in (-5.0, 0.0, 5.0)]
    land_p = [((-HW, -11.0, LAND_Z), -q), ((HW, -11.0, LAND_Z), q),
              ((-5.0, -HL, LAND_Z), 0.0), ((5.0, -HL, LAND_Z), 0.0)]
    place(pilaster_mesh(col, "Pilaster_1", 0.0), "Pilaster", floor_p)
    place(pilaster_mesh(col, "Pilaster_Landing_1", LAND_Z), "Pilaster_Landing", land_p)


# ------------------------------------------------------------------ PORTAL AND SCONCES
DOOR_HW, DOOR_TOP = 1.15, 4.45


def build_portal(col):
    f, b = BACK, Builder("Portal")
    w, top, depth = DOOR_HW, DOOR_TOP, -0.34
    spring, r = 3.30, 0.90                             # arched door head
    # reveal
    for a, c, n in (((-w, LAND_Z), (-w, top), f.x), ((w, top), (w, LAND_Z), -f.x), ((-w, top), (w, top), -Z)):
        b.smooth_group()
        quad(b, [f.p(a[0], a[1], 0), f.p(c[0], c[1], 0), f.p(c[0], c[1], depth), f.p(a[0], a[1], depth)],
             MARBLE_L, n)
    b.smooth_group()
    quad(b, [f.p(-w, LAND_Z, depth), f.p(w, LAND_Z, depth), f.p(w, top, depth), f.p(-w, top, depth)],
         MARBLE_L, f.n)
    quad(b, [f.p(-w, LAND_Z, 0), f.p(w, LAND_Z, 0), f.p(w, LAND_Z, depth), f.p(-w, LAND_Z, depth)],
         MARBLE_D, Z)
    arc = [(-r * math.cos(math.pi * i / 20), spring + r * math.sin(math.pi * i / 20)) for i in range(21)]
    b.smooth_group()
    b.sweep_facet(f, [(-r, LAND_Z)] + arc + [(r, LAND_Z)],
                  [(0.0, depth), (0.0, depth + .025), (0.02, depth + .025), (0.055, depth + .045),
                   (0.09, depth + .025), (0.09, depth)], MARBLE_W)
    b.smooth_group()
    inner = [(x * 0.82, spring + (z - spring) * 0.82) for x, z in arc]
    b.sweep_facet(f, [(-r * .82, LAND_Z + .28)] + inner + [(r * .82, LAND_Z + .28)],
                  [(-0.012, depth), (-0.006, depth + .012), (0.006, depth + .012), (0.012, depth)], GOLD)
    box_on(b, f, -0.012, 0.012, LAND_Z, spring + r * .82, depth, depth + .012, GOLD)
    for s in (-1, 1):
        box_on(b, f, s * .10 - .022, s * .10 + .022, 2.02, 2.30, depth, depth + .06, GOLD)
    # architrave round the opening
    b.smooth_group()
    b.sweep_facet(f, [(-w, LAND_Z), (-w, top), (w, top), (w, LAND_Z)],
                  [(0.0, 0.0), (0.0, 0.03), (0.04, 0.06), (0.12, 0.06), (0.17, 0.09), (0.22, 0.06),
                   (0.22, 0.0)], MARBLE_L)
    # flanking pilasters
    for s in (-1, 1):
        cx = s * 1.68
        box_on(b, f, cx - .23, cx + .23, LAND_Z, LAND_Z + .28, 0, .22, MARBLE_L)
        box_on(b, f, cx - .17, cx + .17, LAND_Z + .28, 4.42, 0, .15, MARBLE_L)
        for k in (-1, 0, 1):
            box_on(b, f, cx + k * .09 - .022, cx + k * .09 + .022, LAND_Z + .50, 4.25, .15, .172, MARBLE_L)
        box_on(b, f, cx - .19, cx + .19, LAND_Z + .28, LAND_Z + .36, .0, .18, GOLD)
        box_on(b, f, cx - .20, cx + .20, 4.42, 4.48, 0, .19, GOLD)
        for i in (-1, 0, 1):
            d = f.n
            leaf(b, f.p(cx + i * .11, 4.48, .16), UP, f.x, d, .22, .12, .025, GOLD, curl=.05)
        box_on(b, f, cx - .24, cx + .24, 4.70, 4.76, 0, .22, GOLD)
        box_on(b, f, cx - .17, cx + .17, 4.48, 4.70, 0, .14, MARBLE_L)
    # entablature
    for z0, z1, hw, d, m in ((4.76, 4.90, 1.98, .20, MARBLE_L), (4.90, 4.94, 2.02, .24, GOLD),
                             (4.94, 5.10, 1.98, .20, MARBLE_L), (5.10, 5.16, 2.14, .34, MARBLE_L),
                             (5.16, 5.20, 2.18, .38, GOLD)):
        box_on(b, f, -hw, hw, z0, z1, 0, d, m)
    for i in range(-11, 12):
        box_on(b, f, i * .165 - .035, i * .165 + .035, 5.02, 5.10, .20, .27, PLASTER)
    # pediment
    hw, z0, apex = 2.18, 5.20, 5.94
    b.smooth_group()
    tri = [f.p(-hw, z0, .14), f.p(hw, z0, .14), f.p(0, apex - .10, .14)]
    b.poly(tri, [(-hw, z0), (hw, z0), (0, apex - .10)], MARBLE_L, b.new_chart(), f.n)
    for p, q in (((-hw, z0), (0, apex)), ((0, apex), (hw, z0))):
        for off, th, d0, d1, m in ((0.0, .11, .14, .34, MARBLE_L), (-0.025, .029, .14, .38, GOLD)):
            b.smooth_group()
            a0, a1 = (p[0], p[1] - off - th), (q[0], q[1] - off - th)
            c0, c1 = (p[0], p[1] - off), (q[0], q[1] - off)
            a0 = (a0[0], max(a0[1], z0))
            a1 = (a1[0], max(a1[1], z0))
            quad(b, [f.p(*a0, d1), f.p(*a1, d1), f.p(*c1, d1), f.p(*c0, d1)], m, f.n)
            quad(b, [f.p(*c0, 0), f.p(*c1, 0), f.p(*c1, d1), f.p(*c0, d1)], m, Z)
            quad(b, [f.p(*a0, d0), f.p(*a1, d0), f.p(*a1, d1), f.p(*a0, d1)], m, -Z)
    b.build(col)


def build_sconces(col):
    f, b = BACK, Builder("Sconces", pad=0.02)
    for n, cx in enumerate((-3.6, 3.6)):
        z = 3.10
        o = f.p(cx, z, -0.02)
        for d, length, width in ((UP, .30, .15), (-UP, .42, .12)):
            leaf(b, o, d, f.x, f.n, length, width, .045, GOLD)
        for s in (-1, 1):
            pts = [f.p(cx, z - .06, .02), f.p(cx + s * .08, z - .17, .09), f.p(cx + s * .18, z - .15, .14),
                   f.p(cx + s * .24, z - .04, .15), f.p(cx + s * .24, z + .06, .15)]
            b.smooth_group()
            tube(b, pts, [.016] * 5, 5, lambda a, t: (a * .2, t * .2), GOLD)
            c = f.p(cx + s * .24, z + .06, .15)
            b.smooth_group()
            b.lathe([(.012, 0), (.050, .022), (.055, .032), (.022, .040)], GOLD, 10, centre=c, flip=True)
            b.smooth_group()
            b.lathe([(.016, .040), (.016, .17), (0, .172)], PLASTER, 8, centre=c, flip=True)
            b.smooth_group()
            b.lathe([(0, .175), (.016, .20), (.010, .23), (0, .26)], LED, 6, centre=c, flip=True,
                    chart="flame%d%d" % (n, s > 0))
    b.build(col)


# ------------------------------------------------------------------ CEILING
def layout_cells():
    """(rect, kind) for every coffer. Kinds: cove, small, aisle."""
    ys = [-HL + 0.40] + list(BEAM_Y) + [HL - 0.40]
    spans = []
    for i, (a, c) in enumerate(zip(ys, ys[1:])):
        spans.append((a + (0.35 if i else 0), c - (0.35 if i < len(ys) - 2 else 0)))
    cells = []
    for y0, y1 in spans:
        mid = (y0 + y1) / 2
        big = any(abs(mid - m) < 0.1 for m in (8.5, 2.5, -3.5))
        cells.append((recess(-2.85, 2.85, y0, y1), "cove" if big else "plain"))
        k = max(2, int(round((y1 - y0) / 1.7)))
        step = (y1 - y0 + 0.2) / k
        for s in (-1, 1):
            a, c = sorted((s * 3.12, s * 4.60))
            for j in range(k):
                cells.append((recess(a, c, y0 + step * j, y0 + step * (j + 1) - 0.2), "small"))
            a, c = sorted((s * 5.40, s * 9.60))
            cells.append((recess(a, c, y0, y1), "aisle"))
    return cells


def build_ceiling(col):
    cells = layout_cells()
    b = Builder("Ceiling_Beams")                 # flat underside of the beam grid
    xs = sorted({-HW, HW} | {v for r, _ in cells for v in (r["x0"], r["x1"])})
    ys = sorted({-HL, HL} | {v for r, _ in cells for v in (r["y0"], r["y1"])})
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if any(r["x0"] < mx < r["x1"] and r["y0"] < my < r["y1"] for r, _ in cells):
                continue
            b.face([V(x0, y0, ZB), V(x0, y1, ZB), V(x1, y1, ZB), V(x1, y0, ZB)],
                   [(x0, y0), (x0, y1), (x1, y1), (x1, y0)], PLASTER, "beams")
    b.build(col)

    cof, gold = Builder("Ceiling_Coffers"), Builder("Ceiling_Ornaments", pad=0.03)
    led, down = Builder("LED_Cove", pad=0.02), Builder("Ceiling_Downlights", pad=0.02)
    n_down = 0
    for r, kind in cells:
        w, h = r["x1"] - r["x0"], r["y1"] - r["y0"]
        cx, cy = (r["x0"] + r["x1"]) / 2, (r["y0"] + r["y1"]) / 2
        rings = COVE if kind == "cove" else COFFER_LIGHT
        if kind == "small":
            rings = [(i * 0.6, d, m) for i, d, m in COFFER_LIGHT]
        cof.panel(CEIL, cx, -r["y1"], w, h, rings, PLASTER)
        top = ZB - rings[-1][1]
        if kind == "cove":
            led.smooth_group()
            flat = Plane((0, 0, ZB + 0.235), (1, 0, 0), (0, 1, 0))       # faces up, on the shelf
            a, c = 0.20, 0.33
            for x0, x1, y0, y1 in ((a, w - a, a, c), (a, w - a, h - c, h - a), (a, c, c, h - c),
                                   (w - c, w - a, c, h - c)):
                quad(led, [flat.p(r["x0"] + x0, r["y0"] + y0), flat.p(r["x0"] + x1, r["y0"] + y0),
                           flat.p(r["x0"] + x1, r["y0"] + y1), flat.p(r["x0"] + x0, r["y0"] + y1)], LED, Z)
            rosette(gold, cx, cy, top, min(w, h) * 0.5 - 1.20, light=True)
            for sx in (-1, 1):                       # small gilded corner motifs
                for sy in (-1, 1):
                    flower(gold, V(cx + sx * (w / 2 - .95), cy + sy * (h / 2 - .95), top - .003), X, -Y, -Z,
                           .17, 6, .02, GOLD, boss=.3, light=True)
        elif kind == "aisle":
            for sx in (-1, 1):
                for sy in (-1, 1):
                    n_down += 1
                    disc_light(down, cx + sx * w * 0.24, cy + sy * h * 0.24, top, "d%d" % n_down, light=True)
            flower(gold, V(cx, cy, top - .003), X, -Y, -Z, .32, 10, .03, GOLD, boss=.3, light=True)
        elif kind == "plain":
            flower(gold, V(cx, cy, top - .003), X, -Y, -Z, .50, 12, .03, GOLD, boss=.3, light=True)
    for y in (11.5, 5.5, -0.5, -6.5):               # downlights on the cross beams, side of the nave
        for x in (-3.9, 3.9):
            n_down += 1
            disc_light(down, x, y, ZB, "d%d" % n_down, light=True)
    for y in BEAM_Y:                                # gold lines along the beams
        for x0, x1 in ((-9.6, -5.4), (-4.6, 4.6), (5.4, 9.6)):
            for dy in (-0.27, 0.27):
                gold.smooth_group()
                for a, c in zip(cuts(x0, x1, 4.6), cuts(x0, x1, 4.6)[1:]):
                    box(gold, a, c, y + dy - .022, y + dy + .022, ZB - .016, ZB, GOLD, skip=("+z", "-x", "+x"))
    ys2 = [-HL + 0.40] + [v for y in BEAM_Y for v in (y - 0.35, y + 0.35)] + [HL - 0.40]
    for x in (-5.0, 5.0):
        for dx in (-0.30, 0.30):
            gold.smooth_group()
            for y0, y1 in zip(ys2[0::2], ys2[1::2]):
                box(gold, x + dx - .028, x + dx + .028, y0, y1, ZB - .016, ZB, GOLD, skip=("+z",))
    for bb in (cof, gold, led, down):
        bb.build(col)


# ------------------------------------------------------------------ MAIN
def main():
    col = fresh_collection()
    make_materials()
    build_floor(col)
    build_landing(col)
    build_rails(col)
    build_walls(col)
    build_trims(col)
    build_columns(col)
    build_portal(col)
    build_sconces(col)
    build_ceiling(col)
    finish(col)


if __name__ == "__main__":
    main()
