"""Settings of the Gallery Hall. Every option is explained in common/pipeline/core.py (DEFAULTS)."""
ID, TITLE = "GalleryHall", "Gallery Hall"
ROOM_MIN, ROOM_MAX = (-5.5, -14, 0), (5.5, 16, 6.3)            # top = height of the soft lamps, so their reflections sit right
PROBE = (0, 3, 2.6)
LOW_CEILING = (4.0, 100, 5.30)                                     # the vaults rise above the side aisles
EYES = [(x, y, 1.7) for x in (-3, 0, 3) for y in (14.8, 11, 7, 2, -2, -6)] + [(s * 4.5, y, 1.7) for s in (-1, 1) for y in (8.2, -1)] + \
       [(0, -8.2, 2.2), (0, -11.5, 2.6), (4.2, -11.8, 2.6), (-4.2, -11.8, 2.6)]
warm = (1, .87, .70)                                               # about 3000 K


def LIGHTS(rig):
    rig.glow("LED_*", 11, colour=(1, .86, .66))
    rig.glow("Downlights_*", 8, colour=warm)
    rig.glow("Sconces", 14, colour=(1, .82, .58))
    for y in (13.6, 9.5, 5.5, 1.5, -2.5, -7):                               # soft fill under the vault
        rig.area((0, y, 6.3), 95, 3.6, colour=(1, .90, .77))
    rig.area((0, -11.6, 5.9), 45, 2.0, colour=(1, .88, .70))
    for s in (-1, 1):
        rig.area((s * 3.6, -11.8, 4.45), 22, 1.8, colour=(1, .88, .72))
    for p in rig.discs("Downlights_Aisles"):
        rig.spot((p.x, p.y, p.z - .05), 46, angle=2.1, blend=.8, soft=.08, colour=(1, .90, .77))


def FINISH(light, position, normal, mask, layout):
    """Calmer hidden light. At the foot of the vaults it was five times brighter than the ceiling and burned out to white.
    The brighter a spot, the more it is dimmed, so the ceiling keeps its look; the far end is dimmed most."""
    x, y, z = abs(position[..., 0]), position[..., 1], position[..., 2]

    def ramp(v, a, b):
        t = ((v - a) / (b - a)).clip(0, 1)
        return t * t * (3 - 2 * t)
    vault, rear = z > 6.0, ramp(-y, 3.5, 8.5)
    small = ramp(-y, 9.12, 9.6) * (x < 2.12) * vault                       # narrow: its light is packed closer
    band = (y < -13.6) * (z > 4.50) * (z < 5.31) * (1 - ramp(x, 1.2, 2.9))  # middle of the gold band over the niche
    light *= (1 - .38 * small - .43 * band)[..., None]
    glow = (light.mean(-1) - .45).clip(0, None) * (z > 5.28) * (x < 4.4)
    keep = 1 / (1 + (.6 + .4 * rear) * glow)
    light *= keep[..., None]
    light[..., 0] *= 1 + .08 * (1 - keep)                                   # less of the whiter strip leaves a warmer light
    light[..., 2] *= 1 - .08 * (1 - keep)
    light *= (1 + vault * (.44 - .173 * rear))[..., None]                   # overall level of the ceiling


ATLAS_SCALE = (("LED_*", .3), ("Floor_Under", .05), ("Wall_Sign_*", 1.8), ("Sign_Dept_*", .6), ("Downlights_*", .5), ("*Greek_Key", .5), ("*Blocks", .6),
               ("Vault_Rosettes", .6), ("Plant_*", .6))
LIGHT_SIZE = 1024
LIFT_KEEP = ("Sign_*", "Balustrades")                              # approved: they stay as they are
CULL = True                                                        # drop faces nobody can see
CULL_KEEP = ("Door_*", "Sign_Dept_*")
CULL_SOFT = ("Plant_*", "Column*", "Pilaster*", "Vault_Rosettes", "Balustrades")
PIVOTS = ("Door_*", "Sign_Dept_*")                                 # doors turn on their hinges, names can be replaced


def ZONE(name, centre):
    x, y, z = centre
    if name.startswith("Floor"):
        return "Hall_Floor"
    if name.startswith(("Vault", "Entablature", "LED")):
        return "Hall_Vault"
    if y < -7:
        return "Hall_Rear"
    return "Hall_Left" if x > 3.5 else "Hall_Right" if x < -3.5 else "Hall_Center"


EXPOSURE, LED_GLOW = -.10, 4.5
VIEWS = {
    "1_main": ((0, 15.6, 1.75), (0, -14, 2.55), 15.5),
    "2_portal": ((-2.6, 8.9, 1.7), (5.5, 7.9, 2.45), 21),
    "3_stairs": ((-1.2, -1.5, 1.7), (.3, -14, 2.9), 23),
    "4_vault": ((0, 9.5, 1.6), (0, 1.5, 6.4), 17),
    "5_back": ((.9, -9.1, 2.55), (-.9, 16, 2.6), 17),
}
