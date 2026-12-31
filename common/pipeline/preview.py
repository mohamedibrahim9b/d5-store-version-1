"""Pictures of a hall.

draft    the shape with its real lights, straight after 'build' (no bake needed)
preview  the exported Unity files, shaded the way the Showroom/Baked Hall shader does it
"""
import bpy
import cv2
import numpy as np

from . import bake, core, images, scene

SIGN_GLOW = 1.6                             # same value as ShowroomHallSetup.cs
UNITY_EXPOSURE, CONTRAST = -.2, 5           # same values as ShowroomHallSetup.cs
LOCAL_LIGHT, POLISH = .7, .5                # gold: how much its reflection follows the baked light and the brushed look, same as ShowroomHallSetup.cs
# material: (albedo texture, colour (with a texture: tint), tile in metres, metallic, roughness, reflectance), same as ShowroomHallSetup.cs
LOOK = {
    "Mat_Marble_Floor": ("T_Marble_Floor_Albedo", None, 3.2, 0, .08, .07),
    "Mat_Marble_Dark": ("T_Marble_Dark_Albedo", None, 1.6, 0, .08, .07),
    "Mat_Marble_Wall": ("T_Marble_Wall_Albedo", None, 3.0, 0, .24, .04),
    "Mat_Marble_Light": ("T_Marble_Light_Albedo", None, 3.0, 0, .20, .04),
    "Mat_Gold_Brass": ("T_Gold_Polish_Albedo", (1, .977, .884), .8, .95, .17, .04),
    "Mat_Gold_Antique": (None, (.34, .20, .072), 1, .95, .30, .04),
    "Mat_Sign_Panel": (None, (.069, .034, .019), 1, 0, .70, .04),
    "Mat_Ceiling_Plaster": (None, (.93, .90, .86), 1, 0, .85, .04),
    "Mat_Plants": ("T_Plants_Albedo", (1.142,) * 3, 1, 0, .55, .04),
    "Mat_Cream_Lacquer": (None, (.88, .835, .76), 1, 0, .22, .04),
    "Mat_Fabric_Cream": (None, (.74, .66, .55), 1, 0, .85, .04),
    "Mat_Mirror": (None, (.90, .90, .88), 1, 1, .04, .04),
    "Mat_Light_Panel": (None, (1, .91, .78), 1, 0, .50, .04),
    "Mat_Pastel_Sky": (None, (.42, .61, .72), 1, 0, .30, .04),
    "Mat_Pastel_Blush": (None, (.80, .47, .42), 1, 0, .30, .04),
    "Mat_Pastel_Mint": (None, (.46, .66, .50), 1, 0, .30, .04),
    "Mat_Pastel_Butter": (None, (.85, .64, .30), 1, 0, .30, .04),
    "Mat_Sport_Coral": (None, (.78, .20, .09), 1, 0, .32, .04),
    "Mat_Sport_Navy": (None, (.035, .075, .17), 1, 0, .32, .04),
    "Mat_Sport_Volt": (None, (.55, .68, .10), 1, 0, .32, .04),
}


def linear(colour):
    return ((np.array(colour) + .055) / 1.055) ** 2.4


def shoot(hall, views, folder, stops, size, prefix="", unity=False):
    folder.mkdir(parents=True, exist_ok=True)
    names = views or list(hall.VIEWS)
    unknown = set(names) - set(hall.VIEWS)
    if unknown:
        raise SystemExit("Unknown view %s. Available: %s" % (sorted(unknown), ", ".join(hall.VIEWS)))
    for n in names:
        scene.camera(scene.tilted(hall.VIEWS[n]) if unity else hall.VIEWS[n])
        raw = hall.work / "view.exr"
        raw.parent.mkdir(parents=True, exist_ok=True)
        scene.render(raw, size)
        path = folder / (prefix + n + ".jpg")
        cv2.imwrite(str(path), images.develop(images.read_exr(raw) * (linear(hall.UNITY_FILTER) if unity else 1), stops, CONTRAST if unity else 0), [cv2.IMWRITE_JPEG_QUALITY, 93])
        raw.unlink()
        print("picture:", path.relative_to(core.ROOT), flush=True)


