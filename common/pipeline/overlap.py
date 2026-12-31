"""Finds surfaces that lie on each other, face the same way and can be seen: on a phone they flicker with every step,
and no still picture shows it.   python -m common.pipeline.overlap <hall>|all     (after build)
'build' runs separate() by itself: a small piece that lies on a surface is lifted by 2.5 mm. Its UVs stay, so a finished bake
stays valid. What it cannot lift (a trim that wraps round a corner) is listed: move it in build.py.
"""
import collections
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import core, scene

NEAR = .0011                                                # closer than this fights with a near plane of 5 cm
LIFT = .0025                                                # metres
SAMPLES, SMALLEST = 900, .0015                              # points per square metre; square metres that are reported


def triangles():
    """All visible faces of the open file: corners, and (object, material) and first vertex of each."""
    dg, corners, kind, first = bpy.context.evaluated_depsgraph_get(), [], [], []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.name.startswith("Glass"):
            continue
        m = o.evaluated_get(dg).to_mesh(preserve_all_data_layers=True, depsgraph=dg)
        m.calc_loop_triangles()
        co, t, mat = np.empty(len(m.vertices) * 3, "f"), np.empty(len(m.loop_triangles) * 3, "i"), np.empty(len(m.loop_triangles), "i")
        m.vertices.foreach_get("co", co)
        m.loop_triangles.foreach_get("vertices", t)
        m.loop_triangles.foreach_get("material_index", mat)
        world = np.array(o.matrix_world)
        corners.append((co.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])[t.reshape(-1, 3)])
        first += t[::3].tolist()
        kind += [(o.name, m.materials[i].name.replace("Mat_", "")) for i in mat]
        o.evaluated_get(dg).to_mesh_clear()
    return np.concatenate(corners), kind, first


def find(eyes, near=NEAR, pairs=None):
    """{((object, material), (object, material)): (square metres, points)}. pairs: a list that takes every (upper, lower, direction)."""
    eyes = [Vector(e) for e in eyes]
    tri, kind, first = triangles()
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) / 2
    n /= np.maximum(2 * area, 1e-12)[:, None]
    tree = BVHTree.FromPolygons(tri.reshape(-1, 3).tolist(), np.arange(len(tri) * 3).reshape(-1, 3).tolist(), all_triangles=True)
    rng = np.random.default_rng(1)
    count = np.maximum(1, rng.poisson(np.minimum(area * SAMPLES, 20000)))
    count[area < 1e-7] = 0
    index, r = np.repeat(np.arange(len(tri)), count), rng.random((count.sum(), 2))
    over = r.sum(1) > 1
    r[over] = 1 - r[over]
    points = a[index] + (b[index] - a[index]) * r[:, :1] + (c[index] - a[index]) * r[:, 1:]
    weight, normal = (area / np.maximum(count, 1))[index], [Vector(v) for v in n.tolist()]
    found = collections.defaultdict(lambda: [0., []])
    for i, p, w in zip(index.tolist(), points.tolist(), weight.tolist()):
        p, up = Vector(p), normal[i]
        for at, _, j, _ in tree.find_nearest_range(p, near):
            if j == i or normal[j].dot(up) < .999:
                continue
            step = at - p
            gap = step.dot(up)
            if (step - up * gap).length > 2e-5 or gap < -1e-6 or gap < 1e-6 and j < i:
                continue                                    # this one is the upper face, or the pair is counted from the other side
            x, y, z = (Vector(v) for v in tri[j].tolist())  # well inside the other face, not on an edge they share
            if min((q - o).cross(at - o).dot(normal[j]) / max((q - o).length, 1e-9) for o, q in ((x, y), (y, z), (z, x))) < 3e-4:
                continue
            above = p + up * (gap + .002)
            if not any((e - above).dot(up) > 0 and tree.ray_cast(above, e - above, (e - above).length)[0] is None for e in eyes):
                continue                                    # no visitor sees it
            if pairs is not None:
                pairs.append(((kind[i][0], first[i]), (kind[j][0], first[j]), up.copy()))
            e = found[tuple(sorted((kind[i], kind[j])))]
            e[0] += w
            e[1].append(tuple(p))
            break
    return {k: v for k, v in found.items() if v[0] >= SMALLEST}


def pieces(mesh):
    """Connected pieces of a mesh: the piece of each vertex, and the area of each piece."""
    root = list(range(len(mesh.vertices)))

    def top(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for p in mesh.polygons:
        for v in p.vertices[1:]:
            root[top(v)] = top(p.vertices[0])
    area = collections.Counter()
    for p in mesh.polygons:
        area[top(p.vertices[0])] += p.area
    return [top(i) for i in range(len(root))], area


def separate(eyes, keep=()):
    """Lift small pieces off the surface they lie on, in the open file. keep = object patterns that must not change."""
    lifted, area_lifted = set(), 0.
    for _ in range(3):
        pairs, known, wanted = [], {}, collections.defaultdict(list)
        find(eyes, pairs=pairs)
        for a, b, up in pairs:
            for name, _ in (a, b):
                o = bpy.data.objects[name]
                if o.data.name not in known:
                    known[o.data.name] = pieces(o.data)
            sides = []
            for name, vertex in (a, b):
                o = bpy.data.objects[name]
                piece, area = known[o.data.name]
                sides.append((area[piece[vertex]], name, o.data.name, piece[vertex]))
            size, name, mesh, piece = min(sides)
            if sides[0][2:] != sides[1][2:] and size < 1 and not core.match(name, keep):
                wanted[mesh, piece].append(bpy.data.objects[name].matrix_world.to_3x3().inverted() @ up)
        moved = 0
        for (mesh, piece), ways in wanted.items():
            way = sum(ways, Vector()).normalized()
            if min(way.dot(w.normalized()) for w in ways) < .98:
                continue                                    # it lies on surfaces that look different ways
            m = bpy.data.meshes[mesh]
            for v, p in zip(m.vertices, known[mesh][0]):
                if p == piece:
                    v.co += way * LIFT
            lifted.add((mesh, piece))
            moved += 1
        bpy.context.view_layer.update()
        if not moved:
            break
    print("separate: %d small pieces lifted by %.1f mm" % (len(lifted), LIFT * 1000))


def finish(hall):
    """The last step of 'build'."""
    scene.open_blend(hall.blend)
    separate(hall.EYES, hall.LIFT_KEEP)
    bpy.ops.wm.save_as_mainfile(filepath=str(hall.blend), compress=True)
    return run(hall)


def run(hall):
    scene.open_blend(core.need(hall.blend, "build " + hall.name))
    found = find(hall.EYES)
    for (a, b), (area, points) in sorted(found.items(), key=lambda x: -x[1][0]):
        lo, hi = np.min(points, 0), np.max(points, 0)
        print("   %7.0f cm2  %s (%s) on %s (%s)   x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (
            (area * 1e4,) + a + b + tuple(v for k in zip(lo, hi) for v in k)))
    kept = {k: v for k, v in found.items() if all(core.match(name, hall.LIFT_KEEP) for name, _ in k)}
    area, left = (1e4 * sum(v[0] for k, v in found.items() if (k in kept) == x) for x in (False, True))
    print("overlap %s: %s%s" % (hall.name, "%.0f cm2 will flicker" % area if area else "none",
                                " (%.0f cm2 left on purpose, LIFT_KEEP)" % left if left else ""))
    return not area


if __name__ == "__main__":
    ok = [run(core.load(name)) for name in (core.hall_names() if sys.argv[1:] == ["all"] else sys.argv[1:])]
    raise SystemExit(0 if ok and all(ok) else 1)
