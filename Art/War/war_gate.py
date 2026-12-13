"""The gate: the scarred front of a bunker (x 40..41), one steel leaf on a rail, its lever, and the tunnel behind (x 41..52). Fixed pieces are modelled where they stand in the world."""
from war_lib import *

HALF, TOP = 1.6, 3.0                                                                     # the opening
SCARS = [(3.7, 5.35, .95, .36), (-2.9, 4.0, .55, .22), (5.5, 2.5, .62, .24), (-6.1, 5.7, .75, .28), (.5, 6.25, .5, .18), (-4.5, .75, .48, .17), (2.75, 1.55, .34, .12), (-2.35, 1.9, .26, .09), (-5.9, 2.9, .30, .11), (1.9, 4.15, .24, .09), (6.3, .8, .36, .14), (-3.6, 6.4, .33, .13), (4.6, 3.7, .22, .08), (-1.0, 5.6, .20, .07)]
_q = random.Random(9); SCARS += [(_q.uniform(-6.8, 6.8), _q.uniform(.2, 6.7), _q.uniform(.07, .17), _q.uniform(.02, .055)) for _ in range(75)]
SLIT = (-1.75, 1.75, 4.50, 4.92)                                                        # the long eye over the gate
PORT = (-5.15, -3.95, 1.78, 2.08)                                                       # a firing port to the south


def rim(y):
    """How high the wall still stands."""
    y = np.asarray(y, float); return 7.0 - 1.55 * np.exp(-((y - 5.7) / .95) ** 2) - .55 * np.exp(-((y + 6.8) / .5) ** 2) - .22 * np.exp(-((y - 1.2) / .45) ** 2) - np.maximum(0, noise(np.stack([y, y * 0], -1), .35, 3) - .1) * (.10 + .5 * np.exp(-((y - 5.7) / 1.2) ** 2))


def face(y, z):
    """How far the front lies behind x=40 and how raw it is there."""
    P = np.stack([y, z], -1); d = .006 * fbm(P, .8, 3, 2); raw = np.zeros_like(y); bd = np.abs((z / .205) % 1 - .5) > .46; d = d + .005 * bd + .0035 * ((np.floor(z / .205 + .0) * 37 % 11) / 11 - .5) + .008 * (np.abs((z % 2.05) - 2.05 * .5) > 2.05 * .492)
    for a, b, c, e in (SLIT, PORT):
        for k, s in ((.36, .16), (.19, .14)): d = d + s * ((y > a - k) & (y < b + k) & (z > c - k * .75) & (z < e + k * .75))
    for a, b, r, h in SCARS:
        m = (np.abs(y - a) < r * 1.6) & (np.abs(z - b) < r * 1.6)
        if not m.any(): continue
        Q = P[m]; q = np.hypot(y[m] - a, z[m] - b) / r * (1 + .30 * noise(Q, r * .9, 5) + .20 * noise(Q, r * .35, 6)); w = step(1.0, .45, q); d[m] += w * h * (1 + .35 * fbm(Q, .16, 3, 7)) + step(1.02, .92, q) * .012; raw[m] = np.maximum(raw[m], step(1.08, .88, q) * min(1, .25 + r * 3.2))
    e = np.where(z < TOP + .3, np.abs(np.abs(y) - HALF), 9); e = np.minimum(e, np.where(np.abs(y) < HALF + .1, np.abs(z - TOP), 9)); chip = step(.10, 0, e) * np.maximum(0, fbm(P, .22, 3, 12) - .05) * .10; return d + chip, np.maximum(raw, step(.012, .032, chip))


