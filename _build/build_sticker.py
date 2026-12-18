"""Packing stickers for shipped paintings.

  * Box label  95 x 65 mm : logo, FRAGILE / handle with care, this-side-up / fragile / keep-dry icons,
                            "Handmade with love" strip and a WhatsApp QR.
  * Round seal 60 mm      : logo inside a gold ring, to seal the wrapping paper.

Outputs in ROOT/Stickers/:
  Packing Stickers - A4 sheet.pdf   8 box labels + 12 round seals on two A4 pages, with light cut guides
  Packing Sticker - single.pdf      one of each at exact size (for a print shop)
  box_label.png, round_seal.png     300 dpi PNGs of the single stickers

Usage:  .venv/bin/python build_sticker.py
"""
import math

import fitz
from PIL import Image
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import Color, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from config import BRAND, BUILD, FONTS, ROOT

ASSETS = BUILD / "assets"
OUT = ROOT / "Stickers"
LOGO = ASSETS / "logo.png"
WA = "https://wa.me/919686445120"

for name, file in [("Script", "Allura-Regular.ttf"), ("Vibes", "GreatVibes-Regular.ttf"),
                   ("Mont", "Montserrat-400.ttf"), ("Mont-Med", "Montserrat-500.ttf"),
                   ("Mont-Semi", "Montserrat-600.ttf"), ("Mont-Bold", "Montserrat-700.ttf")]:
    pdfmetrics.registerFont(TTFont(name, str(FONTS / file)))


def C(rgb, a=1.0):
    return Color(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, alpha=a)


GREEN, GREEN_D, ORANGE, INK = C(BRAND["green"]), C(BRAND["green_dark"]), C(BRAND["orange"]), C(BRAND["ink"])
CREAM = C(BRAND["cream"])
GOLD = C((184, 146, 72))
GUIDE = C((170, 170, 170))

BOX_W, BOX_H = 95 * mm, 65 * mm
SEAL_D = 60 * mm


def logo(c, cx, top, width):
    li = Image.open(LOGO)
    h = width * li.height / li.width
    c.drawImage(str(LOGO), cx - width / 2, top - h, width, h, mask="auto")
    return h


def qr(c, url, x, y, size, color):
    w = QrCodeWidget(url, barLevel="M")
    w.barFillColor = color
    b = w.getBounds()
    d = Drawing(size, size, transform=[size / (b[2] - b[0]), 0, 0, size / (b[3] - b[1]), 0, 0])
    d.add(w)
    renderPDF.draw(d, c, x, y)


# ------------------------------------------------------------------------------ icons (drawn in a 24x24 box)
def icon_up(c, x, y, s):
    c.saveState(); c.translate(x, y); c.scale(s / 24, s / 24)
    c.setStrokeColor(GREEN_D); c.setFillColor(GREEN_D); c.setLineWidth(2.2); c.setLineCap(1)
    for ax in (7, 17):
        c.line(ax, 3, ax, 18)
        p = c.beginPath(); p.moveTo(ax - 4.5, 15); p.lineTo(ax, 22); p.lineTo(ax + 4.5, 15); p.close()
        c.drawPath(p, fill=1, stroke=0)
    c.line(2, 1.5, 22, 1.5)
    c.restoreState()


def icon_glass(c, x, y, s):
    c.saveState(); c.translate(x, y); c.scale(s / 24, s / 24)
    c.setStrokeColor(GREEN_D); c.setLineWidth(2); c.setLineCap(1); c.setLineJoin(1)
    p = c.beginPath(); p.moveTo(6, 22); p.lineTo(18, 22); p.curveTo(18, 14, 15, 11, 12, 11)
    p.curveTo(9, 11, 6, 14, 6, 22); c.drawPath(p, fill=0, stroke=1)
    c.line(12, 11, 12, 3); c.line(7.5, 2, 16.5, 2)
    p = c.beginPath(); p.moveTo(11, 22); p.lineTo(13, 18.5); p.lineTo(10.5, 16.5); p.lineTo(12.5, 13.5)
    c.drawPath(p, fill=0, stroke=1)
    c.restoreState()


def icon_dry(c, x, y, s):
    c.saveState(); c.translate(x, y); c.scale(s / 24, s / 24)
    c.setStrokeColor(GREEN_D); c.setFillColor(GREEN_D); c.setLineWidth(2); c.setLineCap(1)
    p = c.beginPath(); p.moveTo(2, 13); p.curveTo(2, 25, 22, 25, 22, 13); p.close()
    c.drawPath(p, fill=1, stroke=0)
    c.line(12, 13, 12, 4)
    p = c.beginPath(); p.moveTo(12, 4); p.curveTo(12, 1, 8, 1, 8, 4); c.drawPath(p, fill=0, stroke=1)
    c.restoreState()


