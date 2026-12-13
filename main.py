#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A serene cat sits primly inside the goldfish bowl, eyes closed, halo
polished. The goldfish sits in a puddle on the floor, glaring. A trail
of wet pawprints leads from the puddle straight to the bowl.

Pure-stdlib flat-shape renderer: shapes are scanline span fills on a
2x supersampled buffer, box-downsampled and PNG-encoded with zlib.
Writes /output/entry.png (1024x1024).
"""

import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = H = 1024
IW, IH = W * SS, H * SS
buf = bytearray(IW * IH * 3)

# palette
WALL = (247, 232, 201)
WALL_D = (240, 219, 178)
FLOOR = (216, 160, 102)
FLOOR_D = (196, 140, 84)
RUG = (46, 125, 123)
RUG_D = (36, 102, 100)
INK = (43, 36, 38)          # outlines / dark details
CAT = (74, 74, 92)          # charcoal blue-grey
CAT_D = (56, 56, 72)
CREAM = (252, 246, 233)     # chest / muzzle
PINK = (244, 164, 176)
NOSE = (232, 116, 138)
GOLD = (245, 183, 49)
GOLD_D = (214, 150, 30)
GLASS = (168, 216, 240)
GLASS_D = (110, 178, 222)
WATER = (87, 183, 232)
WATER_D = (52, 140, 205)
FISH = (247, 133, 51)
FISH_D = (222, 104, 32)
WHITE = (255, 255, 255)


def _span(y, x0, x1, color):
    """Fill one internal-resolution row span [x0, x1)."""
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0)
    x1 = min(IW, x1)
    if x1 <= x0:
        return
    i = (y * IW + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def _blend_span(y, x0, x1, color, alpha):
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0)
    x1 = min(IW, x1)
    if x1 <= x0:
        return
    i = (y * IW + x0) * 3
    n = (x1 - x0) * 3
    seg = buf[i:i + n]
    r, g, b = color
    a = alpha
    ia = 1.0 - a
    out = bytearray(n)
    for k in range(0, n, 3):
        out[k] = int(seg[k] * ia + r * a)
        out[k + 1] = int(seg[k + 1] * ia + g * a)
        out[k + 2] = int(seg[k + 2] * ia + b * a)
    buf[i:i + n] = out


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS)):
        _span(y, int(x0 * SS), int(x1 * SS), color)


def ellipse(cx, cy, rx, ry, color, alpha=None, y_lo=None, y_hi=None):
    """Axis-aligned filled ellipse (image coords)."""
    top = int((cy - ry) * SS)
    bot = int((cy + ry) * SS)
    if y_lo is not None:
        top = max(top, int(y_lo * SS))
    if y_hi is not None:
        bot = min(bot, int(y_hi * SS))
    for y in range(top, bot + 1):
        t = ((y / SS) - cy) / ry
        if abs(t) >= 1.0:
            continue
        half = rx * math.sqrt(1.0 - t * t)
        x0 = int((cx - half) * SS)
        x1 = int((cx + half) * SS)
        if alpha is None:
            _span(y, x0, x1, color)
        else:
            _blend_span(y, x0, x1, color, alpha)


def ellipse_ring(cx, cy, rx, ry, thick, color, y_lo=None):
    """Ellipse outline of given thickness (image coords)."""
    top = int((cy - ry) * SS)
    if y_lo is not None:
        top = max(top, int(y_lo * SS))
    bot = int((cy + ry) * SS)
    irx, iry = rx - thick, ry - thick
    for y in range(top, bot + 1):
        yy = y / SS
        t = (yy - cy) / ry
        if abs(t) >= 1.0:
            continue
        half = rx * math.sqrt(1.0 - t * t)
        x0, x1 = int((cx - half) * SS), int((cx + half) * SS)
        ti = (yy - cy) / iry if iry > 0 else 2.0
        if abs(ti) < 1.0:
            ihalf = irx * math.sqrt(1.0 - ti * ti)
            _span(y, x0, int((cx - ihalf) * SS), color)
            _span(y, int((cx + ihalf) * SS), x1, color)
        else:
            _span(y, x0, x1, color)


def polygon(points, color):
    """Filled polygon, scanline even-odd (image coords)."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), color)


def circle(cx, cy, r, color, alpha=None):
    ellipse(cx, cy, r, r, color, alpha=alpha)


def capsule(x1, y1, x2, y2, width, color):
    """Thick line segment with round caps."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    circle(x1, y1, width / 2, color)
    circle(x2, y2, width / 2, color)


def arc_stroke(cx, cy, rx, ry, a0, a1, width, color, steps=48):
    """Stroke along an elliptical arc (angles in degrees, 0 = +x, cw)."""
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            capsule(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def curve_stroke(points, width, color):
    """Smooth stroke through points (Catmull-Rom sampling)."""
    pts = [points[0]] + list(points) + [points[-1]]
    prev = None
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        for s in range(21):
            t = s / 20.0
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            if prev is not None:
                capsule(prev[0], prev[1], x, y, width, color)
            prev = (x, y)


def pawprint(cx, cy, scale, angle_deg, color):
    """One wet pawprint: main pad + three toes, rotated."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy, rx, ry):
        # axis-aligned ellipse at rotated offset (small shapes: fine)
        ellipse(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca,
                rx, ry, color)

    place(0, 8 * scale, 17 * scale, 14 * scale)
    place(-20 * scale, -10 * scale, 8 * scale, 10 * scale)
    place(0, -16 * scale, 8 * scale, 11 * scale)
    place(20 * scale, -10 * scale, 8 * scale, 10 * scale)


