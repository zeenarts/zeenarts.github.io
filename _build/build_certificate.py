"""Certificate of Authenticity (A3 portrait), one common design for every painting.

The details lines are blank so they can be written by hand after printing. The PDF also has
fillable form fields on the same lines, so it can be typed in a PDF reader before printing.

Usage:  .venv/bin/python build_certificate.py      # writes ../Certificate of Authenticity - A3.pdf
"""
import math

from reportlab.lib.colors import Color, white
from reportlab.lib.pagesizes import A3
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from config import BRAND, FONTS, ROOT, BUILD

ASSETS = BUILD / "assets"
OUT = ROOT / "Certificate of Authenticity - A3.pdf"

for name, file in [("Script", "Allura-Regular.ttf"), ("Vibes", "GreatVibes-Regular.ttf"),
                   ("Mont", "Montserrat-400.ttf"), ("Mont-Med", "Montserrat-500.ttf"),
                   ("Mont-Semi", "Montserrat-600.ttf"), ("Lora-It", "Lora-400i.ttf")]:
    pdfmetrics.registerFont(TTFont(name, str(FONTS / file)))


def C(rgb, a=1.0):
    return Color(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, alpha=a)


GREEN, GREEN_D, ORANGE, INK = C(BRAND["green"]), C(BRAND["green_dark"]), C(BRAND["orange"]), C(BRAND["ink"])
GOLD = C((184, 146, 72))
GOLD_L = C((214, 182, 112))
MUTED = C((120, 112, 98))
PW, PH = A3


def corner(c, x, y, sx, sy):
    """Small leaf flourish in a corner; sx/sy = +1/-1 to mirror into each corner."""
    c.saveState()
    c.translate(x, y)
    c.scale(sx, sy)
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.2)
    p = c.beginPath()
    p.moveTo(0, 70)
    p.curveTo(0, 30, 30, 0, 70, 0)
    c.drawPath(p)
    c.setFillColor(GOLD)
    for t in (0.25, 0.5, 0.75):
        # point on the curve and a leaf on each side of it
        bx = 3 * (1 - t) * t * t * 30 + t ** 3 * 70
        by = (1 - t) ** 3 * 70 + 3 * (1 - t) ** 2 * t * 30
        for ang in (45, 225):
            c.saveState()
            c.translate(bx, by)
            c.rotate(ang - 45 + t * 0)
            leaf = c.beginPath()
            leaf.moveTo(0, 0)
            leaf.curveTo(5, 4, 12, 4, 16, 0)
            leaf.curveTo(12, -4, 5, -4, 0, 0)
            c.drawPath(leaf, fill=1, stroke=0)
            c.restoreState()
    c.circle(6, 6, 3.2, fill=1, stroke=0)
    c.restoreState()


def seal(c, cx, cy, r):
    """Round 'Zeen Arts Original' seal with text around the edge."""
    c.saveState()
    c.setFillColor(C((251, 242, 228)))
    c.setStrokeColor(GOLD)
    c.setLineWidth(2)
    c.circle(cx, cy, r, fill=1, stroke=1)
    c.setLineWidth(0.8)
    c.circle(cx, cy, r - 7, fill=0, stroke=1)
    c.circle(cx, cy, r - 25, fill=0, stroke=1)
    # notched outer ring
    c.setLineWidth(1)
    for i in range(72):
        a = 2 * math.pi * i / 72
        c.line(cx + (r + 1) * math.cos(a), cy + (r + 1) * math.sin(a), cx + (r + 5) * math.cos(a), cy + (r + 5) * math.sin(a))
    # text on the ring
    c.setFillColor(GREEN_D)
    c.setFont("Mont-Semi", 7.5)
    text = "ORIGINAL • HAND PAINTED • ZEEN ARTS • "
    rr = r - 16
    n = len(text)
    for i, ch in enumerate(text):
        a = math.pi / 2 - 2 * math.pi * i / n
        c.saveState()
        c.translate(cx + rr * math.cos(a), cy + rr * math.sin(a))
        c.rotate(math.degrees(a) - 90)
        c.drawCentredString(0, -3, ch)
        c.restoreState()
    c.setFillColor(GREEN)
    c.setFont("Vibes", 30)
    c.drawCentredString(cx, cy - 4, "Zeen")
    c.setFont("Mont-Med", 7)
    c.setFillColor(GOLD)
    c.drawCentredString(cx, cy - 18, "AUTHENTIC")
    c.restoreState()


