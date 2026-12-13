"""Paints the clothes: stitching, puckered seams, fading, grime, leather. Needs numpy, scipy and pillow (plain Python, not Blender).
Writes tex/T_Elias_<set>_{BC,N,ORM}.png. Normal maps are in Unreal's (DirectX) convention."""
import os, sys
WHO = "Elias"      # another character's paint script sets its own name
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw
OUT = os.environ["ELIAS_WORK"] + "/tex"; rng = np.random.default_rng(7); f32 = np.float32
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda c: np.where(np.asarray(c) / 255 <= .04045, np.asarray(c) / 255 / 12.92, ((np.asarray(c) / 255 + .055) / 1.055) ** 2.4).astype(f32)
gauss = lambda d, w: np.exp(-(d / w) ** 2)
VOL = [nd.gaussian_filter(rng.standard_normal((96, 96, 96)).astype(f32), 1.0, mode="wrap") for _ in range(3)]; VOL = [v / v.std() for v in VOL]


def noise(P, size, k=0, stretch=(1, 1, 1)):
    """Smooth 3D noise, so it runs unbroken across every seam. size is the width of a blob in metres."""
    q = [(P[..., i] * stretch[i] / size * 2.2 + 17.3 * (i + k)) % 96 for i in range(3)]; return nd.map_coordinates(VOL[k % 3], q, order=1, mode="grid-wrap").astype(f32)


def fbm(P, size, n=4, k=0, stretch=(1, 1, 1)): return sum(noise(P, size / 2 ** i, k + i, stretch) * .55 ** i for i in range(n)) / sum(.55 ** i for i in range(n))


