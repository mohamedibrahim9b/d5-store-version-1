#!/usr/bin/env python3
"""Showroom halls: from a Python description to a baked, mobile-ready Unity hall.

  python showroom.py list                          halls and their numbers
  python showroom.py new garden --id GardenHall --title "Garden Hall"
  python showroom.py new garden --id GardenHall --title "Garden Hall" --exhibition d5   (inside exhibitions/d5/)

  python showroom.py build    <hall>               shape, UVs and the audit          (seconds)
  python showroom.py draft    <hall>               pictures of the shape, no bake    (minutes)
  python showroom.py bake     <hall> [--quick]     light bake, 2048 px               (about an hour on 2 cores)
  python showroom.py light    <hall>               mix the light groups, clean, reflections
  python showroom.py export   <hall>               files for Unity
  python showroom.py preview  <hall>               pictures of the exported files, shaded like Unity
  python showroom.py package  <hall>|all           ZIP in dist/                      (no Blender needed)
  python showroom.py make     <hall> [--quick]     everything from build to package
  python showroom.py check                         test the project files            (no Blender needed)
"""
import argparse
import runpy
import sys

sys.dont_write_bytecode = True
from common.pipeline import core  # noqa: E402


def build(hall):
    runpy.run_path(str(hall.folder / "build.py"), run_name="__main__")
    from common.pipeline import audit, overlap
    clear = overlap.finish(hall)
    if not audit.run(hall) or not clear:
        raise SystemExit("Fix the shape before baking")


def bake(hall, a):
    from common.pipeline import bake as stage
    res, samples = (512, 16) if a.quick else (a.res, a.samples)
    stage.run(hall, res, samples, a.only)


def light(hall):
    from common.pipeline import light as stage
    stage.run(hall)


def export(hall, a):
    from common.pipeline import export as stage
    stage.run(hall, a.model_only)


def picture(hall, a, kind):
    from common.pipeline import preview as stage
    size = (960, 540) if a.quick else (1280, 720) if kind == "draft" else (1920, 1080)
    getattr(stage, kind)(hall, a.views and a.views.split(","), size)


def package(hall):
    from common.pipeline import package as stage
    stage.run(hall)


def table():
    print("%-14s %-12s %-18s %10s %7s %11s" % ("hall", "exhibition", "title", "triangles", "parts", "draw calls"))
    for n in core.hall_names():
        h = core.load(n)
        p = h.unity / "Light" / (h.ID + "_Data.json")
        d = core.read_json(p) if p.is_file() else {}
        print("%-14s %-12s %-18s %10s %7s %11s" % (n, h.exhibition or "-", h.TITLE,
              *(d.get(k, "-") for k in ("triangles", "parts", "drawCalls"))))


def main():
    sys.stdout.reconfigure(line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices="list new build draft bake light export preview package make check".split())
    ap.add_argument("hall", nargs="?", help="folder name inside halls/")
    ap.add_argument("--quick", action="store_true", help="low quality, to test the steps")
    ap.add_argument("--res", type=int, default=2048, help="lightmap size in pixels")
    ap.add_argument("--samples", type=int, default=128, help="light samples per texel")
    ap.add_argument("--only", nargs="+", metavar="OBJECT", help="bake: only these objects, e.g. --only Portal 'Column_*'")
    ap.add_argument("--views", help="draft/preview: comma-separated picture names")
    ap.add_argument("--model-only", action="store_true", help="export: new FBX, keep the light that was baked before")
    ap.add_argument("--id", help="new: file and class name, e.g. GardenHall")
    ap.add_argument("--title", help="new: name in the Unity menu, e.g. 'Garden Hall'")
    ap.add_argument("--exhibition", default="", help="new: put the hall inside exhibitions/<name>/, e.g. d5")
    a = ap.parse_args()

    if a.command == "list":
        return table()
    if a.command == "check":
        from common.pipeline import check
        sys.exit(0 if check.run([a.hall] if a.hall else core.hall_names()) else 1)
    if not a.hall:
        ap.error("which hall? " + ", ".join(core.hall_names()))
    if a.command == "new":
        if not (a.id and a.title):
            ap.error("new needs --id and --title")
        from common.pipeline import package as stage
        return stage.new_hall(a.hall, a.id, a.title, a.exhibition)
    if a.command == "package" and a.hall == "all":
        for n in core.hall_names():
            package(core.load(n))
        return None

    hall = core.load(a.hall)
    steps = {"build": lambda: build(hall), "draft": lambda: picture(hall, a, "draft"), "bake": lambda: bake(hall, a),
             "light": lambda: light(hall), "export": lambda: export(hall, a),
             "preview": lambda: picture(hall, a, "preview"), "package": lambda: package(hall)}
    for step in ("build bake light export preview package".split() if a.command == "make" else [a.command]):
        print("== %s %s" % (step, hall.name), flush=True)
        steps[step]()
    return None


if __name__ == "__main__":
    main()
