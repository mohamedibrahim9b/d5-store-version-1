"""Pictures of the fixtures in a plain studio, straight after build.py. Usage: python fixtures/draft.py [number ...]"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "fixtures"
bpy.ops.wm.open_mainfile(filepath=str(OUT / "Fixtures.blend"))
s = bpy.context.scene
s.render.engine = "CYCLES"
c = s.cycles
c.samples, c.use_denoising, c.max_bounces, c.transmission_bounces, c.sample_clamp_indirect = 40, True, 14, 14, 4
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = .22
for name, power in (("Mat_LED_Warm", 13.0), ("Mat_Light_Panel", 1.5)):
    p = next(n for n in bpy.data.materials[name].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Emission Color"].default_value = (1, .74, .42, 1) if "LED" in name else (1, .88, .70, 1)
    p.inputs["Emission Strength"].default_value = power
w = bpy.data.worlds.new("Studio")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1, .95, .88, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .42
s.world = w
nt = w.node_tree                                      # bright above, darker at the horizon: gives the gold something to reflect
geo, sep, ramp = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB"))
nt.links.new(geo.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs[2], ramp.inputs[0])
nt.links.new(ramp.outputs[0], nt.nodes["Background"].inputs[0])
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = .10, (.30, .25, .20, 1)
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = .75, (1.7, 1.55, 1.35, 1)
# studio: floor with a curved back
me = bpy.data.meshes.new("Studio")
prof = [(-30, 0), (4, 0)] + [(4 + 3 * math.sin(a), 3 - 3 * math.cos(a)) for a in (i * math.pi / 24 for i in range(1, 13))] + [(7, 20)]
v = [(x, y, z) for y, z in prof for x in (-40, 40)]
me.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)])
me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
studio = bpy.data.objects.new("Studio", me)
m = bpy.data.materials.new("Studio")
m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.84, .79, .70, 1)
m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7
me.materials.append(m)
s.collection.objects.link(studio)
for loc, size, power, col in (((-5, -6, 6), 4, 420, (1, .95, .88)), ((6, -4, 4), 5, 130, (1, .92, .82))):
    d = bpy.data.lights.new("key", "AREA")
    d.size, d.energy, d.color = size, power, col
    o = bpy.data.objects.new("key", d)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, .8)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(o)
cam = bpy.data.cameras.new("cam")
cam.lens = 60
co = bpy.data.objects.new("cam", cam)
s.collection.objects.link(co)
s.camera = co
s.render.resolution_x, s.render.resolution_y = 960, 760
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.quality = 93
items = sorted((o for o in bpy.data.objects if o.name.startswith("Fix_")), key=lambda o: o.name)
want = [int(a) for a in sys.argv[1:]] or range(1, len(items) + 1)
for i in want:
    for o in items:
        o.hide_render = o is not items[i - 1]
    o = items[i - 1]
    lo = Vector([min(q.co[k] for q in o.data.vertices) for k in range(3)])
    hi = Vector([max(q.co[k] for q in o.data.vertices) for k in range(3)])
    side = -1 if i in (3, 4, 7, 9, 12) else 1
    d = Vector((.50 * side, -1, .30 if hi.z > 1.7 else .44)).normalized()
    mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z * .47))
    co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    inv = co.rotation_euler.to_matrix().transposed()
    dist = 1.0
    for x in (lo.x, hi.x):                             # nearest distance that fits every corner
        for y in (lo.y, hi.y):
            for z in (0, hi.z):
                q = inv @ (Vector((x, y, z)) - mid)
                dist = max(dist, abs(q.x) / (.3 * .84) + q.z, abs(q.y) / (.3 * .84 * 760 / 960) + q.z)
    co.location = mid + d * dist
    s.render.filepath = str(OUT / ("draft_%02d.jpg" % i))
    bpy.ops.render.render(write_still=True)
    print("picture", i, flush=True)