class Cloth:
    def __init__(s, name):
        z = np.load(f"{OUT}/{name}_lines.npz"); s.name, s.size, s.m, s.lines, s.tris = name, int(z["size"]), float(z["metres"]), z["lines"], z["tris"]; n = s.size
        up = lambda a: np.stack([nd.zoom(a[..., i], n / a.shape[0], order=1, grid_mode=True, mode="nearest") for i in range(a.shape[2])], -1).astype(f32)
        im = Image.new("I", (n, n), 0); d = ImageDraw.Draw(im); lay = Image.new("L", (n, n), 0); dl = ImageDraw.Draw(lay)
        for t in s.tris: p = [(t[0] * n, (1 - t[1]) * n), (t[2] * n, (1 - t[3]) * n), (t[4] * n, (1 - t[5]) * n)]; d.polygon(p, fill=int(t[6]) + 1); dl.polygon(p, fill=int(t[7]))
        s.isl = np.array(im); s.sculpt = np.array(lay) == 1; s.mask = s.isl > 0
        near = lambda a, ok: a[tuple(nd.distance_transform_edt(~ok, return_distances=False, return_indices=True))]
        P = np.load(f"{OUT}/{name}_pos.npy"); P = near(P, P.sum(-1) > 1); s.P = up(P) - 2; A = np.load(f"{OUT}/{name}_ao.npy")[..., :1]; okA = np.load(f"{OUT}/{name}_pos.npy").sum(-1) > 1; s.ao = up(nd.median_filter(near(A, okA), size=(3, 3, 1)))[..., 0]
        s.h = np.zeros((n, n), f32); s.N = np.zeros((n, n, 3), f32); s.N[..., 2] = 1
        if os.path.exists(f"{OUT}/{name}_nrm.npy"):
            N = np.load(f"{OUT}/{name}_nrm.npy") * 2 - 1; ok = s.sculpt & (np.abs(np.linalg.norm(N, axis=-1) - 1) < .25) & (N[..., 2] > .2); s.miss = float((s.sculpt & ~ok).sum() / max(1, s.sculpt.sum())); N = near(N, ok | ~s.sculpt); N[~s.sculpt] = (0, 0, 1); s.N = N
        s.part = np.load(f"{OUT}/{name}_part.npy")[..., 0] if os.path.exists(f"{OUT}/{name}_part.npy") else np.zeros((n, n), f32)
        s.d, s.s, s.kind, s.side = np.full((n, n), 9., f32), np.zeros((n, n), f32), np.zeros((n, n), np.int8), np.zeros((n, n), np.int8); s.seams()

    def seams(s):
        """Distance to the nearest sewn line of the same piece, and how far along that line each pixel is."""
        n = s.size; pad = int(.05 / s.m * n)
        if not len(s.lines): return
        for i in np.unique(s.lines[:, 7]):
            L = s.lines[s.lines[:, 7] == i]; a = np.column_stack([L[:, 0], 1 - L[:, 1], L[:, 2], 1 - L[:, 3]]) * n; x0, y0 = np.maximum(0, np.floor([min(a[:, 0].min(), a[:, 2].min()), min(a[:, 1].min(), a[:, 3].min())]).astype(int) - pad); x1, y1 = np.minimum(n, np.ceil([max(a[:, 0].max(), a[:, 2].max()), max(a[:, 1].max(), a[:, 3].max())]).astype(int) + pad)
            on = np.zeros((y1 - y0, x1 - x0), bool); S = np.zeros(on.shape, f32); K = np.zeros(on.shape, np.int8); D = np.zeros(on.shape, np.int8)
            for l, q in zip(L, a):
                k = max(2, int(np.hypot(q[2] - q[0], q[3] - q[1]) * 1.6)); t = np.linspace(0, 1, k); px = np.clip((q[0] + (q[2] - q[0]) * t - x0).astype(int), 0, on.shape[1] - 1); py = np.clip((q[1] + (q[3] - q[1]) * t - y0).astype(int), 0, on.shape[0] - 1)
                on[py, px] = True; S[py, px] = l[4] + (l[5] - l[4]) * t; K[py, px] = int(l[6]); D[py, px] = int(l[8])
            d, ix = nd.distance_transform_edt(~on, return_indices=True); w = s.isl[y0:y1, x0:x1] == int(i) + 1; ix = tuple(ix)
            for dst, v in ((s.d, (d * s.m / n).astype(f32)), (s.s, S[ix]), (s.kind, K[ix]), (s.side, D[ix])): dst[y0:y1, x0:x1][w] = v[w]

    def stitch(s, where, at, length=.0030, gap=.0011, thick=.00042, rise=.00030):
        """One row of thread at a distance from the seam. Returns where the thread is."""
        p = length + gap; u = (s.s % p) / p; dash = step(0, .10, u) * step(length / p, length / p - .10, u); row = gauss(s.d - at, thick) * where; t = row * dash
        s.h += rise * t - .00032 * gauss(s.d - at, .0011) * where - .00035 * row * (1 - dash); return t

    def pucker(s, where, reach=.011, high=.00055, wave=.0085):
        w = noise(np.stack([s.s, s.s * 0 + s.kind, s.s * 0 + .3], -1), .05, 1); s.h += where * high * .62 * np.exp(-(s.d / reach) ** 1.5) * np.sin(s.s / wave * 2 * np.pi + 5.5 * w + s.d * 60) * (.35 + .65 * noise(s.P, .035, 2)).clip(0, 1.5)

    def finish(s, col, rough, metal=None, occ=1.0):
        n = s.size; px = s.m / n; ix = tuple(nd.distance_transform_edt(~s.mask, return_distances=False, return_indices=True)); gy, gx = np.gradient(nd.gaussian_filter(s.h[ix], .6)); D = np.stack([-gx / px, gy / px, np.ones_like(gx)], -1); N = np.stack([s.N[..., 0] + D[..., 0] * s.N[..., 2], s.N[..., 1] + D[..., 1] * s.N[..., 2], s.N[..., 2]], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); N[..., 1] *= -1
        metal = np.zeros((n, n), f32) if metal is None else metal
        a = np.clip(1 - (1 - s.ao) * occ, 0, 1) * np.clip(1 + nd.gaussian_filter(s.h, 1) * 500 * 0, 0, 1); c = np.clip(col, 0, 1); c = np.where(c <= .0031308, c * 12.92, 1.055 * np.power(c.clip(1e-6), 1 / 2.4) - .055)
        for nm, v in (("BC", c), ("N", N * .5 + .5), ("ORM", np.stack([a, rough, metal], -1))): Image.fromarray((np.clip(v[ix], 0, 1) * 255 + rng.random((n, n, 1)) * .9).clip(0, 255).astype(np.uint8)).save(f"{OUT}/T_{WHO}_{s.name}_{nm}.png")
        print(f"PAINT {s.name}: {n}px, sculpt pixels repaired {getattr(s, 'miss', 0):.2%}", flush=True)