def draft(hall, views=None, size=(1280, 720)):
    s = scene.open_blend(core.need(hall.blend, "build " + hall.name))
    scene.world()
    bake.rig(hall).show({g: w[0] for g, w in hall.GROUPS.items()})
    for name, look in hall.SIGNS.items():             # section names, when their pictures exist
        if (hall.folder / "signs" / ("Sign_%s.png" % name)).is_file():
            add_sign({"name": name, "outward": core.to_unity(look)}, bpy.data.objects["Anchor_Sign_" + name].location.copy(), hall.folder / "signs",
                     hall.SIGN_SIZE)
    c = s.cycles
    c.samples, c.use_denoising, c.max_bounces, c.sample_clamp_indirect = 32, True, 6, 8
    shoot(hall, views, hall.work, hall.EXPOSURE, size, "draft_")


def blurred(strip, roughness, path):
    """Reflection picture for one roughness (GGX), as an equirectangular image."""
    a = roughness ** 2
    w, h, count = (2048, 1024, 32) if roughness < .15 else (512, 256, 96)
    n = images.pano_directions(w, h)[0].astype("f")
    up = np.where(abs(n[..., 2:3]) < .99, np.array([0, 0, 1.], "f"), np.array([1, 0, 0.], "f"))
    t = np.cross(up, n)
    t /= np.linalg.norm(t, axis=-1, keepdims=True)
    b, total, weight = np.cross(n, t), np.zeros_like(n), 0
    for i in range(count):
        x, turn = (i + .5) / count, 2 * np.pi * ((i * .6180339887) % 1)
        ct = np.sqrt((1 - x) / (1 + (a * a - 1) * x))
        st, nl = np.sqrt(1 - ct * ct), 2 * ct * ct - 1
        if nl <= 0:
            continue
        half = t * (st * np.cos(turn)) + b * (st * np.sin(turn)) + n * ct
        total += images.sample_cube(strip, 2 * ct * half - n) * nl
        weight += nl
    images.write_exr(path, total / weight, half=False)
    im = bpy.data.images.load(str(path))
    im.colorspace_settings.name = "Non-Color"
    return im


