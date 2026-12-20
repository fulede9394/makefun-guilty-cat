#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

A tiny flat-illustration renderer (stdlib only) that paints one very
suspicious orange tabby sitting next to a freshly toppled coffee mug.
Everything is drawn with scanline shape fills on a 2x supersampled
canvas, box-downsampled to 1024x1024, and written out through a
hand-rolled PNG encoder. Fully deterministic: no randomness, no clock.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = H = 1024                # final image size
CW = CH = W * SS            # canvas size while painting


# ---------------------------------------------------------------- canvas

class Canvas:
    """RGB bytearray canvas with scanline shape fills (canvas pixels)."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def _span(self, y, x0, x1, rgb):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        row = y * self.w * 3
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, rgb):
        for yy in range(int(y), int(y + h)):
            self._span(yy, x, x + w - 1, rgb)

    def ellipse(self, cx, cy, rx, ry, rgb):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1.0 - t * t)
            self._span(yy, cx - half, cx + half, rgb)

    def poly(self, pts, rgb):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, nodes[i], nodes[i + 1], rgb)

    def capsule(self, x1, y1, x2, y2, r, rgb):
        """Thick line segment: stamp discs along the way."""
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / max(1.0, r * 0.45)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, rgb)

    def arc(self, cx, cy, rx, ry, a0, a1, r, rgb):
        """Elliptical arc stroke, angles in degrees (0 = east, CW down)."""
        steps = max(8, int(abs(a1 - a0) / 3))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.capsule(prev[0], prev[1], p[0], p[1], r, rgb)
            prev = p


def S(v):
    """Scale a design coordinate (1024-space) to canvas pixels."""
    return v * SS


# ---------------------------------------------------------------- palette

WALL_TOP = (250, 231, 199)
WALL_BOT = (243, 205, 158)
TABLE = (166, 106, 62)
TABLE_DARK = (140, 86, 47)
FUR = (238, 145, 54)
FUR_DARK = (205, 108, 32)
FUR_LIGHT = (252, 205, 140)
CREAM = (255, 244, 224)
PINK = (244, 150, 150)
INK = (52, 36, 28)
MUG = (198, 52, 52)
MUG_DARK = (158, 36, 36)
COFFEE = (74, 42, 24)
COFFEE_LITE = (122, 76, 42)
LEAF = (88, 150, 84)
LEAF_DARK = (62, 118, 60)
FRAME = (110, 72, 44)
SHADOW = (214, 172, 120)


# ---------------------------------------------------------------- scene

def paint():
    c = Canvas(CW, CH, WALL_TOP)

    # wall: soft vertical gradient in horizontal bands
    horizon = S(700)
    bands = 48
    for i in range(bands):
        t = i / (bands - 1)
        rgb = tuple(int(WALL_TOP[k] + (WALL_BOT[k] - WALL_TOP[k]) * t)
                    for k in range(3))
        c.rect(0, horizon * i / bands, CW, horizon / bands + 2, rgb)

    # tabletop the crime happened on
    c.rect(0, horizon, CW, CH - horizon, TABLE)
    for i, yy in enumerate(range(742, 1024, 56)):
        c.rect(0, S(yy), CW, S(5), TABLE_DARK)
    c.rect(0, horizon, CW, S(8), TABLE_DARK)

    # crooked picture frame on the wall (knocked askew in the scuffle)
    cx, cy, fw, fh, tilt = 838, 196, 216, 168, 0.10
    corners = []
    for dx, dy in ((-fw/2, -fh/2), (fw/2, -fh/2), (fw/2, fh/2), (-fw/2, fh/2)):
        corners.append((S(cx + dx * math.cos(tilt) - dy * math.sin(tilt)),
                        S(cy + dx * math.sin(tilt) + dy * math.cos(tilt))))
    c.poly(corners, FRAME)
    inner = []
    for dx, dy in ((-fw/2 + 16, -fh/2 + 16), (fw/2 - 16, -fh/2 + 16),
                   (fw/2 - 16, fh/2 - 16), (-fw/2 + 16, fh/2 - 16)):
        inner.append((S(cx + dx * math.cos(tilt) - dy * math.sin(tilt)),
                      S(cy + dx * math.sin(tilt) + dy * math.cos(tilt))))
    c.poly(inner, (196, 224, 232))
    # little fish portrait inside the frame
    fx, fy = S(cx - 6), S(cy + 4)
    c.ellipse(fx, fy, S(46), S(24), (240, 160, 70))
    c.poly([(fx + S(40), fy), (fx + S(76), fy - S(26)),
            (fx + S(76), fy + S(26))], (240, 160, 70))
    c.ellipse(fx - S(26), fy - S(6), S(5), S(5), INK)

    # potted plant, far left, an innocent bystander
    c.poly([(S(58), S(700)), (S(150), S(700)), (S(136), S(606)),
            (S(72), S(606))], (186, 92, 58))
    c.rect(S(64), S(588), S(80), S(22), (160, 74, 44))
    for ang, ln in ((-70, 150), (-45, 185), (-18, 205), (12, 190), (40, 160)):
        a = math.radians(ang - 90)
        tipx, tipy = 104 + ln * math.cos(a), 600 + ln * math.sin(a)
        c.capsule(S(104), S(600), S(tipx), S(tipy), S(7), LEAF_DARK)
        c.ellipse(S(tipx), S(tipy), S(30), S(15), LEAF)

    # ------------------------------------------------------------ puddle
    # spreading coffee pool under and around the fallen mug
    c.ellipse(S(742), S(872), S(238), S(58), COFFEE)
    c.ellipse(S(600), S(896), S(120), S(34), COFFEE)
    c.ellipse(S(880), S(838), S(96), S(30), COFFEE)
    c.ellipse(S(720), S(858), S(150), S(30), COFFEE_LITE)
    # drip trail crawling toward the table edge, ending in a fat droplet
    c.capsule(S(830), S(900), S(858), S(950), S(10), COFFEE)
    c.ellipse(S(862), S(962), S(20), S(14), COFFEE)
    # splash droplets flung by the impact
    for dx, dy, r in ((512, 806, 10), (556, 776, 8), (918, 780, 9),
                      (962, 824, 7), (664, 766, 7), (486, 852, 8)):
        c.ellipse(S(dx), S(dy), S(r), S(r * 0.8), COFFEE)
    # (the incriminating paw prints are stamped later, on top of the
    # cat's shadow, so the evidence trail stays visible)

    # ------------------------------------------------------------ the mug
    # lying on its side, mouth facing the puddle, handle up in surrender
    mug_cx, mug_cy = 756, 796
    c.ellipse(S(mug_cx - 96), S(mug_cy + 52), S(120), S(20), TABLE_DARK)
    # body: rotated rounded slab approximated by stacked ellipses
    for i in range(13):
        t = i / 12
        x = mug_cx - 88 + 176 * t
        y = mug_cy + 34 - 68 * t          # tilted, rim lower-left
        c.ellipse(S(x), S(y), S(30), S(58), MUG)
    # rim opening with the last of the coffee still in it
    c.ellipse(S(mug_cx - 96), S(mug_cy + 38), S(26), S(56), MUG_DARK)
    c.ellipse(S(mug_cx - 98), S(mug_cy + 44), S(17), S(44), COFFEE)
    # base disc
    c.ellipse(S(mug_cx + 94), S(mug_cy - 36), S(22), S(54), MUG_DARK)
    # handle arc sticking up
    c.arc(S(mug_cx + 18), S(mug_cy - 66), S(52), S(44), 180, 360, S(13), MUG)
    c.arc(S(mug_cx + 18), S(mug_cy - 66), S(52), S(44), 195, 345, S(6), MUG_DARK)
    # glossy highlight stripe
    c.capsule(S(mug_cx - 60), S(mug_cy - 6), S(mug_cx + 66),
              S(mug_cy - 58), S(9), (232, 120, 110))

    # ------------------------------------------------------------ the cat
    # soft shadow pooling under the suspect
    c.ellipse(S(392), S(918), S(252), S(44), TABLE_DARK)

    # tail curling around the front, tip twitching (striped)
    tail_pts = [(196, 842), (168, 896), (236, 936), (356, 946), (470, 930)]
    for i in range(len(tail_pts) - 1):
        c.capsule(S(tail_pts[i][0]), S(tail_pts[i][1]),
                  S(tail_pts[i + 1][0]), S(tail_pts[i + 1][1]), S(30), FUR)
    for tx, ty in ((196, 884), (286, 934), (398, 942)):
        c.capsule(S(tx), S(ty - 24), S(tx + 10), S(ty + 24), S(11), FUR_DARK)
    c.ellipse(S(482), S(926), S(34), S(28), FUR_LIGHT)

    # haunches and seated body: one big pear
    c.ellipse(S(384), S(736), S(196), S(208), FUR)
    c.ellipse(S(384), S(806), S(150), S(140), FUR_LIGHT)   # belly bib
    # back stripes
    for sx, sy, ln in ((252, 640, 64), (232, 716, 72), (248, 792, 60)):
        c.capsule(S(sx), S(sy), S(sx + ln), S(sy + 16), S(13), FUR_DARK)

    # hind feet splayed at the base, toe beans showing
    for fx in (262, 500):
        c.ellipse(S(fx), S(916), S(62), S(30), FUR)
        for ox in (-34, 0, 34):
            c.ellipse(S(fx + ox), S(928), S(11), S(9), PINK)

    # planted front leg (the alibi leg)
    c.capsule(S(316), S(742), S(306), S(896), S(34), FUR)
    c.ellipse(S(306), S(902), S(42), S(26), FUR_LIGHT)
    c.capsule(S(282), S(816), S(330), S(816), S(10), FUR_DARK)

    # THE raised paw: still hovering mid-air beside the scene of the crime,
    # beans smeared with fresh coffee (the smoking gun)
    c.capsule(S(478), S(712), S(592), S(636), S(38), FUR)
    c.capsule(S(528), S(682), S(558), S(712), S(11), FUR_DARK)
    c.ellipse(S(618), S(622), S(54), S(48), FUR_LIGHT)     # paw pad side
    c.ellipse(S(618), S(636), S(23), S(18), PINK)          # main bean
    for ox, oy in ((-36, -18), (0, -30), (36, -18)):
        c.ellipse(S(618 + ox), S(622 + oy), S(11), S(13), PINK)
    c.ellipse(S(630), S(640), S(26), S(15), COFFEE_LITE)   # coffee smudge
    c.ellipse(S(648), S(612), S(12), S(9), COFFEE)
    # motion ticks: it was JUST there
    for ax, ay, bx, by in ((678, 548, 708, 520), (700, 602, 740, 590),
                           (676, 662, 712, 678)):
        c.capsule(S(ax), S(ay), S(bx), S(by), S(7), INK)

    # ears pressed flat and sideways in pure guilt
    c.poly([(S(272), S(352)), (S(128), S(356)), (S(210), S(458))], FUR)
    c.poly([(S(496), S(352)), (S(640), S(356)), (S(558), S(458))], FUR)
    c.poly([(S(256), S(368)), (S(164), S(372)), (S(216), S(432))], PINK)
    c.poly([(S(512), S(368)), (S(604), S(372)), (S(552), S(432))], PINK)

    # enormous head
    c.ellipse(S(384), S(452), S(196), S(178), FUR)
    # forehead tabby stripes
    for sx in (330, 384, 438):
        c.capsule(S(sx), S(292), S(sx), S(344), S(12), FUR_DARK)
    # cheek fluff
    c.poly([(S(204), S(500)), (S(150), S(540)), (S(216), S(566))], FUR)
    c.poly([(S(564), S(500)), (S(618), S(540)), (S(552), S(566))], FUR)
    # muzzle
    c.ellipse(S(384), S(546), S(104), S(72), CREAM)

    # huge eyes, pupils slid hard sideways toward the mug: "who, me?"
    for ex in (300, 468):
        c.ellipse(S(ex), S(446), S(56), S(64), (255, 255, 255))
        c.ellipse(S(ex + 30), S(452), S(27), S(34), INK)
        c.ellipse(S(ex + 40), S(436), S(9), S(11), (255, 255, 255))
    # worried brows angled up in the middle
    c.capsule(S(252), S(372), S(336), S(348), S(11), FUR_DARK)
    c.capsule(S(516), S(372), S(432), S(348), S(11), FUR_DARK)

    # nose and the tiny "o" mouth of a cat with no story ready
    c.poly([(S(362), S(522)), (S(406), S(522)), (S(384), S(544))], PINK)
    c.ellipse(S(384), S(578), S(17), S(21), INK)
    c.ellipse(S(384), S(586), S(10), S(11), (190, 90, 90))
    # whiskers drooping
    for side in (-1, 1):
        for i, dy in enumerate((-6, 14, 34)):
            x0 = 384 + side * 92
            c.capsule(S(x0), S(536 + dy), S(x0 + side * 128),
                      S(548 + dy + i * 12), S(4), (255, 252, 246))

    # sweat drops flying off: the interrogation is working
    for dx, dy, r in ((168, 392, 15), (128, 452, 12), (606, 386, 14),
                      (648, 446, 11)):
        c.poly([(S(dx), S(dy - r * 1.7)), (S(dx - r), S(dy + r * 0.6)),
                (S(dx + r), S(dy + r * 0.6))], (120, 190, 235))
        c.ellipse(S(dx), S(dy + r * 0.45), S(r * 0.92), S(r * 0.8),
                  (120, 190, 235))

    # incriminating paw prints in spilled coffee, leading from the puddle
    # straight back to the suspect's feet
    for px, py in ((616, 946), (532, 968), (452, 950)):
        c.ellipse(S(px), S(py), S(18), S(13), COFFEE)
        for ox, oy in ((-17, -15), (0, -20), (17, -15)):
            c.ellipse(S(px + ox), S(py + oy), S(7), S(9), COFFEE)

    return c


# ---------------------------------------------------------------- output

def downsample(c):
    """Box-average the supersampled canvas down to W x H RGB bytes."""
    out = bytearray(W * H * 3)
    src, sw = c.px, c.w
    for y in range(H):
        r0 = (2 * y) * sw * 3
        r1 = (2 * y + 1) * sw * 3
        orow = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            o = orow + 3 * x
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1]
                          + src[i1 + 4]) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2]
                          + src[i1 + 5]) >> 2
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)                       # filter: none
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)   # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    data = png_bytes(downsample(paint()))
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as fh:
            fh.write(data)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
        with open(path, "wb") as fh:
            fh.write(data)
    print("wrote", path, len(data), "bytes")


if __name__ == "__main__":
    main()
