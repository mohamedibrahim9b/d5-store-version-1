"""Small copy of a finished bake, so the light can be changed later without baking again.
Usage:  python -m common.pipeline.backup save <hall>|all     work/<hall>/bake -> builds/<hall>/<ID>_Bake.npz
        python -m common.pipeline.backup load <hall>|all     and back; then run build, light and export
Holds the raw light as 16-bit floats (under 0.05% off), the baked Blender file and the masks of the cleaning step.
Positions and normals are not in it: loading bakes them again from the Blender file, exactly the same, in seconds.
(Rounded copies of them changed the neighbours that light.py picks: 2% of the gallery came out a tenth darker or more.)
"""
import json
import sys

import numpy as np

from . import core

FILES, MASKS = ("joined.blend", "layout.json"), ("lightmap", "probe")


def pack(a):
    """Neighbouring texels are alike: differences, split into low and high bytes, zip far better."""
    a = np.ascontiguousarray(np.moveaxis(a, -1, 0))
    return np.diff(a, axis=-1, prepend=a.dtype.type(0)).view("u1").reshape(*a.shape, 2).transpose(3, 0, 1, 2)


def unpack(b):
    a = np.ascontiguousarray(b.transpose(1, 2, 3, 0)).view("<u2")[..., 0]
    return np.moveaxis(np.cumsum(a, axis=-1, dtype="u2"), 0, -1)


def place(hall):
    return core.ROOT / "builds" / hall.name / (hall.ID + "_Bake.npz")


def save(hall):
    from . import light
    out = {f: np.fromfile(core.need(hall.bake / f, "bake " + hall.name), "u1") for f in FILES}
    for g in hall.GROUPS:
        out["raw_" + g] = pack(np.load(core.need(hall.bake / ("raw_%s.npy" % g), "bake " + hall.name)).astype("<f2").view("<u2"))
    kinds, mixed, _, _ = light.mixes(hall)
    for name, k in zip(MASKS, kinds):
        out[name] = np.packbits(light.not_buried(mixed[k]))
    path = place(hall)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **out)
    print("saved %s (%.1f MB)" % (path.relative_to(core.ROOT), path.stat().st_size / 1e6))


def load(hall):
    if (hall.bake / "layout.json").exists():
        raise SystemExit("work/%s/bake already holds a bake: move it away first" % hall.name)
    if not place(hall).is_file():
        raise SystemExit("No saved bake for %s: python showroom.py bake %s" % (hall.name, hall.name))
    import bpy
    from . import bake, scene
    hall.bake.mkdir(parents=True, exist_ok=True)
    with np.load(place(hall)) as z:
        size = json.loads(z["layout.json"].tobytes())["resolution"]
        for g in hall.GROUPS:
            np.save(hall.bake / ("raw_%s.npy" % g), unpack(z["raw_" + g]).view("<f2").astype("f"))
        np.savez_compressed(hall.bake / "masks.npz", **{n: np.unpackbits(z[n]).reshape(size, size) > 0 for n in MASKS})
        (hall.bake / "joined.blend").write_bytes(z["joined.blend"].tobytes())
        scene.open_blend(hall.bake / "joined.blend")
        everything = bpy.data.objects["Hall"]
        for o in bpy.data.objects:
            o.select_set(o is everything)
        bpy.context.view_layer.objects.active = everything
        bake.places(hall.bake, size, everything)
        (hall.bake / "layout.json").write_bytes(z["layout.json"].tobytes())        # last: marks a complete bake
    print("restored work/%s/bake. Next:  build, light and export %s" % (hall.name, hall.name))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("save", "load"):
        raise SystemExit(__doc__)
    for name in core.hall_names() if sys.argv[2] == "all" else [sys.argv[2]]:
        (save if sys.argv[1] == "save" else load)(core.load(name))