def mix(a, b, t): return a + (np.asarray(b, f32) - a) * np.asarray(t)[..., None]


def jacket():
    s = Cloth("Jacket"); P = s.P; x, y, z = P[..., 0], P[..., 1], P[..., 2]; K1, K2 = s.kind == 1, s.kind == 2; zipt = np.zeros_like(K1)
    plainp = s.kind == 0; blot = fbm(P, .16, 4, 0); fine = fbm(P, .018, 3, 1); cr = 1 - np.abs(fbm(P, .05, 4, 2, (1, 1, .55))).clip(0, 1.2) / 1.2; s.h += .00038 * cr ** 8 * step(.4, 1, cr) * step(-.2, 1.2, blot) + .00014 * fine      # worn-in creases
    s.h -= K1 * .0011 * gauss(s.d, .0011); s.h += K1 * (s.side == 1) * .00055 * step(.0095, .0080, s.d); s.pucker(K1 | K2); s.h += K2 * .00035 * step(.0080, .0066, s.d)
    t = s.stitch(K1 & (s.side == 1), .0022) + s.stitch(K1 & (s.side == 1), .0078) + s.stitch(K2, .0056)
    col = np.ones(P.shape, f32) * lin((70, 70, 54)); col = mix(col, lin((84, 83, 66)), step(-.4, 1.6, blot) * .45); col = mix(col, lin((55, 57, 44)), step(.2, 1.8, -blot) * .40); col *= (1 + .07 * fine)[..., None]
    near = (np.exp(-s.d / .004) * (K1 | K2)); hi = nd.gaussian_filter(s.h, 3); ridge = step(.00012, .0007, hi - nd.gaussian_filter(hi, 14)); fade = np.clip(near * (.55 + .35 * fine) + .5 * ridge * (K1 | K2) * np.exp(-s.d / .014) + .12 * step(.7, 1, cr) * (.6 + .4 * blot), 0, 1); col = mix(col, lin((120, 116, 96)), fade * .62)
    top = step(1.46, 1.58, z) * (.65 + .35 * blot).clip(0, 1); col = mix(col, lin((102, 100, 82)), top * .42); arm = np.abs(x); elbow = np.exp(-(((arm - .365) / .07) ** 2 + ((z - 1.25) / .07) ** 2)) * step(-.02, .05, y); col = mix(col, lin((106, 102, 84)), elbow * .5 * (.7 + .3 * fine).clip(0, 1))
    grime = np.clip(step(.93, .845, z) * .55 * (.7 + .5 * blot) + step(.455, .515, arm) * .7 * (.75 + .4 * fine) + step(.75, .35, s.ao) * .45, 0, 1); col = mix(col, lin((40, 37, 27)), grime * .55)
    # where his name used to be: cloth the sun never reached, and the holes the stitching left
    a, b = (x + .116) / .058, (z - 1.386 + .10 * (x + .116)) / .0125; inside = (y < -.03) & s.sculpt & (z > 1.34) & (z < 1.43); e = np.maximum(np.abs(a), np.abs(b)); tape = inside * step(1.06, .97, e) * 1.0; col = mix(col, lin((46, 49, 36)), tape * .78); edge = inside * ((np.abs(np.abs(a) - .965) * .058 < .0007) & (np.abs(b) < .97) | (np.abs(np.abs(b) - .90) * .0125 < .0007) & (np.abs(a) < .97)); holes = edge * (np.sin(np.where(np.abs(np.abs(b) - .90) * .0125 < .0007, x, z) / .0034 * 2 * np.pi) > .2); col = mix(col, lin((24, 24, 16)), holes * .8); s.h -= .0003 * holes; s.h += inside * .0003 * gauss(e - 1.03, .05) * (.5 + .5 * fine)
    col = mix(col, lin((108, 104, 82)), np.clip(t, 0, 1) * .75); col = mix(col, lin((30, 29, 20)), np.clip(K1 * gauss(s.d, .0010), 0, 1) * .65)
    s.finish(col, np.clip(.86 + .05 * fine - .10 * grime + .05 * fade, .6, .98), occ=.9)


