"""Paints the food in the kitchen: crust, crumb, carrot, onion, and what floats in the stew. One 1K sheet.
usage: python3 Art/Home/make_food.py

Writes Art/Home/Textures/T_Food_D.png   colour, 1024
       Art/Home/Textures/T_Food_N.png   normal, 1024
       Art/Home/Textures/T_Food_M.png   R corners, G roughness, B height (0.5 is flat, 8 mm from 0 to 1), 512
build_home.py reads AT and the shapes below, so that the paint lands where the model has its cuts and edges."""
import math, pathlib
import numpy as np

OUT = pathlib.Path(__file__).resolve().parent / "Textures"
S = 1024
# Where each surface lies on the sheet, in pixels from its top left: x, y, w, h.
AT = dict(crust=(0, 0, 512, 512), crumb=(512, 0, 416, 288), stalk=(928, 0, 96, 288), carrot=(0, 512, 512, 192), roundA=(0, 704, 256, 256), roundB=(256, 704, 256, 256),
          sauce=(0, 960, 512, 64), onion=(512, 288, 352, 352), potato=(864, 288, 160, 176), meat=(864, 464, 160, 176), peel=(512, 640, 512, 256), spare=(512, 896, 512, 128))

# ---- the loaf, shared with the model. x runs along it, a (0 to 1) once round it: 0 is the middle of the underside, .5 the top.
LOAF, CUT = .125, .052                                             # half its first length, and where the knife went through
CRUMB = (.150, .104)                                               # metres of cut face on the sheet
CUTS = [(-.074, .30), (-.024, .34), (.026, .30)]                   # the baker's slashes: middle x, how far each one leans


def section(a, grow=1.0):
    """The outline of the loaf, flat where it lay on the stone. Returns y, z in metres."""
    t = 2 * math.pi * np.asarray(a, float) - math.pi / 2; c, s = np.cos(t), np.sin(t); w, h, low = .0655 * grow, .080 * (.35 + .65 * grow), .026 * grow
    return w * np.sign(c) * np.abs(c) ** .80, np.where(s > 0, low + (h - low) * np.abs(s) ** .92, low - low * np.abs(s) ** .42)


def taper(x):
    """How thick the loaf is at x, against its middle."""
    return (1 - np.clip(np.abs(np.asarray(x, float)) / LOAF, 0, 1) ** 2.5) ** .46


def slash(x, a):
    """The slashes: how open the crust is here (0 to 1), and the lip of crust that stands along one side."""
    s = (np.asarray(a, float) - .5) * .29; open_ = np.zeros(np.broadcast(x, s).shape); lip = open_.copy()
    for cx, lean in CUTS:
        d = (x - cx) - s * lean - .9 * s * s; w = .0085 * np.clip(1 - (np.abs(s) / .060) ** 2.2, 0, 1) ** .6; k = np.clip(1 - np.abs(d) / np.maximum(w, 1e-5), 0, 1) * (w > 0)
        open_ = np.maximum(open_, np.clip(k * 2.4, 0, 1)); lip = np.maximum(lip, np.exp(-((d + w + .0015) / .0022) ** 2) * np.clip(w / .0085, 0, 1))
    return open_, lip


# ================================================================ painting

def noise(h, w, beta, seed, lo=1, hi=None, stretch=(1, 1)):
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((h, w))); fy = np.fft.fftfreq(h)[:, None] * h * stretch[1]; fx = np.fft.rfftfreq(w)[None] * w * stretch[0]
    k = np.hypot(fx, fy); k[0, 0] = 1; a = np.where((k >= lo) & (k <= (hi or 1e9)), k ** (-beta / 2), 0); a[0, 0] = 0; v = np.fft.irfft2(f * a, (h, w)); return (v - v.mean()) / v.std()
step = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
rgb = lambda *c: np.array(c, float) / 255
def mix(a, b, t): return a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)
def blur(a, r):
    h, w = a.shape; fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]; return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi * r) ** 2 * (fx ** 2 + fy ** 2))).real
