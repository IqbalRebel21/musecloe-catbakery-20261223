#!/usr/bin/env python3
"""Secretly Open - a cat secretly running a Christmas bakery.

Midnight, snow outside, the CLOSED sign is up and nobody is supposed to
be inside. Yet the oven is roaring, the counter is dusted with flour,
and the boss - a big orange tabby in a tilted chef hat and apron, keys
dangling from his pocket - has just been caught. Wide green eyes stare
at the viewer, one paw pressed to his lips in a guilty "shh", the other
holding a tray of gingerbread men fresh from the oven. A plaque on the
counter gives the game away: SECRETLY OPEN.

Pure Pillow, no network, no assets. Rendered at 3x supersampling and
downscaled to a 1024x1024 PNG (<= 1 MiB) at /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png).
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 3
W = H = 1024
INK = (58, 36, 30)
CREAM = (255, 246, 231)
ORANGE = (238, 145, 58)
ORANGE_D = (205, 112, 40)
RED = (190, 52, 52)
GREEN = (46, 120, 74)
PINK = (244, 160, 160)
rng = random.Random(20261224)


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size * S)
    return ImageFont.load_default()


class Canvas:
    """Draw in 1024-space on a supersampled image."""

    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), (24, 52, 56))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def box(self, b):
        return [v * S for v in b]

    def pts(self, p):
        return [(x * S, y * S) for x, y in p]

    def ellipse(self, b, fill, outline=None, width=0):
        self.d.ellipse(self.box(b), fill=fill, outline=outline,
                       width=max(1, width * S) if width else 1)

    def circle(self, cx, cy, r, fill, outline=None, width=0):
        self.ellipse([cx - r, cy - r, cx + r, cy + r], fill, outline, width)

    def rrect(self, b, rad, fill, outline=None, width=0):
        self.d.rounded_rectangle(self.box(b), radius=rad * S, fill=fill,
                                 outline=outline,
                                 width=max(1, width * S) if width else 1)

    def rect(self, b, fill, outline=None, width=0):
        self.d.rectangle(self.box(b), fill=fill, outline=outline,
                         width=max(1, width * S) if width else 1)

    def poly(self, p, fill, outline=None, width=0):
        self.d.polygon(self.pts(p), fill=fill)
        if outline and width:
            self.line(p + [p[0]], outline, width, joint="curve")

    def line(self, p, fill, width, joint=None):
        self.d.line(self.pts(p), fill=fill, width=max(1, int(width * S)),
                    joint=joint)

    def arc(self, b, a0, a1, fill, width):
        self.d.arc(self.box(b), a0, a1, fill=fill,
                   width=max(1, int(width * S)))

    def pieslice(self, b, a0, a1, fill, outline=None, width=0):
        self.d.pieslice(self.box(b), a0, a1, fill=fill, outline=outline,
                        width=max(1, width * S) if width else 1)

    def text(self, xy, s, size, fill, anchor="mm"):
        self.d.text((xy[0] * S, xy[1] * S), s, font=font(size), fill=fill,
                    anchor=anchor)

    def glow(self, cx, cy, r, rgba):
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
                   fill=rgba)
        layer = layer.filter(ImageFilter.GaussianBlur(20 * S))
        base = self.img.convert("RGBA")
        self.img = Image.alpha_composite(base, layer).convert("RGB")
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def pawprint(self, cx, cy, r, fill, angle=0):
        a = math.radians(angle)
        def rot(dx, dy):
            return (cx + dx * math.cos(a) - dy * math.sin(a),
                    cy + dx * math.sin(a) + dy * math.cos(a))
        x, y = rot(0, r * 0.35)
        self.ellipse([x - r * 0.62, y - r * 0.5, x + r * 0.62, y + r * 0.5],
                     fill)
        for dx in (-0.85, -0.3, 0.3, 0.85):
            x, y = rot(dx * r, -r * 0.55)
            self.circle(x, y, r * 0.3, fill)

    def gingerbread_man(self, cx, cy, r):
        brown = (166, 104, 56)
        self.circle(cx, cy - r * 0.95, r * 0.42, brown, INK, 4)
        self.line([(cx, cy - r * 0.55), (cx, cy + r * 0.45)], brown,
                  int(r * 0.85))
        self.line([(cx - r * 0.85, cy - r * 0.25), (cx + r * 0.85, cy - r * 0.25)],
                  brown, int(r * 0.42))
        self.line([(cx, cy + r * 0.4), (cx - r * 0.55, cy + r * 1.15)], brown,
                  int(r * 0.45))
        self.line([(cx, cy + r * 0.4), (cx + r * 0.55, cy + r * 1.15)], brown,
                  int(r * 0.45))
        self.circle(cx - r * 0.15, cy - r * 1.02, 3.5, CREAM)
        self.circle(cx + r * 0.15, cy - r * 1.02, 3.5, CREAM)
        for i, col in enumerate((RED, GREEN, (255, 205, 110))):
            self.circle(cx, cy - r * 0.25 + i * r * 0.32, 4.5, col)


def background(c):
    for y in range(H):
        t = y / H
        col = tuple(int(a + (b - a) * t)
                    for a, b in zip((20, 48, 54), (38, 66, 62)))
        c.d.line([(0, y * S), (W * S, y * S)], fill=col)
    c.glow(512, 470, 460, (255, 186, 104, 62))      # warm bakery heart
    c.glow(838, 560, 260, (255, 140, 60, 80))       # oven firelight
    # string lights across the top
    cols = [RED, (255, 205, 110), GREEN, (130, 200, 240), PINK]
    for swag in range(3):
        x0 = swag * 360 - 20
        pts = [(x0 + i * 18, 26 + 44 * math.sin(math.pi * i / 20))
               for i in range(21)]
        c.line(pts, (16, 34, 36), 4)
        for i in range(1, 20, 2):
            x, y = pts[i]
            c.line([(x, y), (x, y + 12)], (16, 34, 36), 3)
            c.circle(x, y + 22, 10, cols[(i + swag) % len(cols)], INK, 3)
            c.circle(x - 3, y + 18, 3, (255, 255, 255, 200))
    # window, left: snow, moon, wreath, CLOSED sign
    c.rrect([44, 118, 300, 470], 14, (16, 34, 62), (96, 62, 40), 12)
    c.line([(172, 118), (172, 470)], (96, 62, 40), 10)
    c.line([(44, 294), (300, 294)], (96, 62, 40), 10)
    c.circle(248, 176, 30, (250, 240, 200))
    c.circle(234, 166, 26, (16, 34, 62))
    for _ in range(70):
        x, y = rng.uniform(58, 288), rng.uniform(132, 456)
        c.circle(x, y, rng.uniform(2, 4.5), (255, 255, 255, 220))
    c.ellipse([58, 434, 286, 468], (238, 244, 250))  # snow sill drift
    # wreath on the window
    c.circle(172, 214, 62, GREEN, INK, 5)
    c.circle(172, 214, 36, (16, 34, 62))
    for ang in range(0, 360, 36):
        a = math.radians(ang)
        c.circle(172 + 50 * math.cos(a), 214 + 50 * math.sin(a), 8, RED)
    c.poly([(172, 282), (140, 258), (146, 296)], RED, INK, 4)
    c.poly([(172, 282), (204, 258), (198, 296)], RED, INK, 4)
    c.circle(172, 282, 10, (160, 36, 36), INK, 4)
    # CLOSED sign hanging crooked
    c.line([(96, 330), (140, 362)], INK, 4)
    c.line([(248, 330), (204, 362)], INK, 4)
    c.rrect([82, 360, 262, 428], 10, CREAM, INK, 6)
    c.text((172, 394), "CLOSED", 42, RED)
    # shelf of jam jars + mince pies, far left under window
    c.rect([36, 560, 268, 578], (110, 72, 44), INK, 4)
    for x, col in ((52, RED), (112, GREEN), (172, (232, 178, 92))):
        c.rrect([x, 494, x + 46, 560], 10, col, INK, 5)
        c.rrect([x + 4, 480, x + 42, 498], 6, (96, 62, 40), INK, 4)
        c.circle(x + 23, 528, 11, (255, 246, 231, 220))


def oven(c):
    # brick oven, right
    c.rrect([700, 238, 986, 716], 26, (128, 70, 52), INK, 8)
    for y in range(300, 716, 52):
        c.line([(706, y), (980, y)], (104, 54, 40), 4)
    for row, y in enumerate(range(300, 664, 52)):
        for x in range(760 + (row % 2) * 40, 980, 80):
            c.line([(x, y), (x, y + 52)], (104, 54, 40), 4)
    # garland along the top
    for x in range(716, 984, 34):
        c.circle(x, 246, 19, GREEN)
        c.circle(x + 8, 238, 6, RED)
    # dials, all in the red
    for cx in (770, 844, 918):
        c.circle(cx, 330, 30, CREAM, INK, 6)
        c.arc([cx - 22, 308, cx + 22, 352], 300, 390, RED, 7)
        a = math.radians(-38)
        c.line([(cx, 330), (cx + 20 * math.sin(a), 330 - 20 * math.cos(a))],
               RED, 6)
        c.circle(cx, 330, 5, INK)
    # arched mouth with fire and a tray of pies
    c.pieslice([742, 392, 944, 640], 180, 360, (52, 28, 22), INK, 8)
    c.rect([742, 516, 944, 668], (52, 28, 22), INK, 8)
    c.glow(843, 560, 150, (255, 140, 60, 90))
    for x, hgt, col in ((786, 92, (244, 130, 44)), (843, 128, (250, 168, 64)),
                        (900, 92, (244, 130, 44))):
        c.poly([(x - 34, 648), (x, 648 - hgt), (x + 34, 648)], col)
        c.poly([(x - 17, 648), (x, 648 - hgt * 0.58), (x + 17, 648)],
               (255, 220, 130))
    c.rect([756, 508, 930, 522], (70, 44, 34), INK, 4)   # tray shelf
    for x in (790, 843, 896):
        c.ellipse([x - 24, 478, x + 24, 512], (222, 160, 84), INK, 4)
        c.line([(x - 14, 492), (x + 14, 492)], (178, 116, 54), 5)
    c.line([(756, 648), (930, 648)], (40, 24, 18), 10)   # logs
    # chimney smoke curls
    for i in range(4):
        c.circle(900 + i * 16, 196 - i * 30, 15 + i * 5, (220, 228, 232, 130))


def cat(c):
    # body: red sweater + cream apron
    c.poly([(330, 540), (640, 540), (676, 830), (294, 830)], RED, INK, 8)
    c.poly([(378, 548), (592, 548), (628, 830), (342, 830)], CREAM, INK, 7)
    c.line([(420, 548), (448, 472)], (232, 220, 196), 24)   # apron straps
    c.line([(550, 548), (522, 472)], (232, 220, 196), 24)
    # scarf + bell
    c.ellipse([396, 500, 574, 574], GREEN, INK, 6)
    c.poly([(520, 548), (572, 548), (560, 640), (516, 624)], GREEN, INK, 5)
    c.line([(518, 592), (566, 596)], RED, 10)
    c.line([(516, 616), (562, 622)], (255, 205, 110), 8)
    c.circle(485, 568, 22, (255, 205, 110), INK, 5)
    c.line([(466, 576), (504, 576)], INK, 5)
    # apron pocket, paw print, dangling keys (he runs the place)
    c.rrect([424, 676, 546, 768], 16, (255, 251, 240), RED, 5)
    c.pawprint(485, 720, 26, RED)
    c.arc([540, 690, 588, 738], 0, 360, (255, 205, 110), 8)
    c.line([(564, 734), (564, 792)], (255, 205, 110), 10)
    c.line([(564, 772), (590, 772)], (255, 205, 110), 9)
    c.line([(564, 792), (586, 792)], (255, 205, 110), 9)
    # ears
    c.poly([(318, 330), (336, 140), (452, 238)], ORANGE, INK, 8)
    c.poly([(350, 292), (362, 196), (420, 248)], PINK)
    c.poly([(652, 330), (634, 140), (518, 238)], ORANGE, INK, 8)
    c.poly([(620, 292), (608, 196), (550, 248)], PINK)
    # head with tabby stripes
    c.ellipse([292, 196, 678, 566], ORANGE, INK, 8)
    for x in (420, 485, 550):
        c.line([(x, 214), (x, 262)], ORANGE_D, 13)
    for y in (380, 420):
        c.line([(306, y), (352, y + 10)], ORANGE_D, 11)
        c.line([(664, y), (618, y + 10)], ORANGE_D, 11)
    c.ellipse([386, 404, 584, 552], (255, 238, 214))        # muzzle
    # chef hat, tilted, with holly
    for cx, cy, r in ((398, 196, 66), (485, 158, 80), (572, 196, 66)):
        c.circle(cx, cy, r, (255, 252, 246), INK, 7)
    c.rrect([372, 206, 598, 272], 18, (255, 252, 246), INK, 7)
    for x in (420, 485, 550):
        c.arc([x - 26, 214, x + 26, 258], 200, 340, (214, 204, 188), 6)
    c.ellipse([566, 232, 600, 252], GREEN, INK, 3)
    c.ellipse([584, 218, 618, 238], GREEN, INK, 3)
    c.circle(590, 248, 9, RED, INK, 3)
    c.circle(606, 240, 8, RED, INK, 3)
    # caught! brows up, huge green eyes on the viewer
    c.arc([352, 292, 446, 340], 200, 335, INK, 11)
    c.arc([524, 292, 618, 340], 205, 340, INK, 11)
    for cx in (400, 570):
        c.ellipse([cx - 52, 318, cx + 52, 440], (255, 255, 255), INK, 7)
        c.circle(cx, 384, 38, (52, 160, 96), INK, 4)
        c.ellipse([cx - 13, 348, cx + 13, 420], (24, 30, 26))
        c.circle(cx - 16, 362, 11, (255, 255, 255))
        c.circle(cx + 18, 398, 6, (255, 255, 255))
    # nose, tiny guilty mouth, whiskers dusted with flour
    c.poly([(462, 446), (508, 446), (485, 472)], (232, 110, 130), INK, 4)
    c.ellipse([468, 488, 502, 520], (120, 52, 52), INK, 5)
    c.ellipse([478, 502, 492, 518], PINK)
    for side in (-1, 1):
        for dy in (-16, 4, 24):
            c.line([(485 + side * 70, 466 + dy),
                    (485 + side * 196, 452 + dy * 2)], (255, 255, 255), 6)
    for x, y in ((360, 470), (612, 462), (402, 512), (574, 516)):
        c.circle(x, y, 9, (255, 255, 255, 170))             # flour dust
    c.ellipse([330, 452, 402, 490], (244, 150, 150, 130))   # blush
    c.ellipse([568, 452, 640, 490], (244, 150, 150, 130))


def arms(c):
    # left arm raised: paw pressed to lips, "shh"
    for col, wd in ((INK, 82), (RED, 64)):
        c.line([(348, 590), (292, 520), (356, 452)], col, wd)
        for px, py in ((348, 590), (292, 520), (356, 452)):
            c.circle(px, py, wd // 2, col)
    c.ellipse([366, 428, 450, 526], ORANGE, INK, 7)         # shush paw
    c.ellipse([386, 460, 428, 510], PINK)
    for dx in (-25, 0, 25):
        c.circle(408 + dx, 440, 13, ORANGE, INK, 4)
    c.circle(408, 440, 7, PINK)
    # right arm out with an oven mitt holding the gingerbread tray
    for col, wd in ((INK, 82), (RED, 64)):
        c.line([(626, 596), (706, 640), (764, 622)], col, wd)
        for px, py in ((626, 596), (706, 640), (764, 622)):
            c.circle(px, py, wd // 2, col)
    c.ellipse([718, 574, 800, 668], GREEN, INK, 7)          # oven mitt
    c.ellipse([782, 606, 826, 650], GREEN, INK, 6)          # mitt thumb
    c.arc([718, 574, 800, 668], 300, 420, CREAM, 8)
    # tray of gingerbread men on a cream doily so they pop off the oven
    c.rrect([606, 540, 922, 576], 12, (150, 158, 168), INK, 6)
    c.ellipse([622, 518, 906, 552], (255, 248, 232), INK, 4)
    for cx in (682, 764, 846):
        c.gingerbread_man(cx, 478, 40)


def counter(c):
    c.rect([0, 812, 1024, 1024], (96, 62, 42))
    c.rect([0, 788, 1024, 830], (140, 92, 58), INK, 6)
    for x in range(146, 1024, 146):
        c.line([(x, 834), (x, 1024)], (76, 48, 32), 5)
    # flour dust + paw prints across the counter
    c.ellipse([120, 772, 430, 816], (255, 252, 246, 190))
    c.pawprint(210, 792, 20, (255, 255, 255, 230), -18)
    c.pawprint(300, 800, 18, (255, 255, 255, 210), 14)
    c.pawprint(392, 790, 17, (255, 255, 255, 190), -10)
    # rolling pin on dough, left: round-capped cylinder + handles
    c.ellipse([92, 740, 324, 802], (250, 232, 196), INK, 5)
    c.line([(76, 752), (108, 746)], (150, 96, 58), 15)
    c.line([(308, 722), (340, 716)], (150, 96, 58), 15)
    c.line([(108, 746), (308, 722)], INK, 40)
    c.line([(108, 746), (308, 722)], (204, 150, 100), 32)
    c.circle(108, 746, 16, (204, 150, 100))
    c.circle(308, 722, 16, (204, 150, 100))
    c.line([(120, 736), (296, 714)], (232, 186, 138), 8)
    # gingerbread house, right of the cat
    c.rrect([806, 664, 946, 788], 8, (166, 104, 56), INK, 6)
    c.poly([(790, 672), (876, 596), (962, 672)], (140, 84, 44), INK, 6)
    c.poly([(790, 672), (876, 596), (962, 672), (940, 672), (876, 618),
            (812, 672)], CREAM)
    c.rrect([852, 716, 900, 788], 20, (96, 58, 34), INK, 5)
    c.circle(890, 754, 5, (255, 205, 110))
    for x in (822, 916):
        c.rrect([x, 692, x + 30, 726], 6, (255, 220, 130), INK, 4)
    for x, col in ((826, RED), (876, GREEN), (926, RED)):
        c.circle(x, 676, 8, col, INK, 3)
    # mince pies on a plate, centre-right
    c.ellipse([600, 764, 800, 812], CREAM, INK, 5)
    for x in (648, 700, 752):
        c.ellipse([x - 30, 736, x + 30, 778], (222, 160, 84), INK, 5)
        c.line([(x - 18, 754), (x + 18, 754)], (178, 116, 54), 6)
        c.circle(x, 744, 6, RED)
    # fish gingerbread: the house special, on a wall shelf left
    c.rect([40, 666, 264, 684], (110, 72, 44), INK, 4)
    c.rrect([52, 640, 252, 668], 10, (150, 158, 168), INK, 5)
    for cx, cy in ((104, 622), (168, 612), (216, 626)):
        c.ellipse([cx - 38, cy - 20, cx + 30, cy + 20], (166, 104, 56),
                  INK, 4)
        c.poly([(cx + 24, cy), (cx + 52, cy - 20), (cx + 52, cy + 20)],
               (166, 104, 56), INK, 4)
        c.circle(cx - 20, cy - 5, 4, CREAM)
        c.arc([cx - 6, cy - 12, cx + 18, cy + 12], 300, 60, CREAM, 4)
    # plaque on the counter front: the giveaway
    c.rrect([296, 856, 728, 926], 14, (74, 48, 32), (255, 205, 110), 5)
    c.text((512, 892), "SECRETLY OPEN", 40, (255, 220, 150))
    # flour sack + gift boxes below
    c.poly([(96, 1024), (104, 918), (150, 886), (226, 886), (262, 926),
            (268, 1024)], (232, 220, 196), INK, 6)
    c.ellipse([128, 868, 240, 908], (255, 252, 246), INK, 4)
    c.rrect([132, 940, 236, 988], 8, None, (150, 116, 80), 4)
    c.text((184, 965), "FLOUR", 30, (150, 116, 80))
    c.pawprint(300, 986, 18, (255, 255, 255, 200), 20)
    for x, col in ((756, RED), (846, GREEN), (930, RED)):
        c.rrect([x, 916, x + 78, 992], 8, col, INK, 5)
        c.line([(x + 39, 916), (x + 39, 992)], (255, 205, 110), 9)
        c.line([(x, 946), (x + 78, 946)], (255, 205, 110), 9)
        c.circle(x + 39, 910, 11, (255, 205, 110), INK, 4)
    c.pawprint(716, 990, 17, (255, 255, 255, 190), -16)


def main():
    c = Canvas()
    background(c)
    oven(c)
    cat(c)
    arms(c)
    counter(c)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    img = c.img.resize((W, H), Image.LANCZOS)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, optimize=True)
    print(f"wrote {path} {os.path.getsize(path)} bytes")


if __name__ == "__main__":
    main()
