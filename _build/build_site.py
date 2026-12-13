"""Build the Zeen Arts static website into  <ROOT>/Website/  from config.ART.

Usage:  .venv/bin/python build_site.py
Prices are never shown ("price on request"). Payments: UPI (any amount, after the price
is agreed on WhatsApp) plus an optional Razorpay Payment Page link for cards.
"""
import html
import re
import shutil
import urllib.parse
from pathlib import Path

import qrcode
from PIL import Image

from config import ART, BRAND, CONTACTS, MEDIUM, STYLE, YEAR, ROOT, BUILD, FONTS, MOCK

# ----------------------------------------------------------------------------- settings
SITE = dict(
    name="Zeen Arts",
    artist="Shehzeen Syed",
    tagline="Art that feels alive",
    whatsapp="919686445120",
    # Fill these in to switch payments on. Leave blank and the Pay page shows
    # "message us for payment details" instead.
    upi_id="9686445120@axl",  # UPI ID that receives payments
    razorpay_link="",     # e.g. "https://rzp.io/l/zeenarts"  (Razorpay Payment Page, customer enters amount)
)

OUT = ROOT / "Website"
IMG = OUT / "images"
ART_IMAGES = ROOT / "Artwork Images"
e = html.escape


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def page_url(a):
    return f"art/{a['no']:02d}-{slug(a['title'])}.html"


def n_panels(a):
    return len(a["panels"]) if "panels" in a else a.get("n_panels", 1)


def size_txt(a):
    w, h = a["size"]
    n = n_panels(a)
    return f"{w} × {h} in" + (f" each · set of {n}" if n > 1 else "")


def wa_link(msg):
    return f"https://wa.me/{SITE['whatsapp']}?text=" + urllib.parse.quote(msg)


# ----------------------------------------------------------------------------- images
def save_web(src, dst, max_px, quality=82):
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return Image.open(dst).size
    im = Image.open(src).convert("RGB")
    im.thumbnail((max_px, max_px), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
    return im.size


def art_files(a):
    return sorted(ART_IMAGES.glob(f"{a['no']:02d} *.jpg"))


def main_image(a):
    files = art_files(a)
    full = [f for f in files if f.stem.endswith("- Full Set")]
    single = [f for f in files if " - Panel " not in f.stem]
    if full or single:
        return (full or single)[0]
    raise FileNotFoundError(f"{a['no']:02d}")


def build_images():
    info = {}
    for a in ART:
        k = f"{a['no']:02d}"
        src = main_image(a)
        big = save_web(src, IMG / f"art_{k}.jpg", 1600)
        save_web(src, IMG / f"thumb_{k}.jpg", 700, 78)
        save_web(MOCK / f"mock_{k}.jpg", IMG / f"mock_{k}.jpg", 1600)
        panels = []
        for i in range(1, n_panels(a) + 1):
            p = [f for f in art_files(a) if f.stem.endswith(f" - Panel {i}")]
            if p:
                save_web(p[0], IMG / f"art_{k}_p{i}.jpg", 1200)
                panels.append(f"art_{k}_p{i}.jpg")
        info[a["no"]] = dict(w=big[0], h=big[1], panels=panels)
    logo = Image.open(BUILD / "assets" / "logo.png")
    logo.thumbnail((600, 600), Image.LANCZOS)
    logo.save(IMG / "logo.png", optimize=True)
    save_web(BUILD / "assets" / "paper.jpg", IMG / "paper.jpg", 900, 70)
    return info


def build_upi_qr():
    if not SITE["upi_id"]:
        return False
    uri = f"upi://pay?pa={SITE['upi_id']}&pn={urllib.parse.quote(SITE['name'])}&cu=INR"
    qrcode.make(uri, border=2).save(IMG / "upi_qr.png")
    return True


# ----------------------------------------------------------------------------- layout
NAV = [("index.html", "Home"), ("gallery.html", "Gallery"), ("about.html", "About"),
       ("contact.html", "Contact"), ("pay.html", "Pay")]


def layout(title, body, depth=0, active="", desc=""):
    r = "../" * depth
    nav = "".join(
        f'<a href="{r}{h}"{" class=active" if h == active else ""}>{t}</a>' for h, t in NAV)
    socials = "".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(l)}</a>' for l, _, u in CONTACTS)
    desc = desc or f"{SITE['name']} by {SITE['artist']}: original hand-painted texture art. {SITE['tagline']}."
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<link rel="icon" href="{r}images/logo.png">
<link rel="stylesheet" href="{r}style.css">
</head>
<body>
<header class="top">
  <a class="brand" href="{r}index.html"><img src="{r}images/logo.png" alt="Zeen Arts logo"><span>Zeen Arts</span></a>
  <input type="checkbox" id="menu" aria-label="Menu"><label for="menu" class="burger"><i></i><i></i><i></i></label>
  <nav>{nav}</nav>
