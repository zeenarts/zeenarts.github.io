"""Render downscaled copies of source photos with a percentage grid, to pick crop corners."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

SRC = Path(__file__).resolve().parent.parent
OUT = SRC / "_build" / "grid"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)

files = sorted(p for p in SRC.glob("WhatsApp Image 2026-11-08 at 12.*.jpeg"))
for i, p in enumerate(files, 1):
    if len(sys.argv) > 1 and str(i) not in sys.argv[1:]:
        continue
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    im.thumbnail((900, 900))
    d = ImageDraw.Draw(im)
    for k in range(0, 101, 5):
        x = round(im.width * k / 100)
        y = round(im.height * k / 100)
        col = (255, 0, 0) if k % 10 == 0 else (0, 255, 255)
        d.line([(x, 0), (x, im.height)], fill=col, width=1)
        d.line([(0, y), (im.width, y)], fill=col, width=1)
        if k % 10 == 0:
            d.text((x + 2, 2), str(k), fill=(255, 255, 0), font=font)
            d.text((2, y + 2), str(k), fill=(255, 255, 0), font=font)
    im.save(OUT / f"s{i:02d}.jpg", quality=85)
print("done")
