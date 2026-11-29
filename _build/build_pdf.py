"""Assemble the Zeen Arts catalogue PDF (A4 portrait)."""
import math
import random
import urllib.parse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import Color
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

from config import (ART, BRAND, BUILD, CONTACTS, FONTS, LOGO, MEDIUM, MOCK, PROC, ROOT, STYLE, YEAR)

PW, PH = A4
OUT = ROOT / "Zeen Arts - The Art Collection 2026.pdf"
ASSETS = BUILD / "assets"
ASSETS.mkdir(exist_ok=True)

# ----------------------------------------------------------------------------- fonts
for name, file in [("Script", "Allura-Regular.ttf"), ("Vibes", "GreatVibes-Regular.ttf"),
                   ("Mont", "Montserrat-400.ttf"), ("Mont-Med", "Montserrat-500.ttf"),
                   ("Mont-Semi", "Montserrat-600.ttf"), ("Mont-Bold", "Montserrat-700.ttf"),
                   ("Mont-It", "Montserrat-400i.ttf")]:
    pdfmetrics.registerFont(TTFont(name, str(FONTS / file)))


def C(rgb, a=1.0):
    return Color(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, alpha=a)


GREEN = C(BRAND["green"])
GREEN_D = C(BRAND["green_dark"])
ORANGE = C(BRAND["orange"])
INK = C(BRAND["ink"])
SAGE = C((138, 146, 104))
MUTED = C((120, 112, 98))


# ----------------------------------------------------------------------------- raster assets
def paper_texture():
    p = ASSETS / "paper.jpg"
    if p.exists():
        return str(p)
    rng = np.random.default_rng(7)
    w, h = 1240, 1754
    base = np.array(BRAND["cream"], float)
    lo = rng.normal(0, 1, (18, 13)).astype(np.float32)
    lo = np.array(Image.fromarray(lo).resize((w, h), Image.BICUBIC))
    yy, xx = np.mgrid[0:h, 0:w]
    vign = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2)
    arr = base[None, None, :] + lo[..., None] * 2.5 - vign[..., None] * 18
    arr += rng.normal(0, 2.2, (h, w, 1))
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    # faint fibres
    fib = Image.new("L", (w, h), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(fib)
    r = random.Random(3)
    for _ in range(900):
        x, y = r.uniform(0, w), r.uniform(0, h)
        a = r.uniform(0, math.pi)
        ln = r.uniform(6, 22)
        d.line([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)], fill=r.randint(10, 26), width=1)
    fib = fib.filter(ImageFilter.GaussianBlur(0.6))
    dark = Image.new("RGB", (w, h), (190, 170, 140))
    img = Image.composite(dark, img, fib)
    img.save(p, quality=90)
    return str(p)


def logo_png():
    p = ASSETS / "logo.png"
    if p.exists():
        return str(p)
    im = Image.open(LOGO).convert("RGB")
    im = im.resize((im.width * 3, im.height * 3), Image.LANCZOS)
    arr = np.array(im).astype(float)
    bg = np.array([254, 250, 241], float)
    dist = np.abs(arr - bg).max(axis=2)
    alpha = np.clip((dist - 10) * 255 / 45, 0, 255)
    out = np.dstack([arr, alpha]).astype(np.uint8)
    img = Image.fromarray(out, "RGBA")
    img = img.crop(img.getbbox())
    img.save(p)
    return str(p)


_shadow_cache = {}


def shadow_png(ar):
    """Soft drop-shadow sprite for a w/h aspect ratio."""
    key = round(ar, 3)
    if key in _shadow_cache:
        return _shadow_cache[key]
    base = 500
    w, h = (base, round(base / ar)) if ar >= 1 else (round(base * ar), base)
    pad = 60
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    m.paste(150, (pad, pad, pad + w, pad + h))
    m = m.filter(ImageFilter.GaussianBlur(22))
    img = Image.new("RGBA", m.size, (40, 28, 14, 0))
    img.putalpha(m)
    p = ASSETS / f"shadow_{key}.png"
    img.save(p)
    _shadow_cache[key] = (str(p), pad / w)
    return _shadow_cache[key]


# ----------------------------------------------------------------------------- vector decor
def leaf(c, x, y, ang, L, W, fill, vein=None):
    c.saveState()
    c.translate(x, y)
    c.rotate(ang)
    p = c.beginPath()
    p.moveTo(0, 0)
    p.curveTo(L * 0.25, W * 0.62, L * 0.7, W * 0.52, L, 0)
    p.curveTo(L * 0.7, -W * 0.52, L * 0.25, -W * 0.62, 0, 0)
    c.setFillColor(fill)
    c.drawPath(p, stroke=0, fill=1)
    if vein:
        c.setStrokeColor(vein)
        c.setLineWidth(max(0.3, W * 0.05))
        c.line(0, 0, L * 0.9, 0)
    c.restoreState()


