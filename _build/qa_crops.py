"""QA: each processed artwork on magenta, with 4x-zoomed edge strips, so stray borders are obvious."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from config import ART, PROC, BUILD

OUT = BUILD / "qa"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
MAG = (255, 0, 255)


def tile(p, label):
    im = Image.open(p).convert("RGB")
    im.thumbnail((420, 420))
    W, H = 460 + 2 * 110, 460 + 2 * 110
    t = Image.new("RGB", (W, H + 30), MAG)
    ox, oy = (W - im.width) // 2, (H - im.height) // 2
    t.paste(im, (ox, oy))
    full = Image.open(p).convert("RGB")
    s = 0.06
    # zoomed edge strips (outer 6% of the canvas)
    top = full.crop((0, 0, full.width, int(full.height * s))).resize((im.width, 90))
    bot = full.crop((0, int(full.height * (1 - s)), full.width, full.height)).resize((im.width, 90))
    lef = full.crop((0, 0, int(full.width * s), full.height)).resize((90, im.height))
    rig = full.crop((int(full.width * (1 - s)), 0, full.width, full.height)).resize((90, im.height))
    t.paste(top, (ox, oy - 100))
    t.paste(bot, (ox, oy + im.height + 10))
    t.paste(lef, (ox - 100, oy))
    t.paste(rig, (ox + im.width + 10, oy))
    ImageDraw.Draw(t).text((10, H + 2), label, fill="white", font=font)
    return t


nos = [int(x) for x in sys.argv[1:]] or [a["no"] for a in ART]
tiles = []
for a in ART:
    if a["no"] not in nos:
        continue
    for p in sorted(PROC.glob(f"art_{a['no']:02d}*.jpg")):
        tiles.append(tile(p, p.stem))
per = 4
for s in range(0, len(tiles), per):
    group = tiles[s:s + per]
    w, h = group[0].size
    sheet = Image.new("RGB", (w * 2, h * 2), (40, 40, 40))
    for i, t in enumerate(group):
        sheet.paste(t, ((i % 2) * w, (i // 2) * h))
    sheet.save(OUT / f"crops_{s // per + 1:02d}.jpg", quality=85)
print(len(tiles), "tiles")