class Shader:
    """Small wrapper to write the Unity shader as Blender nodes."""

    def __init__(self, material):
        material.use_nodes = True
        self.nt = material.node_tree
        self.nt.nodes.clear()

    def node(self, kind, **settings):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for k, v in settings.items():
            setattr(n, k, v)
        return n

    def put(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.nt.links.new(value, socket)
        else:
            socket.default_value = value

    def vec(self, op, a, b=None, scalar=False):
        n = self.node("VectorMath", operation=op)
        self.put(a, n.inputs[0])
        if b is not None:
            self.put(b, n.inputs[3 if op == "SCALE" else 1])
        return n.outputs[1 if scalar else 0]

    def num(self, op, a, b=0.0):
        n = self.node("Math", operation=op)
        self.put(a, n.inputs[0])
        self.put(b, n.inputs[1])
        return n.outputs[0]

    def split(self, v):
        n = self.node("SeparateXYZ")
        self.put(v, n.inputs[0])
        return n.outputs

    def finish(self, colour):
        e, o = self.node("Emission"), self.node("OutputMaterial")
        self.put(colour, e.inputs[0])
        self.nt.links.new(e.outputs[0], o.inputs[0])


def unity_shader(material, light, env, data, uv_names):
    s = Shader(material)
    texture, colour, tile, metal, rough, reflectance = LOOK[material.name.split(".")[0]]
    if texture:
        uv, scale, tex = s.node("UVMap", uv_map=uv_names[0]), s.node("Mapping"), s.node("TexImage")
        scale.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1)
        tex.image = bpy.data.images.load(str(core.COMMON / "textures" / (texture + ".png")), check_existing=True)
        s.put(uv.outputs[0], scale.inputs[0])
        s.put(scale.outputs[0], tex.inputs[0])
        tex.image.alpha_mode = "CHANNEL_PACKED"
        albedo = s.vec("MULTIPLY", tex.outputs[0], colour) if colour else tex.outputs[0]
    else:
        rgb = s.node("RGB")
        rgb.outputs[0].default_value = (*colour, 1)
        albedo = rgb.outputs[0]
    uv, lm = s.node("UVMap", uv_map=uv_names[1]), s.node("TexImage", image=light)
    s.put(uv.outputs[0], lm.inputs[0])
    keep = .96 * (1 - metal)
    diffuse = s.vec("SCALE", s.vec("MULTIPLY", albedo, lm.outputs[0]), keep)

    # reflected ray -> where it meets the room -> colour of the probe picture there
    geo = s.node("NewGeometry")
    n, view, at = (geo.outputs[k] for k in ("Normal", "Incoming", "Position"))
    nv = s.vec("DOT_PRODUCT", n, view, True)
    ray = s.vec("SUBTRACT", s.vec("SCALE", n, s.num("MULTIPLY", nv, 2.)), view)
    blender = lambda p: (-p[0], -p[2], p[1])
    a, b = blender(data["roomMin"]), blender(data["roomMax"])
    lo, hi = tuple(map(min, a, b)), tuple(map(max, a, b))
    hit = s.split(s.vec("MAXIMUM", *(s.vec("DIVIDE", s.vec("SUBTRACT", c, at), ray) for c in (hi, lo))))
    t = s.num("MINIMUM", s.num("MINIMUM", hit[0], hit[1]), hit[2])
    if data["roundRadius"] and "Marble_Floor" in material.name + ("Marble_Floor" if "Dark" in material.name else ""):
        rh, ph = s.vec("MULTIPLY", ray, (1, 1, 0)), s.vec("MULTIPLY", at, (1, 1, 0))
        qa, qb = s.vec("DOT_PRODUCT", rh, rh, True), s.vec("DOT_PRODUCT", ph, rh, True)
        qc = s.num("SUBTRACT", s.vec("DOT_PRODUCT", ph, ph, True), data["roundRadius"] ** 2)
        root = s.num("SQRT", s.num("MAXIMUM", s.num("SUBTRACT", s.num("MULTIPLY", qb, qb), s.num("MULTIPLY", qa, qc))))
        t = s.num("MINIMUM", s.num("DIVIDE", s.num("SUBTRACT", root, qb), s.num("MAXIMUM", qa, 1e-6)),
                  s.num("DIVIDE", data["roundCeiling"], s.num("MAXIMUM", s.split(ray)[2], 1e-4)))
    wide, long, low = data.get("lowCeiling", (0, 0, 0))
    if low:                                         # a ray that misses the opening of the lower ceiling stops there
        up = s.num("DIVIDE", s.num("SUBTRACT", low, s.split(at)[2]), s.num("MAXIMUM", s.split(ray)[2], 1e-4))
        place = s.split(s.vec("ABSOLUTE", s.vec("ADD", at, s.vec("SCALE", ray, up))))
        out = s.num("MAXIMUM", s.num("GREATER_THAN", place[0], wide), s.num("GREATER_THAN", place[1], long))
        stops = s.num("MULTIPLY", s.num("MULTIPLY", out, s.num("GREATER_THAN", up, 0.)), s.num("GREATER_THAN", s.split(ray)[2], 1e-4))
        t = s.num("MINIMUM", t, s.num("ADD", up, s.num("MULTIPLY", s.num("SUBTRACT", 1., stops), 1e4)))
    d = s.vec("SUBTRACT", s.vec("ADD", at, s.vec("SCALE", ray, t)), blender(data["probe"]))
    # Blender reads equirectangular pictures with the centre along +X, ours look along +Y
    x, y, z = s.split(d)[:3]
    turned, pic = s.node("CombineXYZ"), s.node("TexEnvironment", image=env)
    s.put(y, turned.inputs[0])
    s.put(s.num("MULTIPLY", x, -1.), turned.inputs[1])
    s.put(z, turned.inputs[2])
    s.put(turned.outputs[0], pic.inputs[0])
    f0 = s.vec("ADD", s.vec("SCALE", albedo, metal), (reflectance * (1 - metal),) * 3)
    fresnel = s.num("POWER", s.num("SUBTRACT", 1., s.num("MAXIMUM", nv, 0.)), 5.)
    spec = s.vec("ADD", s.vec("SCALE", f0, s.num("SUBTRACT", 1., fresnel)),
                 s.vec("SCALE", (min(1, 2 - rough - keep),) * 3, fresnel))
    shine = s.vec("SCALE", s.vec("MULTIPLY", spec, pic.outputs[0]), 1 / (rough ** 4 + 1))
    if "Gold" in material.name:
        average = 1.1 * sum(v * k for v, k in zip(data["equator"], (.3, .6, .1)))
        near = s.num("DIVIDE", s.vec("DOT_PRODUCT", lm.outputs[0], (.3, .6, .1), True), average)
        shine = s.vec("SCALE", shine, s.num("POWER", s.num("MINIMUM", s.num("MAXIMUM", near, .15), 3.), LOCAL_LIGHT))
        if texture:
            shine = s.vec("SCALE", shine, s.num("ADD", 1 - .5 * POLISH, s.num("MULTIPLY", tex.outputs[1], POLISH)))
    ones = (1., 1., 1.)
    colour = s.vec("ADD", s.vec("MULTIPLY", diffuse, s.vec("SUBTRACT", ones, spec)), shine)      # mirrored light does not reach the colour below
    if "Light_Panel" in material.name:
        colour = s.vec("ADD", colour, tuple(((v + .055) / 1.055) ** 2.4 * data["ledGlow"] * k for v, k in zip((.62, .56, .47), (1, 1, 1))))
    s.finish(colour)


