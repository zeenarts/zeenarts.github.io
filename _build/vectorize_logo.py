"""Trace the Zeen Arts logo (small WhatsApp JPEG) into clean vector shapes.

Writes:
  assets/logo_vec.json   shapes in logo units (used by logo_vec.draw() for reportlab PDFs)
  assets/logo.svg        the same shapes as SVG
  assets/logo_hd.png     4000 px wide transparent PNG rendered from the vector

Usage:  .venv/bin/python vectorize_logo.py
"""
import json

import cv2
import numpy as np
from PIL import Image

from config import BUILD, LOGO

ASSETS = BUILD / "assets"
S = 5  # upscale factor used for tracing


def main():
    src = np.asarray(Image.open(LOGO).convert("RGB")).astype(np.float32)
    src = cv2.bilateralFilter(src, 5, 18, 3)
    H, W = src.shape[:2]

    # reference colours, sampled from clearly flat areas
    bg = np.median(src[3:12, 3:40].reshape(-1, 3), 0)
    lab = cv2.cvtColor((src / 255).astype(np.float32), cv2.COLOR_RGB2Lab)

    def near(rgb, tol):
        ref = cv2.cvtColor((np.array(rgb, np.float32)[None, None] / 255), cv2.COLOR_RGB2Lab)[0, 0]
        return np.linalg.norm(lab - ref, axis=2) < tol

    # rough masks to locate the parts
    green_rough = near((95, 101, 63), 18)
    ys, xs = np.where(green_rough[: int(H * 0.72)])
    sq = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)          # x0, y0, x1, y1 of the square (approx)
    orange_rough = near((240, 122, 18), 30)
    oy, ox = np.where(orange_rough)
    sq = (min(sq[0], ox.min()), sq[1], max(sq[2], ox.max() + 1), max(sq[3], oy.max() + 1))
    x0, y0, x1, y1 = sq

    green = np.median(src[green_rough].reshape(-1, 3), 0)
    orange = np.median(src[orange_rough].reshape(-1, 3), 0)
    cols = {"bg": bg, "green": green, "orange": orange}

    # soft class probabilities -> upscale -> smooth -> argmax  (removes JPEG blockiness, keeps corners)
    names = list(cols)
    refs = np.stack([cv2.cvtColor((cols[n][None, None] / 255).astype(np.float32), cv2.COLOR_RGB2Lab)[0, 0] for n in names])
    d = np.stack([np.linalg.norm(lab - r, axis=2) for r in refs], 0)
    p = np.exp(-(d - d.min(0)) / 6.0)
    p /= p.sum(0)
    up = np.stack([cv2.resize(pi, (W * S, H * S), interpolation=cv2.INTER_CUBIC) for pi in p], 0)
    up = np.stack([cv2.GaussianBlur(u, (0, 0), 0.8 * S) for u in up], 0)
    cls = up.argmax(0)
    G, O, B = names.index("green"), names.index("orange"), names.index("bg")

    X0, Y0, X1, Y1 = (int(v) * S for v in (x0, y0, x1, y1))
    shapes = []

    def contours(mask):
        """Trace a mask with potrace: smooth Bézier curves, real corners kept sharp."""
        import potrace
        m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.0 * S) > 0.5   # curvature smoothing
        bm = potrace.Bitmap(~m)                                                   # potracer traces False pixels
        plist = bm.trace(turdsize=int((1.5 * S) ** 2), turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY,
                         alphamax=1.1, opticurve=True, opttolerance=0.5)
        out = []
        for curve in plist:
            sp = curve.start_point
            cmds = [["M", float(sp.x), float(sp.y)]]
            for seg in curve.segments:
                if seg.is_corner:
                    cmds.append(["L", float(seg.c.x), float(seg.c.y)])
                    cmds.append(["L", float(seg.end_point.x), float(seg.end_point.y)])
                else:
                    cmds.append(["C", float(seg.c1.x), float(seg.c1.y), float(seg.c2.x), float(seg.c2.y),
                                 float(seg.end_point.x), float(seg.end_point.y)])
            cmds.append(["Z"])
            out.append(cmds)
        return out

    # 1) green square: exact rectangle
    shapes.append(dict(color=green.tolist(), rect=[X0, Y0, X1, Y1]))

    # 2) orange: boundary curve across the square + bottom edge, clipped to the square
    inside = np.zeros_like(cls, bool)
    inside[Y0:Y1, X0:X1] = True
    om = (cls == O) & inside
    top = []
    for x in range(X0, X1, 2):
        col = np.where(om[:, x])[0]
        t0 = int(col.min()) if len(col) else Y1
        lim = t0 - 2 * S
        while t0 - 1 > max(Y0, lim) and cls[t0 - 1, x] == B:
            t0 -= 1
        top.append(float(t0) if t0 < Y1 else float(Y1))
    top = np.array(top, np.float32)
    top = np.convolve(np.pad(top, 15, mode="edge"), np.ones(31) / 31, "valid")
    pts = [[X0 + 2 * i, float(t)] for i, t in enumerate(top)]
    pts = cv2.approxPolyDP(np.array(pts, np.float32).reshape(-1, 1, 2), 0.12 * S, False)[:, 0, :].tolist()
    pts[0][0], pts[-1][0] = X0, X1
    poly = pts + [[X1, Y1], [X0, Y1]]
    shapes.append(dict(color=orange.tolist(), polys=[[["M", *map(float, poly[0])]] + [["L", *map(float, q)] for q in poly[1:]] + [["Z"]]], clip=[X0, Y0, X1, Y1]))

    # 3) cream calligraphy inside the square (drawn over the orange)
    cream = (cls == B) & inside
    shapes.append(dict(color=bg.tolist(), polys=contours(cream), clip=[X0, Y0, X1, Y1]))

    # 4) ZEEN ARTS lettering below the square
    below = np.zeros_like(cls, bool)
    below[Y1 + 4 * S:, :] = True
    txt = (cls == G) & below
    shapes.append(dict(color=green.tolist(), polys=contours(txt)))

    # bounding box of everything
    allp = np.array([cm[-2:] for s in shapes for poly in s.get("polys", []) for cm in poly if cm[0] != "Z"] + [[X0, Y0], [X1, Y1]])
    bx0, by0 = allp.min(0)
    bx1, by1 = allp.max(0)
    data = dict(box=[float(bx0), float(by0), float(bx1), float(by1)], shapes=shapes)
    (ASSETS / "logo_vec.json").write_text(json.dumps(data))

    # SVG
    w, h = bx1 - bx0, by1 - by0
    def hexc(c):
        return "#%02x%02x%02x" % tuple(int(round(v)) for v in c)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{bx0:.0f} {by0:.0f} {w:.0f} {h:.0f}">',
             f'<defs><clipPath id="sq"><rect x="{X0}" y="{Y0}" width="{X1 - X0}" height="{Y1 - Y0}"/></clipPath></defs>']
    for s in shapes:
        if "rect" in s:
            a, b_, c_, d_ = s["rect"]
            parts.append(f'<rect x="{a}" y="{b_}" width="{c_ - a}" height="{d_ - b_}" fill="{hexc(s["color"])}"/>')
            continue
        dpath = " ".join(cm[0] + " ".join(f"{v:.1f}" for v in cm[1:]) for poly in s["polys"] for cm in poly)
        clip = ' clip-path="url(#sq)"' if s.get("clip") else ""
        parts.append(f'<path d="{dpath}" fill="{hexc(s["color"])}" fill-rule="evenodd"{clip}/>')
    parts.append("</svg>")
    (ASSETS / "logo.svg").write_text("\n".join(parts))
    print("square", sq, "shapes", [len(s.get("polys", [])) for s in shapes])


if __name__ == "__main__":
    main()
