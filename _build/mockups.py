"""Render a true-to-scale interior mockup for every artwork.

Everything is laid out in inches and converted with a per-scene pixels-per-inch,
so paintings appear at their real size next to standard furniture.
"""
import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from config import ART, PROC, MOCK

MOCK.mkdir(exist_ok=True)
OUT_W, OUT_H = 1600, 1200
SS = 2                          # supersampling factor
WW, WH = OUT_W * SS, OUT_H * SS


# ----------------------------------------------------------------------------- colour utils
def clamp(v):
    return max(0, min(255, int(round(v))))


def shade(c, f):
    """f>0 lighten towards white, f<0 darken towards black."""
    if f >= 0:
        return tuple(clamp(x + (255 - x) * f) for x in c[:3])
    return tuple(clamp(x * (1 + f)) for x in c[:3])


def mix(a, b, t):
    return tuple(clamp(a[i] * (1 - t) + b[i] * t) for i in range(3))


def accents_from(img, n=3):
    """Pick pleasant, saturated accent colours from an artwork."""
    sm = img.copy()
    sm.thumbnail((120, 120))
    q = sm.convert("RGB").quantize(colors=10, method=Image.MEDIANCUT)
    pal = q.getpalette()[:30]
    counts = sorted(q.getcolors(), reverse=True)
    out = []
    for cnt, idx in counts:
        c = tuple(pal[idx * 3: idx * 3 + 3])
        mx, mn = max(c), min(c)
        sat = (mx - mn) / (mx + 1e-6)
        lum = sum(c) / 3
        if sat > 0.28 and 50 < lum < 215:
            out.append(c)
    fallback = [(214, 120, 52), (112, 124, 86), (196, 160, 112)]
    for f in fallback:
        if len(out) >= n:
            break
        out.append(f)
    # soften accents so they read like fabrics, not paint
    return [mix(c, (225, 215, 200), 0.18) for c in out[:n]]


