"""Stage 'light': mixes the light groups, cleans the noise and takes the reflection picture.

Fast to repeat: change GROUPS or WHITE_BALANCE in hall.py and run it again, no new bake needed.
Writes to work/<hall>/bake: lightmap.npy, probe.exr
"""
import cv2
import numpy as np
import pyoidn
from scipy.spatial import cKDTree

from . import core, images, scene

SAME_PLANE, SAME_FACING = .008, .95         # metres / cosine: texels that belong to one flat surface


def nearest_fill(colour, mask):
    _, lab = cv2.distanceTransformWithLabels((~mask).astype("u1"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(mask)
    lut = np.zeros(lab.max() + 1, int)
    lut[lab[mask]] = np.arange(len(ys))
    return colour[ys[lut[lab]], xs[lut[lab]]]


def smooth_fill(c, w):
    """Fill the gaps from coarser levels, so noise is not smeared into streaks at island edges."""
    if min(w.shape) <= 2 or w.shape[0] % 2:
        return np.where(w[..., None] > 0, c, (c * w[..., None]).sum((0, 1)) / max(w.sum(), 1e-6)).astype("f")
    h, k = w.shape[0] // 2, w.shape[1] // 2
    ww = w.reshape(h, 2, k, 2).sum((1, 3))
    cc = (c * w[..., None]).reshape(h, 2, k, 2, 3).sum((1, 3)) / np.maximum(ww[..., None], 1e-6)
    up = cv2.resize(smooth_fill(cc, np.minimum(ww, 1)).astype("f"), (w.shape[1], w.shape[0]))
    return np.where(w[..., None] > 0, c, up)


def denoise(colour):
    colour, out = np.ascontiguousarray(colour.astype("f")), np.zeros_like(colour, "f")
    dev = pyoidn.Device()
    dev.commit()
    f = pyoidn.Filter(dev, pyoidn.OIDN_FILTER_TYPE_RT_LIGHTMAP)
    for name, a in ((pyoidn.OIDN_IMAGE_COLOR, colour), (pyoidn.OIDN_IMAGE_OUTPUT, out)):
        f.set_image(name, a, pyoidn.OIDN_FORMAT_FLOAT3, a.shape[1], a.shape[0])
    f.commit()
    f.execute()
    return out


def surface_average(points, normals, values, weight, level, queries, reach, sigma, neighbours):
    """Mean of the real neighbours in the hall (same flat surface), across lightmap islands.

    level = brightness of every point. Neighbours far below the bright ones are half buried in another part: left out,
    they would smear dark over the visible surface."""
    tree, out = cKDTree(points), np.empty((len(queries), 3), "f")
    total = np.empty(len(queries), "f")
    for i in range(0, len(queries), 40000):
        q = queries[i:i + 40000]
        d, k = tree.query(q[:, :3], k=neighbours, distance_upper_bound=reach, workers=-1)
        ok = k < len(points)
        k = np.where(ok, k, 0)
        plane = abs(((points[k] - q[:, None, :3]) * q[:, None, 3:]).sum(-1))
        facing = (normals[k] * q[:, None, 3:]).sum(-1)
        w = np.where(ok & (plane < SAME_PLANE) & (facing > SAME_FACING),
                     np.exp(-(np.where(ok, d, 0) / sigma) ** 2) * weight[k], 0)
        shine = level[k]
        count = (w > 0).sum(1)
        place = np.minimum(neighbours - np.ceil(count * .25).astype(int), neighbours - 1)
        bright = np.take_along_axis(np.sort(np.where(w > 0, shine, -1), 1), place[:, None], 1)      # upper quarter
        w = np.where(shine > np.minimum(.4 * bright, .3), w, 0)           # .3: a steep fall next to a light strip is real
        total[i:i + 40000] = w.sum(1)
        out[i:i + 40000] = (values[k] * w[..., None]).sum(1) / np.maximum(w.sum(1), 1e-9)[:, None]
    return out, total


def not_buried(raw):
    """Texels that carry real light: those inside other parts are black."""
    mask = raw[..., 3] > .5
    lum = (np.ascontiguousarray(raw[..., :3]).astype("f").mean(-1) * mask).astype("f")
    local = cv2.blur(lum, (5, 5)) / np.maximum(cv2.blur(mask.astype("f"), (5, 5)), 1e-6)
    return mask & ~(cv2.dilate((mask & (local < .02)).astype("u1"), np.ones((3, 3))) > 0)


def clean(raw, position, normal, reach=1.0, mask=None):
    """Returns the finished light and the mask of texels that carry real light."""
    mask, c = not_buried(raw) if mask is None else mask.copy(), np.ascontiguousarray(raw[..., :3]).astype("f")
    w = mask.astype("f")                               # clamp single bright dots against their surroundings
    local = cv2.blur(np.log1p(c) * w[..., None], (7, 7)) / np.maximum(cv2.blur(w, (7, 7)), 1e-6)[..., None]
    c = np.minimum(c, np.expm1(local) * 4 + .05)

    n = normal[..., :3] * 2 - 1
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    at = np.nonzero(mask)
    p, n, v = position[..., :3][at], n[at], c[at]
    queries = np.concatenate([p, n], 1)
    near, total = surface_average(p, n, v, np.ones(len(p), "f"), v.mean(-1), queries, .07 * reach, .035 * reach, 64)
    average = c.copy()
    average[at] = np.where(total[:, None] > 1e-6, near, v)
    smooth = denoise(smooth_fill(c, w))

    # wide islands keep the denoised light; narrow ones and island edges use their surroundings in the hall
    inside = cv2.distanceTransform(mask.astype("u1"), cv2.DIST_L2, 5)
    wide = inside.copy()
    for _ in range(3):
        wide = cv2.dilate(wide, np.ones((9, 9)))
    k = mask.shape[0] / 2048
    trust = np.clip((wide - 9 * k) / (9 * k), 0, 1) * np.clip((inside - 1) / (4 * k), 0, 1)
    trust = trust * trust * (3 - 2 * trust)
    best = smooth * trust[..., None] + average * (1 - trust[..., None])
    t, b = trust[at], best[at]
    lit = np.clip((b.mean(-1) - .15) / .15, 0, 1)      # half-buried texels are too dark to trust
    pick = np.random.default_rng(0).random(len(p)) < .2
    low = np.nonzero((t < .999) | (b.mean(-1) < .3))[0]
    far, total = surface_average(p[pick], n[pick], np.log(b[pick] + 1e-3), ((.25 + t) * lit)[pick], b.mean(-1)[pick],
                                 queries[low], .17 * reach, .075 * reach, 256)
    far = np.where(total[:, None] > 1e-4, np.exp(far) - 1e-3, b[low])
    k = (t * lit)[low][:, None]
    out = smooth.copy()
    out[at[0][low], at[1][low]] = smooth[at[0][low], at[1][low]] * k + far * (1 - k)
    return out, mask


def behind_lamps(hall, position, normal, raw):
    """Texels right behind a glowing part, and the part itself (it glows in Unity and needs no light map). Nobody sees
    their light, but it is very bright: smoothing would spread it over the visible surface as a halo round every lamp."""
    import bpy
    from mathutils.bvhtree import BVHTree
    scene.open_blend(hall.bake / "joined.blend")
    o = bpy.data.objects["Hall"]
    glow = [p.vertices[:] for p in o.data.polygons if "LED" in o.data.materials[p.material_index].name]
    hidden = np.zeros(raw.shape[:2], "u1")
    if glow:
        tree = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], glow)
        ys, xs = np.nonzero((raw[..., 3] > .5) & (raw[..., :3].mean(-1) > .3))
        n = normal[ys, xs, :3] * 2 - 1
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
        start = position[ys, xs, :3] - n * .0005
        hit = [tree.ray_cast(a, b, .02)[0] is not None for a, b in zip(start.tolist(), n.tolist())]
        hidden[ys[hit], xs[hit]] = 1
    return cv2.dilate(hidden, np.ones((3, 3))) > 0     # one more: texels that are half covered


