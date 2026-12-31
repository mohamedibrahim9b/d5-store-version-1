"""Reads the pictures of 'bash tools/unity.sh flicker': does anything flicker when the visitor moves?
Two numbers per hall:  fighting  views where two surfaces take turns after a step of half a millimetre (must be 0)
                       crawling  part of the picture that changes when the view turns by half a pixel (thin gold and light strips)
Writes the worst views, with the places marked in red, next to the pictures.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

W, H = 786, 1450
folder, bad = Path(sys.argv[1]), 0


def load(name):
    return np.fromfile(folder / (name + ".raw"), "u1").reshape(H, W, 3)[::-1].astype("f")


def between(a, b):
    """The mean of two pictures as light, not as stored numbers: what a well drawn edge shows half way."""
    return 255 * (((a / 255) ** 2.2 + (b / 255) ** 2.2) / 2) ** (1 / 2.2)


for hall in ("GalleryHall", "KidsHall", "SneakersHall"):
    views = []
    for first in sorted(folder.glob(hall + "_?_?_0.raw")):
        name = first.stem[:-2]
        still, step, half, whole = (load("%s_%d" % (name, i)) for i in range(4))
        fight = cv2.erode((abs(still - step).max(-1) > 12).astype("u1"), np.ones((2, 2)))
        crawl = (abs(half - between(still, whole)).max(-1) > 16).astype("u1")       # half way must look like the mean of both ends
        views.append((name, fight.mean() * 100, crawl.mean() * 100, fight, crawl, still))
    fights = [v for v in views if v[1] > .01]
    bad += len(fights)
    print("%-13s fighting %d of %d views   crawling %.2f%% of the picture" % (hall, len(fights), len(views), np.mean([v[2] for v in views])))
    tiles = []
    for k in (1, 2):
        for v in sorted(views, key=lambda v: -v[k])[:4]:
            picture = v[5].copy()
            picture[cv2.dilate(v[k + 2], np.ones((3, 3))) > 0] = 255, 0, 0
            picture = np.ascontiguousarray(picture[..., ::-1].astype("u1"))
            cv2.putText(picture, "%s %.2f%%" % (v[0], v[k]), (10, 50), 0, 1.2, (0, 0, 255), 3)
            tiles.append(cv2.resize(picture, (W // 2, H // 2), interpolation=cv2.INTER_AREA))
    cv2.imwrite(str(folder / (hall + "_worst.jpg")), np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])]))
print("FLICKER OK" if not bad else "FLICKER: look at %s/*_worst.jpg" % folder)
raise SystemExit(bad > 0)
