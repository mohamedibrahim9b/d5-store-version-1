"""Sneakers Hall: a running-track shaped room, 9.8 x 16 m, calm cream and gold with navy as the only colour.

The theme stays quiet: one stitched seam runs round the upper wall. The floor is plain marble and the ceiling a plain
two-step cove. All displays are built into the walls.
"""
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "common").is_dir())
sys.path.insert(0, str(ROOT / "common"))
from sport_lib import *  # noqa: E402,F403

MATERIALS.update({NAVY: SPORT[NAVY]})
NAME = "SneakersHall"
R, S = 4.9, 3.15                        # radius of the round ends, half length of the straight sides
H = 4.75                                 # first ceiling level
DEEP = .55                               # depth of the built-in wall
Z_DECK, Z_HEAD, Z_TOP = .52, 2.95, 3.42  # first shelf, underside and top of the header
DOOR_W, DOOR_H = 1.05, 2.55              # half width and height of the entrance
CHORD = 1.45                             # half width of the flat piece of wall that holds the door
configure(__file__, NAME, pad=.05)


def outline(door=True):
    """With the flat piece for the door, or as a plain track (floor, upper wall and ceiling)."""
    cut = math.degrees(math.asin(CHORD / R))
    left = [(-R, -S + 2 * S * i / 6) for i in range(6)]
    n = 14
    top = [(R * math.cos(math.radians(a)), S + R * math.sin(math.radians(a)))
           for a in [180 - (90 - cut) * i / n for i in range(n + 1)] + [90 - cut - (90 - cut) * i / n for i in range(n + 1)]]
    if not door:
        top = arc(R, 180, 0, 36, 0, S)
    right = [(R, S - 2 * S * i / 6) for i in range(1, 7)]
    low = [(R * math.cos(math.radians(-a)), -S + R * math.sin(math.radians(-a))) for a in [180 * i / 36 for i in range(1, 37)]]
    return left + top + right + low


P, TRACK = outline(), outline(False)
TOTAL = lengths(P)[-1]
Y_DOOR = S + math.sqrt(R * R - CHORD * CHORD)


def on_arc(deg):
    return nearest(P, R * math.cos(math.radians(deg)), (-S if deg < 0 else S) + R * math.sin(math.radians(deg)))


FEATURE = [on_arc(-20 - 28 * i) for i in range(6)]                       # podium in the middle, a plain wave wall on both sides
RIGHT = [nearest(P, R, S - 2 * S / 3 * i) for i in range(4)]                     # three bays of light boxes a side
LEFT = [nearest(P, -R, -S + 2 * S / 3 * i) for i in range(4)]
ENTRY_R = [nearest(P, CHORD, Y_DOOR) + .02, on_arc(48), on_arc(20)]      # plain wall panels beside the door
ENTRY_L = [on_arc(160), on_arc(132), nearest(P, -CHORD, Y_DOOR) - .02]


def inside(d):
    """The room outline moved d into the room, counter-clockwise."""
    return offset_path(TRACK, -d, True)[::-1]


# ------------------------------------------------------------------ FLOOR: a running track around an open field
FIELD = 2.185                             # distance from the wall to the open field


def build_floor(col):
    b = Builder("Floor", pad=.05)
    lane, x = [], .72
    for i in range(3):                                                    # three lanes between thin gold lines
        lane += [(x, x + .025, GOLD), (x + .025, x + .48, MARBLE_F)]
        x += .48
    bands = [(.36, .72, MARBLE_F)] + lane + [(x, FIELD, GOLD)]
    for d0, d1, mat in bands:
        floor_ring(b, inside(d0), inside(d1), mat)
    floor_inside(b, inside(FIELD), 1.4)
    b.build(col)