def mixes(hall):
    """The baked groups mixed for the light map and for the reflection picture: {weights: rgb + cover}, position, normal."""
    d = hall.bake
    raw = {g: np.load(core.need(d / ("raw_%s.npy" % g), "bake " + hall.name)) for g in hall.GROUPS}
    position, normal = np.load(d / "position.npy"), np.load(d / "normal.npy")
    cover = next(iter(raw.values()))[..., 3:].copy()
    cover[behind_lamps(hall, position, normal, np.concatenate([sum(a[..., :3] for a in raw.values()), cover], -1))] = 0
    kinds = [tuple(w[i] for w in hall.GROUPS.values()) for i in (0, 1)]
    return kinds, {k: np.concatenate([sum(a[..., :3] * w for a, w in zip(raw.values(), k)), cover], -1)
                   for k in dict.fromkeys(kinds)}, position, normal


def run(hall):
    d = hall.bake
    layout = core.read_json(core.need(d / "layout.json", "bake " + hall.name))["objects"]
    kinds, mixed, position, normal = mixes(hall)
    # A restored backup brings its own masks: one texel more or less would shift every random pick in clean().
    known, done = np.load(d / "masks.npz") if (d / "masks.npz").is_file() else {}, {}
    for name, weights in zip(("lightmap", "probe"), kinds):
        if weights not in done:
            out, mask = clean(mixed[weights], position, normal, hall.CLEAN_REACH, known[name] if name in known else None)
            if hall.FINISH:
                hall.FINISH(out, position, normal, mask, layout)
            done[weights] = (np.maximum(nearest_fill(out, mask), 0) * np.array(hall.WHITE_BALANCE)).astype("f")
        if name == "lightmap":
            np.save(d / "lightmap.npy", done[weights])
        else:
            images.write_exr(d / "probe_light.exr", done[weights][::-1])
    print("light: median %.2f, brightest 1%% above %.2f" % tuple(np.percentile(done[weights][mask], (50, 99))))
    probe_picture(hall)


