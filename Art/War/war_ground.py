"""The land of the War set: one height function, the trench cut into it, the hollow in front of the gate, and the standing water."""
from war_lib import *

# ---------------------------------------------------------------- where the trench runs
_X = np.linspace(-12, 46, 5801); _Y = np.interp(_X, [0, 10, 13, 22, 25, 34], [0, 0, 1.6, 1.6, 0, 0])
_k = np.exp(-(np.arange(-90, 91) / 100 / .28) ** 2 / 2); _Y = np.convolve(np.pad(_Y, 90, mode="edge"), _k / _k.sum(), "valid"); _D = np.gradient(_Y, _X); _S = np.r_[0, np.cumsum(np.hypot(np.diff(_X), np.diff(_Y)))]
def mid(x): return np.interp(x, _X, _Y)
def slope(x): return np.interp(x, _X, _D)
def arc(x): return np.interp(x, _X, _S)
def side(x, s, out=0.0, z=0.0):
    """A place along the trench: s=+1 the north wall (y+), -1 the south; out = metres from the middle line. Gives position and the yaw that turns local +y into that wall."""
    t = float(slope(x)); l = math.hypot(1, t); n = (-t / l, 1 / l); return (x + n[0] * s * out, float(mid(x)) + n[1] * s * out, z), math.degrees(math.atan(t)) + (0 if s > 0 else 180)

# What holds the earth back, (from, to, what) in x. Bare earth comes further into the walkway.
NORTH = [(-3, .1, "bare"), (.1, 2.1, "planks"), (2.1, 4.1, "iron"), (4.1, 8.9, "step"), (8.9, 10.2, "mesh"), (10.2, 12.9, "planks"), (12.9, 14.7, "bare"), (14.7, 16.9, "iron"), (16.9, 19.0, "planks"), (19.0, 22.0, "mesh"), (22.0, 24.6, "iron"), (24.6, 27.2, "bags"), (27.2, 29.6, "mesh"), (29.6, 31.4, "bare"), (31.4, 33.6, "planks")]
SOUTH = [(-3, .4, "bare"), (.4, 3.0, "mesh"), (3.0, 5.2, "planks"), (5.2, 6.9, "bare"), (6.9, 9.9, "iron"), (9.9, 12.4, "mesh"), (12.4, 14.4, "planks"), (14.4, 16.2, "bare"), (16.2, 17.4, "iron"), (17.4, 19.6, "niche"), (19.6, 21.9, "iron"), (21.9, 24.4, "bags"), (24.4, 26.4, "planks"), (26.4, 28.4, "bare"), (28.4, 31.4, "iron"), (31.4, 33.6, "mesh")]
def zone(x, s, *kinds, soft=.12):
    m = np.zeros_like(np.asarray(x, float))
    for a, b, k in (NORTH if s > 0 else SOUTH):
        if k in kinds: m = np.maximum(m, step(a - soft, a + soft, x) * (1 - step(b - soft, b + soft, x)))
    return m

# ---------------------------------------------------------------- shell holes: x, y, radius, standing water (part of the depth)
HOLES = [(32.6, -10.2, 2.7, .42), (27.0, -8.9, 2.0, .5), (24.6, -16.6, 2.3, .35), (36.4, -18.5, 2.2, .5), (30.2, -16.6, 2.4, .35), (15.2, -9.6, 2.8, .45), (9.0, -13.0, 3.6, .4), (18.6, -20.5, 3.0, .5), (3.0, -9.0, 2.1, .5), (25.5, -23.5, 4.2, .4),
         (14.0, 10.8, 3.0, .45), (21.5, 8.9, 1.9, .5), (28.0, 11.5, 3.3, .4), (6.5, 9.0, 1.7, .4), (35.5, 15.5, 2.6, .5), (11.5, 19.5, 4.0, .4), (24.0, 19.5, 2.6, .45), (-6.5, 3.0, 2.0, .45), (-7.5, -8.0, 3.0, .4), (38.0, -13.2, 1.1, .4), (24.4, -10.6, 1.0, .4), (30.0, -12.9, .9, .4), (34.9, -14.4, 1.2, .5), (19.2, -11.6, 1.0, .4)]
