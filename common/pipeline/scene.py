"""Blender scene helpers shared by the stages that render."""
import bpy
import numpy as np
from mathutils import Vector


def open_blend(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(o)
    return s


def world(colour=(0, 0, 0), strength=0.0):
    w = bpy.data.worlds.new("Pipeline")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*colour, 1)
    bg.inputs[1].default_value = strength
    bpy.context.scene.world = w


def principled(material):
    return next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def output(material):
    return next(n for n in material.node_tree.nodes if n.type == "OUTPUT_MATERIAL")


def tilted(view):
    """The same view without lens shift, which Unity cameras do not have: the camera looks a little higher instead."""
    loc, target, lens, shift = (*view, 0.0)[:4]
    f = (Vector(target) - Vector(loc)).normalized()
    up = f.cross(Vector((0, 0, 1))).normalized().cross(f)
    return tuple(loc), tuple(Vector(loc) + (f + up * shift * 36 / lens) * 10), lens


def camera(view):
    """Camera from a VIEWS entry: (from, to, focal length, shift)."""
    loc, target, lens, shift = (*view, 0.0)[:4]
    data = bpy.data.cameras.new("view")
    data.lens, data.shift_y, data.clip_start = lens, shift, .02
    o = bpy.data.objects.new("view", data)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def panorama_camera(loc=(0, 0, 0)):
    data = bpy.data.cameras.new("pano")
    data.type, data.panorama_type, data.clip_start = "PANO", "EQUIRECTANGULAR", .02
    o = bpy.data.objects.new("pano", data)
    o.location, o.rotation_euler = loc, (np.pi / 2, 0, 0)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def render(path, size, exr=True):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = size
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "OPEN_EXR" if exr else "PNG"
    if exr:
        s.render.image_settings.color_depth = "32"
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def loops(mesh, layer):
    a = np.empty(len(mesh.loops) * 2, "f")
    mesh.uv_layers[layer].data.foreach_get("uv", a)
    return a.reshape(-1, 2)


def triangles(mesh):
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)
