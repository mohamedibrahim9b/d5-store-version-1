"""Stage 'export': writes everything Unity needs for one hall into halls/<hall>/unity.

<ID>.fbx                    merged parts, UV2 already placed in the shared light atlas
Light/<ID>_Light.exr        baked light
Light/<ID>_Reflection.exr   six cube faces side by side
Light/<ID>_Data.json        sizes, cameras, signs and brightness, read by the Unity setup script
"""
import math

import bpy
import numpy as np

from . import bake, core, scene


def visible_faces(hall, objects, size=(3072, 1536)):
    """Pixels each face covers in panoramas taken from every standing point. {object name: counts}"""
    from . import images
    s, first, base = bpy.context.scene, {}, 1
    scene.world()
    mat = bpy.data.materials.new("FaceId")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    attr, emit, out = (nt.nodes.new("ShaderNode" + k) for k in ("Attribute", "Emission", "OutputMaterial"))
    attr.attribute_name = "face_id"
    nt.links.new(attr.outputs["Vector"], emit.inputs[0])
    nt.links.new(emit.outputs[0], out.inputs[0])
    for o in objects:
        if o.name.startswith("Glass"):                   # never hides what is behind it; list it in CULL_KEEP
            o.hide_render = True
            continue
        if o.data.users > 1:                           # instances: every copy needs its own face numbers
            o.data = o.data.copy()
        m, n = o.data, len(o.data.polygons)
        o.modifiers.clear()
        ids = np.arange(base, base + n)
        rgb = np.stack([ids % 256, ids // 256 % 256, ids // 65536], 1).astype("f")
        m.attributes.new("face_id", "FLOAT_VECTOR", "FACE").data.foreach_set("vector", rgb.ravel())
        m.materials.clear()
        m.materials.append(mat)
        m.polygons.foreach_set("material_index", np.zeros(n, "i"))
        first[o.name], base = (base, n), base + n
    c = s.cycles
    c.samples, c.use_denoising, c.max_bounces, c.pixel_filter_type, c.filter_width = 1, False, 0, "BOX", .01
    cam, seen, path = scene.panorama_camera(), np.zeros(base, int), hall.work / "faces.exr"
    for eye in hall.EYES:
        cam.location = eye
        scene.render(path, size)
        p = np.rint(images.read_exr(path)).astype(int)
        ids, n = np.unique(p[..., 0] + 256 * p[..., 1] + 65536 * p[..., 2], return_counts=True)
        seen[ids[ids < base]] += n[ids < base]
    path.unlink()
    return {name: seen[a:a + n] for name, (a, n) in first.items()}


def collect(hall, layout, seen):
    """Faces of all objects grouped by Unity mesh, with normals and both UV sets."""
    dg, groups, before = bpy.context.evaluated_depsgraph_get(), {}, 0
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        m = o.evaluated_get(dg).to_mesh(preserve_all_data_layers=True, depsgraph=dg)
        world = np.array(o.matrix_world)
        if np.linalg.det(world[:3, :3]) < 0:
            raise RuntimeError(o.name + " is mirrored by its transform; mirror the points instead")
        n_loops, n_faces = len(m.loops), len(m.polygons)
        co, vi, nrm = np.empty(len(m.vertices) * 3, "f"), np.empty(n_loops, "i"), np.empty(n_loops * 3, "f")
        m.vertices.foreach_get("co", co)
        m.loops.foreach_get("vertex_index", vi)
        m.corner_normals.foreach_get("vector", nrm)
        co = co.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
        nrm = nrm.reshape(-1, 3) @ np.linalg.inv(world[:3, :3])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        start, count, slot, area = (np.empty(n_faces, t) for t in "iiif")
        for key, a in (("loop_start", start), ("loop_total", count), ("material_index", slot), ("area", area)):
            m.polygons.foreach_get(key, a)
        sx, sy, ox, oy = layout[o.name]
        uv1, uv2 = scene.loops(m, "UVMap"), scene.loops(m, "LightmapUV") * (sx, sy) + (ox, oy)

        keep = np.ones(n_faces, bool)
        if seen is not None and not core.match(o.name, hall.CULL_KEEP):
            keep = seen[o.name] > 0
            if core.match(o.name, hall.CULL_SOFT):     # keep faces that touch at least two visible corners
                owner = np.repeat(np.arange(n_faces), count)
                _, spot = np.unique(np.round(co, 4), axis=0, return_inverse=True)
                shown = np.zeros(spot.max() + 1, bool)
                shown[spot.ravel()[vi[keep[owner]]]] = True
                keep |= np.bincount(owner, shown[spot.ravel()[vi]], n_faces) >= 2
        keep &= area > 1e-9
        before += int((count - 2).sum())
        names, own = [x.name for x in o.data.materials], core.match(o.name, hall.PIVOTS)
        for f in np.nonzero(keep)[0]:
            ll = np.arange(start[f], start[f] + count[f])
            p = co[vi[ll]]
            zone = o.name if own else hall.ZONE(o.name, p.mean(0)) if hall.ZONE else "Hall"
            g = groups.setdefault(zone, dict(origin=world[:3, 3] if own else np.zeros(3), co=[], n=[], uv1=[], uv2=[],
                                             size=[], mat=[]))
            for key, v in (("co", p), ("n", nrm[ll]), ("uv1", uv1[ll]), ("uv2", uv2[ll])):
                g[key].append(v)
            g["size"].append(len(ll))
            g["mat"].append(names[slot[f]])
        o.evaluated_get(dg).to_mesh_clear()
    return groups, before


def parent(col, parents, group):
    if group not in parents:
        parents[group] = bpy.data.objects.new(group, None)
        col.objects.link(parents[group])
    return parents[group]


def build_meshes(hall, groups):
    col, draws, tris = bpy.data.collections.new(hall.ID), 0, 0
    bpy.context.scene.collection.children.link(col)
    parents = {}
    for path, g in sorted(groups.items()):
        group, _, name = path.rpartition("/")
        p, faces, k = np.concatenate(g["co"]) - g["origin"], [], 0
        points, index = np.unique(np.round(p, 5), axis=0, return_inverse=True)
        index = index.ravel()
        for n in g["size"]:
            faces.append(index[k:k + n].tolist())
            if len(set(faces[-1])) != n:
                raise RuntimeError("Degenerate face in " + name)
            k += n
        me = bpy.data.meshes.new(name)
        me.from_pydata(points.tolist(), [], faces)
        used = sorted(set(g["mat"]))
        for m in used:
            me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set("material_index", np.array([used.index(m) for m in g["mat"]], "i"))
        for layer, key in (("UVMap", "uv1"), ("LightmapUV", "uv2")):
            me.uv_layers.new(name=layer).data.foreach_set("uv", np.concatenate(g[key]).astype("f").ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        me.normals_split_custom_set(np.concatenate(g["n"]).tolist())
        me.update()
        o = bpy.data.objects.new(name, me)
        o.location = g["origin"]
        col.objects.link(o)
        if group:
            o.parent = parent(col, parents, group)
        n = scene.triangles(me)
        draws, tris = draws + len(used), tris + n
        print("   %-22s %6d triangles, %d materials" % (name, n, len(used)))
    return col, draws, tris


def view_data(view):
    loc, aim, lens = scene.tilted(view)
    return {"from": core.to_unity(loc), "to": core.to_unity(aim),
            "fov": round(math.degrees(2 * math.atan(36 * 9 / 16 / 2 / lens)), 1)}


def reimport(path):
    """Read the exported file back: (parts, triangles, UV2 low, UV2 high)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    uv = np.concatenate([scene.loops(o.data, o.data.uv_layers[1].name) for o in parts])
    return len(parts), sum(scene.triangles(o.data) for o in parts), float(uv.min()), float(uv.max())


def soft_lamps(hall):
    """Area lamps of the hall for images.add_lamps. Replaces the open file."""
    scene.open_blend(hall.blend)
    out = []
    for data, energy, group in bake.rig(hall).lamps:
        if data.type != "AREA":
            continue
        o = next(o for o in bpy.data.objects if o.data == data)
        is_round = data.shape == "DISK"
        area = data.size ** 2 * (math.pi / 4 if is_round else 1)
        power = energy * hall.GROUPS[group][1] / (math.pi * area)
        out.append((tuple(o.location), data.size, is_round, [c * power for c in data.color]))
    return out


def run(hall, model_only=False):
    light = hall.unity / "Light"
    light.mkdir(parents=True, exist_ok=True)
    data_path, saved = light / (hall.ID + "_Data.json"), hall.unity / "atlas.json"
    source = saved if model_only else hall.bake / "layout.json"
    layout = core.read_json(core.need(source, "bake " + hall.name))["objects"]

    s = scene.open_blend(core.need(hall.blend, "build " + hall.name))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if {o.name for o in meshes} != set(layout):
        raise SystemExit("The hall changed since it was baked. Run:  python showroom.py bake " + hall.name)
    seen = None
    if hall.CULL:
        seen = visible_faces(hall, meshes)
        s = scene.open_blend(hall.blend)               # the visibility pass replaced the materials
    groups, before = collect(hall, layout, seen)
    anchors = [(o.name, o.matrix_world.translation.copy()) for o in bpy.data.objects
               if o.name.startswith("Anchor_Sign_")]
    missing = ["Anchor_Sign_" + n for n in hall.SIGNS if "Anchor_Sign_" + n not in dict(anchors)]
    if missing:
        raise SystemExit("SIGNS without an anchor in the hall: %s" % missing)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    col, draws, tris = build_meshes(hall, groups)
    for name, at in anchors:
        e = bpy.data.objects.new(name, None)
        e.location, e.empty_display_size = at, .25
        col.objects.link(e)
    if tris > hall.LIMIT:
        raise SystemExit("Over budget: %d triangles (limit %d)" % (tris, hall.LIMIT))
    bpy.context.view_layer.update()
    for o in s.objects:
        o.select_set(o.name in col.objects)
    bpy.ops.export_scene.fbx(
        filepath=str(hall.fbx), use_selection=True, object_types={"MESH", "EMPTY"}, use_mesh_modifiers=True,
        mesh_smooth_type="OFF", use_tspace=False, axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", add_leaf_bones=False, bake_anim=False,
        path_mode="STRIP")

    lamps = soft_lamps(hall)
    if model_only:
        average = {k: core.read_json(data_path)[k] for k in ("sky", "equator", "ground")}
    else:
        from . import images
        pano = np.minimum(images.read_exr(core.need(hall.bake / "probe.exr", "light " + hall.name)), 40)
        images.write_exr(light / (hall.ID + "_Reflection.exr"), images.add_lamps(images.pano_to_cube(pano), lamps, hall.PROBE))
        baked = np.minimum(np.load(core.need(hall.bake / "lightmap.npy", "light " + hall.name))[::-1], 16)
        if hall.LIGHT_SIZE and hall.LIGHT_SIZE < len(baked):
            baked = images.shrink(baked, hall.LIGHT_SIZE)
        images.write_exr(light / (hall.ID + "_Light.exr"), baked)
        average = images.average_light(pano)
        core.write_json(saved, core.read_json(source))
    lo, hi = core.to_unity(hall.ROOM_MIN), core.to_unity(hall.ROOM_MAX)
    radius, ceiling = hall.ROUND or (0, 0)
    core.write_json(data_path, {
        "id": hall.ID, "title": hall.TITLE, "triangles": tris, "parts": len(groups), "drawCalls": draws, **average,
        "probe": core.to_unity(hall.PROBE), "roomMin": [min(a, b) for a, b in zip(lo, hi)],
        "roomMax": [max(a, b) for a, b in zip(lo, hi)], "roundRadius": radius, "roundCeiling": ceiling,
        "lowCeiling": list(hall.LOW_CEILING or (0, 0, 0)),
        "lamps": [{"at": core.to_unity(at), "size": round(size, 3), "round": is_round, "glow": [round(float(g), 3) for g in glow]}
                  for at, size, is_round, glow in lamps],
        "exposure": hall.EXPOSURE, "filter": list(hall.UNITY_FILTER), "ledGlow": hall.LED_GLOW,
        "signSize": list(hall.SIGN_SIZE), "signs": [{"name": n, "outward": core.to_unity(v)} for n, v in hall.SIGNS.items()],
        "shots": [{"name": n, **view_data(v)} for n, v in hall.VIEWS.items()]})
    parts, back, low, high = reimport(hall.fbx)
    print("export: %d -> %d triangles, %d parts, %d draw calls, UV2 %.3f to %.3f" % (before, tris, parts, draws, low, high))
    if back != tris or low < 0 or high > 1:
        raise SystemExit("The exported FBX does not match the hall (%d triangles read back)" % back)
