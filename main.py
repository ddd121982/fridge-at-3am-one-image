#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure Python standard library only. Draws the inside of a fridge at 3 a.m.
where the food is living its secret night life: pickles playing poker around
a tiny table on the middle shelf, a milk carton standing guard beside them,
and on the top shelf a cake with one bite taken out of it and wide innocent
eyes. Warm fridge-bulb glow against dark blue night edges. No text anywhere
in the image. Writes ONE PNG to /output/entry.png (falls back to
./output/entry.png when /output is not writable).
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = rgb

    def blend(self, x, y, rgb, a):
        """Blend rgb over the pixel with alpha a (0..1)."""
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            if a >= 1:
                self.px[i], self.px[i + 1], self.px[i + 2] = rgb
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + rgb[k] * a)

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return self.px[i], self.px[i + 1], self.px[i + 2]


cv = Canvas(W, H)


# ---------------------------------------------------------------- shapes
def rect(x0, y0, x1, y1, rgb, a=1.0):
    x0, x1 = sorted((int(x0), int(x1)))
    y0, y1 = sorted((int(y0), int(y1)))
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            cv.blend(x, y, rgb, a)


def circle(cx, cy, r, rgb, a=1.0):
    cx, cy, r = int(cx), int(cy), int(r)
    for y in range(max(0, cy - r), min(H, cy + r + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            cv.blend(x, y, rgb, a)


def ellipse(cx, cy, rx, ry, rgb, a=1.0):
    cx, cy, rx, ry = int(cx), int(cy), int(rx), int(ry)
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1 - dy * dy)))
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            cv.blend(x, y, rgb, a)


def rrect(x0, y0, x1, y1, r, rgb, a=1.0):
    rect(x0 + r, y0, x1 - r, y1, rgb, a)
    rect(x0, y0 + r, x1, y1 - r, rgb, a)
    circle(x0 + r, y0 + r, r, rgb, a)
    circle(x1 - r, y0 + r, r, rgb, a)
    circle(x0 + r, y1 - r, r, rgb, a)
    circle(x1 - r, y1 - r, r, rgb, a)