def build(out=OUT):
    c = canvas.Canvas(str(out), pagesize=A3)
    c.setTitle("Certificate of Authenticity - Zeen Arts")
    c.setAuthor("Shehzeen Syed (Zeen Arts)")

    # paper
    paper = ASSETS / "paper.jpg"
    if paper.exists():
        c.drawImage(str(paper), 0, 0, PW, PH)
    else:
        c.setFillColor(C(BRAND["cream"]))
        c.rect(0, 0, PW, PH, fill=1, stroke=0)

    # borders: thick green, thin gold, inner thin gold
    m = 16 * mm
    c.setStrokeColor(GREEN)
    c.setLineWidth(5)
    c.rect(m, m, PW - 2 * m, PH - 2 * m)
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.4)
    c.rect(m + 8, m + 8, PW - 2 * m - 16, PH - 2 * m - 16)
    c.setLineWidth(0.6)
    c.rect(m + 13, m + 13, PW - 2 * m - 26, PH - 2 * m - 26)
    k = m + 22
    corner(c, k, k, 1, 1)
    corner(c, PW - k, k, -1, 1)
    corner(c, k, PH - k, 1, -1)
    corner(c, PW - k, PH - k, -1, -1)

    cx = PW / 2
    # logo
    from PIL import Image
    logo = ASSETS / "logo.png"
    lw = 150
    li = Image.open(logo)
    lh = lw * li.height / li.width
    top = PH - m - 48
    c.drawImage(str(logo), cx - lw / 2, top - lh, lw, lh, mask="auto")
    y = top - lh - 82

    # title
    c.setFillColor(GREEN_D)
    c.setFont("Vibes", 76)
    c.drawCentredString(cx, y, "Certificate")
    y -= 38
    c.setFont("Mont-Semi", 17)
    c.setFillColor(GOLD)
    c.drawCentredString(cx, y, "O F    A U T H E N T I C I T Y")
    y -= 22
    c.setStrokeColor(GOLD)
    c.setLineWidth(0.8)
    c.line(cx - 150, y, cx - 12, y)
    c.line(cx + 12, y, cx + 150, y)
    c.setFillColor(ORANGE)
    c.saveState()
    c.translate(cx, y)
    c.rotate(45)
    c.rect(-4, -4, 8, 8, fill=1, stroke=0)
    c.restoreState()

    # statement
    y -= 46
    c.setFillColor(INK)
    c.setFont("Lora-It", 15)
    for line in ["This is to certify that the artwork described below is an original,",
                 "hand-painted work created by Shehzeen Syed of Zeen Arts.",
                 "It is one of a kind and has not been reproduced as a print."]:
        c.drawCentredString(cx, y, line)
        y -= 23

    # photo box
    y -= 22
    bw, bh = 250, 168
    bx, by = cx - bw / 2, y - bh
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.2)
    c.setDash(5, 4)
    c.rect(bx, by, bw, bh)
    c.setDash()
    c.setFillColor(MUTED)
    c.setFont("Mont", 10)
    c.drawCentredString(cx, by + bh / 2 + 4, "Affix photograph of the artwork")
    c.setFont("Mont", 8.5)
    c.drawCentredString(cx, by + bh / 2 - 12, "(optional)")
    y = by - 48

    # detail lines
    form = c.acroForm
    left, right = m + 70, PW - m - 70
    fields = [("Title of artwork", "title"), ("Certificate no.", "cert_no"), ("Medium", "medium"),
              ("Dimensions", "dimensions"), ("Year created", "year"), ("Presented to", "owner"),
              ("Date of purchase", "purchase_date")]
    pairs = [[fields[0]], [fields[1], fields[4]], [fields[2], fields[3]], [fields[5]], [fields[6]]]
    row_h = 40
    for row in pairs:
        n = len(row)
        gap = 30
        colw = (right - left - gap * (n - 1)) / n
        for i, (label, key) in enumerate(row):
            x0 = left + i * (colw + gap)
            c.setFillColor(GREEN_D)
            c.setFont("Mont-Semi", 10.5)
            c.drawString(x0, y, label.upper())
            lw_ = pdfmetrics.stringWidth(label.upper(), "Mont-Semi", 10.5) + 10
            c.setStrokeColor(GOLD_L)
            c.setLineWidth(0.9)
            c.line(x0 + lw_, y - 3, x0 + colw, y - 3)
            form.textfield(name=key, x=x0 + lw_, y=y - 2, width=colw - lw_, height=18, borderWidth=0,
                           fillColor=Color(1, 1, 1, alpha=0), textColor=INK, fontName="Helvetica", fontSize=12,
                           forceBorder=False)
        y -= row_h

    # signature + seal (fixed position above the footer)
    assert y > m + 245, y
    y = m + 205
    sig_x0, sig_x1 = left, left + 230
    c.setStrokeColor(INK)
    c.setLineWidth(0.9)
    c.line(sig_x0, y, sig_x1, y)
    c.setFillColor(INK)
    c.setFont("Mont-Semi", 11)
    c.drawString(sig_x0, y - 18, "Shehzeen Syed")
    c.setFont("Mont", 9.5)
    c.setFillColor(MUTED)
    c.drawString(sig_x0, y - 33, "Artist, Zeen Arts")

    d_x1 = right
    d_x0 = right - 180
    c.setStrokeColor(INK)
    c.line(d_x0, y, d_x1, y)
    form.textfield(name="date", x=d_x0, y=y + 1, width=180, height=18, borderWidth=0,
                   fillColor=Color(1, 1, 1, alpha=0), textColor=INK, fontName="Helvetica", fontSize=12)
    c.setFillColor(INK)
    c.setFont("Mont-Semi", 11)
    c.drawRightString(d_x1, y - 18, "Date")

    seal(c, cx, y + 8, 60)

    # footer
    fy = m + 62
    c.setFillColor(GREEN)
    c.setFont("Script", 26)
    c.drawCentredString(cx, fy + 36, "Art that feels alive")
    c.setFillColor(MUTED)
    c.setFont("Mont", 9.5)
    c.drawCentredString(cx, fy + 12,
                        "WhatsApp +91 96864 45120   •   Instagram @zeen_arts_   •   YouTube @zeenarts1   •   zeenarts.github.io")
    c.setFont("Mont", 8)
    c.drawCentredString(cx, fy - 6, "Please keep this certificate with the artwork. Copyright and reproduction rights remain with the artist.")

    c.showPage()
    c.save()
    return out


if __name__ == "__main__":
    print(build())