def cells(h, w, n, seed):
    """Distance to the nearest and to the second nearest of n points, in pixels: cracks and bubbles."""
    r = np.random.default_rng(seed); p = r.random((n, 2)) * (w, h); yy, xx = np.mgrid[0:h, 0:w]; a = np.full((h, w), 1e9); b = a.copy(); who = np.zeros((h, w), int)
    for i, (x, y) in enumerate(p): d = np.hypot(xx - x, yy - y); near = d < a; b = np.where(near, a, np.minimum(b, d)); who[near] = i; a = np.where(near, d, a)
    return a, b, who


def crust(h, w):
    v, u = np.mgrid[0:h, 0:w] / np.array([h, w], float)[:, None, None]; a = 1 - v; x = (u * 2 - 1) * LOAF; open_, lip = slash(x, a); top = .5 - .5 * np.cos(2 * math.pi * a)
    n1, n2, n3 = noise(h, w, 2.4, 1), noise(h, w, 1.5, 2, 8), noise(h, w, .6, 3, 40)
    bake = np.clip(.50 + .20 * (top - .4) + .16 * n1 + .09 * n2 + .22 * step(.75, 1, np.abs(u * 2 - 1)), 0, 1)
    c = mix(mix(rgb(205, 146, 78), rgb(150, 82, 34), step(.15, .6, bake)), rgb(74, 34, 16), step(.62, 1.0, bake))
    d1, d2, _ = cells(h, w, 620, 4); crack = np.exp(-((d2 - d1) / 1.5) ** 2) * step(-.2, 1.0, noise(h, w, 2, 5, 3)) * (1 - open_)          # the glaze of the crust has split into plates
    c = mix(c, rgb(198, 150, 92), crack * .55)
    b1, _, who = cells(h, w, 260, 6); rad = np.random.default_rng(7).uniform(1.5, 6.5, 260)[who]; blister = np.sqrt(np.clip(1 - (b1 / rad) ** 2, 0, 1)) * (1 - open_) * (top > .25); c = mix(c, rgb(112, 56, 24), blister * .45)
    inner = mix(rgb(224, 178, 112), rgb(186, 118, 56), np.clip(.45 + .30 * noise(h, w, 1.6, 8, 5, stretch=(.35, 1.4)) + .2 * n1, 0, 1)); c = mix(c, inner, open_ * .92); c = mix(c, rgb(58, 26, 12), lip * .62)
    flour = np.clip(step(.1, 2.0, noise(h, w, 2.0, 9, 2) + .30 * n3 + .25 * n2) * step(.30, .7, top) * (1 - .75 * open_) * .75 + step(-.6, 1.8, n2 + .3 * n3) * step(.30, .05, top) * .65, 0, 1) * (1 - .8 * lip); c = mix(c, rgb(226, 211, 184), flour * .72)
    hgt = .35 * n1 + .16 * n2 + .05 * n3 + .55 * blister - .35 * crack - 1.9 * open_ + 1.5 * lip + .25 * open_ * noise(h, w, 1.4, 10, 12, stretch=(.4, 1.3)) + .06 * flour
    return c * (1 + .05 * n3[..., None]), .52 + .30 * flour + .10 * open_ - .10 * step(.6, 1, bake), hgt, w / (2 * LOAF * 1000)


