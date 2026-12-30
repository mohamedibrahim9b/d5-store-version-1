"""Turns an Arabic name into outlines (JSON, metres) that a hall's build.py extrudes into solid 3D letters.
Usage:  python make_letters.py "قسم المنظفات" halls/gallery/signs/Sign_Dept_02.json [letter size, default 0.50] [widest, default 3.3]
Needs:  pip install uharfbuzz fonttools shapely
Output: {"text", "size": [w, h], "shapes": [{"outer": [[x, y]...], "holes": [...]}]}, centred on 0, 0; x grows to the reader's right.
"""
import io
import json
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from shapely.geometry import Polygon
from shapely.ops import unary_union

STEPS = 5                                   # straight pieces per curve


def rings(glyphs, name):
    pen, out, cur = DecomposingRecordingPen(glyphs), [], []
    glyphs[name].draw(pen)
    for op, a in pen.value:
        if op == "moveTo":
            cur = [a[0]]
        elif op == "lineTo":
            cur.append(a[0])
        elif op == "qCurveTo":
            pts, p0 = list(a), cur[-1]
            for i, c in enumerate(pts[:-1]):
                e = pts[-1] if i == len(pts) - 2 else ((c[0] + pts[i + 1][0]) / 2, (c[1] + pts[i + 1][1]) / 2)
                for k in range(1, STEPS + 1):
                    t = k / STEPS
                    cur.append(tuple((1 - t) ** 2 * p0[j] + 2 * t * (1 - t) * c[j] + t * t * e[j] for j in (0, 1)))
                p0 = e
        elif op in ("closePath", "endPath") and len(cur) > 2:
            out.append(cur)
    return out


def solid(contours):
    """Non-zero fill: outer rings and holes run in opposite directions."""
    area = lambda r: sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1])) / 2
    outer = unary_union([Polygon(r).buffer(0) for r in contours if area(r) < 0])
    holes = [Polygon(r).buffer(0) for r in contours if area(r) > 0]
    return outer.difference(unary_union(holes)) if holes else outer


def make(text, path, size=.50, widest=3.3):
    font = instantiateVariableFont(TTFont(Path(__file__).with_name("Cairo.ttf")), {"wght": 750, "slnt": 0}
                                   if "slnt" in [a.axisTag for a in TTFont(Path(__file__).with_name("Cairo.ttf"))["fvar"].axes] else {"wght": 750})
    data = io.BytesIO()
    font.save(data)
    shaper = hb.Font(hb.Face(data.getvalue()))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(shaper, buf)
    glyphs, order, x, parts = font.getGlyphSet(), font.getGlyphOrder(), 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        r = [[(px + x + pos.x_offset, py + pos.y_offset) for px, py in ring] for ring in rings(glyphs, order[info.codepoint])]
        if r:
            parts.append(solid(r))
        x += pos.x_advance
    k = size / font["head"].unitsPerEm
    shape = unary_union([p.buffer(1.5) for p in parts])       # letters of one word melt together
    x0, y0, x1, y1 = shape.bounds
    k = min(k, widest / (x1 - x0))
    shape = shape.simplify(.0018 / k)
    out = lambda ring: [[round((px - (x0 + x1) / 2) * k, 4), round((py - (y0 + y1) / 2) * k, 4)] for px, py in list(ring.coords)[:-1]]
    shapes = [{"outer": out(g.exterior), "holes": [out(h) for h in g.interiors]} for g in getattr(shape, "geoms", [shape])]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps({"text": text, "size": [round((x1 - x0) * k, 3), round((y1 - y0) * k, 3)], "shapes": shapes},
                                     ensure_ascii=False) + "\n", encoding="utf-8")
    print(path, "%.2f x %.2f m," % ((x1 - x0) * k, (y1 - y0) * k), sum(len(s["outer"]) + sum(map(len, s["holes"])) for s in shapes), "points")


if __name__ == "__main__":
    make(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:]))