# ----------------------------------------------------------------------------- scene
class Scene:
    def __init__(self, view_w_in, floor_band_in, wall, seed):
        self.ppi = WW / view_w_in
        self.view_w = view_w_in
        self.view_h = WH / self.ppi
        self.floor_y = WH - floor_band_in * self.ppi
        self.cx = WW / 2
        self.wall = wall
        self.rng = random.Random(seed)
        self.np_rng = np.random.default_rng(seed)
        self.img = Image.new("RGBA", (WW, WH), wall + (255,))

    # coordinate helpers -------------------------------------------------------
    def X(self, x_in):
        return self.cx + x_in * self.ppi

    def Y(self, y_in):
        return self.floor_y - y_in * self.ppi

    def box(self, x0, y0, x1, y1):
        """Inch box (y measured upwards from the floor line) -> pixel box."""
        return (self.X(x0), self.Y(max(y0, y1)), self.X(x1), self.Y(min(y0, y1)))

    def L(self, inches):
        return inches * self.ppi

    # compositing --------------------------------------------------------------
    def _local_mask(self, pbox, draw_fn, pad=0):
        x0, y0, x1, y1 = [int(v) for v in pbox]
        x0 -= pad; y0 -= pad; x1 += pad + 2; y1 += pad + 2
        w, h = max(1, x1 - x0), max(1, y1 - y0)
        m = Image.new("L", (w, h), 0)
        draw_fn(ImageDraw.Draw(m), -x0, -y0)
        return m, (x0, y0)

    def _fill(self, size, fill, grad=None, noise=0, horizontal=False):
        w, h = size
        if grad:
            a = np.array(grad[0], float)
            b = np.array(grad[1], float)
            if horizontal:
                t = np.linspace(0, 1, w)[None, :, None]
                arr = a * (1 - t) + b * t
                arr = np.repeat(arr, h, axis=0)
            else:
                t = np.linspace(0, 1, h)[:, None, None]
                arr = a * (1 - t) + b * t
                arr = np.repeat(arr, w, axis=1)
        else:
            arr = np.ones((h, w, 3)) * np.array(fill, float)
        if noise:
            arr = arr + self.np_rng.normal(0, noise, (h, w, 1))
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

    def composite(self, mask, origin, fill=None, grad=None, noise=0, horizontal=False,
                  shadow=None, opacity=1.0):
        """Composite a filled mask. shadow = (dx_in, dy_in, blur_in, alpha)."""
        if shadow:
            self.shadow(mask, origin, *shadow)
        col = self._fill(mask.size, fill, grad, noise, horizontal).convert("RGBA")
        m = mask if opacity >= 1 else mask.point(lambda v: int(v * opacity))
        col.putalpha(m)
        self._safe_comp(col, int(origin[0]), int(origin[1]))

    def shadow(self, mask, origin, dx_in, dy_in, blur_in, alpha):
        """Soft shadow; dx/dy in inches (positive = right / down)."""
        blur = max(1, int(self.L(blur_in)))
        pad = blur * 3
        w, h = mask.size
        sm = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
        sm.paste(mask, (pad, pad))
        sm = sm.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha))
        layer = Image.new("RGBA", sm.size, (20, 14, 8, 0))
        layer.putalpha(sm)
        ox = int(origin[0] - pad + self.L(dx_in))
        oy = int(origin[1] - pad + self.L(dy_in))
        self._safe_comp(layer, ox, oy)

    def _safe_comp(self, layer, ox, oy):
        """alpha_composite that tolerates layers hanging off any canvas edge."""
        x0, y0 = max(0, ox), max(0, oy)
        x1, y1 = min(WW, ox + layer.width), min(WH, oy + layer.height)
        if x1 <= x0 or y1 <= y0:
            return
        layer = layer.crop((x0 - ox, y0 - oy, x1 - ox, y1 - oy))
        self.img.alpha_composite(layer, (x0, y0))

    # primitive shapes ---------------------------------------------------------
    def rrect(self, x0, y0, x1, y1, r_in, **kw):
        pb = self.box(x0, y0, x1, y1)
        r = self.L(r_in)

        def fn(d, ox, oy):
            d.rounded_rectangle((pb[0] + ox, pb[1] + oy, pb[2] + ox, pb[3] + oy), radius=r, fill=255)
        m, o = self._local_mask(pb, fn)
        self.composite(m, o, **kw)
        return m, o

    def ellipse(self, x0, y0, x1, y1, **kw):
        pb = self.box(x0, y0, x1, y1)

        def fn(d, ox, oy):
            d.ellipse((pb[0] + ox, pb[1] + oy, pb[2] + ox, pb[3] + oy), fill=255)
        m, o = self._local_mask(pb, fn)
        self.composite(m, o, **kw)

    def poly(self, pts_in, **kw):
        pts = [(self.X(x), self.Y(y)) for x, y in pts_in]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        pb = (min(xs), min(ys), max(xs), max(ys))

        def fn(d, ox, oy):
            d.polygon([(x + ox, y + oy) for x, y in pts], fill=255)
        m, o = self._local_mask(pb, fn)
        self.composite(m, o, **kw)

    def line(self, pts_in, width_in, color, alpha=1.0):
        pts = [(self.X(x), self.Y(y)) for x, y in pts_in]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        wpx = max(1, int(self.L(width_in)))
        pb = (min(xs), min(ys), max(xs), max(ys))

        def fn(d, ox, oy):
            d.line([(x + ox, y + oy) for x, y in pts], fill=255, width=wpx, joint="curve")
        m, o = self._local_mask(pb, fn, pad=wpx)
        self.composite(m, o, fill=color, opacity=alpha)

    # environment --------------------------------------------------------------
    def paint_wall(self, light_side=-1):
        h, w = WH, WW
        base = np.array(self.wall, float)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        xn = xx / w
        yn = yy / h
        if light_side > 0:
            xn = 1 - xn
        # gentle light falloff from the window side + vignette
        f = 0.07 - 0.12 * xn - 0.06 * yn
        vign = ((xn - 0.5) ** 2 + (yn - 0.45) ** 2)
        f -= 0.10 * vign
        arr = base[None, None, :] * (1 + f[..., None])
        # low-frequency plaster mottling
        lo = self.np_rng.normal(0, 1, (12, 16)).astype(np.float32)
        lo = np.array(Image.fromarray(lo).resize((w, h), Image.BICUBIC))
        arr += lo[..., None] * 2.2
        arr += self.np_rng.normal(0, 1.6, (h, w, 1))
        wall = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        self.img = wall.convert("RGBA")

    def light_beams(self, light_side=-1, strength=0.16):
        """Soft diagonal window light falling across wall and art."""
        layer = Image.new("L", (WW, WH), 0)
        d = ImageDraw.Draw(layer)
        rng = self.rng
        start = -0.2 * WW
        x = start
        for k in range(4):
            bw = WW * rng.uniform(0.06, 0.11)
            gap = WW * rng.uniform(0.05, 0.09)
            skew = WH * 0.9
            pts = [(x, 0), (x + bw, 0), (x + bw + skew, WH), (x + skew, WH)]
            if light_side > 0:
                pts = [(WW - px, py) for px, py in pts]
            d.polygon(pts, fill=255)
            x += bw + gap
        layer = layer.filter(ImageFilter.GaussianBlur(WW * 0.02))
        # fade towards the far side
        grad = np.linspace(1, 0.15, WW)[None, :]
        if light_side > 0:
            grad = grad[:, ::-1]
        a = (np.array(layer, float) / 255.0) * grad
        a = (a * strength * 255).astype(np.uint8)
        warm = Image.new("RGBA", (WW, WH), (255, 246, 228, 0))
        warm.putalpha(Image.fromarray(a))
        self.img.alpha_composite(warm)

    def floor(self, color=(190, 156, 120), planks=True, baseboard=(238, 233, 224)):
        fy = int(self.floor_y)
        h = WH - fy
        if h <= 0:
            return
        top = shade(color, 0.04)
        bot = shade(color, -0.18)
        f = self._fill((WW, h), None, (top, bot), noise=3)
        self.img.paste(f, (0, fy))
        d = ImageDraw.Draw(self.img)
        if planks:
            spacing = self.L(7)
            n = int(WW / spacing) + 30
            for i in range(-n, n):
                xt = self.cx + i * spacing * 0.9
                xb = self.cx + i * spacing * 2.4
                d.line([(xt, fy), (xb, WH)], fill=shade(color, -0.12) + (255,), width=max(1, SS))
        # baseboard
        bb = self.L(4)
        self.img.paste(self._fill((WW, int(bb)), None, (shade(baseboard, 0.02), shade(baseboard, -0.06))),
                       (0, int(fy - bb)))
        d.line([(0, fy), (WW, fy)], fill=shade(baseboard, -0.25) + (255,), width=SS)
        # ambient occlusion where wall meets floor
        ao = Image.new("L", (WW, int(self.L(6))), 0)
        aod = np.linspace(70, 0, ao.height)[:, None].repeat(WW, 1).astype(np.uint8)
        lay = Image.new("RGBA", ao.size, (30, 20, 10, 0))
        lay.putalpha(Image.fromarray(aod))
        self.img.alpha_composite(lay, (0, fy))

    def rug(self, w_in, depth_px_frac, color):
        fy = self.floor_y
        top_w = self.L(w_in) * 0.75
        bot_w = self.L(w_in) * 1.25
        y1 = WH + 10
        y0 = fy + (WH - fy) * depth_px_frac
        pts = [(self.cx - top_w / 2, y0), (self.cx + top_w / 2, y0), (self.cx + bot_w / 2, y1), (self.cx - bot_w / 2, y1)]
        m = Image.new("L", (WW, WH), 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        col = self._fill((WW, WH), color, noise=5).convert("RGBA")
        col.putalpha(m)
        self.img.alpha_composite(col)

    # artwork ------------------------------------------------------------------
    def hang(self, panels, w_in, h_in, bottom_in, gap_in=2.0, x_off_in=0.0):
        n = len(panels)
        total = n * w_in + (n - 1) * gap_in
        x = -total / 2 + x_off_in
        for p in panels:
            pw, ph = int(self.L(w_in)), int(self.L(h_in))
            im = Image.open(p).convert("RGB").resize((pw, ph), Image.LANCZOS)
            # subtle light falloff across the canvas
            g = np.linspace(1.03, 0.93, pw)[None, :, None] * np.linspace(1.02, 0.95, ph)[:, None, None]
            arr = np.clip(np.array(im, float) * g, 0, 255).astype(np.uint8)
            im = Image.fromarray(arr).convert("RGBA")
            ox, oy = int(self.X(x)), int(self.Y(bottom_in + h_in))
            mask = Image.new("L", (pw, ph), 255)
            depth = max(0.6, min(1.5, max(w_in, h_in) / 16))
            self.shadow(mask, (ox, oy), 0.35 * depth, 0.55 * depth, 0.55 * depth, 0.42)
            self.shadow(mask, (ox, oy), 0.06, 0.08, 0.08, 0.55)
            self.img.alpha_composite(im, (ox, oy))
            # canvas edge highlight / shade
            d = ImageDraw.Draw(self.img)
            d.line([(ox, oy), (ox + pw, oy)], fill=(255, 255, 255, 60), width=SS)
            d.line([(ox + pw - 1, oy), (ox + pw - 1, oy + ph)], fill=(0, 0, 0, 70), width=SS)
            x += w_in + gap_in

    def save(self, path):
        out = self.img.convert("RGB").resize((OUT_W, OUT_H), Image.LANCZOS)
        out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=40, threshold=2))
        out.save(path, quality=92, subsampling=0)


