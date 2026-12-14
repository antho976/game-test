"""Pictures for what a shot leaves behind: holes, blood, smoke, muzzle fire. Each picture holds four versions, two by two.
Run: ~/tools/kimodo/venv-gpu/bin/python Art/Weapons/make_fx_textures.py   ->  Art/Weapons/Textures/T_*.png"""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Textures"); os.makedirs(OUT, exist_ok=True)
S = 512                                                    # one version
R = np.random.default_rng(41)
Y, X = np.mgrid[0:S, 0:S]; U, V = (X + .5) / S * 2 - 1, (Y + .5) / S * 2 - 1
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def noise(scale, octaves=5, keep=.55):
    """Soft noise, 0..1. scale: size of the largest blobs as a part of the picture."""
    out, total, k = np.zeros((S, S)), 0, 1.
    for o in range(octaves):
        n = gaussian_filter(R.standard_normal((S, S)), max(.5, S * scale / 2 ** o / 2), mode="wrap"); n /= n.std() + 1e-9; out += n * k; total += k * k; k *= keep
    return np.clip(out / np.sqrt(total) * .22 + .5, 0, 1)


def ragged(amount, spikes, sharp=1.):
    """Distance from the middle, with an edge that breaks out unevenly by direction."""
    a, r = np.arctan2(V, U), np.hypot(U, V); turn = np.linspace(-np.pi, np.pi, 721); e = np.zeros(721)
    for k in spikes: e += np.cos(turn * k + R.uniform(0, 6.28)) * R.uniform(.5, 1) / len(spikes)
    e = np.sign(e) * np.abs(e) ** sharp
    return r * (1 + amount * np.interp(a, turn, e))


