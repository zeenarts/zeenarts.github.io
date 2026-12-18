"""Draw the vector Zeen Arts logo (traced by vectorize_logo.py) on a reportlab canvas.

    from logo_vec import draw_logo, aspect
    h = draw_logo(c, cx, top, width)      # centred at cx, top edge at `top`; returns the drawn height

Run directly to render assets/logo_hd.png (4000 px wide, transparent).
"""
import json
from functools import lru_cache

from reportlab.lib.colors import Color

from config import BUILD

ASSETS = BUILD / "assets"


@lru_cache(None)
def _data():
    return json.loads((ASSETS / "logo_vec.json").read_text())


def aspect():
    x0, y0, x1, y1 = _data()["box"]
    return (y1 - y0) / (x1 - x0)


def draw_logo(c, cx, top, width):
    d = _data()
    x0, y0, x1, y1 = d["box"]
    k = width / (x1 - x0)
    h = (y1 - y0) * k
    c.saveState()
    # logo units: y grows downwards from the box top
    c.translate(cx - width / 2, top)
    c.scale(k, -k)
    c.translate(-x0, -y0)
    for s in d["shapes"]:
        col = s["color"]
        c.setFillColor(Color(col[0] / 255, col[1] / 255, col[2] / 255))
        if "rect" in s:
            a, b, cc, dd = s["rect"]
            c.rect(a, b, cc - a, dd - b, fill=1, stroke=0)
            continue
        c.saveState()
        if s.get("clip"):
            a, b, cc, dd = s["clip"]
            cp = c.beginPath()
            cp.rect(a, b, cc - a, dd - b)
            c.clipPath(cp, stroke=0, fill=0)
        p = c.beginPath()
        for poly in s["polys"]:
            for cm in poly:
                if cm[0] == "M":
                    p.moveTo(*cm[1:])
                elif cm[0] == "L":
                    p.lineTo(*cm[1:])
                elif cm[0] == "C":
                    p.curveTo(*cm[1:])
                else:
                    p.close()
        c.drawPath(p, fill=1, stroke=0, fillMode=0)  # even-odd keeps letter counters open
        c.restoreState()
    c.restoreState()
    return h


def render_png(path=ASSETS / "logo_hd.png", px=4000):
    import io

    import fitz
    from reportlab.pdfgen import canvas

    w = 500.0
    h = w * aspect()
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(w, h))
    draw_logo(c, w / 2, h, w)
    c.showPage()
    c.save()
    doc = fitz.open("pdf", buf.getvalue())
    doc[0].get_pixmap(matrix=fitz.Matrix(px / w, px / w), alpha=True).save(str(path))
    return path


def export(folder):
    """Logo kit for printers / designers: SVG, PDF (vector) and HD PNGs."""
    import shutil
    from reportlab.pdfgen import canvas
    folder.mkdir(exist_ok=True)
    shutil.copy(ASSETS / "logo.svg", folder / "Zeen Arts logo.svg")
    w = 500.0
    c = canvas.Canvas(str(folder / "Zeen Arts logo.pdf"), pagesize=(w, w * aspect()))
    draw_logo(c, w / 2, w * aspect(), w)
    c.showPage(); c.save()
    render_png(folder / "Zeen Arts logo - 4000px.png", 4000)
    render_png(folder / "Zeen Arts logo - 1000px.png", 1000)


if __name__ == "__main__":
    print(render_png())
    from config import ROOT
    export(ROOT / "Logo")