def probe_picture(hall):
    """What the reflective materials see from the middle of the hall."""
    import bpy
    d = hall.bake
    s = scene.open_blend(d / "joined.blend")
    scene.world()
    lm = bpy.data.images.load(str(d / "probe_light.exr"))
    lm.colorspace_settings.name = "Non-Color"
    for m in bpy.data.objects["Hall"].data.materials:
        nodes, links = m.node_tree.nodes, m.node_tree.links
        if any(k in m.name for k in ("Gold", "Mirror", "Glass")):
            continue                                   # metal and glass keep their real look
        p, emit = scene.principled(m), nodes.new("ShaderNodeEmission")
        if "LED" in m.name:
            emit.inputs[0].default_value, emit.inputs[1].default_value = (1, .90, .74, 1), hall.LED_GLOW
        else:
            uv, light, mul = (nodes.new("ShaderNode" + k) for k in ("UVMap", "TexImage", "VectorMath"))
            uv.uv_map, light.image, mul.operation = "LM", lm, "MULTIPLY"
            links.new(uv.outputs[0], light.inputs[0])
            links.new(light.outputs[0], mul.inputs[1])
            base = p.inputs["Base Color"]
            if base.links:
                links.new(base.links[0].from_socket, mul.inputs[0])
            else:
                mul.inputs[0].default_value = base.default_value[:3]
            links.new(mul.outputs[0], emit.inputs[0])
        links.new(emit.outputs[0], scene.output(m).inputs[0])
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.use_denoising, c.max_bounces = 48, False, True, 4
    scene.panorama_camera(hall.PROBE)
    scene.render(d / "probe.exr", (2048, 1024))
