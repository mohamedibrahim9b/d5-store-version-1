"""Makes one gold, back-lit Arabic sign as a transparent PNG.
Usage:  python make_sign.py "قسم المنظفات" Sign_Center.png
Needs:  pip install pillow numpy scipy   (Pillow with raqm, so Arabic letters join correctly)
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter

W, H, SS = 1600, 320, 2                 # 3.10 m x 0.62 m in the hall


def make(text, path, font_file="Cairo.ttf"):
    w, h = W * SS, H * SS
    size = int(h * .492)                 # same letter size on every sign
    while True:                          # shrink long names until they fit
        font = ImageFont.truetype(font_file, size, layout_engine=ImageFont.Layout.RAQM)
        try:
            axes = font.get_variation_axes()                 # bold, upright
            font.set_variation_by_axes([800 if a["maximum"] > 100 else 0 for a in axes])
        except (OSError, ValueError):
            pass
        x0, y0, x1, y1 = font.getbbox(text, direction="rtl", language="ar")
        if x1 - x0 < w * .925 and y1 - y0 < h * .74:
            break
        size = int(size * .96)
    img = Image.new("L", (w, h), 0)
    ImageDraw.Draw(img).text(((w - x1 - x0) / 2, (h - y1 - y0) / 2), text, font=font, fill=255, direction="rtl", language="ar")
    mask = np.asarray(img, np.float32) / 255
    # rounded bevel -> normals -> brushed gold lit from above
    depth = np.clip(distance_transform_edt(mask > .5) / (h * .022), 0, 1)
    height = gaussian_filter(np.sqrt(1 - (1 - depth) ** 2), SS * 1.1) * h * .020
    gy, gx = np.gradient(height)
    n = 1 / np.sqrt(gx * gx + gy * gy + 1)
    ny, nx = -gy * n, -gx * n            # ny < 0 faces up
    light = np.clip(.50 - .62 * ny + .16 * nx, 0, 1.25)
    v = np.linspace(0, 1, h)[:, None]
    light = light * (1.06 - .22 * v) + .28 * np.exp(-((v - .40) / .07) ** 2) * n
    dark, mid, top = (np.array(c, np.float32) / 255 for c in ((62, 32, 8), (164, 104, 38), (246, 206, 128)))
    t = np.clip(light, 0, 1.25)[..., None]
    gold = np.where(t < .55, dark + (mid - dark) * (t / .55), mid + (top - mid) * np.clip((t - .55) / .6, 0, 1))
    # warm light behind the letters
    halo = gaussian_filter(mask, h * .016) * 1.0 + gaussian_filter(mask, h * .045) * .80
    halo = np.clip(halo * 1.35, 0, 1) * .95
    edge = np.clip(np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.full(w, 1e9)) / (h * .08), 0, 1)
    halo *= edge
    glow = np.array((255, 238, 212), np.float32) / 255
    a = mask + halo * (1 - mask)
    rgb = (gold * mask[..., None] + glow * (halo * (1 - mask))[..., None]) / np.maximum(a, 1e-4)[..., None]
    rgb = np.where(a[..., None] > 1e-3, rgb, glow)
    out = Image.fromarray((np.clip(np.dstack([rgb, a]), 0, 1) * 255 + .5).astype(np.uint8), "RGBA")
    out.resize((W, H), Image.LANCZOS).save(path)


if __name__ == "__main__":
    make(sys.argv[1], sys.argv[2], os.path.join(os.path.dirname(os.path.abspath(__file__)), "Cairo.ttf"))
