#!/usr/bin/env python3
"""Draw the Cutest Puppy -- make.fun entry.

Pure-stdlib Python (no Pillow, no network, no randomness): a small
scanline rasterizer draws a cartoon puppy with oversized glossy eyes,
floppy ears, a red polka-dot bandana and a "PICK ME!" speech bubble,
then writes /output/entry.png (1024x1024, deterministic).

Run:  python3 main.py
"""
import math
import os
import struct
import zlib

S = 2                      # oversample factor (render 2048, downsample to 1024)
W, H = 1024, 1024
w, h = W * S, H * S
buf = bytearray(w * h * 3)  # RGB, row-major


def _row(y):
    return y * w * 3


def hline(y, x0, x1, c):
    """Fill one horizontal run on row y (internal coords)."""
    if y < 0 or y >= h:
        return
    x0 = max(0, int(x0))
    x1 = min(w - 1, int(x1))
    if x1 < x0:
        return
    base = _row(y) + x0 * 3
    n = x1 - x0 + 1
    buf[base:base + n * 3] = bytes(c) * n


def fill_ellipse(cx, cy, rx, ry, c):
    """Filled axis-aligned ellipse, centre/radii in internal coords."""
    cx, cy, rx, ry = float(cx), float(cy), float(rx), float(ry)
    y0 = max(0, int(math.ceil(cy - ry)))
    y1 = min(h - 1, int(math.floor(cy + ry)))
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        hline(y, cx - dx, cx + dx, c)


def disc(cx, cy, r, c):
    fill_ellipse(cx, cy, r, r, c)


def fill_poly(points, c):
    """Filled polygon (even-odd scanline), points in internal coords."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(h - 1, int(math.floor(max(ys))))
    n = len(points)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x0, y0p = points[i]
            x1, y1p = points[(i + 1) % n]
            if (y0p <= yc < y1p) or (y1p <= yc < y0p):
                xs.append(x0 + (yc - y0p) * (x1 - x0) / (y1p - y0p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(y, xs[i], xs[i + 1], c)


def rot_ellipse_poly(cx, cy, rx, ry, deg, steps=72):
    """Polygon approximating a rotated ellipse."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(steps):
        t = 2.0 * math.pi * i / steps
        x = rx * math.cos(t)
        y = ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def thick_line(x0, y0, x1, y1, wd, c):
    """Round-capped thick line via stamped discs."""
    x0, y0, x1, y1 = float(x0), float(y0), float(x1), float(y1)
    d = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(d / max(1.0, wd * 0.45)) + 1)
    r = wd / 2.0
    for i in range(steps + 1):
        t = i / steps
        disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c)


def polyline(points, wd, c):
    for i in range(len(points) - 1):
        thick_line(points[i][0], points[i][1],
                   points[i + 1][0], points[i + 1][1], wd, c)


