"""Settings of the Sneakers Hall. Every option is explained in common/pipeline/core.py (DEFAULTS)."""
ID, TITLE = "SneakersHall", "Sneakers Hall"
ROOM_MIN, ROOM_MAX = (-4.9, -8.05, 0), (4.9, 8.05, 4.75)     # top = flat ceiling around the cove
PROBE = (0, 0, 2.2)
EYES = [(x, y, z) for x in (-3, 0, 3) for y in (-5, -1.8, 1.8, 5) for z in (1.2, 2.0)]
LIMIT = 60000
LIGHT_SIZE = 1024                                                  # bake at 2048, shrink to 1024 at export (never bake at 1024)


def LIGHTS(rig):
    rig.glow("LED_Cove", 9, colour=(1, .88, .72))
    rig.glow("LED_Header", 9, colour=(1, .86, .68))
    rig.glow("LED_Shelves", 7, colour=(1, .82, .60))
    rig.glow("Ceiling*", 6, colour=(1, .90, .76))                   # track lines and lamps
    for y in (-5.6, -2, 2, 5.6):
        rig.area((0, y, 4.0), 46, 2.4, colour=(1, .91, .80))
    for p in rig.discs("Ceiling_Downlights"):
        rig.spot((p.x, p.y, p.z - .05), 26, angle=1.7, blend=.6, soft=.06, colour=(1, .90, .78))


ATLAS_SCALE = (("LED_*", .3), ("Wall_Wave_*", 1.5))
CULL = True


def ZONE(name, centre):
    x, y, z = centre
    if z < .02:
        return "Hall_Floor"
    if z > 4.45:
        return "Hall_Ceiling"
    return "Hall_Feature" if y < -3.6 else "Hall_Entry" if y > 3.6 else "Hall_Right" if x > 0 else "Hall_Left"


SIGNS = {"Main": (0, -1, 0)}
EXPOSURE, LED_GLOW = .15, 4.5
UNITY_FILTER = (.962, .974, .998)                                  # measured against the Blender pictures
VIEWS = {
    "1_main": ((0, 7.0, 1.6), (0, -7, 2.35), 16),
    "2_side": ((-2.8, 3.6, 1.6), (4.6, -2.4, 1.9), 17),
    "3_entry": ((.8, -6.2, 1.6), (-.2, 7, 2.2), 16),
    "4_shelves": ((0, -3.4, 1.6), (1.7, -7.7, 1.8), 21),
}
