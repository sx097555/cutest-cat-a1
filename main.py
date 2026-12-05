#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry.

Draws a cute ginger kitten hugging a red ball of yarn, head tilted,
looking at the viewer -- pure Python standard library only (zlib +
struct hand-rolled PNG encoder, small rasterizer). Writes
/output/entry.png (1024x1024, <= 1 MiB).
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def px(x, y):
    return (int(y) * W + int(x)) * 3


def set_px(x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        i = px(x, y)
        buf[i], buf[i + 1], buf[i + 2] = c


def blend_px(x, y, c, a):
    """Alpha-blend colour c (0..255 RGB tuple) over the pixel, a 0..1."""
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        i = px(x, y)
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def fill_circle(cx, cy, r, c, alpha=1.0):
    r = int(r)
    for y in range(int(cy) - r, int(cy) + r + 1):
        dy = y - cy
        dx = int((r * r - dy * dy) ** 0.5) if abs(dy) <= r else 0
        for x in range(int(cx) - dx, int(cx) + dx + 1):
            if alpha >= 1.0:
                set_px(x, y, c)
            else:
                blend_px(x, y, c, alpha)


def fill_ellipse(cx, cy, rx, ry, c, alpha=1.0):
    for y in range(int(cy) - int(ry), int(cy) + int(ry) + 1):
        dy = (y - cy) / ry
        if abs(dy) > 1:
            continue
        dx = int(rx * (1 - dy * dy) ** 0.5)
        for x in range(int(cx) - dx, int(cx) + dx + 1):
            if alpha >= 1.0:
                set_px(x, y, c)
            else:
                blend_px(x, y, c, alpha)


def fill_poly(points, c):
    """Scanline polygon fill."""
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, y0p = points[i]
            x1, y1p = points[(i + 1) % n]
            if (y0p <= y < y1p) or (y1p <= y < y0p):
                t = (y - y0p) / (y1p - y0p)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                set_px(x, y, c)


def thick_line(x0, y0, x1, y1, c, w):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def ellipse_outline(cx, cy, rx, ry, c, w, a0=0.0, a1=6.2832):
    steps = 220
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        fill_circle(cx + rx * math.cos(a), cy + ry * math.sin(a), w / 2, c)


def curve_points(p0, p1, p2, n=60):
    """Quadratic bezier sample points."""
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def thick_curve(p0, p1, p2, c, w):
    for (x, y) in curve_points(p0, p1, p2):
        fill_circle(x, y, w / 2, c)


# ---- palette -------------------------------------------------------------
BG_TOP = (255, 231, 186)
BG_BOT = (255, 205, 150)
GLOW = (255, 248, 225)
FUR = (246, 165, 92)        # ginger
FUR_DARK = (222, 127, 51)    # stripes / outline
FUR_LIGHT = (252, 232, 200)  # belly / muzzle
EAR_PINK = (247, 168, 168)
NOSE = (232, 106, 122)
EYE_GREEN = (111, 162, 135)
PUPIL = (31, 42, 31)
YARN = (228, 87, 46)
YARN_DARK = (178, 58, 29)
TEXT_C = (138, 90, 51)
WHISKER = (122, 74, 33)
HEART = (242, 139, 139)
BLUSH = (244, 150, 130)

# ---- background: warm vertical gradient + soft sun glow ------------------
for y in range(H):
    t = y / (H - 1)
    r = int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * t)
    g = int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * t)
    b = int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * t)
    i = y * W * 3
    buf[i:i + W * 3] = bytes((r, g, b)) * W

# soft glow, upper left (single radial pass)
gx, gy, gr = 300, 170, 420
for y in range(max(0, gy - gr), min(H, gy + gr + 1)):
    for x in range(max(0, gx - gr), min(W, gx + gr + 1)):
        d = math.hypot(x - gx, y - gy) / gr
        if d < 1:
            blend_px(x, y, GLOW, 0.11 * (1 - d))

# floor shadow under the cat
fill_ellipse(512, 905, 330, 42, (196, 130, 74), alpha=0.28)

# ---- tail: curled around the right side, behind the body -----------------
tail_pts = curve_points((690, 830), (880, 880), (905, 700), n=40)
for (x, y) in tail_pts:
    fill_circle(x, y, 36, FUR)
# tabby rings: thin dark bands across the tail
for idx in (12, 24, 33):
    x, y = tail_pts[idx]
    fill_circle(x, y, 37, FUR_DARK)
    fill_circle(x, y, 29, FUR)
fill_circle(905, 700, 38, FUR)          # tail tip
fill_circle(905, 700, 13, FUR_LIGHT)    # small pale tip

# ---- body: sitting kitten -------------------------------------------------
fill_ellipse(512, 720, 235, 215, FUR_DARK)   # outline
fill_ellipse(512, 716, 225, 205, FUR)        # body
fill_ellipse(512, 760, 150, 140, FUR_LIGHT)  # pale belly
# body stripes
for (sx, sy) in [(320, 640), (330, 720), (704, 640), (694, 720)]:
    fill_ellipse(sx, sy, 26, 12, FUR_DARK)
fill_ellipse(512, 560, 60, 16, FUR_DARK)     # chest stripe

