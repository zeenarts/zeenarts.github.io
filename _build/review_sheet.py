"""Contact sheet of processed artworks (panels joined) for visual QA."""
from PIL import Image, ImageDraw, ImageFont
from config import ART, PROC, BUILD

CELL, LABEL, COLS = 340, 34, 7
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
rows = (len(ART) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * CELL, rows * (CELL + LABEL)), (60, 60, 60))
d = ImageDraw.Draw(sheet)
for i, a in enumerate(ART):
    parts = sorted(PROC.glob(f"art_{a['no']:02d}*.jpg"))
    ims = [Image.open(p) for p in parts]
    gap = 40 if len(ims) > 1 else 0
    W = sum(im.width for im in ims) + gap * (len(ims) - 1)
    H = max(im.height for im in ims)
    joined = Image.new("RGB", (W, H), (60, 60, 60))
    x = 0
    for im in ims:
        joined.paste(im, (x, 0))
        x += im.width + gap
    joined.thumbnail((CELL - 16, CELL - 16))
    r, c = divmod(i, COLS)
    x0, y0 = c * CELL, r * (CELL + LABEL)
    sheet.paste(joined, (x0 + (CELL - joined.width) // 2, y0 + (CELL - joined.height) // 2))
    d.text((x0 + CELL // 2, y0 + CELL + 4), f"{a['no']:02d} {a['title']}", fill="white", font=font, anchor="mt")
sheet.save(BUILD / "review_processed.jpg", quality=88)
print("ok")