# ----------------------------------------------------------------------------- decor
def leaf(s, x, y, ang_deg, length, width, color, vein=True):
    a = math.radians(ang_deg)
    ux, uy = math.cos(a), math.sin(a)
    px_, py_ = -uy, ux
    left, right = [], []
    for i in range(0, 21):
        t = i / 20
        hw = width / 2 * (math.sin(math.pi * t) ** 0.85) * (1 - 0.25 * t)
        cx, cy = x + ux * length * t, y + uy * length * t
        left.append((cx + px_ * hw, cy + py_ * hw))
        right.append((cx - px_ * hw, cy - py_ * hw))
    pts = left + right[::-1]
    c = shade(color, s.rng.uniform(-0.12, 0.1))
    s.poly(pts, grad=(shade(c, 0.12), shade(c, -0.15)), horizontal=False)
    if vein:
        s.line([(x, y), (x + ux * length * 0.92, y + uy * length * 0.92)], max(0.06, width * 0.03),
               shade(c, -0.35), alpha=0.6)


def plant_fiddle(s, x, base_y, height, green=(78, 112, 58)):
    stems = [(-3, height * 0.95), (2, height * 0.8), (5, height * 0.62), (-5, height * 0.7)]
    for dx, top in stems:
        s.line([(x, base_y), (x + dx * 0.5, base_y + top * 0.5), (x + dx, base_y + top)], 0.35, (92, 70, 48))
        n = int(top / 6)
        for k in range(n):
            ty = base_y + top * (0.35 + 0.65 * k / max(1, n - 1))
            tx = x + dx * (ty - base_y) / top
            side = 1 if k % 2 else -1
            ang = 90 + side * s.rng.uniform(35, 70)
            leaf(s, tx, ty, ang, s.rng.uniform(7, 10), s.rng.uniform(5.5, 7.5), green)


def plant_snake(s, x, base_y, height, green=(62, 96, 60)):
    for k in range(9):
        dx = (k - 4) * 1.3
        ang = 90 + (k - 4) * s.rng.uniform(4, 7)
        ln = height * s.rng.uniform(0.65, 1.0)
        leaf(s, x + dx * 0.4, base_y, ang, ln, s.rng.uniform(2.6, 3.4), shade(green, s.rng.uniform(-0.1, 0.1)), vein=False)


def branches(s, x, base_y, height, leaf_col=(118, 132, 96), spread=10, blossom=None):
    for k in range(6):
        ang = 90 + (k - 2.5) * s.rng.uniform(7, 12)
        ln = height * s.rng.uniform(0.7, 1.0)
        a = math.radians(ang)
        ex, ey = x + math.cos(a) * ln, base_y + math.sin(a) * ln
        mx, my = x + math.cos(a) * ln * 0.5 + s.rng.uniform(-1, 1), base_y + math.sin(a) * ln * 0.5
        s.line([(x, base_y), (mx, my), (ex, ey)], 0.18, (96, 76, 58))
        for j in range(9):
            t = 0.3 + 0.7 * j / 8
            bx, by = x + (ex - x) * t, base_y + (ey - base_y) * t
            if blossom:
                r = s.rng.uniform(0.5, 0.9)
                s.ellipse(bx - r, by - r, bx + r, by + r, fill=shade(blossom, s.rng.uniform(-0.08, 0.06)))
            else:
                side = 1 if j % 2 else -1
                leaf(s, bx, by, ang + side * 50, s.rng.uniform(1.4, 2.2), 1.0, leaf_col, vein=False)


