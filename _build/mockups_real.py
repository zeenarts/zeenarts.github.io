"""Realistic wall mockups: gently toned paintings in floating frames hung in real room photos.

Pipeline for each piece:
  1. tone()        slight contrast / colour lift so the paintings look less flat
  2. make_framed() canvas floating inside a thin frame (visible gap), true size at the room's pixels-per-inch
  3. place()       remove the room's original picture, add soft contact + ambient wall shadows,
                   match the room's white balance and grain, hang at a sensible height

Usage:  .venv/bin/python mockups_real.py preview      # writes ../Mockup Preview/
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from config import ART, BUILD, ROOT

PROC = BUILD / "processed"
ROOMS = BUILD / "rooms"
OUT = ROOT / "Mockup Preview"

# ------------------------------------------------------------------------------ rooms
# ppi  = pixels per real inch at the wall plane, measured from furniture of known size.
# remove = fractional rect (x0, y0, x1, y1) of an existing picture to paint out.
# ref  = y (fraction) of the furniture line the art hangs above; drop_in = gap above it.
# crop_bottom = lowest y shown in the final image; max_w / max_h = largest art group (inches) that fits.
ROOM = {  # all photos: Unsplash (free to use), blank wall above the furniture, nothing painted out
    "sofa_white":   dict(file="n10.jpg", ppi=19.0, remove=None, cx=0.37, ref=0.46, drop_in=8.0, crop_bottom=0.80, min_h=0.55),
    "console_oak":  dict(file="n11.jpg", ppi=21.0, remove=None, cx=0.235, ref=0.63, drop_in=10.0, crop_bottom=0.85, min_h=0.50,
                         stand_ref=0.632),
    "sofa_cream":   dict(file="n12.jpg", ppi=23.0, remove=None, cx=0.30, ref=0.55, drop_in=8.0, crop_bottom=0.85, min_h=0.55),
    "sofa_concrete": dict(file="n13.jpg", ppi=15.0, remove=None, cx=0.49, ref=0.52, drop_in=8.0, crop_bottom=0.90, min_h=0.55),
    "sofa_green":   dict(file="n16.jpg", ppi=14.0, remove=None, cx=0.565, ref=0.53, drop_in=8.0, crop_bottom=0.86, min_h=0.50),
    "sofa_cord":    dict(file="n27.jpg", ppi=26.0, remove=None, cx=0.50, ref=0.45, drop_in=6.0, crop_bottom=0.80, min_h=0.55),
    "bench_gallery": dict(file="n29.jpg", ppi=11.8, remove=None, cx=0.50, ref=0.69, drop_in=9.0, crop_bottom=0.93, min_h=0.55),
    "chairs_concrete": dict(file="n30.jpg", ppi=12.0, remove=None, cx=0.515, ref=0.52, drop_in=8.0, crop_bottom=0.95, min_h=0.60),
    "bed_wood":     dict(file="n34.jpg", ppi=16.0, remove=None, cx=0.68, ref=0.45, drop_in=8.0, crop_bottom=0.80, min_h=0.55, x_max=0.95),
    "bed_dark":     dict(file="n36.jpg", ppi=12.0, remove=None, cx=0.485, ref=0.67, drop_in=9.0, crop_bottom=0.95, min_h=0.60),
    "wall_peach":   dict(file="n39.jpg", ppi=15.0, remove=None, cx=0.55, ref=0.72, drop_in=14.0, crop_bottom=0.92, min_h=0.60, x_max=0.995),
    "chair_blue":   dict(file="n40.jpg", ppi=16.0, remove=None, cx=0.33, ref=0.48, drop_in=9.0, crop_bottom=0.88, min_h=0.55),
    "chair_wing":   dict(file="n41.jpg", ppi=15.5, remove=None, cx=0.70, ref=0.37, drop_in=6.0, crop_bottom=0.92, min_h=0.60),
    "shelf_black":  dict(file="n43.jpg", ppi=27.0, remove=None, cx=0.48, ref=0.655, drop_in=6.0, crop_bottom=0.75, min_h=0.50,
                         stand_ref=0.657),
    "cabinet_white": dict(file="n45.jpg", ppi=29.0, remove=None, cx=0.64, ref=0.71, drop_in=17.0, crop_bottom=0.86, min_h=0.45,
                          stand_ref=0.712),
}

# painting no -> (room, stand on furniture?, horizontal centre override)
PLAN = {
    1: ("sofa_white", False, None),   2: ("sofa_concrete", False, None), 3: ("sofa_green", False, None),
    4: ("console_oak", False, None),  5: ("bench_gallery", False, None), 6: ("sofa_white", False, None),
    7: ("sofa_green", False, None),   8: ("shelf_black", True, 0.715),   9: ("cabinet_white", True, 0.65),
    10: ("sofa_cord", False, 0.30),  11: ("wall_peach", False, None),   12: ("chairs_concrete", False, None),
    13: ("console_oak", False, None), 14: ("sofa_cream", False, None),   15: ("sofa_cream", False, None),
    16: ("cabinet_white", True, 0.63), 17: ("shelf_black", True, 0.725), 18: ("console_oak", True, 0.095),
    19: ("sofa_cord", False, None),   20: ("cabinet_white", True, 0.655),   21: ("chair_blue", False, None),
    22: ("chair_blue", False, None),  23: ("chair_wing", False, None),   24: ("shelf_black", False, None),
    25: ("wall_peach", False, None),  26: ("bench_gallery", False, None), 27: ("sofa_cord", False, None),
    28: ("bed_wood", False, None),    29: ("bed_dark", False, None),     30: ("bed_wood", False, None),
}

FRAMES = {  # frame face colour, face width (in), gap between canvas and frame (in)
    "black": dict(color=(30, 28, 26), fw=0.55, gap=0.30, wood=False),
    "oak": dict(color=(201, 164, 118), fw=0.60, gap=0.30, wood=True),
    "white": dict(color=(243, 240, 234), fw=0.55, gap=0.30, wood=False),
    "none": None,
}


# ------------------------------------------------------------------------------ tone
def tone(img, strength=1.0):
    """Slight, natural-looking lift: partial auto-levels, gentle S-curve, a touch of colour + clarity."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    lo, hi = np.percentile(a, 0.4), np.percentile(a, 99.6)
    lev = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1)
    a = a * (1 - 0.55 * strength) + lev * 0.55 * strength
    s = a * a * (3 - 2 * a)                       # smoothstep S-curve
    a = a * (1 - 0.25 * strength) + s * 0.25 * strength
    lum = (a * np.array([0.299, 0.587, 0.114], dtype=np.float32)).sum(axis=2, keepdims=True)
    a = lum + (a - lum) * (1 + 0.14 * strength)   # saturation
    a[..., 0] *= 1 + 0.012 * strength             # barely-there warmth
    a[..., 2] *= 1 - 0.012 * strength
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=int(35 * strength), threshold=2))


