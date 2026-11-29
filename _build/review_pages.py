"""Tile rendered page previews into sheets for QA."""
import sys
from pathlib import Path
from PIL import Image

prev = Path(__file__).parent / "preview"
pages = sorted(prev.glob("p*.png"))
per = 8
for s in range(0, len(pages), per):
    ims = [Image.open(p) for p in pages[s:s + per]]
    w, h = 455, 643
    sheet = Image.new("RGB", (4 * w + 30, 2 * h + 20), (60, 60, 60))
    for i, im in enumerate(ims):
        im = im.resize((w, h))
        r, c = divmod(i, 4)
        sheet.paste(im, (c * (w + 10), r * (h + 10)))
    sheet.save(prev / f"sheet_{s // per + 1}.jpg", quality=85)
print("ok")