</header>
<main>
{body}
</main>
<footer>
  <div class="script">{e(SITE['tagline'])}</div>
  <div class="socials">{socials}</div>
  <p>© {YEAR} {e(SITE['artist'])} (Zeen Arts). All artworks are original and hand-painted.</p>
</footer>
</body>
</html>
"""


def card(a, depth=0):
    r = "../" * depth
    k = f"{a['no']:02d}"
    return f"""<a class="card" href="{r}{page_url(a)}">
  <div class="thumb"><img src="{r}images/thumb_{k}.jpg" alt="{e(a['title'])}" loading="lazy"></div>
  <div class="meta"><span class="no">No. {k}</span><h3>{e(a['title'])}</h3><span class="size">{e(size_txt(a))}</span></div>
</a>"""


# ----------------------------------------------------------------------------- pages
def home():
    featured = [a for a in ART if a["no"] in (2, 6, 9, 10, 21, 22, 29, 30)] or ART[:8]
    cards = "\n".join(card(a) for a in featured)
    body = f"""
<section class="hero">
  <img class="hero-logo" src="images/logo.png" alt="Zeen Arts">
  <p class="eyebrow">Shehzeen Syed · Zeen Arts</p>
  <h1 class="script">{e(SITE['tagline'])}</h1>
  <p class="lead">Original, hand-painted texture art on canvas. Every piece is one of a kind, made by hand
  with thick, sculpted layers you can almost feel from across the room.</p>
  <div class="btns"><a class="btn" href="gallery.html">View the collection</a>
  <a class="btn ghost" href="{wa_link("Hi Zeen Arts! I'd like to know more about your paintings.")}" target="_blank" rel="noopener">Chat on WhatsApp</a></div>
</section>
<section class="wrap">
  <div class="section-head"><p class="eyebrow">The Art Collection {YEAR}</p><h2 class="script">Featured pieces</h2></div>
  <div class="grid">{cards}</div>
  <p class="center"><a class="btn" href="gallery.html">See all {len(ART)} artworks</a></p>
</section>
<section class="band">
  <div class="wrap steps">
    <div><span>1</span><h3>Choose a piece</h3><p>Browse the gallery and pick the painting you love.</p></div>
    <div><span>2</span><h3>Message us</h3><p>Ask for the price on WhatsApp or Instagram. Pricing is shared on request.</p></div>
    <div><span>3</span><h3>Pay securely</h3><p>Pay the agreed amount by UPI or card on our <a href="pay.html">Pay</a> page.</p></div>
  </div>
</section>
"""
    return layout(f"{SITE['name']} | {SITE['tagline']}", body, active="index.html")


def gallery():
    cards = "\n".join(card(a) for a in ART)
    body = f"""
<section class="wrap">
  <div class="section-head"><p class="eyebrow">The Art Collection {YEAR}</p><h1 class="script">Gallery</h1>
  <p class="lead">{len(ART)} original paintings. Tap any piece to read its story and see it on a wall.</p></div>
  <div class="grid">{cards}</div>
</section>"""
    return layout(f"Gallery | {SITE['name']}", body, active="gallery.html")


def art_page(a, info):
    k = f"{a['no']:02d}"
    i = info[a["no"]]
    panels = ""
    if i["panels"]:
        panels = '<div class="panels">' + "".join(
            f'<a href="../images/{p}" target="_blank"><img src="../images/{p}" alt="{e(a["title"])} panel {n}" loading="lazy"></a>'
            for n, p in enumerate(i["panels"], 1)) + "</div>"
    idx = ART.index(a)
    prev_a, next_a = ART[idx - 1], ART[(idx + 1) % len(ART)]
    enquire = wa_link(f"Hi Zeen Arts! I'm interested in No. {k} \"{a['title']}\". Could you share the price?")
    body = f"""