def branch(c, x, y, ang, L, n=7, leafL=28, leafW=11, color=GREEN, alt=None, seed=1):
    """Stem with alternating leaves, like the cover illustration."""
    r = random.Random(seed)
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(1.1)
    p = c.beginPath()
    p.moveTo(x, y)
    bend = L * 0.08
    p.curveTo(x + ux * L * 0.33 - uy * bend, y + uy * L * 0.33 + ux * bend,
              x + ux * L * 0.66 - uy * bend, y + uy * L * 0.66 + ux * bend,
              x + ux * L, y + uy * L)
    c.drawPath(p, stroke=1, fill=0)
    for i in range(n):
        t = 0.15 + 0.8 * i / max(1, n - 1)
        bx = x + ux * L * t - uy * bend * 0.75 * math.sin(math.pi * t) * 1.3
        by = y + uy * L * t + ux * bend * 0.75 * math.sin(math.pi * t) * 1.3
        side = 1 if i % 2 else -1
        sc = 1.0 - 0.35 * t
        col = alt if (alt and r.random() < 0.4) else color
        leaf(c, bx, by, ang + side * r.uniform(38, 55), leafL * sc, leafW * sc, col,
             vein=Color(1, 1, 1, alpha=0.25))
    leaf(c, x + ux * L, y + uy * L, ang, leafL * 0.62, leafW * 0.62, color, vein=Color(1, 1, 1, alpha=0.25))
    c.restoreState()


