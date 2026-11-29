"""QA: full source photo with the crop quad(s) drawn and a 5% grid."""
import sys
from PIL import Image, ImageOps, ImageDraw, ImageFont
from config import ART, BUILD, src
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
def overview(no, out):
    a = next(x for x in ART if x["no"] == no)
    im = ImageOps.exif_transpose(Image.open(src(a["src"]))).convert("RGB")
    im.thumbnail((900, 900))
    W, H = im.size
    d = ImageDraw.Draw(im)
    for k in range(0, 101, 5):
        c = (255, 255, 0) if k % 10 == 0 else (0, 180, 255)
        d.line([(k * W / 100, 0), (k * W / 100, H)], fill=c, width=1)
        d.line([(0, k * H / 100), (W, k * H / 100)], fill=c, width=1)
        if k % 10 == 0:
            d.text((k * W / 100 + 2, 2), str(k), fill=c, font=font)
            d.text((2, k * H / 100 + 2), str(k), fill=c, font=font)
    for q in a.get("panels", [a.get("quad")]):
        pts = [(x * W / 100, y * H / 100) for x, y in q]
        d.line(pts + [pts[0]], fill=(255, 0, 255), width=2)
    im.save(out, quality=85)
if __name__ == "__main__":
    for arg in sys.argv[2:]:
        overview(int(arg), f"{sys.argv[1]}/ov_{int(arg):02d}.jpg")
