#!/usr/bin/env python3
"""One Image: Rain Starts the Second the Laundry Goes Out.

A deterministic, stdlib-only 1024x1024 PNG renderer.  The joke is visual:
the whole yard is sunny and dry except for one dark cloud parked exactly
over the freshly hung laundry, already pouring rain onto it.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def px(x, y, c, a=255):
    x = int(x); y = int(y)
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i], buf[i + 1], buf[i + 2] = c
        else:
            t = a / 255.0
            buf[i] = clamp(buf[i] * (1 - t) + c[0] * t)
            buf[i + 1] = clamp(buf[i + 1] * (1 - t) + c[1] * t)
            buf[i + 2] = clamp(buf[i + 2] * (1 - t) + c[2] * t)


def lerp(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(y0, y1, top, bottom):
    for y in range(max(0, y0), min(H, y1)):
        c = lerp(top, bottom, (y - y0) / max(1, y1 - y0))
        row = bytes(c) * W
        buf[y * W * 3:(y + 1) * W * 3] = row


def rect(x0, y0, x1, y1, c, a=255):
    for y in range(int(y0), int(y1)):
        for x in range(int(x0), int(x1)):
            px(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        dy = (y - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - dy * dy))
        for x in range(int(cx - dx), int(cx + dx) + 1):
            px(x, y, c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def line(x0, y0, x1, y1, c, w=4, a=255):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    r = w / 2.0
    for i in range(n + 1):
        t = i / n
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, c, a)


def poly(points, c, a=255):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                px(x, y, c, a)


def outline_poly(points, c, w=5):
    for i in range(len(points)):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % len(points)]
        line(x0, y0, x1, y1, c, w)


def rounded_rect(x0, y0, x1, y1, r, c, a=255):
    rect(x0 + r, y0, x1 - r, y1, c, a)
    rect(x0, y0 + r, x1, y1 - r, c, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c, a)


# Tiny 5x7 bitmap font (only the glyphs the caption needs).
FONT = {
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def text(s, cx, y, scale, c, shadow=None):
    width = len(s) * 6 * scale - scale
    x = cx - width // 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    if shadow:
                        rect(x + gx * scale + 4, y + gy * scale + 4,
                             x + (gx + 1) * scale + 4, y + (gy + 1) * scale + 4, shadow)
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale, y + (gy + 1) * scale, c)
        x += 6 * scale


def cloud(cx, cy, scale, c, shade):
    # Puffy cartoon cloud from overlapping ellipses, flat-ish bottom.
    for dx, dy, rx, ry in ((-150, 18, 105, 52), (-78, -22, 105, 72),
                           (5, -42, 125, 84), (92, -20, 108, 70),
                           (158, 20, 92, 50), (0, 28, 190, 52)):
        ellipse(cx + dx * scale, cy + dy * scale, rx * scale, ry * scale, c)
    ellipse(cx, cy + 48 * scale, 185 * scale, 34 * scale, shade)


def pin(x, y):
    rect(x - 5, y - 18, x + 5, y + 16, (255, 190, 45))
    rect(x - 5, y - 4, x + 5, y + 2, (190, 110, 20))


def shirt(cx, top, w, h, c, dark, stripe=None):
    # Body with short sleeves; wavy hem sells wet cloth.
    body = [(cx - w * 0.34, top), (cx + w * 0.34, top),
            (cx + w * 0.36, top + h), (cx - w * 0.36, top + h)]
    sleeve_l = [(cx - w * 0.34, top + 6), (cx - w * 0.58, top + h * 0.34),
                (cx - w * 0.34, top + h * 0.48)]
    sleeve_r = [(cx + w * 0.34, top + 6), (cx + w * 0.58, top + h * 0.34),
                (cx + w * 0.34, top + h * 0.48)]
    poly(sleeve_l, c); poly(sleeve_r, c); poly(body, c)
    outline_poly(sleeve_l, dark, 5); outline_poly(sleeve_r, dark, 5)
    outline_poly(body, dark, 5)
    # Collar and wet shading patches.
    ellipse(cx, top + 4, w * 0.17, 15, dark)
    ellipse(cx, top + 2, w * 0.13, 11, c)
    ellipse(cx - w * 0.14, top + h * 0.72, w * 0.17, h * 0.2, dark, 70)
    ellipse(cx + w * 0.16, top + h * 0.5, w * 0.13, h * 0.16, dark, 55)
    if stripe:
        rect(cx - w * 0.35, top + h * 0.58, cx + w * 0.35, top + h * 0.7, stripe)
    # Drips off the hem.
    for dx in (-0.24, 0.0, 0.24):
        x = cx + w * dx
        line(x, top + h + 4, x, top + h + 26, (70, 170, 255), 5)
        circle(x, top + h + 32, 6, (70, 170, 255))


def draw():
    # Sunny sky and dry green yard everywhere (for now...).
    vgrad(0, 730, (38, 150, 245), (190, 238, 255))
    vgrad(730, H, (74, 190, 82), (35, 130, 55))
    rect(0, 724, W, 734, (52, 160, 66))

    # Smiling sun, top-left, minding its own business.
    for k in range(12):
        a = k * math.pi / 6
        line(122 + 88 * math.cos(a), 132 + 88 * math.sin(a),
             122 + 122 * math.cos(a), 132 + 122 * math.sin(a), (255, 190, 30), 13)
    circle(122, 132, 82, (255, 214, 64))
    circle(122, 132, 82, (255, 214, 64))
    ellipse(98, 150, 16, 10, (255, 160, 90), 170)
    ellipse(148, 150, 16, 10, (255, 160, 90), 170)
    circle(94, 118, 9, (90, 60, 10))
    circle(150, 118, 9, (90, 60, 10))
    for k in range(21):  # smile arc
        a = math.radians(25 + k * 6.5)
        circle(122 + 38 * math.cos(a), 132 + 34 * math.sin(a), 5, (90, 60, 10))

    # Small happy white cloud far right: it is NOT raining over there.
    cloud(905, 150, 0.42, (255, 255, 255), (220, 240, 255))

    # Distant fence and dry flowers on the sunny side.
    for x in range(0, W, 86):
        rect(x + 8, 668, x + 30, 736, (238, 226, 198))
        poly([(x + 8, 668), (x + 19, 648), (x + 30, 668)], (238, 226, 198))
    rect(0, 690, W, 702, (222, 206, 172))
    for i, (x, y) in enumerate(((70, 820), (120, 900), (880, 850),
                                (950, 790), (910, 930), (55, 950))):
        line(x, y + 26, x, y, (30, 130, 55), 5)
        for k in range(5):
            a = k * 2 * math.pi / 5
            circle(x + 13 * math.cos(a), y + 13 * math.sin(a), 10,
                   [(255, 90, 140), (255, 200, 40), (190, 110, 255)][i % 3])
        circle(x, y, 8, (255, 240, 170))

    # Clothesline posts.
    for x in (185, 745):
        rect(x - 13, 350, x + 13, 812, (128, 82, 45))
        rect(x - 13, 350, x - 3, 812, (160, 108, 62))
        rect(x - 44, 372, x + 44, 388, (128, 82, 45))
        ellipse(x, 816, 52, 13, (30, 110, 48), 150)

    # Sagging line (sampled parabola).
    line_pts = []
    for i in range(101):
        t = i / 100
        x = 185 + 560 * t
        y = 366 + 52 * 4 * t * (1 - t)
        line_pts.append((x, y))
    for (x0, y0), (x1, y1) in zip(line_pts, line_pts[1:]):
        line(x0, y0, x1, y1, (70, 70, 80), 5)

    def line_y(x):
        t = (x - 185) / 560
        return 366 + 52 * 4 * t * (1 - t)

    # --- The laundry: sheet, shirts, pants, socks. Fresh. Doomed. ---
    # Big white sheet with a pale blue stripe, wavy bottom edge.
    sheet = [(228, line_y(228) + 4), (402, line_y(402) + 4), (398, 618),
             (352, 596), (306, 622), (262, 598), (232, 616)]
    poly(sheet, (250, 252, 255))
    outline_poly(sheet, (150, 180, 205), 5)
    for y in (470, 505):
        line(238, y, 394, y - 8, (140, 205, 255), 13)
    ellipse(300, 560, 58, 40, (170, 205, 235), 90)  # soaked patch
    pin(248, line_y(248)); pin(382, line_y(382))

    shirt(492, line_y(492) + 2, 168, 205, (238, 64, 64), (165, 32, 40),
          stripe=(255, 235, 235))
    pin(452, line_y(452)); pin(532, line_y(532))

    # Teal trousers.
    waist = line_y(640) + 2
    pants = [(588, waist), (692, waist), (700, waist + 218), (656, waist + 218),
             (640, waist + 92), (624, waist + 218), (580, waist + 218)]
    poly(pants, (24, 165, 170))
    outline_poly(pants, (12, 105, 115), 5)
    rect(588, waist, 692, waist + 26, (12, 105, 115))
    ellipse(618, waist + 160, 24, 42, (12, 105, 115), 80)
    ellipse(668, waist + 130, 20, 36, (12, 105, 115), 70)
    for x in (602, 678):
        line(x, waist + 222, x, waist + 246, (70, 170, 255), 5)
        circle(x, waist + 252, 6, (70, 170, 255))
    pin(604, line_y(604)); pin(676, line_y(676))

    # A pair of stripy socks near the right post.
    for i, (sx, c) in enumerate(((716, (255, 170, 30)), (716, (150, 90, 230)))):
        sy = line_y(sx) + 2 + i * 0  # both pinned at the same spot pair-wise
        sock = [(sx - 34 + i * 40, sy), (sx - 6 + i * 40, sy),
                (sx - 6 + i * 40, sy + 74), (sx + 16 + i * 40, sy + 96),
                (sx + 8 + i * 40, sy + 118), (sx - 34 + i * 40, sy + 104)]
        poly(sock, c)
        outline_poly(sock, (90, 60, 90), 4)
        rect(sx - 34 + i * 40, sy + 18, sx - 6 + i * 40, sy + 30, (255, 255, 255))

    # --- ONE dark cloud, parked precisely over the laundry. ---
    cloud(472, 205, 1.18, (62, 72, 96), (42, 50, 72))
    ellipse(360, 150, 90, 42, (92, 104, 132), 150)
    ellipse(560, 132, 80, 38, (92, 104, 132), 130)
    # Grumpy cloud face: it knows exactly what it is doing.
    line(408, 196, 446, 212, (20, 24, 38), 9)
    line(536, 196, 498, 212, (20, 24, 38), 9)
    circle(428, 228, 10, (20, 24, 38))
    circle(516, 228, 10, (20, 24, 38))
    for k in range(17):  # frown arc
        a = math.radians(205 + k * 8)
        circle(472 + 34 * math.cos(a), 292 + 30 * math.sin(a), 5, (20, 24, 38))

    # Rain: diagonal streaks ONLY inside the laundry's column.
    for i in range(150):
        x = 225 + (i * 37) % 510
        y = 292 + (i * 83) % 500
        line(x, y, x - 17, y + 52, (80, 180, 255), 6, 215)
    for i in range(46):  # brighter front layer
        x = 240 + (i * 61) % 480
        y = 310 + (i * 113) % 470
        line(x, y, x - 14, y + 44, (190, 232, 255), 4, 230)

    # Puddle + splashes only under the laundry; grass elsewhere stays dry.
    ellipse(472, 862, 300, 54, (70, 160, 240))
    ellipse(472, 854, 262, 42, (120, 200, 255))
    for i in range(26):
        x = 230 + (i * 53) % 490
        y = 838 + (i * 29) % 52
        ellipse(x, y, 17, 5, (225, 245, 255), 190)
        line(x, y - 4, x - 7, y - 22, (190, 232, 255), 4)
        line(x, y - 4, x + 7, y - 22, (190, 232, 255), 4)

    # --- The owner, safely in the dry sunny strip, empty basket, stunned. ---
    px0 = 872
    ellipse(px0, 884, 74, 15, (30, 110, 48), 150)
    # Legs and shoes.
    line(px0 - 8, 758, px0 - 26, 862, (52, 64, 110), 24)
    line(px0 + 14, 758, px0 + 34, 862, (52, 64, 110), 24)
    ellipse(px0 - 34, 872, 26, 11, (40, 40, 48))
    ellipse(px0 + 44, 872, 26, 11, (40, 40, 48))
    # Torso (mustard sweater).
    torso = [(px0 - 42, 612), (px0 + 44, 612), (px0 + 36, 766), (px0 - 34, 766)]
    poly(torso, (245, 170, 35))
    outline_poly(torso, (185, 120, 18), 5)
    # Arms thrown up in disbelief.
    line(px0 - 36, 640, px0 - 96, 548, (245, 170, 35), 24)
    line(px0 + 38, 640, px0 + 94, 540, (245, 170, 35), 24)
    circle(px0 - 100, 542, 16, (255, 198, 160))
    circle(px0 + 98, 534, 16, (255, 198, 160))
    # Head: wide eyes, O mouth, hair bun.
    circle(px0, 548, 52, (255, 198, 160))
    ellipse(px0, 506, 54, 30, (92, 54, 32))
    circle(px0 + 44, 492, 20, (92, 54, 32))
    circle(px0 - 20, 548, 11, (255, 255, 255))
    circle(px0 + 18, 548, 11, (255, 255, 255))
    circle(px0 - 24, 548, 5, (30, 30, 40))   # pupils locked on the cloud
    circle(px0 + 14, 548, 5, (30, 30, 40))
    ellipse(px0 - 2, 582, 11, 15, (120, 45, 40))  # "oh no" mouth
    line(px0 - 34, 522, px0 - 8, 514, (92, 54, 32), 6)
    line(px0 + 32, 522, px0 + 6, 514, (92, 54, 32), 6)
    # Empty laundry basket at their feet (job done, reward: rain).
    basket = [(px0 - 118, 852), (px0 - 28, 852), (px0 - 40, 918), (px0 - 106, 918)]
    poly(basket, (196, 140, 80))
    outline_poly(basket, (140, 92, 45), 5)
    for i in range(4):
        line(px0 - 112 + i * 4, 868 + i * 13, px0 - 34 - i * 3, 868 + i * 13,
             (140, 92, 45), 4)
    for i in range(5):
        line(px0 - 104 + i * 18, 854, px0 - 98 + i * 15, 916, (140, 92, 45), 4)
    ellipse(px0 - 73, 852, 46, 10, (226, 176, 112))

    # Caption bar.
    rect(0, 946, W, H, (24, 32, 52))
    rect(0, 946, W, 954, (255, 190, 45))
    text("OF COURSE.", W // 2, 956, 7, (255, 255, 255), shadow=(0, 0, 0))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.dirname(
        os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
