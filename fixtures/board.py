"""Joins the draft pictures into one labelled board: work/fixtures/stands-board.jpg"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "fixtures"
ROWS = [("قسم الكوتشيهات", ("إستاند جداري مقوس مضيء", "منصة وسطية متدرجة", "جندولا وسطية مودرن", "ستاند جداري كلاسيكي")),
        ("قسم مستحضرات التجميل", ("جندولا تجميل مضيئة", "جزيرة عطور وتجميل", "وحدة جدارية كلاسيكية", "منصة دائرية فاخرة")),
        ("قسم المنظفات", ("جندولا مزدوجة معززة", "إستاند نهاية ممر", "منصة دائرية متدرجة", "وحدة أرفف جدارية ضخمة"))]


def font(size, weight):
    f = ImageFont.truetype(str(ROOT / "common/signs/Cairo.ttf"), size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([weight if a["maximum"] > 100 else 0 for a in f.get_variation_axes()])
    return f


W, HEAD, CAP = 720, 84, 74
PH = W * 760 // 960
board = Image.new("RGB", (W * 4, 3 * (HEAD + PH + CAP)), (243, 237, 226))
d = ImageDraw.Draw(board)
n = 0
for r, (title, names) in enumerate(ROWS):
    y = r * (HEAD + PH + CAP)
    d.line((60, y + HEAD // 2, W * 4 - 60, y + HEAD // 2), fill=(184, 142, 74), width=3)
    f = font(40, 700)
    w = d.textlength(title, font=f, direction="rtl", language="ar")
    d.rectangle((W * 2 - w / 2 - 40, y + 6, W * 2 + w / 2 + 40, y + HEAD - 6), fill=(243, 237, 226))
    d.text((W * 2, y + HEAD // 2), title, font=f, fill=(120, 80, 28), anchor="mm", direction="rtl", language="ar")
    for c, name in enumerate(names):
        n += 1
        board.paste(Image.open(OUT / ("draft_%02d.jpg" % n)).resize((W - 8, PH), Image.LANCZOS), (c * W + 4, y + HEAD))
        d.text((c * W + W // 2, y + HEAD + PH + CAP // 2 - 4), "%d. %s" % (n, name), font=font(34, 600), fill=(50, 40, 28), anchor="mm",
               direction="rtl", language="ar")
board.save(OUT / "stands-board.jpg", quality=90)
