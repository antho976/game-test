"""Draws the Home kit's own maps: wear, tiles, rain, city windows, print. All tile except the print.
usage: python3 Art/Home/make_maps.py        writes Art/Home/Textures/T_*.png"""
import math, pathlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
OUT = pathlib.Path(__file__).resolve().parent / "Textures"
rng, rnd = np.random.default_rng(4), random.Random(4)
S = 1024

def noise(n, beta, lo=1, hi=None, stretch=(1, 1), seed=None):
    """Tileable noise 0..1 with a 1/f^beta spectrum between two frequencies."""
    r = rng if seed is None else np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((n, n)))
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n * stretch[1], np.fft.fftfreq(n) * n * stretch[0], indexing="ij")
    k = np.hypot(fx, fy); k[0, 0] = 1
    a = k ** (-beta / 2) * (k >= lo) * ((k <= hi) if hi else 1); a[0, 0] = 0
    v = np.fft.ifft2(f * a).real
    v = (v - v.mean()) / v.std()
    return np.clip(v * 0.2 + 0.5, 0, 1)
def smooth(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(a, r):
    n = a.shape[0]; fy, fx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing="ij")
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi * r) ** 2 * (fx ** 2 + fy ** 2))).real
def normal(h, strength):
    """DirectX: green points down."""
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    l = np.sqrt(dx * dx + dy * dy + 1); return np.stack([-dx / l, -dy / l, 1 / l], -1) * 0.5 + 0.5
def save(name, *c, mode=None):
    a = np.concatenate([x[..., None] if x.ndim == 2 else x for x in c], -1)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), mode).save(OUT / f"{name}.png")
