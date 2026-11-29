"""Photo-realistic room mockups: composite each processed artwork into a real (CC0) room photo
at true scale, with wall clean-up, lighting/tint matching, canvas depth and a soft shadow.

Room photos live in _build/rooms/ (CC0, from StockSnap and Unsplash via Wikimedia Commons; see
rooms/sources.tsv). Output: _build/mockups_photo/pmock_NN.jpg at 1600x1200 (4:3).

Scene geometry is in % of the room photo:
  s       wall scale, % of photo width per inch at the wall plane
  at      (cx, y, anchor) placement of the artwork (or set); anchor = bottom | center
  erase   boxes (x0, y0, x1, y1) of existing wall art to paint out before hanging ours
  crop    (x0, y0, x1) of the 4:3 window shown in the catalogue (y1 follows from 4:3)
  light   overall exposure of the artwork in that room (1 = bright daylight)
  lean    True when the piece leans on a surface instead of hanging
"""
import sys
import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
from config import ART, BUILD, PROC

ROOMS = BUILD / "rooms"
OUT = BUILD / "mockups_photo"
OUT.mkdir(exist_ok=True)
OUT_W, OUT_H = 1600, 1200
GAP_IN = 2.0  # spacing between panels of a set

SCENES = {
    1: dict(room="c10", s=0.875, at=(50, 45, "bottom"), erase=[(36.5, 19.5, 63.5, 46.5)], crop=(8, 5, 92)),
    2: dict(room="ss21", s=0.383, at=(52.8, 28, "center"), erase=[(47, 18.5, 58.5, 37.5)], crop=(15, 0, 90), light=0.9),
    3: dict(room="ss148", s=0.857, at=(40, 27.5, "top"), erase=[(18, 17, 63, 51)], crop=(5, 23.5, 72.5)),
    4: dict(room="ss143", s=1.05, at=(27.5, 45, "bottom"), crop=(5, 20, 75), light=0.9),
    5: dict(room="ss147", s=0.6, at=(69, 48.5, "bottom"), crop=(12, 0, 100), light=0.85),
    6: dict(room="ss115", s=0.78, at=(25, 41, "center"), crop=(0, 0, 88.8), light=0.8),
    7: dict(room="ss102", s=0.533, at=(41, 44, "bottom"), erase=[(25, 13.5, 55.5, 45.5)], crop=(2, 0, 90), light=0.85),
    8: dict(room="ss152", s=1.3, at=(62, 92.5, "bottom"), crop=(35, 30, 92), lean=True),
    9: dict(room="ss105", s=1.0, at=(76, 28, "center"), crop=(38, 5, 100), light=0.95),
    10: dict(room="ss69", s=3.5, at=(15, 93, "bottom"), crop=(0, 0, 79.9), lean=True),
    11: dict(room="ss109", s=0.73, at=(68, 43, "bottom"), crop=(20, 0, 100), light=0.9),
    12: dict(room="ss153", s=0.51, at=(40, 35, "bottom"), crop=(5, 0, 85), light=0.8),
    13: dict(room="c106", s=0.96, at=(51.5, 18.5, "center"), erase=[(43.5, 5, 60, 35)], crop=(15, 0, 85)),
    14: dict(room="ss107", s=0.93, at=(66, 31, "bottom"), crop=(25, 0, 100)),
    15: dict(room="ss78", s=1.1, at=(52, 47, "bottom"), crop=(8, 4, 96.8)),
    16: dict(room="c72", s=1.67, at=(65, 38, "center"), crop=(0, 24, 100)),
    17: dict(room="ss142", s=1.0, at=(60, 62, "center"), crop=(25, 19, 95)),
    18: dict(room="ss93", s=0.9, at=(75, 50.5, "bottom"), crop=(15, 5, 95), lean=True, light=0.85),
    19: dict(room="c10", s=0.875, at=(87.5, 66.3, "bottom"), erase=[(38.8, 21, 62, 45)], crop=(58, 30, 100), lean=True),
    20: dict(room="ss124", s=2.1, at=(80, 64.5, "bottom"), crop=(20, 0, 100), lean=True, light=0.85),
    21: dict(room="ss75", s=2.3, at=(37, 36, "bottom"), crop=(0, 0, 88.9), light=0.88),
    22: dict(room="ss63", s=1.0, at=(42, 47, "bottom"), crop=(0, 0, 100), light=0.85),
    23: dict(room="ss30", s=0.53, at=(47.5, 20, "center"), erase=[(36.5, 7, 58.5, 33)], crop=(6, 0, 94.3)),
    24: dict(room="ss89", s=0.61, at=(50.5, 50, "bottom"), erase=[(42, 20.5, 59, 53.5)], crop=(10, 0, 95)),
    25: dict(room="ss6", s=1.2, at=(53, 44, "bottom"), crop=(0, 0, 88.2), light=0.7),
    26: dict(room="ss52", s=0.5, at=(81, 56, "bottom"), erase=[(65, 33, 78.5, 55), (80, 31, 98, 58)],
             crop=(30, 8, 100), light=0.75),
    27: dict(room="ss67", s=0.76, at=(60, 37, "bottom"), erase=[(50.5, 0, 70.5, 35.5)], crop=(6, 0, 94.3), light=0.95),
    28: dict(room="c3", s=0.83, at=(49.5, 47, "bottom"), erase=[(38.5, 3.5, 60.5, 48.5)], crop=(10, 2, 90)),
    30: dict(room="ss147", s=0.55, at=(69, 50, "bottom"), crop=(12, 0, 100), light=0.85),
    29: dict(room="c10", s=0.875, at=(50, 47, "bottom"), erase=[(36.5, 19.5, 63.5, 46.5)], crop=(8, 0, 92)),
}


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def fill_wall(arr, box, all_boxes):
    """Paint out a rectangle: fit a smooth quadratic surface to the surrounding wall and add back
    texture sampled from an adjacent patch, with feathered edges."""
    H, W, _ = arr.shape
    x0, y0, x1, y1 = [int(round(v)) for v in (box[0] * W / 100, box[1] * H / 100, box[2] * W / 100, box[3] * H / 100)]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    bw, bh = x1 - x0, y1 - y0
    m = max(8, int(0.2 * max(bw, bh)))
    rx0, ry0, rx1, ry1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
    yy, xx = np.mgrid[ry0:ry1, rx0:rx1]
    ring = np.ones(yy.shape, bool)
    ring[(yy >= y0) & (yy < y1) & (xx >= x0) & (xx < x1)] = False
    for b in all_boxes:  # never sample other artworks
        bx0, by0, bx1, by1 = b[0] * W / 100, b[1] * H / 100, b[2] * W / 100, b[3] * H / 100
        ring[(yy >= by0) & (yy < by1) & (xx >= bx0) & (xx < bx1)] = False
    px, py = xx[ring].astype(float), yy[ring].astype(float)
    cx, cy, sc = (x0 + x1) / 2, (y0 + y1) / 2, max(bw, bh)
    u, v = (px - cx) / sc, (py - cy) / sc
    A = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], 1)
    vals = arr[ry0:ry1, rx0:rx1][ring].astype(float)
    keep = np.ones(len(vals), bool)
    for _ in range(3):  # robust fit: drop furniture/edges that are not wall
        coef, *_ = np.linalg.lstsq(A[keep], vals[keep], rcond=None)
        res = np.abs(vals - A @ coef).sum(1)
        keep = res < max(6.0, 2.0 * np.median(res[keep]))
    gy, gx = np.mgrid[y0:y1, x0:x1]
    gu, gv = (gx - cx) / sc, (gy - cy) / sc
    G = np.stack([np.ones_like(gu), gu, gv, gu * gu, gu * gv, gv * gv], -1).astype(float)
    smooth = G @ coef
    # texture: grain matched to the surrounding wall (high-pass std of the ring), lightly blurred
    ringimg = arr[ry0:ry1, rx0:rx1].astype(float)
    low = np.asarray(Image.fromarray(arr[ry0:ry1, rx0:rx1]).filter(ImageFilter.GaussianBlur(3)), float)
    hp = (ringimg - low)[ring][keep]
    sd = float(np.clip(np.median(np.abs(hp)) * 1.4826, 0.5, 14.0))
    rng = np.random.default_rng(int(x0 * 7 + y0))
    nz = rng.normal(0, 1, (bh, bw))
    nz = np.asarray(Image.fromarray(((nz * 40) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), float)
    nz = (nz - nz.mean()) / max(1e-3, nz.std()) * sd
    tex = np.repeat(nz[..., None], 3, -1)
    fill = np.clip(smooth + tex, 0, 255)
    # the box is fully replaced; a feathered band just outside it blends fill into the wall
    f = max(4, int(0.08 * min(bw, bh)))
    ex0, ey0, ex1, ey1 = max(0, x0 - f), max(0, y0 - f), min(W, x1 + f), min(H, y1 + f)
    gy, gx = np.mgrid[ey0:ey1, ex0:ex1]
    gu, gv = (gx - cx) / sc, (gy - cy) / sc
    G = np.stack([np.ones_like(gu), gu, gv, gu * gu, gu * gv, gv * gv], -1).astype(float)
    big = np.clip(G @ coef, 0, 255)
    big[y0 - ey0:y1 - ey0, x0 - ex0:x1 - ex0] = fill
    dx = np.minimum(gx - ex0, ex1 - 1 - gx)
    dy = np.minimum(gy - ey0, ey1 - 1 - gy)
    alpha = np.clip(np.minimum(dx, dy) / f, 0, 1)[..., None]
    region = arr[ey0:ey1, ex0:ex1].astype(float)
    arr[ey0:ey1, ex0:ex1] = (big * alpha + region * (1 - alpha)).astype(np.uint8)
    return arr


def art_images(a):
    return [Image.open(p).convert("RGB") for p in sorted(PROC.glob(f"art_{a['no']:02d}*.jpg"))]


def composite(a, sc):
    room = ImageOps.exif_transpose(Image.open(ROOMS / f"{sc['room']}.jpg")).convert("RGB")
    W, H = room.size
    arr = np.asarray(room).copy()
    for b in sc.get("erase", []):
        arr = fill_wall(arr, b, sc.get("erase", []))
    base = Image.fromarray(arr)
    ppi = sc["s"] * W / 100  # px per inch on the wall
    w_in, h_in = a["size"]
    panels = art_images(a)
    n = len(panels)
    set_w = n * w_in + (n - 1) * GAP_IN
    pw, ph = round(w_in * ppi), round(h_in * ppi)
    tw = round(set_w * ppi)
    cx, y, anchor = sc["at"]
    cxp = cx * W / 100
    if anchor == "bottom":
        top = y * H / 100 - ph
    elif anchor == "top":
        top = y * H / 100
    else:
        top = y * H / 100 - ph / 2
    left = cxp - tw / 2
    rects = [(round(left + k * (w_in + GAP_IN) * ppi), round(top)) for k in range(n)]

    # lighting: local wall brightness variation + overall exposure + wall colour cast
    L = lum(np.asarray(base, float))
    x0, y0 = int(max(0, left - 0.3 * tw)), int(max(0, top - 0.3 * ph))
    x1, y1 = int(min(W, left + 1.3 * tw)), int(min(H, top + 1.3 * ph))
    ringc = np.asarray(base, float)[y0:y1, x0:x1].reshape(-1, 3)
    wall = np.median(ringc, 0)
    tint = (wall / max(1.0, wall.mean())) ** 0.35
    light = sc.get("light", 1.0)
    lightmap = Image.fromarray(np.clip(L, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(4, ph / 3)))
    lm = np.asarray(lightmap, float)

    shadow = Image.new("L", (W, H), 0)
    out = base.copy()
    depth = max(1, round(0.12 * ppi))  # visible sliver of the 1.5" gallery wrap
    for (rx, ry), p in zip(rects, panels):
        im = p.resize((pw, ph), Image.LANCZOS)
        if ppi * w_in < 600:  # match photo softness when the room is low-res
            im = im.filter(ImageFilter.GaussianBlur(0.35))
        ia = np.asarray(im, float)
        local = lm[max(0, ry):max(0, ry) + ph, max(0, rx):max(0, rx) + pw]
        if local.shape[:2] == (ph, pw):
            rel = (local / max(1.0, local.mean())) ** 0.5
            ia = ia * rel[..., None]
        ia = ia * tint * light
        # canvas edges: darker right/bottom sides, faint top highlight
        ia[:, -depth:] *= 0.62
        ia[-depth:, :] *= 0.55
        ia[:max(1, depth // 2), :] = ia[:max(1, depth // 2), :] * 0.9 + 255 * 0.1 * light
        im = Image.fromarray(np.clip(ia, 0, 255).astype(np.uint8))
        out.paste(im, (rx, ry))
        # shadow footprint
        if sc.get("lean"):
            sx, sy = rx + round(0.25 * ppi), ry + round(0.15 * ppi)
            shadow.paste(150, (sx, sy, sx + pw, sy + ph))
            shadow.paste(230, (rx - round(0.1 * ppi), ry + ph - round(0.15 * ppi), rx + pw + round(0.4 * ppi), ry + ph + round(0.12 * ppi)))
        else:
            sx, sy = rx + round(0.35 * ppi), ry + round(0.7 * ppi)
            shadow.paste(120, (sx, sy, sx + pw, sy + ph))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(2, 0.9 * ppi)))
    sh = np.asarray(shadow, float)[..., None] / 255
    o = np.asarray(out, float)
    b = np.asarray(base, float)
    # shadow darkens only the wall/surface around the art, never the art itself
    artmask = np.zeros((H, W, 1))
    for (rx, ry) in rects:
        artmask[max(0, ry):ry + ph, max(0, rx):rx + pw] = 1
    shaded = b * (1 - 0.55 * sh)
    o = o * artmask + shaded * (1 - artmask)
    out = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))

    # crop the 4:3 window
    cx0, cy0, cx1 = sc["crop"]
    X0, X1 = cx0 * W / 100, cx1 * W / 100
    ch = (X1 - X0) * 3 / 4
    Y0 = cy0 * H / 100
    Y0 = min(Y0, H - ch)
    win = out.crop((round(X0), round(max(0, Y0)), round(X1), round(max(0, Y0) + ch)))
    win = win.resize((OUT_W, OUT_H), Image.LANCZOS)
    if win.width > (X1 - X0) * 1.3:  # upscaled -> restore a little crispness
        win = win.filter(ImageFilter.UnsharpMask(radius=1.6, percent=45, threshold=2))
    return win


if __name__ == "__main__":
    only = {int(x) for x in sys.argv[1:]}
    for a in ART:
        if only and a["no"] not in only:
            continue
        im = composite(a, SCENES[a["no"]])
        im.save(OUT / f"pmock_{a['no']:02d}.jpg", quality=90, subsampling=0)
        print(f"{a['no']:02d} {a['title']:<24} -> {SCENES[a['no']]['room']}")