def pampas(s, x, base_y, height, color=(222, 204, 172)):
    for k in range(5):
        ang = 90 + (k - 2) * s.rng.uniform(8, 13)
        ln = height * s.rng.uniform(0.8, 1.0)
        a = math.radians(ang)
        ex, ey = x + math.cos(a) * ln, base_y + math.sin(a) * ln
        s.line([(x, base_y), (ex, ey)], 0.14, (170, 146, 110))
        # feathery plume: many small, translucent wisps along the tip
        for j in range(40):
            t = 0.6 + 0.4 * j / 39
            taper = 1.0 - abs(t - 0.8) / 0.25
            bx = x + (ex - x) * t + s.rng.uniform(-0.9, 0.9) * taper
            by = base_y + (ey - base_y) * t + s.rng.uniform(-0.4, 0.4)
            r = s.rng.uniform(0.35, 0.7) * (0.5 + taper)
            s.ellipse(bx - r, by - r * 2.2, bx + r, by + r * 2.2, fill=shade(color, s.rng.uniform(-0.08, 0.1)),
                      opacity=0.5)


def pot(s, x, base_y, w, h, color, kind="taper"):
    if kind == "taper":
        pts = [(x - w / 2, base_y + h), (x + w / 2, base_y + h), (x + w * 0.36, base_y), (x - w * 0.36, base_y)]
        s.poly(pts, grad=(shade(color, 0.08), shade(color, -0.12)), noise=2, horizontal=True,
               shadow=(0.6, 0.3, 1.2, 0.35))
        s.rrect(x - w / 2 - 0.3, base_y + h - 1.2, x + w / 2 + 0.3, base_y + h, 0.4,
                grad=(shade(color, 0.12), shade(color, -0.05)), horizontal=True)
    elif kind == "round":
        s.ellipse(x - w / 2, base_y, x + w / 2, base_y + h, grad=(shade(color, 0.12), shade(color, -0.2)),
                  horizontal=True, noise=2, shadow=(0.5, 0.2, 0.8, 0.35))
        s.rrect(x - w * 0.18, base_y + h * 0.9, x + w * 0.18, base_y + h * 1.12, 0.3,
                grad=(shade(color, 0.1), shade(color, -0.1)), horizontal=True)
    elif kind == "bottle":
        s.ellipse(x - w / 2, base_y, x + w / 2, base_y + h * 0.6, grad=(shade(color, 0.12), shade(color, -0.2)),
                  horizontal=True, noise=2, shadow=(0.4, 0.2, 0.6, 0.35))
        s.rrect(x - w * 0.15, base_y + h * 0.5, x + w * 0.15, base_y + h, 0.3,
                grad=(shade(color, 0.12), shade(color, -0.15)), horizontal=True)


def books(s, x, base_y, w, colors, n=3, thick=1.6):
    y = base_y
    for k in range(n):
        c = colors[k % len(colors)]
        off = s.rng.uniform(-0.8, 0.8)
        ww = w * s.rng.uniform(0.85, 1.0)
        s.rrect(x - ww / 2 + off, y, x + ww / 2 + off, y + thick, 0.15,
                grad=(shade(c, 0.08), shade(c, -0.12)), shadow=(0.15, 0.1, 0.25, 0.35))
        s.rrect(x - ww / 2 + off + 0.15, y + thick * 0.25, x + ww / 2 + off - 0.2, y + thick * 0.75, 0.05,
                fill=(240, 234, 222), opacity=0.25)
        y += thick
    return y


def lamp_glow(s, x, y, r_in, strength=0.28):
    r = int(s.L(r_in))
    R = 2 * r  # padded canvas so the blur never clips into a square
    g = Image.new("L", (2 * R, 2 * R), 0)
    ImageDraw.Draw(g).ellipse((R - r * 0.6, R - r * 0.6, R + r * 0.6, R + r * 0.6), fill=int(255 * strength))
    g = g.filter(ImageFilter.GaussianBlur(r / 2.2))
    lay = Image.new("RGBA", g.size, (255, 226, 170, 0))
    lay.putalpha(g)
    s._safe_comp(lay, int(s.X(x) - R), int(s.Y(y) - R))


def flowers_vase(s, x, base_y, vase_col, petal=(248, 245, 238)):
    pot(s, x, base_y, 4.5, 6, vase_col, "round")
    for k in range(5):
        leaf(s, x + s.rng.uniform(-1, 1), base_y + 6, 90 + s.rng.uniform(-70, 70), s.rng.uniform(3, 4.5), 1.6,
             (96, 122, 74), vein=False)
    for k in range(14):
        fx = x + s.rng.uniform(-4.2, 4.2)
        fy = base_y + 7.5 + s.rng.uniform(-1.2, 3.2)
        r = s.rng.uniform(0.9, 1.5)
        s.ellipse(fx - r, fy - r, fx + r, fy + r, grad=(petal, shade(petal, -0.12)), shadow=(0.1, 0.1, 0.2, 0.25))
        s.ellipse(fx - r * 0.3, fy - r * 0.3, fx + r * 0.3, fy + r * 0.3, fill=(214, 186, 112))


def cushion(s, cx, cy, size, rot_deg, color):
    """Puffy throw pillow: superellipse outline with pinched sides, rotated."""
    pts = []
    rot = math.radians(rot_deg)
    for i in range(72):
        t = 2 * math.pi * i / 72
        ct, st = math.cos(t), math.sin(t)
        # superellipse (n=4) gives soft square corners
        x = size / 2 * math.copysign(abs(ct) ** 0.5, ct)
        y = size / 2 * math.copysign(abs(st) ** 0.5, st)
        # pinch the middle of each edge slightly inward
        pinch = 1 - 0.06 * (math.cos(4 * t) * -1 + 1) / 2
        x, y = x * pinch, y * pinch
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    s.poly(pts, grad=(shade(color, 0.14), shade(color, -0.16)), noise=3, shadow=(0.3, 0.4, 0.9, 0.35))
    # soft centre highlight for volume
    r = size * 0.22
    s.ellipse(cx - r, cy - r * 0.8, cx + r, cy + r * 0.8, fill=shade(color, 0.2), opacity=0.25)