def glass_shader(material):
    """Showroom/Glass without its reflection, which is faint from the picture angles."""
    s = Shader(material)
    emit, clear, mix, out = (s.node(k) for k in ("Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    emit.inputs[0].default_value = (.80, .78, .69, 1)
    mix.inputs[0].default_value = .11
    for a, b in ((clear.outputs[0], mix.inputs[1]), (emit.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        s.nt.links.new(a, b)


def add_sign(sign, anchor, folder, size):
    """The sign picture, placed like ShowroomHallSetup.AddSigns does."""
    from mathutils import Vector
    out = Vector((-sign["outward"][0], -sign["outward"][2], sign["outward"][1])).normalized()
    up = Vector((0, 0, 1))
    side = out.cross(up)
    c = anchor + out * .040 + up * .012
    w, h = size[0] / 2, size[1] / 2
    me = bpy.data.meshes.new("Sign")
    me.from_pydata([c - side * w - up * h, c + side * w - up * h, c + side * w + up * h, c - side * w + up * h],
                   [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    o = bpy.data.objects.new("Sign", me)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("Sign_" + sign["name"])
    me.materials.append(m)
    s = Shader(m)
    tex, emit, clear, mix, res = (s.node(k) for k in ("TexImage", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    tex.image = bpy.data.images.load(str(folder / ("Sign_%s.png" % sign["name"])))
    s.put(tex.outputs[0], emit.inputs[0])
    emit.inputs[1].default_value = SIGN_GLOW
    for a, b in ((tex.outputs[1], mix.inputs[0]), (clear.outputs[0], mix.inputs[1]), (emit.outputs[0], mix.inputs[2]),
                 (mix.outputs[0], res.inputs[0])):
        s.nt.links.new(a, b)


def preview(hall, views=None, size=(1920, 1080), folder=None):
    light = hall.unity / "Light"
    data = core.read_json(core.need(light / (hall.ID + "_Data.json"), "export " + hall.name))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    bpy.ops.import_scene.fbx(filepath=core.need(hall.fbx, "export " + hall.name))
    scene.world()
    baked = bpy.data.images.load(str(light / (hall.ID + "_Light.exr")))
    baked.colorspace_settings.name = "Non-Color"
    strip = images.read_exr(light / (hall.ID + "_Reflection.exr"))
    parts = [o for o in s.objects if o.type == "MESH"]
    uv_names = [u.name for u in parts[0].data.uv_layers]
    hall.work.mkdir(parents=True, exist_ok=True)
    envs = {}
    for m in {m for o in parts for m in o.data.materials}:
        name = m.name.split(".")[0]
        if name == "Mat_LED_Warm":
            Shader(m).finish(tuple(v * data["ledGlow"] for v in (1, .90, .74)) + (1,))
            continue
        if name == "Mat_Glass_Clear":
            glass_shader(m)
            continue
        rough = LOOK[name][4]
        if rough not in envs:
            envs[rough] = blurred(strip, rough, hall.work / ("reflection_%03d.exr" % (rough * 100)))
        unity_shader(m, baked, envs[rough], data, uv_names)
    for sign in data["signs"]:
        anchor = next(o for o in s.objects if o.name.split(".")[0] == "Anchor_Sign_" + sign["name"])
        add_sign(sign, anchor.matrix_world.translation.copy(), hall.folder / "signs", data.get("signSize", hall.SIGN_SIZE))
    c = s.cycles
    c.samples, c.use_denoising, c.max_bounces, c.transparent_max_bounces = 24, False, 0, 8
    shoot(hall, views, folder or hall.folder / "previews", data["exposure"] + UNITY_EXPOSURE, size, unity=True)
