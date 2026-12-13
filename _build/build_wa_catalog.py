"""Prepare a WhatsApp Business catalog kit in  <ROOT>/WhatsApp Catalog/ .

One folder per artwork with square photos (1080x1080 on cream) and a catalog text file with the
item name, description (<= 500 chars) and website link. Prices are left blank ("price on request").
Usage:  .venv/bin/python build_wa_catalog.py
"""
import re
import shutil

from PIL import Image

from config import ART, ROOT, MOCK, MEDIUM, STYLE
from build_site import main_image, page_url, size_txt, slug

OUT = ROOT / "WhatsApp Catalog"
CREAM = (251, 242, 228)
SITE_URL = "https://zeenarts.github.io/"
MAX_DESC = 500


def square(src, dst, pad=60):
    im = Image.open(src).convert("RGB")
    im.thumbnail((1080 - 2 * pad, 1080 - 2 * pad), Image.LANCZOS)
    bg = Image.new("RGB", (1080, 1080), CREAM)
    bg.paste(im, ((1080 - im.width) // 2, (1080 - im.height) // 2))
    bg.save(dst, "JPEG", quality=90, optimize=True)


def description(a):
    head = f"{a['tagline']}\n{size_txt(a)} | {MEDIUM} | {STYLE}\nPrice on request. Message us to order.\n"
    link = f"\n{SITE_URL}{page_url(a)}"
    room = MAX_DESC - len(head) - len(link) - 1
    sentences = re.split(r"(?<=[.!?])\s+", a["story"])
    story = ""
    for s in sentences:
        if len((story + " " + s).strip()) > room:
            break
        story = (story + " " + s).strip()
    if not story:
        story = sentences[0][: room - 1].rsplit(" ", 1)[0] + "…"
    return head + story + link


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    lines = ["ZEEN ARTS - WHATSAPP CATALOG (copy the name and description into each item)",
             "Leave Price empty for 'price on request'. Set the item code to the No. shown.", ""]
    for a in ART:
        k = f"{a['no']:02d}"
        d = OUT / f"{k} {re.sub(r'[^A-Za-z0-9 &]', '', a['title'])}"
        d.mkdir()
        square(main_image(a), d / "1 - painting.jpg")
        square(MOCK / f"mock_{k}.jpg", d / "2 - on a wall.jpg", pad=40)
        desc = description(a)
        assert len(desc) <= MAX_DESC, (k, len(desc))
        name = a["title"]
        (d / "details.txt").write_text(f"Name: {name}\nItem code: {k}\nPrice: (leave empty)\n\n{desc}\n", encoding="utf-8")
        lines += [f"=== No. {k} ===", f"Name: {name}", f"Item code: {k}", "Price: (leave empty)",
                  "Description:", desc, ""]
    (OUT / "ALL ITEMS.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(ART)} items to {OUT}")


if __name__ == "__main__":
    main()
