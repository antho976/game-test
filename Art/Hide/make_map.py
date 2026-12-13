"""Draws the wall map: a printed street map of Halden, and three years of looking for somebody on top of it.
usage: python3 Art/Hide/make_map.py      writes Art/Hide/Textures/T_HideMap_D.png (2048 x 1434)"""
import math, pathlib, random, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import handwriting
W, H, S = 2048, 1434, 2
rnd, rng = random.Random(31), np.random.default_rng(31); handwriting.rnd.seed(5)
FONTS = HERE.parent / "Fonts"
F = lambda s, deco=False: ImageFont.truetype(str(FONTS / ("Federo-Regular.ttf" if deco else "BarlowCondensed-Medium.ttf")), int(s * S))
PAPER, LAND, BLOCK, ROAD, MAIN, SEA, SHORE, GREEN, INK = (231, 222, 198), (222, 209, 180), (208, 190, 158), (245, 239, 222), (238, 196, 104), (160, 190, 196), (92, 128, 140), (172, 186, 138), (58, 50, 44)
M = 58                                                       # margin
im = Image.new("RGB", (W * S, H * S), LAND); d = ImageDraw.Draw(im)
P = lambda pts: [(x * S, y * S) for x, y in pts]
def line(pts, c, w, dr=None): (dr or d).line(P(pts), c, max(1, int(round(w * S))), "curve"); r = w * S / 2; [(dr or d).ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=c) for x, y in (pts[0], pts[-1])] if w > 3 else None
def spline(q, n=24):
    out = []
    for i in range(len(q) - 1):
        a, b, c, e = q[max(0, i - 1)], q[i], q[i + 1], q[min(len(q) - 1, i + 2)]
        for k in range(n): t = k / n; out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - e[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + e[j]) * t ** 3) for j in (0, 1)))
    return out + [q[-1]]

# ---- water: the river Orr comes down from the north and opens into the harbour in the south-west
RIVER = spline([(1290, -20), (1262, 90), (1180, 205), (1196, 330), (1120, 455), (962, 548), (880, 660), (842, 790), (760, 900), (640, 980)]); width = lambda t: 26 + 34 * t * t + 8 * math.sin(t * 17)
COAST = spline([(-20, 640), (120, 676), (236, 780), (330, 860), (470, 900), (600, 930), (700, 1000), (812, 1010), (905, 1074), (1010, 1120), (1130, 1206), (1300, 1262), (1500, 1300), (1640, 1460)])
wm = Image.new("L", (W, H)); wd = ImageDraw.Draw(wm)
n = len(RIVER)
for i in range(n): x, y = RIVER[i]; r = width(i / n); wd.ellipse((x - r, y - r, x + r, y + r), fill=255)
wd.polygon(COAST + [(1640, H + 30), (-30, H + 30)], fill=255)
land = ImageDraw.Draw(wm)
for (x, y, a, l, w_) in ((330, 872, 62, 210, 26), (400, 890, 62, 250, 24), (474, 906, 62, 230, 28), (552, 922, 62, 190, 22), (900, 1080, 100, 170, 30), (985, 1112, 100, 190, 26), (1080, 1176, 100, 130, 26), (180, 740, 48, 150, 20)):
    t = math.radians(a); u, v = math.cos(t), math.sin(t); land.polygon([(x - v * w_ / 2, y + u * w_ / 2), (x + v * w_ / 2, y - u * w_ / 2), (x + u * l + v * w_ / 2, y + v * l - u * w_ / 2), (x + u * l - v * w_ / 2, y + v * l + u * w_ / 2)], fill=0)
land.polygon([(240, 1088), (320, 1036), (440, 1062), (500, 1124), (430, 1190), (300, 1176)], fill=0)      # an island
land.ellipse((1140, 236, 1196, 300), fill=0)
water = np.asarray(wm) > 127

