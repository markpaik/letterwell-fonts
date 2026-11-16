"""Render PNG specimens of each built font for visual review."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "specimens")
os.makedirs(out, exist_ok=True)
LINES = [
    "abcdefghijklm nopqrstuvwxyz",
    "ABCDEFGHIJKLM NOPQRSTUVWXYZ",
    "0123456789 .,:;!?¿¡'\"‘’“”-–()[]/+−=×÷<>%#*$",
    "Il1 bdpq gq9 O0 ñ á é í ó ú ü ā ă ē ĕ ī ĭ ō ŏ ū ŭ",
    "The big red hen can run to the pond.",
    "Sam and Jill hid 11 quick, odd bugs.",
]
for f in sorted(os.listdir(os.path.join(ROOT, "fonts", "ttf"))):
    font = ImageFont.truetype(os.path.join(ROOT, "fonts", "ttf", f), 64)
    W, H = 2000, 110 * len(LINES) + 40
    im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im)
    for i, line in enumerate(LINES):
        y = 20 + i * 110
        d.line([(0, y + 64 * 0.94), (W, y + 64 * 0.94)], fill=225)
        d.text((20, y), line, font=font, fill=0)
    im.save(os.path.join(out, f.replace(".ttf", ".png")))
    print(os.path.join(out, f.replace(".ttf", ".png")))
