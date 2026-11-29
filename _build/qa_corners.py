"""QA: zoom into the 4 corners of a crop quad on the source photo, with % grid and the quad drawn."""
import sys
from PIL import Image, ImageOps, ImageDraw, ImageFont
from config import ART, BUILD, src

OUT = BUILD / "qa"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)


def corners(no, panel=None, win=12.0):
    a = next(x for x in ART if x["no"] == no)
    q = a["panels"][panel] if panel is not None else a["quad"]
    im = ImageOps.exif_transpose(Image.open(src(a["src"]))).convert("RGB")
    W, H = im.size
    d = ImageDraw.Draw(im)
    pts = [(x * W / 100, y * H / 100) for x, y in q]
    d.line(pts + [pts[0]], fill=(255, 0, 255), width=max(2, W // 900))
    tiles = []
    for (x, y) in q:
        x0, y0 = max(0, x - win / 2), max(0, y - win / 2 * W / H)
        x1, y1 = min(100, x0 + win), min(100, y0 + win * W / H)
        c = im.crop((int(x0 * W / 100), int(y0 * H / 100), int(x1 * W / 100), int(y1 * H / 100))).resize((420, 420))
        cd = ImageDraw.Draw(c)
        step = 0.5
        k = round(x0 / step) * step
        while k <= x1:
            px = (k - x0) / (x1 - x0) * 420
            col = (255, 255, 0) if abs(k - round(k)) < 1e-6 else (0, 200, 255)
            cd.line([(px, 0), (px, 420)], fill=col, width=1)
            if abs(k - round(k)) < 1e-6:
                cd.text((px + 2, 2), f"{k:.0f}", fill=(255, 255, 0), font=font)
            k += step
        k = round(y0 / step) * step
        while k <= y1:
            py = (k - y0) / (y1 - y0) * 420
            col = (255, 255, 0) if abs(k - round(k)) < 1e-6 else (0, 200, 255)
            cd.line([(0, py), (420, py)], fill=col, width=1)
            if abs(k - round(k)) < 1e-6:
                cd.text((2, py + 2), f"{k:.0f}", fill=(255, 255, 0), font=font)
            k += step
        tiles.append(c)
    sheet = Image.new("RGB", (850, 850), (30, 30, 30))
    for i, t in enumerate(tiles):  # TL TR / BL BR layout
        pos = [(0, 0), (430, 0), (430, 430), (0, 430)][i]
        sheet.paste(t, pos)
    name = f"corners_{no:02d}" + (f"_p{panel + 1}" if panel is not None else "") + ".jpg"
    sheet.save(OUT / name, quality=88)
    return name


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        if "p" in arg:
            n, p = arg.split("p")
            print(corners(int(n), int(p) - 1))
        else:
            print(corners(int(arg)))