def trousers():
    s = Cloth("Trousers"); P = s.P; x, y, z = P[..., 0], P[..., 1], P[..., 2]; K1, K2 = s.kind == 1, s.kind == 2; hem = K2 & (z < .25); waist = K2 & (z > .9); blot, fine = fbm(P, .18, 4, 1), fbm(P, .016, 3, 2); cr = 1 - np.abs(fbm(P, .05, 4, 0, (1, 1, .6))).clip(0, 1.2) / 1.2
    s.h += .00032 * cr ** 8 * step(.4, 1, cr) * step(-.2, 1.2, blot) + .00013 * fine - K1 * .0010 * gauss(s.d, .0011) + K1 * (s.side == 1) * .0006 * step(.0090, .0076, s.d) + hem * .0007 * step(.0265, .0245, s.d) + waist * .0007 * step(.040, .038, s.d); s.pucker(K1, .012, .0006); s.pucker(hem, .026, .0007, .011)
    t = s.stitch(K1 & (s.side == 1), .0020) + s.stitch(K1 & (s.side == 1), .0072) + s.stitch(hem, .0232) + s.stitch(waist, .036) + s.stitch(waist, .003)
    col = np.ones(P.shape, f32) * lin((47, 48, 52)); col = mix(col, lin((62, 62, 64)), step(-.3, 1.6, blot) * .45); col *= (1 + .09 * fine)[..., None]
    side = np.sign(x); knee = np.exp(-(((np.abs(x) - .125) / .075) ** 2 + ((z - .50) / .11) ** 2)) * step(.02, -.05, y); thigh = np.exp(-(((np.abs(x) - .115) / .07) ** 2 + ((z - .72) / .16) ** 2)) * step(.0, -.06, y); near = np.exp(-s.d / .004) * (K1 | K2); fade = np.clip(knee * .75 + thigh * .45 + near * .55 + .05 * step(.75, 1, cr), 0, 1) * (.8 + .18 * fine + .12 * blot); col = mix(col, lin((104, 102, 98)), fade.clip(0, 1) * .60)
    mud = np.clip(step(.30, .05, z) * (.75 + .7 * blot) + step(.18, .06, z) * .5 * (.6 + fine), 0, 1); col = mix(col, lin((58, 49, 37)), mud * .72); col = mix(col, lin((26, 25, 24)), np.clip(step(.7, .3, s.ao) * .5 + hem * gauss(s.d, .004) * .5, 0, 1))
    col = mix(col, lin((98, 92, 80)), np.clip(t, 0, 1) * .6); col = mix(col, lin((18, 18, 19)), np.clip(K1 * gauss(s.d, .0010), 0, 1) * .65); s.finish(col, np.clip(.84 + .05 * fine - .06 * mud, .6, .97), occ=.9)


def shirt():
    s = Cloth("Shirt"); P = s.P; fine, blot = fbm(P, .010, 3, 0), fbm(P, .12, 4, 2); cx, cz = P[..., 0], P[..., 2]; neck = (s.kind == 2) & (cz > 1.42) & (np.abs(cx) < .105); rib = neck * step(.0200, .0188, s.d); hem = (s.kind == 2) & (cz < .95)
    s.h += .0005 * rib + rib * .00028 * np.sin(s.s / .0024 * 2 * np.pi) - neck * .0005 * gauss(s.d - .0200, .0009) + hem * .0004 * step(.021, .0195, s.d) + .00010 * fine; t = s.stitch(neck, .0225, .0026, .001) + s.stitch(hem, .0190) + s.stitch(hem, .0165)
    heather = nd.gaussian_filter(rng.standard_normal(s.h.shape).astype(f32), (.6, 2.2)); heather /= heather.std(); col = np.ones(P.shape, f32) * lin((92, 93, 96)); col = mix(col, lin((128, 128, 130)), step(.4, 2.2, heather) * .5); col = mix(col, lin((58, 59, 62)), step(.4, 2.2, -heather) * .5); col *= (1 + .06 * blot)[..., None]
    sweat = neck * np.exp(-s.d / .03) * (.6 + .5 * blot).clip(0, 1); col = mix(col, lin((66, 64, 60)), sweat * .5); col = mix(col, lin((70, 70, 73)), np.clip(t, 0, 1) * .5); s.finish(col, np.clip(.90 + .04 * fine - .1 * sweat, .6, .98), occ=.85)