# ----------------------------------------------------------------------------- scenes
def frame(min_w, art_top, vis_floor, margin, max_floor, art_w=0):
    """Photographer-style framing at true scale.

    Returns (view_w_in, floor_band_in). The frame is as tight as possible while
    keeping `margin` inches above the art, showing furniture down to at least
    `vis_floor` inches above the floor, and at most `max_floor` inches of floor.
    """
    view_h = max(min_w * 0.75, art_top + margin - vis_floor, art_w / 0.62 * 0.75)
    lowest = max(art_top + margin - view_h, -max_floor)
    return view_h * 4 / 3, -lowest


FABRICS = [(234, 228, 216), (222, 210, 192), (200, 196, 182), (214, 202, 186)]
WOODS = [(176, 132, 92), (150, 108, 72), (198, 164, 124), (124, 88, 60)]


def scene_sofa(a, panels, acc):
    w_in, h_in = a["size"]
    n = len(panels)
    gap = 2.0 if n > 1 else 0
    art_w = n * w_in + (n - 1) * gap
    bottom = 33 + 9
    view_w, fb = frame(100, bottom + h_in, vis_floor=6, margin=8, max_floor=12, art_w=art_w)
    s = Scene(view_w, fb, a["wall"], a["no"])
    side = -1 if a["no"] % 2 else 1
    s.paint_wall(side)
    s.floor(WOODS[a["no"] % 4])
    if fb > 4:
        s.rug(110, 0.35, mix(acc[0], (236, 228, 214), 0.75))
    s.hang(panels, w_in, h_in, bottom, gap)
    fab = FABRICS[a["no"] % 4]
    # sofa
    for lx in (-40, 40):
        s.rrect(lx - 1, -1.5, lx + 1, 5, 0.3, fill=(70, 52, 36))
    s.rrect(-44, 4, 44, 16, 2, grad=(shade(fab, -0.02), shade(fab, -0.18)), noise=3, shadow=(0.5, -1.2, 2.2, 0.35))
    s.rrect(-37, 15, 37, 34, 3.5, grad=(shade(fab, 0.0), shade(fab, -0.12)), noise=3, shadow=(0.6, 0.5, 2.5, 0.3))
    for bx in (-36, -12, 12):
        s.rrect(bx, 17, bx + 24, 33, 4, grad=(shade(fab, 0.05), shade(fab, -0.08)), noise=3, shadow=(0.2, 0.2, 0.6, 0.25))
    for ax in (-44, 36):
        s.rrect(ax, 4, ax + 8, 27, 3.8, grad=(shade(fab, 0.04), shade(fab, -0.14)), noise=3, shadow=(0.3, 0.2, 0.8, 0.3))
    for bx in (-36, -12, 12):
        s.rrect(bx + 0.3, 12, bx + 23.7, 19, 2.5, grad=(shade(fab, 0.07), shade(fab, -0.08)), noise=3,
                shadow=(0.1, 0.2, 0.4, 0.25))
    # cushions
    cols = [acc[0], acc[1], acc[2] if len(acc) > 2 else acc[0], acc[1]]
    spots = [(-31, 0.92, -8), (-19, 1.0, 5), (17, 1.0, -5), (29, 0.92, 7)]
    for (cx, sc, rot), c in zip(spots, cols):
        cushion(s, cx, 26.5, 15 * sc, rot, c)
    # plant
    px = side * -52
    pot(s, px, 0, 12, 14, (226, 220, 210) if a["no"] % 3 else (178, 112, 72), "taper")
    if a["no"] % 2:
        plant_fiddle(s, px, 14, 50)
    else:
        plant_snake(s, px, 14, 40)
    # floor lamp on the other side
    lx = side * 51
    s.ellipse(lx - 5, -0.8, lx + 5, 0.8, fill=(54, 50, 46), shadow=(0, 0, 0.8, 0.3))
    s.line([(lx, 0), (lx, 56)], 0.6, (60, 56, 50))
    lamp_glow(s, lx, 58, 18, 0.22)
    s.poly([(lx - 7, 54), (lx + 7, 54), (lx + 5.5, 64), (lx - 5.5, 64)], grad=((246, 238, 222), (226, 214, 192)),
           noise=2, shadow=(0.4, 0.4, 1.2, 0.25))
    # coffee table + flowers in the foreground
    wood = WOODS[(a["no"] + 1) % 4]
    s.rrect(-6, -14, 6, -3, 2, grad=(shade(wood, -0.05), shade(wood, -0.25)))
    s.ellipse(-22, -5, 22, 1, grad=(shade(wood, 0.12), shade(wood, -0.1)), shadow=(0, -1, 1.5, 0.35))
    flowers_vase(s, 6, -2, (238, 234, 226))
    books(s, -10, -2, 9, [acc[1], (232, 226, 214)], n=2, thick=1.3)
    s.light_beams(side)
    return s


