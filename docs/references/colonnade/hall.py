"""Settings of the Colonnade Hall. Every option is explained in common/pipeline/core.py (DEFAULTS)."""
ID, TITLE = "ColonnadeHall", "Colonnade Hall"
ROOM_MIN, ROOM_MAX = (-10, -15, 0), (10, 15, 7)
PROBE = (0, 0, 2.6)
EYES = [(0, 0, 1.7), (0, 9, 1.7), (0, -7, 1.7), (7.5, 3, 1.7), (-7.5, 3, 1.7), (0, -13, 2.6), (2, -9, 3.5),
        (-2, -13.5, 2.4), (7, -13, 2.6), (-7, -13, 2.6), (0, 13, 1.7), (7, 13, 1.7), (-7, 13, 1.7)]


def LIGHTS(rig):
    rig.glow("*", 9, colour=(1, .87, .70))
    for y in (13, 8.5, 2.5, -3.5, -8.75, -13):                     # soft fill in every bay of nave and aisles
        rig.area((0, y, 5.9), 85, 4.0)
        for x in (-7.5, 7.5):
            rig.area((x, y, 6.3), 26, 2.2)
    for p in rig.discs("Ceiling_Downlights"):
        rig.spot((p.x, p.y, p.z - .05), 55, angle=1.7, blend=.6, soft=.06)
    for x in (-3.6, 3.6):                                          # sconces beside the portal
        rig.point((x, -14.7, 3.45), 14)
    rig.spot((0, -14.8, 4.35), 45, angle=1.9, blend=.7, soft=.1)   # inside the door recess


ATLAS_SCALE = (("LED_*", .35), ("*Capital*", .6), ("*Dentil*", .6), ("*Rosette*", .6))

LIGHT_SIZE = 1024


def ZONE(name, centre):
    x, y, z = centre
    if z < .02:
        return "Hall_Floor"
    if z > 6.35:
        return "Hall_Ceiling"
    if abs(y) > 9.5:
        return "Hall_Portal" if y < 0 else "Hall_Entry"
    return "Hall_Left" if x > 3.5 else "Hall_Right" if x < -3.5 else "Hall_Center"


EXPOSURE, LED_GLOW = -0.30, 5.0
VIEWS = {
    "1_main": ((0, 14.3, 1.6), (0, -15, 2.6), 17),
    "2_portal": ((-1.8, -3.0, 1.8), (.4, -15, 2.9), 30),
    "3_aisle": ((8.4, 11.0, 1.7), (-2, -3, 2.6), 18),
}
