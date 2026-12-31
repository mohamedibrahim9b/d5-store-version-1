"""Paths, hall settings and small file helpers used by every pipeline stage. Needs only the standard library."""
import importlib.util
import json
from fnmatch import fnmatch
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
COMMON, HALLS, WORK, DIST = ROOT / "common", ROOT / "halls", ROOT / "work", ROOT / "dist"
EXHIBITIONS = ROOT / "exhibitions"      # exhibitions/<exhibition>/<hall>/ ; halls/ keeps the loose halls

# Every setting a hall.py may define. All positions are Blender metres: +Z up, front door wall at -Y.
DEFAULTS = dict(
    TITLE="",                           # name shown in the Unity menu
    ROOM_MIN=(-5, -5, 0), ROOM_MAX=(5, 5, 4),   # inner size of the room, used by the reflections
    ROUND=None,                         # (radius, ceiling height) for a round room, else None
    LOW_CEILING=None,                   # (half width, half length, height) when a lower ceiling surrounds a raised middle, for the reflections
    PROBE=(0, 0, 2),                    # point the reflection picture is taken from
    EYES=[(0, 0, 1.7)],                 # places a visitor can stand; used to look for holes and hidden faces
    LIMIT=110000,                       # triangle budget
    GROUPS={"all": (1.0, 1.0)},         # light group: (weight in the hall, weight in the reflections)
    LIGHTS=None,                        # function(rig) that places the lights, see bake.Rig
    BOUNCES=8, CLAMP=8,                 # light bounces / brightest indirect sample; both change the look, keep them fixed
    WHITE_BALANCE=(1.0, 1.0, 1.0),      # colour correction of the baked light
    CLEAN_REACH=1.0,                    # how far narrow surfaces average their light; raise it for big halls with few texels per metre
    FINISH=None,                        # optional function(light, position, normal, mask, layout) after cleaning
    ATLAS_SCALE=(),                     # (object pattern, factor): more or less lightmap detail; first match wins
    LIGHT_SIZE=None,                    # lightmap size in Unity; bake at 2048 and shrink to 1024, never bake at 1024 (it smudges)
    LIFT_KEEP=(),                       # object patterns that 'build' must not lift off the surface they lie on (see overlap.py)
    CULL=False,                         # drop faces nobody can see from EYES when exporting
    CULL_KEEP=(), CULL_SOFT=(),         # patterns never culled / culled only when all their neighbours are hidden
    PIVOTS=(),                          # patterns exported as separate objects that keep their own pivot (doors)
    ZONE=None,                          # function(object name, face centre) -> name of the merged Unity mesh, or "Group/Mesh"
    SIGNS={},                           # sign name: direction a visitor looks to read it; needs an Anchor_Sign_<name> empty
    SIGN_SIZE=(3.10, .62),              # width and height of the sign pictures in metres (5 : 1)
    EXPOSURE=0.0, LED_GLOW=4.0,         # brightness in Unity, in stops / glow of the light strips
    UNITY_FILTER=(.98, 1, 1.045),       # colour filter in Unity: the baked light comes out slightly yellower than the Blender pictures
    VIEWS={},                           # picture name: (from, to, focal length mm, vertical shift)
)


def hall_folders():
    """{hall name: folder} for halls/<hall> and exhibitions/<exhibition>/<hall>. Names must be unique."""
    found = {}
    paths = list(HALLS.glob("*/hall.py")) + list(EXHIBITIONS.glob("*/*/hall.py"))
    for p in sorted(paths):
        name = p.parent.name
        if name.startswith("_"):
            continue
        if name in found:
            raise SystemExit("Two halls are called '%s': %s and %s" % (name, found[name], p.parent))
        found[name] = p.parent
    return found


def hall_names():
    return sorted(hall_folders())


def load(name):
    """Settings of one hall plus its folders."""
    folder = hall_folders().get(name)
    if folder is None:
        raise SystemExit("Unknown hall '%s'. Available: %s" % (name, ", ".join(hall_names()) or "none"))
    spec = importlib.util.spec_from_file_location("hall_" + name, folder / "hall.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    given = {k: v for k, v in vars(module).items() if k.isupper()}
    unknown = set(given) - set(DEFAULTS) - {"ID"}
    if unknown:
        raise SystemExit("%s/hall.py: unknown settings %s (use lower case for your own values)" % (name, sorted(unknown)))
    hall = SimpleNamespace(**{**DEFAULTS, **given})
    hall.name, hall.folder, hall.work = name, folder, WORK / name
    hall.exhibition = folder.parent.name if folder.parent.parent == EXHIBITIONS else ""
    hall.unity, hall.bake = folder / "unity", WORK / name / "bake"
    hall.blend, hall.fbx = hall.work / (hall.ID + ".blend"), hall.unity / (hall.ID + ".fbx")
    hall.TITLE = hall.TITLE or hall.ID
    return hall


def need(path, command):
    """Stop with a useful message when an earlier stage has not run."""
    if not Path(path).is_file():
        raise SystemExit("Missing %s. Run first:  python showroom.py %s" % (Path(path).relative_to(ROOT), command))
    return str(path)


def match(name, patterns):
    return any(fnmatch(name, p) for p in patterns)


def to_unity(p):
    """Blender position or direction -> Unity axes, as the FBX importer places the hall."""
    return [round(float(v), 4) + 0.0 for v in (-p[0], p[2], -p[1])]


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
