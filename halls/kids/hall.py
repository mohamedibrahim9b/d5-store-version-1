"""Settings of the Kids Hall. Every option is explained in common/pipeline/core.py (DEFAULTS)."""
ID, TITLE = "KidsHall", "Kids Hall"
ROOM_MIN, ROOM_MAX = (-5.46, -5.46, 0), (5.46, 5.46, 4.1)   # top = height of the soft lamps, so their reflections sit right
PROBE = (0, 0, 2.0)
EYES = [(x, y, z) for x, y in ((0, 0), (3.2, 0), (-3.2, 0), (0, 3.2), (0, -3.2), (1.4, 1.4), (-1.4, -1.4), (3.8, 1.1), (-3.8, -1.1), (1.1, -3.8))
        for z in (1.0, 1.8)]
LIMIT = 60000
LIGHT_SIZE = 1024                                                  # bake at 2048, shrink to 1024 at export (never bake at 1024)


def LIGHTS(rig):
    rig.glow("LED_Cove", 14, colour=(1, .90, .76))
    rig.glow("LED_Ledge", 9, colour=(1, .90, .76))
    rig.glow("LED_Shelves", 6, colour=(1, .86, .68))
    rig.glow("Ceiling_Downlights", 5, colour=(1, .92, .80))
    rig.area((0, 0, 4.0), 70, 3.1, colour=(1, .94, .86), shape="DISK")
    for x, y in ((3.3, 0), (-3.3, 0), (0, 3.3), (0, -3.3)):
        rig.area((x, y, 4.05), 30, 1.8, colour=(1, .94, .86), shape="DISK")
    for p in rig.discs("Ceiling_Downlights"):
        rig.spot((p.x, p.y, p.z - .05), 16, angle=1.7, blend=.6, soft=.06, colour=(1, .92, .82))


ATLAS_SCALE = (("LED_*", .3), ("Orn_*", .7))
CULL = True


def ZONE(name, centre):
    x, y, z = centre
    if z < .02:
        return "Hall_Floor"
    if z > 3.9:
        return "Hall_Ceiling"
    return ("Hall_Right" if x > 0 else "Hall_Left") if abs(x) > abs(y) else ("Hall_Entry" if y > 0 else "Hall_Main")


SIGNS = {"Main": (0, -1, 0)}
EXPOSURE, LED_GLOW = 0.0, 4.5
VIEWS = {
    "1_main": ((0, 4.15, 1.55), (0, -5, 2.2), 14),
    "2_side": ((-2.0, .9, 1.55), (5.0, -.6, 1.75), 17),
    "3_entry": ((.7, -4.1, 1.55), (-.1, 5, 2.1), 15),
    "4_tent": ((0, 3.4, 1.5), (0, -1.0, 4.8), 14),
}
