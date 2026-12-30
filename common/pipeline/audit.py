"""Stage 'audit': looks for holes, inside-out faces and faces without lightmap space, from where visitors stand."""
import collections

import bpy
import numpy as np
from mathutils import Vector

from . import core, scene

RAYS = 12000                                # per standing point
TWO_SIDED = ("Mat_Plants",)


def zero_light_faces(o):
    """Visible-size faces whose lightmap area is almost nothing: they would come out black."""
    m, uv = o.data, scene.loops(o.data, "LightmapUV")
    m.calc_loop_triangles()
    t = np.array([t.loops[:] for t in m.loop_triangles])
    poly = np.array([t.polygon_index for t in m.loop_triangles])
    metres = np.bincount(poly, [t.area for t in m.loop_triangles], len(m.polygons))
    a, b = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    light = np.bincount(poly, abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2, len(m.polygons))
    scale = light.sum() / max(metres.sum(), 1e-9)
    return int(((metres > 1e-3) & (light < metres * scale * .02)).sum())


def run(hall):
    s = scene.open_blend(core.need(hall.blend, "build " + hall.name))
    dg = bpy.context.evaluated_depsgraph_get()
    rng, back, holes = np.random.default_rng(1), collections.Counter(), []
    for eye in hall.EYES:
        d = rng.normal(size=(RAYS, 3))
        for v in d / np.linalg.norm(d, axis=1)[:, None]:
            v, start = Vector(v), Vector(eye)
            hit, at, n, face, o, _ = s.ray_cast(dg, start, v)
            if not hit:
                holes.append((eye, tuple(round(x, 2) for x in v)))
                continue
            name = o.data.materials[o.data.polygons[face].material_index].name
            if n.dot(v) > .02 and name not in TWO_SIDED:
                back[(o.name, name)] += 1
    total = RAYS * len(hall.EYES)
    flat = {o.name: zero_light_faces(o) for o in bpy.data.objects if o.type == "MESH"}
    flat = {k: v for k, v in flat.items() if v}
    print("audit: %d rays, %d open, %d inside-out" % (total, len(holes), sum(back.values())))
    for (o, m), n in back.most_common(8):
        print("   inside-out  %-24s %-20s %d" % (o, m, n))
    for eye, v in holes[:5]:
        print("   open        from %s towards %s" % (eye, v))
    for o, n in flat.items():
        print("   no lightmap space on %d faces of %s" % (n, o))
    ok = not holes and sum(back.values()) < total * 5e-4 and not flat
    print("audit:", "OK" if ok else "PROBLEMS")
    return ok
