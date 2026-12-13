"""Paints Lily's clothes: an oatmeal sweatshirt with paint and graphite on it, faded jeans, rust wool socks. Plain Python with
numpy, scipy and pillow, like Mara's 4_paint.py, whose tools it uses. Writes tex/T_Lily_<set>_{BC,N,ORM}.png."""
import importlib.util as iu, os, sys
import numpy as np
from scipy import ndimage as nd
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Mara", "4_paint.py"); spec = iu.spec_from_file_location("mara", path); M = iu.module_from_spec(spec); spec.loader.exec_module(M); M.T.WHO = "Lily"
Cloth, fbm, noise, mix, lin, step, gauss, rng, f32, ARM = M.Cloth, M.fbm, M.noise, M.mix, M.lin, M.step, M.gauss, M.rng, M.f32, M.ARM


def grain(shape, size):
    g = nd.gaussian_filter(rng.standard_normal(shape).astype(f32), size); return g / g.std()


def jumper():
    s = Cloth("Jumper"); P = s.P; x, y, z = P[..., 0], P[..., 1], P[..., 2]; K1 = s.kind == 1; band = s.part > .5; blot, fine = fbm(P, .16, 4, 0), fbm(P, .010, 3, 1); fuzz = grain(s.h.shape, .8); M.light_under_hem(s, band)
    along, ang = M.around_arm(P); reach = np.linalg.norm(np.diff(ARM, axis=0), axis=1); sleeve = np.abs(x) > ARM[0][0] + .06; low = np.clip((along - reach[0]) / reach[1], 0, 1) * sleeve      # 0 at the elbow, 1 at the wrist
    rib = band * (.5 + .5 * np.cos(s.s / .0042 * 2 * np.pi)); s.h += .0008 * rib ** .8 * band + .00006 * fuzz + .00008 * fine - K1 * .0009 * gauss(s.d, .0012) + K1 * .0004 * gauss(s.d - .004, .0025); s.pucker(K1, .012, .0003); t = s.stitch(K1 & ~band, .0030) * .6
    pill = step(2.5, 3.3, grain(s.h.shape, 2.2)) * step(-.2, 1, blot); s.h += .0002 * pill
    col = np.ones(P.shape, f32) * lin((168, 157, 139)); col = mix(col, lin((186, 176, 158)), step(-.3, 1.7, blot) * .45); col = mix(col, lin((140, 128, 111)), step(.1, 1.8, -blot) * .40); col *= (1 + .035 * fine + .03 * fuzz)[..., None]; col *= (1 - .30 * band * (1 - rib) ** 1.5)[..., None]
    fleck = grain(s.h.shape, 1.2); col = mix(col, lin((120, 108, 92)), step(1.9, 2.9, fleck) * .45)
    # What she works with: graphite rubbed into the forearms, paint wiped on the front and the cuffs.
    rub = np.clip(low * (.35 + .5 * fbm(P, .035, 4, 2)) * step(0, -.04, y), 0, 1); col = mix(col, lin((84, 82, 82)), rub * .50)
    front = step(.02, -.06, y) * step(1.18, 1.02, z) * ~sleeve; where = np.clip(front * .9 + low * 1.0, 0, 1); wet = np.zeros(z.shape, f32); group = fbm(P + .9, .085, 3, 1); group = step(.5, 1.3, group / max(float(group.std()), 1e-6))      # marks come in a few groups, not evenly
    for i, (c, big, cut) in enumerate((((44, 74, 112), .034, 1.35), ((158, 74, 40), .022, 1.75), ((196, 150, 58), .010, 2.2), ((62, 92, 70), .028, 1.75), ((206, 200, 188), .012, 2.1))):
        n = fbm(P + np.array([i * .37, i * .21, i * .53]), big, 3, i % 3, (1, 1, .55)); m = step(cut, cut + .18, n / max(float(n.std()), 1e-6)) * where * group * (.70 + .35 * np.clip(fine, -1, 1)); col = mix(col, lin(c), np.clip(m, 0, 1) * .85); wet = np.maximum(wet, m)
    s.h += .00012 * wet; col = mix(col, lin((82, 72, 60)), np.clip(K1 * gauss(s.d, .0010) * .5 + step(.7, .3, s.ao) * .35, 0, 1)); col = mix(col, lin((146, 134, 116)), np.clip(t, 0, 1) * .5)
    s.finish(col, np.clip(.92 + .03 * fine - .25 * wet, .5, 1), occ=.9)


