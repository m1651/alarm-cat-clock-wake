#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

A caption-free cartoon drawn with a small pure-stdlib rasteriser
(zlib + struct PNG writer, no Pillow/numpy).  The scene is rendered
at twice the final size and box-downsampled for smooth edges.

The gag: a frantic alarm clock rings its bells, clashes cymbals and
blasts a trumpet straight at a huge orange cat, which sleeps on in
bliss -- one paw clamped over its ear, dreaming of a fish.
"""

import math
import os
import struct
import zlib

W = H = 1024
S = 2                      # supersampling factor
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)

# ---------------------------------------------------------------- palette
INK = (58, 36, 28)         # warm dark-brown outline
WALL = (255, 226, 178)
WALL_DOT = (250, 205, 145)
FLOOR = (196, 122, 74)
FLOOR_LINE = (166, 96, 54)
RUG = (38, 140, 140)
RUG_IN = (74, 178, 170)
RUG_CORE = (120, 205, 190)
SUN = (255, 205, 60)
RED = (222, 62, 54)
RED_DARK = (178, 40, 40)
CREAM = (255, 248, 230)
GOLD = (245, 178, 44)
GOLD_DARK = (214, 138, 26)
SILVER = (176, 196, 214)
TEAL = (24, 110, 120)
ORANGE = (246, 150, 36)
ORANGE_DARK = (216, 108, 20)
CAT_CREAM = (255, 236, 205)
PINK = (248, 150, 160)
BLUSH = (252, 180, 150)
LAVENDER = (176, 164, 226)
LAVENDER_IN = (205, 196, 244)
WHITE = (255, 255, 255)
SWEAT = (96, 184, 240)
MOUTH = (120, 34, 40)
TONGUE = (244, 120, 140)


# ---------------------------------------------------------------- rasteriser
def _x(v):
    return int(round(v * S))


def rect(x0, y0, x1, y1, colour):
    x0, y0, x1, y1 = _x(x0), _x(y0), _x(x1), _x(y1)
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(SW, x1); y1 = min(SH, y1)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(colour) * (x1 - x0)
    span = len(row)
    for y in range(y0, y1):
        i = (y * SW + x0) * 3
        buf[i:i + span] = row


def ellipse(cx, cy, rx, ry, colour):
    """Filled ellipse via per-row spans."""
    cx, cy, rx, ry = _x(cx), _x(cy), _x(rx), _x(ry)
    if rx <= 0 or ry <= 0:
        return
    row_bytes = bytes(colour)
    for y in range(max(0, cy - ry), min(SH, cy + ry + 1)):
        t = (y - cy) / ry
        if abs(t) >= 1.0:
            continue
        half = int(rx * math.sqrt(1.0 - t * t))
        x0 = max(0, cx - half)
        x1 = min(SW, cx + half + 1)
        if x1 <= x0:
            continue
        i = (y * SW + x0) * 3
        span = (x1 - x0) * 3
        buf[i:i + span] = row_bytes * (x1 - x0)


def circle(cx, cy, r, colour):
    ellipse(cx, cy, r, r, colour)


def outlined_ellipse(cx, cy, rx, ry, colour, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, colour)


def outlined_circle(cx, cy, r, colour, ow=7):
    outlined_ellipse(cx, cy, r, r, colour, ow)


def polygon(points, colour):
    """Filled polygon via scanline edge intersections."""
    pts = [(_x(px), _x(py)) for px, py in points]
    ys = [p[1] for p in pts]
    row_bytes = bytes(colour)
    n = len(pts)
    for y in range(max(0, min(ys)), min(SH, max(ys) + 1)):
        hits = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for k in range(0, len(hits) - 1, 2):
            x0 = max(0, int(hits[k]))
            x1 = min(SW, int(hits[k + 1]) + 1)
            if x1 <= x0:
                continue
            i = (y * SW + x0) * 3
            buf[i:i + (x1 - x0) * 3] = row_bytes * (x1 - x0)


def thick_line(p1, p2, width, colour):
    """Line with round caps (distance-to-segment test in its bbox)."""
    x1, y1 = _x(p1[0]), _x(p1[1])
    x2, y2 = _x(p2[0]), _x(p2[1])
    r = _x(width) / 2.0
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1
    cr, cg, cb = colour
    for y in range(max(0, int(min(y1, y2) - r - 1)),
                   min(SH, int(max(y1, y2) + r + 2))):
        for x in range(max(0, int(min(x1, x2) - r - 1)),
                       min(SW, int(max(x1, x2) + r + 2))):
            t = ((x - x1) * dx + (y - y1) * dy) / length2
            t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
            ex = x - (x1 + t * dx)
            ey = y - (y1 + t * dy)
            if ex * ex + ey * ey <= r * r:
                i = (y * SW + x) * 3
                buf[i] = cr; buf[i + 1] = cg; buf[i + 2] = cb


def polyline(points, width, colour):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, colour)
    for px, py in points:
        circle(px, py, width / 2.0, colour)


def outlined_polygon(points, colour, ow=7):
    polygon(points, colour)
    ring = list(points) + [points[0]]
    for a, b in zip(ring, ring[1:]):
        thick_line(a, b, ow, INK)


def arc(cx, cy, rx, ry, start_deg, end_deg, width, colour):
    """Thick elliptical arc; angles in degrees, y axis pointing down."""
    cx, cy, rx, ry = _x(cx), _x(cy), _x(rx), _x(ry)
    half = _x(width) / 2.0
    cr, cg, cb = colour
    for y in range(max(0, int(cy - ry - half - 1)),
                   min(SH, int(cy + ry + half + 2))):
        for x in range(max(0, int(cx - rx - half - 1)),
                       min(SW, int(cx + rx + half + 2))):
            nx = (x - cx) / rx
            ny = (y - cy) / ry
            dist = math.sqrt(nx * nx + ny * ny)
            # approximate pixel distance from the ellipse curve
            if abs(dist - 1.0) * min(rx, ry) > half:
                continue
            ang = math.degrees(math.atan2(ny, nx)) % 360.0
            lo, hi = start_deg % 360.0, end_deg % 360.0
            inside = lo <= ang <= hi if lo <= hi else (ang >= lo or ang <= hi)
            if inside:
                i = (y * SW + x) * 3
                buf[i] = cr; buf[i + 1] = cg; buf[i + 2] = cb


# ---------------------------------------------------------------- scene pieces
def sweat_drop(x, y, s):
    polygon([(x, y - s * 1.5), (x - s * 0.75, y + s * 0.4),
             (x + s * 0.75, y + s * 0.4)], SWEAT)
    circle(x, y + s * 0.35, s * 0.78, SWEAT)
    circle(x - s * 0.28, y + s * 0.15, s * 0.22, WHITE)


def cymbal(cx, cy):
    # silver-blue, so the cymbals read apart from the golden bells
    outlined_ellipse(cx, cy, 86, 30, SILVER, 6)
    ellipse(cx, cy - 6, 58, 17, (222, 234, 246))
    outlined_circle(cx, cy - 12, 17, TEAL, 5)


def bell(cx, cy):
    outlined_ellipse(cx, cy, 80, 54, GOLD, 7)
    ellipse(cx - 24, cy - 20, 30, 15, (255, 220, 130))
    rect(cx - 80, cy + 38, cx + 80, cy + 52, GOLD_DARK)


def fish(cx, cy):
    # tail, body, fin, eye -- the cat's dream, no letters needed
    outlined_polygon([(cx - 62, cy), (cx - 122, cy - 44),
                      (cx - 122, cy + 44)], TEAL, 6)
    outlined_ellipse(cx, cy, 86, 44, (64, 178, 196), 6)
    polygon([(cx - 6, cy - 34), (cx + 26, cy - 62), (cx + 40, cy - 28)],
             TEAL)
    arc(cx + 34, cy, 26, 38, 115, 245, 7, TEAL)
    circle(cx + 56, cy - 10, 10, WHITE)
    circle(cx + 58, cy - 10, 5, INK)
    arc(cx + 66, cy + 12, 12, 9, 20, 160, 5, TEAL)


def draw_background():
    rect(0, 0, W, H, WALL)
    for gx in range(70, W, 150):           # faint wallpaper dots
        for gy in range(60, 760, 150):
            circle(gx + (40 if (gy // 150) % 2 else 0), gy, 9, WALL_DOT)
    # morning sun, top-right corner, rays poking in
    for ang in (95, 130, 165, 200):
        a = math.radians(ang)
        thick_line((958 + 92 * math.cos(a), 78 + 92 * math.sin(a)),
                   (958 + 128 * math.cos(a), 78 + 128 * math.sin(a)),
                   13, GOLD)
    outlined_circle(958, 78, 80, SUN, 7)
    circle(930, 52, 20, (255, 228, 130))
    # floor and rug
    rect(0, 795, W, H, FLOOR)
    rect(0, 795, W, 807, FLOOR_LINE)
    for fx in range(90, W, 170):
        rect(fx, 807, fx + 7, H, FLOOR_LINE)
    outlined_ellipse(665, 882, 352, 116, RUG, 7)
    ellipse(665, 882, 306, 90, RUG_IN)
    ellipse(665, 882, 248, 64, RUG_CORE)


def draw_clock():
    # dancing legs and shoes
    thick_line((188, 660), (148, 772), 30, INK)
    # second leg crossed in a frantic dance step, clear of the cat
    thick_line((322, 662), (258, 776), 30, INK)
    outlined_ellipse(132, 790, 60, 27, INK, 5)
    ellipse(118, 780, 34, 12, (110, 84, 72))
    outlined_ellipse(252, 792, 58, 27, INK, 5)
    ellipse(238, 782, 34, 12, (110, 84, 72))
    for mx, my in ((88, 742), (70, 782), (300, 736), (316, 772)):
        thick_line((mx, my), (mx + 26, my - 14), 9, TEAL)   # motion ticks

    # arms flung up to the cymbals (behind the body)
    polyline([(100, 525), (46, 392), (92, 258)], 30, INK)
    polyline([(412, 505), (488, 362), (428, 238)], 30, INK)
    outlined_circle(92, 256, 27, WHITE, 6)
    outlined_circle(428, 236, 27, WHITE, 6)
    cymbal(92, 222)
    cymbal(428, 200)
    for mx, my, dx, dy in ((18, 168, -16, -22), (92, 150, 0, -28),
                           (166, 168, 16, -22), (356, 146, -14, -24),
                           (428, 128, 0, -28), (500, 146, 14, -24)):
        thick_line((mx, my), (mx + dx, my + dy), 10, RED)

    # bells and the hammer battering between them
    thick_line((150, 392), (118, 348), 16, INK)
    thick_line((362, 392), (392, 348), 16, INK)
    bell(118, 338)
    bell(392, 338)
    thick_line((255, 348), (255, 292), 14, INK)
    outlined_circle(255, 276, 25, GOLD, 6)
    arc(118, 338, 112, 84, 150, 300, 10, TEAL)
    arc(392, 338, 112, 84, 240, 30, 10, TEAL)

    # round red body and cream face
    outlined_circle(255, 502, 190, RED, 9)
    arc(255, 502, 168, 168, 195, 262, 16, (244, 130, 118))
    outlined_circle(255, 502, 154, CREAM, 7)
    for k in range(12):                    # tick dots, never numerals
        a = math.radians(k * 30)
        circle(255 + 132 * math.cos(a), 502 + 132 * math.sin(a), 8, INK)
    # clock hands behind the facial features
    thick_line((255, 502), (255, 402), 15, TEAL)
    thick_line((255, 502), (332, 548), 15, TEAL)

    # strained face: squeezed-shut eyes, angled brows, open wail
    arc(192, 472, 37, 26, 185, 355, 11, INK)
    arc(318, 472, 37, 26, 185, 355, 11, INK)
    thick_line((150, 420), (228, 448), 14, INK)
    thick_line((360, 420), (282, 448), 14, INK)
    outlined_ellipse(232, 578, 42, 54, MOUTH, 6)
    ellipse(232, 606, 28, 22, TONGUE)
    outlined_circle(255, 502, 17, RED, 5)
    sweat_drop(66, 448, 24)
    sweat_drop(452, 448, 24)
    sweat_drop(52, 318, 19)

    # trumpet blasted straight at the cat's ear
    thick_line((268, 570), (468, 522), 40, INK)
    thick_line((268, 570), (468, 522), 27, GOLD)
    for vx, vy in ((352, 549), (392, 539), (432, 530)):
        thick_line((vx, vy), (vx, vy - 34), 13, GOLD_DARK)
        outlined_circle(vx, vy - 42, 15, GOLD, 5)
    outlined_polygon([(452, 480), (548, 440), (548, 586), (452, 564)],
                     GOLD, 8)
    ellipse(548, 513, 30, 73, GOLD_DARK)
    ellipse(548, 513, 19, 58, (146, 92, 20))
    # sound waves rolling toward the cat -- thicker and tilted up so
    # they stay visible against the wall above the cat's body instead
    # of disappearing behind its paw
    for r, col in ((50, RED), (90, TEAL), (130, RED)):
        arc(556, 498, r, r, -58, 42, 14, col)


def draw_cat():
    # curled tail sweeping round the front of the rug
    tail = [(392, 798), (308, 864), (332, 930), (458, 946), (566, 918)]
    polyline(tail, 74, INK)
    polyline(tail, 58, ORANGE)
    for tx, ty, dx, dy in ((330, 892, 34, 22), (408, 934, 16, 34),
                           (498, 936, -6, 34)):
        thick_line((tx, ty), (tx + dx, ty + dy), 16, ORANGE_DARK)
    outlined_circle(578, 914, 33, CAT_CREAM, 6)

    # pillow, sprawling body, cream belly
    outlined_ellipse(878, 728, 176, 82, LAVENDER, 7)
    ellipse(878, 720, 144, 60, LAVENDER_IN)
    outlined_ellipse(650, 742, 326, 178, ORANGE, 9)
    ellipse(598, 802, 216, 108, CAT_CREAM)
    for sx, sy, ex, ey in ((452, 626, 484, 684), (544, 592, 566, 654),
                           (640, 582, 652, 644), (408, 700, 452, 724)):
        thick_line((sx, sy), (ex, ey), 19, ORANGE_DARK)

    # hind paws flopped out, toe lines showing
    outlined_ellipse(448, 888, 102, 47, ORANGE, 7)
    outlined_ellipse(778, 902, 116, 49, ORANGE, 7)
    for px, py in ((402, 866), (448, 862), (494, 866),
                   (724, 880), (778, 876), (832, 880)):
        thick_line((px, py), (px, py + 26), 8, ORANGE_DARK)

    # ears, then the big round head
    outlined_polygon([(702, 508), (728, 382), (808, 462)], ORANGE, 8)
    outlined_polygon([(852, 458), (950, 372), (966, 512)], ORANGE, 8)
    polygon([(726, 478), (742, 414), (786, 460)], PINK)
    polygon([(878, 456), (936, 404), (944, 486)], PINK)
    outlined_circle(830, 592, 158, ORANGE, 9)
    for sx, sy in ((782, 462), (830, 452), (878, 462)):
        thick_line((sx, sy), (sx, sy + 44), 15, ORANGE_DARK)

    # blissful face: closed smiling eyes, blush, whiskers, tiny tongue
    ellipse(712, 644, 35, 19, BLUSH)
    ellipse(948, 644, 35, 19, BLUSH)
    arc(764, 578, 37, 25, 15, 165, 11, INK)
    arc(896, 578, 37, 25, 15, 165, 11, INK)
    outlined_ellipse(830, 654, 96, 63, CAT_CREAM, 6)
    outlined_ellipse(830, 626, 21, 14, PINK, 5)
    arc(806, 646, 24, 18, 10, 170, 8, INK)
    arc(854, 646, 24, 18, 10, 170, 8, INK)
    outlined_ellipse(842, 694, 17, 25, TONGUE, 5)
    for wy, tilt in ((632, -16), (656, 2), (680, 20)):
        thick_line((742, wy), (656, wy + tilt), 6, INK)
        thick_line((918, wy), (1004, wy + tilt), 6, INK)

    # one paw clamped firmly over the ear nearest the trumpet,
    # on an arm reaching up from the body so it does not float
    polyline([(724, 512), (692, 592), (670, 660)], 66, INK)
    polyline([(724, 512), (692, 592), (670, 660)], 50, ORANGE)
    outlined_ellipse(724, 488, 86, 52, ORANGE, 8)
    ellipse(708, 500, 29, 19, PINK)
    for bx, by in ((662, 468), (700, 456), (738, 456), (772, 468)):
        circle(bx, by, 11, PINK)
    # the other front paw draped over the belly
    outlined_ellipse(706, 778, 96, 47, ORANGE, 8)
    for px in (756, 788):
        thick_line((px, 752), (px, 780), 8, ORANGE_DARK)

    # dream bubble: a fish, drifting above the sleeper
    outlined_circle(806, 428, 19, WHITE, 6)
    outlined_circle(776, 374, 30, WHITE, 6)
    outlined_ellipse(680, 252, 148, 106, WHITE, 7)
    fish(680, 252)


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        row0 = (2 * y) * SW * 3
        row1 = (2 * y + 1) * SW * 3
        base = y * W * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            o = base + 3 * x
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                          + buf[i1 + 4] + 2) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                          + buf[i1 + 5] + 2) >> 2
    return out


def png_bytes(pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw_background()
    draw_clock()
    draw_cat()
    data = png_bytes(downsample())
    candidates = ["/output/entry.png",
                  os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "entry.png"),
                  os.path.join(os.getcwd(), "entry.png")]
    for path in candidates:
        try:
            folder = os.path.dirname(path)
            if folder and not os.path.isdir(folder):
                continue
            with open(path, "wb") as fh:
                fh.write(data)
            return 0
        except OSError:
            continue
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
