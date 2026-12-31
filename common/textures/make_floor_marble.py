"""Draws the veins of T_Marble_Floor_Albedo.png again:  python common/textures/make_floor_marble.py [seed]

The first picture had veins that were contour lines of a noise: closed rings and hairpins that no stone has. Here the brown lines
are taken out of the stone and new ones are drawn that always run on: each vein keeps close to one direction, forks at small
angles and fades out. The picture still repeats without a seam, with the same average colour, so the baked light stays right.
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
FILE, SOURCE = HERE / "T_Marble_Floor_Albedo.png", "98184b5:common/textures/T_Marble_Floor_Albedo.png"   # the stone under the old veins
SIZE, FLOW = 2048, -28.0                    # pixels for 3.2 m; direction of the bed of the stone in degrees


def old_picture():
    data = subprocess.run(["git", "show", SOURCE], cwd=HERE, capture_output=True, check=True).stdout
    return cv2.imdecode(np.frombuffer(data, "u1"), cv2.IMREAD_COLOR).astype("f")


def without_lines(picture):
    """The stone alone: thin lines that are browner or darker than their surroundings are filled from both sides."""
    pad = 96
    p = cv2.copyMakeBorder(picture, pad, pad, pad, pad, cv2.BORDER_WRAP).astype("u1")
    grey = p.min(-1)
    hole = cv2.morphologyEx(cv2.GaussianBlur(grey, (0, 0), 1), cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    warm = p[..., 2].astype("f") - p[..., 0]                            # brown lines are warmer than the grey clouds
    line = ((hole > 5) & (warm > np.median(warm) - 3)).astype("u1")
    count, label, stats, _ = cv2.connectedComponentsWithStats(line, connectivity=8)
    line = np.isin(label, [i for i in range(1, count) if stats[i, 2:4].max() > 60]).astype("u1")          # long ones only
    wide = cv2.dilate(line, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    clean = cv2.inpaint(p, wide, 7, cv2.INPAINT_TELEA).astype("f")
    rng = np.random.default_rng(1)
    grain = cv2.GaussianBlur(rng.normal(0, 1, grey.shape).astype("f"), (0, 0), 1.2)[..., None] * 2.2     # filled places would look smooth
    clean += grain * cv2.GaussianBlur(wide.astype("f"), (0, 0), 3)[..., None]
    # the wide brown shadow beside the old veins still shows their rings: bring its colour and brightness back to the stone's
    soft = lambda q, r: cv2.GaussianBlur(q, (0, 0), r)
    lab = cv2.cvtColor(np.clip(clean, 0, 255) / 255, cv2.COLOR_BGR2LAB)
    for _ in range(2):
        shadow = np.clip(soft(lab[..., 2], 7) - soft(lab[..., 2], 60) - .15, 0, None)
        near = np.clip(shadow / .8, 0, 1)
        for c in range(3):
            lab[..., c] += near * (soft(lab[..., c], 60) - soft(lab[..., c], 7))
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)[pad:-pad, pad:-pad] * 255


def smooth_noise(rng, n, step):
    knots = rng.normal(0, 1, n // step + 4)
    return np.interp(np.arange(n) / step, np.arange(len(knots)), knots)


def vein(rng, layer, at, heading, length, width, dark, depth=0):
    """One vein: small steps that wander around a heading. It can never turn back, so it can never close a ring."""
    step, n = 6.0, max(int(length / 6), 12)
    turn = 15 * smooth_noise(rng, n, 22) + 13 * smooth_noise(rng, n, 7) + 9 * smooth_noise(rng, n, 2)
    angle = np.radians(heading + np.clip(turn, -42, 42))
    x, y = at[0] + np.cumsum(np.cos(angle)) * step, at[1] + np.cumsum(np.sin(angle)) * step
    t = np.linspace(0, 1, n)
    fade = np.clip(np.minimum(t / .10 if depth == 0 else 1, (1 - t) / .30), 0, 1)
    body = (.55 + .45 * np.clip(.6 + .6 * smooth_noise(rng, n, 9), 0, 1)) * fade
    for i in range(n - 1):
        w, v = max(width * (.45 + .55 * body[i]), 1.0), dark * body[i]
        for ox in (-SIZE, 0, SIZE):
            for oy in (-SIZE, 0, SIZE):                                 # the picture repeats
                a, b = (x[i] + ox, y[i] + oy), (x[i + 1] + ox, y[i + 1] + oy)
                if -40 < a[0] < SIZE + 40 and -40 < a[1] < SIZE + 40:
                    cv2.line(layer, tuple(int(round(q * 16)) for q in a), tuple(int(round(q * 16)) for q in b), float(v), max(int(round(w)), 1), cv2.LINE_AA, 4)
    if depth < 2:
        for _ in range(rng.poisson(length / (620 if depth == 0 else 900))):
            i = int(rng.uniform(.15, .75) * n)
            side = rng.choice((-1, 1)) * rng.uniform(16, 38)
            vein(rng, layer, (x[i], y[i]), heading + side, length * rng.uniform(.18, .42), width * .6, dark * body[i] * .8, depth + 1)


def main(seed):
    old = old_picture()
    stone = without_lines(old)
    rng, layers = np.random.default_rng(seed), []
    # number, length, width in pixels, darkness, softness
    for count, length, width, dark, soft in ((5, (1500, 2600), 4.2, .62, 1.0), (11, (700, 1500), 2.4, .42, .8), (22, (300, 800), 1.4, .26, .7)):
        layer = np.zeros((SIZE, SIZE), "f")
        for k in range(count):                                          # spread evenly over the picture, not in a bunch
            at = ((k * .618034 + rng.uniform(0, .10)) % 1 * SIZE, (k + rng.uniform(.1, .9)) / count * SIZE)
            vein(rng, layer, at, FLOW + rng.normal(0, 9) + (55 if rng.random() < .16 else 0), rng.uniform(*length), width, dark)
        big = cv2.copyMakeBorder(layer, 64, 64, 64, 64, cv2.BORDER_WRAP)
        core, halo = cv2.GaussianBlur(big, (0, 0), soft), cv2.GaussianBlur(big, (0, 0), 9)
        layers.append((core + halo * .55)[64:-64, 64:-64])
    v = np.clip(1 - np.prod([1 - np.clip(l, 0, .9) for l in layers], 0), 0, .8)[..., None]
    brown = np.array((92, 118, 143), "f")                               # blue, green, red: the colour of the old lines
    out = stone * (1 - v) + brown * v
    mean = lambda p: p.astype("f8").mean((0, 1))
    out = np.clip(np.rint(out + mean(old) - mean(out)), 0, 255)
    cv2.imwrite(str(FILE), out.astype("u1"), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print("floor marble: average colour", mean(old).round(2), "->", mean(out).round(2))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
