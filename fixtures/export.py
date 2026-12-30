"""Unity files for the 12 stands: one FBX each plus a ZIP in dist/. Run fixtures/build.py first.

Every FBX: pivot at the bottom centre, metres, no transforms, front = Unity +Z, UV1 in metres, UV2 for a lightmap.
"""
import sys
import zipfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from common.pipeline import core, scene  # noqa: E402

OUT = Path(__file__).resolve().parent / "unity"
TEXTURES = ("T_Marble_Light_Albedo", "T_Gold_Albedo", "T_Gold_Normal")


def inside_out(o, dg, rays=6000):
    """Share of the rays from a shell around the stand that first meet the back of a face."""
    rng, bad, hits, r = np.random.default_rng(3), {}, 0, max(o.dimensions) * 1.4
    mid = Vector((0, 0, o.dimensions.z / 2))
    for v in rng.normal(size=(rays, 3)):
        v = Vector(v).normalized()
        v.z = abs(v.z) * .8
        start = mid + v * r
        target = Vector(rng.uniform(-.5, .5, 3) * np.array(o.dimensions)) + mid
        hit, at, n, face = o.ray_cast(start, (target - start).normalized(), depsgraph=dg)
        if not hit:
            continue
        hits += 1
        name = o.data.materials[o.data.polygons[face].material_index].name
        if n.dot(target - start) > 1e-3 and "LED" not in name:      # light strips only shine downwards
            bad[name] = bad.get(name, 0) + 1
    return bad, hits


def main():
    OUT.mkdir(exist_ok=True)
    scene.open_blend(core.need(ROOT / "work" / "fixtures" / "Fixtures.blend", "(fixtures/build.py)"))
    dg = bpy.context.evaluated_depsgraph_get()
    stands, ok, total = sorted((o for o in bpy.data.objects if o.name.startswith("Fix_")), key=lambda o: o.name), True, 0
    for o in stands:
        bad, hits = inside_out(o, dg)
        n = scene.triangles(o.data)
        total += n
        print("%-28s %5d triangles, inside-out %s of %d" % (o.name, n, bad or 0, hits))
        ok &= sum(bad.values()) < hits * .004
    if not ok:
        raise SystemExit("Turn the inside-out faces first")
    for o in stands:
        for q in bpy.data.objects:
            q.select_set(q is o)
        bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(
            filepath=str(OUT / (o.name + ".fbx")), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True, mesh_smooth_type="OFF",
            axis_forward="-Z", axis_up="Y", bake_space_transform=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
            add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
    sizes = {o.name: tuple(o.dimensions) for o in stands}
    for name, size in sizes.items():                       # read every file back
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(OUT / (name + ".fbx")))
        o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
        p = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        uv = scene.loops(o.data, o.data.uv_layers[1].name)
        if not (np.allclose(np.ptp(p, 0), size, atol=2e-3) and abs(p[:, 2].min()) < 1e-3 and abs(p[:, :2].min(0) + p[:, :2].max(0)).max() < 2e-3
                and uv.min() >= 0 and uv.max() <= 1):
            raise SystemExit(name + ": the exported file does not match")
    core.DIST.mkdir(exist_ok=True)
    path, root = core.DIST / "Showroom-Stands-Unity.zip", "Showroom-Stands-Unity/"
    own, shared = "Assets/ShowroomStands/", "Assets/ShowroomCommon/Textures/"
    here = Path(__file__).resolve().parent
    items = [(own + "Models/%s.fbx" % n, OUT / (n + ".fbx")) for n in sizes]
    items += [(own + "Editor/ShowroomStandsSetup.cs", here / "ShowroomStandsSetup.cs"), ("README.md", here / "PACKAGE_README.md")]
    items += [(shared + t + ".png", core.COMMON / "textures" / (t + ".png")) for t in TEXTURES]
    items += [("Previews/stands-board.jpg", ROOT / "work" / "fixtures" / "stands-board.jpg")]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for inside, source in items:
            z.write(source, root + inside)
    print("stands: %d triangles in %d files, %s (%.1f MB)" % (total, len(sizes), path.relative_to(ROOT), path.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
