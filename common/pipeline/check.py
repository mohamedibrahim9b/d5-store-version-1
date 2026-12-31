"""Stage 'check': quick test of the project files, no Blender needed. Run it before every commit."""
import ast
import re
import subprocess

from . import core, package

IDENTIFIERS = {"probe", "roomMin", "roomMax", "sky", "equator", "ground"}
LIMIT_MB = 50                               # GitHub warns above this size
UNITY = core.COMMON / "unity"
# Thin gold lines and solid letters crawl on a phone when the visitor turns (docs/PHONE_LOOK.md). What keeps them calm, and must
# stay wired together: (file, text that must be in it, what goes wrong without it)
CALM = [
    ("Shaders/ShowroomCalmLines.shader", 'Shader "Hidden/Showroom/Calm Lines"', "the edge filter shader is missing"),
    ("Tour/Runtime/TourCalmLines.cs", "class TourCalmLines", "the edge filter is missing"),
    ("Tour/Runtime/TourSpeed.cs", "calmLines.enabled = CalmLines", "TourSpeed no longer switches the edge filter"),
    ("Tour/Editor/ShowroomTourSetup.cs", 'Shader.Find("Hidden/Showroom/Calm Lines")', "the tour no longer adds the edge filter"),
    ("Tour/Editor/ShowroomTourSetup.cs", "AntialiasingMode.None", "the camera smooths edges itself again: that smears letters"),
    ("Tour/Editor/ShowroomTourSetup.cs", "ShowroomFarSigns.Build(", "the tour no longer hangs far pictures of the signs"),
    ("Shaders/ShowroomFarSign.shader", 'Shader "Showroom/Far Sign"', "the far sign shader is missing"),
    ("Shaders/ShowroomBakedHall.shader", "(1 - nv) * (1 - _Metallic)", "metal turns white at grazing angles again"),
]


def project():
    problems = []
    for p in core.ROOT.rglob("*.py"):
        if {"work", "dist"} & set(p.relative_to(core.ROOT).parts):
            continue
        text = p.read_text(encoding="utf-8")
        try:
            ast.parse(text)
        except SyntaxError as e:
            problems.append("%s: %s" % (p.relative_to(core.ROOT), e))
        if re.search(r"[\"'](/tmp|/home|/Users|[A-Z]:\\)", text) and p.name != "check.py":
            problems.append("%s: absolute path" % p.relative_to(core.ROOT))
    ids = [core.load(n).ID for n in core.hall_names()]
    if len(ids) != len(set(ids)):
        problems.append("two halls share the same ID: %s" % ids)
    try:
        listed = subprocess.run(["git", "ls-files", "-z"], cwd=core.ROOT, capture_output=True, text=True, check=True)
        for f in filter(None, listed.stdout.split("\0")):
            p = core.ROOT / f
            if p.is_file() and p.stat().st_size > LIMIT_MB * 1e6:
                problems.append("%s is larger than %d MB" % (f, LIMIT_MB))
    except (OSError, subprocess.CalledProcessError):
        pass                                            # not a git checkout
    return problems + calm()


def calm():
    """The edge filter and the far signs are still wired into the tour (see CALM)."""
    problems = []
    for name, needed, fault in CALM:
        p = UNITY / name
        if not p.is_file() or needed not in p.read_text(encoding="utf-8"):
            problems.append("%s: %s" % (name, fault))
    return problems


def hall(h):
    problems = []
    data_path = h.unity / "Light" / (h.ID + "_Data.json")
    if not data_path.is_file():
        return ["not exported yet"]
    data = core.read_json(data_path)
    if data["id"] != h.ID or data["title"] != h.TITLE:
        problems.append("Data.json belongs to another hall name: export again")
    if data["triangles"] > h.LIMIT:
        problems.append("%d triangles, limit %d" % (data["triangles"], h.LIMIT))
    problems += ["Data.json: %s is wrong" % k for k in sorted(IDENTIFIERS) if len(data.get(k, ())) != 3]
    if any(a >= b for a, b in zip(data["roomMin"], data["roomMax"])):
        problems.append("Data.json: room size is inside out")
    if {s["name"] for s in data["signs"]} != set(h.SIGNS) or {s["name"] for s in data["shots"]} != set(h.VIEWS):
        problems.append("SIGNS or VIEWS changed: export again")
    # a sign with solid letters gets a soft picture for the distance (ShowroomFarSigns.cs), but only as an object of its own
    atlas = h.unity / "atlas.json"
    if atlas.is_file():
        loose = sorted(n for n in core.read_json(atlas)["objects"] if n.startswith("Sign_") and not core.match(n, h.PIVOTS))
        if loose:
            problems.append("%s not in PIVOTS: their letters will crawl from far (add \"Sign_*\" to PIVOTS in hall.py)" % ", ".join(loose))
    try:
        package.files(h)
    except SystemExit as e:
        problems.append(str(e))
    return problems


def run(names):
    results = [("project", project())] + [("hall " + n, hall(core.load(n))) for n in names]
    for title, problems in results:
        print("%-18s %s" % (title, "OK" if not problems else "PROBLEMS"))
        for p in problems:
            print("   -", p)
    return not any(p for _, p in results)
