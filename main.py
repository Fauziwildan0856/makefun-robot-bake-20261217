#!/usr/bin/env python3
"""A Structural Masterpiece.

A tiny, earnest kitchen robot dusted in flour proudly lifts a hilariously
lopsided sourdough loaf over its head like a trophy. Flat vector style,
drawn with the Python standard library only (math/os/struct/zlib).
Rendered at 2x and box-downsampled to a deterministic 1024x1024 PNG.
No text anywhere in the picture.
"""

import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = 1024         # final size
SS = W * S       # render size

# Palette: cream / sage / terracotta / golden, flat, no gradients.
INK = (84, 64, 54)          # warm brown outline
CREAM = (255, 246, 227)
WHITE = (255, 253, 246)
SAGE_TILE_A = (172, 196, 168)
SAGE_TILE_B = (161, 187, 159)
SAGE_GROUT = (140, 168, 140)
HALO = (228, 238, 216)
SAGE_BODY = (111, 143, 116)
SAGE_DARK = (88, 120, 95)
TERRA = (201, 111, 74)
GOLD = (217, 142, 74)       # sourdough crust
GOLD_L = (233, 170, 94)
GOLD_D = (182, 108, 54)
CRUST_LINE = (122, 74, 43)
FACE = (58, 50, 47)         # dark face panel, eyes glow on it
EYE = (255, 240, 200)
BLUSH = (242, 162, 142)
COUNTER = (243, 229, 200)
COUNTER_D = (230, 209, 172)

fb = bytearray(SS * SS * 3)


