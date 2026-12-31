"""Reads the pictures of 'bash tools/unity.sh flicker': does anything flicker when the visitor moves?
Per hall:  fighting  views where two surfaces take turns after a step of half a millimetre (must be 0)
           crawling  part of the picture that changes when the view turns by half a pixel (thin gold and light strips)
           signs     the same for each sign with solid letters, seen from the side: part of the sign
Fails when a number is over its limit. Writes the worst views, with the places marked in red, next to the pictures.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

W, H = 786, 1450
CRAWLING, SIGN = 1.3, 6.0              # percent. The gallery, the richest hall, has 1.16 and 4.1; its letters had 16 before ShowroomFarSigns
folder, problems = Path(sys.argv[1]), []


def load(name):
    return np.fromfile(folder / (name + ".raw"), "u1").reshape(H, W, 3)[::-1].astype("f")


def between(a, b):
    """The mean of two pictures as light, not as stored numbers: what a well drawn edge shows half way."""
    return 255 * (((a / 255) ** 2.2 + (b / 255) ** 2.2) / 2) ** (1 / 2.2)


def measure(name):
    """(part that fights, part that crawls, and both as masks, and the picture)"""
    still, step, half, whole = (load("%s_%d" % (name, i)) for i in range(4))
    fight = cv2.erode((abs(still - step).max(-1) > 12).astype("u1"), np.ones((2, 2)))
    crawl = (abs(half - between(still, whole)).max(-1) > 16).astype("u1")           # half way must look like the mean of both ends
    return name, fight.mean() * 100, crawl.mean() * 100, fight, crawl, still


with ThreadPoolExecutor(4) as pool:
    for hall in sorted({p.name.split("_")[0] for p in folder.glob("*_0.raw")}):
        views = list(pool.map(measure, [p.stem[:-2] for p in sorted(folder.glob(hall + "_?_?_0.raw"))]))
        fights, crawling = [v for v in views if v[1] > .01], np.mean([v[2] for v in views])
        line = "%-13s fighting %d of %d views   crawling %.2f%% of the picture" % (hall, len(fights), len(views), crawling)
        problems += ["%s: two surfaces in the same place, %s" % (hall, v[0]) for v in fights]
        if crawling > CRAWLING:
            problems.append("%s: thin lines crawl, %.2f%% (limit %.2f%%)" % (hall, crawling, CRAWLING))
        signs = [l.split() for l in (folder / "signs.txt").read_text().splitlines() if l.startswith(hall + "_")]
        parts = []
        for name, *corners in signs:
            area = np.zeros((H, W), "u1")
            cv2.fillConvexPoly(area, np.float32(corners).reshape(-1, 2).round().astype("i4"), 1)
            view = measure(name)
            views.append(view)
            parts.append(view[4][area > 0].mean() * 100)
            if parts[-1] > SIGN:
                problems.append("%s: letters crawl, %.1f%% of the sign (limit %.1f%%)" % (name, parts[-1], SIGN))
        print(line + ("   signs " + " ".join("%.1f%%" % p for p in parts) if parts else ""))
        tiles = []
        for k in (1, 2):
            for v in sorted(views, key=lambda v: -v[k])[:4]:
                picture = v[5].copy()
                picture[cv2.dilate(v[k + 2], np.ones((3, 3))) > 0] = 255, 0, 0
                picture = np.ascontiguousarray(picture[..., ::-1].astype("u1"))
                cv2.putText(picture, "%s %.2f%%" % (v[0], v[k]), (10, 50), 0, 1.2, (0, 0, 255), 3)
                tiles.append(cv2.resize(picture, (W // 2, H // 2), interpolation=cv2.INTER_AREA))
        cv2.imwrite(str(folder / (hall + "_worst.jpg")), np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])]))
for p in problems:
    print("   -", p)
print("FLICKER OK" if not problems else "FLICKER: look at %s/*_worst.jpg, and at the table in docs/PHONE_LOOK.md" % folder)
raise SystemExit(bool(problems))
