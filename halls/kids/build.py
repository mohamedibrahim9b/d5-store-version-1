"""Kids Hall: a four-leaf clover room, 10.9 m across, with a carousel tent in the middle.

Every leaf has its own soft colour and low arched displays built into the wall. The floor stays empty.
The main display is at Blender -Y (Unity +Z), the entrance at +Y.
"""
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "common").is_dir())
sys.path.insert(0, str(ROOT / "common"))
from fixture_lib import *  # noqa: E402,F403

MATERIALS.update(PASTELS)
NAME = "KidsHall"
C = 2.73                                  # radius of a leaf = distance of its centre from the middle
H, DEEP = 4.2, .50                        # ceiling, depth of the built-in wall
Z_DECK, Z_TOP = .42, 2.46                 # first shelf, ledge behind the cloud edge
TENT_R, TENT_Z = 2.48, 5.6
DOOR_W, DOOR_H, FLAT = .95, 2.27, 1.38     # FLAT = half width of the straight wall that holds the door
BAY, GAP = 2.25, .20                      # display width along the back wall, post between displays
configure(__file__, NAME, pad=.05)
CUT = math.degrees(math.asin(FLAT / C))   # flat piece of the entrance leaf
N = 24
LEAVES = {"Left": ((-C, 0), -90, SKY), "Entry": ((0, C), 180, BUTTER), "Right": ((C, 0), 90, BLUSH), "Main": ((0, -C), 0, MINT)}


def clover(door=False):
    p = []
    for name, ((cx, cy), a0, _) in LEAVES.items():
        angles = [a0 - 180 * i / N for i in range(N + 1)]
        if door and name == "Entry":
            side = [180 - (90 - CUT) * i / 9 for i in range(10)]
            angles = side + [180 - a for a in side[::-1]]
        q = [(cx + C * math.cos(math.radians(a)), cy + C * math.sin(math.radians(a))) for a in angles]
        p += q[1:] if p else q
    p[-1] = p[0]
    return p


ROOM, WALL = clover(), clover(True)       # WALL has the flat piece for the door
Y_DOOR = C + C * math.cos(math.radians(CUT))


class Leaf:
    """One leaf of the clover; p(u, z, d): u metres along the wall from its middle, d into the room."""

    def __init__(self, name):
        (self.x, self.y), a0, self.colour = LEAVES[name]
        self.mid = a0 - 90

    def p(self, u, z, d=0.0):
        a = math.radians(self.mid) - u / C
        return V(self.x + (C - d) * math.cos(a), self.y + (C - d) * math.sin(a), z)

    def out(self, u):
        a = math.radians(self.mid) - u / C
        return V(-math.cos(a), -math.sin(a), 0)

    def path(self, u0, u1, n=8):
        return [tuple(self.p(u0 + (u1 - u0) * i / n, 0))[:2] for i in range(n + 1)]

    def flat(self, u, z, d=0.0):
        n = self.out(u)
        return Flat(self.p(u, z, d), n.cross(Z) * -1, Z, n)