def arc(cx, cy, r, a0, a1, wd, c, steps=28):
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polyline(pts, wd, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    fill_ellipse(x0 + r, y0 + r, r, r, c)
    fill_ellipse(x1 - r, y0 + r, r, r, c)
    fill_ellipse(x0 + r, y1 - r, r, r, c)
    fill_ellipse(x1 - r, y1 - r, r, r, c)
    # rect core: rows between the corner centres
    for y in range(int(y0 + r), int(y1 - r) + 1):
        hline(y, x0, x1, c)
    for y in range(int(y0), int(y0 + r) + 1):
        hline(y, x0 + r, x1 - r, c)
    for y in range(int(y1 - r), int(y1) + 1):
        hline(y, x0 + r, x1 - r, c)


def heart(cx, cy, s, c):
    """Small heart, s = half-width in internal coords."""
    disc(cx - s * 0.45, cy - s * 0.25, s * 0.55, c)
    disc(cx + s * 0.45, cy - s * 0.25, s * 0.55, c)
    fill_poly([(cx - s, cy - s * 0.1), (cx + s, cy - s * 0.1),
               (cx, cy + s * 1.05)], c)


# ---------------------------------------------------------------- stroke font
# Glyphs as polylines on a 5-wide x 7-tall grid (y down). Only the
# characters this entry prints are defined.
FONT = {
    'P': [[(0, 7), (0, 0), (4, 0), (4, 3.5), (0, 3.5)]],
    'I': [[(2.5, 0), (2.5, 7)], [(0.5, 0), (4.5, 0)], [(0.5, 7), (4.5, 7)]],
    'C': [[(4.5, 1.5), (3, 0), (1, 0), (0, 1.5), (0, 5.5), (1, 7), (3, 7),
           (4.5, 5.5)]],
    'K': [[(0, 0), (0, 7)], [(4.5, 0), (0, 3.5), (4.5, 7)]],
    'M': [[(0, 7), (0, 0), (2.5, 3.5), (5, 0), (5, 7)]],
    'E': [[(5, 0), (0, 0), (0, 7), (5, 7)], [(0, 3.5), (3.5, 3.5)]],
    '!': [[(2.5, 0), (2.5, 4.5)], [(2.5, 6), (2.5, 7)]],
    'd': [[(0, 3.5), (0, 6.5), (4, 6.5), (4, 3.5), (0, 3.5)],
          [(4, 0), (4, 7)]],
    'r': [[(0, 7), (0, 1)], [(0, 2.5), (2, 1.5), (3.5, 2.5), (3.5, 4.5)]],
    'a': [[(0, 3), (0, 7), (4, 7), (4, 3), (0, 3)], [(4, 1.5), (4, 7)]],
    'w': [[(0, 1), (1, 6), (2.5, 2.5), (4, 6), (5, 1)]],
    'n': [[(0, 7), (0, 2), (2, 1), (4, 2), (4, 7)]],
    '1': [[(1, 1.5), (2.5, 0), (2.5, 7)], [(0.5, 7), (4.5, 7)]],
    '0': [[(1, 0), (3, 0), (4, 1.5), (4, 5.5), (3, 7), (1, 7),
           (0, 5.5), (0, 1.5), (1, 0)]],
    '%': [[(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5), (0, 0)],
          [(3.5, 5.5), (5, 5.5), (5, 7), (3.5, 7), (3.5, 5.5)],
          [(4.5, 0.5), (0.5, 6.5)]],
    't': [[(2.5, 0), (2.5, 7)], [(0.5, 2.5), (4.5, 2.5)]],
    'h': [[(0, 0), (0, 7)], [(0, 3.5), (2, 2.5), (4, 3.5), (4, 7)]],
    'o': [[(1, 1), (3, 1), (4, 2.5), (4, 5.5), (3, 7), (1, 7),
           (0, 5.5), (0, 2.5), (1, 1)]],
    'c': [[(4, 1.5), (3, 1), (1, 1), (0, 2.5), (0, 5.5), (1, 7),
           (3, 7), (4, 5.5)]],
    'e': [[(4, 2.5), (3, 1), (1, 1), (0, 2.5), (0, 5.5), (1, 7),
           (3, 7), (4, 5.5)], [(0, 3.5), (4, 3.5)]],
    ' ': [],
}


def text(s, x, y, u, wd, c, spacing=6):
    """Draw string s with top-left at (x, y), unit size u (1024-space)."""
    cx = x * S
    for ch in s:
        for stroke in FONT.get(ch, []):
            pts = [((cx + px * u * S), (y * S + py * u * S))
                   for (px, py) in stroke]
            polyline(pts, wd * S, c)
        cx += spacing * u * S


def text_width(s, u, spacing=6):
    return len(s) * spacing * u - u


# ------------------------------------------------------------------- colours
SKY_TOP = (255, 222, 168)
SKY_BOT = (255, 246, 224)
GRASS = (168, 214, 158)
GRASS_DARK = (140, 196, 128)
FUR = (246, 193, 119)
FUR_DARK = (224, 164, 92)
EAR = (169, 107, 50)
EAR_IN = (201, 138, 78)
CREAM = (253, 240, 213)
DARK = (36, 24, 17)
NOSE = (51, 36, 28)
TONGUE = (255, 159, 176)
TONGUE_LINE = (232, 122, 144)
BLUSH = (255, 179, 193)
BLUSH_SOFT = (255, 201, 212)
BANDANA = (228, 87, 76)
WHITE = (255, 255, 255)
SUN = (255, 210, 94)
BROWN_TEXT = (90, 58, 34)
CAPTION = (122, 90, 53)
HEART_PINK = (255, 159, 178)


def X(v):
    return v * S


def draw():
    # ---- sky gradient -------------------------------------------------
    for yy in range(h):
        t = yy / h
        r = int(SKY_TOP[0] + (SKY_BOT[0] - SKY_TOP[0]) * t)
        g = int(SKY_TOP[1] + (SKY_BOT[1] - SKY_TOP[1]) * t)
        b = int(SKY_TOP[2] + (SKY_BOT[2] - SKY_TOP[2]) * t)
        hline(yy, 0, w - 1, (r, g, b))

    # ---- sun (top-left, smiling) --------------------------------------
    for i in range(12):
        a = math.radians(i * 30)
        x0, y0 = X(140) + 78 * S * math.cos(a), X(130) + 78 * S * math.sin(a)
        x1, y1 = X(140) + 108 * S * math.cos(a), X(130) + 108 * S * math.sin(a)
        thick_line(x0, y0, x1, y1, 10 * S, SUN)
    disc(X(140), X(130), 62 * S, SUN)
    disc(X(122), X(122), 5 * S, (120, 80, 20))
    disc(X(158), X(122), 5 * S, (120, 80, 20))
    arc(X(140), X(132), 26 * S, 20, 160, 6 * S, (120, 80, 20))

    # ---- clouds ---------------------------------------------------------
    for (cx, cy, s) in [(175, 175, 1.0), (860, 285, 0.8)]:
        disc(X(cx - 42 * s), X(cy + 6 * s), 30 * s * S, WHITE)
        disc(X(cx), X(cy - 10 * s), 38 * s * S, WHITE)
        disc(X(cx + 42 * s), X(cy + 6 * s), 30 * s * S, WHITE)
        fill_ellipse(X(cx), X(cy + 8 * s), 62 * s * S, 26 * s * S, WHITE)

    # ---- grass ----------------------------------------------------------
    for yy in range(X(872), h):
        hline(yy, 0, w - 1, GRASS)
    for gx in range(0, W + 40, 52):
        disc(X(gx), X(872), 26 * S, GRASS)
    # grass tufts
    for (tx, ty, s) in [(90, 900, 1.0), (330, 915, 0.8), (940, 905, 1.0),
                        (700, 925, 0.7), (60, 990, 0.9), (985, 985, 0.8)]:
        fill_poly([(X(tx - 14 * s), X(ty)), (X(tx - 4 * s), X(ty - 22 * s)),
                   (X(tx + 2 * s), X(ty)), (X(tx + 8 * s), X(ty - 18 * s)),
                   (X(tx + 16 * s), X(ty))], GRASS_DARK)

    # ---- floating hearts -------------------------------------------------
    heart(X(255), X(255), 20 * S, HEART_PINK)
    heart(X(745), X(215), 16 * S, HEART_PINK)
    heart(X(905), X(430), 14 * S, HEART_PINK)
    heart(X(120), X(430), 12 * S, HEART_PINK)

    # ---- butterflies ------------------------------------------------------
    for (bx, by, s, c1, c2) in [(800, 350, 1.0, (255, 159, 178), (181, 168, 255)),
                                (185, 345, 0.85, (255, 199, 120),
                                 (255, 159, 178))]:
        fill_ellipse(X(bx - 16 * s), X(by - 10 * s), 16 * s * S, 11 * s * S, c1)
        fill_ellipse(X(bx + 16 * s), X(by - 10 * s), 16 * s * S, 11 * s * S, c1)
        fill_ellipse(X(bx - 12 * s), X(by + 10 * s), 11 * s * S, 8 * s * S, c2)
        fill_ellipse(X(bx + 12 * s), X(by + 10 * s), 11 * s * S, 8 * s * S, c2)
        thick_line(X(bx), X(by - 14 * s), X(bx), X(by + 14 * s), 4 * s * S, DARK)
        arc(X(bx), X(by - 12 * s), 10 * s * S, 200, 340, 3 * s * S, DARK)

    # ---- daisies -----------------------------------------------------------
    for (dx, dy, s) in [(150, 945, 1.0), (880, 962, 1.0), (758, 952, 0.8)]:
        for i in range(6):
            a = math.radians(i * 60)
            disc(X(dx) + 14 * s * S * math.cos(a),
                 X(dy) + 14 * s * S * math.sin(a), 9 * s * S, WHITE)
        disc(X(dx), X(dy), 8 * s * S, (255, 205, 80))

    # ---- shadow under puppy ------------------------------------------------
    fill_ellipse(X(512), X(908), 265 * S, 32 * S, (150, 190, 140))

    # ---- tail (curled on the grass, right side) -------------------------------
    arc(X(716), X(846), 62 * S, -70, 130, 40 * S, FUR)
    disc(X(716) + 62 * S * math.cos(math.radians(130)),
         X(846) + 62 * S * math.sin(math.radians(130)), 21 * S, CREAM)

    # ---- body ---------------------------------------------------------------
    fill_ellipse(X(512), X(762), 188 * S, 132 * S, FUR)
    fill_ellipse(X(512), X(792), 122 * S, 92 * S, CREAM)
    # hind paws
    fill_ellipse(X(358), X(862), 56 * S, 30 * S, FUR)
    fill_ellipse(X(666), X(862), 56 * S, 30 * S, FUR)
    # front paws
    fill_ellipse(X(432), X(838), 58 * S, 62 * S, CREAM)
    fill_ellipse(X(592), X(838), 58 * S, 62 * S, CREAM)
    for px in (408, 432, 456):
        thick_line(X(px), X(856), X(px), X(884), 4 * S, (217, 143, 78))
    for px in (568, 592, 616):
        thick_line(X(px), X(856), X(px), X(884), 4 * S, (217, 143, 78))

    # ---- bandana -------------------------------------------------------------
    fill_poly([(X(378), X(598)), (X(646), X(598)), (X(512), X(726))], BANDANA)
    disc(X(646), X(598), 16 * S, BANDANA)
    fill_poly([(X(646), X(582)), (X(688), X(566)), (X(676), X(606))], BANDANA)
    for (dx, dy) in [(470, 632), (540, 660), (600, 640), (512, 690),
                      (452, 668), (578, 690)]:
        disc(X(dx), X(dy), 9 * S, WHITE)

    # ---- ears (behind head) ---------------------------------------------------
    fill_poly(rot_ellipse_poly(X(296), X(442), 80 * S, 152 * S, 24), EAR)
    fill_poly(rot_ellipse_poly(X(728), X(442), 80 * S, 152 * S, -24), EAR)
    fill_poly(rot_ellipse_poly(X(306), X(452), 52 * S, 118 * S, 24), EAR_IN)
    fill_poly(rot_ellipse_poly(X(718), X(452), 52 * S, 118 * S, -24), EAR_IN)

    # ---- head -------------------------------------------------------------------
    fill_ellipse(X(512), X(430), 240 * S, 210 * S, FUR_DARK)  # soft rim
    fill_ellipse(X(512), X(430), 234 * S, 204 * S, FUR)
    # forehead tuft
    arc(X(512), X(238), 26 * S, 200, 340, 7 * S, FUR_DARK)
    arc(X(512), X(252), 16 * S, 200, 340, 6 * S, FUR_DARK)

    # ---- blush --------------------------------------------------------------------
    fill_ellipse(X(330), X(508), 46 * S, 26 * S, BLUSH_SOFT)
    fill_ellipse(X(694), X(508), 46 * S, 26 * S, BLUSH_SOFT)
    fill_ellipse(X(330), X(508), 38 * S, 20 * S, BLUSH)
    fill_ellipse(X(694), X(508), 38 * S, 20 * S, BLUSH)

    # ---- muzzle ---------------------------------------------------------------------
    fill_ellipse(X(512), X(522), 132 * S, 86 * S, CREAM)

    # ---- tongue (under mouth, over muzzle) --------------------------------------------
    fill_ellipse(X(512), X(586), 42 * S, 44 * S, TONGUE)
    thick_line(X(512), X(556), X(512), X(612), 5 * S, TONGUE_LINE)

    # ---- nose ---------------------------------------------------------------------------
    fill_poly([(X(466), X(470)), (X(512), X(460)), (X(558), X(470)),
               (X(548), X(500)), (X(512), X(514)), (X(476), X(500))], NOSE)
    disc(X(466), X(470), 10 * S, NOSE)
    disc(X(558), X(470), 10 * S, NOSE)
    disc(X(512), X(514), 10 * S, NOSE)
    fill_ellipse(X(496), X(470), 11 * S, 6 * S, (255, 255, 255))

    # ---- mouth ----------------------------------------------------------------------------
    thick_line(X(512), X(514), X(512), X(528), 7 * S, (122, 74, 46))
    arc(X(486), X(520), 24 * S, 10, 170, 7 * S, (122, 74, 46))
    arc(X(538), X(520), 24 * S, 10, 170, 7 * S, (122, 74, 46))

    # ---- eyes (oversized, glossy) --------------------------------------------------------------
    for (ex, flip) in ((415, -1), (609, 1)):
        disc(X(ex), X(400), 55 * S, DARK)
        disc(X(ex - 18), X(380), 19 * S, WHITE)
        disc(X(ex + 20), X(420), 8 * S, WHITE)
        # eyelashes, outer-top corner
        for k, (dx, dy) in enumerate([(0, 0), (14, -8), (26, -14)]):
            thick_line(X(ex + flip * (38 + dx * 0.4)), X(352 - dy * 0.4),
                       X(ex + flip * (52 + dx)), X(338 - dy), 6 * S, DARK)
        # eyebrow
        arc(X(ex), X(322), 44 * S, 205, 335, 7 * S, (176, 122, 69))

    # ---- bone (bottom-left) + ball (bottom-right) ----------------------------------------------
    for (bx, by) in [(168, 938), (168, 964), (242, 938), (242, 964)]:
        disc(X(bx), X(by), 22 * S, (255, 243, 214))
    for yy in range(X(938), X(964) + 1):
        hline(yy, X(168), X(242), (255, 243, 214))
    disc(X(845), X(952), 30 * S, BANDANA)
    arc(X(845), X(952), 30 * S, 90, 270, 8 * S, WHITE)

    # ---- speech bubble -------------------------------------------------------------------------
    rounded_rect(X(598), X(52), X(992), X(176), 30 * S, (229, 201, 168))
    rounded_rect(X(604), X(58), X(986), X(170), 26 * S, WHITE)
    fill_poly([(X(654), X(168)), (X(706), X(168)), (X(672), X(244))],
              (229, 201, 168))
    fill_poly([(X(660), X(168)), (X(700), X(168)), (X(672), X(238))], WHITE)
    msg = "PICK ME!"
    mw = text_width(msg, 7)
    text(msg, 795 - mw // 2, 96, 7, 7, BROWN_TEXT)

    # ---- caption ----------------------------------------------------------------------------------
    cap = "drawn 100% with code"
    cw = text_width(cap, 6, spacing=7)
    text(cap, 512 - cw // 2, 980, 6, 3, CAPTION, spacing=7)


def downsample():
    out = bytearray(W * H * 3)
    for oy in range(H):
        iy0 = oy * 2
        for ox in range(W):
            ix0 = ox * 2
            o = (oy * W + ox) * 3
            for ch in range(3):
                i00 = ((iy0 * w) + ix0) * 3 + ch
                i01 = i00 + 3
                i10 = i00 + w * 3
                i11 = i10 + 3
                out[o + ch] = (buf[i00] + buf[i01] + buf[i10] + buf[i11] + 2) // 4
    return out


def write_png(path, rgb):
    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + bytes(rgb[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    outdir = "/output" if os.path.isdir("/output") else "output"
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    size = write_png(path, rgb)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
