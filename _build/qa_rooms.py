"""QA: room photos with a 5% grid, 4 per sheet, for measuring wall placements."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
from config import BUILD
f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
def gridded(n, box=(780, 560), step=5):
    im = ImageOps.exif_transpose(Image.open(BUILD / f"rooms/{n}.jpg")).convert("RGB")
    size = im.size
    im.thumbnail(box); W, H = im.size; d = ImageDraw.Draw(im)
    for k in range(0, 101, step):
        c = (255, 255, 0) if k % 10 == 0 else (0, 200, 255)
        d.line([(k * W / 100, 0), (k * W / 100, H)], fill=c, width=1)
        d.line([(0, k * H / 100), (W, k * H / 100)], fill=c, width=1)
        if k % 10 == 0:
            d.text((k * W / 100 + 2, 2), str(k), fill=c, font=f); d.text((2, k * H / 100 + 2), str(k), fill=c, font=f)
    d.rectangle((W - 100, H - 36, W, H), fill=(0, 0, 0)); d.text((W - 96, H - 34), n, fill=(255, 80, 255), font=F)
    return im, size
if __name__ == "__main__":
    out, names = sys.argv[1], sys.argv[2:]
    tiles = []
    for n in names:
        t, size = gridded(n); print(n, size); tiles.append(t)
    for s in range(0, len(tiles), 4):
        sh = Image.new("RGB", (1580, 1140), (20, 20, 20))
        for i, t in enumerate(tiles[s:s + 4]):
            sh.paste(t, ((i % 2) * 790, (i // 2) * 570))
        sh.save(f"{out}/grid_{s // 4 + 1}.jpg", quality=82)