# ---- districts, each with its own grid
D = [("VESTERHAVN", 150, 470, 12, 44, 30), ("SKANSEN", 190, 190, -8, 52, 36), ("ORRGATE", 470, 330, 22, 40, 28), ("KVARNBY", 520, 110, 4, 56, 34), ("OLD TOWN", 620, 640, 31, 27, 22), ("ROPEWALK", 400, 700, 18, 36, 26), ("NORRA BANK", 900, 190, -14, 46, 30), ("CATHEDRAL", 830, 420, -4, 38, 30),
     ("VENNHOLM", 1480, 150, 16, 46, 32), ("BRICKFIELDS", 1330, 520, 27, 42, 30), ("TELEGRAPH HILL", 1080, 760, 8, 38, 30), ("SOUTH QUAY", 1060, 990, 31, 40, 28), ("AMBERLEY", 1780, 380, -6, 54, 36), ("LINDEN PARK", 1640, 720, 12, 50, 34), ("TOWERS EAST", 1420, 880, -18, 62, 46), ("GLASSWORKS", 1400, 1120, 14, 46, 32), ("FERRY END", 1800, 1060, 3, 52, 36), ("ISLAND", 372, 1120, 12, 30, 24)]
def noise(cell, seed):
    q = np.random.default_rng(seed).random((H // cell + 3, W // cell + 3)); return np.asarray(Image.fromarray((q * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255 - .5
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); wx, wy = xx + 70 * noise(150, 1) + 24 * noise(50, 2), yy + 70 * noise(150, 3) + 24 * noise(50, 4)
side = np.zeros((H, W), np.float32)
dist = np.stack([np.hypot(wx - q[1], wy - q[2]) for q in D]); ID = dist.argmin(0); ID[water] = -1; s2 = np.sort(dist, 0); border = (s2[1] - s2[0]) < 7
at = lambda x, y: ID[int(y), int(x)] if 0 <= x < W and 0 <= y < H else -1

col = np.zeros((H, W, 3), np.uint8); col[:] = LAND; big = np.asarray(Image.fromarray(col).resize((W * S, H * S)))
im = Image.fromarray(big.copy()); d = ImageDraw.Draw(im); SEG = []                                         # (district, a, b)
for k, (name, cx, cy, ang, bw, bh) in enumerate(D):
    t = math.radians(ang); u, v = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t)); R = 46
    cell = lambda i, j: (cx + u[0] * i * bw + v[0] * j * bh, cy + u[1] * i * bw + v[1] * j * bh)
    for i in range(-R, R):
        for j in range(-R, R):                               # blocks, some split, some built up darker
            c = cell(i + .5, j + .5)
            if at(*c) != k: continue
            q = [cell(i + .08, j + .12), cell(i + .92, j + .12), cell(i + .92, j + .88), cell(i + .08, j + .88)]; r = rnd.random()
            if sum(at(*p) == k for p in q) < 3: continue
            park = r < (.10 if "PARK" in name else .016); f = GREEN if park else (186, 158, 128) if r > .965 else tuple(int(c_ + rnd.uniform(-7, 7)) for c_ in BLOCK); d.polygon(P(q), fill=f, outline=(176, 158, 130))
            if not park and r < .55: m = rnd.uniform(.3, .7); d.line(P([cell(i + m, j + .12), cell(i + m, j + .88)]), (190, 172, 142), S)
    for fam, (A, B, step, other) in enumerate(((u, v, bh, bw), (v, u, bw, bh))):
        for j in range(-R, R + 1):
            o = (cx + B[0] * j * step, cy + B[1] * j * step); run = []
            for i in range(-int(1500 / other), int(1500 / other)):
                a, b = (o[0] + A[0] * i * other, o[1] + A[1] * i * other), (o[0] + A[0] * (i + 1) * other, o[1] + A[1] * (i + 1) * other); mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if at(*mid) == k and (at(*a) == k or at(*b) == k) and rnd.random() > .045: SEG.append((k, a, b, (fam, j)))
for w, c in ((5.2, (176, 160, 134)), (3.7, ROAD)):
    for k, a, b, _ in SEG: line([a, b], c, w)