def front():
    if not W_("SM_WarFront"): return
    g = Geo("SM_WarFront"); join = np.arange(1, 35) * .205; E = [-HALF, HALF]; Zx = [TOP]
    for a, b, c, e in (SLIT, PORT):
        for k in (.36, .19, 0):
            for s in ((-.004, .004) if k else (0,)): E += [a - k + s, b + k + s]; Zx += [c - k * .75 + s, e + k * .75 + s]
    ys = np.unique(np.round(np.r_[np.linspace(-7, 7, 190), E], 4)); zs = np.unique(np.round(np.r_[np.linspace(-.5, 7, 90), join - .008, join + .008, Zx], 4))
    ys = np.sort(np.r_[E, [v for v in ys if min(abs(v - e) for e in E) > .006]]); ys = np.unique(ys); zs = np.unique(np.sort(np.r_[Zx, [v for v in zs if min(abs(v - e) for e in Zx) > .006]]))
    Y, Z = np.meshgrid(ys, zs); d, raw = face(Y, Z); top = rim(Y); lo = top - .75; Z2 = np.where(Z > lo, lo + (Z - lo) * (top - lo) / (7 - lo), Z); hurt = np.clip((7 - top) * 2.2, 0, 1); near = step(.55, .05, top - Z2) * hurt; P2 = np.stack([Y, Z2], -1)
    d = d + near * (.22 * np.abs(fbm(P2, .4, 3, 21)) + .10); raw = np.maximum(raw, np.clip(.5 + (near - .25 - .3 * noise(P2, .25, 22)) * 3, 0, 1) * (hurt > 0)); d = d + .10 * step(.18, 0, 7 - np.abs(Y)) * np.maximum(0, fbm(np.stack([Z2, Y * 0], -1), .5, 3, 23))
    P = np.stack([40 + d, Y, Z2], -1); hole = np.zeros((len(zs) - 1, len(ys) - 1), bool); ym, zm = (ys[:-1] + ys[1:]) / 2, (zs[:-1] + zs[1:]) / 2; YM, ZM = np.meshgrid(ym, zm); hole |= (np.abs(YM) < HALF) & (ZM < TOP)
    for a, b, c, e in (SLIT, PORT): hole |= (YM > a) & (YM < b) & (ZM > c) & (ZM < e)
    soot = 1.1 * np.exp(-((np.abs(Y) - .5) / 1.5).clip(0) ** 2) * step(7.2, 3.0, Z) * (Z > TOP - .1) * (.7 + .5 * fbm(P2 * (1, .35), .5, 3, 31)) + .55 * step(1.3, 0, Z) * (.8 + .5 * fbm(P2, .6, 2, 32)); run = np.clip(noise(P2 * (1, .12), .16, 33) * 1.1 - .15, 0, 1) * .8
    for a, b, r, h in SCARS[:14]: q = np.hypot(Y - a, Z - b) / r; soot = soot + .55 * np.exp(-((q - 1.1) / .55) ** 2)
    C = np.stack([np.clip(.35 + .7 * noise(P2 * (1, .25), .5, 34) + .6 * step(.5, 0, Z), 0, 1), np.clip(soot + run + .12, 0, 1) * np.where(raw > .5, .6, 1), np.clip(.5 + .5 * fbm(P2, 2.2, 3, 35), 0, 1)], -1); UV = P2 + 0.0; g.split(P, "WarBunker", "WarAggregate", UV, C, raw, .5, flip=True, mask=~hole)
    # The thickness of the opening, sharing its edge with the face.
    def reveal(line, inward, flip):
        T = np.linspace(0, 1, 11)[:, None, None]; end = line.copy(); end[:, 0] = 40.6; G_ = line[None] * (1 - T) + end[None] * T; n = .010 * fbm(G_, .4, 3, 41) * np.sin(T[..., 0] * PI); G_ = G_ + np.array(inward) * n[..., None]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line[:, 1:], axis=0), axis=1))]; c = np.stack([.4 + 0 * n, np.clip(.45 + .4 * fbm(G_, .5, 3, 42), 0, 1), .5 + 0 * n], -1); g.grid(G_, "WarBunker", np.stack([np.repeat(T[..., 0] * .6, len(line), 1), np.broadcast_to(L, n.shape)], -1), c, flip=flip)
    iy = [int(np.argmin(np.abs(ys - v))) for v in (-HALF, HALF)]; iz = int(np.argmin(np.abs(zs - TOP))); reveal(P[:iz + 1, iy[0]], (0, 1, 0), True); reveal(P[:iz + 1, iy[1]], (0, -1, 0), False); reveal(P[iz, iy[0]:iy[1] + 1], (0, 0, -1), True)
    for a, b, c, e in (SLIT, PORT):                                                        # behind the slits: a dark chamber
        for o, u, v in (((40.3, a, c), (.9, 0, 0), (0, b - a, 0)), ((40.3, a, e), (0, b - a, 0), (.9, 0, 0)), ((40.3, a, c), (0, 0, e - c), (.9, 0, 0)), ((40.3, b, c), (.9, 0, 0), (0, 0, e - c))): patch(g, o, u, v, "WarBunker", .12, .003)
        patch(g, (41.2, a, c), (0, 0, e - c), (0, b - a, 0), "Dark", .5, 0)
    # The top, the sides and what shows of the back.
    T = np.linspace(0, 1, 14)[:, None]; F = P[-1]; top_ = np.stack([F[None, :, 0] * (1 - T) + 41.0 * T, np.repeat(F[None, :, 1], 14, 0), np.repeat(F[None, :, 2], 14, 0)], -1); hb = np.clip((7 - top_[..., 2]) * 3, 0, 1); top_[..., 2] += np.sin(T * PI) * (.04 * noise(top_, .5, 51) + hb * .30 * fbm(top_, .35, 3, 52)) + hb * T * .45; ct = np.stack([.6 + 0 * hb, np.clip(.4 + .4 * fbm(top_, .6, 2, 53), 0, 1), .5 + 0 * hb], -1); g.split(top_, "WarBunker", "WarAggregate", top_[..., :2], ct, hb, .25, flip=True)
    back = np.stack([top_[-1], top_[-1] * (1, 1, 0) + (0, 0, 4.5)]); g.grid(back, "WarBunker", back[..., 1:], (0, .5, .5), flip=True)
    for k, fl in ((0, False), (-1, True)): L = P[:, k]; S_ = np.stack([L[:, None, 0] * (1 - T[None, :, 0]) + 41.0 * T[None, :, 0], np.repeat(L[:, None, 1], 14, 1) , np.repeat(L[:, None, 2], 14, 1)], -1); S_[..., 1] += .02 * fbm(S_, .5, 3, 54) * np.sin(T[None, :, 0] * PI); g.grid(S_, "WarBunker", S_[..., [0, 2]], np.stack([0 * S_[..., 0], np.clip(.4 + .4 * fbm(S_, .5, 3, 55), 0, 1), .5 + 0 * S_[..., 0]], -1), flip=fl)
    # Reinforcement laid bare in the deep marks, and torn out along the broken top.
    R = []; q = random.Random(5)
    for a, b, r, h in SCARS[:13]:
        if h < .11: continue
        for k in range(-3, 4):
            o = k * .19 + .05
            if abs(o) > r * .9: continue
            w = math.sqrt(r * r - o * o) * 1.05; t = np.linspace(-1, 1, 15); out = .055 - (1 - t ** 2) * (.05 if q.random() < .5 else -.01)
            if q.random() < .75: R.append(np.stack([40 + out, a + o + .02 * np.sin(t * 3 + k), b + t * w], -1))
            if q.random() < .55: R.append(np.stack([40 + out + .018, a + t * w, b + o + .02 * np.sin(t * 2 + k)], -1))
    for y in np.arange(4.6, 6.95, .20): z = float(rim(y)); R.append([(40.22, y, z - .5), (40.22, y, z + .02), (40.18 + q.uniform(-.1, .1), y + q.uniform(-.06, .06), z + q.uniform(.2, .4)), (40.1 + q.uniform(-.45, .25), y + q.uniform(-.3, .3), z + q.uniform(.15, .85))])
    for y in (5.0, 5.7, 6.3): z = float(rim(y)); R.append([(40.6, y - .5, z + .10), (40.55, y, z + .22), (40.5 + q.uniform(-.3, .2), y + .4, z + q.uniform(.1, .5))])
    bars(g, R, .010)
    for y, z in [(y, z) for y in np.arange(-6.3, 6.6, 1.05) for z in (1.02, 2.46, 3.89, 5.33)]:      # where the moulds were tied
        if abs(y) < HALF + .3 and z < TOP + .5 or min(math.hypot(y - a, z - b) / r for a, b, r, _ in SCARS[:14]) < 1.25 or any(a - .4 < y < b + .4 and c - .4 < z < e + .4 for a, b, c, e in (SLIT, PORT)): continue
        d0 = float(face(np.array([[y]]), np.array([[z]]))[0][0, 0]); t = np.linspace(0, 2 * PI, 13)[:-1]; g.grid([[(40 + d0 - x, y + rr * math.cos(k), z + rr * math.sin(k)) for k in t] for rr, x in ((.026, .0005), (.021, .001), (.016, -.012), (.0005, -.013))], "WarBunker", None, (0, .95, .3), wrap=True, flip=False)
    g.done("mesh")


