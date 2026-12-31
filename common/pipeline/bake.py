"""Stage 'bake': lights the hall in Cycles and stores the raw light of every group in one shared atlas.

Writes to work/<hall>/bake: layout.json, raw_<group>.npy, position.npy, normal.npy, joined.blend
"""
import time

import bpy
import numpy as np

from . import core, scene

PAD = 5                                     # free texels round every object in the atlas


class Rig:
    """Places the lights of a hall. A group can be re-weighted later without baking again."""

    def __init__(self, groups):
        self.groups, self.lamps, self.strips = groups, [], []

    def _group(self, name):
        if name not in self.groups:
            raise SystemExit("Light group '%s' is missing in GROUPS" % name)
        return name

    def _lamp(self, kind, loc, energy, colour, group, **settings):
        data = bpy.data.lights.new("Rig", kind)
        data.energy, data.color = energy, colour
        for k, v in settings.items():
            setattr(data, k, v)
        o = bpy.data.objects.new("Rig", data)
        o.location = loc
        bpy.context.scene.collection.objects.link(o)
        self.lamps.append((data, energy, self._group(group)))

    def area(self, loc, energy, size, colour=(1, .86, .68), shape="SQUARE", spread=np.pi, group="all"):
        """Soft light facing down."""
        self._lamp("AREA", loc, energy, colour, group, shape=shape, size=size, spread=spread)

    def spot(self, loc, energy, angle=1.6, blend=.15, soft=.05, colour=(1, .86, .68), group="all"):
        """Ceiling spot facing down. angle in radians."""
        self._lamp("SPOT", loc, energy, colour, group, spot_size=angle, spot_blend=blend, shadow_soft_size=soft)

    def point(self, loc, energy, soft=.08, colour=(1, .86, .68), group="all"):
        self._lamp("POINT", loc, energy, colour, group, shadow_soft_size=soft)

    def glow(self, pattern, strength, colour=(1, .90, .74), group="all"):
        """Light strips: every object whose name matches and that uses the LED material."""
        found = False
        for o in bpy.data.objects:
            if o.type != "MESH" or not core.match(o.name, [pattern]):
                continue
            for i, m in enumerate(o.data.materials):
                if m and m.name.startswith("Mat_LED"):
                    m = m.copy()
                    o.data.materials[i] = m
                    p = scene.principled(m)
                    p.inputs["Emission Color"].default_value = (*colour, 1)
                    self.strips = [s for s in self.strips if s[0] != (o.data.name, i)]
                    self.strips.append(((o.data.name, i), p, strength, self._group(group)))
                    found = True
        if not found:
            raise SystemExit("No light strip matches '%s'" % pattern)

    def discs(self, name, merge=.4):
        """Centres of the lit discs inside an object, one per ceiling spot."""
        me, out = bpy.data.objects[name].data, []
        for p in me.polygons:
            if me.materials[p.material_index].name.startswith("Mat_LED"):
                if all((p.center - q).length > merge for q in out):
                    out.append(p.center.copy())
        return out

    def show(self, weights):
        """Scale every light by the weight of its group; groups that are left out go dark."""
        for data, energy, g in self.lamps:
            data.energy = energy * weights.get(g, 0)
        for _, p, strength, g in self.strips:
            p.inputs["Emission Strength"].default_value = strength * weights.get(g, 0)


def rig(hall):
    if hall.LIGHTS is None:
        raise SystemExit("%s/hall.py has no LIGHTS function" % hall.name)
    for m in bpy.data.materials:                       # strips stay dark until the hall lights them
        if m.name.startswith("Mat_LED"):
            scene.principled(m).inputs["Emission Strength"].default_value = 0
    r = Rig(hall.GROUPS)
    hall.LIGHTS(r)
    return r


# ---------------------------------------------------------------- atlas
def lit_objects():
    return sorted((o for o in bpy.data.objects if o.type == "MESH" and o.data.uv_layers.get("LightmapUV")),
                  key=lambda o: o.name)


def atlas(hall, res):
    """Pack the 0-1 light UVs of all objects in one square. Returns {name: [sx, sy, ox, oy]} and texels per metre."""
    items = []
    for o in lit_objects():
        m, uv = o.data, scene.loops(o.data, "LightmapUV")
        m.calc_loop_triangles()
        t = np.array([t.loops[:] for t in m.loop_triangles])
        metres = np.array([t.area for t in m.loop_triangles]).sum()
        a, b = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
        k = np.sqrt(metres / (abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2))
        k *= next((f for p, f in hall.ATLAS_SCALE if core.match(o.name, [p])), 1)
        lo, hi = uv.min(0), uv.max(0)
        items.append((o.name, k, lo, (hi - lo) * k))
    items.sort(key=lambda r: -r[3][1])

    def place(density):
        sky, out = [(0, res, 0)], []                   # skyline: (x, width, height already used)
        for name, k, lo, size in items:
            w, h = (int(np.ceil(s * density)) + PAD * 2 for s in size)
            best = None
            for i, (sx, _, _) in enumerate(sky):
                if sx + w > res:
                    break
                j, top = i, 0
                while j < len(sky) and sky[j][0] < sx + w:
                    top, j = max(top, sky[j][2]), j + 1
                if top + h <= res and (best is None or top < best[1]):
                    best = (sx, top)
            if best is None:
                return None
            x, y = best
            out.append((name, k * density, lo, x + PAD, y + PAD))
            new = [(x, w, y + h)]
            for sx, sw, sy in sky:
                e = sx + sw
                if e <= x or sx >= x + w:
                    new.append((sx, sw, sy))
                    continue
                if sx < x:
                    new.append((sx, x - sx, sy))
                if e > x + w:
                    new.append((x + w, e - x - w, sy))
            sky = sorted(new)
        return out

    low, high = 1., 200.
    for _ in range(24):
        mid = (low + high) / 2
        low, high = (mid, high) if place(mid) else (low, mid)
    return {name: [float(v) for v in (k / res, k / res, x / res - lo[0] * k / res, y / res - lo[1] * k / res)]
            for name, k, lo, x, y in place(low)}, low