_q = random.Random(77)
while len(HOLES) < 150:
    x, y = _q.uniform(-58, 98), _q.uniform(-78, 78); r = _q.choice((1.2, 1.8, 2.4, 3.0, 4.0, 5.5)) * _q.uniform(.8, 1.2)
    if -8 < x < 64 and abs(y) < 8 + r: continue
    if math.hypot(x, y - 30) < 8 + r or math.hypot(x - 41, y + 14) < 3.5 + r or abs(x - 48) < 14 and abs(y) < 16 + r: continue
    if any(math.hypot(x - a, y - b) < (r + c) * .75 for a, b, c, _ in HOLES): continue
    HOLES.append((x, y, r, _q.choice((0, .3, .4, .5, .55))))
while len(HOLES) < 215:                                                                  # what smaller things left, near the trench, full of rain
    x, y = _q.uniform(-4, 41), _q.uniform(5.2, 24) * _q.choice((-1, -1, 1)); r = _q.uniform(.35, .85)
    if x > 33 and abs(y) < 10.5 or math.hypot(x - 22, y + 14) < 3.4 or math.hypot(x, y - 30) < 8 or any(math.hypot(x - a, y - b) < r + c * 1.05 for a, b, c, _ in HOLES): continue
    HOLES.append((x, y, r, _q.uniform(.45, .7)))


def land(x, y, holes=True):
    """Height of the ground outside, before the trench and the hollow are cut."""
    x, y = np.asarray(x, float), np.asarray(y, float); P = np.stack([x, y], -1); d = np.abs(y - mid(x)); near = step(34.5, 33, x) * step(-9, -3, x)
    z = 2.02 + .42 * fbm(P, 17, 2, 3) * step(2, 9, d) + .13 * fbm(P, 3.1, 3, 5) + .045 * ridged(P, .8, 3, 7)
    z = z + near * (.26 * bump(d, 1.7, .9))
    if holes:
        for hx, hy, r, _ in HOLES:
            m = (np.abs(x - hx) < r * 1.9) & (np.abs(y - hy) < r * 1.9)
            if not m.any(): continue
            px, py = x[m], y[m]; a = np.arctan2(py - hy, px - hx); q = np.hypot(px - hx, py - hy) / r * (1 + .10 * np.sin(a * 2 + hx) + .06 * np.sin(a * 5 + hy) + .05 * noise(np.stack([px, py], -1), .7, 3))
            bowl = -(1 - np.clip(q, 0, 1) ** 2) * r * .42; rim = r * .13 * np.exp(-((q - 1.06) / np.where(q > 1.06, .34, .16)) ** 2) * (1 + .5 * noise(np.stack([px, py], -1), .5, 9))
            z[m] += bowl * step(1.02, .9, q) + rim
    dome = 5.9 * (1 - step(4.8, 13.2, np.abs(y))) * step(39.2, 41.0, x) * (1 - step(53, 67, x)); z = z + dome * (1 + .05 * noise(P, 2.0, 4)) - dome / 5.9 * .4
    z = z + 1.15 * (1 - step(2.6, 7.5, np.hypot(x * .95, (y - 30) * .8)))                                     # over the dugout
    return z


def hollow(x, y):
    """0 in the hollow before the gate and in the trench's mouth, 1 out on the land."""
    P = np.stack([x, y], -1); dx = np.maximum(34.3 - x, 0) * 3.2; dy = np.maximum(np.abs(y) - 6.7, 0); d = np.hypot(dx, dy); d = d + .34 * fbm(P, 1.6, 3, 21) * step(.02, .5, d) + 2.2 * step(39.5, 41, x) * step(6.75, 7.2, np.abs(y)); run = np.abs(y - mid(x)) - .96
    d = np.where(x < 34.3, np.minimum(d, np.maximum(run, 0) * 2.2), d); return np.where(x > 40.9, 1.0, step(0, 1.35, d))