def scene_sideboard(a, panels, acc):
    w_in, h_in = a["size"]
    bottom = 30 + 9
    view_w, fb = frame(80, bottom + h_in, vis_floor=12, margin=7, max_floor=10)
    s = Scene(view_w, fb, a["wall"], a["no"])
    side = 1 if a["no"] % 2 else -1
    s.paint_wall(side)
    s.floor(WOODS[(a["no"] + 2) % 4])
    s.hang(panels, w_in, h_in, bottom)
    wood = WOODS[a["no"] % 4]
    for lx in (-30, 30):
        s.poly([(lx - 0.8, 6), (lx + 0.8, 6), (lx + 0.5, -1), (lx - 0.5, -1)], fill=shade(wood, -0.3))
    s.rrect(-33, 6, 33, 30, 0.6, grad=(shade(wood, 0.05), shade(wood, -0.15)), noise=3, shadow=(0.6, 0.4, 2.2, 0.35))
    # fluted doors
    d = ImageDraw.Draw(s.img)
    x = -31.5
    while x < 31.5:
        X0 = s.X(x)
        d.line([(X0, s.Y(28.5)), (X0, s.Y(7.5))], fill=shade(wood, -0.28) + (150,), width=max(1, SS))
        d.line([(X0 + s.L(0.45), s.Y(28.5)), (X0 + s.L(0.45), s.Y(7.5))], fill=shade(wood, 0.18) + (110,), width=max(1, SS))
        x += 1.5
    for dx in (-11, 11):
        s.line([(dx, 7.5), (dx, 28.5)], 0.25, shade(wood, -0.35))
    s.rrect(-33.6, 29.2, 33.6, 30.8, 0.4, grad=(shade(wood, 0.2), shade(wood, 0.0)))
    # decor
    vx = side * -22
    pot(s, vx, 30.8, 7, 12, (236, 230, 218) if a["no"] % 2 else (196, 128, 84), "bottle")
    pampas(s, vx, 42, 20) if a["no"] % 2 else branches(s, vx, 42, 18)
    bx = side * 22
    top = books(s, bx, 30.8, 10, [acc[0], (226, 218, 204), acc[1]], n=3, thick=1.5)
    s.ellipse(bx - 2.2, top, bx + 2.2, top + 4.4, grad=(shade(acc[1], 0.15), shade(acc[1], -0.2)),
              shadow=(0.2, 0.2, 0.4, 0.3))
    s.ellipse(bx + 6, 30.8, bx + 12, 33, grad=((214, 206, 192), (178, 168, 152)), shadow=(0.2, 0.1, 0.4, 0.3))
    # floor plant
    px = side * 41
    pot(s, px, 0, 11, 12, (90, 84, 76), "taper")
    plant_fiddle(s, px, 12, 44) if a["no"] % 3 else plant_snake(s, px, 12, 36)
    s.light_beams(-side)
    return s


def scene_bed(a, panels, acc):
    w_in, h_in = a["size"]
    bottom = 50 + 7
    view_w, fb = frame(92, bottom + h_in, vis_floor=14, margin=7, max_floor=8)
    s = Scene(view_w, fb, a["wall"], a["no"])
    side = -1 if a["no"] % 2 else 1
    s.paint_wall(side)
    s.floor(WOODS[(a["no"] + 3) % 4])
    s.hang(panels, w_in, h_in, bottom)
    fab = mix(acc[0], (226, 218, 204), 0.7)
    s.rrect(-34, 10, 34, 50, 5, grad=(shade(fab, 0.05), shade(fab, -0.12)), noise=3, shadow=(0.6, 0.6, 2, 0.32))
    for k in range(-5, 6):
        s.line([(k * 6, 12), (k * 6, 48)], 0.12, shade(fab, -0.18), alpha=0.6)
    # duvet
    duvet = (244, 241, 234)
    s.rrect(-32, -2, 32, 24, 2.5, grad=(duvet, shade(duvet, -0.1)), noise=2, shadow=(0.3, -0.5, 1.5, 0.3))
    s.rrect(-32.3, -2.5, 32.3, 9, 2, grad=(shade(acc[1], 0.15), shade(acc[1], -0.1)), noise=3)
    for px_ in (-15, 15):
        s.rrect(px_ - 13, 21, px_ + 13, 36, 4.5, grad=((250, 248, 243), (226, 222, 214)), noise=2,
                shadow=(0.2, 0.3, 0.8, 0.3))
    for px_, c in ((-8, acc[0]), (8, acc[2] if len(acc) > 2 else acc[1])):
        s.rrect(px_ - 7, 20, px_ + 7, 32, 3.5, grad=(shade(c, 0.12), shade(c, -0.12)), noise=3, shadow=(0.2, 0.3, 0.7, 0.35))
    wood = WOODS[a["no"] % 4]
    for sx in (-1, 1):
        nx = sx * 46
        s.rrect(nx - 9, 0, nx + 9, 22, 0.8, grad=(shade(wood, 0.05), shade(wood, -0.15)), noise=3, shadow=(0.4, 0.3, 1.2, 0.3))
        s.line([(nx - 8, 11), (nx + 8, 11)], 0.2, shade(wood, -0.3))
        s.ellipse(nx - 1.5, 15.5, nx + 1.5, 16.5, fill=shade(wood, -0.35))
        # lamp
        pot(s, nx, 22, 5.5, 7, (232, 226, 214) if sx < 0 else (200, 188, 168), "round")
        lamp_glow(s, nx, 33, 12, 0.24)
        s.poly([(nx - 5.5, 30), (nx + 5.5, 30), (nx + 4, 37), (nx - 4, 37)], grad=((248, 240, 224), (228, 216, 194)),
               noise=2, shadow=(0.3, 0.3, 0.8, 0.25))
    s.light_beams(side, 0.13)
    return s


