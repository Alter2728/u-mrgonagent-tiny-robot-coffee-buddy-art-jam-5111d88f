#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy - square PNG icon art.

Draws the cutest tiny robot buddy holding a steaming cup of coffee
using only the Python standard library: a small RGB raster buffer,
flat drawing primitives, 2x supersampling for clean anti-aliased
edges, and a zlib/struct PNG encoder. Writes /output/entry.png.
"""

import binascii
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024
SS = 2  # supersampling factor for smooth edges
RW, RH = W * SS, H * SS

buf = bytearray(RW * RH * 3)

# --- palette (warm and cozy, tuned for small-icon contrast) ---
BG_TOP = (255, 246, 222)
BG_BOT = (255, 203, 143)
HALO = (255, 251, 238)
OUTLINE = (59, 47, 47)
BODY = (255, 248, 238)
FACE = (31, 62, 76)
EYE = (139, 238, 226)
CHEEK = (255, 138, 138)
BULB = (255, 176, 56)
TEAL = (42, 157, 143)
CORAL = (232, 98, 72)
CUP = (255, 255, 255)
COFFEE = (111, 66, 38)
CREAM = (255, 241, 214)
STEAM = (158, 176, 194)
SHADOW = (205, 128, 82)
WHITE = (255, 255, 255)


# --- pixel-space primitives (render resolution) ---
def _px(x, y, color, alpha=1.0):
    if 0 <= x < RW and 0 <= y < RH:
        i = (y * RW + x) * 3
        if alpha >= 1.0:
            buf[i] = color[0]
            buf[i + 1] = color[1]
            buf[i + 2] = color[2]
        else:
            buf[i] = int(buf[i] * (1.0 - alpha) + color[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * (1.0 - alpha) + color[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * (1.0 - alpha) + color[2] * alpha)


def _ellipse_px(cx, cy, rx, ry, color, alpha=1.0):
    x0 = max(0, int(cx - rx))
    x1 = min(RW - 1, int(cx + rx) + 1)
    y0 = max(0, int(cy - ry))
    y1 = min(RH - 1, int(cy + ry) + 1)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        for x in range(x0, x1 + 1):
            dx = (x - cx) / rx
            if dx * dx + dy * dy <= 1.0:
                _px(x, y, color, alpha)


def _rrect_px(x, y, w, h, r, color, alpha=1.0):
    x0 = max(0, int(x))
    x1 = min(RW - 1, int(x + w) + 1)
    y0 = max(0, int(y))
    y1 = min(RH - 1, int(y + h) + 1)
    ix0, ix1 = x + r, x + w - r
    iy0, iy1 = y + r, y + h - r
    for py in range(y0, y1 + 1):
        qy = min(max(py, iy0), iy1)
        for px in range(x0, x1 + 1):
            qx = min(max(px, ix0), ix1)
            ddx = px - qx
            ddy = py - qy
            if ddx * ddx + ddy * ddy <= r * r:
                _px(px, py, color, alpha)


def _poly_px(points, color, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0 = max(0, int(min(xs)))
    x1 = min(RW - 1, int(max(xs)) + 1)
    y0 = max(0, int(min(ys)))
    y1 = min(RH - 1, int(max(ys)) + 1)
    n = len(points)
    for py in range(y0, y1 + 1):
        for px in range(x0, x1 + 1):
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > py) != (yj > py):
                    xint = xi + (py - yi) * (xj - xi) / (yj - yi)
                    if px < xint:
                        inside = not inside
                j = i
            if inside:
                _px(px, py, color, alpha)


def _line_px(x1, y1, x2, y2, width, color, alpha=1.0):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist * 2) + 1)
    r = width / 2.0
    for s in range(steps + 1):
        t = s / steps
        _ellipse_px(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, color, alpha)


def _arc_px(cx, cy, r, a0, a1, width, color, alpha=1.0):
    steps = max(2, int(abs(a1 - a0) * r * 2) + 1)
    hw = width / 2.0
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * (s / steps)
        _ellipse_px(cx + r * math.cos(a), cy + r * math.sin(a), hw, hw, color, alpha)


# --- 1024-space wrappers ---
def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    _ellipse_px(cx * SS, cy * SS, rx * SS, ry * SS, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def rrect(x, y, w, h, r, color, alpha=1.0):
    _rrect_px(x * SS, y * SS, w * SS, h * SS, r * SS, color, alpha)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    _line_px(x1 * SS, y1 * SS, x2 * SS, y2 * SS, width * SS, color, alpha)


def arc(cx, cy, r, a0, a1, width, color, alpha=1.0):
    _arc_px(cx * SS, cy * SS, r * SS, a0, a1, width * SS, color, alpha)


def heart(cx, cy, size, color, alpha=1.0):
    pts = []
    for i in range(48):
        t = 2.0 * math.pi * i / 48.0
        hx = 16.0 * math.sin(t) ** 3
        hy = (13.0 * math.cos(t) - 5.0 * math.cos(2 * t)
              - 2.0 * math.cos(3 * t) - math.cos(4 * t))
        pts.append(((cx + hx * size / 16.0) * SS, (cy - hy * size / 16.0) * SS))
    _poly_px(pts, color, alpha)


def sparkle(cx, cy, r, color, alpha=1.0):
    pts = []
    for i in range(8):
        ang = math.pi * i / 4.0
        rad = r if i % 2 == 0 else r * 0.28
        pts.append(((cx + rad * math.cos(ang)) * SS, (cy + rad * math.sin(ang)) * SS))
    _poly_px(pts, color, alpha)


def steam(cx, y_top, y_bot):
    steps = 24
    prev = None
    for s in range(steps + 1):
        t = s / steps
        y = y_bot + (y_top - y_bot) * t
        x = cx + math.sin(t * 2.0 * math.pi) * 12.0
        if prev is not None:
            line(prev[0], prev[1], x, y, 13, STEAM, 0.95)
        prev = (x, y)


def draw():
    # cozy warm background gradient
    for y in range(RH):
        t = y / (RH - 1)
        c = tuple(int(BG_TOP[k] * (1 - t) + BG_BOT[k] * t) for k in range(3))
        row = bytes(c) * RW
        buf[y * RW * 3:(y + 1) * RW * 3] = row

    # soft halo behind the robot + gentle background dots
    circle(512, 500, 405, HALO, 0.55)
    for (dx, dy, dr) in [(120, 180, 16), (905, 150, 12), (870, 760, 18),
                         (140, 700, 13), (210, 90, 10), (800, 90, 10)]:
        circle(dx, dy, dr, WHITE, 0.35)

    # hanging cafe lights
    for lx in (150, 874):
        line(lx, 0, lx, 84, 6, OUTLINE, 0.55)
        circle(lx, 104, 34, BULB, 0.25)
        circle(lx, 104, 17, BULB, 0.9)

    # ground shadow
    ellipse(512, 908, 265, 42, SHADOW, 0.45)

    # antenna: stem, warm glowing bulb
    line(512, 215, 512, 150, 17, OUTLINE)
    circle(512, 122, 74, BULB, 0.25)
    circle(512, 122, 43, OUTLINE)
    circle(512, 122, 31, BULB)
    circle(501, 111, 10, WHITE, 0.9)

    # side ear caps
    rrect(148, 428, 58, 124, 26, OUTLINE)
    rrect(158, 438, 38, 104, 18, TEAL)
    rrect(818, 428, 58, 124, 26, OUTLINE)
    rrect(828, 438, 38, 104, 18, TEAL)

    # little feet
    ellipse(418, 882, 74, 32, OUTLINE)
    ellipse(418, 876, 60, 24, TEAL)
    ellipse(606, 882, 74, 32, OUTLINE)
    ellipse(606, 876, 60, 24, TEAL)

    # round head-body
    rrect(222, 200, 580, 664, 195, OUTLINE)
    rrect(234, 212, 556, 640, 185, BODY)
    ellipse(345, 268, 78, 26, WHITE, 0.5)  # soft head highlight

    # dark face screen
    rrect(282, 272, 460, 358, 122, FACE)

    # glowing expressive eyes with highlights
    ellipse(420, 432, 35, 53, EYE)
    ellipse(604, 432, 35, 53, EYE)
    circle(407, 413, 12, WHITE)
    circle(591, 413, 12, WHITE)
    circle(430, 452, 6, WHITE, 0.85)
    circle(614, 452, 6, WHITE, 0.85)

    # happy smile and rosy cheeks
    arc(512, 498, 47, 0.35, math.pi - 0.35, 15, EYE)
    ellipse(332, 522, 35, 21, CHEEK, 0.9)
    ellipse(692, 522, 35, 21, CHEEK, 0.9)

    # arms reaching to the cup
    line(258, 642, 398, 748, 58, OUTLINE)
    line(258, 642, 398, 748, 40, BODY)
    line(766, 642, 626, 748, 58, OUTLINE)
    line(766, 642, 626, 748, 40, BODY)

    # coffee cup handle (behind cup body edge)
    circle(643, 772, 38, OUTLINE)
    circle(643, 772, 23, BODY)

    # cup body, coral sleeve, coffee surface with latte heart
    rrect(400, 698, 224, 156, 30, OUTLINE)
    rrect(411, 709, 202, 134, 22, CUP)
    rrect(411, 756, 202, 54, 16, CORAL)
    heart(512, 783, 17, CREAM)
    ellipse(512, 704, 112, 27, OUTLINE)
    ellipse(512, 702, 98, 21, COFFEE)
    heart(512, 702, 13, CREAM)

    # hands gripping the cup
    circle(400, 752, 31, OUTLINE)
    circle(400, 752, 21, BODY)
    circle(624, 752, 31, OUTLINE)
    circle(624, 752, 21, BODY)

    # rising steam and a tiny heart
    steam(468, 588, 668)
    steam(556, 588, 668)
    heart(512, 566, 15, CORAL)

    # sparkles for a cozy finish
    sparkle(178, 302, 24, BULB, 0.95)
    sparkle(852, 348, 19, BULB, 0.95)
    sparkle(826, 626, 15, CORAL, 0.9)
    sparkle(196, 580, 14, CORAL, 0.85)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            oi = (y * W + x) * 3
            acc0 = acc1 = acc2 = 0
            for dy in range(SS):
                base = ((y * SS + dy) * RW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc0 += buf[i]
                    acc1 += buf[i + 1]
                    acc2 += buf[i + 2]
            n = SS * SS
            out[oi] = acc0 // n
            out[oi + 1] = acc1 // n
            out[oi + 2] = acc2 // n
    return out


def encode_png(pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png(downsample())
    out_path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes, %dx%d)" % (out_path, len(png), W, H))


if __name__ == "__main__":
    main()