# ------------------------------------------------------------------ FLOOR
def build_floor(col):
    b, rng = Builder("Floor", pad=.05), np.random.default_rng(8)
    pts = len(ROOM) - 1
    room = offset_path(ROOM, -.34, True)[::-1]                             # counter-clockwise
    angles = [math.atan2(y, x) for x, y in room]
    ring = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in angles]
    floor_ring(b, rng, ring(1.93), room, MARBLE_F, every=4)
    floor_ring(b, rng, ring(1.88), ring(1.93), GOLD, every=99)
    n = 16                                                                  # pinwheel in the colours of the four leaves
    colours = (SKY, MARBLE_L, BLUSH, MARBLE_L, MINT, MARBLE_L, BUTTER, MARBLE_L)

    def at(r, k):
        return (r * math.cos(2 * math.pi * k), r * math.sin(2 * math.pi * k))
    rows = [(.53 + 1.35 * i / 9, .072 * (i / 9) ** 1.6) for i in range(10)]
    for i in range(n):
        for (r0, t0), (r1, t1) in zip(rows, rows[1:]):
            for j in range(3):
                k0, k1 = (i + j / 3) / n, (i + (j + 1) / 3) / n
                q = [at(r0, k0 + t0), at(r1, k0 + t1), at(r1, k1 + t1), at(r0, k1 + t0)]
                b.poly([V(x, y, 0) for x, y in q], q, colours[i % 8], "floor", Z)
    m = 48
    disc = [at(.53, k / m) for k in range(m)]
    b.poly([V(x, y, 0) for x, y in disc], disc, MARBLE_L, "floor", Z)
    b.build(col)
    b = Builder("Floor_Inlays", pad=.05)
    for r0, r1 in ((.50, .55), (1.84, 1.90)):
        sweep(b, circle(1.0, m), [(r1 - 1, .002, GOLD), (r0 - 1, .002, None)], closed=True)
    star(b, Flat((0, 0, .002), X, Y, Z), 0, 0, .40, GOLD, h=.0025)
    for name in LEAVES:                                                     # bubbles that lead into every leaf
        f, (cx, cy) = Leaf(name), LEAVES[name][0]
        d = V(cx, cy, 0).normalized()
        side = V(-d.y, d.x, 0)
        for r, a, s, mat in ((.31, 2.55, .40, f.colour), (.20, 3.00, -.26, MARBLE_D), (.26, 3.52, .26, f.colour), (.14, 3.90, -.32, f.colour)):
            o = d * a + side * s
            k = 24
            ringp = circle(r, k, o.x, o.y)
            cover(b, ringp, -.02, .003, mat)
            sweep(b, ringp, [(.012, .003, GOLD), (-.02, .003, None)], closed=True)
    b.build(col)


# ------------------------------------------------------------------ WALLS
def cloud(u):
    """Soft bumps of the top edge above one display, u from -1 to 1."""
    bumps = ((-.80, .22, .10), (-.42, .27, .26), (.05, .32, .36), (.48, .26, .24), (.82, .20, .09))
    return max([0] + [h - r + math.sqrt(max(0, r * r - (u - c) ** 2)) for c, r, h in bumps])