def portal():
    """Cast pieces that stand out from the front: the hood over the gate and two piers, one of them shot away. And the steel that guards the edges of the opening."""
    if not W_("SM_WarPortal"): return
    g = Geo("SM_WarPortal"); slope_ = lambda P: np.concatenate([P[..., :1] + np.clip(P[..., 2:3] - 3.30, 0, 1) * .42, P[..., 1:]], -1)
    cast(g, (39.28, -2.62, 3.28), (40.10, 2.62, 3.86), .06, 3, .05, raw=(((39.3, 1.85, 3.35), .52, .22), ((39.3, -1.0, 3.8), .24, .07), ((39.35, -2.5, 3.5), .30, .10), ((39.3, .4, 3.3), .16, .05)), taper=slope_, skip=((0, 1),))
    for s, raw in ((-1, (((39.6, -2.3, 2.2), .26, .08), ((39.6, -1.95, .5), .22, .08))), (1, (((39.62, 2.45, 2.75), .58, .26), ((39.6, 2.0, 1.1), .24, .09), ((39.6, 2.5, .3), .28, .10)))):
        a, b = sorted((s * 1.86, s * 2.46)); lean = lambda P: np.concatenate([P[..., :1] - np.clip(1.1 - P[..., 2:3], 0, 2) * .22, P[..., 1:]], -1); cast(g, (39.58, a, -.4), (40.08, b, 3.30), .06, 7 + s, .045, raw=raw, taper=lean, skip=((0, 1),))
    bars(g, [[(39.75, 2.15, 2.1), (39.72, 2.17, 2.5), (39.66, 2.2, 2.85), (39.40, 2.32, 3.05)], [(39.75, 2.32, 2.1), (39.73, 2.33, 2.6), (39.70, 2.36, 3.3)], [(39.58, 1.5, 3.45), (39.45, 1.8, 3.42), (39.36, 2.1, 3.40), (39.2, 2.3, 3.18)], [(39.6, 1.4, 3.60), (39.5, 2.35, 3.58)]], .010)
    a = Asset("p")
    for s in (-1, 1):                                                                     # angle iron up both sides and across
        a.box((.012, .13, 3.0), (40.00 - .022, s * (HALF + .060), 1.5), "WarGatePaint", bev=.003, grain="z"); a.box((.16, .014, 3.0), (40.062, s * (HALF - .006), 1.5), "WarGatePaint", bev=.003, grain="z")
        for z in np.arange(.2, 3.0, .35): a.add(_dome(.013), "WarGatePaint", xf((40.00 - .028, s * (HALF + .075), z), (0, -90, 0)))
    a.box((.012, 3.46, .13), (40.00 - .023, 0, TOP + .060), "WarGatePaint", bev=.003, grain="y"); a.box((.16, 3.2, .014), (40.062, 0, TOP - .006), "WarGatePaint", bev=.003, grain="y")
    for y in np.arange(-1.5, 1.6, .375): a.add(_dome(.013), "WarGatePaint", xf((40.00 - .029, y, TOP + .075), (0, -90, 0)))
    fold(g, a, .06); g.done("mesh")
def _dome(r, seg=10):
    b = bmesh.new(); rings = [[b.verts.new((r * c * math.cos(2 * PI * i / seg), r * c * math.sin(2 * PI * i / seg), r * z)) for i in range(seg)] for c, z in ((1.0, 0), (.94, .28), (.70, .56), (.36, .70))]
    for A, B in zip(rings, rings[1:]):
        for i in range(seg): b.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i]))
    b.faces.new(rings[-1]); return b


