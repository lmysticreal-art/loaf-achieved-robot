#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Draws one 1024x1024 PNG to /output/entry.png (or $OUTPUT_DIR/entry.png).
Pure standard library: a tiny span rasterizer renders at 2x and box-
downsamples for anti-aliasing, then a zlib PNG encoder writes the file.
Deterministic: fixed geometry, seeded flour dust, same bytes every run.
"""

import math
import os
import random
import struct
import zlib

S = 2            # supersample factor
W = H = 1024 * S

# palette (warm kitchen, dark-brown outlines for thumbnail readability)
INK = (91, 58, 41)
CREAM = (255, 244, 224)
METAL = (250, 231, 201)
METAL_SH = (232, 201, 160)
TEAL = (64, 145, 150)
TEAL_DK = (43, 108, 115)
APRON = (255, 252, 245)
AMBER = (255, 176, 66)
AMBER_DK = (214, 116, 32)
CRUST = (201, 124, 52)
CRUST_DK = (154, 84, 34)
CRUST_LT = (238, 178, 105)
WOOD = (166, 106, 62)
WOOD_DK = (128, 76, 42)
FLOUR = (255, 255, 252)
CHEEK = (244, 150, 128)
LEAF = (110, 160, 90)


class Canvas:
    def __init__(self):
        self.rows = [bytearray(W * 3) for _ in range(H)]

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y), int(y + h)):
            self.span(yy, x, x + w - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], color)

    def line(self, x1, y1, x2, y2, width, color):
        dx, dy = x2 - x1, y2 - y1
        length = max(1.0, math.hypot(dx, dy))
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def blob(self, cx, cy, r, color, seed):
        rng = random.Random(seed)
        for _ in range(9):
            a = rng.uniform(0, 2 * math.pi)
            d = rng.uniform(0, r * 0.55)
            self.circle(cx + d * math.cos(a), cy + d * math.sin(a) * 0.75,
                        r * rng.uniform(0.35, 0.62), color)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw():
    c = Canvas()
    u = S  # design units are 1024-space; multiply coords by u via helper
    def X(v): return v * u

    # --- warm wall gradient + arch glow ---
    top, bot = (252, 224, 178), (243, 183, 120)
    for y in range(H):
        c.span(y, 0, W - 1, lerp(top, bot, y / H))
    c.ellipse(X(512), X(500), X(430), X(470), (253, 233, 196))
    c.ellipse(X(512), X(500), X(360), X(400), (254, 240, 210))
    # bunting / shelf hints, kept quiet
    c.rect(X(70), X(210), X(190), X(14), WOOD)
    for i, col in enumerate((TEAL, AMBER, CHEEK)):
        c.rrect(X(95 + i * 58), X(158), X(38), X(52), X(8), col)
        c.rect(X(95 + i * 58), X(150), X(38), X(12), INK)
    c.rect(X(770), X(210), X(190), X(14), WOOD)
    c.ellipse(X(830), X(178), X(34), X(30), LEAF)
    c.polygon([(X(806), X(196)), (X(854), X(196)), (X(844), X(212)),
               (X(816), X(212))], CRUST_DK)
    c.circle(X(920), X(182), X(26), AMBER)
    c.circle(X(920), X(182), X(17), (255, 214, 130))

    # --- counter ---
    c.rect(0, X(884), W, H - X(884), WOOD)
    c.rect(0, X(884), W, X(16), WOOD_DK)
    for i in range(5):
        c.rect(0, X(918 + i * 24), W, X(3), WOOD_DK)
    c.ellipse(X(512), X(902), X(330), X(34), (146, 90, 50))  # soft shadow

    # --- arms raised (behind board, in front of body sides) ---
    for sx, ex, hx, hy in ((330, 206, 238, 306), (694, 818, 786, 378)):
        c.line(X(sx), X(700), X(ex), X(540), X(78), INK)
        c.line(X(ex), X(540), X(hx), X(hy), X(78), INK)
        c.line(X(sx), X(700), X(ex), X(540), X(58), TEAL)
        c.line(X(ex), X(540), X(hx), X(hy), X(58), TEAL)
        c.circle(X(ex), X(540), X(40), INK)
        c.circle(X(ex), X(540), X(31), METAL)
    # shoulder joints
    for sx in (330, 694):
        c.circle(X(sx), X(700), X(52), INK)
        c.circle(X(sx), X(700), X(42), METAL)

    # --- body + apron ---
    c.rrect(X(322), X(636), X(380), X(286), X(90), INK)
    c.rrect(X(334), X(648), X(356), X(262), X(80), TEAL)
    c.polygon([(X(400), X(672)), (X(624), X(672)), (X(668), X(910)),
               (X(356), X(910))], INK)
    c.polygon([(X(410), X(684)), (X(614), X(684)), (X(654), X(900)),
               (X(370), X(900))], APRON)
    c.line(X(410), X(684), X(462), X(640), X(16), APRON)
    c.line(X(614), X(684), X(562), X(640), X(16), APRON)
    # apron pocket + flour handprint smudges
    c.rrect(X(462), X(792), X(100), X(76), X(14), (240, 232, 214))
    c.blob(X(452), X(748), X(40), FLOUR, 11)
    c.blob(X(596), X(716), X(30), FLOUR, 12)
    c.blob(X(512), X(852), X(26), FLOUR, 13)
    # neck
    c.rect(X(472), X(606), X(80), X(52), METAL_SH)

    # --- head ---
    c.rrect(X(292), X(356), X(440), X(300), X(110), INK)
    c.rrect(X(306), X(370), X(412), X(272), X(98), METAL)
    c.ellipse(X(512), X(452), X(168), X(112), CREAM)  # face plate glow
    # ear dials
    for ex in (292, 732):
        c.circle(X(ex), X(512), X(40), INK)
        c.circle(X(ex), X(512), X(30), AMBER)
        c.circle(X(ex), X(512), X(13), AMBER_DK)
    # big glowing eye (left), proud squint (right)
    c.circle(X(438), X(478), X(58), INK)
    c.circle(X(438), X(478), X(48), AMBER)
    c.circle(X(438), X(478), X(30), (255, 205, 110))
    c.circle(X(438), X(486), X(17), INK)
    c.circle(X(424), X(462), X(11), FLOUR)
    c.arc(X(596), X(492), X(44), math.radians(195), math.radians(345),
          X(17), INK)
    # raised proud brow over glowing eye
    c.arc(X(438), X(448), X(62), math.radians(205), math.radians(320),
          X(13), INK)
    # cheeks + open delighted smile
    c.ellipse(X(382), X(552), X(36), X(22), CHEEK)
    c.ellipse(X(642), X(552), X(36), X(22), CHEEK)
    c.ellipse(X(512), X(566), X(46), X(36), INK)
    c.ellipse(X(512), X(558), X(38), X(28), (122, 52, 44))
    c.ellipse(X(512), X(580), X(24), X(13), (238, 130, 120))
    # flour dusted all over the face
    c.blob(X(356), X(414), X(34), FLOUR, 21)
    c.blob(X(668), X(428), X(28), FLOUR, 22)
    c.blob(X(596), X(604), X(24), FLOUR, 23)
    c.blob(X(420), X(618), X(20), FLOUR, 24)

    # --- tilted chef hat, flour-dusted ---
    c.ellipse(X(430), X(352), X(128), X(70), INK)
    c.ellipse(X(430), X(345), X(118), X(63), FLOUR)
    c.circle(X(356), X(330), X(54), FLOUR)
    c.circle(X(430), X(302), X(64), FLOUR)
    c.circle(X(506), X(332), X(50), FLOUR)
    c.rrect(X(330), X(350), X(252), X(50), X(22), INK)
    c.rrect(X(340), X(358), X(232), X(34), X(15), (246, 240, 228))
    c.blob(X(430), X(314), X(30), (255, 255, 255), 31)
    # antenna wheat peeking beside hat
    c.line(X(648), X(372), X(700), X(268), X(10), LEAF)
    for i in range(4):
        yy = 268 + i * 24
        c.ellipse(X(700 - i * 4), X(yy), X(13), X(22), AMBER)
        c.ellipse(X(678 - i * 4), X(yy + 12), X(11), X(19), CRUST_LT)

    # --- board hoisted overhead, tilted, loaf sliding ---
    # board: rotated plank (polygon), right side lower
    board = [(X(164), X(228)), (X(860), X(310)), (X(848), X(366)),
             (X(156), X(286))]
    c.polygon([(x, y + X(10)) for x, y in board], INK)
    c.polygon(board, WOOD)
    c.line(X(182), X(260), X(842), X(340), X(7), WOOD_DK)
    c.line(X(178), X(278), X(838), X(356), X(5), (196, 138, 84))
    # hands gripping board ends
    for hx, hy in ((238, 292), (786, 364)):
        c.circle(X(hx), X(hy), X(44), INK)
        c.circle(X(hx), X(hy), X(35), METAL)
        for f in (-22, 0, 22):
            c.line(X(hx + f), X(hy - 30), X(hx + f), X(hy + 6), X(13), INK)

    # lopsided sourdough: big sagging dome leaning right, droop over edge
    loaf = []
    for i in range(41):
        t = i / 40
        a = math.pi * (1 - t)               # left -> right over the top
        cx = 500 + 46 * t                   # lean: top drifts right
        rx = 216 - 26 * t
        ry = 196 + 22 * math.sin(t * math.pi) - 40 * t
        loaf.append((X(cx + rx * math.cos(a)), X(256 - ry * math.sin(a)
                                                  + 52 * t)))
    loaf += [(X(764), X(334)), (X(730), X(366)), (X(316), X(294)),
             (X(276), X(268))]
    c.polygon([(x, y + X(9)) for x, y in loaf], INK)
    c.polygon(loaf, CRUST)
    # sagging belly highlight + droop lip on the low side
    c.ellipse(X(540), X(186), X(150), X(92), (233, 168, 98))
    c.ellipse(X(726), X(320), X(56), X(42), CRUST)
    c.ellipse(X(726), X(310), X(44), X(31), CRUST_LT)
    # scoring slashes (pale cuts)
    for sx, sy in ((408, 166), (516, 140), (618, 160)):
        c.arc(X(sx), X(sy + 26), X(52), math.radians(215),
              math.radians(325), X(15), (250, 226, 182))
    # flour dusting on crust
    c.blob(X(452), X(120), X(38), FLOUR, 41)
    c.blob(X(632), X(216), X(32), FLOUR, 42)
    c.blob(X(356), X(232), X(26), FLOUR, 43)
    # steam curls
    for sx, ph in ((420, 0), (540, 2), (650, 4)):
        pts = [(X(sx + 20 * math.sin(ph + i / 6 * 2.4)), X(104 - i * 11))
               for i in range(7)]
        for a, b in zip(pts, pts[1:]):
            c.line(a[0], a[1], b[0], b[1], X(11), (255, 252, 246))

    # --- flour sack tipped at left, spill + scoop ---
    c.polygon([(X(96), X(884)), (X(116), X(748)), (X(238), X(748)),
               (X(252), X(884))], INK)
    c.polygon([(X(108), X(884)), (X(126), X(760)), (X(228), X(760)),
               (X(240), X(884))], (238, 222, 192))
    c.ellipse(X(177), X(758), X(56), X(20), FLOUR)
    c.blob(X(177), X(824), X(40), (250, 240, 220), 51)
    c.ellipse(X(300), X(890), X(86), X(18), FLOUR)
    c.blob(X(268), X(884), X(34), FLOUR, 52)
    # rolling pin right
    c.line(X(782), X(856), X(924), X(856), X(44), INK)
    c.line(X(782), X(856), X(924), X(856), X(34), CRUST_LT)
    c.line(X(742), X(856), X(782), X(856), X(18), WOOD_DK)
    c.line(X(924), X(856), X(964), X(856), X(18), WOOD_DK)

    # --- airborne flour dust + sparkles + falling crumbs ---
    rng = random.Random(7)
    for _ in range(150):
        x = rng.uniform(60, 964); y = rng.uniform(90, 860)
        r = rng.uniform(2, 6)
        c.circle(X(x), X(y), X(r), FLOUR)
    for sx, sy in ((238, 238), (806, 250), (862, 470), (168, 520)):
        c.polygon([(X(sx), X(sy - 30)), (X(sx + 9), X(sy - 9)),
                   (X(sx + 30), X(sy)), (X(sx + 9), X(sy + 9)),
                   (X(sx), X(sy + 30)), (X(sx - 9), X(sy + 9)),
                   (X(sx - 30), X(sy)), (X(sx - 9), X(sy - 9))], AMBER)
    for cx, cy, r in ((716, 452, 8), (752, 500, 6), (690, 492, 5)):
        c.circle(X(cx), X(cy), X(r), CRUST_DK)
    return c


def downsample(canvas):
    out = []
    for y in range(1024):
        r0 = canvas.rows[2 * y]; r1 = canvas.rows[2 * y + 1]
        row = bytearray(1024 * 3)
        for x in range(1024):
            i = 6 * x; j = 3 * x
            row[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) // 4
            row[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) // 4
            row[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) // 4
        out.append(bytes(row))
    return out


def png_bytes(rows):
    raw = b"".join(b"\x00" + r for r in rows)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(downsample(draw()))
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print(f"Loaf achieved: wrote {path} ({len(data)} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