def wrapped(draw_fn, n, ss=2):
    """Draws on a canvas and folds what hangs over the edge back in."""
    big = Image.new("L", (n * 3 * ss // 1, n * 3 * ss)); d = ImageDraw.Draw(big); draw_fn(d, ss, n)
    a = np.asarray(big.resize((n * 3, n * 3), Image.LANCZOS), np.float32) / 255
    return a.reshape(3, n, 3, n).max((0, 2))

# ---- wear: R wiped smears, G scratches, B blotches, A dust and specks
def scratches(d, ss, n):
    for _ in range(240):
        x, y, a = rnd.random() * n + n, rnd.random() * n + n, rnd.gauss(0.35, 0.55) if rnd.random() < .7 else rnd.random() * 6.28
        l, b = rnd.expovariate(1 / 90), rnd.gauss(0, 0.0016); pts = []
        for i in range(12):
            pts.append((x * ss, y * ss)); x += math.cos(a) * l / 12; y += math.sin(a) * l / 12; a += b * l
        d.line(pts, fill=int(40 + 190 * rnd.random() ** 2.2), width=1 if rnd.random() < .85 else 2)
def smears(d, ss, n):
    for _ in range(46):
        cx, cy, r, a0 = rnd.random() * n + n, rnd.random() * n + n, rnd.uniform(60, 260), rnd.uniform(0, 360)
        for k in range(rnd.randint(5, 14)):
            q = r + k * rnd.uniform(1.5, 4); d.arc([(cx - q) * ss, (cy - q) * ss, (cx + q) * ss, (cy + q) * ss], a0, a0 + rnd.uniform(20, 70), fill=rnd.randint(40, 170), width=rnd.randint(2, 7))
# Wiped marks are only hinted at: streaky noise in two directions, broken up, with the arcs faint underneath.
st = (noise(S, 1.5, 3, None, (1, .22), 81) - .5) * noise(S, 2, 2, seed=82) * 2 + (noise(S, 1.5, 3, None, (.3, 1), 83) - .5) * noise(S, 2, 2, seed=84) * 1.4
sm = np.clip(.42 + st * 1.1 + (noise(S, 2.2, 2, seed=85) - .5) * .7 + blur(wrapped(smears, S, 1), 9) * noise(S, 2, 3, seed=86) * .35, 0, 1)
bl = noise(S, 2.6, 1, 90)
sp = np.clip(smooth(0.70, 0.86, noise(S, 0.5, 60)) * (0.3 + noise(S, 2, 2)) + 0.25 * noise(S, 1.2, 20), 0, 1)
save("T_Wear_M", sm, wrapped(scratches, S), bl, sp)

# ---- glazed tiles: 50 x 150 mm stacked upright, 12 x 4 to a 0.6 m square
h, ids, grout = np.zeros((S, S)), np.zeros((S, S)), np.zeros((S, S))
yy, xx = np.mgrid[0:S, 0:S]
tw, th = S / 12, S / 4
ix, iy = (xx // tw).astype(int), (yy // th).astype(int)
R1, R2, R3 = [rng.random((4, 12)) for _ in range(3)]
lx, ly = (xx % tw) - tw / 2 + 0.5, (yy % th) - th / 2 + 0.5
off = (R1[iy, ix] - 0.5) * 2.2
qx, qy = np.abs(lx + off) - (tw / 2 - 2.6 - 5), np.abs(ly + off * .5) - (th / 2 - 2.6 - 5)
sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - 5   # rounded box distance, px
tile = smooth(1.2, -1.2, sd) if False else 1 - smooth(-1.2, 1.2, sd)
pillow = 1 - np.exp(-np.maximum(-sd, 0) / 5.5)
waves = blur(noise(S, 2.4, 6, 60), 2)
tilt = (R2[iy, ix] - .5) * lx / tw * 1.6 + (R3[iy, ix] - .5) * ly / th * 2.2
h = tile * (4 + 3.2 * pillow + 2.0 * (waves - .5) + tilt) + (1 - tile) * (1.6 + 1.2 * noise(S, 1, 40))
save("T_Tile_N", normal(h, 0.42))
pool = np.clip(np.exp(-np.maximum(-sd, 0) / 9) * tile, 0, 1)     # glaze runs thin at the edges
save("T_Tile_M", tile, R1[iy, ix] * .75 + .25 * noise(S, 1.6, 8), pool)

# ---- rain on the pane. Drops: RG slope, B when each one lands, A shape. Runs: RG slope, B mask, A phase per lane
n = 512
hgt, when = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
gy, gx = np.mgrid[0:n, 0:n].astype(np.float32)
for i in range(620):
    r = 2.2 + 11 * rnd.random() ** 3.4; cx, cy, t = rnd.random() * n, rnd.random() * n, rnd.random()
    dx, dy = (gx - cx + n / 2) % n - n / 2, (gy - cy + n / 2) % n - n / 2
    sq = 1 + 0.25 * rnd.random(); w = 1 + .10 * np.sin(3 * np.arctan2(dy, dx) + rnd.random() * 6)
    q = 1 - ((dx * sq) ** 2 + (dy / (1 if dy.size else 1) * np.where(dy < 0, .82, 1.1)) ** 2) / (r * w) ** 2
    v = np.sqrt(np.clip(q, 0, 1)) * r * .62; m = v > hgt; hgt[m] = v[m]; when[q > 0] = t
N = normal(blur(hgt, .7), .9)
save("T_RainDrops", N[..., :2], when, np.clip(blur((hgt > 0).astype(float), .8), 0, 1))
hgt, phase, mask = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
lanes = 14
for L in range(lanes):
    x0 = (L + .5) * n / lanes; wob = (noise(n, 2.2, 1, 12, seed=50 + L)[:, 0] - .5) * n / lanes * 1.2
    d = np.abs(gx - (x0 + wob[:, None])); wd = 2.0 + 2.6 * rnd.random(); t = np.clip(1 - (d / wd) ** 2, 0, 1) ** .5
    hgt = np.maximum(hgt, t * wd); mask = np.maximum(mask, t); sel = np.abs(gx - x0) <= n / lanes / 2; phase[sel] = (L * 0.618) % 1
save("T_RainRuns", normal(hgt, .8)[..., :2], mask, phase)

# ---- city: 16 x 32 windows; each a small room. RGB light, A glass
W, H, cw, ch = 1024, 1024, 64, 32
img = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(img); glass = Image.new("L", (W, H), 0); dg = ImageDraw.Draw(glass)
warm, cold = [(255, 176, 96), (255, 150, 70), (255, 198, 130), (240, 130, 60)], [(150, 205, 230), (120, 190, 210), (190, 220, 230), (110, 170, 150)]
for r in range(H // ch):
    for c in range(W // cw):
        x, y = c * cw + 7, r * ch + 6; x2, y2 = x + cw - 15, y + ch - 13
        dg.rounded_rectangle([x, y, x2, y2], 4, fill=255)
        if rnd.random() > .36: 
            if rnd.random() < .3: d.rounded_rectangle([x, y, x2, y2], 4, fill=(5, 8, 10))
            continue
        col = rnd.choice(warm if rnd.random() < .66 else cold); k = rnd.uniform(.12, 1) ** 1.6
        f = lambda m: tuple(int(v * k * m) for v in col)
        d.rounded_rectangle([x, y, x2, y2], 4, fill=f(.55))
        d.rectangle([x + 3, y + 1, x2 - 3, y + 4], fill=f(1))                                  # lit ceiling
        lx_ = rnd.randint(x + 6, x2 - 6); d.ellipse([lx_ - 4, y + 4, lx_ + 4, y + 9], fill=f(1.0))
        for _ in range(rnd.randint(1, 4)): a = rnd.randint(x + 2, x2 - 8); d.rectangle([a, y2 - rnd.randint(3, 10), a + rnd.randint(3, 12), y2 - 1], fill=f(.16))
        if rnd.random() < .45: w = rnd.randint(8, 30); d.rectangle([x, y, x + w, y2], fill=f(.3))
        if rnd.random() < .25: d.rectangle([x, y, x2, y + rnd.randint(5, 12)], fill=f(.22))
rgb = np.asarray(img.filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255
save("T_City_E", rgb, np.asarray(glass, np.float32) / 255)

# ---- print: book spines (top half), posters and labels. One 1K sheet.
import os
FONT = os.environ.get("UE_ROOT", os.path.expanduser("~/Applications/UE_5.9.0")) + "/Engine/Content/Slate/Fonts/"
def font(sz, bold=False): return ImageFont.truetype(FONT + ("Roboto-Bold.ttf" if bold else "Roboto-Regular.ttf"), sz)
sheet = Image.new("RGB", (2048, 2048), (212, 204, 186)); d = ImageDraw.Draw(sheet)
INK = [(38, 44, 46), (112, 40, 28), (196, 158, 92), (52, 74, 70), (206, 198, 180), (150, 98, 40), (70, 60, 52), (88, 104, 104), (168, 160, 140), (30, 52, 66)]
WORDS = "STRUCTURE|SALT AND IRON|THE LONG LINE|HARBOUR|WINTER TIDES|FIELD REPAIR|ATLAS|NORTH QUAY|CIRCUITS|THE GLASS YEAR|BREAD|SIGNAL|LOW WATER|MOTORS II|THE ORCHARD|NIGHT SHIFT|TIMBER|COASTAL BIRDS|A QUIET ENGINE|KNOTS".split("|")
for i in range(20):                                     # 20 spines, each 102 x 1000
    x = i * 102; c = INK[(i * 7 + i // 3) % len(INK)]; light = sum(c) > 380; ink = (40, 38, 34) if light else (214, 200, 164)
    sp_ = Image.new("RGB", (1000, 102), c); s = ImageDraw.Draw(sp_); style = i % 5
    if style in (0, 3): s.rectangle([36, 0, 44, 102], fill=ink); s.rectangle([950, 0, 958, 102], fill=ink)
    if style == 1: s.rectangle([0, 0, 190, 102], fill=INK[(i + 4) % 10])
    if style == 4: s.ellipse([60, 30, 102, 72], outline=ink, width=4)
    s.text((230, 51), WORDS[i], font=font(46 if len(WORDS[i]) < 12 else 38, i % 2 == 0), fill=ink, anchor="lm")
    s.text((930, 51), rnd.choice(["K. ORLEN", "T. VASK", "I. MERE", "HALDEN PRESS", "J. ROOK"]), font=font(22), fill=ink, anchor="rm")
    sheet.paste(sp_.rotate(-90, expand=True), (x, 0))
def poster(x, y, w, h):                                 # framed transit map: the city as one machine
    p = Image.new("RGB", (w, h), (206, 198, 176)); s = ImageDraw.Draw(p)
    lines = [((164, 60, 36), [(.12, .78), (.30, .60), (.30, .34), (.52, .12)]), ((44, 84, 86), [(.06, .46), (.42, .46), (.62, .66), (.94, .66)]),
             ((190, 140, 52), [(.18, .16), (.50, .48), (.50, .80)]), ((52, 54, 56), [(.40, .84), (.74, .50), (.74, .14)]), ((120, 132, 120), [(.10, .62), (.62, .62), (.88, .36)])]
    for col, pts in lines:
        q = [(a * w, b * h) for a, b in pts]; s.line(q, fill=col, width=13, joint="curve")
        for (x1, y1), (x2, y2) in zip(q, q[1:]):
            k = max(2, int(math.hypot(x2 - x1, y2 - y1) / 62))
            for j in range(k): a = x1 + (x2 - x1) * j / k; b = y1 + (y2 - y1) * j / k; s.ellipse([a - 6, b - 6, a + 6, b + 6], fill=(232, 226, 206), outline=(40, 38, 36), width=3)
    s.text((w * .07, h * .04), "HALDEN", font=font(58, True), fill=(40, 38, 36)); s.text((w * .07, h * .925), "LINES 1 - 5     HIGH WATER TO NORTH QUAY", font=font(22), fill=(40, 38, 36))
    return p
sheet.paste(poster(0, 0, 700, 1000), (10, 1034))
def label(x, y, w, h, bg, fg, big, small, stripe):
    d.rectangle([x, y, x + w, y + h], fill=bg); d.rectangle([x, y + h * .62, x + w, y + h * .70], fill=stripe)
    d.text((x + w / 2, y + h * .34), big, font=font(int(h * .26), True), fill=fg, anchor="mm"); d.text((x + w / 2, y + h * .84), small, font=font(int(h * .09)), fill=fg, anchor="mm")
label(730, 1040, 620, 300, (222, 212, 188), (40, 38, 36), "ORLEN", "DARK MALT  -  BOTTLED IN HALDEN  -  50 CL", (150, 52, 30))
label(730, 1360, 620, 300, (46, 78, 70), (226, 216, 190), "MERE", "SEA SALT", (198, 156, 80))
label(730, 1680, 620, 300, (196, 148, 66), (44, 36, 28), "VASK", "COFFEE  -  COARSE  -  500 G", (60, 46, 36))
label(1380, 1040, 300, 300, (206, 200, 184), (52, 50, 46), "31", "FLOOR", (206, 200, 184))
for k in range(9): d.text((1400, 1370 + k * 34), ["MECHANICS OF MATERIALS", "Table 14. Anchors in old concrete", "", "Pull each fixing to its rated load", "and hold for one minute. If the", "wall dusts at the collar, drill", "again a hand's width away.", "", "112"][k], font=font(26 if k else 30, k == 0), fill=(60, 56, 50))
sheet = sheet.filter(ImageFilter.GaussianBlur(.5)); a = np.asarray(sheet, np.float32) / 255
g = np.kron(noise(1024, 1.4, 6, seed=9), np.ones((2, 2)))[..., None]; save("T_Print_D", np.clip(a * (.86 + .28 * g), 0, 1))
print("maps done")