def blob(c, pts, fill):
    """Smooth closed shape through points (Catmull-Rom -> Bezier)."""
    n = len(pts)
    p = c.beginPath()
    p.moveTo(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        p.curveTo(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    p.close()
    c.setFillColor(fill)
    c.drawPath(p, stroke=0, fill=1)


def brush(c, x, y, w, t=3.2, color=ORANGE, rise=4):
    """Tapered hand-drawn underline stroke."""
    p = c.beginPath()
    p.moveTo(x, y)
    p.curveTo(x + w * 0.3, y + t * 0.9 + rise * 0.4, x + w * 0.7, y + t * 0.8 + rise * 0.9, x + w, y + rise + t * 0.15)
    p.curveTo(x + w * 0.7, y + rise * 0.9 - t * 0.1, x + w * 0.3, y + rise * 0.3 - t * 0.2, x, y)
    p.close()
    c.setFillColor(color)
    c.drawPath(p, stroke=0, fill=1)


def sparks(c, x, y, color=ORANGE):
    c.saveState()
    c.setStrokeColor(color)
    c.setLineCap(1)
    c.setLineWidth(1.6)
    for ang, r0, r1 in ((60, 6, 14), (90, 7, 17), (120, 6, 14)):
        a = math.radians(ang)
        c.line(x + math.cos(a) * r0, y + math.sin(a) * r0, x + math.cos(a) * r1, y + math.sin(a) * r1)
    c.restoreState()


def heart(c, x, y, s, color=ORANGE):
    p = c.beginPath()
    p.moveTo(x, y - s * 0.55)
    p.curveTo(x - s * 1.1, y + s * 0.1, x - s * 0.45, y + s * 0.85, x, y + s * 0.3)
    p.curveTo(x + s * 0.45, y + s * 0.85, x + s * 1.1, y + s * 0.1, x, y - s * 0.55)
    c.setFillColor(color)
    c.drawPath(p, stroke=0, fill=1)


def tracked(c, text, x, y, font, size, spacing, color, anchor="center"):
    """Letter-spaced uppercase text."""
    c.setFont(font, size)
    c.setFillColor(color)
    widths = [pdfmetrics.stringWidth(ch, font, size) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    if anchor == "center":
        x -= total / 2
    elif anchor == "right":
        x -= total
    for ch, w in zip(text, widths):
        c.drawString(x, y, ch)
        x += w + spacing
    return total


GUTTER = 0  # pt; print-spiral shifts page content right to clear the binding holes


def background(c):
    c.drawImage(paper_texture(), 0, 0, PW, PH)
    if GUTTER:
        c.translate(GUTTER, 0)  # background stays full bleed, everything after shifts


SHARE = False          # True -> lightweight version for WhatsApp / email
MOCK_PREFIX = "mock_"  # "pmock_" with --photo (real-room photo mockups in mockups_photo/)
SHARE_PPI = 150


def img(path, w_pt):
    """Return the image to embed; in share mode, a copy downsampled to SHARE_PPI."""
    if not SHARE:
        return str(path)
    path = Path(path)
    target = max(200, int(w_pt / 72 * SHARE_PPI))
    out = ASSETS / "share" / f"{path.stem}_{target}.jpg"
    if not out.exists():
        out.parent.mkdir(exist_ok=True)
        im = Image.open(path).convert("RGB")
        if im.width > target:
            im = im.resize((target, round(im.height * target / im.width)), Image.LANCZOS)
        im.save(out, quality=82)
    return str(out)


def draw_art(c, path, x, y, w, h):
    sp, pad = shadow_png(w / h)
    padpt = pad * w  # sprite padding is relative to its own width
    c.drawImage(sp, x - padpt + 3, y - padpt - 4, w + 2 * padpt, h + 2 * padpt, mask="auto")
    c.drawImage(img(path, w), x, y, w, h)


# ----------------------------------------------------------------------------- pages
def fit_title(text, max_w, size=40, min_size=28):
    s = size
    while s > min_size and pdfmetrics.stringWidth(text, "Script", s) > max_w:
        s -= 1
    if pdfmetrics.stringWidth(text, "Script", s) <= max_w:
        return [text], s
    words = text.split()
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        wmax = max(pdfmetrics.stringWidth(a, "Script", size), pdfmetrics.stringWidth(b, "Script", size))
        if best is None or wmax < best[0]:
            best = (wmax, [a, b])
    s = size
    while s > min_size and best[0] * s / size > max_w:
        s -= 1
    return best[1], s


def story_para(text, width, max_h, size=9.8):
    while True:
        st = ParagraphStyle("story", fontName="Mont", fontSize=size, leading=size * 1.55, textColor=INK,
                            alignment=TA_LEFT)
        para = Paragraph(text, st)
        _, h = para.wrap(width, 10000)
        if h <= max_h or size <= 8.2:
            return para, h
        size -= 0.2


def details_block(c, a, x, y_top, width, title_size=40):
    """No., title, underline, size & medium. Returns y below the block."""
    tracked(c, f"NO. {a['no']:02d}", x, y_top - 9, "Mont-Semi", 8, 2.2, ORANGE, anchor="left")
    lines, ts = fit_title(a["title"], width, title_size)
    y = y_top - 14
    for ln in lines:
        y -= ts * 0.98
        c.setFont("Script", ts)
        c.setFillColor(GREEN)
        c.drawString(x - 2, y, ln)
    tw = max(pdfmetrics.stringWidth(ln, "Script", ts) for ln in lines)
    brush(c, x + 2, y - 13, min(width * 0.8, max(110, tw * 0.75)), t=2.6, rise=4)
    y -= 38
    w_in, h_in = a["size"]
    n = len(a["panels"]) if "panels" in a else a.get("n_panels", 1)
    size_txt = f"{w_in} × {h_in} in" + (f" each  ·  set of {n}" if n > 1 else "")
    c.setFont("Mont-Semi", 12)
    c.setFillColor(INK)
    c.drawString(x, y, size_txt)
    c.setFont("Mont", 10)
    c.setFillColor(MUTED)
    c.drawString(x, y - 15, MEDIUM)
    c.drawString(x, y - 29, f"{STYLE}  ·  {YEAR}")
    return y - 29


def price_badge(c, a, x, y_top, width):
    """Cream scalloped price badge with leaves and hearts (replaces the tagline + CTA text)."""
    cx = x + width / 2
    bw, bh = min(width - 8, 150), 112
    cy = y_top - bh / 2 - 22
    n, rx, ry = 28, bw / 2, bh / 2
    pts = []
    for i in range(n * 2):
        ang = math.pi * 2 * i / (n * 2)
        k = 1.0 if i % 2 == 0 else 0.955
        pts.append((cx + math.cos(ang) * rx * k, cy + math.sin(ang) * ry * k))
    blob(c, [(px + 2.5, py - 3) for px, py in pts], Color(0, 0, 0, alpha=0.08))
    blob(c, pts, Color(0.992, 0.969, 0.92))
    c.saveState()
    c.setStrokeColor(ORANGE)
    c.setLineWidth(1.1)
    c.ellipse(cx - rx + 6, cy - ry + 6, cx + rx - 6, cy + ry - 6, stroke=1, fill=0)
    c.restoreState()
    tracked(c, "PRICE", cx, cy + 27, "Mont-Bold", 11, 2.6, ORANGE)
    c.setStrokeColor(ORANGE)
    c.setLineWidth(0.8)
    c.line(cx - 52, cy + 30, cx - 36, cy + 30)
    c.line(cx + 36, cy + 30, cx + 52, cy + 30)
    amt = a["price"]
    size = 30
    rsz = 36
    while pdfmetrics.stringWidth(amt, "Mont-Bold", size) + pdfmetrics.stringWidth("\u20b9", "Script", rsz) + 3 > bw - 40:
        size -= 1
        rsz -= 1
    rw = pdfmetrics.stringWidth("\u20b9", "Script", rsz)
    tw = rw + 3 + pdfmetrics.stringWidth(amt, "Mont-Bold", size)
    x0 = cx - tw / 2
    c.saveState()
    c.setFillColor(GREEN_D)
    c.setStrokeColor(GREEN_D)
    c.setLineWidth(1.3)
    t = c.beginText(x0, cy - 6)
    t.setFont("Script", rsz)
    t.setTextRenderMode(2)
    t.textOut("\u20b9")
    c.drawText(t)
    c.restoreState()
    c.setFont("Mont-Bold", size)
    c.setFillColor(GREEN_D)
    c.drawString(x0 + rw + 3, cy - 6, amt)
    brush(c, cx - 38, cy - 16, 76, t=2, rise=1.5)
    heart(c, cx, cy - 33, 7)
    branch(c, cx + bw / 2 - 28, cy + bh / 2 - 6, 60, 46, n=4, leafL=15, leafW=6, color=GREEN, alt=SAGE, seed=a["no"])
    heart(c, cx + bw / 2 - 4, cy + bh / 2 + 18, 6)
    heart(c, cx + bw / 2 + 10, cy + bh / 2 + 4, 4.5)
    branch(c, cx + bw / 2 - 18, cy - bh / 2 + 6, -70, 40, n=3, leafL=13, leafW=5, color=SAGE, alt=GREEN, seed=a["no"] + 7)
def cta_block(c, a, x, y_top, width):
    """Tagline + 'make it yours' call to action, bottom-right of each page."""
    # tagline in script, wrapped to two lines if needed
    tag = a["tagline"]
    size = 25
    words = tag.split()
    lines = [tag]
    if pdfmetrics.stringWidth(tag, "Vibes", size) > width:
        best = None
        for k in range(1, len(words)):
            l1, l2 = " ".join(words[:k]), " ".join(words[k:])
            wmax = max(pdfmetrics.stringWidth(l1, "Vibes", size), pdfmetrics.stringWidth(l2, "Vibes", size))
            if best is None or wmax < best[0]:
                best = (wmax, [l1, l2])
        lines = best[1]
        while size > 18 and best[0] * size / 25 > width:
            size -= 1
    sparks(c, x + width - 4, y_top + 2)
    y = y_top - size
    c.setFillColor(GREEN_D)
    c.setFont("Vibes", size)
    for ln in lines:
        c.drawString(x, y, ln)
        y -= size * 1.15
    brush(c, x + 18, y + size * 0.55, width * 0.55, t=2.2, rise=-3)
    y -= 26
    tracked(c, "LOVE THIS PIECE?", x, y, "Mont-Bold", 8.2, 1.6, ORANGE, anchor="left")
    st = ParagraphStyle("cta", fontName="Mont", fontSize=8.6, leading=12.4, textColor=INK)
    price_txt = ("Simply message us with the" if a.get("price")
                 else "Pricing is shared on request, simply message us with the")
    para = Paragraph(
        f"Reach out to make it yours. {price_txt} "
        f"name or number <font name='Mont-Semi'>No. {a['no']:02d}</font>.", st)
    _, h = para.wrap(width - 6, 400)
    para.drawOn(c, x, y - 6 - h)
    y = y - 6 - h - 16
    msg = f"Hi Zeen Arts! I'm interested in No. {a['no']:02d} \"{a['title']}\"." + (" I'd like to buy it." if a.get("price") else " Could you share the price?")
    wa = "https://wa.me/919686445120?text=" + urllib.parse.quote(msg)
    c.setFont("Mont-Semi", 8.6)
    c.setFillColor(GREEN_D)
    t1 = "WhatsApp  +91 96864 45120"
    c.drawString(x, y, t1)
    c.linkURL(wa, (x, y - 3, x + pdfmetrics.stringWidth(t1, "Mont-Semi", 8.6), y + 9), relative=0)
    y -= 13
    t2 = "Instagram  @zeen_arts_"
    c.drawString(x, y, t2)
    c.linkURL("https://www.instagram.com/zeen_arts_", (x, y - 3, x + pdfmetrics.stringWidth(t2, "Mont-Semi", 8.6), y + 9),
              relative=0)


def corner_decor(c, seed):
    """Orange blob + leaves in the bottom-right corner (as on the reference page)."""
    blob(c, [(PW + 10, 150), (PW - 40, 140), (PW - 78, 96), (PW - 100, 40), (PW - 120, -10), (PW + 10, -10)], ORANGE)
    branch(c, PW - 70, -6, 72, 120, n=6, leafL=34, leafW=13, color=GREEN, alt=SAGE, seed=seed)
    branch(c, PW - 40, -10, 98, 80, n=4, leafL=26, leafW=10, color=SAGE, seed=seed + 5)


def footer(c, page_no):
    tracked(c, "ZEEN ARTS  ·  THE ART COLLECTION", 40, 22, "Mont-Med", 6.6, 1.5, MUTED, anchor="left")
    c.setFont("Mont-Med", 7)
    c.setFillColor(MUTED)
    c.drawRightString(PW - 140, 22, f"{page_no:02d}")


def draw_mockup(c, a, x, y, w):
    h = w * 0.75
    path = MOCK / f"{MOCK_PREFIX}{a['no']:02d}.jpg"
    sp, pad = shadow_png(4 / 3)
    padpt = pad * w
    c.drawImage(sp, x - padpt + 2, y - padpt - 3, w + 2 * padpt, h + 2 * padpt, mask="auto")
    c.drawImage(img(path, w), x, y, w, h)
    return h


def art_page(c, a, page_no):
    background(c)
    panels = sorted(PROC.glob(f"art_{a['no']:02d}*.jpg"))
    w_in, h_in = a["size"]
    n = len(panels)
    gap_in = 1.2 if n > 1 else 0
    total_w_in = n * w_in + (n - 1) * gap_in
    ar = total_w_in / h_in

    M = 44
    mock_y = 50
    MOCK_MIN_H, MOCK_MAX_W = 236, 360
    gap_v = 30                                   # breathing room above the mockup
    top_floor = mock_y + MOCK_MIN_H + gap_v      # upper section must stay above this

    if ar <= 1.12:
        # ---------------- portrait / square: text left, art right
        box_w, box_h = 262, min(440, PH - 50 - top_floor)
        aw, ah = box_w, box_w / ar
        if ah > box_h:
            ah, aw = box_h, box_h * ar
        ax = PW - M - aw + 6
        ay = PH - 50 - ah
        draw_art(c, panels[0], ax, ay, aw, ah)
        col_w = ax - M - 26
        y = details_block(c, a, M, PH - 50, col_w)
        avail = y - 22 - top_floor - 34
        para, h = story_para(a["story"], col_w, avail)
        para.drawOn(c, M, y - 22 - h)
        text_bottom = y - 22 - h - 30
        branch(c, M + 4, text_bottom + 4, 22, 34, n=4, leafL=11, leafW=4.5, color=GREEN, seed=a["no"])
        upper_bottom = min(ay, text_bottom)
    else:
        # ---------------- landscape / triptych: art across the top, text below in two columns
        box_w, box_h = PW - 2 * M, 250
        aw, ah = box_w, box_w / ar
        if ah > box_h:
            ah, aw = box_h, box_h * ar
        ax = (PW - aw) / 2
        ay = PH - 46 - ah
        pw_ = aw * w_in / total_w_in
        gp = aw * gap_in / total_w_in if n > 1 else 0
        for k, p in enumerate(panels):
            draw_art(c, p, ax + k * (pw_ + gp), ay, pw_, ah)
        col1 = 196
        y = details_block(c, a, M, ay - 22, col1, title_size=38)
        sx = M + col1 + 22
        sw = PW - M - sx
        avail = ay - 34 - top_floor
        para, h = story_para(a["story"], sw, avail)
        para.drawOn(c, sx, ay - 34 - h)
        branch(c, M + 4, y - 30, 22, 34, n=4, leafL=11, leafW=4.5, color=GREEN, seed=a["no"])
        upper_bottom = min(ay - 34 - h, y - 34)

    # mockup grows to fill the space left below the upper section
    mock_h = max(MOCK_MIN_H, min(upper_bottom - gap_v - mock_y, MOCK_MAX_W * 0.75))
    mock_w = mock_h * 4 / 3
    # centre the lower block in any leftover space so the page feels balanced
    spare = upper_bottom - gap_v - (mock_y + mock_h)
    if spare > 0:
        mock_y += spare * 0.55
    corner_decor(c, a["no"])
    draw_mockup(c, a, M - 8, mock_y, mock_w)
    cx_ = M - 8 + mock_w + 22
    (price_badge if a.get("price") else cta_block)(c, a, cx_, mock_y + mock_h - 4, PW - cx_ - 26)
    footer(c, page_no)
    c.bookmarkPage(f"art{a['no']:02d}")
    c.addOutlineEntry(f"{a['no']:02d}  {a['title']}", f"art{a['no']:02d}", level=1)


def cover_page(c):
    background(c)
    # corner shapes (mirrors the supplied cover)
    blob(c, [(-10, PH + 10), (150, PH + 10), (128, PH - 70), (70, PH - 170), (20, PH - 260), (-10, PH - 300)], GREEN)
    blob(c, [(PW - 150, PH + 10), (PW + 10, PH + 10), (PW + 10, PH - 190), (PW - 40, PH - 120), (PW - 110, PH - 60)],
         ORANGE)
    blob(c, [(PW - 70, PH - 110), (PW + 10, PH - 150), (PW + 10, PH - 330), (PW - 30, PH - 250)], GREEN)
    blob(c, [(-10, 160), (60, 150), (150, 80), (190, -10), (-10, -10)], ORANGE)
    blob(c, [(PW - 160, -10), (PW - 120, 60), (PW - 60, 120), (PW + 10, 150), (PW + 10, -10)], ORANGE)
    blob(c, [(PW - 60, -10), (PW - 70, 70), (PW + 10, 120), (PW + 10, -10)], GREEN)
    branch(c, -6, PH - 222, 20, 178, n=8, leafL=52, leafW=19, color=GREEN, alt=SAGE, seed=11)
    branch(c, 10, 40, 58, 250, n=9, leafL=50, leafW=18, color=GREEN, alt=SAGE, seed=12)
    # fine orange line accents (top right)
    c.saveState()
    c.setStrokeColor(ORANGE)
    c.setLineWidth(0.7)
    for k in range(3):
        p = c.beginPath()
        p.moveTo(PW - 140 + k * 8, PH - 170 - k * 10)
        p.curveTo(PW - 90, PH - 230, PW - 60, PH - 250, PW - 20 + k * 4, PH - 300 - k * 12)
        c.drawPath(p, stroke=1, fill=0)
    c.restoreState()

    logo = logo_png()
    lw = 168
    li = Image.open(logo)
    lh = lw * li.height / li.width
    c.drawImage(logo, (PW - lw) / 2, PH - 108 - lh, lw, lh, mask="auto")
    y = PH - 108 - lh - 24
    t_left, t_right = "ORIGINAL ART", "MADE WITH LOVE"
    wl = sum(pdfmetrics.stringWidth(ch, "Mont-Semi", 9) for ch in t_left) + 2.4 * (len(t_left) - 1)
    wr = sum(pdfmetrics.stringWidth(ch, "Mont-Semi", 9) for ch in t_right) + 2.4 * (len(t_right) - 1)
    total = wl + 26 + wr
    x0 = (PW - total) / 2
    tracked(c, t_left, x0, y, "Mont-Semi", 9, 2.4, INK, anchor="left")
    heart(c, x0 + wl + 13, y + 3.4, 4.6)
    tracked(c, t_right, x0 + wl + 26, y, "Mont-Semi", 9, 2.4, INK, anchor="left")

    c.setFillColor(GREEN_D)
    c.setFont("Vibes", 86)
    c.drawCentredString(PW / 2 - 18, PH * 0.47 + 50, "The Art")
    c.drawCentredString(PW / 2 + 14, PH * 0.47 - 36, "Collection")
    brush(c, PW / 2 - 90, PH * 0.47 - 66, 220, t=3.4, rise=6)
    tracked(c, "TEXTURES  •  COLOURS  •  STORIES", PW / 2, PH * 0.47 - 104, "Mont-Med", 10, 2.6, INK)
    c.setFillColor(ORANGE)
    c.setFont("Script", 30)
    c.drawCentredString(PW / 2, PH * 0.47 - 150, "Art that feels alive")
    tracked(c, "BY SHEHZEEN SYED", PW / 2, PH * 0.47 - 182, "Mont-Semi", 9, 3, GREEN_D)
    tracked(c, f"COLLECTION {YEAR}  ·  {len(ART)} ORIGINAL WORKS", PW / 2, PH * 0.47 - 198, "Mont", 7.6, 2, MUTED)

    # instagram handle
    ig = "@zeen_arts_"
    c.setFont("Mont-Semi", 12)
    tw = pdfmetrics.stringWidth(ig, "Mont-Semi", 12)
    x = (PW - tw - 22) / 2
    y = 44
    c.setStrokeColor(INK)
    c.setLineWidth(1.3)
    c.roundRect(x, y - 3, 14, 14, 4, stroke=1, fill=0)
    c.circle(x + 7, y + 4, 3.3, stroke=1, fill=0)
    c.setFillColor(INK)
    c.circle(x + 11.2, y + 8.2, 0.9, stroke=0, fill=1)
    c.drawString(x + 22, y, ig)
    c.linkURL("https://www.instagram.com/zeen_arts_", (x, y - 4, x + tw + 22, y + 12), relative=0)
    c.bookmarkPage("cover")
    c.addOutlineEntry("Cover", "cover", level=0)


def contents_page(c, first_art_page):
    background(c)
    c.setFillColor(GREEN_D)
    c.setFont("Vibes", 50)
    c.drawCentredString(PW / 2, PH - 92, "The Collection")
    brush(c, PW / 2 - 70, PH - 112, 140, t=2.6, rise=4)
    tracked(c, f"{len(ART)} ORIGINAL TEXTURED ACRYLIC WORKS  ·  {YEAR}", PW / 2, PH - 132, "Mont-Med", 7.8, 1.8, MUTED)

    cols, rows = (4, 7) if len(ART) <= 28 else (5, 6)
    x0, x1 = 42, PW - 42
    y_top, y_bot = PH - 156, 48
    cw = (x1 - x0) / cols
    ch = (y_top - y_bot) / rows
    for i, a in enumerate(ART):
        r_, c_ = divmod(i, cols)
        cx = x0 + c_ * cw
        cy = y_top - (r_ + 1) * ch
        panels = sorted(PROC.glob(f"art_{a['no']:02d}*.jpg"))
        w_in, h_in = a["size"]
        n = len(panels)
        gap = 0.08 * w_in if n > 1 else 0
        tot = n * w_in + (n - 1) * gap
        ar = tot / h_in
        bw, bh = cw - 26, ch - 34
        tw_, th_ = bw, bw / ar
        if th_ > bh:
            th_, tw_ = bh, bh * ar
        tx = cx + (cw - tw_) / 2
        ty = cy + 28 + (bh - th_) / 2
        pw_ = tw_ * w_in / tot
        gp = tw_ * gap / tot
        for k, p in enumerate(panels):
            thumb = ASSETS / f"thumb_{p.stem}.jpg"
            if not thumb.exists():
                im = Image.open(p)
                im.thumbnail((360, 360))
                im.save(thumb, quality=88)
            draw_art(c, thumb, tx + k * (pw_ + gp), ty, pw_, th_)
        page = first_art_page + i
        c.setFont("Mont-Semi", 7.6)
        c.setFillColor(ORANGE)
        c.drawCentredString(cx + cw / 2, cy + 15, f"{a['no']:02d}")
        c.setFont("Mont-Med", 7.6)
        c.setFillColor(INK)
        c.drawCentredString(cx + cw / 2, cy + 5, a["title"])
        c.linkAbsolute(a["title"], f"art{a['no']:02d}", (cx, cy, cx + cw, cy + ch))
    footer(c, 2)
    c.bookmarkPage("contents")
    c.addOutlineEntry("The Collection", "contents", level=0)


def qr(c, url, x, y, size):
    w = QrCodeWidget(url, barLevel="M")
    b = w.getBounds()
    bw, bh = b[2] - b[0], b[3] - b[1]
    w.barFillColor = GREEN_D
    d = Drawing(size, size, transform=[size / bw, 0, 0, size / bh, 0, 0])
    d.add(w)
    renderPDF.draw(d, c, x, y)


def closing_page(c, page_no):
    background(c)
    blob(c, [(-10, PH + 10), (170, PH + 10), (120, PH - 60), (40, PH - 120), (-10, PH - 150)], GREEN)
    blob(c, [(PW - 120, PH + 10), (PW + 10, PH + 10), (PW + 10, PH - 140), (PW - 50, PH - 80)], ORANGE)
    branch(c, -4, PH - 150, 24, 170, n=7, leafL=44, leafW=16, color=GREEN, alt=SAGE, seed=21)
    corner_decor(c, 33)

    c.setFillColor(GREEN_D)
    c.setFont("Vibes", 54)
    c.drawCentredString(PW / 2, PH - 150, "Make it yours")
    brush(c, PW / 2 - 80, PH - 170, 160, t=2.8, rise=5)
    st = ParagraphStyle("close", fontName="Mont", fontSize=10.2, leading=16, textColor=INK, alignment=TA_CENTER)
    para = Paragraph(
        "Every piece in this collection is an original, hand-textured acrylic artwork by "
        "<font name='Mont-Semi'>Shehzeen Syed</font>. Found the one that speaks to you? "
        "Send us the painting's name or number and we'll share the price, availability and delivery details. "
        "Custom commissions in your favourite colours and sizes are always welcome.", st)
    _, h = para.wrap(400, 400)
    para.drawOn(c, (PW - 400) / 2, PH - 196 - h)

    tracked(c, "SCAN  ·  TAP  ·  CONNECT", PW / 2, PH - 196 - h - 34, "Mont-Bold", 8.4, 2.4, ORANGE)

    # 2 x 2 QR cards
    card_w, card_h = 176, 172
    gx, gy = 22, 16
    x_start = (PW - 2 * card_w - gx) / 2
    y_start = PH - 196 - h - 58
    for i, (label, handle, url) in enumerate(CONTACTS):
        r_, c_ = divmod(i, 2)
        x = x_start + c_ * (card_w + gx)
        y = y_start - (r_ + 1) * card_h - r_ * gy
        c.setFillColor(Color(1, 1, 1, alpha=0.55))
        c.setStrokeColor(C((214, 200, 176)))
        c.setLineWidth(0.8)
        c.roundRect(x, y, card_w, card_h, 14, stroke=1, fill=1)
        qs = 104
        qr(c, url, x + (card_w - qs) / 2, y + 56, qs)
        tracked(c, label.upper(), x + card_w / 2, y + 38, "Mont-Bold", 8.6, 2, ORANGE)
        c.setFont("Mont-Semi", 11)
        c.setFillColor(GREEN_D)
        c.drawCentredString(x + card_w / 2, y + 20, handle)
        c.linkURL(url, (x, y, x + card_w, y + card_h), relative=0)

    logo = logo_png()
    li = Image.open(logo)
    lw = 92
    lh = lw * li.height / li.width
    c.drawImage(logo, (PW - lw) / 2, 64, lw, lh, mask="auto")
    c.setFillColor(ORANGE)
    c.setFont("Script", 22)
    c.drawCentredString(PW / 2, 42, "Art that feels alive")
    c.bookmarkPage("contact")
    c.addOutlineEntry("Make it yours – Contact", "contact", level=0)


def build(out=OUT):
    c = canvas.Canvas(str(out), pagesize=A4)
    c.setTitle("Zeen Arts – The Art Collection 2026")
    c.setAuthor("Shehzeen Syed (Zeen Arts)")
    c.setSubject("Art that feels alive – catalogue of original textured acrylic artworks")
    cover_page(c)
    c.showPage()
    contents_page(c, first_art_page=3)
    c.showPage()
    c.addOutlineEntry("Artworks", "art01", level=0)
    for i, a in enumerate(ART):
        art_page(c, a, 3 + i)
        c.showPage()
    closing_page(c, 3 + len(ART))
    c.showPage()
    c.save()
    print("wrote", out)


if __name__ == "__main__":
    import sys
    name = "Zeen Arts - The Art Collection 2026"
    if "--print-spiral" in sys.argv:
        # Full-bleed A4 pages; content shifted 3 mm right so text/images sit 15+ mm from the spiral edge.
        # original mockups (same as the Share edition): small pieces on shelf / table / easel
        SHARE = True
        SHARE_PPI = 300
        GUTTER = 3 * 72 / 25.4
        build(ROOT / "Zeen Arts - The Art Collection 2026 (A4 Print - Spiral Binding).pdf")
        sys.exit()
    if "--styled" in sys.argv:
        MOCK = BUILD / "mockups_styled"
        MOCK_PREFIX = "smock_"
        SHARE = True
        SHARE_PPI = 200
        build(ROOT / "Zeen Arts - The Art Collection 2026 (Styled Rooms).pdf")
        sys.exit()
    if "--photo" in sys.argv:
        MOCK = BUILD / "mockups_photo"
        MOCK_PREFIX = "pmock_"
        name += " (Photo Mockups)"
    if "--share" in sys.argv:
        SHARE = True
        name += " (Share)" if "--photo" not in sys.argv else ""
        name = name.replace("(Photo Mockups)", "(Photo Mockups, Share)")
    build(ROOT / f"{name}.pdf")