# Parks on purpose, then main roads: along the borders of districts and out of town.
for cx, cy, rx, ry in ((1700, 705, 92, 60), (300, 330, 40, 52), (1010, 300, 34, 46), (1560, 300, 60, 34)): q = [(cx + rx * math.cos(t) * (1 + .12 * math.sin(3 * t + cx)), cy + ry * math.sin(t) * (1 + .1 * math.cos(2 * t))) for t in [i * .2 for i in range(32)]]; d.polygon(P(q), fill=GREEN, outline=(140, 156, 110)); line(spline([q[3], (cx, cy), q[19]]), (226, 222, 190), 2); line(spline([q[10], (cx + 9, cy - 6), q[27]]), (226, 222, 190), 2); [d.ellipse((x * S - 5, y * S - 5, x * S + 5, y * S + 5), fill=(146, 164, 114)) for x, y in [(cx + rnd.gauss(0, rx * .4), cy + rnd.gauss(0, ry * .4)) for _ in range(46)]]
MAINS = [[(-20, 330), (190, 352), (420, 470), (560, 520), (760, 505), (930, 470), (1120, 560), (1330, 660), (1560, 600), (1800, 560), (2080, 540)], [(560, -20), (600, 150), (690, 300), (760, 505), (740, 640), (690, 790), (660, 900)], [(1720, -20), (1640, 180), (1540, 420), (1560, 600), (1500, 800), (1560, 980), (1640, 1160), (1760, 1460)], [(1120, 560), (1180, 760), (1210, 930), (1180, 1150)], [(-20, 92), (260, 60), (600, 150), (820, 92), (1060, 70), (1270, 62), (1480, 40), (1640, 180), (1840, 190), (2080, 160)], [(1210, 930), (1500, 800), (1800, 860), (2080, 900)], [(190, 352), (240, 560), (330, 760), (420, 860)], [(930, 470), (1000, 330), (1060, 70)], [(1330, 660), (1400, 420), (1420, 250), (1480, 40)]]; MR = [spline(q) for q in MAINS]
for w, c in ((11.5, (150, 112, 62)), (9, MAIN)):
    for q in MR: line(q, c, w)
