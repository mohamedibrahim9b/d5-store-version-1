"""Template Hall: a small finished room that shows the shared parts. Change it into your own hall.

Build it with:  python showroom.py build <folder>
The door wall is at Blender -Y (Unity +Z). All sizes are metres.
"""
import sys
from pathlib import Path

# the project root is the first parent that has a common/ folder (works for halls/ and exhibitions/<name>/)
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "common").is_dir())
sys.path.insert(0, str(ROOT / "common"))
from build_lib import *  # noqa: E402,F403  shared materials, Builder and ornaments
from classic_lib import fluted_column, place  # noqa: E402  columns; classic_lib's own sweep differs, so import only these

NAME = "TemplateHall"
W, D, H = 6.0, 8.0, 5.0                 # half width, half length, ceiling height
DOOR_W, DOOR_H = 1.2, 3.0               # half width and height of the door
COVE_W, COVE_D = 3.6, 5.4               # half size of the lit ceiling recess
configure(__file__, NAME)

DOOR = Plane((0, -D, 0), (-1, 0, 0), Z)
ENTRY = Plane((0, D, 0), (1, 0, 0), Z)
LEFT = Plane((-W, 0, 0), (0, 1, 0), Z)
RIGHT = Plane((W, 0, 0), (0, -1, 0), Z)
CEILING = Plane((0, 0, H), (1, 0, 0), (0, -1, 0))
CORNERS = [(-W, -D), (-W, D), (W, D), (W, -D), (-W, -D)]            # clockwise, closed


def build_floor(col):
    b = Builder("Floor")
    floor_field(b, np.random.default_rng(3), cuts(-W, W, 1.5), cuts(-D, D, 1.6), 0.0)
    b.build(col)


def build_walls(col):
    b, corners = Builder("Walls"), Builder("Orn_Wall_Corners", pad=0.02)
    low, high = 0.45, 4.25                                          # panel bottom and top
    for wall, half, bays in ((LEFT, D, 4), (RIGHT, D, 4), (ENTRY, W, 3)):
        xs = cuts(-half, half, 2 * half / bays)
        for a, c in zip(xs, xs[1:]):
            wall_with_panels(b, corners, wall, a, c, 0, H, [(a + .45, c - .45, low, high)])
    for a, c in ((-W, -DOOR_W), (DOOR_W, W)):
        wall_with_panels(b, corners, DOOR, a, c, 0, H, [(a + .75, c - .75, low, high)])
    b.rect(DOOR, -DOOR_W, DOOR_W, DOOR_H, H, MARBLE_W)
    b.build(col)
    corners.build(col)


def build_columns(col):
    """Two pairs of fluted columns on the side walls: place() makes the first copy and shares its mesh for the rest."""
    spots = [((s * (W - .75), y, 0), 0) for y in (-2.6, 2.6) for s in (-1, 1)]
    place(col, fluted_column(col, "Column", 0, H - .02), "Column", spots)


def build_door(col):
    b, w, h, deep = Builder("Door"), DOOR_W, DOOR_H, -0.20
    for a, c, n in (((-w, 0), (-w, h), DOOR.x), ((w, h), (w, 0), -DOOR.x), ((-w, h), (w, h), -Z)):
        b.smooth_group()                                            # sides and top of the opening
        quad(b, [DOOR.p(*a, 0), DOOR.p(*c, 0), DOOR.p(*c, deep), DOOR.p(*a, deep)], MARBLE_L, n)
    quad(b, [DOOR.p(-w, 0, 0), DOOR.p(w, 0, 0), DOOR.p(w, 0, deep), DOOR.p(-w, 0, deep)], MARBLE_D, Z)
    for x0, x1 in ((-w, 0), (0, w)):                                # two leaves with a gold line
        b.panel(DOOR, (x0 + x1) / 2, 0, w, h, [(0, deep, MARBLE_L), (.14, deep, GOLD), (.17, deep + .012, GOLD),
                                              (.20, deep, MARBLE_L)], MARBLE_L)
    for x in (-.10, .10):
        box_on(b, DOOR, x - .02, x + .02, 1.0, 1.35, deep, deep + .05, GOLD)
    b.smooth_group()                                                # frame, listed from the opening outwards
    b.sweep_facet(DOOR, [(-w, 0), (-w, h), (w, h), (w, 0)],
                  [(0, 0), (0, .03), (.04, .06), (.13, .06), (.17, .08), (.20, .05), (.20, 0)], GOLD)
    b.build(col)


def build_trims(col):
    b = Builder("Trim_Skirting")
    skirt = [(-DOOR_W - .20, -D), (-W, -D), (-W, D), (W, D), (W, -D), (DOOR_W + .20, -D)]
    sweep(b, skirt, [(.045, 0), (.045, .16), (.028, .19), (0, .22)], MARBLE_L)
    b.build(col)
    b = Builder("Trim_Cornice")
    sweep(b, CORNERS, [(0, 4.44), (.03, 4.46), (.03, 4.52), (.012, 4.53)], GOLD, True)
    sweep(b, CORNERS, [(.012, 4.53), (.012, 4.70)], PLASTER, True)
    sweep(b, CORNERS, [(.012, 4.70), (.09, 4.72), (.09, 4.77), (.15, 4.86), (.17, 4.90), (.22, 4.93), (.22, H)],
          GOLD, True)
    b.build(col)
    b = Builder("Trim_Dentils", pad=0.02)
    dentils(b, CORNERS, 4.55, 4.68, .06, inset=.012)
    b.build(col)


def build_ceiling(col):
    b, w, d = Builder("Ceiling"), COVE_W, COVE_D
    for x0, x1, y0, y1 in ((-W, -w, -D, D), (w, W, -D, D), (-w, w, -D, -d), (-w, w, d, D)):
        xs, ys = cuts(x0, x1, 3), cuts(y0, y1, 3, (-d, d) if x1 - x0 < 3 else ())
        for a, c in zip(xs, xs[1:]):
            for e, f in zip(ys, ys[1:]):
                quad(b, [V(a, e, H), V(c, e, H), V(c, f, H), V(a, f, H)], PLASTER, -Z)
    b.panel(CEILING, 0, -d, 2 * w, 2 * d, COVE, PLASTER)            # recess with a hidden shelf
    b.build(col)

    b = Builder("LED_Cove", pad=0.02)                               # warm strip lying on the shelf
    shelf = Plane((0, 0, H + .235), (1, 0, 0), (0, 1, 0))
    a, c = .20, .33
    for x0, x1, y0, y1 in ((-w + a, w - a, -d + a, -d + c), (-w + a, w - a, d - c, d - a),
                           (-w + a, -w + c, -d + c, d - c), (w - c, w - a, -d + c, d - c)):
        quad(b, [shelf.p(x0, y0), shelf.p(x1, y0), shelf.p(x1, y1), shelf.p(x0, y1)], LED, Z)
    b.build(col)

    b = Builder("Ceiling_Rosette", pad=0.03)
    rosette(b, 0, 0, H - COVE[-1][1], 1.5)
    b.build(col)
    b, n = Builder("Ceiling_Downlights", pad=0.02), 0
    for x in (-W + 1.2, W - 1.2):
        for y in (-6, -3, 0, 3, 6):
            n += 1
            disc_light(b, x, y, H, "lamp%d" % n)
    b.build(col)


def main():
    col = fresh_collection()
    make_materials()
    build_floor(col)
    build_walls(col)
    build_columns(col)
    build_door(col)
    build_trims(col)
    build_ceiling(col)
    finish(col)


if __name__ == "__main__":
    main()