def leaf():
    """The gate: 3.5 along y, 3.2 high, .16 thick, its middle at the origin, the battlefield at -x."""
    if not W_("SM_WarGate"): return
    g = Geo("SM_WarGate"); w, h = 3.5, 3.2; hits = [(_q2.uniform(-1.6, 1.6), _q2.uniform(-1.4, 1.5), _q2.uniform(.05, .14), _q2.uniform(.012, .035)) for _ in range(26)] + [(.65, .55, .34, .045), (-.9, -.5, .28, .035)]
    Y, Z = np.meshgrid(np.linspace(-w / 2 + .05, w / 2 - .05, 125), np.linspace(-h / 2 + .05, h / 2 - .05, 115)); Q = np.stack([Y, Z], -1)
    for x, s in ((-.052, -1), (.030, 1)):                                                   # the plating: dented from outside, drawn in between the ribs
        d = .006 * fbm(Q, .7, 2, 3); lip = np.zeros_like(Y)
        for a, b, r, t in hits: q = np.hypot(Y - a, Z - b) / r; d = d + t * np.exp(-q ** 2 * 2.2) * (1 if s < 0 else .8); lip = lip + np.exp(-((q - .55) / .35) ** 2) * (r < .2)
        for yy in (-.585, .585): d = d + .004 * bump(Y, yy, .006)
        C = np.stack([np.clip(.25 + .9 * lip + .5 * noise(Q * (1, .3), .4, 5), 0, 1), np.clip(.25 + .5 * step(-.7, -1.6, Z) + .55 * np.clip(noise(Q * (1, .10), .10, 6), 0, 1) + .25 * fbm(Q, .5, 3, 7), 0, 1), np.clip(.5 + .3 * fbm(Q, 1, 2, 8), 0, 1)], -1)
        g.grid(np.stack([x + d, Y, Z], -1), "WarGatePaint", Q, C, flip=s < 0)
    a = Asset("gate"); T = "WarGatePaint"; bx = lambda size, at, gr="y", bev=.004, rot=(0, 0, 0): a.box(size, at, T, bev=bev, grain=gr, rot=rot)
    for s in (-1, 1): bx((.16, .10, h), (0, s * (w / 2 - .05), 0), "z", .007); bx((.156, w - .2, .10), (0, 0, s * (h / 2 - .05)), "y", .007)
    Yr = (-1.17, -.585, 0, .585, 1.17)
    for y in Yr:                                                                           # ribs outside: a flat with a narrow web on it
        bx((.012, .13, h - .2), (-.062, y, 0), "z", .003); bx((.026, .038, h - .2), (-.075 + .004, y, 0), "z", .004)
        for s in (-1, 1):
            for z in np.arange(-1.45, 1.5, .128): a.add(_dome(.0125), T, xf((-.0675, y + s * .046, z), (0, -90, 0)), wear_all=.45)
    for z in (-.92, .0, .92):
        bx((.014, w - .2, .14), (-.064, 0, z), "y", .003)
        for s in (-1, 1):
            for y in np.arange(-1.62, 1.64, .1165):
                if min(abs(y - k) for k in Yr) > .03: a.add(_dome(.0125), T, xf((-.0705, y, z + s * .050), (0, -90, 0)), wear_all=.45)
    for s in (-1, 1):                                                                      # rivets round the frame, both faces
        for f in (-1, 1):
            for z in np.arange(-1.54, 1.56, .11): a.add(_dome(.014), T, xf((f * .0795, s * (w / 2 - .05), z), (0, 90 * f, 0)), wear_all=.45)
            for y in np.arange(-1.62, 1.64, .12): a.add(_dome(.014), T, xf((f * .0775, y, s * (h / 2 - .05)), (0, 90 * f, 0)), wear_all=.45)
    # Inside: channels across, a diagonal, stiffeners, and two bars that shoot into the wall.
    for z in (-.95, .05, 1.02): bx((.045, w - .2, .012), (.052, 0, z + .055), "y", .002); bx((.045, w - .2, .012), (.052, 0, z - .055), "y", .002); bx((.010, w - .2, .12), (.036, 0, z), "y", .002)
    for y in (-1.10, 0, 1.10): bx((.040, .09, h - .2), (.055, y, 0), "z", .004)
    L = math.hypot(1.0, .88); [bx((.018, L, .07), (.062, sy * .55, z), "y", .003, (sg * math.degrees(math.atan2(.88, 1.0)), 0, 0)) for sy, z, sg in ((-1, -.45, 1), (1, -.45, -1), (-1, .54, -1), (1, .54, 1))]
    for y in (-.55, .55): bx((.008, .34, .34), (.076, y, .05), "y", .002); [a.bolt((.080, y + dy, .05 + dz), (0, 90, 0), .013, "Steel") for dy in (-.13, .13) for dz in (-.13, .13)]
    for z in (-.30, .42): a.tube([(.098, -1.70, z), (.098, -.95, z)], .022, "Steel", seg=14, wear_all=.5); [bx((.05, .07, .085), (.092, y, z), "y", .006) for y in (-1.5, -1.08)]
    a.tube([(.08, -1.28, -.30), (.125, -1.28, -.25), (.125, -1.28, .37), (.08, -1.28, .42)], .013, "Steel", seg=10, bend=.04, wear_all=.6)
    for s in (-1, 1): a.tube([(.076, s * 1.58, -.42), (.145, s * 1.58, -.36), (.145, s * 1.58, .10), (.076, s * 1.58, .16)], .015, "Steel", seg=12, bend=.05, wear_all=.6)        # grips to push it by
    for s in (-1, 1):                                                                      # the trucks it hangs from: their wheels stand on the rail at z 1.73
        y = s * 1.22
        for x in (-.045, .045): bx((.014, .36, .34), (x, y, h / 2 + .09), "z", .004); [a.bolt((x * 1.17, y + dy, h / 2 - .035), (0, 90 * (1 if x > 0 else -1), 0), .013, "Steel") for dy in (-.12, .12)]
        for dy in (-.10, .10): a.lathe([(0, -.028), (.072, -.028), (.084, -.026), (.084, -.018), (.068, -.015), (.068, .015), (.084, .018), (.084, .026), (.072, .028), (0, .028)], "Steel", (0, y + dy, h / 2 + .198), (0, 90, 0), 36, rim=(3, 4, 5, 6)); a.lathe([(0, -.062), (.018, -.062), (.020, -.058), (.020, .058), (.018, .062), (0, .062)], "BlackSteel", (0, y + dy, h / 2 + .198), (0, 90, 0), 16)
    bx((.05, .030, .5), (0, -w / 2 - .012, .9), "z", .004); bx((.05, .030, .5), (0, -w / 2 - .012, -.9), "z", .004); a.box((.018, w - .06, .05), (0, 0, -h / 2 - .012), "Rubber", bev=.003)
    a.hull((.16, w, h), (0, 0, 0)); fold(g, a, .10); g.done("boxes")
_q2 = random.Random(31)