def arched_front(b, f, u, w, a, spring, rise, d, mat):
    """Curved wall face with an elliptical opening and a cloud-shaped top edge. Returns the opening."""
    n = 24
    top = [(a * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    edge = lambda x: Z_TOP + .10 + cloud(x / (w / 2)) * .95
    ch = b.new_chart()
    b.smooth_group()

    def put(*q):
        b.poly([f.p(u + x, z, d) for x, z in q], list(q), mat, ch, f.out(u))
    for s in (-1, 1):
        put((s * a, 0), (s * w / 2, 0), (s * w / 2, spring), (s * a, spring))
        put((s * a, spring), (s * w / 2, spring), (s * w / 2, edge(s * w / 2)), (s * a, edge(s * a)))
    xs = sorted({round(x, 5) for x, _ in top} | {round(-a + 2 * a * i / 30, 5) for i in range(31)})
    z_in = lambda x: spring + rise * math.sqrt(max(0, 1 - (x / a) ** 2))
    for x0, x1 in zip(xs, xs[1:]):
        put((x0, z_in(x0)), (x1, z_in(x1)), (x1, edge(x1)), (x0, edge(x0)))
    # rim: gold line on the cloud edge and its rear side
    line_ = [-w / 2] + xs + [w / 2]
    b.smooth_group()
    rim = [[f.p(u + x, edge(x), dd) for x in line_] for dd in (d + .012, d - .05)]
    sheet(b, rim, GOLD, Z)
    b.smooth_group()
    sheet(b, [[f.p(u + x, edge(x) - z, d + .012) for x in line_] for z in (.022, 0)], GOLD, f.out(u))
    b.smooth_group()
    sheet(b, [[f.p(u + x, z if z else edge(x), d - .05) for x in line_] for z in (Z_TOP, 0)], mat, -f.out(u))
    return [(a, Z_DECK)] + [(x, z_in(x)) for x in xs[::-1]] + [(-a, Z_DECK)]


def display(name, f, u, col, led):
    b, w = Builder(name, pad=.03), BAY + .02
    a, spring, rise = w / 2 - .17, 1.42, .80
    # drawers
    b.smooth_group()
    n = 3
    p = f.path(u - a, u + a, 8)
    path = arched_front(b, f, u, w, a, spring, rise, DEEP, CREAM)
    sweep(b, f.path(u - a - .10, u + a + .10, 8), [(DEEP - .06, 0, GOLD), (DEEP - .06, .07, CREAM), (DEEP - .03, .07, CREAM), (DEEP - .03, Z_DECK - .001, None)])
    for i in range(n):
        x0, x1 = u - a + 2 * a * i / n + .006, u - a + 2 * a * (i + 1) / n - .006
        q = f.path(x0, x1, 3)
        sweep(b, q, [(DEEP - .03, .075, f.colour), (DEEP - .012, .075, f.colour), (DEEP - .012, Z_DECK - .045, f.colour), (DEEP - .03, Z_DECK - .045, None)],
              caps=f.colour)
        c = f.flat((x0 + x1) / 2, .235, DEEP - .013)
        k = [(.032 * math.cos(math.pi * j / 5), .032 * math.sin(math.pi * j / 5)) for j in range(10)]
        k.append(k[0])
        sweep(b, k, [(0, 0, GOLD), (0, .020, GOLD), (-.008, .026, None)], c, closed=True)
        cover(b, k, -.008, .026, GOLD, 1, c)
    shelf(b, p, DEEP + .012, Z_DECK, t=.04, lip=.045, caps=False)
    sweep(b, f.path(u - w / 2, u + w / 2, 10), [(DEEP - .02, Z_DECK - .002, CREAM), (.01, Z_DECK - .002, None)])   # deck behind the front
    # opening: rounded gold edge, coloured back, light around the arch
    ins = lambda k, d: [f.p(u + x, z, d) for x, z in (offset_path(path, k) if k else path)]
    b.smooth_group()
    sheet(b, [ins(0, DEEP), ins(0, DEEP - .07)], CREAM, f.p(u, 1) - f.p(u + a, 1))
    b.smooth_group()
    sheet(b, [ins(0, DEEP), ins(0, DEEP + .016), ins(-.030, DEEP + .016), ins(-.030, DEEP)], GOLD, f.p(u, 1) - f.p(u + a, 1))
    b.smooth_group()
    sheet(b, [ins(-.17, DEEP - .07), ins(0, DEEP - .07)], CREAM, -f.out(u))
    led.smooth_group()
    sheet(led, [ins(-.045, DEEP - .072), ins(-.020, DEEP - .072)], LED, -f.out(u))
    back = f.path(u - w / 2, u + w / 2, 10)
    sweep(b, back, [(.02, Z_DECK, f.colour), (.02, Z_TOP - .04, CREAM), (DEEP - .072, Z_TOP - .04, CREAM), (DEEP - .072, spring + rise + .10, None)])
    for s in (-1, 1):                                                       # inner sides
        x = u + s * (w / 2 - .02)
        b.smooth_group()
        quad(b, [f.p(x, Z_DECK, .02), f.p(x, Z_DECK, DEEP - .07), f.p(x, Z_TOP, DEEP - .07), f.p(x, Z_TOP, .02)], CREAM, f.p(u, 0) - f.p(x, 0))
    for z in (.80, 1.18, 1.56):
        shelf(b, f.path(u - w / 2 + .02, u + w / 2 - .02, 10), .36, z, t=.030, lip=.040, caps=False)
        strip(led, f.path(u - w / 2 + .03, u + w / 2 - .03, 10), .05, .075, z - .032)
    b.build(col)


def build_walls(col):
    b = Builder("Wall_Shell", pad=.05)
    for name in LEAVES:                                                     # upper wall in the colour of the leaf
        f = Leaf(name)
        sweep(b, f.path(-C * math.pi / 2, C * math.pi / 2, N), [(0, Z_TOP, f.colour), (0, 3.62, CREAM), (0, H, None)])
    b.build(col)

    front = Builder("Wall_Piers", pad=.04)                                  # solid parts between the displays
    door = nearest(WALL, 0, Y_DOOR)
    half = lengths(WALL)[-1]
    spans = []
    for name in ("Left", "Right", "Main"):
        f = Leaf(name)
        for i in (-1, 0, 1):
            c = nearest(WALL, *tuple(f.p(i * (BAY + GAP), 0))[:2])
            spans.append((c - BAY / 2 - .005, c + BAY / 2 + .005))           # more overlap bakes a dark smear next to the display
    side = FLAT - DEEP * math.tan(math.radians(CUT / 2)) - .005             # ends before the corner folds; hidden by the door wall
    spans.append((door - side, door + side))
    spans.sort()
    for (_, a), (c, _) in zip(spans, spans[1:] + [(spans[0][0] + half, 0)]):
        p = piece(WALL, a, c)
        sweep(front, p, [(DEEP - .03, 0, GOLD), (DEEP - .03, .08, CREAM), (DEEP - .004, .08, CREAM), (DEEP - .004, Z_TOP + .08, GOLD), (DEEP + .014, Z_TOP + .08, GOLD),
                         (DEEP + .014, Z_TOP + .102, GOLD), (DEEP - .05, Z_TOP + .102, CREAM), (DEEP - .05, Z_TOP, None)])
    sweep(front, ROOM, [(DEEP - .03, Z_TOP, CREAM), (0, Z_TOP, None)], closed=True)     # ledge that hides the light strip
    back = [V(x, y, Z_TOP - .001) for x, y in ROOM if y > Y_DOOR + 1e-4]
    front.build(col)

    led = Builder("LED_Shelves", pad=.02)
    for name in ("Left", "Right", "Main"):
        f = Leaf(name)
        for i in (-1, 0, 1):
            display("Display_%s_%d" % (name, i + 2), f, i * (BAY + GAP), col, led)
    led.build(col)
    b = Builder("LED_Ledge", pad=.02)
    sweep(b, ROOM, [(.24, Z_TOP + .012, LED), (.20, Z_TOP + .012, None)], closed=True)
    b.build(col)

    b = Builder("Trim_Cornice", pad=.04)
    sweep(b, ROOM, [(0, 3.60, GOLD), (.028, 3.61, GOLD), (.028, 3.64, GOLD), (0, 3.65, None)], closed=True)
    sweep(b, ROOM, [(0, H - .22, GOLD), (.03, H - .21, GOLD), (.03, H - .17, PLASTER), (.10, H - .05, GOLD), (.13, H - .04, GOLD), (.13, H, None)], closed=True)
    b.build(col)


def build_mirrors(col):
    """Height chart mirrors with rabbit ears beside the entrance."""
    b = Builder("Mirrors", pad=.03)
    f = Leaf("Entry")
    for s in (-1, 1):
        g = f.flat(s * 2.52, 0, DEEP + .035)
        r, cy = .33, 1.42
        body = [(r, .30)] + [(r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(0, 181, 12)] + [(-r, .30)]
        body.append(body[0])
        for k in (-1, 1):                                                   # ears sit behind the frame
            ear = [(k * .165 + .085 * math.cos(2 * math.pi * j / 18) + k * .05 * math.sin(2 * math.pi * j / 18), 1.96 + .27 * math.sin(2 * math.pi * j / 18))
                   for j in range(18)]
            ear.append(ear[0])
            sweep(b, ear, [(0, -.03, GOLD), (0, .008, GOLD), (-.022, .008, None)], g, closed=True)
            cover(b, ear, -.022, .006, f.colour, 1, g)
        sweep(b, body, [(0, -.05, GOLD), (0, .030, GOLD), (-.035, .030, GOLD), (-.035, .014, None)], g, closed=True)
        cover(b, body, -.035, .014, MIRROR, 1, g)
    b.build(col)


# ------------------------------------------------------------------ COLUMNS: carousel poles on the four corners
def build_columns(col):
    b, r, turns = Builder("Column_1", pad=.03), .25, 1.9
    stripes, rows, z0, z1 = 12, 20, .40, 3.72
    for i in range(stripes):
        P = [[polar(360 * (i + j / 2) / stripes + 360 * turns * k / rows, r, z0 + (z1 - z0) * k / rows) for j in range(3)] for k in range(rows + 1)]
        b.smooth_group()
        b.grid(P, (SKY, CREAM, BLUSH, CREAM, BUTTER, CREAM)[i % 6], flip=True)
    for prof, mat in (([(r + .13, 0), (r + .13, .22), (r + .11, .25)], MARBLE_L), ([(r + .11, .25), (r + .09, .30), (r + .05, .32), (r + .06, .37), (r, .40)], GOLD),
                      ([(r, 3.72), (r + .05, 3.74), (r + .05, 3.78), (r + .01, 3.80), (r + .05, 3.95), (r + .15, 4.08), (r + .17, 4.10), (r + .17, H)], GOLD)):
        b.smooth_group()
        b.lathe(prof, mat, 24, flip=True)
    first = b.build(col)
    first.modifiers.clear()
    k = C - DEEP + .06
    first.location = (-k, -k, 0)
    for i, (x, y) in enumerate(((-k, k), (k, k), (k, -k)), 2):
        instance(col, first, "Column_%d" % i, (x, y, 0))


# ------------------------------------------------------------------ CEILING
def build_ceiling(col):
    b, led = Builder("Ceiling", pad=.05), Builder("LED_Cove", pad=.02)
    angles = [math.atan2(y, x) for x, y in ROOM[:-1]]
    ch = b.new_chart()
    for i in range(len(angles)):                                            # flat part between the clover and the tent
        j = (i + 1) % len(angles)
        q = [ROOM[i], ROOM[j]] + [(TENT_R * math.cos(a), TENT_R * math.sin(a)) for a in (angles[j], angles[i])]
        b.poly([V(x, y, H) for x, y in q], q, PLASTER, ch, -Z)
    ring = [(TENT_R * math.cos(a), TENT_R * math.sin(a)) for a in angles]
    ring = (ring + ring[:1])[::-1]
    sweep(b, ring, [(-.10, H - .05, GOLD), (-.02, H - .05, GOLD), (.06, H - .03, GOLD), (.06, H, None)], closed=True)
    sweep(b, ring, [(0, H + .10, PLASTER), (-.10, H + .10, GOLD), (-.10, H - .05, None)], closed=True)
    sweep(b, ring, [(.25, H + .10, PLASTER), (0, H + .10, None)], closed=True)
    sweep(b, ring, [(.25, H + .34, PLASTER), (.25, H + .10, None)], closed=True)
    sweep(led, ring, [(.16, H + .105, LED), (.08, H + .105, None)], closed=True)
    b.build(col)
    led.build(col)

    b = Builder("Ceiling_Tent", pad=.04)
    n, k, r0, z0 = 16, 3, TENT_R + .25, H + .34
    colours = (BLUSH, CREAM, SKY, CREAM, BUTTER, CREAM, MINT, CREAM)
    rows = [(r0 + (.24 - r0) * t, z0 + (TENT_Z - z0) * (t ** 1.35 * .75 + t * .25)) for t in (i / 7 for i in range(8))]
    base_a = 360 / n / 2
    for i in range(n):
        P = [[polar(base_a + 360 * (i + j / k) / n, r * (1 - .012 * math.sin(math.pi * j / k)), z - .10 * math.sin(math.pi * j / k) * min(1, r / r0))
              for j in range(k + 1)] for r, z in rows]
        b.smooth_group()
        sheet(b, P, colours[i % 8], -Z)
        edge = [polar(base_a + 360 * (i + j / k) / n, rows[0][0], rows[0][1]) for j in range(k + 1)]
        b.smooth_group()                                                    # small side between cloth and drum
        sheet(b, [P[0], edge], colours[i % 8], -Z - direction(base_a + 360 * (i + .5) / n))
        ribs = [polar(base_a + 360 * i / n, r - .012, z - .012) for r, z in rows]
        b.smooth_group()
        t = Z.cross(direction(base_a + 360 * i / n)) * .014
        sheet(b, [[q - t for q in ribs], [q + t for q in ribs]], GOLD, -Z)
    b.smooth_group()
    b.lathe([(.30, TENT_Z - .03), (.30, TENT_Z - .09), (.20, TENT_Z - .13), (.07, TENT_Z - .17), (.05, TENT_Z - .30), (.12, TENT_Z - .36), (.15, TENT_Z - .45),
             (.12, TENT_Z - .54), (.04, TENT_Z - .59), (0, TENT_Z - .66)], GOLD, 20)
    b.smooth_group()
    b.lathe([(.32, TENT_Z + .02), (.30, TENT_Z - .03)], GOLD, 20)
    b.build(col)

    b = Builder("Ceiling_Valance", pad=.03)                                 # scalloped cloth edge with gold beads
    m = 32
    for i in range(m):
        a0, a1 = 360 * i / m, 360 * (i + 1) / m
        w = 2 * math.pi * (TENT_R - .11) / m
        q = [(0, 0)] + [(j / 6, -.10 - .13 * math.sin(math.pi * j / 6)) for j in range(7)] + [(1, 0)]
        for off, s in ((.110, -1), (.106, 1)):
            b.smooth_group()
            pts = [polar(a0 + (a1 - a0) * x, TENT_R - off, H - .04 + z) for x, z in q]
            b.poly(pts, [(x * w, z) for x, z in q], (BLUSH, CREAM, SKY, CREAM, BUTTER, CREAM, MINT, CREAM)[i % 8], b.new_chart(), direction((a0 + a1) / 2) * s)
        c = polar((a0 + a1) / 2, TENT_R - .108, H - .295)
        b.smooth_group()
        b.lathe([(0, -.026), (.024, -.010), (.024, .012), (0, .028)], GOLD, 6, centre=c, flip=True)
    b.build(col)

    b = Builder("Ceiling_Downlights", pad=.02)
    i = 0
    for name in LEAVES:
        f = Leaf(name)
        for u in (-2.55, 0, 2.55):
            i += 1
            q = f.p(u, H, .85)
            disc_light(b, q.x, q.y, H, "d%d" % i, light=True)
    b.build(col)


# ------------------------------------------------------------------ WALL PICTURES: stars, moon and clouds
def build_ornaments(col):
    b = Builder("Orn_Sky", pad=.02)
    rng = np.random.default_rng(12)
    for name in LEAVES:
        f = Leaf(name)
        for i in range(13):
            u = -3.7 + 7.4 * i / 12
            if name == "Main" and abs(u) < 1.75:
                continue
            z = 3.15 + .24 * math.sin(i * 2.4) + float(rng.uniform(-.05, .05))
            star(b, f.flat(u, z, .004), 0, 0, (.13, .07, .10)[i % 3], GOLD, h=.022, turn=90 + 12 * (i % 3 - 1))
    for name in ("Left", "Right"):                                          # a moon in the middle of both side leaves
        g = Leaf(name).flat(0, 3.12, .006)
        o = [(.25 * math.cos(math.radians(a)), .25 * math.sin(math.radians(a))) for a in range(50, 311, 20)]
        i_ = [(.085 + .195 * math.cos(math.radians(a)), .195 * math.sin(math.radians(a))) for a in np.linspace(71, 289, len(o))]
        b.smooth_group()
        sheet(b, [[g.p(x, y, .02) for x, y in o], [g.p(x, y, .03) for x, y in i_]], GOLD, g.n)
        b.smooth_group()
        sheet(b, [[g.p(x, y, .02) for x, y in o], [g.p(x, y, -.004) for x, y in o]], GOLD, g.p(0, 1) - g.p(0, 0))
    b.build(col)


# ------------------------------------------------------------------ ENTRANCE
def build_door(col):
    b, w, deep = Builder("Door", pad=.04), DOOR_W, -.30
    f = Plane((0, Y_DOOR - DEEP, 0), (1, 0, 0), Z)
    spring, rise, side, top_z = 1.45, .82, FLAT + .04, Z_TOP + .60
    n = 20
    arch = [(-w * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    ch = b.new_chart()
    edge = lambda x: Z_TOP + .10 + cloud(x / side) * 1.1
    b.smooth_group()

    def put(*q):
        b.poly([f.p(x, z, 0) for x, z in q], list(q), CREAM, ch, f.n)
    for s in (-1, 1):
        put((s * w, 0), (s * side, 0), (s * side, spring), (s * w, spring))
        put((s * w, spring), (s * side, spring), (s * side, edge(s * side)), (s * w, edge(s * w)))
    for p, q in zip(arch, arch[1:]):
        put(p, q, (q[0], edge(q[0])), (p[0], edge(p[0])))
    line_ = [-side] + [p[0] for p in arch] + [side]
    b.smooth_group()
    sheet(b, [[f.p(x, edge(x), d) for x in line_] for d in (.012, -.05)], GOLD, Z)
    b.smooth_group()
    sheet(b, [[f.p(x, edge(x) - z, .012) for x in line_] for z in (.022, 0)], GOLD, f.n)
    b.smooth_group()
    sheet(b, [[f.p(x, z if z else edge(x), -.05) for x in line_] for z in (Z_TOP, 0)], CREAM, -f.n)
    path = [(-w, 0)] + arch + [(w, 0)]
    b.smooth_group()
    sheet(b, [[f.p(x, z, d) for x, z in path] for d in (0, deep)], CREAM, f.x)
    fill(b, [f.p(x, z, deep) for x, z in path], f_colour, f.n)
    quad(b, [f.p(x, .003, d) for x, d in ((-w, .20), (w, .20), (w, deep), (-w, deep))], MARBLE_D, Z)   # just above the floor, which runs under it
    b.smooth_group()
    b.sweep_facet(f, path, [(0, 0), (0, .03), (.05, .05), (.10, .05), (.13, .02), (.13, 0)], GOLD)
    box_on(b, f, -.010, .010, 0, spring + rise, deep, deep + .012, GOLD)
    up = Flat(f.p(0, 0, deep), f.x, Z, f.n)
    for s in (-1, 1):
        q = [(s * .50 + .27 * math.cos(2 * math.pi * i / 24), 1.52 + .27 * math.sin(2 * math.pi * i / 24)) for i in range(24)]
        q.append(q[0])
        sweep(b, q, [(0, 0, GOLD), (0, .025, GOLD), (-.04, .025, GOLD), (-.04, .010, None)], up, closed=True)
        cover(b, q, -.04, .010, CREAM, 1, up)
        star(b, up, s * .50, 1.52, .14, GOLD, h=.035)
        box_on(b, f, s * .12 - .018, s * .12 + .018, .72, 1.12, deep, deep + .05, GOLD)
    b.build(col)


f_colour = BUTTER


def build_signs(col):
    a = bpy.data.objects.new("Anchor_Sign_Main", None)
    a.location = Leaf("Main").p(0, 3.16, .38)
    col.objects.link(a)


def main():
    col = fresh_collection()
    fixture_materials()
    build_floor(col)
    build_walls(col)
    build_mirrors(col)
    build_columns(col)
    build_door(col)
    build_ceiling(col)
    build_ornaments(col)
    build_signs(col)
    finish(col)


if __name__ == "__main__":
    main()