<section class="wrap art">
  <div class="art-img"><img src="../images/art_{k}.jpg" width="{i['w']}" height="{i['h']}" alt="{e(a['title'])}">{panels}</div>
  <div class="art-info">
    <p class="eyebrow">No. {k}</p>
    <h1 class="script">{e(a['title'])}</h1>
    <p class="size">{e(size_txt(a))}</p>
    <p class="muted">{e(MEDIUM)}<br>{e(STYLE)} · {YEAR}</p>
    <p class="price">Price on request</p>
    <p class="story">{e(a['story'])}</p>
    <div class="btns"><a class="btn" href="{enquire}" target="_blank" rel="noopener">Ask the price on WhatsApp</a>
    <a class="btn ghost" href="../pay.html?art={k}">Already agreed? Pay now</a></div>
  </div>
</section>
<section class="wrap mock">
  <div class="mock-text"><h2 class="vibes">{e(a['tagline'])}</h2><p class="muted">See it in a room, shown at true scale.</p></div>
  <img src="../images/mock_{k}.jpg" alt="{e(a['title'])} shown in a room" loading="lazy">
</section>
<nav class="wrap pager"><a href="../{page_url(prev_a)}">← {e(prev_a['title'])}</a><a href="../gallery.html">All artworks</a><a href="../{page_url(next_a)}">{e(next_a['title'])} →</a></nav>
"""
    desc = a["story"][:155].rsplit(" ", 1)[0] + "…"
    return layout(f"{a['title']} | {SITE['name']}", body, depth=1, active="gallery.html", desc=desc)


def about():
    body = f"""
<section class="wrap narrow">
  <div class="section-head"><p class="eyebrow">Meet the artist</p><h1 class="script">About Zeen Arts</h1></div>
  <p>Hi, I'm <strong>Shehzeen Syed</strong>, the artist behind Zeen Arts. I paint texture art: acrylic on canvas,
  built up in thick, sculpted layers so every piece has depth you can see and almost feel.</p>
  <p>My work moves between calm landscapes, bold portraits, florals, pop-culture heroes and modern abstracts.
  What ties it together is one idea: <em>art that feels alive</em>. I want each painting to bring warmth,
  a little story and a lot of character into the room it lives in.</p>
  <p>Every artwork is original and hand-painted, so no two are ever the same. Many pieces come as sets of two
  or three panels designed to hang together, and smaller pieces are made to sit on a shelf, desk or easel.</p>
  <p>If you love a piece, or want something made just for your space, I'd love to hear from you.</p>
  <p class="center"><a class="btn" href="contact.html">Get in touch</a></p>
</section>"""
    return layout(f"About | {SITE['name']}", body, active="about.html")


def contact():
    rows = "".join(
        f'<a class="contact" href="{e(u)}" target="_blank" rel="noopener"><strong>{e(l)}</strong><span>{e(t)}</span></a>'
        for l, t, u in CONTACTS)
    body = f"""
<section class="wrap narrow">
  <div class="section-head"><p class="eyebrow">Say hello</p><h1 class="script">Contact</h1>
  <p class="lead">Send us the painting's name or number and we'll share the price, availability and delivery details.</p></div>
  <div class="contacts">{rows}</div>