def rail():
    if not W_("SM_WarGateRail"): return
    a = Asset("SM_WarGateRail"); y0, y1 = -2.42, 5.45; a.box((.032, y1 - y0, .085), (40.75, (y0 + y1) / 2, 3.2875), "Steel", bev=.006, grain="y", wear_all=.6)
    for y in np.arange(y0 + .12, y1, .94):                                                 # hangers: from the inner face of the front, round the trucks
        a.box((.012, .13, .30), (40.612, y, 3.36), "WarGatePaint", bev=.003); a.box((.14, .07, .016), (40.68, y, 3.262), "WarGatePaint", bev=.003); a.sheet([(0, 0), (.11, 0), (0, .18)], [], .012, "WarGatePaint", at=(40.618, y + .006, 3.27), rot=(90, 0, 0), bev=.002)
        for dy in (-.04, .04): a.bolt((40.619, y + dy, 3.47), (0, 90, 0), .012, "Steel")
    for y in (y0, y1): a.box((.11, .05, .13), (40.75, y, 3.32), "WarGatePaint", bev=.005); a.box((.06, .03, .07), (40.75, y + (.04 if y < 0 else -.04), 3.40), "Rubber", bev=.008)
    # In the floor: a steel sill with the slot the leaf runs in.
    for x, w in ((40.315, .62), (40.955, .23)): a.box((w, 3.36 if x < 40.5 else 8.0, .030), (x, 0 if x < 40.5 else 1.5, -.013), "WarGatePaint", bev=.004, grain="y", wear_all=.35)
    a.box((.22, 7.9, .012), (40.74, 1.5, -.052), "WarRust", bev=0, grain="y")
    for x in (40.64, 40.84): a.box((.014, 7.9, .062), (x, 1.5, -.027), "Steel", bev=.003, grain="y", wear_all=.6)
    for y in np.arange(-1.45, 1.5, .48): [a.bolt((x, y, .002), (0, 0, 0), .014, "Steel") for x in (40.07, 40.56)]
    a.hull((.9, 8, .06), (40.55, 1.5, -.031)); a.done("boxes", ao=.08)


def lever():
    if W_("SM_WarLeverBase"):                                                              # origin: the pivot. The wall is at y -.08
        a = Asset("SM_WarLeverBase"); P = "WarGatePaint"; a.box((.24, .012, .40), (0, -.072, -.02), P, bev=.003, grain="z"); [a.bolt((x, -.066, z), (-90, 0, 0), .011, "Steel") for x in (-.095, .095) for z in (-.185, .145)]
        sector = [(0.05 * math.cos(t), .05 * math.sin(t)) for t in np.linspace(math.radians(250), math.radians(300), 5)] + [(.205 * math.cos(t), .205 * math.sin(t)) for t in np.linspace(math.radians(-62), math.radians(82), 26)] + [(-.066, .20), (-.066, -.19), (-.02, -.19)]
        for x in (-.034, .034): a.sheet([(p, q) for p, q in sector], [[(.013 * math.cos(t), .013 * math.sin(t)) for t in np.linspace(0, 2 * PI, 13)[:-1]], *[[(.178 * math.cos(math.radians(c)) + .0075 * math.cos(t), .178 * math.sin(math.radians(c)) + .0075 * math.sin(t)) for t in np.linspace(0, 2 * PI, 9)[:-1]] for c in (-35, 55)]], .009, P, at=(x - .0045, 0, 0), rot=(90, 0, 90), bev=.0018)
        for c in np.arange(-50, 76, 9): a.box((.077, .010, .016), (0, .199 * math.cos(math.radians(c)), .199 * math.sin(math.radians(c))), "Steel", bev=.002, rot=(c, 0, 0), wear_all=.6)
        a.lathe([(0, -.056), (.016, -.056), (.019, -.052), (.019, .052), (.016, .056), (0, .056)], "Steel", (0, 0, 0), (0, 90, 0), 18, rim=(1, 3)); [a.lathe([(0, 0), (.026, 0), (.026, .010), (.022, .013), (0, .013)], "Steel", (s * .040, 0, 0), (0, 90 * s, 0), 6) for s in (-1, 1)]
        # The box it trips, and the pipe the wires leave by.
        a.box((.19, .10, .17), (0, -.028, -.30), P, bev=.010, seg=3, grain="z"); a.box((.175, .008, .155), (0, .025, -.30), P, bev=.003); [a.bolt((x, .029, z), (-90, 0, 0), .006, "Steel") for x in (-.075, .075) for z in (-.365, -.235)]
        a.tube([(.0, .0, -.12), (0, -.005, -.22)], .010, "Steel", seg=10); a.tube([(.06, -.035, -.215), (.06, -.035, .25), (.06, -.052, .30), (.06, -.052, 1.62)], .013, "Conduit", seg=12, bend=.05); [a.box((.052, .030, .016), (.06, -.066, z), P, bev=.002) for z in (.55, 1.1, 1.5)]
        a.sheet(rr_(.10, .05, .006), [], .0015, "WarBrass", at=(0, .0295, -.285), rot=(90, 0, 180), bev=.0004); a.hull((.24, .30, .62), (0, .05, -.1)); a.done("boxes", ao=.06)
    if W_("SM_WarLever"):                                                                  # origin: the pivot; it leans 35 degrees out from the wall
        a = Asset("SM_WarLever"); M = Matrix.Rotation(math.radians(-35), 4, "X"); put_ = lambda p: tuple(M @ Vector(p)); R = (-35, 0, 0)
        a.lathe([(0, -.0285), (.030, -.0285), (.034, -.025), (.034, .025), (.030, .0285), (0, .0285)], "WarGatePaint", (0, 0, 0), (0, 90, 0), 28, rim=(1, 3)); a.box((.020, .040, .23), put_((0, 0, .125)), "WarRedPaint", bev=.005, grain="z", rot=R); a.box((.018, .030, .20), put_((0, 0, .31)), "WarRedPaint", bev=.005, grain="z", rot=R)
        a.lathe([(0, .385), (.011, .385), (.013, .390), (.013, .404), (.0165, .408), (.0175, .412), (.0165, .424), (.0180, .430), (.0168, .442), (.0180, .448), (.0168, .460), (.0180, .466), (.0168, .478), (.0180, .484), (.0168, .496), (.0180, .502), (.0168, .514), (.0185, .520), (.0185, .538), (.014, .548), (0, .550)], "Rubber", (0, 0, 0), R, 22)
        a.tube([put_((0, -.030, .075)), put_((0, -.030, .36))], .0042, "Steel", seg=8, wear_all=.6); [a.box((.014, .016, .014), put_((0, -.027, z)), "WarGatePaint", bev=.002, rot=R) for z in (.15, .32)]; a.tube([put_((0, -.030, .345)), put_((0, -.040, .40)), put_((0, -.036, .50))], .0058, "Steel", seg=8, bend=.02, wear_all=.6); a.box((.016, .016, .05), put_((0, -.030, .185)), "Steel", bev=.002, rot=R)
        a.tube([tuple(M @ Vector((.0068 * math.cos(t), -.030 + .0068 * math.sin(t), .225 + t * .0021))) for t in np.linspace(0, 12 * PI, 100)], .0011, "Steel", seg=5); a.done("hull", ao=.04)
