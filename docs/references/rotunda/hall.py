"""Settings of the Rotunda Hall. Every option is explained in common/pipeline/core.py (DEFAULTS)."""
import math

ID, TITLE = "RotundaHall", "Rotunda Hall"
ROOM_MIN, ROOM_MAX = (-6.26, -6.26, 0), (6.26, 6.26, 4.56)
ROUND = (5.8, 3.75)
PROBE = (0, 0, 2.0)


def _ring(radius, count, turn=0.0):
    return [(radius * math.cos(a), radius * math.sin(a)) for a in (i * 2 * math.pi / count + turn for i in range(count))]


EYES = [(x, y, z) for i, (x, y) in enumerate([(0, 0)] + _ring(2.4, 6) + _ring(4.0, 10, .2) + _ring(4.7, 14, .1))
        for z in ((.9, 2.1) if i % 2 else (1.5, 2.4))]

# Light. The reflections use their own mix, so the gold stays calm while the room is bright.
GROUPS = {"cove": (.15, .50), "spot": (1.6, 1.3), "fill": (.38, .25)}
BOUNCES, CLAMP = 10, 6


def LIGHTS(rig):
    rig.glow("*", 30, group="cove")
    rig.glow("LED_Cove_3", 14, group="cove")                       # dome cove
    trims = rig.discs("Ceiling_Spot_Trims")
    for p in trims:                                                # do not narrow the angle: it leaves patches on the doors
        rig.spot((p.x, p.y, p.z - .076), 60, colour=(1, .92, .82), group="spot")
    rig.area((0, 0, 3.50), 300, 6.4, colour=(1, .93, .84), shape="DISK", spread=math.radians(150), group="fill")


def FINISH(light, position, normal, mask, layout):
    """Even out the thin ledge above each door, where the spots leave hard streaks."""
    import cv2
    import numpy as np
    size = mask.shape[0]
    facing = normal[..., :3] * 2 - 1
    for side in ("Left", "Center", "Right"):
        scale, _, ox, oy = layout["Orn_Door_" + side]
        x0, y0, n = int(ox * size), int(oy * size), int(scale * size) + 2
        box = np.zeros_like(mask)
        box[max(y0, 0):y0 + n, x0:x0 + n] = True
        z = position[..., 2]
        at = np.nonzero(box & mask & (z > 2.652) & (z < 2.700) & (abs(facing[..., 2]) < .6))
        if not len(at[0]):
            continue
        p = position[at][:, :2]
        p = p - p.mean(0)
        t = p @ np.linalg.svd(p[::7], full_matrices=False)[2][0]   # distance along the ledge
        i = np.clip(np.digitize(t, np.linspace(t.min(), t.max(), 160)) - 1, 0, 158)
        count = np.maximum(np.bincount(i, minlength=159), 1)
        mean = np.stack([np.bincount(i, light[at][:, k], 159) / count for k in range(3)], 1).astype("f")
        light[at] = cv2.GaussianBlur(mean, (1, 0), sigmaX=.01, sigmaY=.38 / ((t.max() - t.min()) / 159),
                                     borderType=cv2.BORDER_REPLICATE)[i]
    # The ledge throws two bright pools up the wall, right behind the section names. Bring everything above the ledge
    # back to the even light of the wall; shadows and darker parts keep their own value.
    z, lum = position[..., 2], np.maximum(light.mean(-1), 1e-6)
    for part, limit in (("Wall_", .52), ("Orn_Door_", .80)):
        for side in ("Left", "Center", "Right"):
            scale, _, ox, oy = layout[part + side]
            x0, y0, n = int(ox * size), int(oy * size), int(scale * size) + 2
            box = np.zeros_like(mask)
            box[max(y0, 0):y0 + n, x0:x0 + n] = True
            at = box & (z > (2.655 if part == "Wall_" else 2.702)) | (box & (facing[..., 2] > .9) & (z > 2.66))
            keep = ((1 + (lum[at] / limit) ** 6) ** (-1 / 6))[:, None]
            calm = light[at] * keep
            if part == "Wall_":                            # the pools are also whiter: give them the wall's own warm tone
                clear = box & mask & (z > 3.0) & (z < 3.25)
                tone = np.median(light[clear], 0)
                calm = calm * keep + (1 - keep) * calm.mean(1, keepdims=True) * tone / tone.mean()
            light[at] = calm


ATLAS_SCALE = (("LED_*", .4), ("Column_Fluted*", 1.4), ("Door_*", 1.4), ("Orn_Ceiling_Garland", .55), ("Orn_Cornice_Dentils", .55))

LIGHT_SIZE = 1024

# Unity meshes
CULL = True
CULL_KEEP = ("Door_*",)
CULL_SOFT = ("Orn_*", "Plant_*", "Ceiling_Dome*", "Column_Fluted*")
PIVOTS = ("Door_*",)                                               # leaves turn on their hinges


def ZONE(name, centre):
    if name == "Floor":
        return "Hall_Floor"
    if name.startswith(("Ceiling_", "LED_Cove", "Orn_Dome", "Orn_Ceiling")):
        return "Hall_Ceiling"
    a = math.degrees(math.atan2(-centre[0], -centre[1]))           # 0 = centre door
    return "Hall_Center" if abs(a) <= 27 else "Hall_Rear" if abs(a) > 126 else "Hall_Left" if a < 0 else "Hall_Right"


def _door(angle):
    a = math.radians(angle)
    return -math.sin(a), -math.cos(a), 0


SIGNS = {"Left": _door(-53), "Center": _door(0), "Right": _door(53)}
EXPOSURE, LED_GLOW = 0.12, 4.0
VIEWS = {
    "1_main": ((0, 4.9, 1.7), (0, -5, 1.95), 17),
    "2_wide": ((2.6, 3.9, 1.65), (-1.9, -4.6, 1.75), 18),
    "3_arches": ((1.6, -.6, 1.55), (5.8, 1.2, 1.35), 20),
    "4_rear": ((0, -2.6, 1.6), (0, 4.6, 1.75), 17),
    "5_dome": ((0, .9, 1.6), (0, -.1, 6), 12),
}