</section>"""
    return layout(f"Contact | {SITE['name']}", body, active="contact.html")


def pay(has_qr):
    options = "".join(f'<option value="{a["no"]:02d}">No. {a["no"]:02d} · {e(a["title"])}</option>' for a in ART)
    if SITE["upi_id"] or SITE["razorpay_link"]:
        upi = ""
        if SITE["upi_id"]:
            upi = f"""
    <div class="paybox">
      <h3>Pay by UPI</h3>
      <p class="muted">GPay, PhonePe, Paytm or any UPI app.</p>
      {'<img class="qr" src="images/upi_qr.png" alt="UPI QR code">' if has_qr else ''}
      <p>UPI ID: <strong>{e(SITE['upi_id'])}</strong></p>
      <a class="btn" id="upiBtn" href="#">Open UPI app</a>
      <p class="muted small">The button works on phones. On a computer, scan the QR code instead.</p>
    </div>"""
        card_box = ""
        if SITE["razorpay_link"]:
            card_box = f"""
    <div class="paybox">
      <h3>Pay by card, UPI or netbanking</h3>
      <p class="muted">Secure checkout by Razorpay.</p>
      <a class="btn" href="{e(SITE['razorpay_link'])}" target="_blank" rel="noopener">Pay with Razorpay</a>
    </div>"""
        methods = f'<div class="paygrid">{upi}{card_box}</div>'
    else:
        methods = f"""<div class="paybox"><h3>Online payment is coming soon</h3>
      <p>For now, <a href="{wa_link('Hi Zeen Arts! I would like to pay for a painting.')}" target="_blank" rel="noopener">message us on WhatsApp</a>
      and we'll send you the payment details.</p></div>"""
    body = f"""
<section class="wrap narrow">
  <div class="section-head"><p class="eyebrow">Secure payment</p><h1 class="script">Pay for your artwork</h1>
  <p class="lead">Pricing is shared on request. Once we've agreed the price on WhatsApp or Instagram, pay here.</p></div>
  <form class="payform" onsubmit="return false">
    <label>Artwork<select id="art">{options}</select></label>
    <label>Agreed amount (₹)<input id="amt" type="number" min="1" step="1" inputmode="numeric" placeholder="Amount we agreed"></label>
  </form>
  {methods}
  <div class="paybox note">
    <h3>After paying</h3>
    <p>Send us a screenshot of the payment on WhatsApp so we can confirm and arrange delivery.</p>
    <a class="btn ghost" id="confirmBtn" href="#" target="_blank" rel="noopener">Send payment confirmation</a>
  </div>
</section>
<script>
(function () {{
  var upiId = {SITE['upi_id']!r}, art = document.getElementById('art'), amt = document.getElementById('amt');
  var q = new URLSearchParams(location.search).get('art');
  if (q) art.value = q;
  function update() {{
    var label = art.options[art.selectedIndex].text, a = parseInt(amt.value, 10);
    var upi = document.getElementById('upiBtn');
    if (upi && upiId) {{
      var u = 'upi://pay?pa=' + encodeURIComponent(upiId) + '&pn=Zeen%20Arts&cu=INR&tn=' + encodeURIComponent(label);
      if (a > 0) u += '&am=' + a;
      upi.href = u;
    }}
    var msg = 'Hi Zeen Arts! I have paid' + (a > 0 ? ' Rs. ' + a : '') + ' for ' + label + '. Sharing the screenshot.';
    document.getElementById('confirmBtn').href = 'https://wa.me/{SITE['whatsapp']}?text=' + encodeURIComponent(msg);
  }}
  art.addEventListener('change', update); amt.addEventListener('input', update); update();
}})();
</script>"""
    return layout(f"Pay | {SITE['name']}", body, active="pay.html")


