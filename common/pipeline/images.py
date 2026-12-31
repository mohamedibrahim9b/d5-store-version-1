"""EXR files, cube maps and the picture look used in previews."""
import cv2
import numpy as np
import OpenEXR


def read_exr(path):
    ch = OpenEXR.File(str(path)).channels()
    packed = [k for k in ch if k in ("RGB", "RGBA")]
    if packed:
        return np.asarray(ch[packed[0]].pixels)[..., :3].astype("f")
    return np.stack([ch[k].pixels for k in "RGB"], -1).astype("f")


def write_exr(path, a, half=True):
    a = np.ascontiguousarray(a).astype(np.float16 if half else np.float32)
    OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGB": a}).write(str(path))


def shrink(a, size):
    return cv2.resize(np.ascontiguousarray(a).astype("f"), (size, size), interpolation=cv2.INTER_AREA)


def pano_to_cube(pano, size=512):
    """Blender panorama -> six Unity cube faces side by side (+X -X +Y -Y +Z -Z)."""
    h, w = pano.shape[:2]
    wide = np.concatenate([pano[:, -4:], pano, pano[:, :4]], 1)
    u, v = np.meshgrid((np.arange(size) + .5) / size * 2 - 1, (np.arange(size) + .5) / size * 2 - 1)
    o = np.ones_like(u)
    faces = []
    for f in ((o, -v, -u), (-o, -v, u), (u, o, v), (u, -o, -v), (u, -v, o), (-u, -v, -o)):
        x, y, z = -f[0], -f[2], f[1]                                    # Unity direction -> Blender direction
        n = np.sqrt(x * x + y * y + z * z)
        faces.append(cv2.remap(wide, ((.5 + np.arctan2(x, y) / 2 / np.pi) * w - .5 + 4).astype("f"),
                               (np.arccos(z / n) / np.pi * h - .5).astype("f"), cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE))
    return np.concatenate(faces, 1)


def cube_directions(n):
    """Blender direction of every pixel of the six faces side by side (n, 6n, 3)."""
    u, v = np.meshgrid((np.arange(n) + .5) / n * 2 - 1, (np.arange(n) + .5) / n * 2 - 1)
    o = np.ones_like(u)
    faces = ((o, -v, -u), (-o, -v, u), (u, o, v), (u, -o, -v), (u, -v, o), (-u, -v, -o))
    return np.concatenate([np.stack([-x, -z, y], -1) for x, y, z in faces], 1)


def add_lamps(strip, lamps, eye):
    """Soft lamps have no body in the baked hall, but polished gold and stone show their glow.

    lamps: [(centre, width, round, radiance rgb)], all facing down."""
    d, out = cube_directions(strip.shape[0]), strip.copy()
    for (x, y, z), width, is_round, glow in lamps:
        t = (z - eye[2]) / np.maximum(d[..., 2], 1e-6)
        a, b = eye[0] + d[..., 0] * t - x, eye[1] + d[..., 1] * t - y
        inside = (np.hypot(a, b) if is_round else np.maximum(abs(a), abs(b))) < width / 2
        out = np.where((inside & (d[..., 2] > 0))[..., None], np.maximum(out, np.array(glow, "f")), out)
    return out.astype("f")


def sample_cube(strip, d):
    """Colour of the cube map in the Blender directions d (..., 3)."""
    n = strip.shape[0]
    x, y, z = -d[..., 0], d[..., 2], -d[..., 1]                         # to Unity axes
    ax, ay, az = abs(x), abs(y), abs(z)
    mx, my = (ax >= ay) & (ax >= az), (ay > ax) & (ay >= az)
    mz = ~(mx | my)
    m = np.maximum(np.maximum(ax, ay), az)
    face = np.select([mx & (x > 0), mx, my & (y > 0), my, mz & (z > 0)], [0, 1, 2, 3, 4], 5)
    u = np.select([face == 0, face == 1, face == 5], [-z, z, -x], x) / m
    v = np.select([face == 2, face == 3], [z, -z], -y) / m
    px = face * n + np.clip((u + 1) / 2 * n - .5, 0, n - 1)
    return cv2.remap(strip, px.astype("f"), np.clip((v + 1) / 2 * n - .5, 0, n - 1).astype("f"), cv2.INTER_LINEAR)


def pano_directions(w, h):
    """Blender directions of an equirectangular picture whose centre looks along +Y."""
    p, t = np.meshgrid(((np.arange(w) + .5) / w - .5) * 2 * np.pi, (np.arange(h) + .5) / h * np.pi)
    return np.stack([np.sin(t) * np.sin(p), np.sin(t) * np.cos(p), np.cos(t)], -1), np.sin(t)


def average_light(pano):
    """Mean light from above, the sides and below: lights the objects placed in the hall later."""
    d, solid = pano_directions(pano.shape[1], pano.shape[0])

    def seen(n):
        k = np.maximum(d @ np.array(n, float), 0) * solid
        return (pano * k[..., None]).sum((0, 1)) / k.sum()
    sides = np.mean([seen((np.cos(a), np.sin(a), 0)) for a in np.arange(8) * np.pi / 4], 0)
    return {k: [round(float(x), 4) for x in v]
            for k, v in (("sky", seen((0, 0, 1))), ("equator", sides), ("ground", seen((0, 0, -1))))}


def develop(x, stops=0.0, contrast=0):
    """HDR picture -> 8-bit BGR with a light bloom and the ACES curve URP uses."""
    x = x * 2.0 ** stops
    bright = np.maximum(np.minimum(x, 20) - 1, 0)
    x = x + .20 * sum(cv2.GaussianBlur(bright, (0, 0), k) for k in (4, 12, 30)) / 3
    a = np.array([[.59719, .35458, .04823], [.076, .90834, .01566], [.0284, .13383, .83777]])
    b = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]])
    v = x @ a.T
    y = np.clip(((v * (v + .0245786) - .000090537) / (v * (.983729 * v + .432951) + .238081)) @ b.T, 0, 1)
    if contrast:
        y = np.minimum(.18 * (y / .18) ** (1 + contrast / 100), 1)          # close to the Contrast slider of URP
    y = np.where(y <= .0031308, 12.92 * y, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055)
    return (y[..., ::-1] * 255 + .5).astype("u1")