def draw():
    # ---- room -------------------------------------------------------
    rect(0, 0, W, 768, WALL)
    rect(0, 768, W, H, FLOOR)
    rect(0, 752, W, 768, WALL_D)                    # baseboard
    for x in range(90, W, 170):                     # floor plank seams
        capsule(x, 768, x - 46, H, 5, FLOOR_D)
    capsule(0, 880, W, 880, 5, FLOOR_D)

    # soft glow behind the saint
    circle(612, 430, 330, (252, 240, 210))

    # the goldfish's portrait on the wall, knocked crooked (8 degrees)
    cx, cy, hw, hh = 196, 252, 118, 92
    ca, sa = math.cos(math.radians(8)), math.sin(math.radians(8))
    frame = [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
             for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
    polygon(frame, (146, 102, 62))
    inner = [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
             for dx, dy in ((-hw + 16, -hh + 16), (hw - 16, -hh + 16),
                            (hw - 16, hh - 16), (-hw + 16, hh - 16))]
    polygon(inner, (214, 238, 248))
    # portrait fish, dignified, unaware
    ellipse(cx, cy + 6, 56, 34, FISH)
    polygon([(cx - 52, cy + 6), (cx - 92, cy - 22), (cx - 88, cy + 34)],
            FISH_D)
    circle(cx + 32, cy - 4, 8, WHITE)
    circle(cx + 34, cy - 4, 4, INK)
    for bx, by in ((cx + 58, cy - 34), (cx + 74, cy - 52)):
        ellipse_ring(bx, by, 8, 8, 3, WATER_D)

    # rug
    ellipse(560, 884, 400, 78, RUG_D)
    ellipse(560, 878, 400, 78, RUG)
    ellipse_ring(560, 878, 352, 60, 7, RUG_D)

    # ---- puddle + evicted goldfish (left) ---------------------------
    ellipse(212, 862, 172, 50, WATER_D)
    ellipse(212, 856, 172, 50, WATER)
    ellipse(212, 852, 128, 34, (140, 205, 242))
    # irregular splash lobes so it reads as a puddle, not a plate
    for lx, ly, lrx, lry in ((52, 884, 44, 16), (368, 876, 52, 17),
                             (300, 902, 38, 13), (96, 906, 34, 12)):
        ellipse(lx, ly, lrx, lry, WATER)
    for sx, sy in ((30, 862), (404, 852), (352, 922)):
        circle(sx, sy, 7, WATER)
    # fish body, flopped on its side, glaring right at the cat
    polygon([(96, 824), (40, 782), (48, 852)], FISH_D)      # tail
    polygon([(96, 824), (40, 782), (48, 852)], FISH_D)
    ellipse(168, 826, 86, 52, INK)
    ellipse(168, 824, 82, 48, FISH)
    ellipse(196, 846, 52, 26, (255, 190, 130))              # belly
    polygon([(150, 786), (196, 752), (206, 792)], FISH_D)   # top fin
    ellipse(150, 838, 26, 15, FISH_D)                       # side fin
    circle(216, 812, 17, WHITE)                             # eye
    circle(222, 814, 8, INK)                                # pupil -> cat
    capsule(196, 786, 238, 798, 9, INK)                     # angry brow
    arc_stroke(240, 842, 13, 11, 300, 60, 6, INK)           # flat mouth
    for bx, by, br in ((268, 752, 13), (296, 712, 9), (252, 700, 7)):
        circle(bx, by, br, WHITE, alpha=0.55)               # bubbles
        ellipse_ring(bx, by, br, br, 3, WATER_D)

    # ---- wet pawprint trail: puddle -> bowl, across the rug front --
    pawprint(398, 938, 1.15, 84, (140, 205, 242))
    pawprint(500, 906, 1.15, 97, (140, 205, 242))
    pawprint(592, 944, 1.2, 85, (140, 205, 242))
    pawprint(682, 910, 1.2, 96, (140, 205, 242))

    # ---- tail curling out of the bowl (behind glass) ----------------
    curve_stroke([(742, 700), (838, 690), (884, 600), (862, 500)],
                 46, INK)
    curve_stroke([(742, 700), (838, 690), (884, 600), (862, 500)],
                 36, CAT)
    circle(862, 496, 15, CREAM)                             # tail tip

    # ---- cat body (inside the bowl) ---------------------------------
    ellipse(612, 668, 188, 216, INK)
    ellipse(612, 664, 180, 208, CAT)
    ellipse(612, 688, 82, 108, CREAM)                       # chest

    # ---- head --------------------------------------------------------
    polygon([(492, 330), (470, 178), (596, 252)], INK)      # ears
    polygon([(732, 330), (754, 178), (628, 252)], INK)
    polygon([(500, 318), (486, 204), (584, 260)], CAT)
    polygon([(724, 318), (738, 204), (640, 260)], CAT)
    polygon([(508, 300), (500, 232), (562, 268)], PINK)
    polygon([(716, 300), (724, 232), (662, 268)], PINK)
    ellipse(612, 402, 164, 148, INK)
    ellipse(612, 398, 156, 140, CAT)
    ellipse(612, 462, 92, 62, CREAM)                        # muzzle patch
    # forehead stripes
    capsule(612, 272, 612, 316, 13, CAT_D)
    capsule(552, 282, 566, 322, 13, CAT_D)
    capsule(672, 282, 658, 322, 13, CAT_D)
    # serene closed eyes (gentle downward bows) + lashes of virtue
    arc_stroke(540, 392, 40, 30, 15, 165, 11, INK)
    arc_stroke(684, 392, 40, 30, 15, 165, 11, INK)
    # nose + tiny blameless smile
    polygon([(596, 446), (628, 446), (612, 464)], NOSE)
    arc_stroke(596, 462, 17, 14, 10, 150, 7, INK)
    arc_stroke(628, 462, 17, 14, 30, 170, 7, INK)
    # whiskers
    for y0, y1 in ((440, 428), (458, 458), (476, 488)):
        capsule(512, y0, 414, y1, 6, (120, 120, 140))
        capsule(712, y0, 810, y1, 6, (120, 120, 140))
    ellipse(500, 466, 30, 17, PINK, alpha=0.55)             # blush
    ellipse(724, 466, 30, 17, PINK, alpha=0.55)

    # halo, polished
    ellipse_ring(612, 196, 112, 30, 17, GOLD_D)
    ellipse_ring(612, 192, 112, 30, 15, GOLD)

    # ---- fishbowl glass over the body -------------------------------
    # bowl silhouette: wide ellipse, clipped at the rim line
    ellipse(612, 700, 262, 208, GLASS, alpha=0.34, y_lo=566)
    ellipse_ring(612, 700, 262, 208, 9, GLASS_D, y_lo=560)  # outline
    # open rim: only the front arc, passing in front of the chest;
    # the back arc hides behind the cat, so the head rises through
    # a real opening instead of wearing a solid lid.
    # water surface lens inside the rim, softening the glass clip line
    ellipse(612, 566, 246, 44, (196, 230, 248), alpha=0.35, y_lo=558)
    ellipse_ring(612, 566, 252, 52, 15, INK, y_lo=556)
    ellipse_ring(612, 564, 252, 52, 13, GLASS_D, y_lo=554)
    ellipse_ring(612, 564, 252, 52, 5, (196, 230, 248), y_lo=554)
    # glass highlight streak
    curve_stroke([(428, 640), (414, 730), (448, 812)], 13,
                 (232, 246, 253))
    # (highlight softened by a glass wash)
    ellipse(612, 700, 262, 208, GLASS, alpha=0.12, y_lo=566)

    # ---- front paws draped over the rim, folded in innocence -------
    for px, wet in ((516, False), (708, True)):
        ellipse(px, 606, 44, 56, INK)
        ellipse(px, 602, 37, 49, CAT)
        ellipse(px, 634, 31, 22, CREAM)
        capsule(px - 12, 624, px - 12, 642, 6, INK)         # toe lines
        capsule(px + 12, 624, px + 12, 642, 6, INK)
        if wet:                                             # still dripping
            ellipse(px, 630, 34, 27, WATER, alpha=0.5)
            circle(px + 6, 700, 9, WATER)
            circle(px - 16, 728, 7, WATER)
            circle(px + 20, 752, 6, WATER)

    # splash droplets on the rim's left, fresh
    for dx, dy, dr in ((372, 540, 10), (402, 506, 8), (348, 584, 7)):
        circle(dx, dy, dr, WATER)
        circle(dx - dr // 3, dy - dr // 3, max(2, dr // 3), WHITE)


def downsample():
    """Box-downsample the supersampled buffer to W x H RGB bytes."""
    out = bytearray(W * H * 3)
    row = IW * 3
    for y in range(H):
        r0 = (2 * y) * row
        r1 = r0 + row
        o = y * W * 3
        for x in range(W):
            i = x * 6
            j = o + x * 3
            out[j] = (buf[r0 + i] + buf[r0 + i + 3]
                      + buf[r1 + i] + buf[r1 + i + 3]) >> 2
            out[j + 1] = (buf[r0 + i + 1] + buf[r0 + i + 4]
                          + buf[r1 + i + 1] + buf[r1 + i + 4]) >> 2
            out[j + 2] = (buf[r0 + i + 2] + buf[r0 + i + 5]
                          + buf[r1 + i + 2] + buf[r1 + i + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        size = write_png(out, rgb)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out, rgb)
    print(f"wrote {out} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
