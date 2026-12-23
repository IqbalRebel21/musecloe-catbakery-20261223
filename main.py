#!/usr/bin/env python3
"""Caught in charge: a cat secretly running a Christmas bakery.

Pure-Pillow storybook illustration. Rendered at 2x (2048) and downscaled
to a crisp 1024x1024 PNG under the 1 MiB gate. Deterministic, no assets,
no network. The joke in one glance: midnight, the CLOSED sign is up, snow
outside -- and the cat is on a stool in a chef hat and apron, one paw
frozen on the rolling pin, the other raised at the viewer, flour on its
whiskers, fish-shaped gingerbread everywhere, ovens roaring.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2                      # supersample factor; design space is 1024
W = 1024 * S
rng = random.Random(20261223)

# ---- palette: deep teal night vs oven amber, cream, cranberry, pine ----
INK = (43, 30, 32)
WALL_TOP = (24, 52, 58)
WALL_BOT = (46, 84, 82)
CREAM = (252, 240, 214)
PAPER = (250, 243, 222)
WOOD = (146, 92, 52)
WOOD_D = (105, 63, 36)
WOOD_L = (184, 126, 74)
FLOOR = (92, 58, 40)
ORANGE = (238, 145, 58)
ORANGE_D = (205, 105, 38)
ORANGE_L = (252, 190, 110)
PINK = (244, 150, 150)
RED = (190, 48, 52)
RED_D = (145, 32, 42)
GREEN = (46, 110, 72)
GREEN_D = (32, 82, 54)
GOLD = (245, 190, 80)
AMBER = (255, 166, 66)
GINGER = (168, 102, 52)
GINGER_D = (128, 74, 36)
NIGHT = (18, 34, 64)
SNOW = (240, 248, 255)
FLOUR = (255, 252, 244)

img = Image.new("RGB", (W, W), WALL_TOP)
d = ImageDraw.Draw(img, "RGBA")


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def ell(x0, y0, x1, y1, **kw):
    d.ellipse(box(x0, y0, x1, y1), **kw)


def rrect(x0, y0, x1, y1, r, **kw):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=sc(r), **kw)


def rect(x0, y0, x1, y1, **kw):
    d.rectangle(box(x0, y0, x1, y1), **kw)


def poly(pts, **kw):
    d.polygon([(sc(x), sc(y)) for x, y in pts], **kw)


def line(pts, fill, width=4, joint="curve"):
    d.line([(sc(x), sc(y)) for x, y in pts], fill=fill,
           width=max(1, int(sc(width))), joint=joint)


def arc(x0, y0, x1, y1, a0, a1, fill, width=4):
    d.arc(box(x0, y0, x1, y1), a0, a1, fill=fill, width=max(1, int(sc(width))))


def blob(cx, cy, rx, ry, wobble=0.06, seed=1, phase=0.0):
    """Smooth organic closed shape (fur, dough, hat puffs)."""
    r = random.Random(seed)
    ks = [r.uniform(-wobble, wobble) for _ in range(7)]
    pts = []
    for i in range(72):
        t = i / 72 * 2 * math.pi
        k = 1 + sum(ks[j] * math.sin((j + 2) * t + phase + j) for j in range(7)) / 2.2
        pts.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    return pts


def font(size, bold=True, serif=False):
    names = []
    if serif:
        names = ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"]
    elif bold:
        names = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    else:
        names = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, int(sc(size)))
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=int(sc(size)))
    except Exception:
        return ImageFont.load_default()


def text(cx, cy, s, size, fill, bold=True, serif=False, anchor="mm"):
    d.text((sc(cx), sc(cy)), s, font=font(size, bold, serif), fill=fill, anchor=anchor)


def _paste_soft(cx, cy, rx, ry, color, blur):
    """Blurred ellipse composited via a small cropped layer (fast)."""
    global img, d
    pad = blur * 2.2
    x0, y0 = int(sc(cx - rx - pad)), int(sc(cy - ry - pad))
    x1, y1 = int(sc(cx + rx + pad)), int(sc(cy + ry + pad))
    layer = Image.new("RGBA", (max(2, x1 - x0), max(2, y1 - y0)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([sc(pad), sc(pad), sc(pad + 2 * rx), sc(pad + 2 * ry)], fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(sc(blur)))
    base = img.crop((max(0, x0), max(0, y0), min(W, x1), min(W, y1))).convert("RGBA")
    layer = layer.crop((max(0, -x0), max(0, -y0),
                        layer.width - max(0, x1 - W), layer.height - max(0, y1 - W)))
    img.paste(Image.alpha_composite(base, layer).convert("RGB"),
              (max(0, x0), max(0, y0)))
    d = ImageDraw.Draw(img, "RGBA")


def glow(cx, cy, r, color, alpha=90):
    """Soft radial glow composited under later drawing."""
    _paste_soft(cx, cy, r, r, color + (alpha,), r * 0.55)


def shadow(cx, cy, rx, ry, alpha=70):
    _paste_soft(cx, cy, rx, ry, (20, 10, 8, alpha), 14)


# ============================== background ==============================
# wall gradient, teal night at top warming toward the ovens
for y in range(1024):
    t = y / 1024
    c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
    d.line([(0, sc(y)), (W, sc(y))], fill=c, width=S + 1)
# faint wall panelling
for x in range(64, 1024, 128):
    line([(x, 0), (x, 820)], (255, 255, 255, 18), 3)
line([(0, 818), (1024, 818)], (0, 0, 0, 60), 4)
# floor boards
rect(0, 818, 1024, 1024, fill=FLOOR)
for i, y in enumerate(range(850, 1024, 44)):
    line([(0, y), (1024, y)], (60, 36, 24, 160), 3)
for x in range(-200, 1200, 170):
    line([(x, 1024), (x + 90, 818)], (60, 36, 24, 90), 3)
glow(800, 470, 330, AMBER, 70)          # oven warmth washing the room
glow(470, 380, 300, (255, 214, 150), 46)  # gentle key light on the cat

# ---- left: arched snowy window, wreath, CLOSED sign (the secret) ----
rrect(48, 108, 292, 470, 26, fill=WOOD_D)
rrect(64, 124, 276, 454, 18, fill=NIGHT)
# moon + snowy rooftops + falling snow inside the window
ell(196, 146, 248, 198, fill=(250, 240, 200))
ell(214, 138, 258, 190, fill=NIGHT)
poly([(64, 454), (64, 392), (128, 356), (196, 392), (276, 362), (276, 454)], fill=(52, 74, 110))
poly([(64, 454), (64, 418), (150, 392), (276, 420), (276, 454)], fill=SNOW)
for _ in range(70):
    x, y = rng.uniform(72, 268), rng.uniform(132, 440)
    r = rng.uniform(1.6, 3.6)
    ell(x - r, y - r, x + r, y + r, fill=(255, 255, 255, 210))
for wx, wy in [(104, 404), (222, 398)]:   # distant lit windows
    rrect(wx, wy, wx + 16, wy + 20, 3, fill=GOLD)
line([(170, 124), (170, 454)], WOOD_D, 10)
line([(64, 288), (276, 288)], WOOD_D, 10)
rrect(40, 462, 300, 486, 8, fill=WOOD)    # sill with snow
rrect(40, 462, 300, 476, 8, fill=SNOW)
# wreath on the window
for i in range(26):
    t = i / 26 * 2 * math.pi
    x, y = 170 + 46 * math.cos(t), 196 + 46 * math.sin(t)
    ell(x - 15, y - 15, x + 15, y + 15, fill=GREEN if i % 2 else GREEN_D)
for i in range(9):
    t = i / 9 * 2 * math.pi + 0.4
    x, y = 170 + 46 * math.cos(t), 196 + 46 * math.sin(t)
    ell(x - 6, y - 6, x + 6, y + 6, fill=RED)
poly([(170, 248), (146, 228), (150, 260)], fill=RED)   # bow
poly([(170, 248), (194, 228), (190, 260)], fill=RED)
ell(160, 238, 180, 258, fill=RED_D)
# CLOSED sign hanging crooked on the glass
line([(92, 300), (100, 334)], (60, 40, 28), 3)
line([(182, 300), (174, 334)], (60, 40, 28), 3)
rrect(72, 332, 202, 396, 10, fill=PAPER, outline=WOOD_D, width=int(sc(4)))
text(137, 356, "CLOSED", 27, RED_D, serif=True)
text(137, 382, "back Jan 2", 16, (110, 84, 60), bold=False)

# ---- right: the roaring oven stack the cat is managing ----
shadow(822, 812, 190, 26, 90)
rrect(648, 196, 992, 812, 22, fill=(122, 64, 48))          # brick body
for y in range(232, 800, 44):                                # brick courses
    line([(656, y), (984, y)], (90, 44, 34, 130), 3)
for row, y in enumerate(range(210, 790, 44)):
    for x in range(700 + (row % 2) * 44, 980, 88):
        line([(x, y), (x, y + 40)], (90, 44, 34, 90), 3)
rrect(648, 196, 992, 244, 22, fill=(96, 48, 38))             # hood
rect(786, 118, 854, 210, fill=(96, 48, 38))                  # chimney
rrect(776, 104, 864, 128, 8, fill=(70, 36, 30))
for i, (sx, sy, sr) in enumerate([(820, 84, 17), (846, 58, 23), (880, 30, 29)]):
    ell(sx - sr, sy - sr * 0.7, sx + sr, sy + sr * 0.7, fill=(235, 240, 244, 150 - i * 35))
# arched fire mouth with trays of bakes inside
poly([(706, 560), (706, 420), (760, 356), (880, 356), (934, 420), (934, 560)], fill=(58, 28, 22))
glow(820, 470, 150, (255, 140, 40), 120)
poly([(724, 552), (724, 428), (772, 374), (868, 374), (916, 428), (916, 552)],
     fill=(146, 62, 30))
poly([(724, 552), (724, 500), (916, 500), (916, 552)], fill=(255, 150, 52))
for fx, fh in [(758, 74), (820, 96), (882, 70)]:             # teardrop flames, tips up
    poly([(fx - 30, 548), (fx - 26, 548 - fh * 0.55), (fx - 6, 548 - fh),
          (fx + 8, 548 - fh * 0.72), (fx + 28, 548 - fh * 0.4), (fx + 30, 548)],
         fill=(255, 120, 30))
    poly([(fx - 15, 548), (fx - 10, 548 - fh * 0.42), (fx + 2, 548 - fh * 0.62),
          (fx + 14, 548 - fh * 0.3), (fx + 15, 548)], fill=(255, 214, 110))
for lx in (748, 820, 892):                                  # logs
    line([(lx - 34, 546), (lx + 34, 538)], (84, 48, 30), 15)
rect(736, 452, 904, 464, fill=(70, 40, 30))                  # rack + mince pies
for px in range(756, 900, 40):
    ell(px - 16, 426, px + 16, 454, fill=(226, 164, 96))
    arc(px - 16, 426, px + 16, 454, 180, 360, (190, 124, 66), 5)
    ell(px - 4, 434, px + 4, 442, fill=(150, 84, 40))
# iron door swung open, dials, timer bell
poly([(648, 400), (706, 420), (706, 560), (648, 600)], fill=(52, 48, 54),
     outline=(30, 28, 34))
line([(664, 440), (664, 556)], (120, 116, 128), 7)   # open door edge
for dx, ang in [(716, -0.7), (820, 0.9), (924, 0.2)]:
    ell(dx - 27, 256, dx + 27, 310, fill=CREAM, outline=INK, width=int(sc(4)))
    line([(dx, 283), (dx + 17 * math.sin(ang), 283 - 17 * math.cos(ang))], RED, 5)
    ell(dx - 4, 279, dx + 4, 287, fill=INK)
text(820, 334, "OVEN 1 · 2 · 3", 19, CREAM)
# lower warming drawer with a tray of rolls, and a second small oven
rrect(684, 596, 956, 700, 14, fill=(70, 40, 32))
rrect(700, 612, 940, 684, 10, fill=(214, 116, 52))
for px in range(736, 930, 46):
    ell(px - 19, 638, px + 19, 668, fill=(238, 182, 108))
    arc(px - 12, 642, px + 12, 664, 200, 340, (190, 124, 66), 4)
line([(700, 630), (940, 630)], (255, 220, 170, 110), 8)   # glass glare
rrect(684, 716, 956, 796, 12, fill=(88, 46, 38))
line([(712, 742), (928, 742)], GOLD, 8)
for px in range(736, 930, 64):
    ell(px - 8, 760, px + 8, 776, fill=GOLD)


# ---- bakery sign, shelves, garland, string lights ----
# order board on the left wall: the boss's evidence, all ticked by paw
rrect(48, 502, 268, 668, 10, fill=PAPER, outline=WOOD_D, width=int(sc(4)))
text(152, 532, "TONIGHT'S ORDERS", 17, RED_D)
line([(68, 550), (248, 550)], (214, 196, 160), 3)
for i, item in enumerate(["12 mince pies", "fish gingerbread", "1 yule log", "NO HUMANS"]):
    y = 578 + i * 27
    text(70, y, item, 17, (74, 54, 40), bold=(i == 3), anchor="lm")
    if i < 3:
        line([(226, y + 2), (234, y + 9), (248, y - 8)], GREEN, 5)
    else:
        text(230, y, "!", 20, RED)
ell(144, 494, 172, 518, fill=RED)  # pin

# string lights swooping across the top, bulbs alternating festive colours
bulb_cols = [RED, GOLD, (120, 220, 160), (255, 170, 90)]
for swag, (x0, x1, sag) in enumerate([(0, 360, 64), (340, 700, 58), (680, 1024, 64)]):
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((x0 + (x1 - x0) * t, 14 + sag * 4 * t * (1 - t)))
    line(pts, (30, 44, 40), 4)
    for i in range(1, 10):
        t = i / 10
        x = x0 + (x1 - x0) * t
        y = 14 + sag * 4 * t * (1 - t)
        c = bulb_cols[(i + swag) % 4]
        glow(x, y + 16, 26, c, 60)
        line([(x, y), (x, y + 10)], INK, 4)
        ell(x - 8, y + 9, x + 8, y + 27, fill=c)
        ell(x - 3, y + 12, x + 2, y + 18, fill=(255, 255, 255, 200))
# pine garland along the oven hood and window top
for gx in range(70, 290, 26):
    ell(gx - 16, 92, gx + 16, 122, fill=GREEN if gx % 52 else GREEN_D)
for gx in range(664, 990, 28):
    ell(gx - 17, 182, gx + 17, 214, fill=GREEN_D if gx % 56 else GREEN)
for gx in range(84, 990, 84):
    if gx < 300 or gx > 650:
        ell(gx - 6, 100 if gx < 300 else 190, gx + 6, 112 if gx < 300 else 202, fill=RED)
# bakery sign hung over the lights, clear of the hat and the frame edge
rrect(18, 14, 330, 70, 14, fill=WOOD_D, outline=GOLD, width=int(sc(3)))
text(174, 43, "THE MERRY CRUMB", 24, CREAM, serif=True)


def paw_print(cx, cy, s, color, angle=0.0):
    """One floury paw print: main pad + four toes, rotated."""
    ca, sa = math.cos(angle), math.sin(angle)
    def rot(x, y):
        return (cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s)
    pts = [rot(13 * math.cos(t), 10 * math.sin(t)) for t in
           [i / 24 * 2 * math.pi for i in range(25)]]
    poly(pts, fill=color)
    for tx, ty in [(-16, -12), (-6, -17), (6, -17), (16, -12)]:
        px, py = rot(tx, ty)
        ell(px - 5 * s, py - 6.5 * s, px + 5 * s, py + 6.5 * s, fill=color)


def fish_cookie(cx, cy, s, angle=0.0, icing=CREAM):
    """The house special: gingerbread shaped like a fish, iced details."""
    ca, sa = math.cos(angle), math.sin(angle)
    def rot(x, y):
        return (cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s)
    body = [rot(44 * math.cos(t), 20 * math.sin(t) * (1 - 0.25 * math.cos(t)))
            for t in [i / 36 * 2 * math.pi for i in range(37)]]
    poly([(x, y + 4 * s) for x, y in body], fill=GINGER_D)
    poly(body, fill=GINGER)
    poly([rot(-38, 0), rot(-62, -20), rot(-58, 0), rot(-62, 20)], fill=GINGER)
    poly([rot(-38, 0), rot(-62, -20), rot(-58, 0), rot(-62, 20)], outline=GINGER_D)
    ex, ey = rot(28, -5)
    ell(ex - 4 * s, ey - 4 * s, ex + 4 * s, ey + 4 * s, fill=icing)
    for gx in (12, -4):  # two clean iced gill arcs
        pts = [rot(gx + 6 * math.sin(t), 12 * math.cos(t)) for t in
               [i / 12 * math.pi - math.pi / 2 for i in range(13)]]
        line(pts, icing, max(2, 3.6 * s))
    for bx, by in [(20, 8), (-20, -8), (-28, 6)]:
        px, py = rot(bx, by)
        ell(px - 3.4 * s, py - 3.4 * s, px + 3.4 * s, py + 3.4 * s, fill=RED)


# ============================== the cat ==============================
# tail first (behind body): curls up on the oven side, striped, tip flicking
tail = [(612, 706), (706, 706), (768, 660), (780, 584), (748, 528)]
line(tail, ORANGE_D, 54)
line(tail, ORANGE, 42)
for tx, ty in [(736, 690), (776, 624), (768, 556)]:
    line([(tx - 20, ty - 4), (tx + 18, ty + 14)], ORANGE_D, 15)
poly([(724, 540), (742, 472), (772, 516), (766, 556), (736, 560)], fill=ORANGE)
line([(730, 528), (764, 540)], ORANGE_D, 12)   # stripe near the tip

# body: big round boss-cat, apron over the front
poly(blob(468, 612, 196, 216, 0.035, seed=11), fill=ORANGE)
poly(blob(468, 640, 150, 178, 0.03, seed=12), fill=ORANGE_L)
for sx in (330, 606):  # side stripes
    for i in range(3):
        arc(sx - 46, 540 + i * 52, sx + 46, 620 + i * 52,
            300 if sx < 468 else 120, 60 if sx < 468 else 240, ORANGE_D, 11)
# apron: cream, red trim, pocket with the bakery keys (he holds the keys!)
poly(blob(468, 656, 138, 168, 0.025, seed=13), fill=CREAM)
arc(336, 512, 600, 812, 18, 162, RED, 9)
line([(404, 512), (438, 452)], CREAM, 26)     # apron straps
line([(532, 512), (498, 452)], CREAM, 26)
rrect(414, 596, 522, 672, 12, fill=(244, 230, 198), outline=RED, width=int(sc(4)))
line([(414, 620), (522, 620)], RED, 4)
paw_print(468, 646, 0.85, RED, angle=0.15)    # paw emblem on the pocket
arc(516, 626, 556, 666, 0, 360, GOLD, 7)     # key ring dangling from pocket
line([(540, 662), (540, 698)], GOLD, 8)
line([(540, 684), (556, 684)], GOLD, 7)
line([(540, 698), (554, 698)], GOLD, 7)
# red neckerchief with a gold bell
poly([(398, 452), (538, 452), (468, 540)], fill=RED)
poly([(398, 452), (468, 540), (438, 452)], fill=RED_D)
ell(448, 522, 488, 562, fill=GOLD, outline=(190, 140, 40), width=int(sc(3)))
line([(454, 546), (482, 546)], (150, 105, 30), 5)
ell(462, 550, 474, 560, fill=(120, 84, 24))

# ears poking out beside the chef hat, one folded in alarm
poly([(322, 268), (300, 140), (402, 196)], fill=ORANGE)
poly([(330, 244), (318, 168), (380, 204)], fill=PINK)
poly([(614, 268), (652, 156), (540, 192)], fill=ORANGE)
poly([(606, 242), (630, 178), (562, 202)], fill=PINK)
poly([(614, 268), (652, 156), (618, 190)], fill=ORANGE_D)

# head: huge, round, unmistakably a cat
poly(blob(468, 336, 188, 164, 0.03, seed=21), fill=ORANGE)
poly(blob(468, 392, 140, 104, 0.03, seed=22), fill=ORANGE_L)   # muzzle/cheeks
for i, fx in enumerate((420, 468, 516)):       # forehead tabby stripes
    line([(fx, 196), (fx + (i - 1) * 8, 240)], ORANGE_D, 13)
for sx, sgn in [(300, 1), (636, -1)]:          # cheek stripes
    for i in range(3):
        line([(sx, 348 + i * 34), (sx + sgn * 52, 358 + i * 34)], ORANGE_D, 10)
ell(338, 404, 404, 448, fill=(250, 160, 130, 130))   # warm blush
ell(532, 404, 598, 448, fill=(250, 160, 130, 130))

# chef hat, tilted, flour-dusted, holly sprig tucked in the band
for hx, hy, hr in [(392, 168, 62), (468, 138, 74), (544, 168, 62), (430, 182, 58), (508, 182, 58)]:
    poly(blob(hx, hy, hr, hr * 0.82, 0.05, seed=hx), fill=(255, 253, 248))
    arc(hx - hr * 0.6, hy - hr * 0.5, hx + hr * 0.6, hy + hr * 0.55, 200, 330,
        (226, 216, 198), 7)
rrect(356, 196, 580, 252, 16, fill=CREAM, outline=(222, 208, 182), width=int(sc(3)))
line([(356, 224), (580, 224)], (232, 220, 196), 5)
ell(548, 196, 578, 216, fill=GREEN)           # holly in the band
ell(562, 188, 590, 208, fill=GREEN_D)
ell(560, 206, 576, 222, fill=RED)
for _ in range(26):                            # flour dust on hat + head
    x, y = rng.uniform(360, 580), rng.uniform(96, 250)
    r = rng.uniform(2, 5)
    ell(x - r, y - r, x + r, y + r, fill=(255, 255, 255, 170))

# face: CAUGHT. Huge eyes locked on the viewer, brows up, tiny 'o' mouth.
for ex in (398, 538):
    ell(ex - 52, 282, ex + 52, 386, fill=(255, 255, 255))
    ell(ex - 52, 282, ex + 52, 386, outline=INK, width=int(sc(5)))
    ell(ex - 30, 300, ex + 30, 368, fill=(64, 140, 96))       # green iris
    ell(ex - 13, 308, ex + 13, 360, fill=(24, 20, 22))        # pupil
    ell(ex - 20, 306, ex - 2, 330, fill=(255, 255, 255))      # highlights
    ell(ex + 8, 344, ex + 20, 358, fill=(255, 255, 255, 220))
arc(340, 252, 456, 318, 205, 325, INK, 11)     # raised brows
arc(480, 252, 596, 318, 215, 335, INK, 11)
poly([(468, 404), (444, 386), (492, 386)], fill=(226, 110, 120))  # nose
ell(452, 428, 484, 464, fill=(120, 52, 58))    # little open 'o' of alarm
ell(460, 446, 476, 462, fill=PINK)
arc(414, 398, 466, 448, 20, 130, INK, 7)       # mouth lines to the 'o'
arc(470, 398, 522, 448, 50, 160, INK, 7)
for sgn in (-1, 1):                            # whiskers, flour-tipped
    for i, dy in enumerate((-14, 4, 22)):
        x0 = 468 + sgn * 66
        line([(x0, 408 + dy), (468 + sgn * 196, 392 + dy * 2.2)], (255, 250, 238), 5)
        ell(468 + sgn * 196 - 5, 392 + dy * 2.2 - 5,
            468 + sgn * 196 + 5, 392 + dy * 2.2 + 5, fill=FLOUR)
# flour smear across one cheek -- evidence
poly(blob(356, 372, 34, 20, 0.18, seed=31), fill=(255, 255, 255, 190))
poly(blob(580, 330, 24, 15, 0.18, seed=32), fill=(255, 255, 255, 160))

# raised paw (viewer left): frozen mid-'stop!', pads to camera
line([(330, 560), (252, 478)], ORANGE, 74)
line([(330, 560), (252, 478)], ORANGE_L, 48)
ell(196, 386, 306, 500, fill=ORANGE)
ell(196, 386, 306, 500, outline=ORANGE_D, width=int(sc(4)))
for tx in (216, 248, 280):                     # toes
    ell(tx - 19, 362, tx + 19, 414, fill=ORANGE, outline=ORANGE_D, width=int(sc(4)))
ell(222, 424, 280, 478, fill=PINK)             # main pad
for tx in (216, 248, 280):
    ell(tx - 11, 378, tx + 11, 402, fill=PINK)
for _ in range(14):                            # flour on the raised paw
    x, y = rng.uniform(206, 296), rng.uniform(392, 486)
    r = rng.uniform(2, 4.5)
    ell(x - r, y - r, x + r, y + r, fill=(255, 255, 255, 180))


# ============================== work table ==============================
shadow(512, 986, 470, 30, 80)
# tabletop slab (open underneath so the stool and feet stay visible)
poly([(52, 706), (972, 706), (1002, 764), (22, 764)], fill=WOOD_L)
poly([(22, 764), (1002, 764), (1002, 806), (22, 806)], fill=WOOD)
line([(22, 764), (1002, 764)], WOOD_D, 5)
for gx in range(90, 1000, 130):                # wood grain on the front
    arc(gx - 44, 770, gx + 44, 800, 15, 165, (120, 74, 42, 140), 4)
# hanging plaque on the table front: the whole secret in two words
rrect(356, 766, 668, 804, 8, fill=WOOD_D, outline=GOLD, width=int(sc(3)))
text(512, 786, "SECRETLY OPEN", 24, CREAM, serif=True)
rect(64, 806, 108, 992, fill=WOOD_D)           # legs
rect(916, 806, 960, 992, fill=WOOD_D)
rect(64, 930, 960, 954, fill=(84, 50, 30))     # stretcher bar
# flour dusting all over the top, heavier where the work is
for _ in range(90):
    x = rng.gauss(520, 240)
    y = rng.uniform(712, 758)
    if 40 < x < 984:
        r = rng.uniform(3, 13)
        ell(x - r, y - r * 0.32, x + r, y + r * 0.32, fill=(255, 252, 244, 120))
poly(blob(560, 736, 210, 26, 0.12, seed=41), fill=(255, 252, 244, 165))

# tray of finished fish gingerbread (left) -- the secret product line
poly([(96, 724), (348, 724), (366, 758), (78, 758)], fill=(96, 100, 110))
poly([(104, 720), (340, 720), (352, 748), (92, 748)], fill=(140, 146, 158))
fish_cookie(168, 722, 0.92, angle=-0.14)
fish_cookie(268, 716, 0.92, angle=0.10, icing=(255, 214, 220))
fish_cookie(220, 742, 0.85, angle=0.34)
# mixing bowl with dough + wooden spoon (left-centre)
poly([(356, 690), (452, 690), (434, 742), (374, 742)], fill=RED)
poly([(356, 690), (452, 690), (446, 712), (362, 712)], fill=RED_D)
ell(362, 674, 446, 700, fill=(246, 224, 178))
line([(412, 686), (436, 652)], WOOD_L, 12)
ell(426, 636, 450, 662, fill=WOOD_L)
paw_print(404, 722, 0.62, CREAM, angle=-0.2)

# sheet of dough in front of the cat, fish shapes cut out of it
poly(blob(596, 730, 168, 34, 0.07, seed=43), fill=(248, 228, 182))
poly(blob(596, 726, 168, 34, 0.07, seed=43), outline=(222, 192, 140))
for fx, fa in [(512, -0.2), (612, 0.15)]:
    fish_cookie(fx, 728, 0.72, angle=fa, icing=(222, 192, 140))
# rolling pin, frozen mid-roll under the cat's other paw, ends clearly out
line([(532, 756), (762, 690)], (196, 140, 88), 38)
line([(532, 756), (762, 690)], (228, 178, 120), 24)
line([(500, 764), (538, 754)], WOOD_D, 16)     # handles
line([(756, 692), (792, 682)], WOOD_D, 16)
ell(486, 752, 512, 778, fill=WOOD_D)
ell(784, 670, 810, 696, fill=WOOD_D)

# right arm reaching down to the pin -- caught in the act of rolling
line([(606, 572), (668, 672)], ORANGE, 82)
line([(606, 572), (668, 672)], ORANGE_L, 54)
ell(622, 656, 714, 734, fill=ORANGE)           # paw draped over the pin
ell(622, 656, 714, 734, outline=ORANGE_D, width=int(sc(4)))
for tx in (644, 668, 692):                     # toes curling over the pin
    ell(tx - 14, 700, tx + 14, 738, fill=ORANGE, outline=ORANGE_D, width=int(sc(3)))
for _ in range(10):
    x, y = rng.uniform(634, 702), rng.uniform(666, 720)
    r = rng.uniform(1.6, 3.2)
    ell(x - r, y - r, x + r, y + r, fill=(255, 255, 255, 150))

# gingerbread house on the counter (right), iced roof, lit windows
shadow(862, 752, 96, 14, 70)
rect(796, 646, 928, 748, fill=GINGER)
poly([(782, 650), (862, 578), (942, 650)], fill=GINGER_D)
poly([(782, 650), (862, 578), (942, 650), (926, 650), (862, 594), (798, 650)], fill=CREAM)
for gx in range(806, 926, 30):                 # icing scallops on the roof edge
    arc(gx - 15, 632, gx + 15, 662, 0, 180, CREAM, 6)
rrect(842, 688, 882, 748, 16, fill=(110, 64, 34))          # door
ell(868, 716, 878, 726, fill=GOLD)
for wx in (808, 896):
    rrect(wx, 672, wx + 26, 700, 5, fill=GOLD, outline=CREAM, width=int(sc(3)))
    line([(wx + 13, 672), (wx + 13, 700)], CREAM, 4)
for cx_, cy_ in [(820, 716), (904, 716), (862, 640)]:      # gumdrops
    ell(cx_ - 9, cy_ - 9, cx_ + 9, cy_ + 9, fill=RED)
    ell(cx_ - 3, cy_ - 6, cx_ + 2, cy_ - 1, fill=(255, 255, 255, 200))
# service bell + plate of mince pies beside the house
ell(742, 722, 796, 752, fill=GOLD, outline=(190, 140, 40), width=int(sc(3)))
ell(762, 710, 776, 724, fill=(190, 140, 40))
line([(736, 752), (802, 752)], (150, 105, 30), 6)
# floury paw prints ON the counter -- he walks the worktop like a boss
paw_print(386, 752, 0.8, FLOUR, angle=0.5)
paw_print(452, 738, 0.8, FLOUR, angle=0.2)
paw_print(764, 740, 0.7, FLOUR, angle=-0.4)

# ---- under the table: stool, cat feet, evidence on the floor ----
shadow(468, 990, 190, 22, 90)
for lx in (376, 544):                          # stool legs + rungs
    line([(lx, 896), (lx - 26, 992)], WOOD_D, 20)
    line([(lx + 36, 896), (lx + 62, 992)], WOOD_D, 20)
line([(362, 950), (574, 950)], WOOD, 13)
ell(352, 862, 584, 912, fill=WOOD)             # round stool seat
ell(352, 862, 584, 900, fill=WOOD_L)
arc(352, 862, 584, 912, 10, 170, WOOD_D, 6)
poly([(430, 806), (506, 806), (492, 862), (444, 862)], fill=CREAM)  # apron hem
line([(444, 856), (492, 856)], RED, 6)
for fx in (414, 522):                          # legs + feet planted on the stool
    poly([(fx - 30, 800), (fx + 30, 800), (fx + 24, 868), (fx - 24, 868)], fill=ORANGE)
    ell(fx - 48, 848, fx + 54, 894, fill=ORANGE)
    ell(fx - 48, 848, fx + 54, 894, outline=ORANGE_D, width=int(sc(4)))
    for tx in (-26, 0, 26):                    # toes along the front edge
        ell(fx + tx - 15, 850, fx + tx + 15, 886, fill=ORANGE_L,
            outline=ORANGE_D, width=int(sc(3)))
        ell(fx + tx - 6, 872, fx + tx + 6, 884, fill=PINK)
# flour sack slumped by the left leg, scoop spilling
poly(blob(196, 916, 84, 78, 0.08, seed=51), fill=(232, 216, 182))
poly(blob(196, 862, 58, 30, 0.1, seed=52), fill=FLOUR)
rrect(140, 900, 252, 950, 10, outline=(196, 168, 124), width=int(sc(4)))
text(196, 926, "FLOUR", 24, (150, 116, 76))
poly(blob(292, 976, 62, 20, 0.15, seed=53), fill=(255, 252, 244, 220))
# crate of boxed mince pies ready for secret delivery (right)
rect(700, 884, 940, 990, fill=WOOD)
for cy in (884, 920, 956):
    line([(700, cy), (940, cy)], WOOD_D, 6)
for cx_ in (736, 820, 904):
    line([(cx_, 884), (cx_, 990)], WOOD_D, 6)
for bx in (724, 806, 868):
    rrect(bx, 836, bx + 64, 890, 8, fill=RED if bx != 806 else GREEN)
    line([(bx + 32, 836), (bx + 32, 890)], GOLD, 7)
    line([(bx, 863), (bx + 64, 863)], GOLD, 7)
    ell(bx + 22, 824, bx + 42, 842, fill=GOLD)
# trail of floury paw prints across the floor to the stool
text(820, 940, "MINCE PIES", 21, CREAM)
for i, (px, py, pa) in enumerate([(128, 972, 1.2), (212, 988, 1.0), (300, 972, 1.25),
                                  (380, 986, 1.05), (632, 978, -1.1), (706, 990, -1.3)]):
    paw_print(px, py, 0.85, (255, 250, 238, 185), angle=pa)
# scattered star sprinkles + a dropped fish cookie on the floor
fish_cookie(620, 972, 0.8, angle=0.5)
for _ in range(40):
    x, y = rng.uniform(30, 994), rng.uniform(724, 758)
    ell(x - 3, y - 3, x + 3, y + 3, fill=rng.choice([RED, GOLD, GREEN, PINK]))

# soft vignette to seat the scene (kept light so thumbnail stays bright)
vig = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
vd = ImageDraw.Draw(vig)
vd.ellipse([-130, -130, 642, 642], outline=(16, 10, 14, 120), width=150)
vig = vig.filter(ImageFilter.GaussianBlur(60)).resize((W, W), Image.BILINEAR)
img = Image.alpha_composite(img.convert("RGBA"), vig).convert("RGB")


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        out = os.path.join(out_dir, "entry.png")
    except Exception:
        out = "entry.png"
    final = img.resize((1024, 1024), Image.LANCZOS)
    final.save(out, "PNG", optimize=True)
    if os.path.getsize(out) > 1048576:         # gate: at most 1 MiB
        final.quantize(colors=256, method=Image.MEDIANCUT).save(out, "PNG", optimize=True)
    print(out, final.size, os.path.getsize(out))


if __name__ == "__main__":
    main()