def apron_floor(x, y):
    P = np.stack([x, y], -1); z = .035 * fbm(P, 1.4, 3, 31) + .03 * ridged(P, .42, 3, 33) * step(.5, 2.4, np.abs(y)) - .01
    for c in (-1.28, 1.22):                                                                                  # what wheels left, going in at the gate
        w = y - c - .30 * noise(np.stack([x, x * 0 + c], -1), 2.6, 2); z = z - (.075 + .045 * noise(P, .9, 12)) * bump(w, 0, .19) + .035 * bump(np.abs(w), .34, .12) * (1 + .7 * noise(P, .2, 5)) + .014 * np.sin(x * 2 * PI / .11 + np.abs(w) * 22) * bump(w, 0, .2)
    for hx, hy, r in ((36.6, -4.2, 1.25), (38.3, 4.5, .95), (35.4, 3.4, .7), (38.9, -2.9, .55)):
        q = np.hypot(x - hx, y - hy) / r * (1 + .12 * noise(P, .5, 8)); z = z - r * .26 * (1 - np.clip(q, 0, 1) ** 2) + r * .09 * np.exp(-((q - 1.1) / .25) ** 2)
    z = z + .25 * step(5.4, 7.0, np.abs(y)) + .16 * step(35.2, 34.2, x) * step(1.2, 2.2, np.abs(y))
    z = z - .05 * np.maximum(0, fbm(P, .85, 2, 35)) * step(40, 38.5, x) + .022 * ridged(P, .24, 2, 36); return z * step(40.15, 39.4, x) + .0


def ground(x, y): h = hollow(x, y); return lerp(apron_floor(x, y), land(x, y), h)


# ---------------------------------------------------------------- pieces of land

def mud_colour(P, H, wet=None):
    """r: standing film of water, g: dark hollows, b: patches of another shade, so that the scan does not repeat."""
    d = dirt_of(H, .10); Q = P[..., :2]; r = .35 + .30 * fbm(Q, 1.1, 3, 41) + d * .75
    if wet is not None: r = np.maximum(r, wet)
    return np.stack([np.clip(r, 0, 1), np.clip(d * .8 + .25 * fbm(Q, .7, 2, 43), 0, 1), np.clip(.5 + .38 * fbm(Q, 4.2, 3, 45) + .22 * fbm(Q, 22, 2, 46), 0, 1)], -1)


def tile(name, x0, x1, y0, y1, res, cut=(), f=ground, mat="WarMud", low=.05):
    """A piece of land. cut: rectangles that finer pieces cover; cells wholly inside go, those on the edge dive under."""
    X, Y = np.meshgrid(np.linspace(x0, x1, round((x1 - x0) / res) + 1), np.linspace(y0, y1, round((y1 - y0) / res) + 1)); Z = f(X, Y); keep = np.ones((X.shape[0] - 1, X.shape[1] - 1), bool); C = mud_colour(np.stack([X, Y, Z], -1), Z)
    for a, b, c, d in cut:
        i = (X > a) & (X < b) & (Y > c) & (Y < d); Z = Z - low * i * np.clip(np.minimum.reduce([X - a, b - X, Y - c, d - Y]) / res, 0, 3); keep &= ~(i[:-1, :-1] & i[1:, :-1] & i[:-1, 1:] & i[1:, 1:])
    gx, gy = np.gradient(Z, axis=1) / res, np.gradient(Z, axis=0) / res
    U = X + np.cumsum(np.hypot(1, gx) - 1, 1) * res * .6; V = Y + np.cumsum(np.hypot(1, gy) - 1, 0) * res * .6
    g = Geo(name); g.grid(np.stack([X, Y, Z], -1), mat, np.stack([U, V], -1), C, mask=keep); g.done("mesh")


STRIP, APRON = (-4.2, 33.3, -5, 5), (32.7, 41.1, -10, 10)
NEAR = (-12, 60, -36, 41)