def normal(height, strength):
    gy, gx = np.gradient(gaussian_filter(height, .8)); n = np.dstack([-gx * strength, gy * strength, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return n * .5 + .5


def sheet(name, make, kinds):
    """make() -> dict of pictures; laid out two by two."""
    four = [make() for _ in range(4)]
    for k in kinds:
        p = np.vstack([np.hstack([four[0][k], four[1][k]]), np.hstack([four[2][k], four[3][k]])]); p = np.clip(p, 0, 1)
        Image.fromarray((p * 255 + .5).astype(np.uint8)).save(f"{OUT}/T_{name}_{k}.png")
    print(name)


def rgba(c, a): return np.dstack([np.broadcast_to(np.asarray(c, float) if np.ndim(c) == 1 else c, (S, S, 3)), a])
def mix(a, b, t): return np.asarray(a, float) * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def stone():
    r, n, fine = ragged(.34, (2, 3, 5, 7, 11)), noise(.10), noise(.02, 3)
    bowl = 1 - step(.10, .52, r + (n - .5) * .25); core = 1 - step(.06, .14, np.hypot(U, V) + (fine - .5) * .05); dust = np.exp(-(np.hypot(U, V) / .42) ** 2) * (.35 + n * .5)
    c = mix(mix((.50, .48, .45), (.70, .68, .64), n), (.025, .023, .02), core); a = np.clip(np.maximum(step(.05, .25, bowl), dust * .45), 0, 1) * (1 - step(.78, .95, np.hypot(U, V)))
    return dict(D=rgba(c * (.8 + fine[..., None] * .4), a), N=normal(-(bowl ** .6) * 9 - core * 8 + fine * 1.6 * bowl + n * 2 * bowl, 1.1))
def metal():
    r, q, n = ragged(.10, (3, 4, 7)), np.hypot(U, V), noise(.05)
    hole = 1 - step(.20, .25, r); lip = np.exp(-((r - .31) / .07) ** 2); bare = 1 - step(.36, .52, r + (n - .5) * .22); soot = np.exp(-(q / .5) ** 2) * .5
    c = mix(mix((.03, .03, .03), (.62, .60, .57), bare * (.75 + n * .4).clip(0, 1)), (.003, .003, .003), hole); a = np.maximum(np.maximum(bare, hole), soot) * (1 - step(.75, .95, q))
    return dict(D=rgba(c, a), N=normal(lip * 10 - hole * 14, 1.0))
def wood():
    grain = map_coordinates(noise(.04, 4), [Y * .12 + 60, X * 1.0], order=1, mode="wrap"); x, y = U, V * .42; r = np.hypot(x, y * (1 + (grain - .5) * 1.6)); q = np.hypot(U, V)
    split = 1 - step(.08, .19, r + (grain - .5) * .14); core = 1 - step(.05, .10, np.hypot(U, V * .8) + (grain - .5) * .04)
    c = mix(mix((.42, .28, .15), (.72, .54, .34), grain), (.012, .009, .006), core); a = np.maximum(split, core) * (1 - step(.75, .95, q))
    return dict(D=rgba(c * (.7 + grain[..., None] * .5), a), N=normal(-split * 7 - core * 9 + grain * 5 * split, 1.0))
def earth():
    r, n, fine = ragged(.30, (2, 3, 5, 9)), noise(.09), noise(.018, 3); bowl = 1 - step(.12, .60, r + (n - .5) * .3); core = 1 - step(.04, .22, r)
    c = mix(mix((.10, .075, .05), (.17, .13, .09), fine), (.012, .009, .007), core); a = step(.08, .4, bowl) * .92 * (1 - step(.75, .95, np.hypot(U, V)))
    return dict(D=rgba(c, a), N=normal(-(bowl ** .7) * 10 + fine * 5 * bowl + np.exp(-((r - .52) / .10) ** 2) * 4, 1.0))
def glass():
    q, a = np.hypot(U, V), np.arctan2(V, U); line = np.zeros((S, S)); rays = np.sort(R.uniform(-np.pi, np.pi, 15))
    for t in rays:
        far, bend = R.uniform(.35, .92), R.uniform(-.25, .25); d = np.abs(np.angle(np.exp(1j * (a - t - bend * q)))) * q; line = np.maximum(line, np.exp(-(d / .0055) ** 2) * (1 - step(far * .8, far, q)))
    for k in (.16, .29, .46):
        rr = ragged(.10, (5, 8, 13)); line = np.maximum(line, np.exp(-((rr - k * R.uniform(.9, 1.1)) / .006) ** 2) * (noise(.10) > .47) * (1 - k))
    crush = (1 - step(.06, .16, q + (noise(.03) - .5) * .12)); hole = 1 - step(.035, .05, ragged(.2, (3, 5, 7)))
    c = mix(np.full((S, S, 3), .82), (.01, .01, .01), hole); al = np.clip(line * .8 + crush * .75 + hole, 0, 1)
    return dict(D=rgba(c, al), N=normal(line * 4 + crush * noise(.015, 3) * 8, 1.0))
def spots(count, near, far, big, lean=0.):
    """Drops thrown out of the middle: long ones the further they flew."""
    f = np.zeros((S, S))
    for _ in range(count):
        t, d = R.uniform(0, 6.283), near + (far - near) * R.uniform() ** 1.5; s = big * R.uniform(.12, 1) ** 2.2 * (1 - d * .55); x, y = U - np.cos(t) * d, V - np.sin(t) * d
        along, over = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t); f = np.maximum(f, 1 - np.hypot(along / (1 + lean * d * 3), over) / max(s, .004))
    return f
def splat():
    r = ragged(.42, (2, 3, 5, 8, 13), 1.2); body = 1.0 - r / .34; f = np.maximum(body, spots(110, .10, .88, .085, .9)) + (noise(.03, 3) - .5) * .18
    wet = step(0, .10, f) * (1 - step(.86, .97, np.hypot(U, V))); thick = step(.05, .7, f); rim = np.exp(-((f - .06) / .05) ** 2)
    return dict(D=rgba(mix((.105, .006, .004), (.028, .0015, .001), np.clip(thick + rim * .6, 0, 1)) ** (1 / 2.2), wet * (.80 + thick * .2)), N=normal(thick * 4, 1.0))
def pool():
    r = ragged(.24, (1, 2, 3, 5)); f = 1 - (r + (noise(.14) - .5) * .30) / .66; wet = step(0, .035, f) * (1 - step(.90, .98, np.hypot(U, V)))
    return dict(D=rgba((np.full((S, S, 3), 1.) * np.array((.034, .0018, .0012))) ** (1 / 2.2), wet), N=normal(step(0, .12, f) * 7, 1.0), M=np.clip(f, 0, 1)[..., None].repeat(3, 2))
def puff():
    n, q = noise(.16, 6, .62), np.hypot(U, V); lump = noise(.30, 2); a = (.35 + .65 * step(.25, .72, n)) * (1 - step(.12, .88, q + (lump - .5) * .45 + (n - .5) * .35)) * (1 - step(.75, .97, q)); a = gaussian_filter(a, 1.5)
    return dict(M=np.dstack([a, np.clip(gaussian_filter(n, 2) * 1.1, 0, 1), np.zeros_like(a)]))
def flash():
    """Seen from the side: the fire leaves the muzzle at the left edge and is gone to the right."""
    x, y = (U + 1) / 2, V; n = noise(.07, 5, .62); reach = R.uniform(.62, .9); wide = .30 * np.sqrt(np.clip(x * 3, 0, 1)) * (1 - step(.15, reach, x)) + .015
    f = 1 - np.abs(y + (n - .5) * .35 * x) / wide; f = np.clip(f, 0, 1) * (1 - step(reach * .6, reach, x + (n - .5) * .5)) * step(0, .03, x); core = np.clip(f * 1.6 - .55, 0, 1) * (1 - step(.05, .45, x))
    return dict(M=np.dstack([f * (.45 + n * .8), core, np.zeros_like(f)]))
def star():
    """Seen from behind or the front: uneven tongues around the muzzle."""
    n, q = noise(.06, 5, .6), np.hypot(U, V); r = ragged(.75, (3, 4, 5, 7), .8) + (n - .5) * .30; f = np.clip(1 - r / .62, 0, 1) ** 1.3 * (1 - step(.7, .95, q))
    return dict(M=np.dstack([f * (.5 + n * .8), np.clip(1 - q / .20, 0, 1) ** 2, np.zeros_like(f)]))


for name, make, kinds in (("HoleStone", stone, "DN"), ("HoleMetal", metal, "DN"), ("HoleWood", wood, "DN"), ("HoleEarth", earth, "DN"), ("HoleGlass", glass, "DN"), ("BloodSplat", splat, "DN"), ("BloodPool", pool, "DNM"), ("Puff", puff, "M"), ("Flash", flash, "M"), ("FlashStar", star, "M")): sheet(name, make, kinds)
W = []
for n in ("HoleStone_D", "HoleMetal_D", "HoleWood_D", "HoleEarth_D", "HoleGlass_D", "BloodSplat_D", "BloodPool_D", "Puff_M", "Flash_M", "FlashStar_M"):
    i = Image.open(f"{OUT}/T_{n}.png").resize((420, 420)); b = Image.new("RGB", i.size, (112, 110, 106) if i.mode == "RGBA" else (0, 0, 0)); b.paste(i, (0, 0), i if i.mode == "RGBA" else None); W.append(b)
p = Image.new("RGB", (2100, 840)); [p.paste(b, (k % 5 * 420, k // 5 * 420)) for k, b in enumerate(W)]
os.makedirs("Saved/WeaponsFbx", exist_ok=True); p.save("Saved/WeaponsFbx/fx.png")