# ------------------------------------------------------------------ WALLS
def build_walls(col):
    b = Builder("Wall_Shell", pad=.05)
    door = nearest(P, 0, Y_DOOR)
    a, c = door - DOOR_W, door + DOOR_W
    ring = piece(P, c, a + TOTAL)
    sweep(b, ring, [(0, 0, CREAM), (0, Z_HEAD, None)])                  # back of the shelves
    sweep(b, TRACK, [(0, Z_TOP - .06, CREAM), (0, H, None)], closed=True)
    back = [V(x, y, Z_TOP - .06) for x, y in TRACK if y > Y_DOOR + 1e-4]     # ledge behind the flat piece
    fill(b, [V(-CHORD, Y_DOOR, Z_TOP - .06)] + back + [V(CHORD, Y_DOOR, Z_TOP - .06)], CREAM, Z)
    b.build(col)

    build_panels(col)

    b = Builder("Header", pad=.05)                                       # one continuous band over all displays
    dp = DEEP + .05
    sweep(b, P, [(0, Z_HEAD, CREAM), (dp - .02, Z_HEAD, GOLD), (dp, Z_HEAD, GOLD), (dp, Z_HEAD + .035, CREAM), (dp - .012, Z_HEAD + .035, CREAM),
                 (dp - .012, Z_TOP - .06, GOLD), (dp + .02, Z_TOP - .06, GOLD), (dp + .02, Z_TOP - .01, GOLD), (dp + .01, Z_TOP, GOLD),
                 (dp - .02, Z_TOP, CREAM), (dp - .02, Z_TOP - .06, CREAM), (0, Z_TOP - .06, None)], closed=True)
    b.build(col)
    b = Builder("LED_Header", pad=.02)
    sweep(b, P, [(.20, Z_TOP - .055, LED), (.16, Z_TOP - .055, None)], closed=True)
    b.build(col)

    b = Builder("Trim_Cornice", pad=.04)
    sweep(b, TRACK, [(0, H - .30, GOLD), (.03, H - .28, GOLD), (.03, H - .24, PLASTER), (.015, H - .23, PLASTER), (.015, H - .12, GOLD),
                 (.08, H - .10, GOLD), (.08, H - .05, PLASTER), (.14, H, None)], closed=True)
    b.build(col)


def build_panels(col):
    """One stitched seam round the upper wall, open behind the hall name."""
    total, z, k = lengths(TRACK)[-1], 3.98, .16
    mid = nearest(TRACK, 0, -S - R)
    b = Builder("Orn_Stitches", pad=.01)
    n = int(total / k)
    for i in range(n):
        u = (i + .5) * total / n
        d = abs((u - mid) % total)
        if min(d, total - d) < 1.95:
            continue
        f = frame_at(TRACK, u, .006, z)
        b.smooth_group()
        quad(b, [f.p(-.05, -.008), f.p(.05, -.008), f.p(.05, .008), f.p(-.05, .008)], NAVY, f.n)
    b.build(col)


def solid(b, u0, u1, z1=Z_HEAD):
    """Closed piece of wall in line with the front of the displays."""
    p = piece(P, u0, u1)
    sweep(b, p, [(DEEP - .03, 0, GOLD), (DEEP - .03, .10, CREAM), (DEEP, .10, CREAM), (DEEP, z1, None)])


def fin(b, led, u, w=.20):
    """Upright between two bays with a slim light line, like the side stripe of a shoe. led=None: no light line."""
    post(b, P, u, w, 0, DEEP + .04, .10, Z_HEAD, CREAM)
    post(b, P, u, w + .02, 0, DEEP + .055, 0, .10, GOLD)
    for s in (-1, 1):
        post(b, P, u + s * (w / 2 - .008), .016, DEEP + .038, DEEP + .050, .10, Z_HEAD, GOLD)
    if not led:
        return
    p = piece(P, u - w / 2, u + w / 2)                                    # the upright is flat, also where the wall is curved
    t = Vector((p[-1][0] - p[0][0], p[-1][1] - p[0][1], 0)).normalized()
    n = Vector((t.y, -t.x, 0))
    f = Flat(Vector(((p[0][0] + p[-1][0]) / 2, (p[0][1] + p[-1][1]) / 2, 0)) + n * (DEEP + .042), t, Z, n)
    quad(led, [f.p(-.012, .30), f.p(.012, .30), f.p(.012, Z_HEAD - .20), f.p(-.012, Z_HEAD - .20)], LED, f.n)