def trench(name, s, xa, xb):
    """One side of the trench from x=xa to xb: half the floor, the wall, the top and 4 m of land beyond."""
    x = np.linspace(xa, xb, round((xb - xa) / .05) + 1); S = arc(x); n1, n2, n3 = 13, 54, 34
    o0 = np.linspace(0, .93, n1, endpoint=False); t = np.linspace(0, 1, n2); o1 = .93 + .10 * t ** 2; z1 = 2.28 * t
    a, b = .20, .44; o2 = np.where(t < a, .93, np.where(t < b, .93 + (t - a) / (b - a) * .56, 1.49 + .08 * (t - b))); z2 = np.where(t < a, t / a * .405, np.where(t < b, .405, .405 + (t - b) / (1 - b) * 1.875))
    m = zone(x, s, "step")[None]; O = lerp(o1[:, None], o2[:, None], m); Z = lerp(z1[:, None], z2[:, None], m)
    held = zone(x, s, "planks", "iron", "mesh", "bags", "niche", "step"); bare = 1 - held
    O = O + held[None] * .10 * step(.02, .2, t)[:, None] * (1 - m) + zone(x, s, "bags")[None] * .26 * step(.02, .12, t)[:, None]
    nic = zone(x, s, "niche", soft=.07)[None] * step(17.75, 17.9, x)[None] * step(19.25, 19.1, x)[None] * (step(.86, .93, Z) * step(1.62, 1.55, Z)); O = O + nic * .46
    slump = bare * np.clip(.55 + .7 * noise(np.stack([S, S * 0 + s], -1), 1.3, 12), 0, 1.2); O = O - slump[None] * .16 * np.exp(-Z / .45) + .22 * slump[None] * step(1.5, 2.3, Z)
    flare = step(33.5, 34.45, x)[None] * 1.75; O = O + flare * step(0, .08, t)[:, None]
    O = np.r_[np.repeat(o0[:, None], len(x), 1), O]; Z = np.r_[np.zeros((n1, len(x))), Z]
    tx = slope(x); l = np.hypot(1, tx); nx, ny = -tx / l, 1 / l; c = mid(x)
    X = x[None] + nx[None] * s * O; Y = c[None] + ny[None] * s * O
    e = (np.arange(1, n3 + 1) / n3) ** 1.35; Xt = np.repeat(X[-1:], n3, 0); Yt = Y[-1:] + (s * 5.0 - Y[-1:]) * e[:, None]; G = land(Xt, Yt); far = e[:, None] * 3.6; Zt = lerp(np.repeat(Z[-1:], n3, 0), G, step(0, .55, far))
    X, Y, Z = np.r_[X, Xt], np.r_[Y, Yt], np.r_[Z, Zt]
    end = step(-1.1, -3.7, x)[None]; Z = Z + end * np.maximum(0, land(X, Y, False) - .05 - Z)                                  # the far end has fallen in
    P = np.stack([X, Y, Z], -1); du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); N = np.cross(du, dv) * s; N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    rows = np.arange(len(X)); floor = step(n1 + 4, n1 - 3, rows)[:, None]; top = step(n1 + n2 - 8, n1 + n2 + 4, rows)[:, None]; edge = step(n1 + n2 + n3 - 1, n1 + n2 + n3 - 12, rows)[:, None]; wall = (1 - floor) * (1 - top)
    free = np.clip(1 - .72 * held, 0, 1)[None]
    d = floor * (.045 * fbm(P, .5, 3, 51) + .02 * ridged(P, .16, 2, 52) - .075 - .05 * step(.2, .85, np.r_[o0, np.full(len(X) - n1, .9)])[:, None] + .13 * step(.5, .95, np.r_[o0, np.full(len(X) - n1, .95)])[:, None])
    cd, cw = cells(P, .19, 55); stone = np.maximum(0, .40 - cd) * (cw > .74)
    d = d + wall * free * (.13 * fbm(P, .95, 4, 53) + .035 * noise(P, (.14, .14, 1.1), 54) + .030 * ridged(P, .21, 3, 56) + stone * .13) + wall * .02 * fbm(P, .12, 2, 57)
    d = d + top * edge * (.07 * fbm(P, .5, 3, 58) + .035 * ridged(P, .22, 2, 59)) + end * .22 * fbm(P, .8, 4, 60)
    P = P + N * d[..., None]
    lo = np.where((Z > .0) & (wall > .3) & (zone(x, s, "step")[None] < .5), .80, 0); rel = (P[..., 1] - c[None]) * ny[None] * s + (P[..., 0] - x[None]) * nx[None] * s; hold = zone(x, s, "planks", "iron", "mesh", soft=.05)[None]; lo = np.where(wall > .3, np.maximum.reduce([lo, hold * (1.07 + .055 * np.maximum(Z, 0)) * (Z > .03), zone(x, s, "bags", soft=.05)[None] * 1.22 * (Z > .03), m * np.where(Z > .50, 1.515, .965)]), 0); push = np.maximum(0, lo - rel) * (1 - end); P[..., 0] += nx[None] * s * push; P[..., 1] += ny[None] * s * push
    out_ = step(33.1, 33.9, x)[None]; P[..., 2] = np.where(rows[:, None] > n1, lerp(P[..., 2], np.minimum(P[..., 2], ground(P[..., 0], P[..., 1]) - .05), out_), P[..., 2])        # past the mouth it goes under the hollow's bank
    V = np.cumsum(np.r_[np.zeros((1, len(x))), np.median(np.linalg.norm(np.diff(np.stack([X, Y, Z], -1), axis=0), axis=-1), axis=1)[:, None] * np.ones((1, len(x)))], 0); U = np.repeat(S[None], len(X), 0)
    run = np.clip(.5 + noise(np.stack([U, V * .25], -1), .22, 61) * .9, 0, 1); hol = np.clip(-(d - np.roll(d, 2, 1)) * 14, 0, 1)
    R = floor * step(-.04, -.11, P[..., 2]) + wall * (.30 + .55 * run * step(.2, .7, noise(P, 1.4, 62) + .5)) + top * (.35 + .3 * fbm(P, 1.0, 2, 63)); Gr = np.clip(wall * (.55 * step(.7, 0, Z) + .25 + hol * .5 + .35 * fbm(P, .6, 2, 64)) + floor * .5 + top * .3 + nic_pad(nic, n1, n3) * .5, 0, 1)
    C = np.stack([np.clip(R, 0, 1), Gr, np.clip(.5 + .5 * fbm(P, 1.7, 3, 65), 0, 1)], -1); UV = np.stack([U, V], -1)
    tt = np.r_[np.zeros(n1), t, np.full(n3, 2)][:, None]; earth = np.minimum.reduce([(Z + .30 * noise(P, .5, 66) + .12 * noise(P, .14, 67) - .28) * 4, (wall - .02) * 9 + 0 * Z, (.93 - tt - .05 * noise(P, .3, 68)) * 9, (.25 - end) * 6 + 0 * Z])
    Geo(name).split(P, "WarMud", "WarEarth", UV, C, np.clip(earth, -1, 1), 0, flip=s < 0).done("mesh")
