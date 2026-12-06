#!/usr/bin/env python3
"""Draw the Cutest Puppy -- one chibi puppy, drawn entirely with code.

Pure Python standard library only: no Pillow, no third-party packages.
The grader runs `python3 -P -s /bot/main.py` in a plain python:3.13-slim
image, which ships no Pillow -- the Pillow version of this program died
there with `ModuleNotFoundError: No module named 'PIL'` (exit 1).
This file avoids the problem altogether: the picture is rasterised into
a bytearray framebuffer and encoded as PNG with zlib from the standard
library. No network, no clock, no randomness: fully deterministic.

Run:  python3 main.py        -> writes /output/entry.png (1024x1024)
"""

import binascii
import math
import os
import struct
import zlib

W = H = 1024
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT = os.path.join(OUT_DIR, "entry.png")

# ---- palette (same colours as the verified v2 render) ----------------------
CREAM = (255, 246, 236)      # main fur
FUR_LIGHT = (255, 252, 247)  # muzzle / belly highlight
TAN = (224, 170, 112)        # ears, eye patch, tail
TAN_DARK = (198, 140, 84)    # inner ear
BROWN = (96, 64, 44)         # outlines / paw lines
DARK = (56, 40, 30)          # pupils
PINK = (244, 150, 160)       # nose / bow
PINK_DEEP = (232, 118, 136)  # nose shade
TONGUE = (250, 158, 172)     # tongue
WHITE = (255, 255, 255)

# ---- framebuffer -----------------------------------------------------------
buf = bytearray(W * H * 3)


