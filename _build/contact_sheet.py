"""Build a numbered contact sheet of the 28 artworks so titles/dimensions can be mapped."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

SRC = Path(__file__).resolve().parent.parent
# Reference assets (not artworks)
EXCLUDE = {
    "WhatsApp Image 2026-11-08 at 1.19.10 PM.jpeg",  # example page
    "WhatsApp Image 2026-11-08 at 1.19.42 PM.jpeg",  # logo
    "WhatsApp Image 2026-11-08 at 1.27.08 PM.jpeg",  # front page
}

arts = sorted(p for p in SRC.glob("*.jpeg") if p.name not in EXCLUDE)
COLS, CELL, LABEL = 7, 300, 40
rows = (len(arts) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * CELL, rows * (CELL + LABEL)), "white")
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
except OSError:
    font = ImageFont.load_default()

with open(SRC / "_build" / "artwork_index.csv", "w") as f:
    f.write("number,filename,width_px,height_px\n")
    for i, p in enumerate(arts, 1):
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        f.write(f'{i},"{p.name}",{im.width},{im.height}\n')
        im.thumbnail((CELL - 20, CELL - 20))
        r, c = divmod(i - 1, COLS)
        x0, y0 = c * CELL, r * (CELL + LABEL)
        sheet.paste(im, (x0 + (CELL - im.width) // 2, y0 + (CELL - im.height) // 2))
        draw.text((x0 + CELL // 2, y0 + CELL + 5), f"#{i}", fill="black", font=font, anchor="mt")

sheet.save(SRC / "_build" / "contact_sheet.jpg", quality=90)
print(len(arts), "artworks")