def nic_pad(nic, n1, n3): return np.pad(nic, ((n1, n3), (0, 0)))


# ---------------------------------------------------------------- water: flat, opaque, nearly a mirror

def pools():
    g = Geo("SM_WarWater"); up = (0, .0, .5); n = 40
    def disc(cx, cy, lvl, rmax, f, pad=.12):
        A = np.linspace(0, 2 * PI, n, endpoint=False); R = np.linspace(.02, 1.5, 120) * rmax; X, Y = cx + np.cos(A)[None] * R[:, None], cy + np.sin(A)[None] * R[:, None]; H = f(X, Y) > lvl; i = np.where(H.any(0), H.argmax(0), 119); r = R[i] + pad
        V = np.r_[[[cx, cy, lvl]], np.c_[cx + np.cos(A) * r, cy + np.sin(A) * r, np.full(n, lvl)]]; F = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]; g.faces(V, F, "WarWater", V[:, :2], up)
    for x, y, r, w in HOLES:
        if w <= 0: continue
        c = float(land(np.array([x]), np.array([y]))[0]); disc(x, y, c + r * .42 * w, r, land)
    for x, y, r in ((36.6, -4.2, 1.25), (38.3, 4.5, .95), (35.4, 3.4, .7), (38.9, -2.9, .55)): disc(x, y, float(ground(np.array([x]), np.array([y]))[0]) + r * .15, r, ground, .06)
    # In the ruts and all along the trench: one sheet just under the boards, broken up by the mud that stands above it.
    X = np.linspace(-1.6, 34.6, 182); c = mid(X); V = np.r_[np.c_[X, c - .95, X * 0 - .098], np.c_[X, c + .95, X * 0 - .098]]; k = len(X); g.faces(V, [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)], "WarWater", V[:, :2], up)
    for y in (-1.28, 1.22): X = np.linspace(34.2, 39.8, 30); V = np.r_[np.c_[X, X * 0 + y - .4, X * 0 - .068], np.c_[X, X * 0 + y + .4, X * 0 - .068]]; k = len(X); g.faces(V, [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)], "WarWater", V[:, :2], up)
    g.done("none")