# Water goes over it all; bridges go over the water.
wmB = wm.resize((W * S, H * S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: 255 if v > 127 else 0); sea = Image.new("RGB", im.size, SEA); sd = ImageDraw.Draw(sea)
for r, c in ((26, (168, 197, 202)), (16, (176, 203, 207)), (8, (184, 208, 211))): edge = ImageChops.subtract(wmB, wm.resize((W, H)).filter(ImageFilter.MinFilter(r // 2 * 2 + 1)).resize(im.size)); sea.paste(c, None, edge)
im.paste(sea, None, wmB); rim = ImageChops.subtract(wmB.filter(ImageFilter.MaxFilter(5)), wmB); im.paste(SHORE, None, rim); d = ImageDraw.Draw(im)
for i in range(0, 14): y = 1010 + i * 34; line([(40 + i * 12, y + 20), (90 + i * 12, y + 14), (150 + i * 12, y + 20)], (134, 168, 176), 1.2) if water[min(H - 1, y + 20), 95 + i * 12] else None
for q in ([(884, 486), (905, 478), (960, 466)], ):
    pass
def bridge(a, b, w=10): line([a, b], (90, 74, 52), w + 4); line([a, b], MAIN, w)
for q in MR:
    run = []
    for p in q + [(-99, -99)]:
        if 0 < p[0] < W and 0 < p[1] < H and water[int(p[1]), int(p[0])]: run.append(p)
        else:
            if 2 < len(run) < 40: i0 = q.index(run[0]); line(q[max(0, i0 - 2):i0 + len(run) + 2], (90, 74, 52), 14); line(q[max(0, i0 - 2):i0 + len(run) + 2], MAIN, 9.5)
            run = []
for a, b in (((1128, 250), (1228, 268)), ((868, 560), (948, 610)), ((800, 700), (904, 736)), ((734, 846), (850, 890))): bridge(a, b, 6)
# Railway: two lines into one terminus, one to the docks.
def rail(q): line(q, (70, 62, 56), 5.4); L_ = 0; seg = []; on = True; last = q[0]; [None for _ in ()]; acc = [q[0]]
def rail(q):
    line(q, (70, 62, 56), 5.4); run, on, cur = 0.0, True, [q[0]]
    for a, b in zip(q, q[1:]):
        run += math.dist(a, b); cur.append(b)
        if run > 13: (line(cur, (236, 230, 214), 3.0) if on else None); on, run, cur = not on, 0.0, [b]
for q in ([(2080, 660), (1860, 640), (1660, 560), (1470, 540), (1290, 590), (1150, 640), (1010, 660)], [(1010, 660), (1140, 690), (1290, 780), (1350, 960), (1330, 1100), (1420, 1230), (1600, 1260), (2080, 1250)], [(690, -20), (740, 130), (850, 290), (960, 400), (1030, 480), (1060, 560), (1010, 660)], [(-20, 250), (130, 290), (280, 420), (300, 600), (290, 740), (350, 846)]): rail(spline(q))
for x, y, a, nme in ((1010, 660, 18, "HALDEN CENTRAL"), (1470, 540, 8, "BRICKFIELDS"), (1335, 1040, 88, "GLASSWORKS"), (850, 290, 52, "NORRA"), (285, 500, 80, "VESTER")):
    t = math.radians(a); u, v = math.cos(t), math.sin(t); l, w_ = (34, 12) if "CENTRAL" in nme else (16, 7); d.polygon(P([(x - u * l + v * w_, y - v * l - u * w_), (x + u * l + v * w_, y + v * l - u * w_), (x + u * l - v * w_, y + v * l + u * w_), (x - u * l - v * w_, y - v * l + u * w_)]), fill=(150, 44, 36), outline=(60, 24, 20)); d.text(((x + 16) * S, (y + 12) * S), nme, (90, 26, 22), F(13))
# Landmarks.
for x, y, k in ((820, 400, "+"), (1080, 770, "o"), (640, 660, "+"), (1450, 890, "o"), (520, 300, "o"), (1790, 400, "+"), (1640, 1090, "o")): d.ellipse(((x - 8) * S, (y - 8) * S, (x + 8) * S, (y + 8) * S), fill=(120, 40, 34)); d.text((x * S, y * S), k, (240, 230, 210), F(17), "mm")

# ---- lettering
def along(text, x, y, ang, size, c, halo=True, gap=0, deco=False):
    f = F(size, deco); ws = [d.textlength(q, f) + gap * S for q in text]; w = int(sum(ws)) + 20; t = Image.new("L", (w, int(size * S * 1.7))); td = ImageDraw.Draw(t); x0 = 10
    for q, k in zip(text, ws): td.text((x0, t.height / 2), q, 255, f, "lm"); x0 += k
    h = t.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)); t, h = (q.rotate(-ang, expand=True, resample=Image.BICUBIC) for q in (t, h)); pos = (int(x * S - t.width / 2), int(y * S - t.height / 2))
    if halo: im.paste((240, 231, 208), pos, h)
    im.paste(c, pos, t)
ST = "Anker Bell Canal Dock Elm Fisher Gallow Harrow Iron Juniper King Lantern Mill Netmaker Orchard Pilot Quarry Rope Salt Tanner Union Vinter Weaver York Ash Birch Copper Drift Ember Foundry Glass Hook Kiln Ladder Mason North Oak Pepper Reed Smith Tower Wharf".split(); KIND = ["St", "St", "Row", "Lane", "St", "Way"]; used = {}
for k, a, b, key in SEG:
    if (k, key) in used or rnd.random() > .05: continue
    used[(k, key)] = 1; ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); ang = ang + 180 if ang < -90 else ang - 180 if ang > 90 else ang; x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; along(rnd.choice(ST) + " " + rnd.choice(KIND), x, y, ang, 9.5, (74, 64, 56))
for q, nme, i in ((MR[0], "Harbour Road", 60), (MR[0], "Great East Road", 190), (MR[1], "Cathedral Avenue", 40), (MR[2], "Amberley Road", 50), (MR[2], "Ferry Road", 130), (MR[4], "Northern Ring", 70), (MR[5], "Towers Way", 36), (MR[3], "Telegraph Avenue", 30), (MR[8], "Vennholm Road", 40)):
    a, b = q[i - 4], q[i + 4]; ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); ang = ang + 180 if ang < -90 else ang - 180 if ang > 90 else ang; along(nme, *q[i], ang, 12.5, (84, 48, 22), halo=False)
