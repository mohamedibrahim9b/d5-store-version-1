"""Check that no two faces share the same lightmap pixels (they would bake each other's light).

Run with Blender's Python on a built hall, for example:
    work/venv/bin/python common/pipeline/lightmap_overlap.py work/gallery/GalleryHall.blend
Rasterises every unique mesh's LightmapUV at 2048 px and counts pixels covered by more than one triangle.
A good hall reports 0 px, or a tiny number on sharp letter edges.
"""
import sys

import bpy
import numpy as np

N = 2048


def main(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    seen, bad_meshes = set(), 0
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        if any(abs(s - 1) > 1e-6 for s in o.scale):
            print("scale not 1:", o.name)
        m = o.data
        if m.name in seen:
            continue
        seen.add(m.name)
        m.calc_loop_triangles()
        uv = np.empty(len(m.loops) * 2, "f")
        m.uv_layers["LightmapUV"].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2) * N
        cover = np.zeros((N, N), "i4")
        for t in m.loop_triangles:
            a, b, d = (uv[i] for i in t.loops)
            area = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])
            if abs(area) < 1e-6:
                continue
            x0, y0 = np.floor(np.minimum(np.minimum(a, b), d)).astype(int)
            x1, y1 = np.ceil(np.maximum(np.maximum(a, b), d)).astype(int)
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, N), min(y1, N)
            X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
            f = lambda p, q: ((q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0])) / area
            e = .02                                     # ignore the one-pixel rim of each triangle
            cover[y0:y1, x0:x1] += (f(a, b) > e) & (f(b, d) > e) & (f(d, a) > e)
        over = int((cover > 1).sum())
        if over:
            bad_meshes += 1
        print("overlap %-28s %6d of %d px (%.2f%%)" % (m.name, over, N * N, 100.0 * over / (N * N)))
    print("unique meshes %d, meshes with overlap %d" % (len(seen), bad_meshes))


if __name__ == "__main__":
    main(sys.argv[1])