def scene_armchair(a, panels, acc):
    w_in, h_in = a["size"]
    bottom = 34 + 7
    view_w, fb = frame(68, bottom + h_in, vis_floor=10, margin=7, max_floor=10)
    s = Scene(view_w, fb, a["wall"], a["no"])
    side = 1 if a["no"] % 2 else -1
    s.paint_wall(side)
    s.floor(WOODS[(a["no"] + 1) % 4])
    if fb > 4:
        s.rug(60, 0.25, mix(acc[1], (236, 228, 214), 0.8))
    s.hang(panels, w_in, h_in, bottom)
    fab = mix(acc[0], (230, 222, 210), 0.55)
    wood = WOODS[a["no"] % 4]
    for lx, tilt in ((-13, -1.2), (13, 1.2)):
        s.poly([(lx - 0.6, 7), (lx + 0.6, 7), (lx + 0.5 + tilt, -1), (lx - 0.5 + tilt, -1)], fill=shade(wood, -0.2))
    s.rrect(-14, 15, 14, 35, 7, grad=(shade(fab, 0.04), shade(fab, -0.14)), noise=4, shadow=(0.5, 0.5, 1.8, 0.32))
    s.rrect(-17, 6, 17, 15, 3.5, grad=(shade(fab, 0.02), shade(fab, -0.18)), noise=4, shadow=(0.3, -0.5, 1.5, 0.3))
    for ax in (-17, 11):
        s.rrect(ax, 6, ax + 6, 24, 3, grad=(shade(fab, 0.06), shade(fab, -0.14)), noise=4, shadow=(0.2, 0.2, 0.6, 0.3))
    s.rrect(-11, 12, 11, 17, 2.4, grad=(shade(fab, 0.1), shade(fab, -0.05)), noise=4)
    c = acc[1]
    s.rrect(-6.5, 16, 6.5, 26, 3, grad=(shade(c, 0.12), shade(c, -0.12)), noise=3, shadow=(0.2, 0.3, 0.6, 0.35))
    # side table with plant & book
    tx = side * 27
    s.line([(tx, 0), (tx, 21)], 0.9, shade(wood, -0.2))
    s.ellipse(tx - 6, -0.6, tx + 6, 0.6, fill=shade(wood, -0.25))
    s.rrect(tx - 8, 20.2, tx + 8, 22, 0.8, grad=(shade(wood, 0.15), shade(wood, -0.1)), shadow=(0.3, 0.2, 0.8, 0.3))
    top = books(s, tx - 2, 22, 7, [acc[0], (236, 230, 220)], n=2, thick=1.1)
    pot(s, tx + 3.5, 22, 4, 4.5, (232, 226, 216), "taper")
    branches(s, tx + 3.5, 26.5, 10)
    # floor plant
    px = side * -31
    pot(s, px, 0, 10, 11, (178, 112, 72) if a["no"] % 2 else (226, 220, 210), "taper")
    plant_snake(s, px, 11, 32) if a["no"] % 2 else plant_fiddle(s, px, 11, 40)
    s.light_beams(-side)
    return s


def scene_console(a, panels, acc):
    w_in, h_in = a["size"]
    bottom = 31 + 7
    view_w, fb = frame(62, bottom + h_in, vis_floor=12, margin=6, max_floor=9)
    s = Scene(view_w, fb, a["wall"], a["no"])
    side = -1 if a["no"] % 2 else 1
    s.paint_wall(side)
    s.floor(WOODS[(a["no"] + 2) % 4])
    s.hang(panels, w_in, h_in, bottom)
    wood = WOODS[(a["no"] + 1) % 4]
    for lx in (-21, 21):
        s.rrect(lx - 1, 0, lx + 1, 30, 0.3, grad=(shade(wood, 0.0), shade(wood, -0.2)), shadow=(0.3, 0, 0.8, 0.3))
    s.rrect(-23, 4, 23, 5.2, 0.2, fill=shade(wood, -0.08))
    s.rrect(-24, 29.5, 24, 31.2, 0.4, grad=(shade(wood, 0.15), shade(wood, -0.08)), shadow=(0.4, 0.3, 1.0, 0.32))
    # baskets underneath
    for bx in (-10, 10):
        bc = (196, 166, 120)
        s.rrect(bx - 8, 5.2, bx + 8, 15, 1.2, grad=(shade(bc, 0.08), shade(bc, -0.15)), noise=6, shadow=(0.2, 0.2, 0.6, 0.3))
        for yy in range(6, 15, 2):
            s.line([(bx - 7.5, yy), (bx + 7.5, yy)], 0.1, shade(bc, -0.25), alpha=0.5)
    # lamp
    lx = side * -(max(w_in / 2 + 9.5, 15))
    pot(s, lx, 31.2, 6.5, 9, acc[1] if a["no"] % 2 else (234, 228, 216), "round")
    lamp_glow(s, lx, 46, 16, 0.24)
    s.poly([(lx - 7, 42), (lx + 7, 42), (lx + 5.2, 51), (lx - 5.2, 51)], grad=((248, 240, 224), (226, 214, 192)),
           noise=2, shadow=(0.3, 0.3, 0.9, 0.25))
    # books + small vase
    bx = side * (w_in / 2 + 7)
    top = books(s, bx, 31.2, 8, [acc[0], (232, 224, 210)], n=2, thick=1.3)
    pot(s, bx + side * 4.5, 31.2, 3.6, 6, (226, 218, 204), "bottle")
    branches(s, bx + side * 4.5, 37, 12, blossom=(246, 240, 230) if a["no"] % 2 else None)
    s.ellipse(bx - 1.6, top, bx + 1.6, top + 3.2, grad=(shade(acc[2] if len(acc) > 2 else acc[0], 0.15),
                                                        shade(acc[2] if len(acc) > 2 else acc[0], -0.2)))
    s.light_beams(side)
    return s


def scene_shelf(a, panels, acc):
    w_in, h_in = a["size"]
    view_w, fb = frame(24, h_in, vis_floor=-3, margin=3.5, max_floor=6, art_w=w_in)
    s = Scene(view_w, fb, a["wall"], a["no"])
    side = 1 if a["no"] % 2 else -1
    s.paint_wall(side)
    wood = WOODS[a["no"] % 4]
    # shelf (drawn first so its top sits under the art)
    s.rrect(-20, -1.6, 20, 0, 0.15, grad=(shade(wood, 0.12), shade(wood, -0.15)), noise=3, shadow=(0.2, 0.5, 0.8, 0.4))
    s.rrect(-20, -0.15, 20, 0.05, 0.05, fill=shade(wood, 0.25))
    s.hang(panels, w_in, h_in, 0.05, x_off_in=side * -1.5)
    # decor – vase with stems
    vx = side * -(w_in / 2 + 6.5)
    pot(s, vx, 0.05, 2.8, 4.4, (236, 230, 220) if a["no"] % 2 else (192, 124, 82), "bottle")
    branches(s, vx, 4.4, 7, blossom=(244, 232, 226) if a["no"] % 3 == 0 else None)
    # books + candle
    bx = side * (w_in / 2 + 5.5)
    top = books(s, bx, 0.05, 5, [acc[0], (232, 224, 210)], n=2, thick=0.8)
    s.rrect(bx - 0.9, top, bx + 0.9, top + 2.4, 0.3, grad=((246, 240, 228), (220, 212, 198)), shadow=(0.1, 0.1, 0.2, 0.3))
    lamp_glow(s, bx, top + 3.2, 2.5, 0.35)
    s.ellipse(bx - 0.18, top + 2.4, bx + 0.18, top + 3.2, fill=(255, 196, 96))
    # little trailing plant
    tx = side * (w_in / 2 + 10.5)
    if abs(tx) < view_w / 2 - 2:
        pot(s, tx, 0.05, 2.6, 2.4, (226, 220, 210), "taper")
        for k in range(7):
            ang = -90 + s.rng.uniform(-60, 60) if k % 2 else 90 + s.rng.uniform(-50, 50)
            leaf(s, tx + s.rng.uniform(-1, 1), 2.4, ang, s.rng.uniform(1.6, 3), 1.2, (88, 120, 70), vein=False)
    s.light_beams(-side, 0.14)
    return s


