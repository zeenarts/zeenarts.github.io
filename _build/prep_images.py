"""Crop, perspective-correct, proportion-match, upscale and enhance each artwork."""
import sys
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
from config import ART, PROC, src

PROC.mkdir(exist_ok=True)
LONG_SIDE = 2400        # px on the long side of each canvas (≈450 dpi at catalog size)
STRETCH_TOL = 0.10      # aspect mismatch tolerated by stretching (perspective correction)
DEFAULT_TRIM = 1.0      # % shaved off every edge after warping, removes stray background slivers
def trim(im, t):
    """t = (top, right, bottom, left) in % of the warped canvas."""
    tp, rp, bp, lp = t
    W, H = im.size
    return im.crop((round(W * lp / 100), round(H * tp / 100), round(W * (1 - rp / 100)), round(H * (1 - bp / 100))))
def apply_patches(im, patches):
    """Clone-stamp: copy src box (x0,y0,x1,y1 %) to dst top-left (x,y %) with a feathered edge."""
    from PIL import ImageDraw
    W, H = im.size
    for (x0, y0, x1, y1), (dx, dy) in patches:
        box = (round(x0 * W / 100), round(y0 * H / 100), round(x1 * W / 100), round(y1 * H / 100))
        piece = im.crop(box)
        f = max(4, min(piece.size) // 10)
        mask = Image.new("L", piece.size, 0)
        ImageDraw.Draw(mask).rectangle((f, f, piece.width - f, piece.height - f), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(f / 2))
        im.paste(piece, (round(dx * W / 100), round(dy * H / 100)), mask)
    return im


def warp(im, quad):
    """Bilinear quad -> rectangle at roughly native resolution. quad = [TL, TR, BR, BL] in %."""
    W, H = im.size
    (tlx, tly), (trx, try_), (brx, bry), (blx, bly) = [(x * W / 100, y * H / 100) for x, y in quad]
    w = ((trx - tlx) + (brx - blx)) / 2
    h = ((bly - tly) + (bry - try_)) / 2
    data = (tlx, tly, blx, bly, brx, bry, trx, try_)
    return im.transform((round(w), round(h)), Image.QUAD, data, resample=Image.BICUBIC)


def fit_aspect(im, target, force_stretch=False):
    """Match target aspect (w/h). Small mismatch -> stretch, larger -> centre crop."""
    m = im.width / im.height
    if force_stretch or abs(m / target - 1) <= STRETCH_TOL:
        return im, "stretch"
    if m > target:  # too wide -> crop width
        nw = round(im.height * target)
        x0 = (im.width - nw) // 2
        return im.crop((x0, 0, x0 + nw, im.height)), f"crop-w {m:.3f}->{target:.3f}"
    nh = round(im.width / target)
    y0 = (im.height - nh) // 2
    return im.crop((0, y0, im.width, y0 + nh)), f"crop-h {m:.3f}->{target:.3f}"


def finish(im, w_in, h_in):
    """Resize to print resolution with the exact canvas proportions, then enhance."""
    if w_in >= h_in:
        size = (LONG_SIDE, round(LONG_SIDE * h_in / w_in))
    else:
        size = (round(LONG_SIDE * w_in / h_in), LONG_SIDE)
    scale = max(size[0] / im.width, size[1] / im.height)
    im = im.resize(size, Image.LANCZOS)
    im = ImageOps.autocontrast(im, cutoff=0.3, preserve_tone=True)
    im = ImageEnhance.Contrast(im).enhance(1.04)
    im = ImageEnhance.Color(im).enhance(1.06)
    # stronger sharpening when we upscaled a lot
    pct = 70 if scale > 2 else 50
    im = im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=pct, threshold=2))
    return im


def process(a):
    im = ImageOps.exif_transpose(Image.open(src(a["src"]))).convert("RGB")
    if a.get("patches"):
        im = apply_patches(im, a["patches"])
    w_in, h_in = a["size"]
    d = (DEFAULT_TRIM,) * 4
    trims = a.get("trim", d)
    def trim_for(k):
        t = trims[k] if isinstance(trims[0], (tuple, list)) else trims
        return tuple(t)
    notes = []
    outs = []
    if a.get("panels_layout") == "stacked_rotate":
        n = a["n_panels"]
        strip = warp(im, a["quad"])
        # before rotation the strip is h_in wide and n*w_in tall
        strip, how = fit_aspect(strip, h_in / (n * w_in))
        notes.append(how)
        strip = strip.rotate(a["rotate"], expand=True)
        pw = strip.width / n
        for k in range(n):
            outs.append(strip.crop((round(k * pw), 0, round((k + 1) * pw), strip.height)))
    elif "panels" in a:
        rot = a.get("rotate", 0)
        for k, q in enumerate(a["panels"]):
            p = warp(im, q)
            rot = a["rotates"][k] if "rotates" in a else a.get("rotate", 0)
            if rot:
                p = p.rotate(rot, expand=True)
            p = trim(p, trim_for(k))
            p, how = fit_aspect(p, w_in / h_in, a.get("fit") == "stretch")
            notes.append(how)
            outs.append(p)
    else:
        p, how = fit_aspect(trim(warp(im, a["quad"]), trim_for(0)), w_in / h_in)
        notes.append(how)
        outs.append(p)

    paths = []
    for k, p in enumerate(outs, 1):
        p = finish(p, w_in, h_in)
        suffix = f"_p{k}" if len(outs) > 1 else ""
        path = PROC / f"art_{a['no']:02d}{suffix}.jpg"
        p.save(path, quality=93, subsampling=0, dpi=(300, 300))
        paths.append(path)
    print(f"{a['no']:02d} {a['title']:<24} {len(outs)} panel(s)  {', '.join(notes)}")
    return paths


if __name__ == "__main__":
    only = {int(x) for x in sys.argv[1:]}
    for a in ART:
        if not only or a["no"] in only:
            process(a)