def crumb(h, w):
    yy, xx = np.mgrid[0:h, 0:w]; y, z = (xx / w - .5) * CRUMB[0], (1 - yy / h) * CRUMB[1]; oy, oz = section(np.linspace(0, 1, 400, endpoint=False), taper(CUT)); d = np.full((h, w), 9.0)
    for p, q in zip(oy, oz): d = np.minimum(d, np.hypot(y - p, z - q))
    n1, n2 = noise(h, w, 2.2, 11), noise(h, w, .8, 12, 20); c = mix(rgb(231, 208, 164), rgb(212, 180, 128), np.clip(.45 + .22 * n1, 0, 1)); hgt = .10 * n2 + .12 * n1; r = np.random.default_rng(13); hole = np.zeros((h, w))
    for size, n in ((15, 9), (9, 34), (5, 190), (2.6, 900)):           # holes: few large, many small, flatter toward the crust
        for _ in range(n):
            cx, cy, s, t, e = r.random() * w, r.random() * h, size * r.uniform(.55, 1.15), r.random() * 3.14, r.uniform(1.0, 2.1); x0, x1, y0, y1 = max(0, int(cx - 2.2 * s)), int(cx + 2.2 * s) + 1, max(0, int(cy - 2.2 * s)), int(cy + 2.2 * s) + 1
            a, b = xx[y0:y1, x0:x1] - cx, yy[y0:y1, x0:x1] - cy; q = np.hypot((a * math.cos(t) + b * math.sin(t)) / (s * e ** .5), (b * math.cos(t) - a * math.sin(t)) * e ** .5 / s) * (1 + .10 * np.sin(3 * np.arctan2(b, a) + t)); g = np.clip(1 - q * q, 0, 1) ** .5 * min(1, s / 6)
            hole[y0:y1, x0:x1] = np.maximum(hole[y0:y1, x0:x1], g)
    c = mix(c, rgb(176, 134, 82), step(.15, 1, hole) * .85); c = mix(c, rgb(244, 228, 192), np.clip(blur(hole, 1.6) * 1.6 - hole * 1.8, 0, 1) * .5); hgt = hgt - 1.5 * hole
    toast = np.exp(-d / .0035); c = mix(c, rgb(196, 138, 72), toast * .75); c = mix(c, rgb(128, 68, 30), step(.0024 + .0006 * np.clip(n1, -1, 1), .0012, d)); hgt = np.where(d < .0022, .25 * n2, hgt)
    return c, np.full((h, w), .86), hgt, w / (CRUMB[0] * 1000)


def carrot(h, w):
    v, u = np.mgrid[0:h, 0:w] / np.array([h, w], float)[:, None, None]; n1, n2, n3 = noise(h, w, 2.2, 21, stretch=(.5, 1)), noise(h, w, 1.2, 22, 10), noise(h, w, 1.6, 23, 4, stretch=(.18, 1.6))
    c = mix(rgb(230, 126, 46), rgb(206, 94, 28), np.clip(.5 + .28 * n1, 0, 1)); c = mix(c, rgb(236, 146, 62), step(.4, 2.2, n3) * .5); r = np.random.default_rng(24); cut = np.zeros((h, w)); pale = cut.copy()
    for _ in range(74):                                              # creases run part of the way round; a few deep ones, many faint
        x, y, l, s, k = r.random() ** .8, r.random(), r.uniform(.05, .42), r.uniform(.0012, .0034), r.random() ** 2; dv = np.abs((v - y + .5) % 1 - .5); line = np.exp(-((u - x - .006 * np.sin(v * 9 + x * 40) - .0012 * n2) / s) ** 2) * step(l / 2, l / 2 * .4, dv); cut = np.maximum(cut, line * (.25 + .75 * k))
        if k < .25: pale = np.maximum(pale, line * step(l / 5, 0, dv))
    c = mix(c, rgb(112, 52, 20), cut * .78); c = mix(c, rgb(240, 176, 104), pale * .35); soil = step(1.2, 2.8, noise(h, w, 2.0, 25, 4) + 1.3 * cut + .9 * step(.10, 0, u)); c = mix(c, rgb(84, 58, 36), soil * .55)
    crown = step(.085, .015, u + .012 * n1 * .5); c = mix(c, rgb(122, 92, 44), crown * .7); c = mix(c, rgb(150, 74, 26), step(.86, 1.0, u) * .6)
    return c * (1 + .035 * n2[..., None]), np.clip(.44 + .22 * cut + .25 * soil + .05 * n2 + .10 * crown, 0, 1), .06 * n1 + .012 * n2 - .60 * cut + .06 * pale, w / 165


def disc(h, w): yy, xx = np.mgrid[0:h, 0:w]; x, y = (xx + .5) / w * 2 - 1, 1 - (yy + .5) / h * 2; return x, y, np.hypot(x, y), np.arctan2(y, x)


