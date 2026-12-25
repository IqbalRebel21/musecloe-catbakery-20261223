#!/usr/bin/env python3
"""Secretly Open - a cat secretly running a Christmas bakery.

Midnight, snow falling outside the wreath-hung window, the CLOSED sign
up, and nobody supposed to be inside. Yet the brick oven is roaring
with all three dials in the red, and the boss is a big orange tabby in
a tilted chef hat, striped scarf and apron, bakery keys dangling from
his pocket. He has just been caught: huge green eyes stare at the
viewer, one paw pressed to his lips in a guilty "shh", the other in an
oven mitt holding a tray of gingerbread men fresh from the fire.
Around him, the evidence: fish-shaped gingerbread (the house special),
dough and a rolling pin on the flour-dusted counter, floury paw
prints, mince pies, a gingerbread house, string lights, gift boxes -
and a plaque on the counter front that gives the game away:
SECRETLY OPEN.

Pure Python standard library only: a small scanline rasterizer
(polygons, ellipses, thick curves, alpha blending) renders at 2x
supersampling, box-downscales, and writes a 1024x1024 PNG (<= 1 MiB)
with zlib/struct to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
No Pillow, no network, no assets, no external fonts.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
SIZE = 1024            # output edge, in pixels
W = H = SIZE * SS      # internal buffer edge

INK = (58, 36, 30)
CREAM = (255, 243, 219)
FUR = (240, 150, 62)
FUR_D = (206, 112, 40)
FUR_L = (252, 188, 110)
RED = (196, 54, 50)
RED_D = (150, 38, 38)
GREEN = (46, 124, 76)
GREEN_D = (30, 92, 56)
PINK = (246, 164, 164)
GINGER = (168, 102, 52)
GINGER_D = (132, 76, 36)
WOOD = (150, 94, 54)
WOOD_D = (108, 64, 38)
BRICK = (164, 84, 64)
BRICK_D = (128, 62, 48)
GOLD = (238, 190, 84)


class Canvas:
    """RGB rasterizer; all drawing coordinates are in 1024-space."""

    def __init__(self):
        self.buf = bytearray(W * H * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, color, alpha=255):
        """Fill one internal-resolution row segment [x0, x1)."""
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W, int(x1))
        if x1 <= x0:
            return
        i = (y * W + x0) * 3
        if alpha >= 255:
            self.buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)
        else:
            inv = 255 - alpha
            r, g, b = color
            buf = self.buf
            for _ in range(x0, x1):
                buf[i] = (r * alpha + buf[i] * inv) // 255
                buf[i + 1] = (g * alpha + buf[i + 1] * inv) // 255
                buf[i + 2] = (b * alpha + buf[i + 2] * inv) // 255
                i += 3

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS, color, alpha)

    def vgrad(self, y0, y1, top, bottom):
        """Vertical gradient band across the full width."""
        span_y = max(1.0, y1 - y0)
        for yy in range(int(y0 * SS), int(y1 * SS)):
            t = (yy / SS - y0) / span_y
            col = tuple(int(top[k] + (bottom[k] - top[k]) * t)
                        for k in range(3))
            self.span(yy, 0, W, col)

    # -- shapes --------------------------------------------------------
    def poly(self, pts, color, alpha=255):
        """Scanline polygon fill (even-odd), pts in 1024-space."""
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y_lo = max(0, int(min(ys)))
        y_hi = min(H - 1, int(max(ys)))
        n = len(p)
        for y in range(y_lo, y_hi + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = p[i]
                x2, y2 = p[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, rot=0.0):
        if rot:
            pts = []
            ca, sa = math.cos(rot), math.sin(rot)
            for i in range(56):
                a = 2 * math.pi * i / 56
                ex, ey = rx * math.cos(a), ry * math.sin(a)
                pts.append((cx + ex * ca - ey * sa,
                            cy + ex * sa + ey * ca))
            self.poly(pts, color, alpha)
            return
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, color, alpha)

    def ell_o(self, cx, cy, rx, ry, color, w=6, ink=INK, rot=0.0):
        """Ellipse with an ink outline."""
        self.ellipse(cx, cy, rx + w, ry + w, ink, rot=rot)
        self.ellipse(cx, cy, rx, ry, color, rot=rot)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def line(self, p, q, w, color, alpha=255):
        """Thick segment with round caps."""
        dx, dy = q[0] - p[0], q[1] - p[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * w / 2, dx / length * w / 2
        self.poly([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
                    (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)],
                   color, alpha)
        self.circle(p[0], p[1], w / 2, color, alpha)
        self.circle(q[0], q[1], w / 2, color, alpha)

    def curve(self, pts, w, color, alpha=255, closed=False):
        """Thick polyline through pts (already sampled if curved)."""
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a, b, w, color, alpha)

    def bezier(self, p0, p1, p2, w, color, alpha=255, steps=28):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
        self.curve(pts, w, color, alpha)
        return pts

    def arc(self, cx, cy, rx, ry, a0, a1, w, color, alpha=255, steps=36):
        pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
                cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.curve(pts, w, color, alpha)
        return pts

    def stroke_poly(self, pts, w, color, alpha=255):
        self.curve(pts, w, color, alpha, closed=True)

    def rrect(self, x, y, w, h, r, color, alpha=255):
        pts = []
        for cx, cy, a0 in ((x + w - r, y + r, -math.pi / 2),
                           (x + w - r, y + h - r, 0),
                           (x + r, y + h - r, math.pi / 2),
                           (x + r, y + r, math.pi)):
            for i in range(9):
                a = a0 + (math.pi / 2) * i / 8
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.poly(pts, color, alpha)
        return pts

    def rrect_o(self, x, y, w, h, r, color, lw=6, ink=INK):
        self.rrect(x - lw, y - lw, w + 2 * lw, h + 2 * lw, r + lw, ink)
        return self.rrect(x, y, w, h, r, color)

    def star(self, cx, cy, r, color, alpha=255, rot=-math.pi / 2):
        pts = []
        for i in range(10):
            rad = r if i % 2 == 0 else r * 0.45
            a = rot + i * math.pi / 5
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.poly(pts, color, alpha)
        return pts

    # -- lettering: tiny hand-built stroke font -------------------------
    GLYPHS = {
        "C": [[(4, 1.2), (2.6, 0.1), (1.1, 0.6), (0.1, 2), (0.1, 4),
               (1.1, 5.4), (2.6, 5.9), (4, 4.8)]],
        "D": [[(0, 0), (0, 6)], [(0, 0), (2.4, 0), (3.9, 1.8),
                                  (3.9, 4.2), (2.4, 6), (0, 6)]],
        "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
        "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
        "L": [[(0, 0), (0, 6), (4, 6)]],
        "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
        "O": [[(1.2, 0.2), (2.8, 0.2), (3.9, 1.6), (3.9, 4.4),
               (2.8, 5.8), (1.2, 5.8), (0.1, 4.4), (0.1, 1.6),
               (1.2, 0.2)]],
        "P": [[(0, 6), (0, 0), (2.9, 0), (4, 1.5), (2.9, 3), (0, 3)]],
        "R": [[(0, 6), (0, 0), (2.9, 0), (4, 1.5), (2.9, 3), (0, 3)],
              [(2.1, 3), (4, 6)]],
        "S": [[(4, 1.1), (2.6, 0.1), (1.1, 0.5), (0.1, 1.9), (0.9, 3),
               (3.1, 3.5), (3.9, 4.6), (2.9, 5.8), (1.1, 5.9),
               (0, 4.9)]],
        "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
        "Y": [[(0, 0), (2, 2.8), (4, 0)], [(2, 2.8), (2, 6)]],
        " ": [],
    }

    def text(self, s, cx, y, unit, color, alpha=255):
        """Centred stroke-font text; unit = px per glyph grid step."""
        advance = 5.4 * unit
        x = cx - (len(s) * advance - 1.4 * unit) / 2
        for ch in s.upper():
            for stroke in self.GLYPHS.get(ch, []):
                pts = [(x + gx * unit, y + gy * unit) for gx, gy in stroke]
                self.curve(pts, max(2.2, unit * 0.92), color, alpha)
            x += advance

    # -- output ----------------------------------------------------------
    def save_png(self, path):
        """Box-downscale SSx and write a 1024x1024 RGB PNG."""
        raw = bytearray()
        buf = self.buf
        for oy in range(SIZE):
            raw.append(0)  # filter: none
            rows = [(oy * SS + k) * W * 3 for k in range(SS)]
            for ox in range(SIZE):
                r = g = b = 0
                base = ox * SS * 3
                for row in rows:
                    i = row + base
                    for k in range(SS):
                        j = i + k * 3
                        r += buf[j]
                        g += buf[j + 1]
                        b += buf[j + 2]
                n = SS * SS
                raw += bytes((r // n, g // n, b // n))
        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE,
                                            8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)
        os.chmod(path, 0o644)


# ---------------------------------------------------------------- helpers
def paw_print(c, cx, cy, s, color, alpha=255):
    c.ellipse(cx, cy + 0.35 * s, 0.62 * s, 0.48 * s, color, alpha=alpha)
    for dx, dy in ((-0.72, -0.28), (-0.25, -0.62), (0.25, -0.62),
                   (0.72, -0.28)):
        c.ellipse(cx + dx * s, cy + dy * s, 0.24 * s, 0.32 * s, color,
                  alpha=alpha)


def gingerbread_man(c, cx, cy, s, tilt=0.0):
    """Standing gingerbread figure, centre (cx, cy), half-height s."""
    ca, sa = math.cos(tilt), math.sin(tilt)

    def pt(dx, dy):
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)

    for wdt, col in ((0.52 * s, INK), (0.42 * s, GINGER)):
        c.line(pt(-0.62 * s, -0.28 * s), pt(0.62 * s, -0.28 * s), wdt, col)
        c.line(pt(0, -0.3 * s), pt(0, 0.42 * s), wdt * 1.5, col)
        c.line(pt(0, 0.38 * s), pt(-0.42 * s, 0.95 * s), wdt, col)
        c.line(pt(0, 0.38 * s), pt(0.42 * s, 0.95 * s), wdt, col)
    hx, hy = pt(0, -0.72 * s)
    c.ell_o(hx, hy, 0.4 * s, 0.4 * s, GINGER, w=5)
    for dx in (-0.15, 0.15):
        ex, ey = pt(dx * s, -0.78 * s)
        c.circle(ex, ey, 0.055 * s, CREAM)
    c.arc(hx, hy + 0.02 * s, 0.18 * s, 0.15 * s, 0.25, math.pi - 0.25,
          4.5, CREAM)
    for dy in (-0.18, 0.08, 0.34):
        bx, by = pt(0, dy * s)
        c.circle(bx, by, 0.07 * s, RED if dy < 0 else GREEN)
    for dx, dy in ((-0.62, -0.28), (0.62, -0.28), (-0.42, 0.95),
                   (0.42, 0.95)):
        ix, iy = pt(dx * s, dy * s)
        c.circle(ix, iy, 0.09 * s, CREAM)


def fish_gingerbread(c, cx, cy, s, flip=1):
    body = [(cx + flip * dx * s, cy + dy * s) for dx, dy in
            ((-1.0, 0), (-0.45, -0.52), (0.35, -0.55), (0.85, -0.18),
             (0.85, 0.18), (0.35, 0.55), (-0.45, 0.52))]
    tail = [(cx + flip * dx * s, cy + dy * s) for dx, dy in
            ((0.8, 0), (1.45, -0.62), (1.45, 0.62))]
    c.poly(tail, GINGER)
    c.stroke_poly(tail, 5, INK)
    c.poly(body, GINGER)
    c.stroke_poly(body, 5, INK)
    c.circle(cx - flip * 0.62 * s, cy - 0.14 * s, 0.1 * s, CREAM)
    c.arc(cx - flip * 0.3 * s, cy, 0.28 * s, 0.42 * s,
          -1.2 if flip > 0 else math.pi - 1.2,
          1.2 if flip > 0 else math.pi + 1.2, 4.5, CREAM)
    for dx in (0.05, 0.4):
        c.line((cx + flip * dx * s, cy - 0.42 * s),
               (cx + flip * dx * s, cy + 0.42 * s), 4.5, CREAM)


def mince_pie(c, cx, cy, s):
    c.ell_o(cx, cy, s, s * 0.62, (216, 158, 92), w=5)
    c.ellipse(cx, cy - 0.08 * s, s * 0.78, s * 0.44, (176, 108, 56))
    c.star(cx, cy - 0.1 * s, s * 0.42, (240, 196, 128))


def gift(c, x, y, w, h, box, ribbon):
    c.rrect_o(x, y, w, h, 8, box, lw=6)
    c.rrect_o(x - 8, y - 20, w + 16, 26, 8, box, lw=6)
    c.rect(x + w / 2 - 9, y - 20, 18, h + 20, ribbon)
    c.ellipse(x + w / 2 - 20, y - 34, 22, 13, ribbon, rot=-0.5)
    c.ellipse(x + w / 2 + 20, y - 34, 22, 13, ribbon, rot=0.5)
    c.circle(x + w / 2, y - 30, 10, ribbon)


def holly(c, cx, cy, s):
    for rot in (-0.7, 0.7):
        c.ellipse(cx + math.sin(rot) * s, cy - math.cos(rot) * s * 0.4,
                  s * 0.95, s * 0.42, GREEN, rot=rot)
    for dx, dy in ((-0.3, 0.25), (0.3, 0.25), (0, 0.55)):
        c.ell_o(cx + dx * s, cy + dy * s, s * 0.34, s * 0.34, RED, w=3)


# ---------------------------------------------------------------- scene
def draw():
    c = Canvas()

    # midnight bakery wall, warm glow pooled behind the cat
    c.vgrad(0, 1024, (30, 62, 76), (18, 40, 56))
    for x in range(80, 1024, 160):
        c.rect(x, 0, 3, 840, (24, 52, 66))
    c.ellipse(512, 500, 430, 400, (255, 186, 96), alpha=34)
    c.ellipse(512, 500, 320, 300, (255, 198, 110), alpha=30)

    # garland + string lights across the top
    pts = []
    for i in range(65):
        x = i * 1024 / 64
        pts.append((x, 8 + 52 * math.sin(math.pi * (x % 256) / 256)))
    c.curve(pts, 13, GREEN_D)
    c.curve(pts, 8, GREEN)
    for i, x in enumerate(range(64, 1024, 128)):
        y = 8 + 52 * math.sin(math.pi * (x % 256) / 256)
        bulb = [(255, 205, 92), (246, 120, 110), (130, 220, 190),
                (150, 190, 255)][i % 4]
        c.line((x, y + 4), (x, y + 18), 4, INK)
        c.circle(x, y + 32, 19, bulb, alpha=80)
        c.ell_o(x, y + 32, 10, 13, bulb, w=3)
    for x in (192, 448, 704, 960):
        y = 8 + 52 * math.sin(math.pi * (x % 256) / 256)
        holly(c, x, y + 16, 20)

    # ---- window with snow, moon, wreath and the CLOSED sign (left)
    c.rrect_o(36, 118, 272, 372, 18, WOOD_D, lw=8)
    c.rrect(54, 136, 236, 336, 12, (26, 52, 96))
    c.circle(238, 196, 34, (250, 240, 200))          # moon
    c.circle(222, 186, 30, (26, 52, 96))
    snow = [(84, 176), (140, 210), (196, 162), (110, 268), (250, 262),
            (76, 330), (168, 316), (262, 340), (128, 386), (220, 402),
            (92, 428), (272, 420), (180, 448), (66, 220), (286, 196)]
    for sx, sy in snow:
        c.circle(sx, sy, 5, (240, 248, 255))
        c.circle(sx + 22, sy + 30, 3.5, (220, 235, 250))
    c.ellipse(138, 462, 84, 26, (232, 242, 250))     # snowdrift in pane
    c.ellipse(238, 466, 52, 22, (244, 250, 255))
    c.rect(164, 136, 14, 336, WOOD_D)                 # muntins
    c.rect(54, 292, 236, 14, WOOD_D)
    c.stroke_poly([(36, 118), (308, 118), (308, 490), (36, 490)], 8, INK)
    # wreath on the top-left corner of the window
    c.arc(92, 168, 52, 52, 0, 2 * math.pi, 34, GREEN_D, steps=48)
    c.arc(92, 168, 52, 52, 0, 2 * math.pi, 24, GREEN, steps=48)
    for i in range(10):
        a = i * 2 * math.pi / 10 + 0.3
        c.circle(92 + 52 * math.cos(a), 168 + 52 * math.sin(a), 7, RED)
    c.poly([(92, 224), (66, 248), (92, 240), (118, 248)], RED)
    c.stroke_poly([(92, 224), (66, 248), (92, 240), (118, 248)], 4, INK)
    # CLOSED sign hanging in the window
    c.line((120, 306), (104, 356), 4, INK)
    c.line((224, 306), (240, 356), 4, INK)
    c.rrect_o(82, 356, 180, 76, 12, CREAM, lw=7)
    c.text("CLOSED", 172, 378, 5.3, RED)

    # ---- brick oven, roaring, dials in the red (right)
    c.rrect_o(724, 316, 272, 448, 20, BRICK, lw=8)
    for row, yy in enumerate(range(352, 748, 44)):
        c.line((732, yy), (988, yy), 4, BRICK_D)
        for xx in range(772 + (row % 2) * 42, 980, 84):
            c.line((xx, yy - 40), (xx, yy), 4, BRICK_D)
    c.rrect_o(706, 292, 308, 34, 10, WOOD_D, lw=7)  # mantel
    # arched fire mouth
    mouth = [(776, 724), (776, 560)]
    for i in range(17):
        a = math.pi - math.pi * i / 16
        mouth.append((860 + 84 * math.cos(a), 560 - 84 * math.sin(a)))
    mouth.append((944, 724))
    c.poly(mouth, (46, 26, 22))
    c.stroke_poly(mouth, 9, INK)
    c.ellipse(860, 640, 76, 92, (255, 140, 50), alpha=70)
    for fx, fh, col in ((812, 120, (240, 110, 36)), (860, 158, (248, 140, 40)),
                        (906, 112, (240, 110, 36)), (838, 96, (252, 190, 70)),
                        (884, 88, (252, 190, 70)), (860, 64, (255, 232, 150))):
        flame = [(fx - 30, 716), (fx - 14, 716 - fh * 0.55), (fx, 716 - fh),
                 (fx + 16, 716 - fh * 0.5), (fx + 30, 716)]
        c.poly(flame, col)
    c.line((792, 714), (884, 692), 26, (96, 58, 34))   # logs
    c.line((928, 714), (840, 694), 26, (76, 44, 26))
    for ex, ey in ((820, 520), (884, 496), (852, 466)):
        c.circle(ex, ey, 5, (255, 190, 90), alpha=200)  # sparks
    # three dials, needles pinned in the red
    for dx in (786, 860, 934):
        c.ell_o(dx, 392, 30, 30, CREAM, w=6)
        c.arc(dx, 392, 21, 21, -1.5, -0.35, 8, RED)
        c.line((dx, 392), (dx + 15, 392 - 15), 6, INK)
        c.circle(dx, 392, 5, INK)
    # gingerbread house on the mantel
    c.rrect_o(792, 206, 136, 88, 6, GINGER, lw=6)
    roof = [(776, 210), (860, 140), (944, 210)]
    c.poly(roof, GINGER_D)
    c.stroke_poly(roof, 6, INK)
    c.curve([(784, 204), (860, 146), (936, 204)], 9, CREAM)
    c.rrect_o(838, 240, 44, 54, 16, GINGER_D, lw=5)
    c.circle(872, 268, 5, GOLD)
    for wx in (808, 898):
        c.rrect_o(wx, 228, 30, 30, 5, (255, 214, 110), lw=5)
        c.line((wx + 15, 228), (wx + 15, 258), 4, GINGER_D)
    c.rrect_o(898, 158, 26, 44, 4, BRICK, lw=5)      # chimney
    c.bezier((912, 150), (892, 122), (918, 98), 10,
             (235, 242, 248), alpha=170)             # smoke curl
    for gx in (800, 836, 884, 920):
        c.circle(gx, 292, 8, RED if gx % 3 else GREEN)

    # fish gingerbread pinned over the oven, the house special
    fish_gingerbread(c, 852, 343, 33, flip=1)

    # ---- the cat: tail first, striped, tip up by the window
    tail_pts = []
    for i in range(33):
        t = i / 32
        tail_pts.append((330 - 150 * math.sin(t * 2.2),
                         820 - 300 * t + 40 * math.sin(t * 5)))
    c.curve(tail_pts, 66, INK)
    c.curve(tail_pts, 52, FUR)
    for i in range(4, 32, 6):
        x, y = tail_pts[i]
        c.line((x - 24, y + 8), (x + 24, y - 8), 13, FUR_D)
    tx, ty = tail_pts[-1]
    c.circle(tx, ty, 27, CREAM)

    # body: shirt, cream apron, striped scarf
    body = [(322, 590), (690, 590), (736, 866), (276, 866)]
    c.poly(body, GREEN)
    c.stroke_poly(body, 8, INK)
    apron = [(372, 628), (640, 628), (676, 868), (336, 868)]
    c.poly(apron, CREAM)
    c.stroke_poly(apron, 7, INK)
    c.line((372, 628), (404, 566), 22, (232, 216, 188))
    c.line((640, 628), (608, 566), 22, (232, 216, 188))
    c.line((352, 724), (660, 724), 6, (222, 202, 170))
    c.rrect_o(392, 748, 104, 88, 12, (250, 236, 208), lw=5)   # pocket
    paw_print(c, 444, 790, 26, (226, 204, 172))
    # bakery keys dangling from the pocket
    c.arc(516, 756, 22, 22, 0, 2 * math.pi, 8, GOLD, steps=32)
    c.circle(500, 786, 13, GOLD)
    c.line((500, 796), (492, 852), 11, GOLD)
    c.line((492, 852), (514, 852), 10, GOLD)
    c.line((495, 832), (515, 832), 10, GOLD)
    c.circle(536, 784, 12, (214, 164, 64))
    c.line((536, 794), (548, 846), 11, (214, 164, 64))
    c.line((548, 846), (528, 858), 10, (214, 164, 64))
    # flour smudges on the apron: evidence
    paw_print(c, 596, 680, 20, (255, 255, 255), alpha=200)
    c.ellipse(420, 668, 34, 16, (255, 255, 255), alpha=150, rot=0.4)

    # ears, then the big head
    for ear, inner in (
            ([(322, 330), (306, 168), (452, 252)],
             [(340, 300), (334, 210), (420, 258)]),
            ([(690, 330), (706, 168), (560, 252)],
             [(672, 300), (678, 210), (592, 258)])):
        c.poly(ear, FUR)
        c.stroke_poly(ear, 8, INK)
        c.poly(inner, PINK)
        c.stroke_poly(inner, 4, FUR_D)
    c.ell_o(506, 428, 218, 196, FUR, w=8)
    # cream muzzle and cheeks
    c.ellipse(506, 508, 148, 104, CREAM)
    c.ellipse(396, 478, 70, 80, CREAM)
    c.ellipse(616, 478, 70, 80, CREAM)
    # tabby stripes: forehead and cheeks
    for sx, tilt in ((452, -0.18), (506, 0), (560, 0.18)):
        c.line((sx, 252), (sx + tilt * 60, 306), 15, FUR_D)
    for sx, sy, tilt in ((316, 420, 0.5), (322, 472, 0.25),
                         (696, 420, -0.5), (690, 472, -0.25)):
        c.line((sx, sy), (sx + tilt * 56, sy + 12), 13, FUR_D)

    # chef hat, tilted, holly tucked in the band
    hat = [(356, 268), (344, 196), (392, 140), (470, 112), (560, 118),
           (636, 152), (664, 212), (656, 268)]
    c.poly(hat, (255, 250, 240))
    c.stroke_poly(hat, 8, INK)
    c.bezier((404, 150), (392, 204), (402, 252), 6, (226, 214, 196))
    c.bezier((612, 156), (626, 206), (618, 252), 6, (226, 214, 196))
    band = [(348, 262), (664, 262), (660, 322), (352, 322)]
    c.poly(band, (255, 250, 240))
    c.stroke_poly(band, 8, INK)
    c.line((356, 292), (656, 292), 5, (226, 214, 196))
    holly(c, 636, 268, 26)
    # flour dusting on the hat
    c.ellipse(452, 150, 40, 16, (255, 255, 255), alpha=190, rot=-0.3)

    # face: huge green eyes staring at the viewer, guilty brows
    for ex in (420, 592):
        c.ell_o(ex, 428, 47, 58, (255, 255, 255), w=7)
        c.ellipse(ex, 434, 34, 46, (62, 160, 92))
        c.ellipse(ex, 438, 19, 32, (24, 40, 30))
        c.circle(ex - 13, 408, 11, (255, 255, 255))
        c.circle(ex + 14, 458, 6, (255, 255, 255), alpha=220)
    c.arc(420, 368, 52, 30, math.pi * 1.12, math.pi * 1.88, 13, INK)
    c.arc(592, 368, 52, 30, math.pi * 1.12, math.pi * 1.88, 13, INK)
    # pink nose, tiny guilty mouth, whiskers, blush
    nose = [(482, 506), (530, 506), (506, 534)]
    c.poly(nose, (232, 110, 120))
    c.stroke_poly(nose, 6, INK)
    c.line((506, 534), (506, 548), 6, INK)
    c.arc(488, 548, 18, 13, 0.15, math.pi - 0.4, 6, INK)
    c.arc(524, 548, 18, 13, 0.4, math.pi - 0.15, 6, INK)
    for wy, tilt in ((500, -16), (528, 2), (556, 20)):
        c.line((392, wy), (282, wy + tilt), 5, (255, 250, 240), alpha=215)
        c.line((620, wy), (730, wy + tilt), 5, (255, 250, 240), alpha=215)
    c.ellipse(352, 522, 38, 22, PINK, alpha=150, rot=-0.2)
    c.ellipse(660, 522, 38, 22, PINK, alpha=150, rot=0.2)

    # striped scarf over the apron straps
    c.arc(506, 596, 128, 58, 0.15, math.pi - 0.15, 52, INK)
    c.arc(506, 596, 128, 58, 0.15, math.pi - 0.15, 40, RED)
    for i in range(7):
        a = 0.35 + i * (math.pi - 0.7) / 6
        x = 506 + 128 * math.cos(a)
        y = 596 + 58 * math.sin(a)
        if i % 2:
            c.line((x, y - 18), (x, y + 18), 15, GREEN)
    # (scarf tail removed in review: it read as red drips by the pin)

    # left arm up, paw pressed to his lips: "shh"
    c.bezier((348, 660), (300, 580), (372, 548), 76, INK)
    c.bezier((348, 660), (300, 580), (372, 548), 62, FUR)
    for sx, sy in ((322, 606), (336, 578)):
        c.line((sx - 22, sy + 10), (sx + 22, sy - 10), 12, FUR_D)
    c.ell_o(428, 552, 52, 62, CREAM, w=7, rot=0.25)
    for dx in (-26, 0, 26):
        c.line((428 + dx, 512), (424 + dx, 552), 5, FUR_D)
    c.ellipse(428, 586, 26, 18, PINK, alpha=190)     # toe bean
    # little "SHH" bubble by the paw
    c.ell_o(268, 540, 76, 46, CREAM, w=6)
    c.poly([(330, 562), (372, 556), (334, 586)], CREAM)
    c.text("SHH", 268, 522, 6.4, INK)

    # ---- counter: top, plank front, the giveaway plaque
    c.poly([(0, 838), (1024, 838), (1024, 890), (0, 890)], WOOD)
    c.rect(0, 890, 1024, 134, WOOD_D)
    c.line((0, 838), (1024, 838), 8, INK)
    c.line((0, 890), (1024, 890), 6, INK)
    for x in range(80, 1024, 128):
        c.line((x, 898), (x, 1016), 5, (86, 50, 28))
    # flour dust and paw prints across the counter top
    c.ellipse(210, 862, 150, 20, (255, 250, 238), alpha=170)
    c.ellipse(560, 868, 120, 16, (255, 250, 238), alpha=130)
    paw_print(c, 150, 860, 17, (255, 255, 255), alpha=220)
    paw_print(c, 238, 872, 15, (255, 255, 255), alpha=200)
    paw_print(c, 520, 864, 16, (255, 255, 255), alpha=200)
    # plaque: SECRETLY OPEN
    c.rrect_o(252, 908, 520, 92, 16, GREEN_D, lw=8)
    c.rrect(268, 922, 488, 64, 10, GREEN)
    c.text("SECRETLY OPEN", 512, 933, 7.1, CREAM)

    # left counter: dough, rolling pin, mince pies, gifts
    c.line((158, 748), (338, 714), 36, INK)                   # rolling pin
    c.line((158, 748), (338, 714), 26, (222, 178, 122))
    c.line((128, 754), (162, 747), 16, WOOD_D)
    c.line((334, 715), (368, 708), 16, WOOD_D)
    c.ell_o(246, 810, 68, 38, (250, 232, 196), w=6)           # dough
    c.ellipse(224, 794, 28, 13, (255, 246, 224))
    c.ellipse(392, 856, 92, 20, CREAM)                        # pie plate
    c.stroke_poly([(300, 856), (484, 856)], 4, INK)
    mince_pie(c, 348, 838, 42)
    mince_pie(c, 424, 832, 48)
    gift(c, 44, 742, 96, 92, RED, GOLD)
    gift(c, 128, 776, 72, 60, GREEN, RED)

    # right arm in a mitt, holding the tray of gingerbread men
    c.bezier((668, 668), (736, 726), (700, 788), 76, INK)
    c.bezier((668, 668), (736, 726), (700, 788), 62, FUR)
    c.bezier((692, 716), (664, 748), (646, 778), 70, INK)
    c.bezier((692, 716), (664, 748), (646, 778), 56, FUR)
    tray = [(596, 812), (968, 780), (992, 836), (624, 874)]
    c.poly(tray, (104, 116, 128))
    c.stroke_poly(tray, 8, INK)
    c.poly([(620, 810), (946, 782), (962, 824), (642, 856)],
           (150, 164, 176))
    gingerbread_man(c, 734, 744, 70, tilt=-0.06)
    gingerbread_man(c, 838, 730, 78, tilt=0.05)
    gingerbread_man(c, 934, 748, 64, tilt=0.12)
    # red oven mitt gripping the tray edge
    c.ell_o(632, 810, 46, 56, RED, w=7, rot=0.35)
    c.ell_o(676, 830, 18, 27, RED, w=6, rot=0.5)              # thumb
    c.line((592, 764), (648, 748), 24, INK)                   # cuff
    c.line((592, 764), (648, 748), 16, CREAM)
    holly(c, 624, 812, 17)

    # soft vignette corners
    for cx, cy in ((0, 0), (1024, 0), (0, 1024), (1024, 1024)):
        c.circle(cx, cy, 300, (8, 20, 32), alpha=34)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    draw().save_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