# ---- ears (behind head) ---------------------------------------------------
fill_poly([(392, 268), (386, 132), (478, 226)], FUR_DARK)
fill_poly([(632, 268), (638, 132), (546, 226)], FUR_DARK)
fill_poly([(398, 258), (394, 158), (462, 224)], FUR)
fill_poly([(626, 258), (630, 158), (562, 224)], FUR)
fill_poly([(404, 244), (402, 178), (448, 220)], EAR_PINK)
fill_poly([(620, 244), (622, 178), (576, 220)], EAR_PINK)

# ---- head (slight tilt: right side a touch lower) -------------------------
fill_circle(512, 378, 192, FUR_DARK)     # outline
fill_circle(512, 375, 182, FUR)
# forehead stripes
fill_poly([(470, 205), (486, 205), (478, 258)], FUR_DARK)
fill_poly([(512, 198), (528, 198), (520, 252)], FUR_DARK)
fill_poly([(554, 205), (570, 205), (562, 258)], FUR_DARK)
# muzzle patch
fill_ellipse(512, 470, 96, 62, FUR_LIGHT)

# ---- eyes: big, green, looking at you ------------------------------------
for (ex, ey) in [(428, 372), (594, 388)]:
    fill_ellipse(ex, ey, 48, 54, (255, 255, 255))
    fill_circle(ex, ey + 2, 35, EYE_GREEN)
    fill_circle(ex, ey + 2, 17, PUPIL)
    fill_circle(ex - 13, ey - 13, 11, (255, 255, 255))   # main highlight
    fill_circle(ex + 12, ey + 14, 5, (255, 255, 255))    # sparkle

# ---- nose, mouth -----------------------------------------------------------
fill_poly([(490, 452), (534, 452), (512, 478)], NOSE)
thick_line(512, 478, 512, 494, WHISKER, 5)
thick_curve((512, 494), (498, 512), (484, 506), WHISKER, 5)
thick_curve((512, 494), (526, 512), (540, 506), WHISKER, 5)

# ---- whiskers ---------------------------------------------------------------
for (x0, y0, x1, y1) in [
    (352, 448, 238, 420), (350, 470, 236, 468), (354, 492, 244, 516),
    (672, 462, 786, 436), (674, 484, 788, 484), (670, 506, 780, 530),
]:
    thick_line(x0, y0, x1, y1, WHISKER, 4)

# ---- soft cheek blush (warmth / personality) ------------------------------
fill_circle(372, 468, 26, BLUSH, alpha=0.35)
fill_circle(652, 484, 26, BLUSH, alpha=0.35)

# ---- yarn ball, held between the front paws -------------------------------
fill_circle(512, 792, 96, YARN_DARK)
fill_circle(512, 790, 90, YARN)
ellipse_outline(512, 790, 88, 34, YARN_DARK, 7)
ellipse_outline(512, 790, 88, 62, YARN_DARK, 7)
ellipse_outline(512, 790, 52, 88, YARN_DARK, 7)
ellipse_outline(512, 790, 78, 88, YARN_DARK, 7, a0=0.4, a1=2.6)
fill_circle(478, 756, 14, (255, 255, 255))  # yarn sheen
# loose strand trailing off the ball
thick_curve((596, 830), (700, 880), (800, 852), YARN_DARK, 8)
thick_curve((596, 830), (700, 880), (800, 852), YARN, 5)

# ---- front paws hugging the ball -------------------------------------------
fill_ellipse(428, 812, 58, 46, FUR_DARK)
fill_ellipse(428, 810, 52, 40, FUR)
fill_ellipse(596, 812, 58, 46, FUR_DARK)
fill_ellipse(596, 810, 52, 40, FUR)
# toe beans
for (tx, ty) in [(412, 826), (430, 830), (448, 826),
                 (580, 826), (598, 830), (616, 826)]:
    fill_circle(tx, ty, 7, EAR_PINK)

# ---- little heart floating by the yarn --------------------------------------
fill_circle(700, 606, 20, HEART)
fill_circle(732, 606, 20, HEART)
fill_poly([(684, 616), (748, 616), (716, 656)], HEART)

# ---- handwritten-style caption ----------------------------------------------
FONT = {
    "h": ["10001", "10001", "11111", "10001", "10001", "10001", "10001"],
    "u": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "g": ["01110", "10001", "10001", "10001", "01111", "00001", "01110"],
    "m": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "e": ["01110", "10001", "11111", "10000", "10001", "10001", "01110"],
}


def draw_text(text, cx, y, scale, c):
    total = sum((6 if ch == " " else 6) for ch in text) - 1
    x = cx - total * scale // 2
    for ch in text:
        if ch != " ":
            glyph = FONT[ch]
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] == "1":
                        for dy in range(scale):
                            for dx in range(scale):
                                set_px(x + col * scale + dx,
                                       y + row * scale + dy, c)
        x += 6 * scale


draw_text("hug me", 512, 948, 5, TEXT_C)

# ---- PNG encode (stdlib only) ----------------------------------------------
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


raw = bytearray()
for y in range(H):
    raw.append(0)  # filter: none
    raw += buf[y * W * 3:(y + 1) * W * 3]

png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
png += chunk(b"IEND", b"")

os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print("wrote /output/entry.png", len(png), "bytes,", W, "x", H)