def carrot_round(seed):
    def paint(h, w):
        x, y, r, t = disc(h, w); q = np.random.default_rng(seed); n1, n2 = blur(noise(h, w, 2.0, seed), 3), noise(h, w, .9, seed + 1, 24); k = q.integers(5, 8); p = q.random(3) * 6.28
        core = .40 + .035 * np.cos(k * t + p[0]) + .02 * np.cos(3 * t + p[1]) + .006 * n1; inside = step(core + .05, core - .07, r); fibre = noise(h, w, 1.2, seed + 2, 12); ray = np.cos(t * 46 + 2.2 * np.sin(r * 9 + p[2]) + 1.5 * n1) * step(.12, .4, r)
        c = mix(rgb(234, 128, 42), rgb(216, 100, 28), np.clip(.4 + .25 * n1 + .25 * step(.6, 1, r), 0, 1)); c = mix(c, mix(rgb(242, 164, 72), rgb(234, 144, 54), np.clip(.4 + .3 * n1, 0, 1)), inside); c = mix(c, rgb(246, 178, 88), np.exp(-((r - core) / .020) ** 2) * .55); c = mix(c, rgb(244, 164, 74), np.clip(ray, 0, 1) * (.20 + .25 * inside)); c = mix(c, rgb(246, 190, 108), np.exp(-(r / .07) ** 2) * .5)
        c = mix(c, rgb(246, 150, 60), np.exp(-((r - .93) / .02) ** 2) * .35); c = mix(c, rgb(142, 62, 20), step(.950, .975, r) * .85); dry = step(.6, 1.9, noise(h, w, 1.8, seed + 3, 3)); c = mix(c, rgb(240, 172, 104), dry * .16)
        saw = np.sin((x * math.cos(p[0]) + y * math.sin(p[0])) * 62 + 2 * n1) * .5                                  # the knife has left its track
        return c * (1 + .03 * fibre[..., None]), np.clip(.24 + .30 * dry + .05 * n2, .1, 1), .035 * saw + .010 * n2 + .012 * ray * (r < .95) - .07 * np.exp(-((r - core) / .03) ** 2) + .05 * inside, w / 26
    return paint


RINGS = [.105, .20, .315, .44, .56, .685, .80, .895, .965]                  # where one layer of the onion ends and the next begins
def onion(h, w):
    x, y, r0, t = disc(h, w); n1, n2 = blur(noise(h, w, 2.2, 41), 4), noise(h, w, 1.1, 42, 20); r = r0 * (1 + .018 * np.cos(2 * t + .6) + .010 * np.cos(3 * t + 2)) + .006 * n1; c = np.zeros((h, w, 3)) + rgb(232, 228, 202); hgt = np.zeros((h, w)); gap = hgt.copy(); q = np.random.default_rng(43); last = 0
    for i, e in enumerate(RINGS + [1.1]):                                # each layer has its own tint, its own height, and swells between its skins
        on = (r >= last) & (r < e); f = np.clip((r - last) / (e - last), 0, 1); tone = mix(rgb(238, 235, 214), [rgb(206, 208, 148), rgb(228, 222, 182), rgb(220, 216, 190)][i % 3], np.abs(f - .45) ** 1.3 * 1.1 + .12 * q.random()); c[on] = tone[on]; hgt[on] = (.55 * (q.random() - .5) + .50 * np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)))[on]
        gap = np.maximum(gap, np.exp(-((r - e) / (.0065 + .002 * q.random())) ** 2) * (.6 + .4 * np.cos(t * 1 + q.random() * 6))) if e < 1 else gap; last = e
    vein = np.clip(np.cos(t * 92 + 3 * np.sin(r * 7) + 2 * n1) - .2, 0, 1) * step(.15, .35, r); c = mix(c, rgb(196, 198, 150), vein * .22); c = mix(c, rgb(142, 138, 88), gap * .60); c = mix(c, rgb(206, 210, 140), np.exp(-((x / .05) ** 2 + (y / .10) ** 2)) * .6)
    c = mix(c, rgb(150, 92, 44), step(.958, .985, r)); c = mix(c, rgb(214, 190, 140), step(.8, 2.4, n1 + .4 * n2) * .30)
    return c * (1 + .010 * n2[..., None]), np.clip(.16 + .25 * gap + .05 * n2 + .35 * step(.96, .98, r), .08, 1), hgt - .9 * gap + .03 * n2 + .05 * vein, w / 72


