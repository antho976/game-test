"""Paints Mara's clothes: knitted stitches that follow the garment, ribs, soft cotton, felt, the enamel chip. Plain Python with
numpy, scipy and pillow, like Elias's 7_paint.py, whose tools it uses. Writes tex/T_Mara_<set>_{BC,N,ORM}.png."""
import importlib.util as iu, os, sys
import numpy as np
from scipy import ndimage as nd
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Elias", "7_paint.py"); spec = iu.spec_from_file_location("paint", path); T = iu.module_from_spec(spec); spec.loader.exec_module(T); T.WHO = "Mara"
Cloth, fbm, noise, mix, lin, step, gauss, rng, f32 = T.Cloth, T.fbm, T.noise, T.mix, T.lin, T.step, T.gauss, T.rng, T.f32
BODY = np.load(os.environ["ELIAS_WORK"] + "/tex/body.npz"); ARM, CHEST = BODY["arm"], BODY["chest"]


def around_arm(P):
    """Distance along the arm, and distance round it, for points on either sleeve."""
    a = P.reshape(-1, 3).copy(); side = np.sign(a[:, 0]); a[:, 0] = np.abs(a[:, 0]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ARM, axis=0), axis=1))]; best = np.full(len(a), 9., f32); along, ang = np.zeros(len(a), f32), np.zeros(len(a), f32)
    for i in range(2):
        d = (ARM[i + 1] - ARM[i]) / (L[i + 1] - L[i]); q = a - ARM[i]; t = q @ d; tt = np.clip(t, -9 if i == 0 else 0, L[i + 1] - L[i] if i == 0 else 9); r = q - np.outer(tt, d); dist = np.linalg.norm(r, axis=1); u = np.cross(d, [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(d, u)
        m = dist < best; best[m] = dist[m]; along[m] = (L[i] + tt)[m]; ang[m] = np.arctan2(r @ w, r @ u)[m]
    return along.reshape(P.shape[:-1]), (ang * side).reshape(P.shape[:-1])


def knit(u, v, w=.0046, h=.0037):
    """Plain stocking stitch: columns of V shapes. u runs across the columns, v along them, in metres."""
    x = (u / w) % 1; q = np.abs(x - .5) * 2; leg = np.sin(np.pi * ((x * 2) % 1)) ** .7; return leg * (.58 + .42 * np.cos(2 * np.pi * (v / h + .62 * q))), leg


def light_under_hem(s, band):
    """The cloth tucked behind the hem band bakes almost black. Paint it like the rest, in case a sliver of it shows."""
    z, mid = s.P[..., 2], np.abs(s.P[..., 0]) < .25; top = z[band & mid & (z < CHEST[2] - .2)].max(); m = ~band & mid & (z < top + .006); s.ao[m] = np.maximum(s.ao[m], .82)


def jumper():
    s = Cloth("Jumper"); P = s.P; x, y, z = P[..., 0], P[..., 1], P[..., 2]; K1, K2 = s.kind == 1, s.kind == 2; band = s.part > .5
    light_under_hem(s, band)
    panel = np.zeros(int(s.tris[:, 6].max()) + 2, int); panel[s.tris[:, 6].astype(int) + 1] = s.tris[:, 8]; sleeve = (panel[s.isl] >= 2) & ~band; along, ang = around_arm(P); cy = CHEST[1] - .01
    bend = noise(P, .09, 0) * .0016 + noise(P, .03, 1) * .0005                                                                   # rows are never perfectly level
    u = np.where(sleeve, ang * .062, np.arctan2(x, -(y - cy)) * .165) + noise(P, .07, 2) * .0007; v = np.where(sleeve, along, z - .55 * np.abs(y - cy)) + bend
    st, leg = knit(u, v); st, leg = st * ~band, leg * ~band; fuzz = rng.standard_normal(s.h.shape).astype(f32); fuzz = nd.gaussian_filter(fuzz, .8); fuzz /= fuzz.std(); blot, fine = fbm(P, .15, 4, 0), fbm(P, .012, 3, 1)
    rib = band * (.5 + .5 * np.cos(s.s / .0056 * 2 * np.pi)); s.h += .00075 * st + .0011 * rib ** .8 * band + .00006 * fuzz - K1 * .0010 * gauss(s.d, .0016) + K1 * .0005 * gauss(s.d - .0045, .0028)
    col = np.ones(P.shape, f32) * lin((108, 66, 48)); col = mix(col, lin((134, 88, 64)), step(-.3, 1.7, blot) * .35); col = mix(col, lin((80, 46, 36)), step(.1, 1.8, -blot) * .40)
    fleck = nd.gaussian_filter(rng.standard_normal(s.h.shape).astype(f32), 1.5); fleck /= fleck.std(); col = mix(col, lin((164, 120, 90)), step(1.5, 2.6, fleck) * .55); col = mix(col, lin((70, 34, 28)), step(1.5, 2.6, -fleck) * .55); col *= (1 + .05 * fine + .03 * fuzz)[..., None]
    gap = np.where(band, 1 - rib, 1 - np.clip(st, 0, 1)); col *= (1 - np.where(band, .34, .42) * gap ** 1.5)[..., None]                # shadow between the stitches
    worn = np.clip((sleeve & (np.abs(along - np.linalg.norm(ARM[1] - ARM[0])) < .06)) * .22 * (.6 + .3 * blot), 0, 1); col = mix(col, lin((140, 98, 74)), worn); col = mix(col, lin((44, 22, 18)), np.clip(K1 * gauss(s.d, .0012) * .5 + step(.7, .3, s.ao) * .35, 0, 1))
    s.finish(col, np.clip(.93 + .03 * fine, .8, 1), occ=.9)


def trousers():
    s = Cloth("Trousers"); P = s.P; x, y, z = P[..., 0], P[..., 1], P[..., 2]; K1, K2 = s.kind == 1, s.kind == 2; hem = K2 & (z < .2); blot, fine = fbm(P, .17, 4, 1), fbm(P, .014, 3, 2); cr = 1 - np.abs(fbm(P, .05, 4, 0, (1, 1, .6))).clip(0, 1.2) / 1.2
    s.h += .00022 * cr ** 8 * step(.4, 1, cr) * step(-.2, 1.2, blot) + .00009 * fine - K1 * .0008 * gauss(s.d, .0011) + hem * .0005 * step(.0215, .0195, s.d); s.pucker(K1, .010, .0004); s.pucker(hem, .020, .0005, .011); t = s.stitch(hem, .0180) + s.stitch(K1 & (s.side == 1), .0024) * .5
    col = np.ones(P.shape, f32) * lin((50, 53, 62)); col = mix(col, lin((66, 69, 78)), step(-.3, 1.6, blot) * .45); col *= (1 + .08 * fine)[..., None]
    knee = np.exp(-(((np.abs(x) - .12) / .07) ** 2 + ((z - .46) / .10) ** 2)) * step(.02, -.05, y); col = mix(col, lin((92, 94, 102)), np.clip(knee * .5 + K1 * np.exp(-s.d / .004) * .35, 0, 1) * (.8 + .2 * fine) * .55)
    lint = nd.gaussian_filter(rng.standard_normal(s.h.shape).astype(f32), 1.0); lint /= lint.std(); col = mix(col, lin((128, 124, 120)), step(3.1, 3.7, lint) * .5); col = mix(col, lin((24, 25, 30)), np.clip(step(.7, .3, s.ao) * .5 + K1 * gauss(s.d, .001) * .5, 0, 1)); col = mix(col, lin((38, 40, 48)), np.clip(t, 0, 1) * .5)
    s.finish(col, np.clip(.88 + .04 * fine, .7, .97), occ=.9)


def feet():
    s = Cloth("Feet"); P = s.P; q = np.round(s.part); up, rim, sole, sock = (q == i for i in range(4)); z = P[..., 2]; fine, blot, fib = fbm(P, .006, 3, 0), fbm(P, .05, 4, 1), fbm(P, .0016, 3, 2, (.5, 1.4, 1))
    u = np.arctan2(P[..., 0] - .145, P[..., 1]) * .04; ribs = np.sin(u / .0028 * 2 * np.pi); s.h += up * (.00022 * fib + .0002 * fine) + rim * .00018 * fib + sock * (.00022 * ribs + .00006 * fine) + sole * .00008 * fine
    col = np.ones(P.shape, f32) * lin((104, 98, 90)); col = mix(col, lin((134, 127, 116)), step(.1, 1.8, fib) * .5); col = mix(col, lin((76, 71, 65)), step(0, 1.6, -blot) * .5)
    col[rim] = (lin((70, 62, 56)) * (1 + .15 * fib[..., None]))[rim]; col[sole] = (lin((52, 48, 44)) * (1 + .12 * fine[..., None]))[sole]; col[sock] = (lin((150, 144, 132)) * (1 + .07 * fine + .08 * ribs)[..., None])[sock]
    dirt = np.clip(step(.022, .0, z) * (.5 + .6 * blot) * (up | sole) + step(.7, .3, s.ao) * .4, 0, 1); col = mix(col, lin((48, 43, 37)), dirt * .5); s.finish(col, np.where(sole, .80, .94).astype(f32), occ=.95)


def hardware():
    s = Cloth("Hardware"); P = s.P; q = np.round(s.part); gasket, shell, light, gold = (q == i for i in range(4)); fine, pore = fbm(P, .004, 3, 0), fbm(P, .0012, 2, 1); wear = step(.4, 1.6, fine)
    col = np.ones(P.shape, f32) * lin((30, 30, 31)); col[shell] = (lin((214, 207, 190)) * (1 - .05 * wear[..., None]))[shell]; col[light] = lin((255, 120, 20)); col[gold] = (lin((222, 180, 104)) * (1 - .08 * wear[..., None]))[gold]      # the light's orange only tells the material where to glow
    rough = np.where(gasket, .7, np.where(shell, .30 + .08 * wear, np.where(gold, .22 + .10 * wear, .25))).astype(f32); s.h += .000015 * pore; s.finish(col, rough, gold.astype(f32))


ALL = dict(Jumper=jumper, Trousers=trousers, Feet=feet, Hardware=hardware)
if __name__ == "__main__":
    for n in sys.argv[1:] or ALL: ALL[n]()