def hspan(y, x0, x1, color):
    """Opaque horizontal span [x0, x1] on row y (clipped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = y * W * 3 + x0 * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(color) * n


_TABLES = {}


def _blend_tables(color, alpha):
    """Per-channel lookup tables for compositing a fixed colour/alpha."""
    key = (color, alpha)
    t = _TABLES.get(key)
    if t is None:
        inv = 255 - alpha
        t = tuple(
            bytes((c * alpha + d * inv) // 255 for d in range(256))
            for c in color
        )
        _TABLES[key] = t
    return t


def hspan_alpha(y, x0, x1, color, alpha):
    """Translucent horizontal span: source colour over dst, fixed alpha."""
    if alpha <= 0:
        return
    if alpha >= 255:
        hspan(y, x0, x1, color)
        return
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    tr, tg, tb = _blend_tables(color, alpha)
    i = y * W * 3 + x0 * 3
    for _ in range(x1 - x0 + 1):
        buf[i] = tr[buf[i]]
        buf[i + 1] = tg[buf[i + 1]]
        buf[i + 2] = tb[buf[i + 2]]
        i += 3


def ellipse(cx, cy, rx, ry, color, alpha=255):
    """Axis-aligned filled ellipse, one span per row."""
    y0 = max(0, int(math.ceil(cy - ry)))
    y1 = min(H - 1, int(math.floor(cy + ry)))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        if alpha >= 255:
            hspan(y, cx - dx, cx + dx, color)
        else:
            hspan_alpha(y, cx - dx, cx + dx, color, alpha)


def disc(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def rotated_ellipse(cx, cy, rx, ry, angle_deg, color):
    """Filled ellipse rotated by angle_deg (clockwise as viewed).

    Solves the rotated-ellipse chord per row: with u = t*cos + dy*sin and
    v = -t*sin + dy*cos, u^2/rx^2 + v^2/ry^2 = 1 is quadratic in t.
    """
    th = math.radians(angle_deg)
    co, si = math.cos(th), math.sin(th)
    a2, b2 = float(rx * rx), float(ry * ry)
    A = co * co / a2 + si * si / b2
    y_ext = math.sqrt((rx * si) ** 2 + (ry * co) ** 2)
    y0 = max(0, int(math.ceil(cy - y_ext)))
    y1 = min(H - 1, int(math.floor(cy + y_ext)))
    for y in range(y0, y1 + 1):
        dy = y - cy
        B = 2.0 * dy * si * co * (1.0 / a2 - 1.0 / b2)
        C = dy * dy * (si * si / a2 + co * co / b2) - 1.0
        discr = B * B - 4.0 * A * C
        if discr <= 0.0:
            continue
        sq = math.sqrt(discr)
        t1 = (-B - sq) / (2.0 * A)
        t2 = (-B + sq) / (2.0 * A)
        hspan(y, cx + t1, cx + t2, color)


def polygon(points, color):
    """Scanline fill of a simple polygon (list of (x, y))."""
    ys = [p[1] for p in points]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(H - 1, int(math.floor(max(ys))))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hspan(y, xs[i], xs[i + 1], color)


def arc(cx, cy, rx, ry, start_deg, end_deg, color, width=1):
    """Arc outline: sample angles (clockwise from 3 o'clock, like Pillow)
    and plot a disc at each sample."""
    r = width / 2.0
    a0 = math.radians(start_deg)
    a1 = math.radians(end_deg)
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 2.0))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        disc(cx + rx * math.cos(a), cy + ry * math.sin(a), r, color)


def line(x1, y1, x2, y2, color, width=1):
    """Thick line: discs along the segment."""
    dx, dy = x2 - x1, y2 - y1
    steps = max(abs(dx), abs(dy), 1)
    r = width / 2.0
    for i in range(int(steps) + 1):
        t = i / steps
        disc(x1 + dx * t, y1 + dy * t, r, color)


# ---- soft overlays ---------------------------------------------------------
# Falloff table for a blurred ellipse: flat-topped (full strength inside
# q <= 0.55) then a smooth exponential edge, indexed by q * 64 where
# q = ((x-cx)/rx)^2 + ((y-cy)/ry)^2. Replaces GaussianBlur, which needs
# Pillow; visually the same soft glow.
_FALLOFF = bytes(
    255 if (i / 64.0) <= 0.55
    else max(0, min(255, round(255 * math.exp(-((i / 64.0) - 0.55) * 4.0))))
    for i in range(257)
)


def paint_background():
    """Warm gradient + two soft glows + ground shadow, one combined pass.

    The shadow is painted here (before the body) because the body covers
    its middle -- the visible result is identical, and it saves a pass.
    """
    top = (255, 233, 214)
    bottom = (255, 204, 178)
    # (cx, cy, rx, ry, colour, alpha)
    overlays = [
        (512.0, 450.0, 332.0, 330.0, (255, 250, 238), 90),   # big glow
        (862.0, 862.0, 162.0, 162.0, (255, 190, 160), 60),   # corner glow
        (515.0, 924.0, 185.0, 28.0, (120, 70, 40), 70),      # ground shadow
    ]
    qxs = [[((x - cx) / rx) ** 2 for x in range(W)] for (cx, cy, rx, ry, _, _) in overlays]
    qys = [[((y - cy) / ry) ** 2 for y in range(H)] for (cx, cy, rx, ry, _, _) in overlays]
    fall = _FALLOFF
    for y in range(H):
        t = y / (H - 1)
        r0 = int(top[0] + (bottom[0] - top[0]) * t)
        g0 = int(top[1] + (bottom[1] - top[1]) * t)
        b0 = int(top[2] + (bottom[2] - top[2]) * t)
        i = y * W * 3
        qy0, qy1, qy2 = qys[0][y], qys[1][y], qys[2][y]
        qx0, qx1, qx2 = qxs[0], qxs[1], qxs[2]
        for x in range(W):
            r, g, b = r0, g0, b0
            q = qx0[x] + qy0
            if q < 2.9:
                a = fall[min(256, int(q * 64))] * 90 // 255
                if a:
                    r += ((255 - r) * a) >> 8
                    g += ((250 - g) * a) >> 8
                    b += ((238 - b) * a) >> 8
            q = qx1[x] + qy1
            if q < 2.9:
                a = fall[min(256, int(q * 64))] * 60 // 255
                if a:
                    r += ((255 - r) * a) >> 8
                    g += ((190 - g) * a) >> 8
                    b += ((160 - b) * a) >> 8
            q = qx2[x] + qy2
            if q < 2.9:
                a = fall[min(256, int(q * 64))] * 70 // 255
                if a:
                    r += ((120 - r) * a) >> 8
                    g += ((70 - g) * a) >> 8
                    b += ((40 - b) * a) >> 8
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
            i += 3


def paint_vignette():
    """Gently darken the corners (strength 52/255 * 1.6, as in v2)."""
    dark = (122, 66, 44)
    strength = 52 / 255.0 * 1.6
    # factor table: t255[q * 128], q = ((x-512)/732)^2 + ((y-512)/732)^2
    vt = bytes(
        min(255, int(255 * strength * (1.0 - max(0.0, 1.0 - (k / 128.0) * 0.95))))
        for k in range(257)
    )
    qx = [((x - 512.0) / 732.0) ** 2 for x in range(W)]
    qy = [((y - 512.0) / 732.0) ** 2 for y in range(H)]
    for y in range(H):
        qyv = qy[y]
        i = y * W * 3
        for x in range(W):
            a = vt[min(256, int((qx[x] + qyv) * 128))]
            if a:
                buf[i] += ((dark[0] - buf[i]) * a) >> 8
                buf[i + 1] += ((dark[1] - buf[i + 1]) * a) >> 8
                buf[i + 2] += ((dark[2] - buf[i + 2]) * a) >> 8
            i += 3


# ---- PNG encoding (stdlib only) --------------------------------------------
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    return out + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + _chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---- puppy parts -----------------------------------------------------------
def draw_eye(cx, cy=468):
    """One huge glossy chibi eye centred at (cx, cy)."""
    ellipse(cx, cy, 64, 64, WHITE)                        # sclera ring
    ellipse(cx, cy, 54, 54, DARK)                         # glossy pupil
    ellipse(cx - 18, cy - 28, 16, 16, WHITE)              # main highlight
    ellipse(cx + 17, cy + 19, 9, 9, WHITE)                # sparkle
    arc(cx, cy - 4, 66, 66, 200, 340, BROWN, width=7)     # upper lash line
    outer = cx + 58 if cx > 512 else cx - 58
    direction = 1 if cx > 512 else -1
    line(outer, cy - 20, outer + 16 * direction, cy - 32, BROWN, width=6)
    line(outer, cy - 2, outer + 18 * direction, cy - 6, BROWN, width=6)


def draw_ear(side):
    """One long floppy ear: three nested ellipses, rotated outward.

    v2 drew the ear on a 340x460 layer centred at (170, 230) and rotated
    it by 28*side degrees (Pillow: counter-clockwise positive), then
    pasted it at (178, 250) / (506, 250). Clockwise-positive here, so
    the angle is -28*side; centres land at (348, 480) / (676, 480).
    """
    angle = -28 * side
    cx = 178 + 170 if side < 0 else 506 + 170
    cy = 250 + 230
    rotated_ellipse(cx, cy, 110, 210, angle, TAN)
    rotated_ellipse(cx, cy, 75, 160, angle, TAN_DARK)
    rotated_ellipse(cx, cy - 5, 50, 115, angle, TAN)


def main():
    paint_background()

    # ---- tail: tapered curl, discs along a quadratic curve -----------------
    p0, p1, p2 = (646, 810), (740, 790), (750, 700)
    for i in range(25):
        t = i / 24
        qx = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        qy = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        r = 27 - 19 * t
        disc(qx, qy, r, CREAM if t > 0.88 else TAN)

    # ---- body: small, sitting ----------------------------------------------
    ellipse(512, 810, 140, 120, CREAM)          # body
    ellipse(512, 830, 80, 90, FUR_LIGHT)        # belly
    ellipse(512, 730, 60, 30, TAN)              # chest patch

    # ---- floppy ears (behind the head) --------------------------------------
    for side in (-1, 1):
        draw_ear(side)

    # ---- head: big chibi head ----------------------------------------------
    ellipse(512, 470, 280, 242, CREAM)
    ellipse(389, 393, 97, 93, TAN)              # tan patch, left eye
    # hair tuft on top: soft rounded puffs, no sharp corners
    ellipse(495, 218, 29, 26, TAN)
    ellipse(527, 204, 31, 36, CREAM)
    ellipse(559, 215, 27, 27, CREAM)
    ellipse(510, 290, 130, 40, WHITE, alpha=46)  # top-of-head highlight

    # ---- eyes: huge, round, glossy -----------------------------------------
    for cx in (392, 632):
        draw_eye(cx)

    # ---- blush cheeks -------------------------------------------------------
    ellipse(338, 574, 42, 22, (248, 170, 175), alpha=110)
    ellipse(686, 574, 42, 22, (248, 170, 175), alpha=110)

    # ---- muzzle, nose, mouth, tongue ---------------------------------------
    ellipse(512, 598, 104, 70, FUR_LIGHT)                       # muzzle
    polygon([(472, 528), (552, 528), (512, 578)], PINK)         # nose
    disc(472, 528, 9, PINK)
    disc(552, 528, 9, PINK)
    disc(512, 578, 9, PINK)
    ellipse(499, 542, 13, 10, WHITE, alpha=110)                 # nose shine
    arc(492, 586, 20, 20, 10, 170, BROWN, width=6)              # mouth L
    arc(532, 586, 20, 20, 10, 170, BROWN, width=6)              # mouth R
    ellipse(512, 614, 24, 18, (120, 60, 55))                    # open mouth
    ellipse(512, 623, 20, 17, TONGUE)                           # tongue
    line(512, 610, 512, 636, PINK_DEEP, width=3)                # tongue line

    # ---- front paws ----------------------------------------------------------
    for cx in (448, 576):
        ellipse(cx, 890, 46, 38, CREAM)
        ellipse(cx, 868, 46, 16, WHITE, alpha=60)
        line(cx - 14, 884, cx - 14, 916, BROWN, width=5)
        line(cx + 14, 884, cx + 14, 916, BROWN, width=5)

    # ---- little pink bow on the right ear -----------------------------------
    bx, by = 700, 330
    polygon([(bx, by), (bx - 52, by - 26), (bx - 52, by + 26)], PINK)
    polygon([(bx, by), (bx + 52, by - 26), (bx + 52, by + 26)], PINK)
    ellipse(bx, by, 14, 14, PINK_DEEP)

    paint_vignette()

    os.makedirs(OUT_DIR, exist_ok=True)
    size = write_png(OUT)
    print("wrote", OUT, (W, H), size, "bytes")


if __name__ == "__main__":
    main()