def peel(h, w):
    v, u = np.mgrid[0:h, 0:w] / np.array([h, w], float)[:, None, None]; n1, n2 = noise(h, w, 2.2, 51), noise(h, w, 1.1, 52, 16); s = u + .006 * blur(n1, 6); vein = np.clip(np.cos(2 * math.pi * 34 * s + .5 * np.sin(v * 5 + u * 9)), 0, 1) ** 6 + .6 * np.clip(np.cos(2 * math.pi * 71 * s + 2), 0, 1) ** 8
    c = mix(rgb(196, 128, 58), rgb(150, 82, 34), np.clip(.45 + .28 * n1, 0, 1)); c = mix(c, rgb(214, 160, 92), step(.5, 2, noise(h, w, 2, 53, 2, stretch=(1.6, .4))) * .6); c = mix(c, rgb(98, 50, 22), np.clip(vein, 0, 1) * .5); c = mix(c, rgb(92, 60, 36), step(.80, 1, v) * .75)
    return c * (1 + .04 * n2[..., None]), np.clip(.34 + .08 * n2 + .20 * step(.8, 1, v), .1, 1), .22 * vein + .12 * n1 + .04 * n2, w / 220


def potato(h, w):
    n1, n2 = noise(h, w, 2.2, 61), noise(h, w, 1.2, 62, 10); c = mix(rgb(226, 190, 112), rgb(200, 146, 72), np.clip(.5 + .3 * n1, 0, 1)); return c * (1 + .04 * n2[..., None]), np.clip(.30 + .06 * n2, 0, 1), .12 * n1 + .03 * n2, 4
def meat(h, w):
    n1, n2, f = noise(h, w, 2.2, 64), noise(h, w, 1.1, 65, 12), noise(h, w, 1.3, 66, 3, stretch=(.12, 1.5)); c = mix(rgb(134, 80, 52), rgb(82, 42, 28), np.clip(.5 + .26 * f + .12 * n1, 0, 1)); c = mix(c, rgb(190, 146, 104), step(1.5, 2.4, f) * .6); return c, np.clip(.34 + .08 * n2, 0, 1), .14 * f + .03 * n2, 4
def sauce(h, w):
    n1, n2 = noise(h, w, 1.8, 67), noise(h, w, 1.0, 68, 14); c = mix(rgb(140, 52, 22), rgb(66, 24, 12), np.clip(.5 + .3 * n1, 0, 1)); return c, np.clip(.36 + .12 * n1, 0, 1), .14 * n1 + .04 * n2, 4
def stalk(h, w):
    f, n1 = noise(h, w, 1.3, 70, 2, stretch=(1.6, .12)), noise(h, w, 2, 71); v = np.mgrid[0:h, 0:w][0] / h; c = mix(rgb(120, 138, 64), rgb(80, 102, 42), np.clip(.5 + .25 * f, 0, 1)); c = mix(c, rgb(176, 164, 104), step(.16, .02, v) * .9); c = mix(c, rgb(150, 140, 84), step(.70, 1, v) * .6); return c, np.full((h, w), .5), .15 * f, 5
def spare(h, w): return np.zeros((h, w, 3)) + rgb(170, 110, 60), np.full((h, w), .6), np.zeros((h, w)), 4


def main():
    from PIL import Image
    D, N, M = np.zeros((S, S, 3)), np.zeros((S, S, 3)), np.zeros((S, S, 3))
    for name, fn in dict(crust=crust, crumb=crumb, stalk=stalk, carrot=carrot, roundA=carrot_round(31), roundB=carrot_round(36), sauce=sauce, onion=onion, potato=potato, meat=meat, peel=peel, spare=spare).items():
        x, y, w, h = AT[name]; c, rough, hgt, px = fn(h, w); e = np.pad(hgt, 1, mode="edge"); k = .5 * px                   # heights are in mm, so the slopes are real
        dx, dy = (e[1:-1, 2:] - e[1:-1, :-2]) * k, (e[2:, 1:-1] - e[:-2, 1:-1]) * k; l = np.sqrt(dx * dx + dy * dy + 1); at = np.s_[y:y + h, x:x + w]
        D[at] = c; N[at] = np.stack([-dx / l, -dy / l, 1 / l], -1) * .5 + .5; M[at] = np.stack([np.clip(1 - np.clip(blur(hgt, 5) - hgt, 0, 2) * .55, .25, 1), rough, np.clip(hgt / 8 + .5, 0, 1)], -1)
    save = lambda a, n, s=S: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).resize((s, s), Image.LANCZOS).save(OUT / f"{n}.png")
    save(D, "T_Food_D"); save(N, "T_Food_N"); save(M, "T_Food_M", 512); print("food done")


if __name__ == "__main__": main()