for nme, cx, cy, *_ in D:
    cy += {"SOUTH QUAY": 20, "OLD TOWN": 10}.get(nme, 0); along(nme, cx + (30 if nme == "VESTERHAVN" else 0), cy, 0, 25 if len(nme) < 12 else 22, (98, 44, 36), gap=5)
along("RIVER ORR", 1192, 152, 118, 17, (52, 92, 110), False, 5); along("ORR", 905, 596, -44, 15, (52, 92, 110), False, 6); along("HALDEN HARBOUR", 640, 1120, 16, 34, (64, 104, 120), False, 12); along("Outer Basin", 220, 960, 34, 18, (64, 104, 120), False, 3); along("Ferry to Orrin", 760, 1270, 10, 15, (64, 104, 120), False, 2); line(spline([(880, 1090), (800, 1230), (620, 1320), (380, 1440)]), (92, 128, 140), 1.4)
# Sheet edge: frame, grid, title.
for i in range(1, 12): x = M + (W - 2 * M) * i / 12; line([(x, M), (x, H - M)], (140, 120, 120), .6)
for j in range(1, 8): y = M + (H - 2 * M) * j / 8; line([(M, y), (W - M, y)], (140, 120, 120), .6)
for q in ((0, 0, W, M), (0, H - M, W, H), (0, 0, M, H), (W - M, 0, W, H)): d.rectangle([v * S for v in q], fill=PAPER)
d.rectangle((M * S, M * S, (W - M) * S, (H - M) * S), outline=INK, width=3 * S); d.rectangle(((M - 9) * S, (M - 9) * S, (W - M + 9) * S, (H - M + 9) * S), outline=INK, width=S)
for i in range(12): [d.text(((M + (W - 2 * M) * (i + .5) / 12) * S, y * S), str(i + 1), INK, F(24), "mm") for y in (M / 2 - 4, H - M / 2 + 4)]
for j in range(8): [d.text((x * S, (M + (H - 2 * M) * (j + .5) / 8) * S), "ABCDEFGH"[j], INK, F(24), "mm") for x in (M / 2 - 4, W - M / 2 + 4)]
bx, by = 84, 1222; d.rectangle([v * S for v in (bx, by, bx + 480, by + 134)], fill=PAPER, outline=INK, width=2 * S); d.text(((bx + 20) * S, (by + 44) * S), "HALDEN", (98, 34, 28), F(66, True), "lm"); d.text(((bx + 290) * S, (by + 30) * S), "CITY AND HARBOUR", INK, F(23), "lm"); d.text(((bx + 290) * S, (by + 57) * S), "1 : 20 000   Sheet 1", INK, F(18), "lm")
for k in range(6): d.rectangle([v * S for v in (bx + 22 + k * 58, by + 98, bx + 22 + (k + 1) * 58, by + 106)], fill=INK if k % 2 == 0 else PAPER, outline=INK); d.text(((bx + 22 + k * 58) * S, (by + 119) * S), str(k * 250) if k else "0 m", INK, F(13), "mm")
cx, cy = 1930, 1298; d.polygon(P([(cx, cy - 46), (cx + 12, cy + 18), (cx, cy + 8), (cx - 12, cy + 18)]), fill=INK); d.text((cx * S, (cy - 60) * S), "N", INK, F(24, True), "mm")

