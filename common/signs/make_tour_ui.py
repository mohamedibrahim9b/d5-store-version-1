"""Makes the pictures of the connected tour: the round stick and the door labels, from the halls' own marble, gold and font.
Usage:  python common/signs/make_tour_ui.py        writes common/unity/Tour/Textures
Needs:  the same packages as make_sign.py
"""
import io
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "unity" / "Tour" / "Textures"
HALL_ZIP = HERE.parents[1] / "builds" / "gallery" / "Gallery-Hall-Unity.zip"       # holds the marble picture
GOLD_DARK, GOLD_MID, GOLD_TOP = (np.array(c, np.float32) for c in ((88, 52, 16), (178, 122, 52), (250, 216, 146)))


def gold(t):
    t = np.clip(t, 0, 1)[..., None]
    return np.where(t < .5, GOLD_DARK + (GOLD_MID - GOLD_DARK) * t * 2, GOLD_MID + (GOLD_TOP - GOLD_MID) * (t * 2 - 1))


def cover(d):
    """Anti-aliased coverage of the inside of a shape, from a distance in pixels."""
    return np.clip(.5 - d, 0, 1)


def over(rgb, a, new, na):
    out = na + a * (1 - na)
    return (new * na[..., None] + rgb * (a * (1 - na))[..., None]) / np.maximum(out, 1e-4)[..., None], out


def rim(d, wide, y):
    """Round gold moulding: d = distance from its middle line, y = -1 (top) .. 1 (bottom)."""
    k = np.clip(d / (wide / 2), -1, 1)
    return gold(.62 - .30 * y * np.sqrt(1 - k * k) + .30 * k * -y)


def marble_picture():
    with zipfile.ZipFile(HALL_ZIP) as z:
        name = next(n for n in z.namelist() if n.endswith("/T_Marble_Light_Albedo.png"))
        return Image.open(io.BytesIO(z.read(name))).convert("RGB")


def save(rgb, a, name, size=None):
    im = Image.fromarray((np.clip(np.dstack([rgb / 255, a]), 0, 1) * 255 + .5).astype(np.uint8), "RGBA")
    if size:
        im = im.resize(size, Image.LANCZOS)
    im.save(OUT / name)


def disc(name, n, face, wide, inner, out):
    """face = opacity of the marble, wide = width of the gold ring, inner = a second thin ring (or None)."""
    s = n * 2
    y, x = (np.mgrid[:s, :s] + .5 - s / 2)
    r, top = np.hypot(x, y), y / (s / 2)
    R = s * .44
    marble = np.asarray(marble_picture().resize((s, s), Image.LANCZOS), np.float32)
    shade = 1.05 - .10 * top - .10 * np.clip(r / R, 0, 1) ** 4
    rgb = np.full((s, s, 3), (60, 38, 20), np.float32)
    a = gaussian_filter(cover(np.hypot(x, y - s * .012) - R), s * .016) * .45            # soft shadow
    a = a * (1 - cover(r - R + wide * s / 2)) if face < 1 else a
    rgb, a = over(rgb, a, marble * shade[..., None], cover(r - R + 2) * face)
    rgb, a = over(rgb, a, rim(r - R + wide * s / 2, wide * s, top), cover(np.abs(r - R + wide * s / 2) - wide * s / 2))
    if inner:
        d = r - R * inner
        rgb, a = over(rgb, a, rim(d, s * .010, top), cover(np.abs(d) - s * .005))
    save(rgb, a, name, (out, out))


def label(text, name, w=400, h=160):
    """Plain light letters; the hologram draws the glass behind them."""
    W, H = w * 2, h * 2
    font = ImageFont.truetype(str(HERE / "Cairo.ttf"), int(H * .98), layout_engine=ImageFont.Layout.RAQM)
    font.set_variation_by_axes([600 if q["maximum"] > 100 else 0 for q in font.get_variation_axes()])
    box = font.getbbox(text, direction="rtl", language="ar")
    assert box[2] - box[0] < W * .96 and box[3] - box[1] < H * .96, text
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).text(((W - box[0] - box[2]) / 2, (H - box[1] - box[3]) / 2), text, font=font, fill=255, direction="rtl", language="ar")
    save(np.full((H, W, 3), (255, 240, 214), np.float32), np.asarray(im, np.float32) / 255, name, (w, h))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    disc("UI_Stick_Base.png", 512, .55, .050, .52, 512)
    disc("UI_Stick_Knob.png", 256, 1, .085, None, 256)
    label("ادخل", "Label_Enter.png")
    label("رجوع", "Label_Back.png")