def scene_easel(a, panels, acc):
    w_in, h_in = a["size"]
    view_w, fb = frame(21, h_in + 1.6, vis_floor=-2.5, margin=3.5, max_floor=5, art_w=w_in)
    s = Scene(view_w, fb, a["wall"], a["no"])
    side = -1 if a["no"] % 2 else 1
    s.paint_wall(side)
    # table top
    wood = WOODS[(a["no"] + 2) % 4]
    fy = int(s.floor_y)
    s.img.paste(s._fill((WW, WH - fy), None, (shade(wood, 0.12), shade(wood, -0.2)), noise=4), (0, fy))
    d = ImageDraw.Draw(s.img)
    for k in range(7):
        y = fy + (WH - fy) * (k + 1) / 8
        d.line([(0, y), (WW, y + s.rng.uniform(-4, 4))], fill=shade(wood, -0.08) + (90,), width=SS)
    lay = Image.new("RGBA", (WW, int(s.L(3))), (30, 20, 10, 0))
    lay.putalpha(Image.fromarray(np.linspace(60, 0, lay.height)[:, None].repeat(WW, 1).astype(np.uint8)))
    s.img.alpha_composite(lay, (0, fy))
    # easel (behind the canvas)
    ew = (180, 140, 98)
    top_y = h_in * 1.15 + 1.5
    s.line([(-w_in * 0.42, -1.5), (0, top_y)], 0.45, shade(ew, -0.05))
    s.line([(w_in * 0.42, -1.5), (0, top_y)], 0.45, shade(ew, -0.05))
    s.line([(0, -0.5), (0, top_y + 0.5)], 0.5, shade(ew, 0.05))
    s.hang(panels, w_in, h_in, 1.6)
    s.rrect(-w_in * 0.55, 1.0, w_in * 0.55, 1.65, 0.1, grad=(shade(ew, 0.1), shade(ew, -0.15)), shadow=(0.1, 0.1, 0.2, 0.4))
    # brush jar
    jx = side * (w_in / 2 + 4)
    for k in range(5):
        ang = 90 + (k - 2) * 7
        a_ = math.radians(ang)
        ex, ey = jx + math.cos(a_) * 7, 2 + math.sin(a_) * 7
        s.line([(jx, 2), (ex, ey)], 0.18, (120, 84, 52))
        tip = [acc[0], acc[1], (240, 236, 228), (70, 64, 58), acc[2] if len(acc) > 2 else acc[0]][k]
        s.line([(ex - math.cos(a_) * 1.2, ey - math.sin(a_) * 1.2), (ex, ey)], 0.28, tip)
    s.rrect(jx - 1.6, -0.6, jx + 1.6, 3.6, 0.4, grad=((214, 222, 222), (176, 186, 188)), shadow=(0.2, 0.1, 0.4, 0.35),
            opacity=0.92)
    # mug
    mx = side * -(w_in / 2 + 3.6)
    s.rrect(mx - 1.5, -0.8, mx + 1.5, 2.6, 0.4, grad=(shade(acc[1], 0.1), shade(acc[1], -0.15)), shadow=(0.2, 0.1, 0.4, 0.35))
    s.ellipse(mx + 1.2, 0.2, mx + 2.6, 1.9, fill=shade(acc[1], -0.1))
    s.ellipse(mx + 1.55, 0.6, mx + 2.25, 1.5, fill=s.wall)
    # small plant
    px = side * -(w_in / 2 + 7.5)
    if abs(px) < view_w / 2 - 1.5:
        pot(s, px, -1.2, 3, 3, (226, 220, 210), "taper")
        for k in range(8):
            leaf(s, px + s.rng.uniform(-0.4, 0.4), 1.8, 90 + s.rng.uniform(-65, 65), s.rng.uniform(2, 3.4), 1.5,
                 (84, 118, 66), vein=False)
    s.light_beams(side, 0.15)
    return s


SCENES = dict(sofa=scene_sofa, sideboard=scene_sideboard, bed=scene_bed, armchair=scene_armchair,
              console=scene_console, shelf=scene_shelf, easel=scene_easel)


def render(a):
    panels = sorted(PROC.glob(f"art_{a['no']:02d}*.jpg"))
    acc = accents_from(Image.open(panels[0]))
    s = SCENES[a["scene"]](a, panels, acc)
    out = MOCK / f"mock_{a['no']:02d}.jpg"
    s.save(out)
    print(f"{a['no']:02d} {a['scene']:<10} view {s.view_w:.0f}x{s.view_h:.0f} in -> {out.name}")


if __name__ == "__main__":
    only = {int(x) for x in sys.argv[1:]}
    for a in ART:
        if not only or a["no"] in only:
            render(a)
