"""Rotunda Hall: empty circular hall, 12 m wide, three doors with signs, arches, plants and a dome.

Build it with:  python showroom.py build rotunda
The centre door faces Blender -Y (Unity +Z).
Angles: 0 = centre door, positive = to the right of someone facing that door.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "common"))
from build_lib import *  # noqa: E402,F403  shared materials, Builder and ornaments

# ------------------------------------------------------------------ SETTINGS
NAME = "RotundaHall"
R = 6.0                   # inner radius (12 m diameter)
Z_SOFFIT = 3.55           # wall top / lowest ceiling ring
Z_APEX = 4.50             # dome apex
RING_SEGS = 84            # smoothness of ceiling rings
FLOOR_SEGS = 120          # joints of the floor circles; the small centre circles use 80, a multiple of the 16 star tips
LM_PAD = 0.15             # gap between UV2 islands in metres (3 texels at 20 texels/m)
LM_MAX_STRIP = 3.2        # long strips are cut into islands of this length

A_CENTER, A_STRIP, A_SIDE, A_COL, A_ARCH1, A_ARCH2 = 22.0, 31.0, 75.0, 79.0, 101.5, 124.0
DOOR_W, DOOR_H = 3.96, 2.55
LEAVES = (1.17, 0.81, 0.81, 1.17)     # 4 leaves; handles go on the middle two
FRAME_W = 0.07
Z_CORNICE = 3.36
ARCH_W, ARCH_H, NICHE_D = 1.50, 3.00, 0.26
SPOT_R = 5.12
SPOT_ANGLES = (11, 42, 64, 90, 113, 160)          # mirrored left / right

configure(__file__, NAME, radius=R, pad=LM_PAD, max_strip=LM_MAX_STRIP)

# ------------------------------------------------------------------ PARTS
def leaf_rings():
    """Door leaf: bronze edge, two raised brass lines, sunken moulded centre."""
    M, G = MARBLE_L, GOLD
    return [(0, -0.045, G), (0, -0.004, G), (0.004, 0.003, G), (0.018, 0.003, G), (0.021, 0, M),
            (0.110, 0, G), (0.114, 0.009, G), (0.126, 0.009, G), (0.130, 0, M),
            (0.165, 0, G), (0.168, 0.007, G), (0.176, 0.007, G), (0.179, 0, M),
            (0.205, 0, M), (0.211, -0.010, M), (0.224, -0.013, M), (0.236, -0.024, M)]


def shifted(rings, d):
    return [(i, dd + d, m) for i, dd, m in rings]


# Floor, centre to wall: (outer radius, material, slabs around, first joint angle). 0 slabs = one piece.
FLOOR_STAR = 1.20
FLOOR_RINGS = (
    (1.225, GOLD, 0, 0), (1.40, MARBLE_F, 0, 0), (1.425, GOLD, 0, 0),
    (2.25, MARBLE_F, 12, 0), (2.255, MARBLE_D, 0, 0), (3.125, MARBLE_F, 24, 7.5),
    (3.165, GOLD, 0, 0), (3.60, MARBLE_F, 0, 0), (3.68, GOLD, 0, 0),
    (4.32, MARBLE_F, 24, 0), (4.325, MARBLE_D, 0, 0), (5.00, MARBLE_F, 32, 5.625),
    (5.02, GOLD, 0, 0), (5.16, MARBLE_D, 0, 0), (5.18, GOLD, 0, 0),
    (R + 0.26, MARBLE_F, 32, 0))
JOINT = 0.005             # visible seam between slabs


def build_floor(col):
    b, rng = Builder("Floor"), np.random.default_rng(7)

    def pt(a, r):
        return polar(a % 360, r)

    def tri(pts, mat, turn=0.0, shift=(0.0, 0.0)):
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).z
        if abs(n) < 1e-10:
            return
        if n < 0:
            pts = [pts[0], pts[2], pts[1]]
        b.face(pts, [(p.x, p.y) for p in pts], mat, "floor", uv1=[slab_uv(p, turn, shift) for p in pts])

    def zipper(inner, outer, r0, r1, mat, turn, shift):
        i = k = 0
        while i < len(inner) - 1 or k < len(outer) - 1:
            step_in = k == len(outer) - 1 or (i < len(inner) - 1 and inner[i + 1] < outer[k + 1])
            if step_in:
                tri([pt(inner[i], r0), pt(inner[i + 1], r0), pt(outer[k], r1)], mat, turn, shift)
                i += 1
            else:
                tri([pt(inner[i], r0), pt(outer[k + 1], r1), pt(outer[k], r1)], mat, turn, shift)
                k += 1

    # Every circle gets the joint corners of both neighbours, so there are no cracks.
    radii = [FLOOR_STAR] + [q[0] for q in FLOOR_RINGS]
    circle = [set(np.round(np.arange(0, 360, 360 / (FLOOR_SEGS if r > 2 else 80)), 6)) for r in radii]
    pieces = []
    for n, (r1, mat, count, first) in enumerate(FLOOR_RINGS):
        r0, spans = radii[n], []
        if count:
            half = math.degrees(JOINT / 2 / ((r0 + r1) / 2))
            joints = [first + 360 * i / count for i in range(count)]
            for a, c in zip(joints, joints[1:] + [joints[0] + 360]):
                spans += [(a - half, a + half, MARBLE_D), (a + half, c - half, mat)]
        else:
            spans = [(0, 360, mat)]
        for a, c, m in spans:
            if c - a < 360:
                for q in (a, c):
                    circle[n].add(round(q % 360, 6))
                    circle[n + 1].add(round(q % 360, 6))
        pieces.append(spans)

    def arc(n, a, c):
        pts = sorted({round(q + t, 6) for q in circle[n] for t in (-360, 0, 360) if a - 1e-5 <= q + t <= c + 1e-5})
        return pts
    for n, spans in enumerate(pieces):
        for a, c, m in spans:
            slab = len(spans) > 1
            turn = float(rng.uniform(0, 360)) if slab else 0.0
            shift = tuple(rng.uniform(0, 5, 2)) if slab else (0.0, 0.0)
            zipper(arc(n, a, c), arc(n + 1, a, c), radii[n], radii[n + 1], m, turn, shift)

    # Centre: a 16-point compass star, half marble and half brass, on dark marble.
    valley, small, z = 0.36, 0.80, Vector((0, 0, 0))
    for i in range(16):
        a, tip = i * 22.5, FLOOR_STAR if i % 2 == 0 else small
        lo, hi, p = pt(a - 11.25, valley), pt(a + 11.25, valley), pt(a, tip)
        tri([z, lo, p], MARBLE_F, a, (i * 0.37, i * 0.61))
        tri([z, p, hi], GOLD, a)
        for side in (-1, 1):                               # dark field between two tips
            v = pt(a + side * 11.25, valley)
            if i % 2:
                tri([v, p, pt(a, FLOOR_STAR)], MARBLE_D)
        fan = arc(0, a, a + 22.5)
        for q0, q1 in zip(fan, fan[1:]):
            tri([hi, pt(q0, FLOOR_STAR), pt(q1, FLOOR_STAR)], MARBLE_D)
    b.smooth_group()                                       # brass boss in the middle
    b.lathe([(0, .003), (.085, .003), (.092, 0)], GOLD, 32, planar=True, chart="boss")
    # Dark lozenges in the band between the two brass rings.
    b.smooth_group()
    for i in range(32):
        a, m = i * 11.25, 3.3825
        q = [pt(a - 2.7, m), pt(a, m - 0.13), pt(a + 2.7, m), pt(a, m + 0.13)]
        q = [v + Vector((0, 0, .0012)) for v in q]
        b.face(q, [(v.x, v.y) for v in q], MARBLE_D, "loz%d" % i)
    b.build(col)


def build_handle(b, f, x, d):
    """Vertical brass pull bar with two standoffs."""
    b.smooth_group()
    rad, z0, z1, n, dd = 0.015, 0.70, 1.50, 9, d + 0.065
    prof = [(0, z0), (rad * 0.7, z0), (rad, z0 + 0.005), (rad, z1 - 0.005), (rad * 0.7, z1), (0, z1)]
    ang = [2 * math.pi * i / n for i in range(n + 1)]
    b.grid([[f.p(x + r * math.cos(a), z, dd - r * math.sin(a)) for a in ang] for r, z in prof], GOLD)
    for z in (z0 + 0.10, z1 - 0.10):
        b.grid([[f.p(x + 0.010 * math.cos(a), z + 0.010 * math.sin(a), e) for a in ang]
                for e in (d, dd)], GOLD)


def build_door_wall(col, tag, a0, a1):
    f = Facet(a0, a1)
    hw, ow, top = f.w / 2, DOOR_W / 2, DOOR_H + FRAME_W
    b = Builder("Wall_" + tag)
    b.rect(f, -hw, -ow - FRAME_W, 0, top, MARBLE_W)
    b.rect(f, ow + FRAME_W, hw, 0, top, MARBLE_W)
    # Header with a clean recessed field for the sign.
    b.panel(f, 0, top, f.w, Z_SOFFIT - top,
            [(0, 0, MARBLE_W), (0.05, 0, MARBLE_W), (0.075, -0.025, MARBLE_W)], MARBLE_W)
    b.smooth_group()
    b.sweep_facet(f, [(-ow, 0), (-ow, DOOR_H), (ow, DOOR_H), (ow, 0)],
                  [(0, -0.10), (0, 0.026), (0.006, 0.034), (0.034, 0.034), (0.040, 0.022),
                   (0.064, 0.022), (FRAME_W, 0.012), (FRAME_W, 0)], GOLD)
    b.rect(f, -ow, ow, 0, DOOR_H, GOLD, d=-0.10)          # blocks light behind leaf gaps
    b.build(col)

    x, depth, gap = -ow, -0.060, 0.004
    for i, w in enumerate(LEAVES):
        hinge = x if i in (0, 1) else x + w                # pivot on the hinge side
        leaf = Builder("Door_%s_Leaf_%d" % (tag, i + 1), f.p(hinge, 0, depth))
        leaf.panel(f, x + w / 2, 0.008, w - gap, DOOR_H - 0.012, shifted(leaf_rings(), depth), MARBLE_L)
        if i in (1, 2):
            build_handle(leaf, f, x + (w - 0.055 if i == 1 else 0.055), depth)
        leaf.build(col)
        x += w
    # Empty sign anchor: place TextMeshPro / a texture here in Unity.
    anchor = bpy.data.objects.new(SIGN_ANCHORS[tag], None)
    anchor.empty_display_type, anchor.empty_display_size = 'PLAIN_AXES', 0.25
    anchor.location = f.p(0, 3.03, 0.03)
    col.objects.link(anchor)


SIGN_ANCHORS = {"Left": "Anchor_Sign_Left", "Center": "Anchor_Sign_Center",
                "Right": "Anchor_Sign_Right"}      # Left = sneakers, Right = women's bags


def build_arches(col, tag, spans):
    b = Builder("Wall_Arches_" + tag)
    w, spring, n = ARCH_W / 2, ARCH_H - ARCH_W / 2, 20
    arc = [(-w * math.cos(math.pi * i / n), spring + w * math.sin(math.pi * i / n)) for i in range(n + 1)]
    path = [(-w, 0)] + arc + [(w, 0)]
    for a0, a1 in spans:
        f = Facet(a0, a1)
        hw, off = f.w / 2, (f.u0, 0)
        b.smooth_group()
        ch = b.new_chart()                                 # wall face with an arched hole

        def flat(rows, d, chart, mat=MARBLE_W):
            b.grid([[f.p(x, z, d) for x, z in r] for r in rows], mat, uv=rows, chart=chart, off=off)
        for x0, x1 in ((-hw, -w), (w, hw)):
            flat([[(x0, z), (x1, z)] for z in (0, spring, Z_SOFFIT)], 0, ch)
        flat([arc, [(x, Z_SOFFIT) for x, _ in arc]], 0, ch)
        half = n // 2                                      # niche back
        rows = [[(-w, 0), (w, 0)]] + [[arc[i], arc[n - i]] for i in range(half + 1)]
        flat(rows, -NICHE_D, b.new_chart(), MARBLE_L)
        b.smooth_group()
        b.sweep_facet(f, path, [(0, -NICHE_D), (0, -0.03)], MARBLE_L)
        b.smooth_group()
        b.sweep_facet(f, path, [(0, -0.03), (0, 0.020), (0.006, 0.026), (0.030, 0.026),
                                (0.036, 0.016), (0.054, 0.016), (0.060, 0.010), (0.060, 0)], GOLD)
    b.build(col)


def build_plain_walls(col):
    b = Builder("Wall_Plain")
    for a0, a1 in ((A_CENTER, A_STRIP), (A_SIDE, A_COL)):
        for f in (Facet(a0, a1), Facet(-a1, -a0)):
            b.smooth_group()
            b.rect(f, -f.w / 2, f.w / 2, 0, Z_SOFFIT, MARBLE_W)
    b.build(col)
    # Rear wall (not visible in the reference): closed, six panelled bays.
    b = Builder("Wall_Rear")
    for f in rear_facets():
        b.smooth_group()
        hw, m, z0, z1 = f.w / 2, 0.16, 0.38, 3.14
        b.rect(f, -hw, -hw + m, 0, Z_SOFFIT, MARBLE_W)
        b.rect(f, hw - m, hw, 0, Z_SOFFIT, MARBLE_W)
        b.rect(f, -hw + m, hw - m, 0, z0, MARBLE_W)
        b.rect(f, -hw + m, hw - m, z1, Z_SOFFIT, MARBLE_W)
        b.panel(f, 0, z0, f.w - 2 * m, z1 - z0,
                [(0, 0, GOLD), (0.004, 0.010, GOLD), (0.024, 0.010, GOLD), (0.028, 0, MARBLE_W),
                 (0.070, 0, GOLD), (0.073, 0.007, GOLD), (0.083, 0.007, GOLD), (0.086, 0, MARBLE_W),
                 (0.120, 0, MARBLE_W), (0.135, -0.015, MARBLE_W)], MARBLE_W)
    b.build(col)


REAR_BAYS = 6


def rear_angles():
    span = 360 - 2 * A_ARCH2
    return [A_ARCH2 + span * i / REAR_BAYS for i in range(REAR_BAYS + 1)]


def rear_facets():
    a = rear_angles()
    return [Facet(p, q) for p, q in zip(a, a[1:])]


def build_trims(col):
    pos = [A_CENTER, A_STRIP, A_SIDE, A_COL, A_ARCH1, A_ARCH2]
    ring = [-a for a in reversed(pos)] + pos + rear_angles()[1:]          # -124 .. 236 (closed)
    b = Builder("Trim_Cornice")
    b.sweep_plan([polar(a, R) for a in ring],
                 [(0, 3.36), (0.018, 3.362), (0.024, 3.368), (0.024, 3.400), (0.034, 3.410),
                  (0.040, 3.440), (0.056, 3.468), (0.080, 3.485), (0.092, 3.490), (0.098, 3.496),
                  (0.098, 3.530), (0.104, 3.536), (0.104, Z_SOFFIT)], GOLD, closed=True)
    b.build(col)

    # Skirting runs between the openings.
    def at(a0, a1, x):
        return Facet(a0, a1).p(x, 0)
    d, a = DOOR_W / 2 + FRAME_W, ARCH_W / 2 + 0.06
    runs = []
    right = [
        [at(-A_CENTER, A_CENTER, d), polar(A_CENTER, R), polar(A_STRIP, R), at(A_STRIP, A_SIDE, -d)],
        [at(A_STRIP, A_SIDE, d), polar(A_SIDE, R), polar(A_COL, R), at(A_COL, A_ARCH1, -a)],
        [at(A_COL, A_ARCH1, a), polar(A_ARCH1, R), at(A_ARCH1, A_ARCH2, -a)]]
    for run in right:
        runs += [run, [Vector((-p.x, p.y, 0)) for p in reversed(run)]]
    runs.append([at(A_ARCH1, A_ARCH2, a)] + [polar(x, R) for x in rear_angles()]
                + [at(-A_ARCH2, -A_ARCH1, -a)])
    b = Builder("Trim_Skirting")
    for run in runs:
        b.smooth_group()
        b.sweep_plan(run, [(0.022, 0), (0.022, 0.095), (0.016, 0.103), (0.012, 0.125),
                           (0.007, 0.132), (0, 0.132)], GOLD)
    b.build(col)


def build_fluted_column(col, name, a):
    c, rad, arc = polar(a, R - 0.10), 0.20, 130.0
    a0, a1 = a + 180 - arc, a + 180 + arc                 # only the side facing the room
    b = Builder(name, c)
    z0, z1, flutes, depth = 0.24, 3.06, 16, 0.020
    phase = (0.10, 0.28, 0.50, 0.72, 0.90)                # the flat rib between two flutes is one strip
    shape = [0 if p in (0.10, 0.90) else math.sqrt(1 - ((p - 0.5) / 0.40) ** 2) for p in phase]
    cols = [(a0, 0)] + [(a0 + (a1 - a0) * (i + p) / flutes, s) for i in range(flutes) for p, s in zip(phase, shape)]
    cols.append((a1, 0))
    end = [(0, 0.0), (0.05, 0.0), (0.085, 1.0)]
    rows = [(z0 + h, s) for h, s in end] + [(z1 - h, s) for h, s in reversed(end)]
    b.grid([[c + polar(t, rad - depth * s * k, z) for t, k in cols] for z, s in rows], MARBLE_L, flip=True)
    b.smooth_group()
    b.lathe([(rad, 3.26), (rad, 3.37)], MARBLE_L, 26, a0, a1, c, flip=True)
    e = rad
    b.smooth_group()                                       # base
    b.lathe([(e + .070, 0), (e + .070, .076), (e + .048, .080), (e + .058, .093), (e + .058, .119), (e + .044, .132),
             (e + .022, .150), (e + .021, .178), (e + .035, .200), (e + .035, .216), (e + .018, .234),
             (e - .01, .240)], GOLD, 26, a0, a1, c, flip=True)
    b.smooth_group()                                       # capital
    b.lathe([(e - .01, 3.05), (e + .008, 3.05), (e + .022, 3.063), (e + .022, 3.077), (e + .010, 3.088),
             (e + .010, 3.200), (e + .027, 3.222), (e + .027, 3.240), (e + .010, 3.262),
             (e - .01, 3.262)], GOLD, 26, a0, a1, c, flip=True)
    for i in range(11):                                    # leaves around the capital
        t = a + 180 - 115 + 23 * i
        n_ = direction(t)
        leaf(b, c + n_ * (e + .008) + Vector((0, 0, 3.085)), UP, UP.cross(n_), n_, .150, .090, .014, GOLD,
             curl=.045, shape=LONG_SOFT)
    b.smooth_group()                                       # abacus, meets the cornice
    b.lathe([(e, 3.36), (e + .024, 3.366), (e + .024, 3.400), (e + .038, 3.425), (e + .056, 3.468),
             (e + .078, 3.492), (e + .078, Z_SOFFIT)], GOLD, 26, a0, a1, c, flip=True)
    b.build(col)


def build_large_column(col, name, a):
    c, r, n = polar(a, 5.33), 0.38, 40
    b = Builder(name, c)

    def ring(z, h, out):                                   # bevelled brass band
        b.smooth_group()
        b.lathe([(r - .005, z), (r + out - .005, z), (r + out, z + .005), (r + out, z + h - .005),
                 (r + out - .005, z + h), (r - .005, z + h)], GOLD, n, centre=c, flip=True)
    b.lathe([(r, 0.16), (r, 3.44)], MARBLE_L, n, centre=c, flip=True)
    ring(0.0, 0.17, 0.045)
    ring(0.52, 0.07, 0.016)
    ring(3.02, 0.05, 0.014)
    b.smooth_group()                                       # plaster saucer hiding an LED ring
    b.lathe([(r, 3.42), (r + .12, 3.42), (r + .125, 3.425), (r + .125, 3.475), (r + .12, 3.48),
             (r + .10, 3.48), (r + .10, 3.445), (r, 3.445), (r, Z_SOFFIT)], PLASTER, n, centre=c, flip=True)
    b.smooth_group()
    b.lathe([(r + .085, 3.45), (r + .015, 3.45)], LED, n, centre=c, flip=True)
    b.build(col)


def build_ceiling(col):
    """Three stepped rings with hidden LED coves, gold mouldings and a gold dome."""
    def cove(r_lip, z, z_up, back):
        """Rounded lip, trough, then a curved throw up to the next ring."""
        wall, q = r_lip + back, 0.12
        pts = [(r_lip + .012, z), (r_lip, z + .012), (r_lip, z + .12), (r_lip + .05, z + .12), (r_lip + .05, z + .05),
               (wall, z + .05)]                            # the top of the lip is above eye level: no bevels there
        return pts + [(wall - q + q * math.cos(t), z_up - q + q * math.sin(t))
                      for t in (math.pi / 2 * i / 4 for i in range(5))]
    z1, z2, z3 = Z_SOFFIT, 3.80, 4.05
    r1, r2, r3 = 4.75, 3.55, 2.55
    b = Builder("Ceiling_Plaster")
    b.lathe([(R + .12, z1), (5.4, z1)] + cove(r1, z1, z2, 0.32), PLASTER, RING_SEGS)
    b.lathe([(r1 + .20, z2), (4.3, z2)] + cove(r2, z2, z3, 0.32), PLASTER, RING_SEGS)
    b.lathe([(r2 + .20, z3), (3.1, z3)] + cove(r3, z3, z3 + 0.17, 0.32)[:6] + [(r3 + .32, 4.17)],
            PLASTER, RING_SEGS)
    b.build(col)

    b = Builder("Ceiling_Gold_Rings")
    for rc, z, s in ((r2 + .055, z2, .065), (r3 + .050, z3, .058)):       # big half-round mouldings
        b.smooth_group()
        b.lathe([(rc + s + .012, z), (rc + s + .012, z - .008), (rc + s, z - .012)]
                + [(rc + s * math.cos(t), z - .012 - s * math.sin(t))
                   for t in (math.pi * i / 7 for i in range(1, 7))]
                + [(rc - s, z - .012), (rc - s, z + .03)], GOLD, RING_SEGS)
    for rc, z, w in ((4.78, z1, .022), (4.22, z2, .045), (3.02, z3, .040)):   # flat inlay rings
        b.smooth_group()
        b.lathe([(rc + w / 2, z), (rc + w / 2 - .003, z - .007), (rc - w / 2 + .003, z - .007),
                 (rc - w / 2, z)], GOLD, RING_SEGS)
    b.build(col)

    for i, (r, z) in enumerate(((r1, z1), (r2, z2), (r3, z3)), 1):
        b = Builder("LED_Cove_%d" % i)
        b.lathe([(r + .08, z + .056), (r + .20, z + .056)], LED, RING_SEGS)
        b.build(col)


def build_spots(col):
    b, z = Builder("Ceiling_Spot_Trims"), Z_SOFFIT
    angles = sorted([-a for a in SPOT_ANGLES] + list(SPOT_ANGLES))
    for i, a in enumerate(angles, 1):
        c = polar(a, SPOT_R)
        b.smooth_group()
        b.lathe([(.064, z), (.060, z - .008), (.048, z - .010), (.042, z - .004)], GOLD, 14, centre=c)
        b.smooth_group()
        lens = [c + polar(360 * k / 14, .042, z - .004) for k in range(14)]
        b.poly(lens, [(p.x, p.y) for p in lens], LED, "led%d" % i, DOWN)
        e = bpy.data.objects.new("SpotAnchor_%02d" % i, None)
        e.empty_display_type, e.empty_display_size = 'CONE', 0.12
        e.location = c + Vector((0, 0, z - 0.03))
        col.objects.link(e)
    b.build(col)


# ------------------------------------------------------------------ ORNAMENT
DOME_R, DOME_Z = 2.87, 4.17
DOME_K = (DOME_R ** 2 + (Z_APEX - DOME_Z) ** 2) / (2 * (Z_APEX - DOME_Z))
DOME_ARC = 3              # straight pieces per bay; rows and rings must agree or they would leave gaps
DOME_ROWS = ((2.70, 1.98, 1.0, DOME_ARC), (1.98, 1.36, 0.85, DOME_ARC), (1.36, 0.86, 0.62, DOME_ARC))   # r out, r in, scale, arc steps
DOME_BAYS = 16


def dome_point(a, r, e=0.0):
    """Point on the dome; e > 0 goes deeper into the ceiling, e < 0 stands proud."""
    c = Vector((0, 0, Z_APEX - DOME_K))
    p = polar(a, r, Z_APEX - DOME_K + math.sqrt(DOME_K ** 2 - r * r))
    return c + (p - c).normalized() * (DOME_K + e)


def build_dome(col):
    """Coffered dome: cream ribs, brass beads, gold leaf fields."""
    b, s = Builder("Ceiling_Dome"), 0.5

    def put(pts, mat):
        b.poly(pts, [(p.x, p.y) for p in pts], mat, "dome", DOWN, [(p.x * s, p.y * s) for p in pts])

    def ring(r0, r1, e0, e1, mat, seg=DOME_BAYS * DOME_ARC):
        for i in range(seg):
            a0, a1 = 360 * i / seg, 360 * (i + 1) / seg
            put([dome_point(a0, r0, e0), dome_point(a1, r0, e0), dome_point(a1, r1, e1), dome_point(a0, r1, e1)], mat)
    # Outer border and the frame around the centre rose.
    ring(DOME_R, 2.70, 0, 0, PLASTER)
    prof = [(.86, 0), (.845, -.014), (.815, -.020), (.785, -.014), (.77, 0), (.755, .02)]
    for (r0, e0), (r1, e1) in zip(prof, prof[1:]):
        ring(r0, r1, e0, e1, GOLD)
    ring(.755, 0, .02, .02, PLASTER)
    steps = [(0, 0, PLASTER), (.040, 0, GOLD), (.046, -.011, GOLD), (.060, -.011, GOLD), (.066, 0, PLASTER),
             (.082, 0, PLASTER), (.104, .048, PLASTER), (.130, .048, GOLD), (.142, .062, GOLD)]
    for r_out, r_in, k, n in DOME_ROWS:
        for i in range(DOME_BAYS):
            a0, a1 = 360 * i / DOME_BAYS, 360 * (i + 1) / DOME_BAYS

            def loop(d, e):
                pts = []
                for r, rev in ((r_out - d, False), (r_in + d, True)):
                    g = math.degrees(d / r)
                    arc = [dome_point(a0 + g + (a1 - a0 - 2 * g) * j / n, r, e) for j in range(n + 1)]
                    pts += arc[::-1] if rev else arc
                return pts
            loops = [loop(d * k, e * k) for d, e, _ in steps]
            m = len(loops[0])
            for q, (l0, l1) in enumerate(zip(loops, loops[1:])):
                for j in range(m):
                    put([l0[j], l0[(j + 1) % m], l1[(j + 1) % m], l1[j]], steps[q][2])
            last = loops[-1]
            for j in range(n):                             # gold field
                put([last[j], last[j + 1], last[m - 2 - j], last[m - 1 - j]], GOLD)
    b.build(col)

    b = Builder("Orn_Dome_Roses", pad=0.05)
    for (r_out, r_in, k, _), size in zip(DOME_ROWS[:2], (0.150, 0.105)):
        for i in range(DOME_BAYS):
            a, r = 360 * (i + .5) / DOME_BAYS, (r_out + r_in) / 2
            o, o2 = dome_point(a, r, .060 * k), dome_point(a, r + .01, .060 * k)
            u = (o2 - o).normalized()
            n = (Vector((0, 0, Z_APEX - DOME_K)) - o).normalized()
            flower(b, o, u, n.cross(u), n, size, 8, .024, PLASTER, light=True)
    o, x, y = Vector((0, 0, dome_point(0, 0, .02).z)), Vector((1, 0, 0)), Vector((0, 1, 0))
    for count, r0, ln, wd, h, lift, mat, turn in (
            (16, .32, .385, .172, .030, .000, GOLD, 0), (16, .24, .32, .135, .032, .014, PLASTER, 11.25),
            (8, .10, .30, .205, .036, .032, GOLD, 0), (8, .03, .20, .140, .034, .050, PLASTER, 22.5)):
        for i in range(count):
            a = math.radians(turn + 360 * i / count)
            d = x * math.cos(a) + y * math.sin(a)
            leaf(b, o + d * r0, d, DOWN.cross(d), DOWN, ln, wd, h, mat, curl=.02, lift=lift, shape=LONG_SOFT)
    b.smooth_group()
    zc = o.z
    b.lathe([(.085, zc - .05), (.085, zc - .066), (.070, zc - .090), (.040, zc - .106), (0, zc - .112)], GOLD, 20,
            planar=True, chart="boss")
    b.build(col)


def build_garland(col):
    """Brass laurel ring on the middle ceiling step."""
    b, r, z, n = Builder("Orn_Ceiling_Garland", pad=0.05), 3.94, 3.80, 64
    b.lathe([(r + .007, z - .001), (r, z - .008), (r - .007, z - .001)], GOLD, RING_SEGS)
    for i in range(n):
        a = 360 * i / n
        if i % 8 == 0:                                     # a small flower every eighth step
            flower(b, polar(a, r, z), direction(a), DOWN.cross(direction(a)), DOWN, .085, 8, .020, GOLD, light=True)
            continue
        out, o = direction(a), polar(a, r, z)
        tan = UP.cross(out)
        for side in (-1, 1):
            u = (tan * math.cos(math.radians(23)) + out * (side * math.sin(math.radians(23)))).normalized()
            leaf(b, o, u, DOWN.cross(u), DOWN, .330, .092, .018, GOLD, shape=LONG_SOFT)
    b.build(col)


def build_dentils(col):
    """Row of small blocks under the cornice."""
    pos = [A_CENTER, A_STRIP, A_SIDE, A_COL, A_ARCH1, A_ARCH2]
    ring = [-a for a in reversed(pos)] + pos + rear_angles()[1:]
    b, pitch, w, h, z0, d0, d1 = Builder("Orn_Cornice_Dentils", pad=0.04), .118, .064, .070, 3.408, .030, .074
    for a0, a1 in zip(ring, ring[1:]):
        f = Facet(a0, a1)
        count = max(1, int((f.w - .10) / pitch))
        for i in range(count):
            x, ch = (i - (count - 1) / 2) * pitch, b.new_chart()
            q, dd = [(x - w / 2, x + w / 2)[k] for k in (0, 1)], d1 - d0
            b.smooth_group()
            b.poly([f.p(q[0], z0, d1), f.p(q[1], z0, d1), f.p(q[1], z0 + h, d1), f.p(q[0], z0 + h, d1)],
                   [(0, 0), (w, 0), (w, h), (0, h)], PLASTER, ch, f.n)
            b.poly([f.p(q[0], z0, d0), f.p(q[1], z0, d0), f.p(q[1], z0, d1), f.p(q[0], z0, d1)],
                   [(0, -dd), (w, -dd), (w, 0), (0, 0)], PLASTER, ch, DOWN)
            for k, s in ((0, -1), (1, 1)):
                u0, u1 = (0, -dd) if k == 0 else (w, w + dd)
                b.poly([f.p(q[k], z0, d1), f.p(q[k], z0, d0), f.p(q[k], z0 + h, d0), f.p(q[k], z0 + h, d1)],
                       [(u0, 0), (u1, 0), (u1, h), (u0, h)], PLASTER, ch, f.x * s)
    b.build(col)


LEDGE_Z = 2.622


def build_door_ornament(col, tag, a0, a1):
    """Light marble ledge above the door, and a carved spray at each end of the sign field."""
    f, x1, z = Facet(a0, a1), DOOR_W / 2 + FRAME_W + .05, LEDGE_Z
    b = Builder("Orn_Door_" + tag, pad=0.05)
    prof = [(0, z), (.050, z), (.056, z + .012), (.078, z + .024), (.092, z + .030), (.095, z + .034),
            (.095, z + .074), (.091, z + .078), (.081, z + .078), (.078, z + .074), (.078, z + .046), (0, z + .046)]
    ch = b.new_chart()
    run = cumulative([math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(prof, prof[1:])])
    xs = [-x1, -x1 / 3, x1 / 3, x1]
    cz = sum(p[1] for p in prof) / len(prof)
    for (d0, h0), (d1, h1), s0, s1 in zip(prof, prof[1:], run, run[1:]):
        out = f.n * (h1 - h0) + UP * -(d1 - d0)            # right-hand side of the profile
        mat = GOLD if h1 <= z + .031 else MARBLE_L
        for q0, q1 in zip(xs, xs[1:]):
            b.poly([f.p(q0, h0, d0), f.p(q1, h0, d0), f.p(q1, h1, d1), f.p(q0, h1, d1)],
                   [(q0, s0), (q1, s0), (q1, s1), (q0, s1)], mat, ch, out)
    for s in (-1, 1):                                      # end caps
        b.smooth_group()
        cap, ch = prof[:9], b.new_chart()
        b.poly([f.p(s * x1, h, d) for d, h in cap] + [f.p(s * x1, z + .078, 0)],
               [(d, h) for d, h in cap] + [(0, z + .078)], MARBLE_L, ch, f.x * s)
    d = -.024
    for s in (-1, 1):
        b.smooth_group()
        o, side = f.p(s * 1.80, 2.835, d), f.x * s
        for ang, ln in ((0, .30), (24, .27), (-24, .27), (48, .22), (-48, .22), (72, .16), (-72, .16)):
            t = math.radians(ang)
            u = UP * math.cos(t) + f.x * math.sin(t)
            leaf(b, o, u, f.n.cross(u), f.n, ln, .078, .026, GOLD, shape=LONG_SOFT)
        flower(b, f.p(s * 1.80, 2.835, d + .012), UP, f.x, f.n, .050, 6, .018, GOLD, light=True)
        # scrolls: a long one towards the sign, a short one towards the wall
        for q, size in ((-side, 1.0), (side, .62)):
            c = o + q * (.215 * size) + UP * (-.010)
            curve = [o + UP * -.045, o + q * (.10 * size) + UP * -.066]
            curve += spiral(c, q, UP, .062 * size, .012 * size, -100, 330, 14)
            ribbon(b, curve, f.n, .026 * (.6 + .4 * size), .018, GOLD)
            leaf(b, o + q * (.13 * size) + UP * -.058, (q + UP * -.10).normalized(),
                 f.n.cross((q + UP * -.10).normalized()), f.n, .30 * size, .050, .015, GOLD, shape=LONG_SOFT)
    b.build(col)


def build_arch_ornament(col, tag, spans):
    """Marble shell in the arch head and a brass keystone."""
    b, spring = Builder("Orn_Arches_" + tag, pad=0.05), ARCH_H - ARCH_W / 2
    for a0, a1 in spans:
        f, flutes, r1, d = Facet(a0, a1), 11, .655, -NICHE_D
        c = (0, spring - .02)
        for i in range(flutes):
            b.smooth_group()
            t0, t1, rows, ch = math.pi * i / flutes, math.pi * (i + 1) / flutes, [], b.new_chart()
            mid, half = (t0 + t1) / 2, (t1 - t0) / 2
            for r, lift, squeeze in ((.10, .020, 1), (.36, .055, 1), (r1 * .93, .085, 1), (r1, .066, .82),
                                     (r1 * 1.035, 0, .50)):
                row = []
                for k in range(5):
                    q = -1 + k / 2
                    t = mid + half * q * squeeze
                    rr = r * (1 - .035 * q * q if r > .5 else 1)
                    row.append((f.p(c[0] - rr * math.cos(t), c[1] + rr * math.sin(t), d + lift * (1 - q * q) ** .5),
                                (r, r * half * q)))
                rows.append(row)
            for p, q in zip(rows, rows[1:]):
                for k in range(4):
                    b.poly([p[k][0], q[k][0], q[k + 1][0], p[k + 1][0]], [p[k][1], q[k][1], q[k + 1][1], p[k + 1][1]],
                           MARBLE_L, ch, f.n)
        b.smooth_group()
        flower(b, f.p(0, spring + .005, d + .015), UP, f.x, f.n, .125, 8, .035, GOLD)
        b.smooth_group()                                   # keystone over the arch trim
        z0, z1, ch = ARCH_H - .035, ARCH_H + .235, b.new_chart()

        def key(i, dep):
            return [f.p(x, zz, dep) for x, zz in ((-.060 + i, z0 + i), (.060 - i, z0 + i), (.095 - i, z1 - i), (-.095 + i, z1 - i))]
        loops = [key(0, 0), key(0, .046), key(.008, .054), key(.026, .054), key(.034, .044)]
        flat = [[(x, y) for x, y in ((-.06 - e, -e), (.06 + e, -e), (.095 + e, .27 + e), (-.095 - e, .27 + e))]
                for e in (.056, .010, 0, -.018, -.030)]
        mats = (GOLD, GOLD, GOLD, GOLD)
        for l0, l1, t0, t1, m in zip(loops, loops[1:], flat, flat[1:], mats):
            for k in range(4):
                j = (k + 1) % 4
                mid = (l0[k] + l0[j]) / 2 - f.p(0, (z0 + z1) / 2, .02)
                b.poly([l0[k], l0[j], l1[j], l1[k]], [t0[k], t0[j], t1[j], t1[k]], m, ch, f.n + mid.normalized() * .5)
        b.poly(loops[-1], flat[-1], GOLD, ch, f.n)
        leaf(b, f.p(0, z0 + .045, .044), UP, f.x, f.n, .175, .078, .020, GOLD)
    b.build(col)


# ------------------------------------------------------------------ PLANTS
# Solid leaves (no transparency), drawn from both sides. One 1024 atlas covers leaves, bark and pebbles.
BIG_LEAF, BARK, STEM, PEBBLES = (atlas(4, 516, 508, 1020), atlas(516, 516, 764, 1020), atlas(772, 516, 1020, 636),
                                 atlas(772, 644, 1020, 1020))


POT = 24                  # sides of a planter


def build_pot(b, c, r, h):
    """Dark marble planter with brass foot and rim, filled with pebbles."""
    k = r / .27
    b.lathe([(r * .74, 0), (r * .74, .030), (r * .70, .042)], GOLD, POT, centre=c, flip=True)
    b.smooth_group()
    b.lathe([(r * .70, .042), (r * .74, .070), (r * .90, h * .55), (r * .97, h - .055)], MARBLE_D, POT, centre=c, flip=True)
    b.smooth_group()
    b.lathe([(r * .97, h - .055), (r * 1.03, h - .040), (r * 1.03, h - .012), (r, h),
             (r * .92, h), (r * .90, h - .045)], GOLD, POT, centre=c, flip=True)
    b.smooth_group()
    ch, m, rr = b.new_chart(), 14, r * .905
    ring = [(rr * math.cos(2 * math.pi * i / m), rr * math.sin(2 * math.pi * i / m)) for i in range(m)]
    for i in range(m):                                     # slightly domed pebble bed
        p, q = ring[i], ring[(i + 1) % m]
        b.poly([c + Vector((0, 0, h - .012)), c + Vector((*p, h - .038)), c + Vector((*q, h - .038))],
               [(0, 0), p, q], PLANTS, ch, UP,
               uv1=[PEBBLES(.5 + a / rr * .5, .5 + d / rr * .33) for a, d in ((0, 0), p, q)])


def build_olive(col, name, c, seed):
    """Potted olive tree, about 2.1 m tall."""
    rng, b, h = np.random.default_rng(seed), Builder(name, c, pad=0.04), .50
    build_pot(b, c, .27, h)
    ph = rng.uniform(0, 2 * math.pi)

    def at(x, y, z):
        return c + Vector((x * math.cos(ph) - y * math.sin(ph), x * math.sin(ph) + y * math.cos(ph), z))
    b.smooth_group()
    tube(b, [at(0, 0, h - .05), at(.008, .002, h + .06), at(.026, -.004, h + .18), at(.034, -.006, h + .30),
             at(.024, .004, h + .43), at(.004, .010, h + .54), at(-.012, .010, h + .64)],
         [.046, .036, .031, .029, .027, .026, .026], 7, BARK, PLANTS, 1.2)
    top = at(-.012, .010, h + .62)
    ends = [at(.17, .05, h + .94), at(-.17, .09, h + .97), at(-.02, -.17, h + 1.00), at(.01, .05, h + 1.16)]
    for e in ends:
        b.smooth_group()
        mid = (top + e) / 2 + Vector((*rng.uniform(-.03, .03, 2), -.02))
        tube(b, [top, mid, e], [.021, .014, .006], 5, BARK, PLANTS, 1.2)
    centre = at(0, 0, h + 1.09)
    # Crown: twigs that start inside and end on a slightly lumpy ball; leaves in pairs along each twig.
    twigs, golden = 126, math.pi * (3 - math.sqrt(5))
    b.smooth_group()                                       # dark heart, so the crown never looks see-through
    ch, heart, dark = b.new_chart(), [], atlas(2 * 128 + 20, 60, 2 * 128 + 50, 420)
    for j in range(5):
        t = math.pi * j / 4
        heart.append([centre + Vector((math.sin(t) * math.cos(a) * .235 * w, math.sin(t) * math.sin(a) * .235 * w,
                                       -math.cos(t) * .235)) for a, w in
                      [(2 * math.pi * k / 8, 1 + .18 * math.sin(3 * k * math.pi / 4 + j)) for k in range(9)]])
    for j in range(4):
        for k in range(8):
            q = [heart[j][k], heart[j][k + 1], heart[j + 1][k + 1], heart[j + 1][k]]
            t = [(k * .15, j * .15), (k * .15 + .15, j * .15), (k * .15 + .15, j * .15 + .15), (k * .15, j * .15 + .15)]
            b.poly(q, t, PLANTS, ch, sum(q, Vector()) / 4 - centre, uv1=[dark(u / 1.2, v / .6) for u, v in t])
    lumps = [(Vector(rng.normal(size=3)).normalized(), rng.uniform(.02, .07)) for _ in range(9)]
    for i in range(twigs):
        zz = 1 - 2 * (i + .5) / twigs
        rr, a = math.sqrt(1 - zz * zz), i * golden + rng.uniform(-.25, .25)
        d = Vector((rr * math.cos(a), rr * math.sin(a), zz))
        size = 1 + sum(q for v, q in lumps if v.dot(d) > .72) - rng.uniform(0, .10)
        end = centre + Vector((d.x * .405, d.y * .405, d.z * .39)) * size
        start = centre + d * .15 + Vector((0, 0, -.05))
        axis = (end - start).normalized()
        side = axis.cross(Vector((0, 0, 1)) if abs(axis.z) < .9 else Vector((1, 0, 0))).normalized()
        roll = rng.uniform(0, math.pi)
        pairs = 6
        for k in range(pairs):
            t = .34 + .62 * k / (pairs - 1)
            p = start.lerp(end, t) + Vector((0, 0, -.035 * t * t))
            roll += math.pi / 2 + rng.uniform(-.3, .3)     # each pair turns a quarter
            w = side * math.cos(roll) + axis.cross(side) * math.sin(roll)
            for s in (-1, 1):
                u = (axis * rng.uniform(.40, .80) + w * s * rng.uniform(.75, 1.0) + Vector((0, 0, .10))).normalized()
                n = (d + Vector((0, 0, .45)) + Vector(rng.uniform(-.35, .35, 3))).normalized()
                n = (n - u * n.dot(u)).normalized()
                ln = rng.uniform(.070, .096) * (1 - .12 * t)
                wide, look = ln * rng.uniform(.30, .38), int(rng.integers(0, 8))
                small_leaf(b, p, u, n, ln, wide, look)
        u = axis
        n = (d + Vector((0, 0, .4)))
        n = (n - u * n.dot(u)).normalized()
        small_leaf(b, end + Vector((0, 0, -.035)), u, n, .080, .024, int(rng.integers(0, 8)))
    b.build(col)


def build_strelitzia(col, name, c, seed):
    """Potted bird-of-paradise plant: a few large arching leaves."""
    rng, b, h = np.random.default_rng(seed), Builder(name, c, pad=0.05), .50
    build_pot(b, c, .29, h)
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
    b.build(col)


def build_cypress(col, name, c, seed):
    """Slim potted cypress, about 2.2 m tall and 0.4 m wide."""
    rng, b, h = np.random.default_rng(seed), Builder(name, c, pad=0.04), .42
    build_pot(b, c, .20, h)
    b.smooth_group()
    tube(b, [c + Vector((0, 0, h - .05)), c + Vector((.004, 0, h + .10)), c + Vector((0, 0, h + .24))],
         [.026, .021, .019], 6, BARK, PLANTS)
    z0, tall = h + .13, 1.62

    def radius(t):                                         # full near the bottom, long taper to the tip
        return .185 * min(1.0, (t / .10) ** .55) * (1 - max(0.0, (t - .16) / .84) ** 1.55) + .006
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
    count, golden = 860, math.pi * (3 - math.sqrt(5))
    for i in range(count):
        t = ((i + .5) / count) ** 1.18                     # denser towards the wide part
        a, rad = i * golden + rng.uniform(-.2, .2), radius(t) * rng.uniform(.70, .93)
        d = Vector((math.cos(a), math.sin(a), 0))
        o = c + d * rad + Vector((0, 0, z0 + tall * t * .94 + rng.uniform(-.03, .02)))
        side = UP.cross(d)
        u = (UP * rng.uniform(.80, 1.0) + d * rng.uniform(.18, .42) + side * rng.uniform(-.34, .34)).normalized()
        n = (d + side * rng.uniform(-.5, .5) + UP * .15)
        n = (n - u * n.dot(u)).normalized()
        ln = rng.uniform(.095, .140) * (1 - .30 * t)
        small_leaf(b, o, u, n, ln, ln * rng.uniform(.30, .38), int(rng.choice((0, 2, 2, 4, 6))))
    b.build(col)


def build_plants(col):
    mids = ((A_COL + A_ARCH1) / 2, (A_ARCH1 + A_ARCH2) / 2)
    for i, a in enumerate((-mids[1], -mids[0], mids[0], mids[1]), 1):
        build_olive(col, "Plant_Olive_%d" % i, polar(a, 5.62), 20 + i)
    for tag, a in (("Left", -161.3), ("Right", 161.3)):
        build_strelitzia(col, "Plant_Strelitzia_" + tag, polar(a, 5.34), 5 if tag == "Left" else 9)
    for tag, a in (("Left", -29.9), ("Right", 29.9)):      # between two sections, beside the fluted column
        build_cypress(col, "Plant_Cypress_" + tag, polar(a, 5.66), 3 if tag == "Left" else 8)


def main():
    col = fresh_collection()
    make_materials()
    build_floor(col)
    build_door_wall(col, "Center", -A_CENTER, A_CENTER)
    build_door_wall(col, "Left", -A_SIDE, -A_STRIP)
    build_door_wall(col, "Right", A_STRIP, A_SIDE)
    build_arches(col, "Left", [(-A_ARCH2, -A_ARCH1), (-A_ARCH1, -A_COL)])
    build_arches(col, "Right", [(A_COL, A_ARCH1), (A_ARCH1, A_ARCH2)])
    build_plain_walls(col)
    build_trims(col)
    for tag, s in (("Left", -1), ("Right", 1)):
        build_fluted_column(col, "Column_Fluted_%s_1" % tag, s * (A_CENTER + 2.2))
        build_fluted_column(col, "Column_Fluted_%s_2" % tag, s * (A_SIDE + 2.0))
        build_large_column(col, "Column_Large_" + tag, s * 134)
    build_ceiling(col)
    build_dome(col)
    build_garland(col)
    build_dentils(col)
    build_door_ornament(col, "Center", -A_CENTER, A_CENTER)
    build_door_ornament(col, "Left", -A_SIDE, -A_STRIP)
    build_door_ornament(col, "Right", A_STRIP, A_SIDE)
    build_arch_ornament(col, "Left", [(-A_ARCH2, -A_ARCH1), (-A_ARCH1, -A_COL)])
    build_arch_ornament(col, "Right", [(A_COL, A_ARCH1), (A_ARCH1, A_ARCH2)])
    build_spots(col)
    build_plants(col)
    finish(col)


if __name__ == "__main__":
    main()
