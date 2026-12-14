"""Paints the folded clothes with each character's own paint script, and adds what real folds do to cloth: the crests are rubbed
paler, the valleys hold shade and dirt. Also writes the textures that say which limb a fold belongs to.

python paint.py <who> <idle|bent> <set> ...      reads <CLOTHES_WORK>/<who>/<pose>/tex, writes T_<Who>_<set>_{BC,N,ORM}.png there"""
import glob, importlib.util as iu, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
WORK = os.environ["CLOTHES_WORK"]; who, pose = sys.argv[1:3]; Who = who.capitalize(); HOME = f"{WORK}/{who}"; os.environ["ELIAS_WORK"] = f"{HOME}/{pose}"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); src = glob.glob(f"{ROOT}/Art/Characters/{Who}/*_paint.py")[0]
s = iu.spec_from_file_location("paint", src); M = iu.module_from_spec(s); s.loader.exec_module(M); Cloth = M.Cloth; step = M.step; plain = Cloth.finish
# how much the crests fade, how dark the valleys get
WEAR = {"Jacket": (.34, .42), "Trousers": (.30, .40), "Jumper": (.10, .30)}


def finish(s, col, rough, metal=None, occ=1.0):
    if s.name in WEAR:
        px = s.m / s.size; bent = np.zeros_like(s.h)
        for mm, k in ((2.2, .45), (6., .55)):
            f = mm / 1000 / px; x, y = nd.gaussian_filter(s.N[..., 0], f), nd.gaussian_filter(s.N[..., 1], f); bent += k * (np.gradient(x, axis=1) - np.gradient(y, axis=0)) / px
        fine = M.fbm(s.P, .012, 3, 1); pale, dark = WEAR[s.name]; up = step(18, 95, bent) * (.75 + .45 * fine).clip(0, 1.2); down = step(12, 80, -bent)
        grey = col.mean(-1, keepdims=True); col = col + (col * .55 + grey * .45 + .035) * (pale * up)[..., None]; col = col * (1 - dark * down)[..., None]; s.ao = s.ao * (1 - .35 * down); rough = np.clip(rough - .05 * up, .3, 1)
    plain(s, col, rough, metal, occ=min(1., occ + .1))


Cloth.finish = finish
for n in sys.argv[3:]:
    M.ALL[n]()
    if pose == "idle":
        z = np.load(f"{HOME}/masks.npz"); uv, w = z[n + "/uv"], z[n + "/w"]; S = 512; out = np.zeros((S, S, 4), np.float32); ok = np.zeros((S, S), bool)
        for t, q in zip(uv, w):                          # each triangle of the layout, filled with its points' values
            p = t * [S, -S] + [0, S]; lo = np.floor(p.min(0)).astype(int).clip(0, S - 1); hi = np.ceil(p.max(0)).astype(int).clip(0, S - 1); X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1) + .5, np.arange(lo[1], hi[1] + 1) + .5)
            a, b, c = p; d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(d) < 1e-9: continue
            v = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / d; u = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / d; m = (v > -.6) & (u > -.6) & (u + v < 1.6); m &= ~ok[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] | ((v >= 0) & (u >= 0) & (u + v <= 1))
            out[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1][m] = ((1 - u - v)[..., None] * q[0] + v[..., None] * q[1] + u[..., None] * q[2])[m]; ok[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] |= m
        out = out[tuple(nd.distance_transform_edt(~ok, return_distances=False, return_indices=True))]; Image.fromarray((out.clip(0, 1) * 255).astype(np.uint8), "RGBA").save(f"{HOME}/idle/tex/T_{Who}_{n}_Limbs.png")