def ridge():
    """The end of the world on every side: a low line of hills, 85 to 150 m out, with what is left of a wood on it."""
    A = np.linspace(0, 2 * PI, 721); R = np.linspace(0, 1, 26); C = np.stack([np.cos(A), np.sin(A)], -1) * 3
    r0 = 78; X = 20 + np.cos(A)[None] * (r0 + R[:, None] * 75) * (1.04); Y = np.sin(A)[None] * (r0 + R[:, None] * 75); P = np.stack([X, Y], -1); h = 7.5 + 5.0 * fbm(C, 1.0, 4, 71)
    H = 1.0 + h[None] * step(.10, .62, R)[:, None] * (1 - .55 * step(.65, 1, R)[:, None]) + .9 * fbm(P, 9, 3, 72) * step(.02, .3, R)[:, None]; H[:, -1] = H[:, 0]
    col = np.stack([.2 + 0 * H, .4 + 0 * H, np.clip(.5 + .5 * fbm(P, 12, 3, 73), 0, 1)], -1); g = Geo("SM_WarRidge"); g.grid(np.stack([X, Y, H], -1), "WarMud", np.stack([X, Y], -1), col, flip=True); g.done("none")


def build(want):
    for s, k in ((1, "N"), (-1, "S")):
        for i, (a, b) in enumerate(((-4.2, 9.0), (9.0, 21.8), (21.8, 34.6))):
            n = f"SM_WarTrench{k}{i}"; 
            if want(n): trench(n, s, a, b)
    if want("SM_WarApron"): tile("SM_WarApron", 32.5, 41.1, -10.1, 10.1, .07, cut=((40.06, 42, -6.8, 6.8),), low=0)
    fine = (STRIP, APRON)
    for n, a, b, c, d in (("SW", -12, 24, -36, 0), ("SE", 24, 60, -36, 0), ("NW", -12, 24, 0, 41), ("NE", 24, 60, 0, 41)):
        if want("SM_WarLand" + n): tile("SM_WarLand" + n, a, b, c, d, .20, cut=fine)
    if want("SM_WarLandFar"): tile("SM_WarLandFar", -60, 100, -80, 80, .8, cut=(NEAR,), low=.12)
    if want("SM_WarWater"): pools()
    if want("SM_WarRidge"): ridge()
NAMES = [f"SM_WarTrench{k}{i}" for k in "NS" for i in range(3)] + ["SM_WarApron"] + ["SM_WarLand" + n for n in ("SW", "SE", "NW", "NE", "Far")] + ["SM_WarWater", "SM_WarRidge"]