# ----------------------------------------------------------------------------- css
def css():
    g, gd, o, c, ink = (f"rgb{BRAND[k]}" for k in ("green", "green_dark", "orange", "cream", "ink"))
    return f"""@font-face{{font-family:Script;src:url(fonts/Allura-Regular.ttf)}}
@font-face{{font-family:Vibes;src:url(fonts/GreatVibes-Regular.ttf)}}
@font-face{{font-family:Mont;src:url(fonts/Montserrat-400.ttf);font-weight:400}}
@font-face{{font-family:Mont;src:url(fonts/Montserrat-600.ttf);font-weight:600}}
@font-face{{font-family:Mont;src:url(fonts/Montserrat-700.ttf);font-weight:700}}
:root{{--g:{g};--gd:{gd};--o:{o};--c:{c};--ink:{ink};--muted:rgb(120,112,98)}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;min-height:100vh;display:flex;flex-direction:column;font-family:Mont,system-ui,sans-serif;color:var(--ink);background:var(--c) url(images/paper.jpg);line-height:1.7}}
img{{max-width:100%;height:auto;display:block}}
a{{color:var(--gd)}}
.script{{font-family:Script,cursive;font-weight:400;color:var(--g);line-height:1.1;margin:.1em 0}}
.vibes{{font-family:Vibes,cursive;font-weight:400;color:var(--gd)}}
h1.script{{font-size:clamp(2.8rem,7vw,4.6rem)}}
h2.script{{font-size:clamp(2.2rem,5vw,3.4rem)}}
.eyebrow{{color:var(--o);font-weight:600;letter-spacing:.25em;text-transform:uppercase;font-size:.75rem;margin:0}}
.lead{{font-size:1.05rem;max-width:40rem;margin:.6rem auto}}
.muted{{color:var(--muted)}} .small{{font-size:.8rem}} .center{{text-align:center}}
.wrap{{max-width:1180px;margin:0 auto;padding:3rem 1.25rem}}
.narrow{{max-width:760px}}
.section-head{{text-align:center;margin-bottom:2rem}}
.top{{position:sticky;top:0;z-index:10;display:flex;align-items:center;justify-content:space-between;padding:.6rem 1.25rem;background:rgba(251,242,228,.94);backdrop-filter:blur(6px);border-bottom:1px solid rgba(95,101,63,.15)}}
.brand{{display:flex;align-items:center;gap:.6rem;text-decoration:none;font-family:Script,cursive;font-size:2rem;color:var(--g)}}
.brand img{{height:44px;width:auto}}
.top nav{{display:flex;gap:1.6rem}}
.top nav a{{text-decoration:none;font-weight:600;font-size:.85rem;letter-spacing:.08em;text-transform:uppercase;color:var(--ink)}}
.top nav a.active,.top nav a:hover{{color:var(--o)}}
#menu,.burger{{display:none}}
.btn{{display:inline-block;background:var(--o);color:#fff;text-decoration:none;font-weight:600;padding:.8rem 1.5rem;border-radius:999px;border:2px solid var(--o);margin:.3rem;transition:.2s}}
.btn:hover{{background:var(--gd);border-color:var(--gd)}}
.btn.ghost{{background:transparent;color:var(--gd);border-color:var(--g)}}
.btn.ghost:hover{{background:var(--g);color:#fff}}
.hero{{text-align:center;padding:4rem 1.25rem 3rem}}
.hero-logo{{width:220px;margin:0 auto 1rem}}
.hero h1{{font-size:clamp(3.2rem,9vw,6rem)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:1.6rem}}
.card{{text-decoration:none;color:inherit;background:rgba(255,255,255,.55);border-radius:14px;overflow:hidden;box-shadow:0 6px 20px rgba(62,58,50,.08);transition:.25s}}
.card:hover{{transform:translateY(-4px);box-shadow:0 12px 30px rgba(62,58,50,.16)}}
.thumb{{aspect-ratio:4/5;background:#eee6d8;display:flex;align-items:center;justify-content:center;padding:1rem}}
.thumb img{{max-height:100%;object-fit:contain;box-shadow:0 4px 12px rgba(0,0,0,.18)}}
.meta{{padding:.9rem 1.1rem 1.2rem}}
.meta h3{{font-family:Script,cursive;font-weight:400;font-size:1.9rem;color:var(--g);margin:0;line-height:1.2}}
.no{{color:var(--o);font-size:.7rem;font-weight:600;letter-spacing:.2em;text-transform:uppercase}}
.size{{font-weight:600;font-size:.9rem}}
.band{{background:rgba(95,101,63,.08)}}
.steps{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:2rem;text-align:center}}
.steps span{{display:inline-flex;width:44px;height:44px;border-radius:50%;background:var(--o);color:#fff;font-weight:700;align-items:center;justify-content:center}}
.steps h3{{margin:.6rem 0 .2rem;color:var(--gd)}}
.art{{display:grid;grid-template-columns:1.1fr 1fr;gap:3rem;align-items:start}}
.art-img>img{{box-shadow:0 14px 40px rgba(0,0,0,.25);margin:0 auto;max-height:80vh;width:auto}}
.panels{{display:flex;gap:.6rem;margin-top:1rem;justify-content:center}}
.panels img{{height:110px;width:auto;box-shadow:0 3px 10px rgba(0,0,0,.2)}}
.art-info .size{{font-size:1.15rem;margin:.4rem 0 0}}
.price{{display:inline-block;color:var(--o);font-weight:600;border:1.5px solid var(--o);border-radius:999px;padding:.2rem .9rem;font-size:.85rem}}
.story{{font-size:1rem}}
.mock{{display:grid;grid-template-columns:1fr 2fr;gap:2rem;align-items:center}}
.mock h2{{font-size:clamp(2.2rem,4vw,3.2rem);margin:0;line-height:1.25}}
.mock img{{border-radius:6px;box-shadow:0 10px 30px rgba(0,0,0,.18)}}
.pager{{display:flex;justify-content:space-between;gap:1rem;padding-top:0;font-weight:600;font-size:.9rem}}
.pager a{{text-decoration:none}}
.contacts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}}
.contact{{display:flex;flex-direction:column;padding:1.2rem 1.4rem;border-radius:14px;background:rgba(255,255,255,.6);text-decoration:none;color:var(--ink);box-shadow:0 4px 16px rgba(62,58,50,.08)}}
.contact strong{{color:var(--o);letter-spacing:.1em;text-transform:uppercase;font-size:.8rem}}
.payform{{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-bottom:1.5rem}}
.payform label{{display:flex;flex-direction:column;font-weight:600;font-size:.85rem;gap:.35rem}}
.payform select,.payform input{{font:inherit;padding:.7rem .8rem;border:1.5px solid rgba(95,101,63,.35);border-radius:10px;background:#fffdf8}}
.paygrid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:1rem}}
.paybox{{background:rgba(255,255,255,.65);border-radius:14px;padding:1.4rem;text-align:center;box-shadow:0 4px 16px rgba(62,58,50,.08);margin-bottom:1rem}}
.paybox h3{{margin:0 0 .3rem;color:var(--gd)}}
.qr{{width:200px;margin:.8rem auto}}
main{{flex:1}}
footer{{text-align:center;padding:2.5rem 1rem;background:var(--gd);color:#f2ead8}}
footer .script{{color:#f2ead8;font-size:2.4rem}}
footer .socials{{display:flex;gap:1.4rem;justify-content:center;flex-wrap:wrap;margin:.6rem 0}}
footer a{{color:#ffd9b0;font-weight:600;text-decoration:none}}
footer p{{font-size:.8rem;opacity:.8;margin:0}}
@media (max-width:820px){{
 .burger{{display:flex;flex-direction:column;gap:5px;cursor:pointer;padding:.5rem}}
 .burger i{{width:24px;height:2px;background:var(--ink)}}
 .top nav{{display:none;position:absolute;top:100%;left:0;right:0;flex-direction:column;gap:0;background:var(--c);border-bottom:1px solid rgba(95,101,63,.2)}}
 .top nav a{{padding:.9rem 1.25rem}}
 #menu:checked~nav{{display:flex}}
 .art,.mock{{grid-template-columns:1fr;gap:1.5rem}}
 .payform{{grid-template-columns:1fr}}
 .wrap{{padding:2rem 1rem}}
}}
"""