# ------------------------------------------------------------------------------ frame
def _wood(h, w, base, rng):
    g = rng.normal(0, 1, (h, 1)).astype(np.float32)
    g = np.repeat(g, w, axis=1)
    g = np.asarray(Image.fromarray(((g - g.min()) / (g.max() - g.min()) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0
    arr = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    return arr * (0.93 + 0.14 * g[..., None])


def frame_dims(w_in, h_in, style):
    """(face width, gap) in inches; slimmer for small pieces so a 4x6 doesn't get a chunky frame."""
    f = FRAMES[style]
    k = min(1.0, max(0.55, min(w_in, h_in) / 14.0))
    return f["fw"] * k, f["gap"] * k


def make_framed(art, w_in, h_in, ppi, style="black", seed=1):
    """Return (RGB array, alpha array) of a floating-framed canvas at true size."""
    W, H = max(8, int(round(w_in * ppi))), max(8, int(round(h_in * ppi)))
    canvas = np.asarray(art.convert("RGB").resize((W, H), Image.LANCZOS), dtype=np.float32)
    if style == "none":                         # gallery-wrapped canvas straight on the wall
        rgb = canvas.copy()
        e = max(2, int(0.06 * ppi))
        rgb[:e] *= 0.97
        rgb[:, -e:] *= 0.9
        rgb[-e:] *= 0.92
        return rgb, np.ones((H, W), np.float32)
    f = FRAMES[style]
    fwi, gpi = frame_dims(w_in, h_in, style)
    fw, gp = max(3, int(fwi * ppi)), max(3, int(gpi * ppi))
    tw, th = W + 2 * (gp + fw), H + 2 * (gp + fw)
    rng = np.random.default_rng(seed)
    # frame face
    if f["wood"]:
        face = _wood(th, tw, f["color"], rng)
    else:
        face = np.ones((th, tw, 3), np.float32) * np.array(f["color"], np.float32)
    # bevel: lit top/left, shaded bottom/right
    yy, xx = np.mgrid[0:th, 0:tw]
    b = max(1, fw // 4)
    face[(yy < b) | (xx < b)] *= 1.07
    face[(yy >= th - b) | (xx >= tw - b)] *= 0.86
    # inner gap: dark, with the canvas casting a soft shadow into it
    gx0, gy0 = fw, fw
    gx1, gy1 = tw - fw, th - fw
    gapcol = np.array([46, 41, 38], np.float32)
    face[gy0:gy1, gx0:gx1] = gapcol
    # inner lip of the frame (shadowed edge)
    lip = max(1, fw // 5)
    face[gy0:gy0 + lip, gx0:gx1] *= 0.6
    face[gy0:gy1, gx0:gx0 + lip] *= 0.7
    # canvas drop shadow inside the gap
    sh = np.zeros((th, tw), np.float32)
    cx0, cy0 = fw + gp, fw + gp
    sh[cy0 + int(0.04 * ppi):cy0 + H + int(0.04 * ppi), cx0 + int(0.03 * ppi):cx0 + W + int(0.03 * ppi)] = 1
    sh = np.asarray(Image.fromarray((sh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(1, 0.05 * ppi))),
                    np.float32) / 255.0
    inner = np.zeros((th, tw), bool)
    inner[gy0:gy1, gx0:gx1] = True
    face[inner] *= (1 - 0.5 * sh[inner])[:, None]
    # canvas on top, with thin edge falloff
    c = canvas.copy()
    e = max(2, int(0.05 * ppi))
    c[:e] *= 1.02
    c[:, :e] *= 1.01
    c[-e:] *= 0.9
    c[:, -e:] *= 0.92
    face[cy0:cy0 + H, cx0:cx0 + W] = c
    return face, np.ones((th, tw), np.float32)


# ------------------------------------------------------------------------------ room helpers
def _fill_rect(room, rects, donor=None):
    """Paint out rectangle(s) by fitting a smooth surface to the wall around them. If a donor rect (a clean
    patch of the same wall) is given, its fine texture is tiled in so the wall keeps its real grain."""
    import cv2
    if isinstance(rects[0], (int, float)):
        rects = [rects]
    H, W = room.shape[:2]
    out = room.copy()
    # one smooth surface fitted to everything around the union of the rects
    xs0 = min(int(r[0] * W) for r in rects); ys0 = min(int(r[1] * H) for r in rects)
    xs1 = max(int(r[2] * W) for r in rects); ys1 = max(int(r[3] * H) for r in rects)
    ring = 70
    gy, gx = np.mgrid[max(0, ys0 - ring):min(H, ys1 + ring), max(0, xs0 - ring):min(W, xs1 + ring)]
    inside = np.zeros(gx.shape, bool)
    for r in rects:
        inside |= (gx >= int(r[0] * W)) & (gx < int(r[2] * W)) & (gy >= int(r[1] * H)) & (gy < int(r[3] * H))
    ox, oy = gx[~inside].astype(np.float64), gy[~inside].astype(np.float64)
    step = max(1, len(ox) // 50000)
    ox, oy = ox[::step], oy[::step]
    def basis(x, y):
        x, y = (x - W / 2) / W, (y - H / 2) / H
        return np.stack([np.ones_like(x), x, y, x * y, x * x, y * y, x * x * y, x * y * y], axis=1)
    A = basis(ox, oy)
    V = room[oy.astype(int), ox.astype(int)].astype(np.float64)          # samples x 3
    keep = np.ones(len(ox), bool)
    for _ in range(4):                                                   # robust fit: drop outlier pixels
        C = [np.linalg.lstsq(A[keep], V[keep, ch], rcond=None)[0] for ch in range(3)]
        R = np.stack([V[:, ch] - A @ C[ch] for ch in range(3)], axis=1)
        mag = np.abs(R).sum(axis=1)
        keep = mag < max(2.2 * np.median(mag[keep]), 6.0)
    coefs = C
    resid = [R[keep, ch].std() for ch in range(3)]
    tex = None
    if donor:
        dx0, dy0, dx1, dy1 = int(donor[0] * W), int(donor[1] * H), int(donor[2] * W), int(donor[3] * H)
        d = room[dy0:dy1, dx0:dx1].astype(np.float32)
        lo = cv2.GaussianBlur(d, (0, 0), 30)
        hf = d - lo
        hf = np.concatenate([hf, hf[:, ::-1]], axis=1)       # mirror-tile so seams vanish
        hf = np.concatenate([hf, hf[::-1]], axis=0)
        reps = (int(np.ceil(H / hf.shape[0])) + 1, int(np.ceil(W / hf.shape[1])) + 1)
        tex = np.tile(hf, (reps[0], reps[1], 1))[:H, :W]
    mask = np.zeros((H, W), np.uint8)
    for r in rects:
        x0, y0, x1, y1 = int(r[0] * W), int(r[1] * H), int(r[2] * W), int(r[3] * H)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        G = basis(xx.ravel().astype(np.float64), yy.ravel().astype(np.float64))
        for ch in range(3):
            fill = (G @ coefs[ch]).reshape(y1 - y0, x1 - x0)
            if tex is not None:
                fill = fill + tex[y0:y1, x0:x1, ch]
            else:
                fill = fill + np.random.default_rng(ch).normal(0, resid[ch] * 0.9, fill.shape)
            out[y0:y1, x0:x1, ch] = np.clip(fill, 0, 255).astype(room.dtype)
        mask[y0:y1, x0:x1] = 255
    # seamless-clone style correction: spread the colour mismatch found just outside the patch smoothly inside it
    ys, xs = np.where(mask > 0)
    pad = 24
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
    x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + pad)
    inside = mask[y0:y1, x0:x1] > 0
    ring = cv2.dilate(inside.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool) & ~inside
    D = room[y0:y1, x0:x1].astype(np.float32) - out[y0:y1, x0:x1].astype(np.float32)
    q = np.clip(D * 3 + 128, 0, 255).astype(np.uint8)
    q[~ring & ~inside] = 128
    k = 4
    small = lambda a: cv2.resize(a, (a.shape[1] // k, a.shape[0] // k), interpolation=cv2.INTER_AREA)
    qs, ins = small(q), (small(inside.astype(np.uint8) * 255) > 127).astype(np.uint8) * 255
    qs = cv2.inpaint(qs, ins, 7, cv2.INPAINT_TELEA)
    corr = (cv2.resize(qs, (q.shape[1], q.shape[0]), interpolation=cv2.INTER_CUBIC).astype(np.float32) - 128) / 3
    corr = cv2.GaussianBlur(corr, (0, 0), 6)
    patch = out[y0:y1, x0:x1].astype(np.float32)
    patch[inside] += corr[inside]
    out[y0:y1, x0:x1] = np.clip(patch, 0, 255).astype(room.dtype)
    m = Image.fromarray(mask).filter(ImageFilter.GaussianBlur(9))
    return np.asarray(Image.composite(Image.fromarray(out), Image.fromarray(room), m))


def _blur_mask(mask, sigma):
    return np.asarray(Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(sigma)), np.float32) / 255.0


def hang(room_arr, pieces, ppi, light=(-0.7, -1.0)):
    """pieces: list of (rgb, alpha, cx_px, top_px). Composites with shadows + white-balance + grain."""
    H, W = room_arr.shape[:2]
    out = room_arr.astype(np.float32)
    sx, sy = -light[0], -light[1]                 # shadow falls away from the light
    # shadows first
    soft = np.zeros((H, W), np.float32)
    tight = np.zeros((H, W), np.float32)
    for rgb, al, cx, top in pieces:
        h, w = al.shape
        x0, y0 = int(cx - w / 2), int(top)
        for layer, dx, dy in ((soft, 0.30 * sx, 0.42 * sy), (tight, 0.04 * sx, 0.07 * sy)):
            xa, ya = x0 + int(dx * ppi), y0 + int(dy * ppi)
            xs0, ys0, xs1, ys1 = max(0, xa), max(0, ya), min(W, xa + w), min(H, ya + h)
            if xs1 > xs0 and ys1 > ys0:
                layer[ys0:ys1, xs0:xs1] = 1
    soft = _blur_mask(soft, 0.55 * ppi) * 0.30
    tight = _blur_mask(tight, 0.07 * ppi) * 0.38
    shade = 1 - np.clip(soft + tight, 0, 0.6)
    out *= shade[..., None]
    # artwork
    for rgb, al, cx, top in pieces:
        h, w = al.shape
        x0, y0 = int(cx - w / 2), int(top)
        # white balance / exposure from the wall just beside the piece
        wy0, wy1 = max(0, y0 - int(2 * ppi)), min(H, y0 + h + int(2 * ppi))
        wx0, wx1 = max(0, x0 - int(4 * ppi)), min(W, x0 + w + int(4 * ppi))
        patch = room_arr[wy0:wy1, wx0:wx1].reshape(-1, 3).astype(np.float32)
        wall = np.percentile(patch, 80, axis=0)
        wb = wall / max(wall.mean(), 1)
        wb = 1 + (wb - 1) * 0.5                       # half-strength colour cast
        exposure = 0.93 + 0.07 * (wall.mean() / 255.0)
        # soft light gradient from the window side
        gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
        grad = 1 + 0.045 * (((-light[0]) * (-(gx / w - .5)) + (-light[1]) * (-(gy / h - .5))))
        piece = np.clip(rgb * wb * exposure * grad[..., None], 0, 255)
        piece = np.asarray(Image.fromarray(piece.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), np.float32)
        grain = np.random.default_rng(7).normal(0, 1.4, (h, w, 1)).astype(np.float32)
        piece = np.clip(piece + grain, 0, 255)
        xs0, ys0, xs1, ys1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        sub = piece[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
        a = al[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0, None]
        out[ys0:ys1, xs0:xs1] = out[ys0:ys1, xs0:xs1] * (1 - a) + sub * a
    return np.clip(out, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------------------ scenes
_room_cache = {}


def _room(key):
    if key not in _room_cache:
        cfg = ROOM[key]
        arr = np.asarray(Image.open(ROOMS / cfg["file"]).convert("RGB"))
        if cfg.get("remove"):
            arr = _fill_rect(arr, cfg["remove"], cfg.get("donor"))
        _room_cache[key] = arr
    return _room_cache[key]


def load_art(no, tone_strength=1.0):
    a = next(x for x in ART if x["no"] == no)
    files = sorted(PROC.glob(f"art_{no:02d}_p*.jpg")) or [PROC / f"art_{no:02d}.jpg"]
    return a, [tone(Image.open(f).convert("RGB"), tone_strength) for f in files]


def group_size(a, gap_in=1.6, style="oak"):
    """Total width / height in inches of the framed group."""
    w0, h0 = a["size"]
    fwi, gpi = frame_dims(w0, h0, style)
    pad = 2 * (fwi + gpi)
    n = len(a["panels"]) if "panels" in a else a.get("n_panels", 1)
    w, h = a["size"]
    return n * (w + pad) + (n - 1) * gap_in, h + pad


def is_small(a):
    n = len(a["panels"]) if "panels" in a else a.get("n_panels", 1)
    return n == 1 and a["size"][0] * a["size"][1] <= 80


def brightness(no):
    im = Image.open(PROC / (f"art_{no:02d}.jpg" if (PROC / f"art_{no:02d}.jpg").exists() else f"art_{no:02d}_p1.jpg")).convert("L")
    im.thumbnail((64, 64))
    return float(np.asarray(im).mean())


def assign_rooms():
    """Hand-picked room for every painting (see PLAN): size fits, wall colour suits the art, no room used more than 3 times."""
    return {no: (r, st, "small" if is_small(next(a for a in ART if a["no"] == no)) else "") for no, (r, st, _) in PLAN.items()}


def cx_for(no, plan=None):
    return PLAN[no][2]


def scene(no, room_key, stand=False, style="oak", tone_strength=1.0, out_w=1800, gap_in=1.6, cx=None):
    a, imgs = load_art(no, tone_strength)
    cfg = ROOM[room_key]
    room = _room(room_key)
    H, W = room.shape[:2]
    ppi = cfg["ppi"]
    w_in, h_in = a["size"]
    framed = [make_framed(im, w_in, h_in, ppi, style, seed=i + 1) for i, im in enumerate(imgs)]
    gap = int(gap_in * ppi)
    total_w = sum(f[1].shape[1] for f in framed) + gap * (len(framed) - 1)
    tallest = max(f[1].shape[0] for f in framed)
    if stand:
        bottom = cfg.get("stand_ref", cfg["ref"]) * H - 0.15 * ppi
        center = W * (cx if cx is not None else cfg.get("stand_cx", cfg["cx"]))
    else:
        bottom = cfg["ref"] * H - cfg["drop_in"] * ppi
        center = W * (cx if cx is not None else cfg["cx"])
    top = max(int(0.02 * H), bottom - tallest)
    pieces, x = [], center - total_w / 2
    for rgb, al in framed:
        h, w = al.shape
        pieces.append((rgb, al, x + w / 2, top + (tallest - h) / 2))
        x += w + gap
    img = Image.fromarray(hang(room, pieces, ppi))
    # crop: from just above the art down to the furniture line, 3:2 or taller, centred on the art
    small = is_small(a)
    ref_used = cfg.get("stand_ref", cfg["ref"]) if stand else cfg["ref"]
    y1 = min(cfg["crop_bottom"], ref_used + 0.10) * H if (small and stand) else cfg["crop_bottom"] * H
    need = (y1 - top) * 1.16
    ch = max(need, (0.36 if (small and stand) else cfg["min_h"]) * H)
    xmax = W * cfg.get("x_max", 1.0)
    cw = min(xmax, 1.5 * ch)
    if cw >= xmax:
        ch = max(ch, xmax / 1.5)
    x0 = min(max(center - cw / 2, 0), xmax - cw)
    y0 = y1 - ch
    if y0 < 0:
        y0, y1 = 0, ch
    img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))
    return img.resize((out_w, int(out_w * img.height / img.width)), Image.LANCZOS)


# ------------------------------------------------------------------------------ framed web images
def framed_piece(no, style="oak", max_px=1100, tone_strength=1.0, gap_in=1.6):
    """Transparent PNG-style RGBA: the painting in its floating frame with a soft shadow, ready for the website."""
    a, imgs = load_art(no, tone_strength)
    w_in, h_in = a["size"]
    gw, gh = group_size(a, gap_in, style)
    ppi = (max_px / 1.12) / max(gw, gh)
    framed = [make_framed(im, w_in, h_in, ppi, style, seed=i + 1) for i, im in enumerate(imgs)]
    gap = int(gap_in * ppi)
    tw = sum(f[1].shape[1] for f in framed) + gap * (len(framed) - 1)
    th = max(f[1].shape[0] for f in framed)
    pad = int(0.9 * ppi * 1.0) + 24
    W, H = tw + 2 * pad, th + 2 * pad
    shadow = np.zeros((H, W), np.float32)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x = pad
    for rgb, al in framed:
        h, w = al.shape
        y = pad + (th - h) // 2
        shadow[y + int(0.42 * ppi):y + h + int(0.42 * ppi), x + int(0.20 * ppi):x + w + int(0.20 * ppi)] = 1
        piece = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
        layer.alpha_composite(piece, (x, y))
        x += w + gap
    soft = _blur_mask(shadow, 0.55 * ppi) * 0.38
    tight = np.zeros_like(shadow)
    x = pad
    for rgb, al in framed:
        h, w = al.shape
        y = pad + (th - h) // 2
        tight[y + int(0.07 * ppi):y + h + int(0.07 * ppi), x + int(0.03 * ppi):x + w + int(0.03 * ppi)] = 1
        x += w + gap
    tight = _blur_mask(tight, 0.08 * ppi) * 0.35
    sh_a = np.clip(soft + tight, 0, 0.7)
    sh = np.zeros((H, W, 4), np.uint8)
    sh[..., :3] = (35, 28, 22)
    sh[..., 3] = (sh_a * 255).astype(np.uint8)
    out = Image.fromarray(sh, "RGBA")
    out.alpha_composite(layer)
    return out


# ------------------------------------------------------------------------------ build for the website
def build_web(out_dir=None, only=None):
    out_dir = Path(out_dir or BUILD / "web_assets")
    out_dir.mkdir(parents=True, exist_ok=True)
    plan = assign_rooms()
    for a in ART:
        no = a["no"]
        if only and no not in only:
            continue
        k = f"{no:02d}"
        room, stand, _ = plan[no]
        scene(no, room, stand=stand, cx=cx_for(no, plan)).save(out_dir / f"mock_{k}.jpg", quality=88, optimize=True, progressive=True)
        fp = framed_piece(no)
        fp.save(out_dir / f"framed_{k}.webp", quality=88, method=4)
        th = fp.copy()
        th.thumbnail((700, 700), Image.LANCZOS)
        th.save(out_dir / f"framed_thumb_{k}.webp", quality=84, method=4)
        print(k, a["title"], "->", room, "(stand)" if stand else "", flush=True)
    return plan


def plain_wall(w=1800, h=1000, seed=3):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.array([232, 224, 212], np.float32)
    light = 1.03 - 0.07 * (xx / w * 0.6 + yy / h * 0.4)
    arr = base[None, None] * light[..., None] + rng.normal(0, 1.3, (h, w, 1))
    return np.clip(arr, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    if sys.argv[1:2] == ["web"]:
        build_web(only={int(x) for x in sys.argv[2:]} or None)
    elif sys.argv[1:2] == ["plan"]:
        for no, v in sorted(assign_rooms().items()):
            print(no, v)
