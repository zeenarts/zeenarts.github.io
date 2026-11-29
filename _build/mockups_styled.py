"""Styled room mockups (reference: warm, sunlit lounge with a framed statement piece).
Wall, chair and accents are colour-matched to each painting. Front-on wall, so no angle mismatch.
Output: _build/mockups_styled/smock_NN.jpg, 1600x1200 (4:3)."""
import sys, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from config import ART, BUILD, PROC

OUT = BUILD / "mockups_styled"
OUT.mkdir(exist_ok=True)
SS = 2
W, H = 1600 * SS, 1200 * SS
RNG = np.random.default_rng(7)


# ---------- colour helpers ----------
def palette(img, k=5):
    a = np.asarray(img.convert("RGB").resize((64, 64)), float).reshape(-1, 3) / 255
    c = a[RNG.choice(len(a), k, replace=False)]
    for _ in range(12):
        lab = ((a[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([a[lab == i].mean(0) if (lab == i).any() else c[i] for i in range(k)])
    cnt = np.bincount(lab, minlength=k)
    return c, cnt, a.mean(0)


def hls(rgb):
    return colorsys.rgb_to_hls(*rgb)


def from_hls(h, l, s):
    return np.array(colorsys.hls_to_rgb(h % 1, min(max(l, 0), 1), min(max(s, 0), 1)))


def scheme(imgs):
    cols, cnt, mean = palette(imgs[0])
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    dom = cols[cnt.argmax()]
    sat = np.array([hls(c)[2] * (0.25 < hls(c)[1] < 0.8) for c in cols])
    accent = cols[(sat * np.sqrt(cnt)).argmax()]
    ha, la, sa = hls(accent)
    hd, ld, sd = hls(dom)
    dark = lum(mean) < 0.33
    if dark:  # moody room for dark paintings
        wall = from_hls(hd if sd > 0.12 else ha, 0.24, 0.22 if sd > 0.12 else 0.12)
        floor = np.array([0.30, 0.22, 0.16])
    else:
        warm = np.array([0.90, 0.85, 0.77])
        tint = from_hls(hd if sd > 0.15 else ha, 0.80, 0.30)
        wall = warm * 0.72 + tint * 0.28
        floor = np.array([0.74, 0.63, 0.50])
    chair = from_hls(ha, 0.50 if not dark else 0.42, max(0.45, min(sa, 0.7)))
    frame = np.array([0.72, 0.56, 0.30]) if not dark else np.array([0.08, 0.07, 0.06])
    return dict(wall=wall, floor=floor, chair=chair, frame=frame, dark=dark)


# ---------- drawing helpers ----------
class _Filled:
    """ImageDraw proxy whose shapes are filled (255) unless told otherwise."""
    def __init__(self, d):
        self.d = d
    def __getattr__(self, name):
        fn = getattr(self.d, name)
        def call(*a, **k):
            if name in ("rectangle", "rounded_rectangle", "ellipse", "polygon"):
                k.setdefault("fill", 255)
            elif name == "line":
                k.setdefault("fill", 255)
            return fn(*a, **k)
        return call


def mask(draw_fn, blur=0):
    m = Image.new("L", (W, H), 0)
    draw_fn(_Filled(ImageDraw.Draw(m)))
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(m, float)[..., None] / 255


def put(canvas, m, color):
    canvas[:] = canvas * (1 - m) + np.asarray(color, float) * m


def shade(canvas, m, factor):
    canvas[:] = canvas * (1 - m * (1 - factor))


def noise(scale, amp, shape=(H, W)):
    n = RNG.normal(0, 1, (max(2, shape[0] // scale), max(2, shape[1] // scale)))
    n = Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).resize((shape[1], shape[0]), Image.BICUBIC)
    n = np.asarray(n, float) / 128 - 1
    return n[..., None] * amp


def gradient_y(y0, y1, a, b):
    t = np.clip((np.arange(H)[:, None, None] - y0) / max(1, y1 - y0), 0, 1)
    return a + (b - a) * t


# ---------- scene ----------
def render(a):
    imgs = [Image.open(p).convert("RGB") for p in sorted(PROC.glob(f"art_{a['no']:02d}*.jpg"))]
    sc = scheme(imgs)
    wall, floor_c, chair_c, frame_c, dark = sc["wall"], sc["floor"], sc["chair"], sc["frame"], sc["dark"]
    img = np.ones((H, W, 3)) * wall
    floor_y = int(H * 0.80)

    # wall: plaster texture + soft vertical falloff
    img *= 1 + noise(60, 0.025) + noise(8, 0.012)
    img *= gradient_y(0, floor_y, 0.92, 1.04)

    # floor + baseboard
    fl = mask(lambda d: d.rectangle((0, floor_y, W, H)))
    put(img, fl, floor_c)
    planks = (np.sin(np.arange(H)[:, None, None] * 0.05) * 0.02)
    img[floor_y:] *= (gradient_y(floor_y, H, 0.95, 0.78)[floor_y:] + planks[floor_y:] + noise(6, 0.03)[floor_y:])
    put(img, mask(lambda d: d.rectangle((0, floor_y - int(0.018 * H), W, floor_y))), wall * 1.05)
    put(img, mask(lambda d: d.line((0, floor_y - int(0.018 * H), W, floor_y - int(0.018 * H)), fill=255, width=3 * SS)), wall * 0.8)

    # rug
    rug = mask(lambda d: d.polygon([(0.10 * W, 0.86 * H), (0.80 * W, 0.86 * H), (0.98 * W, H), (-0.05 * W, H)]), blur=2)
    rug_c = np.array([0.86, 0.80, 0.70]) if not dark else np.array([0.45, 0.40, 0.34])
    put(img, rug, rug_c)
    img[:] = img * (1 + rug * (noise(3, 0.06) + noise(14, 0.03)))

    # ---- artwork sizing (statement size, scaled by real size) ----
    w_in, h_in = a["size"]
    n = len(imgs)
    gap = 1.6
    set_w, set_h = n * w_in + (n - 1) * gap, h_in
    big = max(set_w, set_h)
    frac_h = 0.26 + 0.19 * min(1.0, big / 30)          # 4" ~ 0.28 H, 30"+ ~ 0.45 H
    ph = frac_h * H
    ppi = ph / set_h
    if set_w * ppi > 0.40 * W:                          # stay clear of chair and side table
        ppi = 0.40 * W / set_w
    pw_tot, ph = set_w * ppi, set_h * ppi
    cx = 0.545 * W
    top = 0.53 * H - ph
    left = cx - pw_tot / 2
    fw = max(6 * SS, 0.012 * ph)  # frame width

    # sunbeam from the right window: lighter diagonal band with leaf shadows
    beam = mask(lambda d: d.polygon([(0.62 * W, 0), (1.05 * W, 0), (0.70 * W, H), (0.20 * W, H)]), blur=60 * SS)
    leaves = Image.new("L", (W, H), 0)
    ld = ImageDraw.Draw(leaves)
    for _ in range(70):
        x, y = RNG.uniform(0.45, 1.0) * W, RNG.uniform(0.15, 0.95) * H
        r = RNG.uniform(0.012, 0.035) * W
        ld.ellipse((x - r, y - r * 0.45, x + r, y + r * 0.45), fill=255)
    leaves = np.asarray(leaves.rotate(-25, center=(0.8 * W, 0.5 * H)).filter(ImageFilter.GaussianBlur(10 * SS)), float)[..., None] / 255
    sun = np.array([1.0, 0.86, 0.62])
    strength = 0.30 if not dark else 0.22
    img[:] = img * (1 + beam * strength * sun * (1 - 0.6 * leaves))

    # artwork shadow on wall
    sh = mask(lambda d: [d.rectangle((left + k * (w_in + gap) * ppi - fw + 0.012 * ph, top - fw + 0.03 * ph,
                                      left + k * (w_in + gap) * ppi + w_in * ppi + fw + 0.03 * ph, top + ph + fw + 0.05 * ph))
                         for k in range(n)], blur=0.03 * ph + 8)
    shade(img, sh, 0.62)

    # picture light glow on wall + fixture
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.exp(-(((xx - cx) / (0.42 * pw_tot + 0.1 * W)) ** 2 + ((yy - (top - 0.02 * H)) / (0.22 * H)) ** 2))[..., None]
    img[:] = img * (1 + glow * 0.28 * np.array([1.0, 0.85, 0.6]))
    bar_w = min(0.5 * pw_tot, 0.30 * W)
    by = top - fw - 0.045 * H
    put(img, mask(lambda d: d.rounded_rectangle((cx - bar_w / 2, by, cx + bar_w / 2, by + 0.014 * H), radius=6 * SS)), [0.55, 0.42, 0.22])
    put(img, mask(lambda d: d.rectangle((cx - 4 * SS, by + 0.014 * H, cx + 4 * SS, top - fw))), [0.45, 0.34, 0.18])
    put(img, mask(lambda d: d.line((cx - bar_w / 2 + 6 * SS, by + 0.014 * H, cx + bar_w / 2 - 6 * SS, by + 0.014 * H), fill=255, width=3 * SS)), [1.0, 0.93, 0.75])

    # frames + canvases
    for k, im in enumerate(imgs):
        x0 = left + k * (w_in + gap) * ppi
        x1, y1 = x0 + w_in * ppi, top + ph
        put(img, mask(lambda d: d.rectangle((x0 - fw, top - fw, x1 + fw, y1 + fw))), frame_c)
        # bevel highlight on frame
        put(img, mask(lambda d: d.line((x0 - fw, top - fw, x1 + fw, top - fw), fill=255, width=max(2, int(fw * 0.25)))),
            np.minimum(frame_c * 1.5 + 0.1, 1))
        put(img, mask(lambda d: d.rectangle((x0 - 2, top - 2, x1 + 2, y1 + 2))), frame_c * 0.35)  # floater gap
        cw, ch = int(round(x1 - x0)), int(round(ph))
        art = np.asarray(im.resize((cw, ch), Image.LANCZOS), float) / 255
        # light falloff from picture light (top brighter) + warm cast
        t = np.linspace(0, 1, ch)[:, None, None]
        art = art * (1.08 - 0.16 * t) * np.array([1.03, 1.0, 0.94])
        if dark:
            art *= 0.95
        X0, Y0 = int(round(x0)), int(round(top))
        img[Y0:Y0 + ch, X0:X0 + cw] = np.clip(art, 0, 1)

    # ---- armchair (left), colour-matched ----
    cx0, cx1 = 0.04 * W, 0.37 * W
    cy0, cy1 = 0.57 * H, 0.90 * H
    put(img, mask(lambda d: d.ellipse((cx0 - 0.02 * W, cy1 - 0.035 * H, cx1 + 0.03 * W, cy1 + 0.03 * H)), blur=18 * SS), [0, 0, 0])
    img[:] = img  # keep
    contact = mask(lambda d: d.ellipse((cx0, cy1 - 0.02 * H, cx1 + 0.02 * W, cy1 + 0.025 * H)), blur=22 * SS)
    shade(img, contact, 0.55)
    legs = mask(lambda d: [d.polygon([(x, cy1 - 0.02 * H), (x + 0.012 * W, cy1 - 0.02 * H), (x + 0.004 * W + dx, cy1 + 0.035 * H), (x + dx, cy1 + 0.035 * H)])
                           for x, dx in ((cx0 + 0.04 * W, -0.006 * W), (cx1 - 0.06 * W, 0.006 * W))])
    put(img, legs, [0.12, 0.09, 0.07])
    back = mask(lambda d: d.rounded_rectangle((cx0 + 0.03 * W, cy0, cx1 - 0.03 * W, cy0 + 0.22 * H), radius=int(0.06 * W)), blur=2)
    put(img, back, chair_c * 0.82)
    pillow = mask(lambda d: d.rounded_rectangle((cx0 + 0.08 * W, cy0 + 0.05 * H, cx1 - 0.09 * W, cy0 + 0.17 * H), radius=int(0.03 * W)), blur=2)
    put(img, pillow, chair_c * 1.02)
    seat = mask(lambda d: d.rounded_rectangle((cx0 + 0.04 * W, cy0 + 0.17 * H, cx1 - 0.04 * W, cy1 - 0.04 * H), radius=int(0.03 * W)), blur=2)
    put(img, seat, chair_c * 0.95)
    arms = mask(lambda d: [d.rounded_rectangle((x0, cy0 + 0.10 * H, x0 + 0.07 * W, cy1 - 0.02 * H), radius=int(0.03 * W))
                           for x0 in (cx0, cx1 - 0.07 * W)], blur=2)
    put(img, arms, chair_c * 0.9)
    for part in (back, pillow, seat, arms):
        pm = Image.fromarray((part[..., 0] * 255).astype(np.uint8))
        inner = np.asarray(pm.filter(ImageFilter.GaussianBlur(22 * SS)), float)[..., None] / 255
        rim = np.clip(part - inner, 0, 1) * 1.6
        shifted = np.asarray(pm.transform(pm.size, Image.AFFINE, (1, 0, 0, 0, 1, -14 * SS)).filter(ImageFilter.GaussianBlur(10 * SS)), float)[..., None] / 255
        top_hl = np.clip(part - shifted, 0, 1)
        img[:] = img * (1 - 0.45 * rim) + top_hl * 0.18
    chair_m = np.clip(back + pillow + seat + arms, 0, 1)
    sh_x = np.linspace(0.85, 1.12, W)[None, :, None]   # lit from the window side
    img[:] = img * (1 - chair_m) + img * chair_m * sh_x * gradient_y(cy0, cy1, 1.05, 0.82)
    img[:] = img * (1 + chair_m * noise(3, 0.035))  # velvet grain

    # ---- fluted side table (right) with vase + dried flowers ----
    tx0, tx1, ty0, ty1 = 0.73 * W, 0.90 * W, 0.67 * H, 0.89 * H
    shade(img, mask(lambda d: d.ellipse((tx0 - 0.01 * W, ty1 - 0.02 * H, tx1 + 0.03 * W, ty1 + 0.025 * H)), blur=16 * SS), 0.55)
    tb = np.array([0.18, 0.13, 0.10])
    put(img, mask(lambda d: d.rectangle((tx0, ty0, tx1, ty1))), tb)
    flutes = (np.sin((np.arange(W)[None, :, None] - tx0) / (0.008 * W) * np.pi) * 0.25 + 0.95)
    tm = mask(lambda d: d.rectangle((tx0, ty0, tx1, ty1)))
    img[:] = img * (1 - tm) + img * tm * flutes * np.linspace(0.8, 1.2, W)[None, :, None]
    put(img, mask(lambda d: d.ellipse((tx0 - 0.005 * W, ty0 - 0.015 * H, tx1 + 0.005 * W, ty0 + 0.015 * H))), tb * 1.6)
    vx = 0.79 * W
    put(img, mask(lambda d: d.ellipse((vx - 0.03 * W, ty0 - 0.085 * H, vx + 0.03 * W, ty0 + 0.005 * H)), blur=2), [0.10, 0.08, 0.07])
    put(img, mask(lambda d: d.ellipse((vx - 0.012 * W, ty0 - 0.08 * H, vx - 0.002 * W, ty0 - 0.05 * H)), blur=6), [0.35, 0.30, 0.26])
    stems = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(stems)
    blooms = []
    for _ in range(40):
        ex, ey = vx + RNG.uniform(-0.06, 0.06) * W, ty0 - RNG.uniform(0.11, 0.17) * H
        sd.line((vx + RNG.uniform(-0.01, 0.01) * W, ty0 - 0.08 * H, ex, ey), fill=170, width=2 * SS)
        blooms.append((ex, ey))
    put(img, np.asarray(stems, float)[..., None] / 255, [0.45, 0.38, 0.28])
    put(img, mask(lambda d: [d.ellipse((x - r, y - r, x + r, y + r)) for x, y in blooms for r in [RNG.uniform(4, 9) * SS]
                             for _ in [0]] + [d.ellipse((x + dx - 4 * SS, y + dy - 4 * SS, x + dx + 4 * SS, y + dy + 4 * SS))
                                              for x, y in blooms for dx, dy in RNG.uniform(-14, 14, (3, 2)) * SS], blur=1),
        [0.96, 0.93, 0.86])
    # small book stack
    put(img, mask(lambda d: d.rectangle((0.83 * W, ty0 - 0.025 * H, 0.885 * W, ty0 - 0.005 * H))), chair_c * 0.7)
    put(img, mask(lambda d: d.rectangle((0.835 * W, ty0 - 0.04 * H, 0.88 * W, ty0 - 0.025 * H))), [0.85, 0.80, 0.70])

    # ---- plant at the right edge: shaded leaves with midribs ----
    green = np.array([0.22, 0.36, 0.17]) if not dark else np.array([0.12, 0.22, 0.10])
    spots = [(0.985, 0.40, 0.065, 35), (0.95, 0.50, 0.055, -20), (1.0, 0.58, 0.075, 15), (0.935, 0.33, 0.045, -45),
             (0.99, 0.69, 0.065, 30), (0.965, 0.27, 0.045, 60), (1.0, 0.47, 0.055, -60), (0.925, 0.61, 0.045, 10)]
    for x, y, r, ang in spots:
        lw, lh = int(r * W * 2.6), int(r * W * 1.1)
        leaf = Image.new("L", (lw, lh), 0)
        ImageDraw.Draw(leaf).ellipse((0, 0, lw - 1, lh - 1), fill=255)
        rib = Image.new("L", (lw, lh), 0)
        ImageDraw.Draw(rib).line((int(lw * 0.04), lh // 2, int(lw * 0.96), lh // 2), fill=255, width=max(2, lh // 40))
        tone = Image.fromarray((np.tile(np.linspace(120, 255, lh)[:, None], (1, lw))).astype(np.uint8))
        leaf, rib, tone = (im.rotate(ang, expand=True, resample=Image.BICUBIC) for im in (leaf, rib, tone))
        px0, py0 = int(x * W - leaf.width / 2), int(y * H - leaf.height / 2)
        sx0, sy0 = max(0, px0), max(0, py0)
        sx1, sy1 = min(W, px0 + leaf.width), min(H, py0 + leaf.height)
        if sx1 <= sx0 or sy1 <= sy0:
            continue
        crop = (sx0 - px0, sy0 - py0, sx1 - px0, sy1 - py0)
        lm = np.asarray(leaf.filter(ImageFilter.GaussianBlur(2 * SS)).crop(crop), float)[..., None] / 255
        tm_ = np.asarray(tone.crop(crop), float)[..., None] / 255
        rm = np.asarray(rib.crop(crop), float)[..., None] / 255 * lm
        reg = img[sy0:sy1, sx0:sx1]
        col = green * (0.7 + 0.5 * tm_) * RNG.uniform(0.85, 1.15)
        reg[:] = reg * (1 - lm) + col * lm
        reg[:] = reg * (1 - rm * 0.5) + rm * 0.5 * np.minimum(green * 1.8, 1)

    # ---- grade: warm, gentle vignette, grain ----
    img = img * np.array([1.03, 0.99, 0.92])
    vig = 1 - 0.28 * (((xx - W / 2) / (W / 1.6)) ** 2 + ((yy - H / 2) / (H / 1.4)) ** 2)[..., None]
    img = img * np.clip(vig, 0.6, 1)
    img = np.clip(img + RNG.normal(0, 0.008, img.shape), 0, 1)
    out = Image.fromarray((img * 255).astype(np.uint8)).resize((W // SS, H // SS), Image.LANCZOS)
    return out


if __name__ == "__main__":
    only = {int(x) for x in sys.argv[1:]}
    for a in ART:
        if only and a["no"] not in only:
            continue
        render(a).save(OUT / f"smock_{a['no']:02d}.jpg", quality=90)
        print(f"{a['no']:02d} {a['title']}")