# ----------------------------------------------------------------------------- main
def main():
    for sub in ("art", "fonts", "images"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    for f in ("Allura-Regular.ttf", "GreatVibes-Regular.ttf", "Montserrat-400.ttf",
              "Montserrat-600.ttf", "Montserrat-700.ttf"):
        shutil.copy2(FONTS / f, OUT / "fonts" / f)
    info = build_images()
    has_qr = build_upi_qr()
    (OUT / "style.css").write_text(css(), encoding="utf-8")
    pages = {"index.html": home(), "gallery.html": gallery(), "about.html": about(),
             "contact.html": contact(), "pay.html": pay(has_qr)}
    for a in ART:
        pages[page_url(a)] = art_page(a, info)
    # Old page addresses that were renamed: keep them working with a redirect.
    legacy = {"art/05-boho-reverie.html": 5}
    for old, no in legacy.items():
        target = page_url(next(a for a in ART if a["no"] == no)).split("/")[-1]
        pages[old] = (f'<!doctype html><meta charset="utf-8"><title>Redirecting…</title>'
                      f'<meta http-equiv="refresh" content="0; url={target}">'
                      f'<link rel="canonical" href="{target}"><a href="{target}">Continue</a>')
    for name, content in pages.items():
        (OUT / name).write_text(content, encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    print(f"wrote {len(pages)} pages to {OUT}")


if __name__ == "__main__":
    main()