def trousers():
    s = Cloth("Trousers"); P = s.P; x, y, z = P[..., 0], P[..., 1], P[..., 2]; K1 = s.kind == 1; hem = (s.kind == 2) & (z < .2); blot, fine = fbm(P, .15, 4, 1), fbm(P, .012, 3, 2); cr = 1 - np.abs(fbm(P, .045, 4, 0, (1, 1, .6))).clip(0, 1.2) / 1.2; slub = fbm(P, .006, 3, 1, (1, 1, .12))
    s.h += .00024 * cr ** 8 * step(.4, 1, cr) + .00008 * fine - K1 * .0009 * gauss(s.d, .0011) + K1 * .0005 * gauss(s.d - .004, .003) + hem * .0007 * step(.0170, .0150, s.d); s.pucker(K1, .009, .0005); s.pucker(hem, .014, .0007, .008); t = s.stitch(hem, .0135) + s.stitch(K1 & (s.side == 1), .0022) + s.stitch(K1 & (s.side == 1), .0082)
    col = np.ones(P.shape, f32) * lin((62, 80, 106)); col = mix(col, lin((82, 102, 128)), step(-.3, 1.6, blot) * .5); col *= (1 + .07 * fine + .10 * slub)[..., None]
    thigh = np.exp(-(((np.abs(x) - .11) / .06) ** 2 + ((z - .62) / .16) ** 2)) * step(.02, -.05, y); knee = np.exp(-(((np.abs(x) - .12) / .06) ** 2 + ((z - .47) / .07) ** 2)) * step(.02, -.05, y); seat = np.exp(-((z - .80) / .10) ** 2) * step(.02, .08, y)
    fade = np.clip(thigh * .55 + knee * .75 + seat * .4 + K1 * np.exp(-s.d / .005) * .45 + hem * np.exp(-s.d / .003) * .8 + cr ** 10 * .12, 0, 1) * (.8 + .25 * slub); col = mix(col, lin((142, 158, 176)), np.clip(fade, 0, 1) * .72)
    n = fbm(P + .7, .012, 3, 0); g = fbm(P + .3, .09, 3, 1); dab = step(1.9, 2.1, n / max(float(n.std()), 1e-6)) * np.clip(thigh * 1.6, 0, 1) * step(.9, 1.4, g / max(float(g.std()), 1e-6)); col = mix(col, lin((200, 192, 178)), dab * .8)
    col = mix(col, lin((26, 34, 48)), np.clip(step(.7, .3, s.ao) * .5 + K1 * gauss(s.d, .001) * .55, 0, 1)); col = mix(col, lin((164, 112, 58)), np.clip(t, 0, 1) * .8); s.finish(col, np.clip(.86 + .05 * fine, .7, .97), occ=.9)


def feet():
    s = Cloth("Feet"); P = s.P; z = P[..., 2]; u = np.arctan2(P[..., 0] - .145, P[..., 1]) * .045; st, leg = M.knit(u, np.where(z > .06, z, P[..., 1]) + noise(P, .05, 0) * .0008, .0042, .0034); blot, fine, fuzz = fbm(P, .05, 4, 1), fbm(P, .005, 3, 0), grain(s.h.shape, .8)
    s.h += .0006 * st + .00008 * fuzz; col = np.ones(P.shape, f32) * lin((118, 66, 46)); col = mix(col, lin((142, 88, 62)), step(-.3, 1.6, blot) * .4); col *= (1 + .06 * fine + .04 * fuzz)[..., None]; col *= (1 - .40 * (1 - np.clip(st, 0, 1)) ** 1.5)[..., None]
    worn = step(.02, .0, z) * (.5 + .5 * blot); col = mix(col, lin((70, 50, 40)), np.clip(worn * .5 + step(.7, .3, s.ao) * .4, 0, 1)); s.finish(col, np.full(z.shape, .95, f32), occ=.95)


ALL = dict(Jumper=jumper, Trousers=trousers, Feet=feet)
if __name__ == "__main__":
    for n in sys.argv[1:] or ALL: ALL[n]()