def base(b, u0, u1, doors):
    """Closed cabinets under the shelves."""
    p = piece(P, u0, u1)
    sweep(b, p, [(DEEP - .08, 0, GOLD), (DEEP - .08, .10, CREAM), (DEEP - .035, .10, CREAM), (DEEP - .035, Z_DECK - .04, None)])
    for i in range(doors):
        a, c = u0 + (u1 - u0) * i / doors + .005, u0 + (u1 - u0) * (i + 1) / doors - .005
        q = piece(P, a, c)
        sweep(b, q, [(DEEP - .035, .105, CREAM), (DEEP - .018, .105, CREAM), (DEEP - .018, Z_DECK - .046, CREAM), (DEEP - .035, Z_DECK - .046, None)],
              caps=CREAM)
        post(b, P, (a + c) / 2, .16, DEEP - .018, DEEP + .004, Z_DECK - .10, Z_DECK - .088, GOLD)
    shelf(b, p, DEEP, Z_DECK, t=.04, lip=.045, caps=False)


def shelf_bay(b, led, u0, u1, tiers=5, doors=3, back=None):
    base(b, u0, u1, doors)
    p = piece(P, u0, u1)
    step = (Z_HEAD - Z_DECK) / tiers
    if back:
        sweep(b, p, [(.012, Z_DECK - .01, back), (.012, Z_HEAD, None)])
    for i in range(1, tiers):
        shelf(b, p, .42, Z_DECK + i * step, caps=False)
        strip(led, p, .05, .075, Z_DECK + i * step - .030)
    strip(led, p, .05, .075, Z_HEAD - .002)


def box_bay(b, led, u0, u1, cols=3, rows=5, doors=3):
    """Grid of lit boxes, one pair of shoes each."""
    base(b, u0, u1, doors)
    p, t = piece(P, u0, u1), .030
    step = (Z_HEAD - Z_DECK) / rows
    for i in range(1, rows):
        z = Z_DECK + i * step
        sweep(b, p, [(0, z - t, CREAM), (.46, z - t, GOLD), (.472, z - t, GOLD), (.472, z, GOLD), (.46, z, CREAM), (0, z, None)], loop=True)
    for i in range(1, cols):
        u = u0 + (u1 - u0) * i / cols
        post(b, P, u, t, 0, .46, Z_DECK, Z_HEAD, CREAM)
        post(b, P, u, t, .46, .473, Z_DECK, Z_HEAD, GOLD)
    for i in range(1, rows + 1):
        strip(led, p, .05, .075, Z_DECK + i * step - (t if i < rows else 0) - .002)