def put(x, y, c):
    if 0 <= x < SS and 0 <= y < SS:
        i = (y * SS + x) * 3
        fb[i:i + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(c) * (x1 - x0)
    for y in range(max(0, y0), min(SS, y1)):
        i = (y * SS + x0) * 3
        fb[i:i + len(row)] = row


def fill_ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if y < 0 or y >= SS:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        x0, x1 = int(cx - half), int(cx + half)
        row = bytes(c) * (x1 - x0 + 1)
        i = (y * SS + x0) * 3
        fb[i:i + len(row)] = row


def fill_circle(cx, cy, r, c):
    fill_ellipse(cx, cy, r, r, c)


def fill_polygon(pts, c):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        if y < 0 or y >= SS:
            continue
        nodes = []
        n = len(p)
        for i in range(n):
            x0, y0 = p[i]
            x1, y1 = p[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            x0, x1 = int(nodes[k]), int(nodes[k + 1])
            if x1 < x0:
                continue
            row = bytes(c) * (x1 - x0 + 1)
            i = (y * SS + x0) * 3
            fb[i:i + len(row)] = row


def thick_line(x0, y0, x1, y1, w, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * S))
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def polyline(pts, w, c, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    for a, b in zip(seq, seq[1:]):
        thick_line(a[0], a[1], b[0], b[1], w, c)


def arc(cx, cy, r, a0, a1, w, c):
    steps = max(8, int(abs(a1 - a0) * r * S / 4))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + r * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, w, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, c)


def rounded_rect_outline(x0, y0, x1, y1, r, w, c):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        for i in range(13):
            a = a0 + (math.pi / 2) * i / 12
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polyline(pts, w, c, closed=True)


def smooth_closed(pts, samples=10):
    """Catmull-Rom smoothing of a closed polygon."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)))
    return out


def draw():
    # --- Kitchen wall: big two-tone sage tiles, thin grout. ---
    tile = 256
    for ty in range(4):
        for tx in range(4):
            c = SAGE_TILE_A if (tx + ty) % 2 == 0 else SAGE_TILE_B
            fill_rect(tx * tile, ty * tile, (tx + 1) * tile, (ty + 1) * tile, c)
    for i in range(1, 4):
        fill_rect(i * tile - 3, 0, i * tile + 3, W, SAGE_GROUT)
        fill_rect(0, i * tile - 3, W, i * tile + 3, SAGE_GROUT)

    # --- Pale halo behind the hero: one clear focal silhouette. ---
    fill_circle(512, 478, 402, HALO)

    # --- Counter band along the bottom. ---
    fill_rect(0, 848, W, W, COUNTER)
    fill_rect(0, 848, W, 862, COUNTER_D)
    fill_rect(0, 844, W, 850, TERRA)

    # Soft shadow the little baker stands in.
    fill_ellipse(512, 866, 198, 24, COUNTER_D)

    # --- Legs and shoes. ---
    fill_rect(448, 796, 478, 840, SAGE_DARK)
    fill_rect(546, 796, 576, 840, SAGE_DARK)
    fill_ellipse(458, 842, 54, 21, TERRA)
    fill_ellipse(566, 842, 54, 21, TERRA)
    thick_line(412, 850, 504, 850, 6, INK)
    thick_line(520, 850, 612, 850, 6, INK)

    # --- Arms raised high, presenting the loaf (drawn before head/loaf). ---
    for sx, hx, hy in ((436, 312, 436), (588, 712, 420)):
        thick_line(sx, 664, hx, hy, 46, INK)
        thick_line(sx, 664, hx, hy, 31, CREAM)

    # --- Body: squat sage torso. ---
    rounded_rect(420, 638, 604, 814, 58, SAGE_BODY)
    rounded_rect_outline(420, 638, 604, 814, 58, 9, INK)
    # Sleeve cuffs where the arms leave the body.
    fill_circle(436, 664, 34, SAGE_DARK)
    fill_circle(588, 664, 34, SAGE_DARK)

    # --- Apron: cream, terracotta pocket, one proud button. ---
    apron = smooth_closed([(458, 664), (566, 664), (586, 796), (438, 796)], 6)
    fill_polygon(apron, CREAM)
    polyline(apron, 7, INK, closed=True)
    thick_line(470, 664, 486, 632, 9, TERRA)
    thick_line(554, 664, 538, 632, 9, TERRA)
    rounded_rect(476, 730, 548, 786, 16, TERRA)
    rounded_rect_outline(476, 730, 548, 786, 16, 6, INK)
    fill_circle(512, 700, 13, TERRA)
    fill_circle(512, 700, 13, TERRA)

    # Neck.
    fill_rect(494, 624, 530, 652, SAGE_DARK)

    # --- Antenna, bent sideways so the loaf cannot knock it. ---
    polyline([(446, 464), (398, 450), (358, 454)], 11, INK)
    fill_circle(344, 456, 19, TERRA)
    arc(344, 456, 19, 0, 2 * math.pi, 6, INK)

    # --- Head: chunky cream rounded square, sage ears. ---
    fill_circle(390, 552, 28, SAGE_BODY)
    fill_circle(634, 552, 28, SAGE_BODY)
    arc(390, 552, 28, 0, 2 * math.pi, 7, INK)
    arc(634, 552, 28, 0, 2 * math.pi, 7, INK)
    fill_circle(390, 552, 11, TERRA)
    fill_circle(634, 552, 11, TERRA)
    rounded_rect(390, 452, 634, 650, 72, CREAM)
    rounded_rect_outline(390, 452, 634, 650, 72, 10, INK)

    # --- Face panel: dark screen, bright earnest eyes looking up. ---
    rounded_rect(424, 484, 600, 620, 52, FACE)
    # Raised proud brows.
    arc(472, 528, 26, math.pi * 1.12, math.pi * 1.88, 9, EYE)
    arc(552, 528, 26, math.pi * 1.12, math.pi * 1.88, 9, EYE)
    # Two bright dot eyes, pupils tipped up at the loaf.
    fill_circle(472, 548, 17, EYE)
    fill_circle(552, 548, 17, EYE)
    fill_circle(472, 540, 7, FACE)
    fill_circle(552, 540, 7, FACE)
    fill_circle(478, 542, 4, WHITE)
    fill_circle(558, 542, 4, WHITE)
    # Open delighted smile.
    arc(512, 566, 34, math.pi * 0.12, math.pi * 0.88, 11, EYE)
    # Blush.
    fill_ellipse(448, 584, 20, 12, BLUSH)
    fill_ellipse(576, 584, 20, 12, BLUSH)
    # A smudge of flour on one cheek.
    fill_ellipse(452, 604, 17, 9, WHITE)

    # Flour dusted over the top of the head.
    fill_ellipse(472, 458, 50, 17, WHITE)
    fill_ellipse(562, 454, 38, 14, WHITE)
    fill_ellipse(516, 450, 30, 12, WHITE)

    # --- THE LOAF: huge, golden, hilariously lopsided. ---
    # Left side droops low; the right side rears up in one absurd bump.
    loaf_pts = [
        (204, 380), (212, 314), (266, 262), (360, 226), (466, 214),
        (554, 196), (644, 116), (730, 130), (794, 206), (816, 288),
        (792, 362), (702, 406), (582, 426), (452, 432), (332, 426),
        (240, 412),
    ]
    loaf = smooth_closed(loaf_pts, 10)
    fill_polygon(loaf, GOLD)
    # Lighter baked crown, shrunk toward the centre and lifted.
    cx = sum(p[0] for p in loaf_pts) / len(loaf_pts)
    cy = sum(p[1] for p in loaf_pts) / len(loaf_pts)
    crown = [((x - cx) * 0.84 + cx, (y - cy) * 0.80 + cy - 26)
             for x, y in loaf]
    fill_polygon(crown, GOLD_L)
    polyline(loaf, 11, CRUST_LINE, closed=True)
    # Three simple score slashes in pale crumb colour.
    for slash in (
        [(330, 312), (368, 292), (408, 280), (446, 276)],
        [(484, 252), (524, 238), (564, 234), (602, 238)],
        [(628, 196), (664, 176), (700, 170), (732, 178)],
    ):
        polyline(slash, 15, CREAM)
    # Toasted speckles low on the crust.
    for x, y, r in ((300, 372, 9), (420, 392, 8), (560, 388, 10),
                    (688, 366, 8), (756, 318, 7), (262, 330, 7)):
        fill_ellipse(x, y, r, r * 0.62, GOLD_D)

    # --- Hands gripping the loaf from underneath. ---
    for hx, hy in ((312, 436), (712, 420)):
        fill_circle(hx, hy, 31, CREAM)
        arc(hx, hy, 31, 0, 2 * math.pi, 8, INK)
        # Three little fingers curled over the crust.
        for dx in (-18, 0, 18):
            thick_line(hx + dx, hy - 22, hx + dx, hy - 40, 13, CREAM)
            thick_line(hx + dx, hy - 40, hx + dx, hy - 40, 13, CREAM)

    # Flour on the shoulders, and a dusting still in the air.
    fill_ellipse(438, 652, 30, 13, WHITE)
    fill_ellipse(590, 650, 26, 12, WHITE)
    for x, y, r in ((196, 452, 8), (252, 492, 6), (812, 452, 8),
                    (772, 500, 6), (168, 560, 6), (856, 560, 6),
                    (340, 150, 6), (700, 96, 6)):
        fill_circle(x, y, r, WHITE)

    # --- Three flour spills on the counter. ---
    fill_ellipse(296, 886, 74, 17, WHITE)
    fill_ellipse(736, 894, 58, 14, WHITE)
    fill_ellipse(516, 914, 96, 16, WHITE)
    for x, y, r in ((206, 902, 7), (392, 906, 6), (652, 916, 6),
                    (824, 876, 6)):
        fill_circle(x, y, r, WHITE)


def downsample():
    out = bytearray(W * W * 3)
    for y in range(W):
        for x in range(W):
            i = (y * W + x) * 3
            a = ((2 * y) * SS + 2 * x) * 3
            b = a + 3
            c = a + SS * 3
            d = c + 3
            for k in range(3):
                out[i + k] = (fb[a + k] + fb[b + k] + fb[c + k] + fb[d + k]) // 4
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    pixels = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        path = os.path.join(out_dir, "entry.png")
    elif os.path.isdir("/output"):
        path = "/output/entry.png"
    else:
        path = "entry.png"
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    write_png(path, pixels)


if __name__ == "__main__":
    main()