def poly(points, rgb, a=1.0):
    """Scanline fill of a polygon given as [(x, y), ...]."""
    pts = [(float(x), float(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(max(0, int(xs[i])), min(W, int(xs[i + 1]) + 1)):
                cv.blend(x, y, rgb, a)


def line(x0, y0, x1, y1, rgb, width=1, a=1.0):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    r = max(1, width // 2)
    for s in range(steps + 1):
        t = s / steps
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, rgb, a)


def arc(cx, cy, r, a0, a1, rgb, width=3, a=1.0):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    for s in range(steps + 1):
        t = a0 + (a1 - a0) * s / steps
        circle(int(cx + r * math.cos(t)), int(cy + r * math.sin(t)),
               max(1, width // 2), rgb, a)


def vgrad(x0, y0, x1, y1, top, bottom):
    """Vertical gradient rect."""
    for y in range(max(0, y0), min(H, y1 + 1)):
        t = (y - y0) / max(1, (y1 - y0))
        rgb = tuple(int(top[k] * (1 - t) + bottom[k] * t) for k in range(3))
        for x in range(max(0, x0), min(W, x1 + 1)):
            cv.set(x, y, rgb)


def glow(cx, cy, rmax, rgb, amax=0.5):
    """Soft radial glow, computed per pixel so there is no banding."""
    rmax = int(rmax)
    for y in range(max(0, cy - rmax), min(H, cy + rmax + 1)):
        dy = y - cy
        for x in range(max(0, cx - rmax), min(W, cx + rmax + 1)):
            dx = x - cx
            d = math.sqrt(dx * dx + dy * dy)
            if d < rmax:
                t = 1 - d / rmax
                cv.blend(x, y, rgb, amax * t * t)


def rot(points, cx, cy, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s,
             cy + (x - cx) * s + (y - cy) * c) for x, y in points]


# ---------------------------------------------------------------- palette
NAVY_TOP = (22, 34, 66)
NAVY_BOT = (7, 12, 30)
FRAME = (4, 7, 18)
WALL_L = (38, 56, 96)
WALL_D = (16, 26, 54)
SHELF = (52, 72, 118)
SHELF_HI = (86, 108, 158)
WARM = (255, 214, 140)
BULB = (255, 244, 200)
PICKLE = (96, 168, 74)
PICKLE_D = (62, 122, 46)
PICKLE_L = (140, 200, 96)
TABLE = (150, 98, 58)
TABLE_D = (112, 70, 40)
MILK = (245, 244, 238)
MILK_BLUE = (58, 120, 200)
CAKE_BODY = (252, 240, 228)
FROST = (255, 158, 190)
CHERRY = (214, 40, 70)
INK = (24, 22, 30)
WHITE = (255, 255, 255)
CHIP_R = (214, 64, 64)
CHIP_B = (64, 110, 214)
CHIP_W = (240, 236, 224)


# ---------------------------------------------------------------- scene
def background():
    vgrad(0, 0, W - 1, H - 1, NAVY_TOP, NAVY_BOT)
    # fridge side walls, slightly lighter panels
    rect(24, 24, 120, H - 25, WALL_D)
    rect(W - 121, 24, W - 25, H - 25, WALL_D)
    # warm bulb glow from the top centre
    glow(512, 64, 430, WARM, 0.5)
    glow(512, 64, 240, (255, 226, 170), 0.45)
    # bulb fixture + bulb
    rect(452, 24, 572, 52, (30, 40, 70))
    circle(512, 66, 26, BULB)
    circle(512, 66, 16, (255, 252, 235))


def shelf(y):
    rect(24, y, W - 25, y + 22, SHELF)
    rect(24, y, W - 25, y + 4, SHELF_HI)
    # shadow under the shelf
    rect(24, y + 22, W - 25, y + 34, (0, 0, 0), 0.35)


def cake(cx, base_y):
    """Cake with one bite taken out and wide innocent eyes, top shelf."""
    # plate
    ellipse(cx, base_y + 4, 150, 18, (210, 214, 226))
    ellipse(cx, base_y, 150, 16, (238, 240, 246))
    # body
    rrect(cx - 118, base_y - 108, cx + 118, base_y - 2, 22, CAKE_BODY)
    # pink frosting top with drips
    rrect(cx - 118, base_y - 108, cx + 118, base_y - 66, 22, FROST)
    for dx, dr in ((-96, 14), (-58, 18), (-16, 13), (28, 17), (70, 14), (104, 12)):
        circle(cx + dx, base_y - 66, dr, FROST)
    # cherry
    circle(cx - 78, base_y - 116, 14, CHERRY)
    circle(cx - 82, base_y - 120, 5, (255, 120, 150))
    # THE BITE: a chunk missing from the top-right edge, showing the dark
    # fridge behind it (the cake is pretending it was never touched).
    circle(cx + 104, base_y - 98, 34, NAVY_TOP)
    circle(cx + 118, base_y - 70, 22, NAVY_TOP)
    circle(cx + 88, base_y - 110, 20, NAVY_TOP)
    # crumbs where the bite was taken
    for dx, dy, r in ((96, -64, 4), (116, -52, 3), (84, -52, 3)):
        circle(cx + dx, base_y + dy, r, (226, 200, 170))
    # wide innocent eyes, pupils slid sideways (caught in the act)
    for ex in (cx - 42, cx + 42):
        circle(ex, base_y - 40, 21, WHITE)
        circle(ex + 9, base_y - 40, 10, INK)
        circle(ex + 12, base_y - 43, 3, WHITE)
    # raised worried eyebrows
    line(cx - 62, base_y - 70, cx - 24, base_y - 74, INK, 4)
    line(cx + 24, base_y - 74, cx + 62, base_y - 70, INK, 4)
    # tiny nervous mouth
    circle(cx, base_y - 8, 5, INK)


def pickle_char(cx, cy, s, lean=0.0, face="happy"):
    """One green pickle character, s = scale, lean = tilt in radians."""
    body = (PICKLE,)
    # body: capsule, end circles centred on the (possibly tilted) axis
    pts_top = rot([(cx - 26 * s, cy - 52 * s), (cx + 26 * s, cy - 52 * s),
                   (cx + 26 * s, cy + 42 * s), (cx - 26 * s, cy + 42 * s)],
                  cx, cy, lean)
    top_c = rot([(cx, cy - 52 * s)], cx, cy, lean)[0]
    bot_c = rot([(cx, cy + 42 * s)], cx, cy, lean)[0]
    poly(pts_top, PICKLE)
    circle(top_c[0], top_c[1], 26 * s, PICKLE)
    circle(bot_c[0], bot_c[1], 26 * s, PICKLE)
    # bumpy skin
    for dx, dy in ((-16, -34), (12, -38), (-8, -6), (16, -2), (-14, 22), (10, 26)):
        circle(int(cx + dx * s), int(cy + dy * s), int(5 * s), PICKLE_D)
    for dx, dy in ((-18, -20), (14, 12)):
        circle(int(cx + dx * s), int(cy + dy * s), int(4 * s), PICKLE_L)
    # face
    ex, ey = int(20 * s), int(-16 * s)
    for sx in (-1, 1):
        circle(cx + sx * ex, cy + ey, int(9 * s), WHITE)
        circle(cx + sx * ex + int(3 * s), cy + ey, int(4.5 * s), INK)
    if face == "happy":
        arc(cx, cy + int(6 * s), int(13 * s), 0.15 * math.pi, 0.85 * math.pi,
            INK, 4)
    elif face == "smug":
        arc(cx, cy + int(8 * s), int(12 * s), 0.2 * math.pi, 0.8 * math.pi,
            INK, 4)
        line(cx - 28 * s, cy - 32 * s, cx - 12 * s, cy - 28 * s, INK, 4)
    else:  # worried
        arc(cx, cy + int(16 * s), int(9 * s), 1.15 * math.pi, 1.85 * math.pi,
            INK, 4)


def card(cx, cy, w, h, ang, pip, pip_rgb):
    """A playing card, tilted, with a pip drawn as a small polygon."""
    pts = rot([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
               (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)],
              cx, cy, ang)
    poly(pts, (250, 248, 240))
    poly(rot([(cx - w / 2 + 2, cy - h / 2 + 2), (cx + w / 2 - 2, cy - h / 2 + 2),
              (cx + w / 2 - 2, cy + h / 2 - 2), (cx - w / 2 + 2, cy + h / 2 - 2)],
             cx, cy, ang), (250, 248, 240))
    if pip == "heart":
        r = w * 0.22
        circle(int(cx - r * 0.7), int(cy - r * 0.3), int(r), pip_rgb)
        circle(int(cx + r * 0.7), int(cy - r * 0.3), int(r), pip_rgb)
        poly([(cx - r * 1.5, cy), (cx + r * 1.5, cy),
              (cx, cy + r * 1.8)], pip_rgb)
    else:  # spade-ish diamond
        poly([(cx, cy - w * 0.28), (cx + w * 0.22, cy),
              (cx, cy + w * 0.28), (cx - w * 0.22, cy)], pip_rgb)


def chips(cx, cy, colors):
    for i, c in enumerate(colors):
        circle(cx, cy - i * 9, 13, c)
        circle(cx, cy - i * 9, 5, (255, 255, 255), 0.85)


def poker_table(cx, cy):
    # soft shadow on the shelf, under the table
    ellipse(cx, cy + 44, 200, 12, (0, 0, 0), 0.35)
    # legs end at the shelf (y = 560)
    line(cx - 120, cy + 10, cx - 100, cy + 40, TABLE_D, 10)
    line(cx + 120, cy + 10, cx + 100, cy + 40, TABLE_D, 10)
    # top
    ellipse(cx, cy, 195, 34, TABLE)
    ellipse(cx, cy - 6, 195, 32, (176, 118, 70))
    # green felt centre
    ellipse(cx, cy - 6, 150, 24, (52, 122, 74))
    # cards on the felt
    card(cx - 62, cy - 14, 34, 48, -0.35, "heart", (214, 48, 64))
    card(cx + 4, cy - 18, 34, 48, 0.12, "diamond", INK)
    card(cx + 66, cy - 12, 34, 48, 0.4, "heart", (214, 48, 64))
    # chip stacks
    chips(cx - 118, cy - 8, [CHIP_R, CHIP_W, CHIP_B])
    chips(cx + 122, cy - 6, [CHIP_B, CHIP_R, CHIP_W, CHIP_B])
    chips(cx + 40, cy + 2, [CHIP_W, CHIP_R])


def milk_carton(cx, base_y):
    """Milk carton standing guard: tall, stern, arms crossed."""
    # shadow
    ellipse(cx, base_y + 4, 66, 10, (0, 0, 0), 0.4)
    # body
    rrect(cx - 52, base_y - 168, cx + 52, base_y, 6, MILK)
    # folded top
    poly([(cx - 52, base_y - 168), (cx + 52, base_y - 168),
          (cx + 30, base_y - 196), (cx - 30, base_y - 196)], (228, 226, 218))
    rect(cx - 30, base_y - 200, cx + 30, base_y - 190, MILK_BLUE)
    # label band
    rect(cx - 52, base_y - 118, cx + 52, base_y - 66, (208, 232, 250))
    rect(cx - 52, base_y - 118, cx + 52, base_y - 112, MILK_BLUE)
    rect(cx - 52, base_y - 72, cx + 52, base_y - 66, MILK_BLUE)
    # stern guard face
    for ex in (cx - 20, cx + 20):
        circle(ex, base_y - 140, 10, WHITE)
        circle(ex, base_y - 140, 5, INK)
    # angled brows = on duty
    line(cx - 32, base_y - 158, cx - 10, base_y - 152, INK, 4)
    line(cx + 10, base_y - 152, cx + 32, base_y - 158, INK, 4)
    # flat unimpressed mouth
    line(cx - 12, base_y - 128, cx + 12, base_y - 128, INK, 4)
    # crossed arms
    line(cx - 50, base_y - 96, cx + 50, base_y - 60, (226, 224, 216), 10)
    line(cx + 50, base_y - 96, cx - 50, base_y - 60, (226, 224, 216), 10)
    # little guard badge
    poly([(cx, base_y - 56), (cx + 9, base_y - 47), (cx, base_y - 38),
          (cx - 9, base_y - 47)], (255, 200, 60))


def bottom_jars():
    # dark jars on the bottom shelf, one peeking
    rrect(150, 690, 260, 830, 18, (30, 44, 78))
    rect(176, 668, 234, 692, (52, 72, 118))
    rrect(700, 700, 830, 830, 18, (26, 38, 70))
    rect(736, 678, 794, 702, (52, 72, 118))
    # a small pickle jar with eyes, watching the game
    rrect(880, 730, 960, 830, 12, (40, 66, 44))
    circle(906, 770, 8, WHITE)
    circle(934, 770, 8, WHITE)
    circle(907, 770, 4, INK)
    circle(935, 770, 4, INK)


def draw():
    background()
    # ---- top shelf: the cake pretending it was never touched
    cake(330, 296)
    # a jar of jam watching from the top shelf corner
    rrect(760, 210, 880, 296, 14, (58, 30, 44))
    rect(786, 192, 854, 212, (120, 70, 90))
    circle(806, 250, 7, WHITE)
    circle(834, 250, 7, WHITE)
    circle(807, 250, 3, INK)
    circle(835, 250, 3, INK)
    shelf(300)
    # ---- middle shelf: the poker game, milk on guard
    pickle_char(480, 428, 0.85, lean=0.0, face="smug")   # dealer, behind table
    poker_table(480, 520)
    pickle_char(310, 470, 1.0, lean=0.16, face="happy")  # left player
    pickle_char(652, 470, 1.0, lean=-0.16, face="worried")  # right player
    # little arms reaching for the cards
    line(330, 500, 392, 512, PICKLE_D, 9)
    line(632, 500, 566, 512, PICKLE_D, 9)
    milk_carton(842, 556)                                 # the guard
    shelf(560)
    # ---- bottom shelf: dark, quiet watchers
    bottom_jars()
    shelf(830)
    # vignette: dark blue night edges (few wide steps, cheap)
    for i in range(18):
        t = i / 18
        a = 0.028 * t ** 1.5
        rect(0, 0, W - 1, int(46 * t) + 2, (2, 4, 12), a)
        rect(0, H - 1 - int(46 * t) - 2, W - 1, H - 1, (2, 4, 12), a)
        rect(0, 0, int(46 * t) + 2, H - 1, (2, 4, 12), a)
        rect(W - 1 - int(46 * t) - 2, 0, W - 1, H - 1, (2, 4, 12), a)


# ---------------------------------------------------------------- PNG
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def write_png(path):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += cv.px[y * W * 3:(y + 1) * W * 3]
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = os.path.join("output", "entry.png")
        size = write_png(out)
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