def podium_bay(b, led, u0, u1):
    """Middle of the feature wall: a winners' podium in a lit niche, for the three hero pairs."""
    p, u = piece(P, u0, u1), (u0 + u1) / 2
    sweep(b, p, [(DEEP - .08, 0, GOLD), (DEEP - .08, .10, CREAM), (DEEP - .035, .10, CREAM), (DEEP - .035, .36, GOLD), (DEEP, .36, GOLD),
                 (DEEP, .405, GOLD), (DEEP - .012, .405, CREAM), (0, .40, None)])
    sweep(b, p, [(.010, .38, NAVY), (.010, Z_HEAD, None)])
    w = (u1 - u0 - .30) / 3
    for i, h in ((-1, .95), (0, 1.30), (1, .72)):
        c = u + i * w
        post(b, P, c, w - .004, 0, DEEP - .10, .40, h - .05, CREAM)
        post(b, P, c, w + .02, 0, DEEP - .085, h - .05, h, GOLD, CREAM)
        f = frame_at(P, c, DEEP - .075, .40)
        for k in range(2 + (i == 0) - (i == 1) + (i == -1) * 0):          # gold bars: 3 = first, 2 = second, 1 = third
            x = (k - ((2 + (i == 0) - (i == 1)) - 1) / 2) * .07
            quad(b, [f.p(x - .016, .10), f.p(x + .016, .10), f.p(x + .016, .24), f.p(x - .016, .24)], GOLD, f.n)
        r = frame_at(P, c, .012, h + (.40 if i == 0 else .36))            # light ring behind each pair
        ring = [(.25 * math.cos(2 * math.pi * k / 24), .25 * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        ring.append(ring[0])
        sweep(b, ring, [(.014, 0, GOLD), (.014, .02, GOLD), (0, .02, None)], r, closed=True)
        sweep(led, ring, [(0, .014, LED), (-.022, .014, None)], r, closed=True)
    strip(led, p, .05, .075, Z_HEAD - .002)


def wave_wall(b, led, u0, u1, a0, a1, pitch=.19):
    """Quiet wall beside the podium: soft vertical waves above a low plinth, washed by a hidden light. a0, a1 = angles on the round end."""
    p = piece(P, u0, u1)
    sweep(b, p, [(DEEP - .08, 0, GOLD), (DEEP - .08, .10, CREAM), (DEEP - .035, .10, CREAM), (DEEP - .035, .36, GOLD), (DEEP, .36, GOLD),
                 (DEEP, .405, GOLD), (DEEP - .012, .405, CREAM), (.30, .400, None)])
    n = round(math.radians(abs(a1 - a0)) * R / pitch) * 6

    def row(z):
        out = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            d = .36 + .045 * math.sin(math.pi * i / 6) ** 2
            out.append(V((R - d) * math.cos(a), -S + (R - d) * math.sin(a), z))
        return out
    b.smooth_group()
    sheet(b, [row(.395), row(Z_HEAD)], CREAM, V(-math.cos(math.radians(a0)), -math.sin(math.radians(a0)), 0))
    strip(led, p, .455, .480, Z_HEAD - .002)


def build_displays(col):
    led = Builder("LED_Shelves", pad=.02)
    fins = Builder("Display_Fins", pad=.03)
    h = .10
    b = Builder("Display_Podium", pad=.03)
    podium_bay(b, led, FEATURE[2] + h, FEATURE[3] - h)
    b.build(col)
    for name, i in (("Right", 0), ("Left", 3)):                           # each wall takes the place of two bays
        b = Builder("Wall_Wave_" + name, pad=.04)
        wave_wall(b, led, FEATURE[i] + h, FEATURE[i + 2] - h, -20 - 28 * i, -20 - 28 * (i + 2))
        b.build(col)
    for name, us in (("Right", RIGHT), ("Left", LEFT)):
        for i, (a, c) in enumerate(zip(us, us[1:]), 1):
            b = Builder("Display_%s_%d" % (name, i), pad=.03)
            if i == 2:
                shelf_bay(b, led, a + h, c - h)
            else:
                box_bay(b, led, a + h, c - h)
            b.build(col)
    b = Builder("Wall_Piers", pad=.04)
    solid(b, RIGHT[-1] + h, FEATURE[0] - h)
    solid(b, FEATURE[-1] + h, LEFT[0] + TOTAL - h)
    solid(b, ENTRY_R[-1] + h, RIGHT[0] - h)
    solid(b, LEFT[-1] + h, ENTRY_L[0] - h)
    solid(b, ENTRY_R[0] + h, ENTRY_R[1] - h)
    solid(b, ENTRY_L[1] + h, ENTRY_L[2] - h)
    b.build(col)
    b = Builder("Wall_Entry", pad=.04)
    solid(b, ENTRY_R[1] + h, ENTRY_R[2] - h)
    solid(b, ENTRY_L[0] + h, ENTRY_L[1] - h)
    b.build(col)
    plain = FEATURE[0], FEATURE[5], RIGHT[0], LEFT[3], ENTRY_R[0], ENTRY_L[2]      # next to a plain wall or the door
    for u in FEATURE[:1] + FEATURE[2:4] + FEATURE[5:] + RIGHT + LEFT + ENTRY_R + ENTRY_L:
        fin(fins, None if u in plain else led, u)
    fins.build(col)
    led.build(col)


# ------------------------------------------------------------------ ENTRANCE
def build_door(col):
    b, w, h, deep = Builder("Door", pad=.04), DOOR_W, DOOR_H, -.30
    f = Plane((0, Y_DOOR - DEEP, 0), (1, 0, 0), Z)
    for s in (-1, 1):
        x0, x1 = sorted((s * w, s * CHORD))
        b.rect(f, x0, x1, 0, h, CREAM)
    b.rect(f, -CHORD, CHORD, h, Z_HEAD, CREAM)
    for a, c, n in (((-w, 0), (-w, h), f.x), ((w, h), (w, 0), -f.x), ((-w, h), (w, h), -Z)):
        b.smooth_group()
        quad(b, [f.p(*a, 0), f.p(*c, 0), f.p(*c, deep), f.p(*a, deep)], CREAM, n)
    quad(b, [f.p(-w, .003, .05), f.p(w, .003, .05), f.p(w, .003, deep), f.p(-w, .003, deep)], MARBLE_D, Z)     # 3 mm over the floor, which runs under it
    for x0, x1 in ((-w, 0), (0, w)):
        b.panel(f, (x0 + x1) / 2, 0, w, h, [(0, deep, MARBLE_L), (.12, deep, GOLD), (.145, deep + .012, GOLD), (.17, deep, MARBLE_L)], MARBLE_L)
    for x in (-.09, .09):
        box_on(b, f, x - .016, x + .016, .80, 1.70, deep, deep + .055, GOLD)
    b.smooth_group()
    b.sweep_facet(f, [(-w, 0), (-w, h), (w, h), (w, 0)], [(0, 0), (0, .03), (.05, .05), (.11, .05), (.14, .02), (.14, 0)], GOLD)
    b.build(col)


# ------------------------------------------------------------------ CEILING: two calm steps with hidden light
RINGS = ((1.40, H), (2.45, H + .36))      # distance of each edge from the wall, height of the flat part before it


def build_ceiling(col):
    b, led = Builder("Ceiling", pad=.05), Builder("LED_Cove", pad=.02)
    sec, start = [], 0.0
    for d, z in RINGS:
        sec += [(start, z, PLASTER), (d - .05, z, GOLD), (d, z, GOLD), (d, z - .03, GOLD), (d + .03, z - .03, GOLD), (d + .03, z + .09, PLASTER),
                (d - .24, z + .09, PLASTER)]
        sweep(led, TRACK, [(d - .06, z + .095, LED), (d - .14, z + .095, None)], closed=True)
        start = d - .30
    top = RINGS[-1][1] + .36
    sec += [(start, top, PLASTER), (4.2, top, None)]
    sweep(b, TRACK, sec, closed=True)
    fill(b, [V(x, y, top) for x, y in inside(4.2)[:-1]], PLASTER, -Z)
    b.build(col)
    led.build(col)

    b = Builder("Ceiling_Downlights", pad=.02)
    ring = offset_path(TRACK, -.62, True)
    n = 18
    for i in range(n):
        x, y = piece(ring, lengths(ring)[-1] * i / n, lengths(ring)[-1] * i / n + .02)[0]
        disc_light(b, x, y, H, "d%d" % i, light=True)
    b.build(col)


def build_signs(col):
    f = frame_at(P, on_arc(-90), .32, 3.98)
    a = bpy.data.objects.new("Anchor_Sign_Main", None)
    a.location = f.p(0, 0)
    col.objects.link(a)


def main():
    col = fresh_collection()
    fixture_materials()
    build_floor(col)
    build_walls(col)
    build_displays(col)
    build_door(col)
    build_ceiling(col)
    build_signs(col)
    finish(col)


if __name__ == "__main__":
    main()