# ================================================================ by hand
def mark(pts, c, w, dr, jit=1.1):
    q = []
    for a, b in zip(pts, pts[1:]): n_ = max(2, int(math.dist(a, b) / 14)); q += [(a[0] + (b[0] - a[0]) * i / n_ + rnd.gauss(0, jit), a[1] + (b[1] - a[1]) * i / n_ + rnd.gauss(0, jit)) for i in range(n_)]
    q.append(pts[-1]); dr.line(P(q), c, max(1, int(w * S * rnd.uniform(.8, 1.2))), "curve")
RED_, BLK = Image.new("L", im.size), Image.new("L", im.size); rd, bd = ImageDraw.Draw(RED_), ImageDraw.Draw(BLK)
free = lambda x, y: ((x - 1440) / 265) ** 2 + ((y - 165) / 175) ** 2 < 1 and x > 1235                      # north by the river: nothing here yet
FREE = "VENNHOLM"; HATCH = {"OLD TOWN": ("r", 52, 15), "SKANSEN": ("b", -40, 17), "SOUTH QUAY": ("r", -48, 14), "GLASSWORKS": ("b", 38, 16), "CATHEDRAL": ("r", -35, 16)}
def hatch(k, c, ang, gap):
    t = math.radians(ang); u, v = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t)); _, cx, cy, *_r = D[k]
    for j in range(-40, 41):
        run = []
        for i in range(-130, 131):
            x, y = cx + v[0] * j * gap + u[0] * i * 5 + 3 * math.sin(i * .05 + j), cy + v[1] * j * gap + u[1] * i * 5
            if at(x, y) == k and M + 4 < x < W - M - 4 and M + 4 < y < H - M - 4 and not free(x, y): run.append((x, y))
            elif run:
                if len(run) > 4: mark([run[0], run[len(run) // 2], run[-1]], rnd.randint(150, 225), 2.3, rd if c == "r" else bd, 1.6)
                run = []
        if len(run) > 4: mark([run[0], run[-1]], 200, 2.3, rd if c == "r" else bd, 1.6)
for k, q in enumerate(D):
    if q[0] in HATCH: hatch(k, *HATCH[q[0]])
done_ = 0; ticks = []
share = {"VESTERHAVN": .88, "ORRGATE": .92, "KVARNBY": .85, "ROPEWALK": .9, "NORRA BANK": .84, "BRICKFIELDS": .88, "TELEGRAPH HILL": .93, "AMBERLEY": .62, "LINDEN PARK": .72, "TOWERS EAST": .78, "FERRY END": .55, "ISLAND": .9, FREE: .0}
streets = {}
for k, a, b, key in SEG: streets.setdefault((k, key), []).append((a, b))
for (k, key), ss_ in streets.items():
    nme = D[k][0]; p = share.get(nme, 0)
    if rnd.random() > p: continue
    i0, i1 = sorted((rnd.randrange(len(ss_)), rnd.randrange(len(ss_)))); i0 = 0 if rnd.random() < .75 else i0; i1 = len(ss_) - 1 if rnd.random() < .75 else i1; run = [ss_[i0]]; chunks = []
    for q in ss_[i0 + 1:i1 + 1]:
        if math.dist(q[0], run[-1][1]) < 2: run.append(q)
        else: chunks.append(run); run = [q]
    chunks.append(run); red = rnd.random() < .60
    for run in chunks:
        a, b = run[0][0], run[-1][1]; mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if any(free(*q) for q in (a, b, mid)) or not all(M < q[0] < W - M and M < q[1] < H - M for q in (a, b)): continue
        dr = rd if red else bd; l = math.dist(a, b); u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); e = rnd.uniform(-3, 6)
        if rnd.random() < .72: mark([(a[0] - u[0] * e, a[1] - u[1] * e), (b[0] + u[0] * e, b[1] + u[1] * e)], rnd.randint(195, 250), rnd.uniform(2.4, 3.6), dr, .9); done_ += len(run)
        else:
            for q in run: x, y = (q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2; r = rnd.uniform(5.5, 8); t = rnd.uniform(.5, 1.0); [mark([(x - r * math.cos(t * s), y - r * math.sin(t * s)), (x + r * math.cos(t * s), y + r * math.sin(t * s))], rnd.randint(190, 245), 2.2, dr, .5) for s in (1, -1)]; done_ += 1
        if rnd.random() < .13: ticks.append(mid)
print(done_, "street pieces crossed out of", len(SEG))
def write(x, y, text, size, red=True, w=2.4, ang=0):
    t = Image.new("L", (int(len(text) * size * 1.3 * S) + 80, int(size * 2.2 * S))); handwriting.hand(t, 30, size * .5 * S, text, size * S, 245, w=w * S); bb = t.getbbox(); t = t.crop(bb).rotate(ang, expand=True, resample=Image.BICUBIC); L_ = RED_ if red else BLK; L_.paste(255, (int(x * S), int(y * S)), t)
def ring(cx, cy, rx, ry, red=True, w=3.0, turns=1.15): q = [(cx + rx * (1 + .03 * t) * math.cos(t), cy + ry * (1 + .03 * t) * math.sin(t)) for t in [i * .2 - 1 for i in range(int(turns * 31.4))]]; (rd if red else bd).line(P(q), 235, int(w * S), "curve")
for x, y, t, s, r, a in ((560, 560, "BURNT", 44, True, 8), (120, 120, "EMPTY", 46, False, -4), (1034, 1040, "FLOODED", 30, False, -12), (1330, 1150, "BURNT", 38, False, 5), (760, 350, "NOT HERE", 34, True, 6), (1010, 820, "3 DAYS", 34, True, -5), (1150, 862, "NOTHING", 24, False, 3), (350, 372, "NOT HERE", 30, False, -7), (130, 560, "2 DAYS", 28, True, 4), (1270, 432, "EMPTY", 36, True, 9), (1560, 800, "ASK AGAIN", 26, False, -4), (1690, 468, "3 DAYS", 28, True, 3),
                         (1330, 916, "LIFTS DEAD. STAIRS 40+", 21, False, 2), (1680, 990, "NO WAY THROUGH", 25, True, -6), (430, 205, "NOT HERE", 27, True, 5), (820, 110, "GONE WHEN WE CAME", 20, False, -3), (312, 1076, "EMPTY", 25, False, 4), (430, 762, "HERE IN MARCH?", 20, True, -8), (1180, 648, "SHOTS", 25, False, 6), (1800, 250, "?", 54, True, 0)): write(x, y, t, s, r, 3.4 if s > 32 else 2.5, a)
for _ in range(74):
    x, y = rnd.uniform(90, W - 110), rnd.uniform(90, H - 110)
    if free(x, y) or free(x + 50, y) or ID[int(y), int(x)] < 0 or (x < 580 and y > 1180): continue
    write(x, y, f"{rnd.randint(1, 28)}/{rnd.randint(1, 12)}", rnd.uniform(13, 17), rnd.random() < .5, 1.9, rnd.uniform(-9, 9))
for x, y in ticks + [(rnd.uniform(90, W - 90), rnd.uniform(90, 1100)) for _ in range(34)]:
    if free(x, y) or ID[int(y), int(x)] < 0: continue
    mark([(x - 6, y - 2), (x - 1, y + 6), (x + 10, y - 11)], 240, 2.5, rd if rnd.random() < .7 else bd, .4)
ring(1080, 770, 46, 34); ring(820, 402, 30, 27, False); ring(1790, 400, 40, 34); ring(1452, 892, 30, 26, True, 2.6); ring(522, 302, 24, 22, False, 2.4)
for q in ([(1330, 330), (1290, 372), (1240, 390)], ): pass
RT = spline([(1800, 1180), (1700, 1080), (1560, 985), (1440, 930), (1300, 880), (1200, 790), (1090, 700)]); [mark(RT[i:i + 5], 230, 3.0, bd, .6) for i in range(0, len(RT) - 5, 8)]; mark([(1090, 700), (1112, 704)], 235, 3, bd, .3); mark([(1090, 700), (1097, 724)], 235, 3, bd, .3)
grain = Image.fromarray((np.clip(.62 + .55 * rng.random((H, W)) + .25 * noise(9, 9), 0, 1) * 255).astype(np.uint8)).resize(im.size, Image.BILINEAR)
for L_, c in ((BLK, (26, 26, 34)), (RED_, (164, 26, 24))): m = ImageChops.multiply(L_.filter(ImageFilter.GaussianBlur(.9)), grain); sh = Image.composite(ImageChops.multiply(im, Image.new("RGB", im.size, tuple(min(255, v + 26) for v in c))), im, m); im = Image.blend(Image.composite(Image.new("RGB", im.size, c), im, m), sh, .35)

# ---- three years on walls and in pockets
a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255; c = noise(260, 11) * .5 + noise(90, 12) * .3 + noise(26, 13) * .2; fib = noise(3, 14); a = a * (.985 + .07 * fib[..., None])
a = a * (1 - .16 * np.clip(c * 3 + .3, 0, 1)[..., None] * np.array([.55, .85, 1.35])); g = a.mean(-1, keepdims=True); a = g + (a - g) * .90
fold = np.zeros((H, W), np.float32)
for k in range(1, 6): q = np.abs(xx - W * k / 6 + 3 * noise(120, 20 + k)); fold = np.maximum(fold, np.exp(-(q / 2.2) ** 2) * (.45 + .9 * (noise(14, 30 + k) + .5))); a *= (1 - .10 * np.exp(-(q / 22) ** 2))[..., None]
for k in range(1, 4): q = np.abs(yy - H * k / 4 + 3 * noise(120, 40 + k)); fold = np.maximum(fold, np.exp(-(q / 2.2) ** 2) * (.45 + .9 * (noise(14, 50 + k) + .5))); a *= (1 - .10 * np.exp(-(q / 22) ** 2))[..., None]
for i in range(1, 6):
    for j in range(1, 4): q = np.hypot(xx - W * i / 6, yy - H * j / 4); fold = np.maximum(fold, np.clip(1.4 - q / rnd.uniform(8, 16) + 1.5 * noise(8, i * 7 + j), 0, 1))
f = np.clip(fold, 0, 1)[..., None] * .80; a = a * (1 - f) + np.array([.86, .82, .72]) * f
def stain(cx, cy, r, s, seed, fill=.06): global a; q = np.hypot(xx - cx, (yy - cy) * 1.06) / r + .35 * noise(70, seed) + .10 * noise(16, seed + 1); a = a * (1 - (np.exp(-((q - 1) / .030) ** 2) * s + (q < 1) * fill * (.6 + q * q))[..., None] * np.array([.55, .9, 1.4]))
stain(1795, 1290, 250, .30, 60, .12); stain(250, 70, 190, .26, 63, .10); stain(905, 1290, 120, .22, 66, .08)
for cx, cy, r in ((1188, 1106, 46), ): q = np.abs(np.hypot(xx - cx, yy - cy) - r) / 3.6; ang_ = np.arctan2(yy - cy, xx - cx); a = a * (1 - (np.exp(-q ** 2) * (.22 + .20 * np.sin(ang_ * 1.0 + 1)))[..., None] * np.array([.5, .9, 1.4]))
e = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) + 26 * noise(40, 70) + 8 * noise(10, 71); a *= (.74 + .26 * np.clip(e / 46, 0, 1))[..., None]; tear = np.clip((6 - e) / 5, 0, 1)[..., None]; a = a * (1 - tear * .6) + np.array([.66, .60, .48]) * tear * .6
Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(HERE / "Textures" / "T_HideMap_D.png")