def boots():
    s = Cloth("Boots"); P = s.P; x, y, z = P[..., 0], P[..., 1], P[..., 2]; p = np.round(s.part); up, welt, mid, sole, tread, eye, lace = (p == i for i in range(7)); fine, blot, pore = fbm(P, .008, 3, 0), fbm(P, .05, 4, 1), fbm(P, .0022, 2, 2); wr = 1 - np.abs(fbm(P, .016, 3, 2, (.45, 1.6, 1))).clip(0, 1) ; flex = np.exp(-((y + .115) / .035) ** 2) + .7 * np.exp(-((z - .14) / .05) ** 2)
    s.h += up * (.00008 * pore + .00045 * flex * wr ** 5 + .00005 * fine) + lace * .00018 * np.sin((x + y * 1.3 + z) / .0016 * 2 * np.pi) + (mid | sole | tread) * .00010 * fine
    col = np.ones(P.shape, f32) * lin((66, 45, 31)); col = mix(col, lin((88, 62, 43)), step(-.2, 1.6, blot) * .5); col = mix(col, lin((38, 26, 19)), step(.0, 1.5, -blot) * .55)
    N = s.N; bend = np.abs(nd.gaussian_filter(N[..., 0], 2) - nd.gaussian_filter(N[..., 0], 9)) + np.abs(nd.gaussian_filter(N[..., 1], 2) - nd.gaussian_filter(N[..., 1], 9)); toe = step(-.15, -.225, y) * step(.09, .03, z); scuff = np.clip(step(.10, .40, bend) * .5 + toe * step(-.1, .9, fine + .4 * blot) * .8 + flex * step(.72, 1, wr) * .35, 0, 1) * up; col = mix(col, lin((128, 100, 76)), scuff * .6)
    rub = welt | mid | sole | tread; col[rub] = (lin((30, 28, 26)) * (1 + .12 * fine[..., None]))[rub]; col[welt] = (lin((74, 54, 38)) * (1 + .15 * fine[..., None]))[welt]; col[lace] = (lin((48, 38, 28)) * (1 + .2 * pore[..., None]))[lace]; col[eye] = lin((104, 92, 70))
    mud = np.clip(step(.065, .0, z) * (.7 + .8 * blot) + rub * .35 * (.7 + blot) + step(.65, .25, s.ao) * .5, 0, 1) * ~eye; col = mix(col, lin((72, 61, 46)), mud * .62); rough = np.where(up, .50 + .10 * pore + .22 * scuff - .05 * blot, .84); rough = np.where(eye, .42, rough) + .28 * mud; s.finish(col, rough.clip(.3, .97), np.where(eye, .9, 0).astype(f32) * (1 - mud), occ=1)


def hardware():
    s = Cloth("Hardware"); P = s.P; q = s.part; k = np.floor(q + .01); fr = q - k; fine, pore = fbm(P, .004, 3, 0), fbm(P, .0012, 2, 1); brass = k == 0; zipp = brass & (fr > .4); chip = k == 1; plate = chip & (fr > .2); led = k == 2; gold = k == 3; wear = step(.2, 1.4, fine)
    col = np.ones(P.shape, f32) * lin((84, 76, 58)); col = mix(col, lin((126, 112, 82)), wear * .6); metal = np.where(brass, .85, 0.).astype(f32); rough = .46 + .12 * pore; col[zipp] = lin((98, 92, 80)); c2 = mix(np.ones(P.shape, f32) * lin((46, 50, 42)), lin((112, 110, 100)), wear * .45); col[chip] = c2[chip]; metal[chip] = (wear * .6)[chip]; rough = np.where(chip, .55 - .12 * wear, rough); col[plate] = mix(np.ones(P.shape, f32) * lin((120, 118, 110)), lin((70, 68, 62)), wear * .5)[plate]; metal[plate] = .95
    u = P[..., 2]; col = np.where((plate & (np.sin(u / .0016 * 2 * np.pi) > .72))[..., None], lin((34, 34, 30)), col); col[led] = lin((255, 120, 20)); metal[led] = 0; rough = np.where(led, .25, rough); col[gold] = (lin((222, 180, 104)) * (1 - .08 * wear[..., None]))[gold]; metal[gold] = 1; rough = np.where(gold, .24 + .10 * wear, rough); s.h += .00002 * pore; s.finish(col, rough.clip(.15, .95), metal)


ALL = dict(Jacket=jacket, Trousers=trousers, Shirt=shirt, Boots=boots, Hardware=hardware)
if __name__ == "__main__":
    for n in sys.argv[1:] or ALL: ALL[n]()
