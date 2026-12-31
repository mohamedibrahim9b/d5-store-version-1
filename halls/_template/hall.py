"""Settings of the Template Hall. Every option is explained in common/pipeline/core.py (DEFAULTS).

Positions are Blender metres: +Z up, the door wall is at -Y.
"""
ID, TITLE = "TemplateHall", "Template Hall"
width, length, height = 12.0, 16.0, 5.0                            # keep in step with build.py
ROOM_MIN, ROOM_MAX = (-width / 2, -length / 2, 0), (width / 2, length / 2, height)
PROBE = (0, 0, 2.0)
EYES = [(x, y, z) for x in (-4.5, 0, 4.5) for y in (-6, 0, 6) for z in (1.2, 2.0)]


def LIGHTS(rig):
    """Names of the lights and their options: common/pipeline/bake.py, class Rig."""
    rig.glow("*", 9)                                               # ceiling strip and lamp discs
    for y in (-5, 0, 5):                                           # soft fill
        rig.area((0, y, height - .4), 70, 3.0)
    for p in rig.discs("Ceiling_Downlights"):
        rig.spot((p.x, p.y, p.z - .05), 55, angle=1.7, blend=.6, soft=.06)


ATLAS_SCALE = (("LED_*", .35), ("Trim_Dentils", .6), ("Column*", .6))
LIGHT_SIZE = 1024                                                  # bake at 2048, ship at 1024 (thin walls stay clean at 2048)
CULL = True                                                        # drop faces nobody can see
CULL_KEEP = ()                                                     # meshes never culled, e.g. ("Door_*",)
CULL_SOFT = ("Column*",)                                           # culled only when all their neighbours are hidden (see core.py)
PIVOTS = ("Sign_*",)                                               # own objects: doors (origin at the hinge, e.g. "Door_*") and signs
                                                                   # with solid letters, which get a soft picture for the distance


def ZONE(name, centre):
    """Name of the Unity mesh a face belongs to. Fewer meshes = fewer draw calls."""
    x, y, z = centre
    if z < .02:
        return "Hall_Floor"
    if z > height - .3:
        return "Hall_Ceiling"
    return "Hall_Walls_Door" if y < 0 else "Hall_Walls_Entry"


EXPOSURE, LED_GLOW = 0.0, 4.5
VIEWS = {
    "1_main": ((0, 7.4, 1.6), (0, -8, 2.2), 18),
    "2_corner": ((4.8, 6.6, 1.6), (-3, -5, 2.0), 20),
    "3_ceiling": ((0, 4.0, 1.6), (0, -1.5, 5), 18),
}
