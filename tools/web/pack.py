"""Turns Unity's web build into a small site:  python tools/web/pack.py <Out/web/Build> <site folder>
The page tools/web/index.html loads game/*.bin (gzip) and unpacks them itself, so any plain file host works."""
import gzip
import json
import shutil
import sys
from pathlib import Path

build, site = map(Path, sys.argv[1:3])
game = site / "game"
shutil.rmtree(site, ignore_errors=True)
game.mkdir(parents=True)
sizes = {}
for ending, name in ((".loader.js", "loader.js"), (".framework.js", "framework.js"), (".data", "data.bin"), (".wasm", "code.bin")):
    data = next(build.glob("*" + ending)).read_bytes()
    if name.endswith(".bin"):
        data = gzip.compress(data, 9, mtime=0)
        sizes[name] = len(data)
    (game / name).write_bytes(data)
page = (Path(__file__).parent / "index.html").read_text(encoding="utf-8")
assert page.count("/*SIZES*/{}") == 1
(site / "index.html").write_text(page.replace("/*SIZES*/{}", json.dumps(sizes)), encoding="utf-8")
print("site: %s, %.1f MB to download" % (site, sum(p.stat().st_size for p in site.rglob("*") if p.is_file()) / 1e6))
