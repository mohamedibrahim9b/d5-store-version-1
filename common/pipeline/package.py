"""Stage 'package': one ZIP per hall, ready to copy into a Unity project. Needs only Python."""
import shutil
import zipfile

from . import core

TEXTURES = ("T_Marble_Floor_Albedo", "T_Marble_Dark_Albedo", "T_Marble_Wall_Albedo", "T_Marble_Light_Albedo",
            "T_Plants_Albedo", "T_Gold_Polish_Albedo", "T_Gold_Normal")


def fill(template, hall, data):
    text = (core.COMMON / "unity" / template).read_text(encoding="utf-8")
    for key, value in (("ID", hall.ID), ("TITLE", hall.TITLE), ("TRIANGLES", format(data["triangles"], ",")),
                       ("PARTS", data["parts"]), ("DRAWCALLS", data["drawCalls"])):
        text = text.replace("{{%s}}" % key, str(value))
    return text


def files(hall):
    """[(path inside the package, source file or text)]"""
    data = core.read_json(core.need(hall.unity / "Light" / (hall.ID + "_Data.json"), "export " + hall.name))
    own, shared = "Assets/%s/" % hall.ID, "Assets/ShowroomCommon/"
    out = [("README.md", fill("PACKAGE_README.md", hall, data)),
           (own + "Editor/%sMenu.cs" % hall.ID, fill("HallMenu.cs.template", hall, data)),
           (own + hall.ID + ".fbx", hall.fbx)]
    out += [(own + "Light/%s_%s" % (hall.ID, f), hall.unity / "Light" / ("%s_%s" % (hall.ID, f)))
            for f in ("Light.exr", "Reflection.exr", "Data.json")]
    out += [(own + "Signs/Sign_%s.png" % s["name"], hall.folder / "signs" / ("Sign_%s.png" % s["name"]))
            for s in data["signs"]]
    out += [(shared + "Textures/%s.png" % t, core.COMMON / "textures" / (t + ".png")) for t in TEXTURES]
    out += [(shared + "Shaders/" + p.name, p) for p in sorted((core.COMMON / "unity" / "Shaders").glob("*.shader"))]
    out += [(shared + "Editor/" + p.name, p) for p in sorted((core.COMMON / "unity" / "Editor").glob("*.cs"))]
    out += [("Previews/" + p.name, p) for p in sorted((hall.folder / "previews").glob("*.jpg"))]
    missing = [str(p.relative_to(core.ROOT)) for _, p in out if not isinstance(p, str) and not p.is_file()]
    if missing:
        raise SystemExit("Missing files for %s: %s" % (hall.name, ", ".join(missing)))
    return out


def run(hall):
    name = hall.TITLE.replace(" ", "-") + "-Unity"
    core.DIST.mkdir(exist_ok=True)
    path = core.DIST / (name + ".zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for inside, source in files(hall):
            if isinstance(source, str):
                z.writestr("%s/%s" % (name, inside), source)
            else:
                z.write(source, "%s/%s" % (name, inside))
    print("package: %s (%.0f MB)" % (path.relative_to(core.ROOT), path.stat().st_size / 1e6))


def new_hall(folder, hall_id, title, exhibition=""):
    """Start a hall from halls/_template, loose in halls/ or inside exhibitions/<exhibition>/."""
    if exhibition and not (exhibition.isidentifier() and exhibition.isascii()):
        raise SystemExit("--exhibition must be one English word without spaces, such as d5")
    if folder in core.hall_folders():
        raise SystemExit("A hall called %s already exists" % folder)
    base = core.EXHIBITIONS / exhibition if exhibition else core.HALLS
    target = base / folder
    if target.exists():
        raise SystemExit("%s already exists" % target.relative_to(core.ROOT))
    if not (hall_id.isidentifier() and hall_id.isascii()):
        raise SystemExit("--id must be one English word without spaces, such as GardenHall")
    if hall_id in {core.load(n).ID for n in core.hall_names()}:
        raise SystemExit("The id %s is already used" % hall_id)
    if exhibition and not base.exists():
        base.mkdir(parents=True)
        (base / "README.md").write_text("# %s\n\nHalls of this exhibition. Each folder is one hall, built from "
                                        "halls/_template.\n" % exhibition, encoding="utf-8")
    shutil.copytree(core.HALLS / "_template", target, ignore=shutil.ignore_patterns("__pycache__"))
    for p in target.glob("*.py"):
        p.write_text(p.read_text(encoding="utf-8").replace("TemplateHall", hall_id).replace("Template Hall", title),
                     encoding="utf-8")
    print("created %s. Next:  python showroom.py build %s" % (target.relative_to(core.ROOT), folder))