# ------------------------------------------------------------------------------ stickers
def box_label(c, x, y):
    w, h, r = BOX_W, BOX_H, 4 * mm
    c.saveState()
    c.translate(x, y)
    p = c.beginPath(); p.roundRect(0, 0, w, h, r)
    c.clipPath(p, stroke=0)
    c.setFillColor(CREAM); c.rect(0, 0, w, h, fill=1, stroke=0)

    # bottom strip
    sh = 15 * mm
    c.setFillColor(GREEN); c.rect(0, 0, w, sh, fill=1, stroke=0)
    c.setFillColor(ORANGE); c.rect(0, sh, w, 1.2 * mm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Script", 15)
    c.drawString(5 * mm, sh - 7 * mm, "Handmade with love")
    c.setFont("Mont-Med", 5.8)
    c.drawString(5 * mm, 3.4 * mm, "ZEEN ARTS  •  @zeen_arts_  •  +91 96864 45120")
    # QR on a white tile in the strip corner
    qs = 11 * mm
    qx, qy = w - qs - 4.5 * mm, 2.0 * mm
    c.setFillColor(white); c.roundRect(qx - 1.3 * mm, qy - 1.3 * mm, qs + 2.6 * mm, qs + 2.6 * mm, 1.5 * mm, fill=1, stroke=0)
    qr(c, WA, qx, qy, qs, GREEN_D)
    c.setFillColor(white); c.setFont("Mont-Med", 5)
    c.drawRightString(qx - 3 * mm, qy + qs / 2 + 0.8 * mm, "Scan to")
    c.drawRightString(qx - 3 * mm, qy + qs / 2 - 1.6 * mm, "chat with us")

    # logo on the left
    logo(c, 19 * mm, h - 5 * mm, 27 * mm)

    # warning block on the right
    rx = 37 * mm
    c.setFillColor(ORANGE)
    c.setFont("Mont-Bold", 21)
    c.drawString(rx, h - 14 * mm, "FRAGILE")
    c.setFillColor(GREEN_D)
    c.setFont("Mont-Semi", 6.0)
    c.drawString(rx, h - 19 * mm, "ORIGINAL ARTWORK  •  HANDLE WITH CARE")
    c.setFillColor(INK)
    c.setFont("Mont", 5.9)
    c.drawString(rx, h - 23.6 * mm, "Please do not drop, bend or stack heavy items.")
    c.drawString(rx, h - 26.8 * mm, "Open gently, no sharp blades near the artwork.")

    # icons row
    iy = sh + 4.2 * mm
    for i, (fn, label) in enumerate([(icon_up, "THIS SIDE UP"), (icon_glass, "FRAGILE"), (icon_dry, "KEEP DRY")]):
        ix = rx + i * 17 * mm
        fn(c, ix, iy + 2.2 * mm, 7.5 * mm)
        c.setFillColor(GREEN_D); c.setFont("Mont-Semi", 4.8)
        c.drawCentredString(ix + 3.75 * mm, iy, label)

    c.restoreState()
    # border
    c.saveState(); c.translate(x, y)
    c.setStrokeColor(GREEN_D); c.setLineWidth(1.2)
    c.roundRect(0.6, 0.6, w - 1.2, h - 1.2, r)
    c.restoreState()


def ring_text(c, cx, cy, rr, text, font, size, start=90):
    total = sum(pdfmetrics.stringWidth(ch, font, size) for ch in text) * 1.0
    span = total / rr                     # radians used by the text
    a = math.radians(start) + span / 2    # centred on `start`, running clockwise
    c.setFont(font, size)
    for ch in text:
        cw = pdfmetrics.stringWidth(ch, font, size)
        a -= cw / 2 / rr
        c.saveState()
        c.translate(cx + rr * math.cos(a), cy + rr * math.sin(a))
        c.rotate(math.degrees(a) - 90)
        c.drawCentredString(0, 0, ch)
        c.restoreState()
        a -= cw / 2 / rr


def ring_text_bottom(c, cx, cy, rr, text, font, size):
    """Text along the bottom of the circle, reading left to right (not upside down)."""
    total = sum(pdfmetrics.stringWidth(ch, font, size) for ch in text)
    span = total / rr
    a = math.radians(270) - span / 2
    c.setFont(font, size)
    for ch in text:
        cw = pdfmetrics.stringWidth(ch, font, size)
        a += cw / 2 / rr
        c.saveState()
        c.translate(cx + rr * math.cos(a), cy + rr * math.sin(a))
        c.rotate(math.degrees(a) + 90)
        c.drawCentredString(0, -size * 0.7, ch)
        c.restoreState()
        a += cw / 2 / rr


def round_seal(c, cx, cy):
    R = SEAL_D / 2
    c.saveState()
    c.setFillColor(GREEN); c.circle(cx, cy, R, fill=1, stroke=0)
    c.setStrokeColor(GOLD); c.setLineWidth(1.4); c.circle(cx, cy, R - 2.2 * mm, fill=0, stroke=1)
    c.setFillColor(CREAM); c.circle(cx, cy, R - 9.5 * mm, fill=1, stroke=0)
    c.setStrokeColor(GOLD); c.setLineWidth(0.8); c.circle(cx, cy, R - 10.4 * mm, fill=0, stroke=1)
    c.setFillColor(white)
    ring_text(c, cx, cy, R - 7.6 * mm, "HANDMADE WITH LOVE", "Mont-Semi", 8.2)
    ring_text_bottom(c, cx, cy, R - 7.6 * mm, "ART THAT FEELS ALIVE", "Mont-Semi", 8.2)
    c.setFillColor(ORANGE)
    for ang in (0, 180):
        a = math.radians(ang)
        c.circle(cx + (R - 5.9 * mm) * math.cos(a), cy + (R - 5.9 * mm) * math.sin(a), 1.1 * mm, fill=1, stroke=0)
    lh = logo(c, cx, cy + 12.5 * mm, 22 * mm)
    c.setFillColor(GREEN_D)
    c.setFont("Script", 13)
    c.drawCentredString(cx, cy + 12.5 * mm - lh - 4.6 * mm, "Thank you")
    c.restoreState()


# ------------------------------------------------------------------------------ outputs
def guide_rect(c, x, y, w, h):
    c.saveState(); c.setStrokeColor(GUIDE); c.setLineWidth(0.3); c.setDash(2, 2)
    c.roundRect(x - 1 * mm, y - 1 * mm, w + 2 * mm, h + 2 * mm, 5 * mm); c.restoreState()


def guide_circle(c, cx, cy, r):
    c.saveState(); c.setStrokeColor(GUIDE); c.setLineWidth(0.3); c.setDash(2, 2)
    c.circle(cx, cy, r + 1 * mm); c.restoreState()


def build_sheet(path):
    PW, PH = A4
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle("Zeen Arts - packing stickers")
    # page 1: 2 x 4 box labels
    gx, gy = 6 * mm, 5 * mm
    x0 = (PW - (2 * BOX_W + gx)) / 2
    y0 = (PH - (4 * BOX_H + 3 * gy)) / 2
    for r in range(4):
        for col in range(2):
            x, y = x0 + col * (BOX_W + gx), y0 + r * (BOX_H + gy)
            guide_rect(c, x, y, BOX_W, BOX_H)
            box_label(c, x, y)
    c.showPage()
    # page 2: 3 x 4 round seals
    g = 6 * mm
    x0 = (PW - (3 * SEAL_D + 2 * g)) / 2
    y0 = (PH - (4 * SEAL_D + 3 * g)) / 2
    for r in range(4):
        for col in range(3):
            cx = x0 + col * (SEAL_D + g) + SEAL_D / 2
            cy = y0 + r * (SEAL_D + g) + SEAL_D / 2
            guide_circle(c, cx, cy, SEAL_D / 2)
            round_seal(c, cx, cy)
    c.showPage()
    c.save()


def build_single(path):
    c = canvas.Canvas(str(path), pagesize=(BOX_W, BOX_H))
    c.setTitle("Zeen Arts - packing stickers (single, exact size)")
    box_label(c, 0, 0)
    c.showPage()
    c.setPageSize((SEAL_D, SEAL_D))
    round_seal(c, SEAL_D / 2, SEAL_D / 2)
    c.showPage()
    c.save()


def export_png(single_pdf):
    d = fitz.open(str(single_pdf))
    for page, name in zip(d, ["box_label.png", "round_seal.png"]):
        pix = page.get_pixmap(dpi=300, alpha=True)
        pix.save(str(OUT / name))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    build_sheet(OUT / "Packing Stickers - A4 sheet.pdf")
    build_single(OUT / "Packing Sticker - single.pdf")
    export_png(OUT / "Packing Sticker - single.pdf")
    print("written to", OUT)