rr_ = kit.rr


# ---------------------------------------------------------------- behind the gate

Wt, Ht = 2.5, 3.4
def outline(inset=0.0):
    """The tunnel's section: floor to ceiling, its upper corners cut by a curve."""
    r = .75; w, h = Wt - inset, Ht - inset; a = [(w, 0), (w, h - r)] + [(w - r + r * math.cos(t), h - r + r * math.sin(t)) for t in np.linspace(0, PI / 2, 9)[1:]]; return a + [(-y, z) for y, z in a[::-1]]


def tunnel():
    if W_("SM_WarTunnel"):
        g = Geo("SM_WarTunnel"); o = np.array(outline()); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]; t = np.unique(np.r_[np.linspace(0, cum[-1], 130), cum]); y, z = np.interp(t, cum, o[:, 0]), np.interp(t, cum, o[:, 1]); xs = np.linspace(41, 52, 138); P = np.stack([np.repeat(xs[None], len(t), 0), np.repeat(y[:, None], len(xs), 1), np.repeat(z[:, None], len(xs), 1)], -1); k = np.gradient(np.stack([y, z], -1), axis=0); k /= np.maximum(np.linalg.norm(k, axis=1, keepdims=True), 1e-9); N = np.stack([0 * y, -k[:, 1], k[:, 0]], -1)[:, None] * np.ones((1, len(xs), 1))
        d = .010 * fbm(P, .9, 3, 2) + .004 * (np.abs((t[:, None] / .205) % 1 - .5) > .45); raw = np.zeros(P.shape[:2])
        for c, r, h in (((43.9, 2.5, 1.2), .34, .07), ((48.6, 2.3, 2.9), .42, .08), ((46.3, -2.5, .7), .40, .07), ((50.6, -2.5, 1.9), .28, .05), ((44.5, -.8, 3.4), .36, .07), ((42.3, 1.9, 3.2), .30, .06)): q = np.linalg.norm(P - np.array(c), axis=-1) / r * (1 + .35 * fbm(P, r, 3, 5)); w = step(1, .6, q); d = d - w * h * (1 + .4 * fbm(P, .14, 3, 6)); raw = np.maximum(raw, w)
        joint = np.minimum(np.abs(xs - 44.6), np.abs(xs - 48.4))[None]; d = d - .012 * (joint < .03); crack = np.abs(noise(P, 1.3, 9)) < .010; P2 = P + N * (d - .004 * crack)[..., None]; run = np.clip(noise(np.stack([P[..., 0], P[..., 2] * .10, P[..., 1]], -1), .14, 10) - .05, 0, 1)
        C = np.stack([np.clip(.55 * run + .3 * noise(P, .8, 11) + .2, 0, 1), np.clip(.22 + .75 * run * step(.2, 1.2, P[..., 2]) + .55 * step(.75, 0, P[..., 2]) * (1 + noise(P, .3, 12)) + .3 * fbm(P, .9, 3, 13) + crack * .8 + .25 * step(3.0, 3.4, P[..., 2]), 0, 1), np.clip(.5 + .5 * fbm(P, 2, 3, 14), 0, 1)], -1); UV = np.stack([P[..., 0], np.repeat(t[:, None], len(xs), 1)], -1); g.split(P2, "WarBunker", "WarAggregate", UV, C, raw, .4, flip=True)
        wetf = lambda Q: np.clip(.62 + 1.2 * fbm(Q, 1.4, 3, 21) + .30 * step(44.5, 40.5, Q[..., 0]), 0, 1); dk = lambda Q, r: np.clip(.30 + .6 * step(45.5, 41, Q[..., 0]) + .4 * fbm(Q, .8, 3, 22) + .45 * step(1.7, 2.45, np.abs(Q[..., 1])), 0, 1)
        patch(g, (41.04, -2.5, -.004), (10.96, 0, 0), (0, 5, 0), "WarFloor", .09, .010, .7, 23, wetf, dk); patch(g, (39.95, -2.55, -.030), (1.12, 0, 0), (0, 8.2, 0), "WarFloor", .12, .004, .7, 24, .6, dk)
        # Round the leaf: the inner face of the front, the pocket it slides into, and the ceiling over the rail.
        inn = lambda Q: (np.abs(Q[..., 1]) > HALF - .045) | (Q[..., 2] > TOP - .02); ys_ = 8.1
        patch(g, (40.6, -2.5, 0), (0, ys_, 0), (0, 0, 3.55), "WarBunker", .05, .006, .6, 25, .3, None, (((40.6, -2.1, 2.5), .20, .05), ((40.6, 2.1, 1.4), .24, .05)), keep=lambda Q: ~((np.abs(Q[..., 1] + .0) < HALF - .001) & (Q[..., 2] < TOP - .001)) if True else inn(Q))
        patch(g, (41.0, 5.6, 0), (0, -3.1, 0), (0, 0, 3.55), "WarBunker", .12, .005, .6, 26); patch(g, (41.0, 5.6, 0), (0, 0, 3.55), (-.4, 0, 0), "WarBunker", .12, .004, .6, 27); patch(g, (40.6, -2.5, 3.55), (0, 8.1, 0), (.4, 0, 0), "WarBunker", .12, .004, .6, 28)
        patch(g, (41.0, -2.5, 0), (-.4, 0, 0), (0, 0, 3.55), "WarBunker", .12, .004, .6, 29)
        rim_ = np.array(outline()); top = np.array([(yy, 3.56) for yy in np.interp(np.linspace(0, 1, len(rim_)), [0, .2, .8, 1], [Wt, Wt, -Wt, -Wt])]); g.grid(np.stack([np.c_[np.full(len(rim_), 41.0), rim_], np.c_[np.full(len(rim_), 41.0), top]]), "WarBunker", None, (.2, .5, .5), flip=True)
        g.done("mesh")
    if W_("SM_WarTunnelEnd"):                                                               # the far wall with its shut door, at x 52
        g = Geo("SM_WarTunnelEnd"); patch(g, (52, 2.55, -.02), (0, -5.1, 0), (0, 0, 3.45), "WarBunker", .08, .008, .6, 31, .2, None, (((52, 1.75, 2.5), .35, .06), ((52, -1.8, .9), .28, .05))); a = Asset("end"); P = "WarGatePaint"; door = kit.rr(1.12, 2.06, .16, 8, 0, 1.12); ring = kit.rr(1.42, 2.36, .28, 8, 0, 1.12)
        a.sheet(ring, [kit.rr(1.16, 2.10, .18, 8, 0, 1.12)], .10, P, at=(52.0, 0, 0), rot=(90, 0, -90), bev=.006); a.sheet(door, [], .055, P, at=(51.965, 0, 0), rot=(90, 0, -90), bev=.008)
        for z in (.45, 1.12, 1.80): a.box((.022, .98, .07), (51.902, 0, z), P, bev=.004, grain="y")
        for t in np.linspace(0, 2 * PI, 40)[:-1]: y, z = .645 * max(-1, min(1, 1.25 * math.cos(t))), 1.12 + 1.10 * max(-1, min(1, 1.25 * math.sin(t))); a.add(_dome(.014), P, xf((51.90, y, z), (0, -90, 0)))
        a.tube([(51.86, .17 * math.cos(t), 1.36 + .17 * math.sin(t)) for t in np.linspace(0, 2 * PI, 33)[:-1]], .012, "Steel", seg=12, closed=True); [a.tube([(51.86, 0, 1.36), (51.86, .17 * math.cos(t), 1.36 + .17 * math.sin(t))], .008, "Steel", seg=10) for t in np.linspace(0, 2 * PI, 6)[:-1] + .3]; a.tube([(51.92, 0, 1.36), (51.845, 0, 1.36)], .022, "Steel", seg=16)
        for z in (.4, 1.84): [a.tube([(51.885, .66, z + k * .05 - .02), (51.885, .66, z + k * .05 + .02)], .022, "Steel", seg=14) for k in (-1, 0, 1)]
        for s in (-1, 1): a.tube([(51.905, s * .20, 1.36), (51.905, s * .50, 1.36)], .014, "Steel", seg=10)
        a.box((.5, 1.5, .05), (51.8, 0, .015), "WarBunker", bev=.01); fold(g, a, .10); g.done("mesh")
    if W_("SM_WarTunnelRib"):                                                                # a steel arch against the lining; x is its middle
        a = Asset("SM_WarTunnelRib"); prof = lambda i: [(-.065, i), (.065, i), (.065, i + .010), (.005, i + .014), (.005, i + .086), (.065, i + .090), (.065, i + .100), (-.065, i + .100), (-.065, i + .090), (-.005, i + .086), (-.005, i + .014), (-.065, i + .010)]
        O = [np.array(outline(i)) for _, i in prof(.005)]; a.loft([[(prof(.005)[j][0], O[j][k][0], O[j][k][1] - (0 if 0 < k < len(O[0]) - 1 else .05)) for j in range(12)] for k in range(len(O[0]))], "WarRustPaint", grain="z")
        for s in (-1, 1): a.box((.24, .20, .016), (0, s * 2.40, .006), "WarRustPaint", bev=.003); a.box((.13, .012, .26), (0, s * (2.5 - .115), 2.30), "WarRustPaint", bev=.002); [a.bolt((x, s * (2.5 - .121), z), (90 * s, 0, 0), .012, "Steel") for x in (-.035, .035) for z in (2.21, 2.30, 2.39)]
        a.done("none", ao=.10)
    if W_("SM_WarCageLamp"):                                                                 # hangs from a ceiling at the origin
        a = Asset("SM_WarCageLamp"); a.lathe([(0, 0), (.072, 0), (.075, -.004), (.075, -.030), (.066, -.040), (.050, -.046), (.050, -.060), (.056, -.064), (.056, -.074), (0, -.074)], "CastIron", seg=32, rim=(2, 3, 6, 7)); a.lathe([(.040, -.074), (.043, -.10), (.042, -.15), (.034, -.185), (.018, -.203), (0, -.208)], "Glass", seg=28); a.lathe([(0, -.078), (.013, -.080), (.013, -.098), (.024, -.125), (.026, -.145), (.018, -.165), (0, -.172)], "WarBulb", seg=20)
        for k in range(6): c, s = math.cos(k * PI / 3), math.sin(k * PI / 3); a.tube([(c * .053, s * .053, -.066), (c * .060, s * .060, -.12), (c * .052, s * .052, -.185), (c * .020, s * .020, -.222), (0, 0, -.224)], .0026, "WarWire", seg=7, bend=.02)
        for z, r in ((-.108, .0595), (-.160, .0575)): a.tube([(r * math.cos(t), r * math.sin(t), z) for t in np.linspace(0, 2 * PI, 33)[:-1]], .0024, "WarWire", seg=7, closed=True)
        a.box((.05, .05, .034), (.092, 0, -.018), "CastIron", bev=.004); a.tube([(.10, 0, -.018), (.16, 0, -.018)], .010, "Conduit", seg=10); a.done("none", ao=.04)
    if W_("SM_WarPostLamp"):                                                                 # the same lamp on an arm: y 0 is the face of a post, the lamp hangs at y -.17
        a = Asset("SM_WarPostLamp"); a.box((.07, .006, .16), (0, -.002, .02), "CastIron", bev=.002); [a.bolt((0, -.005, z), (90, 0, 0), .007, "Steel") for z in (-.035, .075)]; a.tube([(0, 0, .035), (0, -.17, .050), (0, -.17, .0)], .009, "CastIron", seg=10, bend=.05); a.tube([(0, -.002, -.03), (0, -.10, .040)], .006, "CastIron", seg=8)
        a.tube([(.012, .0, .10), (.016, -.08, .075), (.012, -.15, .068), (.0, -.172, .030)], .004, "Rubber", seg=7, bend=.04); P = lambda prof: [(r, z) for r, z in prof]
        a.lathe([(0, .006), (.030, .006), (.034, 0), (.072, -.018), (.094, -.040), (.096, -.044), (.092, -.044), (.070, -.024), (.050, -.014), (.050, -.060), (.056, -.064), (.056, -.074), (0, -.074)], "WarRustPaint", (0, -.17, 0), seg=36, rim=(4, 5)); a.lathe([(.040, -.074), (.043, -.10), (.042, -.15), (.034, -.185), (.018, -.203), (0, -.208)], "Glass", (0, -.17, 0), seg=28); a.lathe([(0, -.078), (.013, -.080), (.013, -.098), (.024, -.125), (.026, -.145), (.018, -.165), (0, -.172)], "WarBulb", (0, -.17, 0), seg=20)
        for k in range(6): c, s = math.cos(k * PI / 3), math.sin(k * PI / 3); a.tube([(c * .053, s * .053 - .17, -.066), (c * .060, s * .060 - .17, -.12), (c * .052, s * .052 - .17, -.185), (c * .020, s * .020 - .17, -.222), (0, -.17, -.224)], .0026, "WarWire", seg=7, bend=.02)
        for z, r in ((-.108, .0595), (-.160, .0575)): a.tube([(r * math.cos(t), r * math.sin(t) - .17, z) for t in np.linspace(0, 2 * PI, 33)[:-1]], .0024, "WarWire", seg=7, closed=True)
        a.done("none", ao=.04)
    if W_("SM_WarTunnelPipes"):                                                               # in the world
        a = Asset("SM_WarTunnelPipes"); r = random.Random(8)
        for y, z, rad, mat in ((2.33, 2.36, .055, "WarRustPaint"), (2.36, 2.12, .038, "SteelPaint")):
            a.tube([(41.05, y, z), (52, y, z)], rad, mat, seg=20, wear_all=.12)
            for x in (42.4, 44.9, 47.3, 49.7): a.lathe([(rad, -.030), (rad + .030, -.028), (rad + .032, -.003), (rad + .026, -.0015), (rad + .026, .0015), (rad + .032, .003), (rad + .030, .028), (rad, .030)], mat, (x, y, z), (0, 90, 0), 26, rim=(1, 4)); [a.bolt((x + .028, y + (rad + .018) * math.cos(t), z + (rad + .018) * math.sin(t)), (0, 90, 0), .006, "Steel") for t in np.linspace(0, 2 * PI, 7)[:-1]]
            for x in np.arange(41.7, 52, 1.65): a.box((.030, 2.5 - y + .01, .012), (x, (2.5 + y) / 2, z - rad - .006), "WarRustPaint", bev=.002); a.tube([(x, y + rad * 1.06 * math.cos(t), z + rad * 1.06 * math.sin(t)) for t in np.linspace(-.3, PI + .3, 14)], .005, "Steel", seg=7)
        a.tube([(46.1, 2.36, 2.12), (46.1, 2.36, 1.2), (46.1, 2.36, .9)], .022, "SteelPaint", seg=14); a.lathe([(0, 0), (.034, 0), (.034, .05), (.022, .07), (.022, .10), (0, .10)], "CastIron", (46.1, 2.36, 1.28), (90, 0, 0), 20); a.tube([(46.1 + .062 * math.cos(t), 2.235, 1.28 + .062 * math.sin(t)) for t in np.linspace(0, 2 * PI, 25)[:-1]], .0075, "WarRustPaint", seg=10, closed=True); [a.tube([(46.1, 2.235, 1.28), (46.1 + .062 * math.cos(t), 2.235, 1.28 + .062 * math.sin(t))], .005, "WarRustPaint", seg=8) for t in (0, PI / 2, PI, PI * 1.5)]
        for k, (z, rad, mat) in enumerate(((2.42, .016, "Rubber"), (2.455, .012, "Rubber"), (2.49, .016, "Rubber"), (2.385, .010, "Rubber"), (2.35, .013, "Conduit"))):     # wires along the south side
            X = np.arange(41.66, 52.01, .22); a.tube([(x, -2.44 - .006 * math.sin(x * 2 + k), z - (.018 * abs(math.sin((x - 41.7) * PI / 1.1)) if mat == "Rubber" else 0)) for x in X], rad, mat, seg=10)
        for x in np.arange(41.7, 52, 1.1): a.box((.035, .016, .24), (x, -2.488, 2.42), "WarRustPaint", bev=.002); a.box((.03, .075, .006), (x, -2.46, 2.325), "WarRustPaint", bev=.001)
        a.box((.30, .14, .42), (43.95, -2.43, 1.62), "WarGatePaint", bev=.008, seg=3); a.box((.28, .010, .40), (43.95, -2.355, 1.62), "WarGatePaint", bev=.004); [a.tube([(43.95 + dx, -2.43, 1.83), (43.95 + dx, -2.43, 2.34)], .013, "Conduit", seg=10) for dx in (-.08, 0, .08)]; a.lathe([(0, 0), (.022, 0), (.022, .010), (.010, .012), (.010, .035), (0, .036)], "BlackSteel", (44.05, -2.35, 1.62), (-90, 0, 0), 18)
        a.done("none", ao=0)
    if W_("SM_WarBench"):                                                                      # a bench, 1.9 m
        a = Asset("SM_WarBench"); [plank(a, 1.92, .145, .034, (0, (k - .5) * .155, .44), (0, 0, 0), nails=((-.75, -.04), (-.75, .04), (.75, -.04), (.75, .04))) for k in (0, 1)]; [(a.tube([(x, -.14, 0), (x, -.13, .42), (x, .13, .42), (x, .14, 0)], .013, "WarGatePaint", seg=10, bend=.03)) for x in (-.75, .75)]; a.tube([(-.75, 0, .17), (.75, 0, .17)], .010, "WarGatePaint", seg=8); a.hull((1.92, .31, .46), (0, 0, .23)); a.done("boxes", ao=.1)


W_ = None
def build(want):
    global W_; W_ = want
    for f in (front, portal, leaf, rail, lever, tunnel): f()
