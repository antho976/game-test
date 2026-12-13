"""Draws everything printed in the basement on one sheet. All names are invented.
usage: python3 Art/Hide/make_labels.py      writes Art/Hide/Textures/T_HideLabel_D.png, places from labels.py"""
import math, pathlib, random, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from labels import REG
from handwriting import hand
S = 2048; rnd = random.Random(8); rng = np.random.default_rng(8); FONTS = HERE.parent / "Fonts"
def F(size, deco=False): return ImageFont.truetype(str(FONTS / ("Federo-Regular.ttf" if deco else "BarlowCondensed-Medium.ttf")), size)
sheet = Image.new("RGB", (S, S), (150, 135, 110)); SS = 2

class P:
    """One printed piece, drawn at twice its size."""
    def __init__(s, reg, bg): s.x, s.y, s.w, s.h = REG[reg]; s.im = Image.new("RGB", (s.w * SS, s.h * SS), bg); s.d = ImageDraw.Draw(s.im)
    def r(s, x1, y1, x2, y2, c, rad=0, o=None, w=1): s.d.rounded_rectangle([v * SS for v in (x1, y1, x2, y2)], rad * SS, fill=c, outline=o, width=w * SS)
    def t(s, x, y, text, size, c, anchor="la", deco=False, gap=0):
        f = F(size * SS, deco)
        if not gap: s.d.text((x * SS, y * SS), text, c, f, anchor); return
        w = sum(s.d.textlength(q, f) + gap * SS for q in text) - gap * SS; x0 = x * SS - (w / 2 if anchor[0] == "m" else w if anchor[0] == "r" else 0)
        for q in text: s.d.text((x0, y * SS), q, c, f, "l" + anchor[1]); x0 += s.d.textlength(q, f) + gap * SS
    def l(s, pts, c, w=1): s.d.line([(a * SS, b * SS) for a, b in pts], c, int(w * SS), "curve")
    def e(s, x, y, rx, ry, c, o=None, w=1): s.d.ellipse([v * SS for v in (x - rx, y - ry, x + rx, y + ry)], fill=c, outline=o, width=int(w * SS))
    def bars(s, x, y, w, h):
        s.r(x - 4, y - 4, x + w + 4, y + h + 14, (225, 220, 205)); u = x
        while u < x + w: k = rnd.choice((1, 1, 2, 3)); s.r(u, y, u + k, y + h, (25, 25, 25)); u += k + rnd.choice((1, 2, 2, 3))
        s.t(x + w / 2, y + h, "".join(str(rnd.randrange(10)) for _ in range(12)), 10, (25, 25, 25), "ma")
    def small(s, x, y, w, n, c, size=9, lead=11):
        words = "net weight keep dry store in a cool place batch see lid water salt sugar acid made for district supply do not heat unopened use within two days contents may settle".split()
        for i in range(n):
            q = ""
            while s.d.textlength(q + " x", F(size * SS)) < (w - 20) * SS: q += rnd.choice(words) + " "
            s.t(x, y + i * lead, q.strip(), size, c)
    def done(s, wear=.5, fold=0):
        """Age it: rubbed ink, dirt, scuffs, creases."""
        im = s.im.resize((s.w, s.h), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; h, w = s.h, s.w
        def cloud(n, k): return np.asarray(Image.fromarray((rng.random((max(2, h // n), max(2, w // n))) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
        c = cloud(90, 0) * .5 + cloud(30, 0) * .3 + cloud(9, 0) * .2; fine = cloud(3, 0) * .6 + rng.random((h, w)) * .4
        rub = np.clip((c * .65 + fine * .5 - (1 - .20 * wear) * .82) * 9, 0, 1)[..., None]; a = a * (1 - rub * .75) + np.array([.80, .76, .66]) * rub * .75
        a *= (1 - .30 * wear * np.clip(c * 1.7 - .55, 0, 1))[..., None] ; a *= np.array([1, .975, .90]) ** (.6 + wear)
        yy, xx = np.mgrid[0:h, 0:w]; edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); a *= (.72 + .28 * np.clip(edge / 14, 0, 1) ** .6)[..., None]
        sc = Image.new("L", (w, h)); d = ImageDraw.Draw(sc)
        for _ in range(int(40 * wear * w * h / 4e5)): x, y, t = rnd.random() * w, rnd.random() * h, rnd.gauss(.3, .7); q = rnd.expovariate(1 / 40); d.line([(x, y), (x + q * math.cos(t), y + q * math.sin(t))], rnd.randint(50, 190), 1)
        for k in range(fold): x = w * (k + 1) / (fold + 1) + rnd.uniform(-9, 9); d.line([(x, 0), (x + rnd.uniform(-5, 5), h)], 130, 2)
        m = np.asarray(sc.filter(ImageFilter.GaussianBlur(.5)), np.float32)[..., None] / 255; a = a * (1 - m * .6) + np.array([.78, .74, .65]) * m * .6
        sheet.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (s.x, s.y))

def tin(reg, bg, band, ink, name, sub, deco, art):
    p = P(reg, bg); w, h = p.w, p.h
    for k in range(2):
        o = k * w // 2; p.r(o, 0, o + w // 2, h, bg); p.r(o, 0, o + w // 2, 26, band); p.r(o, h - 34, o + w // 2, h, band); cx = o + w * .18
        art(p, cx, h * .66); p.t(cx, 78, name, 76, ink, "mm", deco, 3); p.t(cx, 132, sub, 22, ink, "mm", gap=2); p.t(cx, h - 17, "425 g    DISTRICT STORES HALDEN", 15, bg, "mm", gap=1)
        x = o + w * .365; p.r(x, 40, x + 118, 190, None, 3, ink, 1); p.t(x + 59, 46, "PER 100 g", 14, ink, "ma")
        for i, q in enumerate(("Energy 380 kJ", "Protein 5.2 g", "Fat 0.6 g", "Starch 14 g", "Salt 0.9 g")): p.t(x + 8, 70 + i * 21, q, 15, ink); p.l([(x + 6, 89 + i * 21), (x + 112, 89 + i * 21)], ink, .5)
        p.small(x, 202, 118, 5, ink); p.bars(x + 6, 280, 100, 50)
    p.done(.9)
def beans(p, x, y):
    p.e(x, y, 128, 74, (214, 196, 150)); 
    for _ in range(70): t, q = rnd.uniform(0, 6.28), rnd.random() ** .5; u, v = x + 108 * q * math.cos(t), y + 56 * q * math.sin(t); r = rnd.uniform(11, 15); c = rnd.choice(((150, 62, 34), (132, 50, 28), (170, 78, 44))); p.e(u, v, r, r * .62, c, (84, 30, 18), 1); p.e(u - 3, v - 3, 3, 1.6, (214, 140, 100))
def fish(p, x, y):
    for k in range(3):
        yy = y - 48 + k * 44; p.e(x, yy, 104, 17, (92, 112, 124), (30, 44, 54), 1.5); p.e(x, yy + 7, 92, 8, (196, 204, 200)); p.d.polygon([(a * SS, b * SS) for a, b in ((x + 94, yy), (x + 132, yy - 17), (x + 122, yy), (x + 132, yy + 17))], fill=(70, 90, 104)); p.e(x - 84, yy - 3, 4, 4, (20, 20, 20)); p.l([(x - 66, yy - 12), (x - 60, yy), (x - 66, yy + 12)], (30, 44, 54), 1.5)
def peach(p, x, y):
    for dx, dy, r in ((-62, 4, 50), (60, 0, 54), (0, 14, 56)):            # halves in syrup, seen from above
        p.e(x + dx, y + dy, r, r * .80, (226, 142, 46), (126, 62, 20), 2); p.e(x + dx - 3, y + dy - 4, r * .84, r * .62, (240, 172, 74)); p.e(x + dx, y + dy, r * .34, r * .25, (176, 78, 36), (126, 50, 22), 1.5); p.e(x + dx - r * .10, y + dy - r * .07, r * .13, r * .07, (214, 120, 64)); p.l([(x + dx - r * .62, y + dy - r * .22), (x + dx - r * .40, y + dy - r * .42), (x + dx - r * .08, y + dy - r * .48)], (252, 214, 140), 3)
tin("tinA", (222, 206, 164), (112, 34, 24), (74, 26, 18), "BEANS", "IN TOMATO SAUCE", False, beans); tin("tinB", (188, 200, 198), (26, 52, 70), (20, 40, 56), "Skarven", "SMOKED HERRING", True, fish); tin("tinC", (84, 106, 74), (196, 150, 58), (232, 218, 176), "Orrin", "PEACH HALVES", True, peach)

p = P("water", (204, 220, 224))
for k in range(2):
    o = k * 512; p.r(o, 0, o + 512, 34, (28, 78, 112)); p.r(o, 296, o + 512, 340, (28, 78, 112))
    for i in range(7): p.l([(o + x, 250 + i * 8 + 13 * math.sin(x / 46 + i * .8)) for x in range(0, 513, 8)], (120, 168, 188), 2.4)
    p.t(o + 200, 120, "NORRA", 108, (22, 62, 92), "mm", gap=6); p.t(o + 200, 190, "STILL WATER   2 LITRES", 24, (22, 62, 92), "mm", gap=2); p.small(o + 400, 52, 104, 8, (22, 62, 92)); p.bars(o + 402, 166, 88, 52); p.t(o + 200, 318, "BOTTLED IN HALDEN NORTH", 17, (204, 220, 224), "mm", gap=2)
p.done(.8)
p = P("ammo", (172, 148, 104)); p.r(14, 14, 498, 346, None, 0, (52, 40, 26), 3); p.r(14, 14, 498, 92, (52, 40, 26)); p.t(256, 53, "50 CARTRIDGES", 52, (186, 162, 116), "mm", gap=4); p.t(256, 178, "9 x 19", 112, (52, 40, 26), "mm", gap=3); p.t(256, 252, "BRASS CASE   115 GRAIN   FULL JACKET", 23, (52, 40, 26), "mm", gap=2); p.t(30, 322, "LOT 0417-B", 24, (120, 30, 20), "lm", gap=2); p.t(482, 322, "KEEP DRY", 24, (52, 40, 26), "rm", gap=2); p.done(.9)
p = P("ammoside", (172, 148, 104)); p.r(10, 10, 502, 190, None, 0, (52, 40, 26), 2); p.t(256, 84, "9 x 19   50 PCS", 64, (52, 40, 26), "mm", gap=3); p.t(256, 150, "LOT 0417-B", 28, (120, 30, 20), "mm", gap=3); p.done(.9)
p = P("plate", (60, 62, 52)); p.r(6, 6, 250, 154, None, 5, (190, 186, 160), 2); p.t(128, 34, "UNIT 5   SET 2", 24, (200, 196, 170), "mm", gap=1); p.l([(18, 54), (238, 54)], (190, 186, 160), 1)
for i, q in enumerate(("TYPE  R-22 / 4", "NO  118 0493", "7.2 V    2 W")): p.t(20, 64 + i * 27, q, 22, (200, 196, 170), gap=1)
p.done(.9)
p = P("dial", (222, 220, 206)); cx, cy = 128, 140; p.d.arc([(cx - 104) * SS, (cy - 104) * SS, (cx + 104) * SS, (cy + 104) * SS], 200, 340, (20, 20, 20), 3 * SS)
for i in range(13): t = math.radians(200 + 140 * i / 12); r0 = 88 if i % 3 else 78; p.l([(cx + r0 * math.cos(t), cy + r0 * math.sin(t)), (cx + 104 * math.cos(t), cy + 104 * math.sin(t))], (20, 20, 20), 2); (i % 3) or p.t(cx + 62 * math.cos(t), cy + 62 * math.sin(t), str(i * 25), 17, (20, 20, 20), "mm")
p.t(cx, cy - 26, "V", 26, (20, 20, 20), "mm"); p.l([(cx, cy), (cx + 92 * math.cos(math.radians(201)), cy + 92 * math.sin(math.radians(201)))], (170, 30, 20), 3); p.e(cx, cy, 9, 9, (20, 20, 20)); p.done(.6)
p = P("battery", (196, 172, 60)); p.r(0, 0, 512, 110, (28, 28, 26)); p.t(256, 56, "VOLTRAM", 84, (196, 172, 60), "mm", gap=8); p.t(150, 214, "12 V", 120, (28, 28, 26), "mm", gap=2); p.t(150, 296, "18 Ah  SEALED PACK", 26, (28, 28, 26), "mm", gap=1); p.r(300, 140, 486, 366, None, 4, (28, 28, 26), 3); p.t(393, 166, "WARNING", 34, (150, 30, 18), "mm", gap=2); p.small(312, 192, 166, 13, (28, 28, 26), 11, 13); p.t(20, 372, "CHARGE AT 2 A OR LESS", 24, (28, 28, 26), "lm", gap=2); p.done(1.0)
p = P("bandage", (176, 166, 132)); p.r(12, 12, 500, 388, None, 0, (60, 68, 52), 2); p.t(256, 80, "FIELD DRESSING", 62, (54, 62, 46), "mm", gap=3); p.t(256, 140, "STERILE   ONE   8 cm x 4 m", 28, (54, 62, 46), "mm", gap=2); p.l([(40, 172), (472, 172)], (54, 62, 46), 2)
for i, q in enumerate(("1  Tear here. Do not touch the pad.", "2  Pad on the wound. Press.", "3  Wind firmly. Tie beside, not over.")): p.t(40, 190 + i * 40, q, 28, (54, 62, 46))
p.t(40, 344, "STERILE UNLESS OPENED OR DAMAGED", 22, (120, 40, 26), "lm", gap=1); p.done(.8)

INK, RED = (24, 24, 26), (150, 26, 22); CR = (226, 216, 190)
def pip(p, x, y, r, s, c):
    if s == 0: p.d.polygon([(a * SS, b * SS) for a, b in ((x, y - r * 1.2), (x + r * .85, y), (x, y + r * 1.2), (x - r * .85, y))], fill=c)
    elif s == 1: p.e(x - r * .42, y - r * .3, r * .5, r * .5, c); p.e(x + r * .42, y - r * .3, r * .5, r * .5, c); p.d.polygon([(a * SS, b * SS) for a, b in ((x - r * .9, y - r * .08), (x + r * .9, y - r * .08), (x, y + r))], fill=c)
    elif s == 2: [p.e(x + dx * r, y + dy * r, r * .44, r * .44, c) for dx, dy in ((0, -.5), (-.48, .12), (.48, .12))]; p.d.polygon([(a * SS, b * SS) for a, b in ((x, y - r * .2), (x + r * .34, y + r), (x - r * .34, y + r))], fill=c)
    else: p.e(x - r * .42, y + r * .2, r * .48, r * .48, c); p.e(x + r * .42, y + r * .2, r * .48, r * .48, c); p.d.polygon([(a * SS, b * SS) for a, b in ((x - r * .88, y + r * .06), (x + r * .88, y + r * .06), (x, y - r))], fill=c); p.d.polygon([(a * SS, b * SS) for a, b in ((x, y), (x + r * .34, y + r), (x - r * .34, y + r))], fill=c)
LAY = {"A": [(0, 0)], "2": [(0, -1), (0, 1)], "3": [(0, -1), (0, 0), (0, 1)], "5": [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], "7": [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1), (0, -.5)], "9": [(-1, -1), (1, -1), (-1, -.34), (1, -.34), (-1, .34), (1, .34), (-1, 1), (1, 1), (0, 0)]}
for i, (v, s) in enumerate(((None, 0), ("K", 1), ("7", 3), ("Q", 2), ("9", 0), ("3", 1), ("A", 3), ("5", 2))):
    p = P(f"card{i}", CR); c = RED if s < 2 else INK
    if v is None:
        p.r(6, 6, 120, 174, (112, 34, 30), 4)
        for a in range(-200, 320, 11): p.l([(a, 6), (a + 168, 174)], (196, 160, 130), .8); p.l([(a + 168, 6), (a, 174)], (196, 160, 130), .8)
        p.r(0, 0, 126, 6, CR); p.r(0, 174, 126, 180, CR); p.r(0, 0, 6, 180, CR); p.r(120, 0, 126, 180, CR); p.e(63, 90, 22, 22, (112, 34, 30), (214, 190, 160), 2)
    else:
        p.t(13, 5, v, 27, c, "ma"); pip(p, 13, 44, 7, s, c); q = P(f"card{i}", CR); p.t(113, 175, v, 27, c, "ms"); pip(p, 113, 138, 7, s, c)
        if v in LAY: [pip(p, 63 + 25 * x, 90 + 54 * y, 22 if v == "A" else 11, s, c) for x, y in LAY[v]]
        else: p.r(28, 24, 98, 156, (216, 196, 148), 0, c, 1); p.e(63, 64, 17, 21, (236, 220, 190), c, 1.5); p.d.polygon([(a * SS, b * SS) for a, b in ((44, 48), (44, 30), (54, 40), (63, 26), (72, 40), (82, 30), (82, 48))], fill=(190, 140, 40)); p.d.polygon([(a * SS, b * SS) for a, b in ((63, 86), (97, 156), (29, 156))], fill=c); [p.l([(63 + k * 8, 96 + abs(k) * 14), (63 + k * 11, 154)], (216, 196, 148), 2) for k in (-2, -1, 0, 1, 2)]
    p.done(.45)

def cover(i, bg, ink, title, author, art):
    p = P(f"cover{i}", bg); art(p); y = 44
    for q in title: p.t(150, y, q, 50, ink, "mm", True); y += 48
    p.t(150, 416, author, 22, ink, "mm", gap=2); p.l([(6, 0), (6, 440)], tuple(int(v * .7) for v in bg), 2); p.done(1.25)
    p = P(f"spine{i}", bg); im = Image.new("RGB", (440 * SS, 60 * SS), bg); d = ImageDraw.Draw(im); d.text((24 * SS, 30 * SS), " ".join(title), ink, F(32 * SS, True), "lm"); d.text((420 * SS, 30 * SS), author.split()[-1], ink, F(20 * SS), "rm"); p.im = im.rotate(-90, expand=True); p.done(1.0)
def sea(p): [p.l([(x, 250 + i * 15 + (14 - i) * math.sin(x / (22 + i * 4) + i)) for x in range(0, 301, 5)], (206, 198, 170), 2) for i in range(9)]; p.e(212, 196, 34, 34, (206, 120, 52))
def house(p): p.d.polygon([(a * SS, b * SS) for a, b in ((60, 380), (60, 250), (150, 180), (240, 250), (240, 380))], fill=(34, 34, 32)); p.r(134, 300, 166, 380, (214, 170, 70)); p.r(84, 270, 112, 300, (214, 170, 70))
def engine(p): [p.e(150, 270, r, r, None, (40, 36, 30), 3) for r in (30, 52, 84)]; [p.l([(150 + 52 * math.cos(t), 270 + 52 * math.sin(t)), (150 + 96 * math.cos(t), 270 + 96 * math.sin(t))], (40, 36, 30), 9) for t in [k * math.pi / 6 for k in range(12)]]
def birch(p): [(p.r(x, 130, x + 13, 400, (222, 218, 204)), [p.l([(x, y), (x + rnd.randint(5, 12), y)], (40, 40, 40), 2) for y in range(140, 396, rnd.randint(15, 26))]) for x in (44, 86, 121, 170, 205, 246)]
cover(0, (32, 60, 74), (226, 214, 180), ("The Long", "Quay"), "ANSELM ROTH", sea); cover(1, (150, 52, 34), (236, 222, 188), ("A House", "in Winter"), "I. VESTERGAARD", house); cover(2, (190, 168, 110), (40, 36, 30), ("Small Engines", "and Pumps"), "REPAIR AND CARE", engine); cover(3, (74, 88, 66), (232, 224, 200), ("What the", "Birches Knew"), "MARIT OLDE", birch)

for q in ("cover4", "spine4"): P(q, (74, 88, 66)).done(1.0)
p = P("carton", (148, 108, 68)); c = (66, 42, 26); p.t(320, 92, "HALDEN PROVISIONS", 62, c, "mm", gap=4); p.t(320, 152, "24 x 425 g", 44, c, "mm", gap=3); p.l([(40, 186), (600, 186)], c, 3); p.t(44, 206, "THIS WAY UP", 34, c, gap=3); p.t(44, 248, "STORE BELOW 25", 28, c, gap=3)
for x in (500, 556): p.d.polygon([(a * SS, b * SS) for a, b in ((x, 204), (x + 22, 232), (x + 9, 232), (x + 9, 272), (x - 9, 272), (x - 9, 232), (x - 22, 232))], fill=c)
p.done(1.1)
p = P("genplate", (196, 198, 194)); p.r(6, 6, 374, 194, None, 4, (30, 30, 30), 2); p.t(190, 38, "TORVIK  2200", 44, (150, 34, 22), "mm", gap=3); p.l([(16, 64), (364, 64)], (30, 30, 30), 2)
for i, q in enumerate(("230 V  50 Hz      2.0 kW", "FUEL 3.6 l      OIL 0.6 l", "NEVER RUN INDOORS")): p.t(190, 88 + i * 38, q, 30 if i < 2 else 34, (30, 30, 30) if i < 2 else (150, 34, 22), "mm", gap=2)
p.done(.8)

# ---- by hand
if __name__ == "__main__":
    p = P("rota", (214, 204, 176)); B, R_ = (34, 40, 66), (140, 30, 24)
    for i in range(17): p.l([(0, 92 + i * 40), (590, 92 + i * 40)], (150, 168, 180), 1)
    p.l([(84, 0), (84, 750)], (190, 110, 100), 1.2)
    rows = [("DOOR", R_, 46, 30), ("MON  BRIGGS", B, 34, 104), ("TUE  ELIAS", B, 34, 144), ("WED  K.", B, 34, 184), ("THU  J.", B, 34, 224), ("FRI  BRIGGS", B, 34, 264), ("SAT  ELIAS", B, 34, 304), ("WATER  4 CANS", B, 34, 384), ("3", B, 34, 424), ("2 + HALF", B, 34, 464), ("KNOCK 2 - 1 - 2", R_, 42, 554), ("NO LIGHT AFTER 9", B, 36, 634)]
    for q, c, s, y in rows: hand(p.im, (104 if s < 46 else 190) * SS, (y + 6) * SS, q, s * .74 * SS, c, w=2.6 * SS)
    for y in (404, 444): p.l([(100, y + 2), (300, y - 4)], B, 2.5)
    for y in (124, 164, 204, 244, 284): p.l([(470, y - 6), (480, y + 6), (500, y - 22)], R_, 2.6)
    p.done(.7, 1)
    # A picture cut from a magazine: a lake, hills, nobody in it.
    p = P("photo", (226, 222, 210)); w, h = 390 * SS, 300 * SS; a = np.zeros((h, w, 3), np.float32); yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]; a[:] = np.array([.64, .72, .74]) * (1 - yy[..., None] * .2) + np.array([.12, .08, .0]) * yy[..., None]
    def ridge(b, amp, sd): q = np.random.default_rng(sd); return b + amp * sum(np.sin(xx * f * 6.28 + q.random() * 6) / f for f in (1.3, 2.9, 5.1, 11, 23))
    for b, amp, c, sd in ((.40, .05, (.46, .55, .58), 1), (.46, .06, (.33, .42, .43), 2), (.53, .04, (.20, .28, .25), 3)): a[yy > ridge(b, amp, sd)] = c
    lake = yy > .58; a[lake] = np.stack([.50 + .05 * np.sin(yy * 900 + 6 * np.sin(xx * 19))] * 3, -1)[lake] * np.array([.9, 1.02, 1.05]); sh = yy > ridge(.86, .05, 5); a[sh] = (.24, .23, .14); img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)); p.im.paste(img, (0, 0)); p.r(0, 262, 390, 300, (226, 222, 210)); p.t(14, 281, "Lake Orrin, seen from the west shore", 20, (40, 40, 40), "lm"); p.done(.9, 1)
    sheet.save(HERE / "Textures" / "T_HideLabel_D.png"); print("labels")
