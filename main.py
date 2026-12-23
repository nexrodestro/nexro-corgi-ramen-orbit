#!/usr/bin/env python3
"""The Noodles Escaped First — corgi astronaut vs runaway ramen, pure stdlib."""
import math, os, struct, sys, zlib

S = 2            # supersampling factor
W = H = 1024     # output size (scene coordinates)
IW, IH = W * S, H * S


class Canvas:
    def __init__(self):
        self.buf = bytearray(IW * IH * 3)

    def span(self, y, x0, x1, c):
        if y < 0 or y >= IH:
            return
        x0 = max(0, int(x0)); x1 = min(IW - 1, int(x1))
        if x1 < x0:
            return
        o = (y * IW + x0) * 3
        self.buf[o:o + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def ellipse(self, cx, cy, rx, ry, c):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def poly(self, pts, c):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x0, y0 = p[i]; x1, y1 = p[(i + 1) % len(p)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], c)

    def stamp(self, cx, cy, r, c):
        self.circle(cx, cy, r, c)

    def line(self, x0, y0, x1, y1, r, c):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / max(1.0, r * 0.5)))
        for i in range(n + 1):
            t = i / n
            self.stamp(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c)

    def curve(self, p0, p1, p2, p3, r, c):
        n = 140
        for i in range(n + 1):
            t = i / n; u = 1 - t
            x = u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0]
            y = u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]
            self.stamp(x, y, r, c)

    def arc(self, cx, cy, rx, ry, a0, a1, r, c, rot=0.0):
        n = 220
        cr, sr = math.cos(rot), math.sin(rot)
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            self.stamp(cx + ex * cr - ey * sr, cy + ex * sr + ey * cr, r, c)

    def downsample(self):
        out = bytearray(W * H * 3)
        b = self.buf
        for y in range(H):
            r0 = (2 * y) * IW * 3
            r1 = (2 * y + 1) * IW * 3
            o = y * W * 3
            for x in range(W):
                i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
                out[j]     = (b[i0] + b[i0+3] + b[i1] + b[i1+3]) >> 2
                out[j + 1] = (b[i0+1] + b[i0+4] + b[i1+1] + b[i1+4]) >> 2
                out[j + 2] = (b[i0+2] + b[i0+5] + b[i1+2] + b[i1+5]) >> 2
        return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + rgb[y*W*3:(y+1)*W*3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


# palette
TEAL_T, TEAL_B = (8, 74, 92), (4, 42, 66)
ORANGE, ORANGE_D = (238, 140, 52), (198, 102, 30)
CREAM, WHITE = (255, 244, 224), (252, 252, 250)
INK = (38, 28, 30)
NOODLE, NOODLE_D = (255, 214, 110), (232, 168, 62)
RED, RED_D = (214, 48, 49), (160, 30, 38)
EARTH, LAND = (44, 128, 214), (62, 186, 110)
GLASS = (178, 230, 240)


def scene(cv):
    # background: teal gradient + stars
    for y in range(IH):
        t = y / IH
        c = tuple(int(TEAL_T[i] + (TEAL_B[i] - TEAL_T[i]) * t) for i in range(3))
        cv.span(y, 0, IW - 1, c)
    seed = 1234567
    for _ in range(130):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = seed % H
        cv.circle(x, y, 2.2 if seed % 5 else 3.6, (210, 240, 245))

    # ---- window with Earth, top right ----
    cv.circle(768, 292, 252, (16, 52, 72))
    cv.circle(768, 292, 236, (120, 170, 190))
    cv.circle(768, 292, 218, EARTH)
    for (x, y, rx, ry) in [(690, 220, 95, 62), (830, 330, 80, 95),
                           (720, 400, 70, 42), (860, 180, 55, 40)]:
        cv.ellipse(x, y, rx, ry, LAND)
    for (x, y, rx, ry) in [(740, 260, 110, 26), (820, 420, 90, 22),
                           (660, 340, 70, 20)]:
        cv.ellipse(x, y, rx, ry, WHITE)
    cv.arc(768, 292, 236, 236, math.pi * 0.9, math.pi * 1.45, 7, WHITE)
    for a in range(8):  # window bolts
        t = a * math.pi / 4 + 0.4
        cv.circle(768 + 244 * math.cos(t), 292 + 244 * math.sin(t), 9, (200, 220, 228))

    # ---- suit body ----
    cv.ellipse(420, 940, 300, 240, (226, 232, 238))
    cv.ellipse(420, 920, 300, 240, WHITE)
    cv.ellipse(420, 880, 150, 105, (210, 224, 234))          # chest panel
    cv.circle(362, 852, 26, RED)
    cv.circle(428, 852, 26, (46, 160, 90))
    cv.circle(494, 852, 26, (245, 180, 40))
    cv.poly([(330, 905), (510, 905), (510, 935), (330, 935)], (90, 120, 145))

    # ---- helmet glass backdrop ----
    cv.circle(420, 452, 318, GLASS)
    cv.circle(420, 452, 318, (150, 214, 230))

    # ---- ears (inside helmet) ----
    cv.poly([(226, 348), (188, 150), (384, 206)], ORANGE_D)
    cv.poly([(614, 348), (652, 150), (456, 206)], ORANGE_D)
    cv.circle(196, 158, 30, ORANGE_D)
    cv.circle(644, 158, 30, ORANGE_D)
    cv.poly([(252, 308), (226, 196), (344, 232)], (248, 178, 168))
    cv.poly([(588, 308), (614, 196), (496, 232)], (248, 178, 168))

    # ---- big corgi face ----
    cv.ellipse(420, 470, 252, 238, ORANGE)
    cv.ellipse(420, 470, 252, 238, ORANGE)
    cv.ellipse(420, 612, 168, 128, CREAM)                     # muzzle/cheeks
    cv.poly([(420, 300), (356, 520), (484, 520)], CREAM)      # blaze
    cv.ellipse(268, 560, 62, 44, (250, 170, 140))             # blush
    cv.ellipse(572, 560, 62, 44, (250, 170, 140))

    # cross eyes, pupils pulled inward/up toward the noodle tip
    for ex, px in [(322, 362), (518, 478)]:
        cv.ellipse(ex, 452, 52, 62, WHITE)
        cv.circle(px, 424, 28, INK)
        cv.circle(px + 9, 420, 9, WHITE)
    # raised brows
    cv.arc(322, 386, 56, 30, math.pi * 1.08, math.pi * 1.85, 9, ORANGE_D)
    cv.arc(518, 386, 56, 30, math.pi * 1.15, math.pi * 1.92, 9, ORANGE_D)

    # nose + slurping mouth
    cv.ellipse(420, 566, 46, 34, INK)
    cv.ellipse(404, 554, 15, 10, (120, 110, 115))
    cv.ellipse(420, 656, 44, 38, (120, 40, 48))               # open mouth
    cv.ellipse(420, 676, 30, 18, (240, 120, 140))             # tongue

    # ---- helmet rim + shine ----
    cv.arc(420, 452, 318, 318, 0, math.tau, 15, (235, 248, 252))
    cv.arc(420, 452, 318, 318, math.pi * 1.02, math.pi * 1.42, 15, WHITE)
    cv.arc(420, 452, 282, 282, math.pi * 1.05, math.pi * 1.30, 10, WHITE)

    # ---- runaway noodle: orbit ring around the helmet ----
    cv.arc(420, 452, 372, 138, 0, math.tau, 17, NOODLE_D, rot=-0.30)
    cv.arc(420, 452, 372, 138, 0, math.tau, 12, NOODLE, rot=-0.30)
    # strand diving from the ring into the mouth
    cv.curve((668, 356), (620, 520), (500, 560), (428, 640), 13, NOODLE_D)
    cv.curve((668, 356), (620, 520), (500, 560), (428, 640), 9, NOODLE)

    # ---- noodle cup, bottom right ----
    cv.poly([(566, 772), (886, 772), (844, 1004), (608, 1004)], RED)
    cv.poly([(566, 772), (886, 772), (874, 840), (578, 840)], RED_D)
    cv.ellipse(726, 772, 162, 40, CREAM)
    cv.ellipse(726, 764, 140, 32, NOODLE)
    for (x, y) in [(648, 760), (726, 750), (804, 760)]:
        cv.arc(x, y, 40, 17, math.pi, math.tau, 8, NOODLE_D)
    cv.circle(726, 922, 60, WHITE)                            # cup logo
    cv.circle(726, 922, 40, RED)
    cv.circle(726, 922, 19, WHITE)
    # strand escaping the cup up to the ring
    cv.curve((700, 780), (760, 640), (760, 500), (700, 392), 12, NOODLE_D)
    cv.curve((700, 780), (760, 640), (760, 500), (700, 392), 8, NOODLE)

    # ---- chopsticks chasing a floating narutomaki ----
    cv.line(640, 880, 852, 648, 11, (120, 72, 36))
    cv.line(676, 902, 884, 682, 11, (146, 90, 44))
    cv.ellipse(618, 892, 58, 46, ORANGE)                      # paw
    cv.ellipse(618, 892, 58, 46, ORANGE)
    for dx in (-30, 0, 30):
        cv.line(618 + dx, 856, 618 + dx, 884, 5, ORANGE_D)
    cv.circle(902, 622, 56, WHITE)                            # narutomaki
    cv.circle(902, 622, 56, WHITE)
    cv.arc(902, 622, 38, 38, 0.4, 5.6, 10, (246, 130, 170))
    cv.arc(902, 622, 20, 20, 2.2, 7.4, 9, (246, 130, 170))
    cv.circle(902, 622, 8, (246, 130, 170))
    # motion ticks
    for (x, y) in [(826, 540), (856, 512), (800, 578)]:
        cv.line(x, y, x + 34, y - 20, 6, (190, 235, 242))


def main():
    out = (sys.argv[1] if len(sys.argv) > 1
           else os.environ.get("ENTRY_OUT", "/output/entry.png"))
    cv = Canvas()
    scene(cv)
    write_png(out, cv.downsample())
    print(out)


if __name__ == "__main__":
    main()