# ---------------------------------------------------------------- bake
def join(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    return bpy.context.object


def bake_pass(kind, res, materials, **options):
    img = bpy.data.images.new("Target", res, res, alpha=True, float_buffer=True)
    img.generated_color = (0, 0, 0, 0)
    img.colorspace_settings.name = "Non-Color"
    for m in materials:
        node = m.node_tree.nodes.get("LMTARGET") or m.node_tree.nodes.new("ShaderNodeTexImage")
        node.name, node.image = "LMTARGET", img
        m.node_tree.nodes.active = node
    bpy.ops.object.bake(type=kind, margin=0, use_clear=True, uv_layer="LM", **options)
    a = np.empty(res * res * 4, "f")
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(res, res, 4)


def places(out, res, everything):
    """Where each texel sits in the hall and which way it faces, used for cleaning. A few seconds, always the same."""
    for kind, name, options in (("POSITION", "position", {}), ("NORMAL", "normal", {"normal_space": "OBJECT"})):
        np.save(out / (name + ".npy"), bake_pass(kind, res, everything.data.materials, **options))


def run(hall, res=2048, samples=128, only=None):
    out = hall.bake
    out.mkdir(parents=True, exist_ok=True)
    (out / "masks.npz").unlink(missing_ok=True)        # belongs to the bake that was restored from a backup
    s = scene.open_blend(core.need(hall.blend, "build " + hall.name))
    scene.world()
    lights = rig(hall)
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.use_denoising, c.use_light_tree = samples, False, False, True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = hall.BOUNCES, hall.BOUNCES - 2, hall.BOUNCES - 4
    c.sample_clamp_indirect, c.blur_glossy = hall.CLAMP, 1.0

    metals = []                                        # metal takes no diffuse light: bake it as plain colour
    for m in bpy.data.materials:
        if m.use_nodes and m.name.startswith("Mat_Gold"):
            p = scene.principled(m)
            metals.append([(p.inputs[k], p.inputs[k].default_value) for k in ("Metallic", "Specular IOR Level")])
            for socket, _ in metals[-1]:
                socket.default_value = 0

    if only:
        saved = core.read_json(core.need(out / "layout.json", "bake " + hall.name))
        layout, density, res = saved["objects"], saved["texelsPerMetre"], saved["resolution"]
        if set(layout) != {o.name for o in lit_objects()}:
            raise SystemExit("Objects were added or removed: bake the whole hall")
    else:
        layout, density = atlas(hall, res)
    print("lightmap %d px, %.1f texels per metre" % (res, density))

    dg = bpy.context.evaluated_depsgraph_get()
    copies, originals = {}, lit_objects()
    for o in originals:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        sx, sy, ox, oy = layout[o.name]
        uv = scene.loops(me, "LightmapUV") * (sx, sy) + (ox, oy)
        me.uv_layers.new(name="LM").data.foreach_set("uv", uv.astype("f").ravel())
        me.uv_layers.active = me.uv_layers["LM"]
        q = bpy.data.objects.new("Bake", me)
        q.matrix_world = o.matrix_world
        s.collection.objects.link(q)
        copies[o.name] = q
    for o in originals:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.update()

    wanted = [q for n, q in copies.items() if not only or core.match(n, only)]
    if not wanted:
        raise SystemExit("Nothing matches --only %s" % only)
    rest = [q for q in copies.values() if q not in wanted]
    target = join(wanted)
    target.data.uv_layers.active = target.data.uv_layers["LM"]
    for g in hall.GROUPS:
        lights.show({g: 1})
        start = time.time()
        raw = bake_pass("DIFFUSE", res, target.data.materials, pass_filter={"DIRECT", "INDIRECT"})
        print("group %-6s baked in %d s" % (g, time.time() - start), flush=True)
        if only:                                       # keep the light of everything that was not baked again
            new, raw = raw, np.load(core.need(out / ("raw_%s.npy" % g), "bake " + hall.name))
            raw[new[..., 3] > .5] = new[new[..., 3] > .5]
        np.save(out / ("raw_%s.npy" % g), raw)

    everything = join([target] + rest)
    everything.name, c.samples = "Hall", 1
    for m in everything.data.materials:
        for n in m.node_tree.nodes:
            if n.type == "NORMAL_MAP":
                n.inputs["Strength"].default_value = 0
    places(out, res, everything)
    for sockets in metals:
        for socket, value in sockets:
            socket.default_value = value
    core.write_json(out / "layout.json", {"resolution": res, "texelsPerMetre": density, "objects": layout})
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "joined.blend"))
