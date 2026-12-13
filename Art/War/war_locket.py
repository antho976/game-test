"""Lily's locket: worn brass, 24 mm across, the hinge at the origin. The front looks to -y, up is +z. It fills the screen once, so everything that would be drawn elsewhere is cut here."""
from war_lib import *

R = .0120; C = (0, 0, -R - .0011)                                                        # the middle of the disc, under the hinge
F = np.array


def polar(g, mat, r, y, th=192, flip=False, uv=None, wear=None, seed=1, dirt=None):
    """A turned and engraved skin. r, y: rows of radius and depth, each (rows,) or (rows, angles)."""
    a = np.linspace(0, 2 * PI, th + 1); r, y = (np.broadcast_to(F(v, float)[:, None] if np.ndim(v) == 1 else np.c_[v, v[:, :1]], (len(r), th + 1)) for v in (r, y)); P = np.stack([C[0] + r * np.sin(a), y, C[2] + r * np.cos(a)], -1)
    wear, dirt = (np.c_[v, v[:, :1]] if np.ndim(v) == 2 and v.shape[1] == th else v for v in (wear, dirt))
    L = np.r_[0, np.cumsum(np.hypot(np.diff(r[:, 0]), np.diff(y[:, 0])))]; UV = np.stack([P[..., 0], P[..., 2]], -1) if uv is None else uv(P, a, L); n = fbm(P, .004, 3, seed)
    W = np.clip((.35 if wear is None else wear) + .45 * n, 0, 1); G = np.clip((.15 if dirt is None else dirt) + .25 * fbm(P, .003, 2, seed + 3), 0, 1); return g.grid(P, mat, UV, np.stack([W, G, .5 + 0 * W], -1), flip=flip)
side_uv = lambda P, a, L: np.stack([np.broadcast_to(a * R, P.shape[:2]), np.broadcast_to(L[:, None], P.shape[:2])], -1)


def lily(X, Z):
    """The cut on the lid: a lily seen from above, a ring of beads, and fine turned lines that the thumb has nearly rubbed away. Depth in metres, and how deep the dirt sits."""
    r, t = np.hypot(X, Z) / R, np.arctan2(X, Z); d = np.zeros_like(r); line = lambda q, w: np.exp(-(q / w) ** 2)
    for k, (n0, reach, fat) in enumerate(((0, .56, .30), (PI / 3, .50, .36))):           # three petals over three
        u = (t - n0 + PI / 3) % (2 * PI / 3) - PI / 3; a, b = r * np.cos(u), r * np.sin(u); s = np.clip(a / reach, 0, 1); half = fat * reach * np.sin(PI * s ** .80) ** 1.1 * (1 - .25 * s); inside = (a > .03) & (a < reach); other = 0 if k == 0 else covered
        o = line(np.abs(b) - half, .011) * inside * (1 - other); vein = line(b, .007) * step(.06, .14, s) * step(.92, .72, s) + sum(line(np.abs(b) - half * f, .005) * step(.15, .3, s) * step(.85, .6, s) * .6 for f in (.35, .65)); d += (o * 1.0 + vein * .55 * inside) * (1 if k == 0 else (1 - other)); covered = ((np.abs(b) < half) & inside).astype(float) if k == 0 else covered
        for m in (-1, 1): d += line(np.hypot(a - .155, b - m * .028), .014) * .8 if k == 0 else 0
    cut = d
    g = np.sin(48 * t + 5.5 * np.sin(r * 26)) * (r > .64) * (r < .80); turned = .5 * (g + 1) * step(.64, .66, r) * step(.80, .78, r)
    ring = line(r - .625, .010) + line(r - .82, .010); beads = -np.maximum(0, 1 - (np.hypot((r - .865), ((t * 56 / (2 * PI)) % 1 - .5) * (2 * PI / 56) * .865) / .032) ** 2) ** .5 * 1.6
    rub = np.clip(.55 + 1.0 * fbm(np.stack([X, Z], -1), .009, 2, 4) - .5 * line(np.hypot(X - .002, Z + .003), .0045), .16, 1); depth = (cut * .000085 + turned * .000042 + ring * .00008) * rub + beads * .00009; return depth, np.clip(cut * .9 + ring * .8 + turned * .55 + (beads == 0) * (r > .83) * (r < .9) * .7, 0, 1) * (.45 + .55 * rub)


def locket():
    if not W_("SM_Locket"): return
    g = Geo("SM_Locket"); th = 240; a = np.linspace(0, 2 * PI, th, endpoint=False); mill = .00009 * np.cos(a * 120) * np.clip(1.1 + .8 * noise(np.stack([np.cos(a), np.sin(a)], -1), .5, 3), 0, 1)
    dent = lambda y: np.zeros(th)
    # From the flat where the halves meet, over the milled edge, to the domed back.
    prof = [(.01000, .00008), (.01000, .00000), (.01150, .00000), (.01185, .00010), (.01195, .00030), (.01200, .00070), (.01200, .00150), (.01195, .00190), (.01180, .00212), (.01150, .00225)]; rr = F([np.full(th, r) + (mill if 4 <= i <= 7 else 0) for i, (r, _) in enumerate(prof)]); yy = F([np.full(th, y) for _, y in prof]); polar(g, "WarBrass", rr, yy, th, uv=side_uv, wear=F([.2, .8, .7, .95, .75, .45, .45, .75, .9, .6])[:, None], dirt=F([.8, .1, .1, .05, .25, .5, .5, .25, .1, .3])[:, None])
    q = np.linspace(1, 0, 60); r = .0115 * q; X, Z = r[:, None] * np.sin(a), r[:, None] * np.cos(a); y = .00225 + .00105 * (1 - q[:, None] ** 2) + .00003 * fbm(np.stack([X, Z], -1), .006, 3, 6) - .00020 * np.exp(-((X - .0045) ** 2 + (Z + .0052) ** 2) / .0016 ** 2) - .00012 * np.exp(-((X + .006) ** 2 + (Z - .001) ** 2) / .0011 ** 2); polar(g, "WarBrass", np.repeat(r[:, None], th, 1), y, th, seed=8, wear=.55)
    # The recess: a step, a thin rim rolled over the picture, and the picture.
    prof = [(.01000, .00000), (.00985, .00006), (.00975, .00060), (.00970, .00070), (.00955, .00052), (.00938, .00052), (.00925, .00066), (.00922, .00092)]; polar(g, "WarBrass", [p[0] for p in prof], [p[1] for p in prof], th, flip=True, uv=side_uv, wear=F([.8, .6, .1, .1, .75, .7, .2, .1])[:, None], dirt=F([.1, .2, .9, 1, .3, .3, .8, 1])[:, None])
    rp = np.linspace(.00935, 0, 14); polar(g, "LocketPicture", rp, np.full(14, .00086), 96, flip=True, uv=lambda P, a_, L: np.stack([P[..., 0] / (2 * .00935) + .5, (P[..., 2] - C[2]) / (2 * .00935) + .5], -1), wear=0.0, dirt=step(.0070, .0094, rp)[:, None] * .5)
    b = Asset("l"); M = "WarBrass"
    for x in (-.0028, 0, .0028): b.lathe([(0, -.00062), (.00072, -.00062), (.00080, -.00054), (.00080, .00054), (.00072, .00062), (0, .00062)], M, (x, 0, 0), (0, 90, 0), 24, rim=(1, 2, 3)); b.box((.00124, .00075, .0016), (x, .00045, -.00075), M, bev=.00012)
    b.lathe([(0, -.0037), (.00038, -.0037), (.00038, .0037), (0, .0037)], "Steel", (0, 0, 0), (0, 90, 0), 12)
    b.box((.0022, .0011, .0020), (0, .00165, -.0004), M, bev=.0003, seg=3); t = np.linspace(0, 2 * PI, 41)[:-1]; b.tube([(.00002 * math.sin(3 * v), .00165 + .00125 * math.sin(v), .00148 + .00125 * math.cos(v)) for v in t], .00040, M, seg=12, closed=True, wear_all=.6)                         # the eye
    b.tube([(.0021 * math.sin(v), .00165 + .0004 * math.cos(v), .00395 + .0021 * math.cos(v)) for v in t], .00036, M, seg=12, closed=True, wear_all=.6)                                                                                            # the ring the chain runs through
    b.box((.0017, .0005, .0007), (0, .00028, -2 * R - .0011 + .00085), "Steel", bev=.0001); b.lathe([(0, 0), (.0007, 0), (.0009, .0002), (.0007, .00045), (0, .0005)], M, (0, .00055, -2 * R - .0011 - .00005), (180, 0, 0), 20)
    s = kit.AX; fold(g, b, .0010); g.done("hull")


def lid():
    if not W_("SM_LocketLid"): return
    g = Geo("SM_LocketLid"); th = 360; a = np.linspace(0, 2 * PI, th, endpoint=False); mill = .00009 * np.cos(a * 120) * np.clip(1.1 + .8 * noise(np.stack([np.cos(a), np.sin(a)], -1), .5, 5), 0, 1)
    q = np.linspace(0, 1, 120); r = .0115 * q; X, Z = r[:, None] * np.sin(a), r[:, None] * np.cos(a); cut, soil = lily(X, Z); dome = -.00190 - .00110 * (1 - q[:, None] ** 2) ** .9; n = fbm(np.stack([X, Z], -1), .006, 3, 6) * .00004 + .00028 * np.exp(-((X + .0052) ** 2 + (Z - .0040) ** 2) / .0015 ** 2) + .00010 * np.exp(-((X - .0070) ** 2 + (Z + .0030) ** 2) / .0009 ** 2); polar(g, "WarBrass", np.repeat(r[:, None], th, 1), dome + cut + n, th, flip=False, seed=11, wear=.70 - .6 * soil, dirt=soil)
    prof = [(.01150, -.00190), (.01180, -.00180), (.01195, -.00160), (.01200, -.00130), (.01200, -.00060), (.01195, -.00024), (.01180, -.00006), (.01150, -.00003), (.01010, -.00003), (.00990, -.00010), (.00980, -.00040), (.00965, -.00100)]; rr = F([np.full(th, r_) + (mill if 2 <= i <= 5 else 0) for i, (r_, _) in enumerate(prof)]); polar(g, "WarBrass", rr, [p[1] for p in prof], th, flip=False, uv=side_uv, wear=F([.6, .9, .8, .5, .5, .8, .95, .7, .7, .5, .2, .2])[:, None], dirt=F([.3, .1, .2, .5, .5, .2, .05, .1, .1, .3, .7, .8])[:, None])
    q = np.linspace(1, 0, 40); r = .00965 * q; ring = np.sin(r * 2 * PI / .00022) * .000004; polar(g, "WarBrass", r, -.00100 - .00095 * (1 - q ** 2) ** .9 + ring, 180, flip=False, seed=14, wear=.30, dirt=.12 + .7 * q[:, None] ** 8)
    b = Asset("l"); M = "WarBrass"
    for x in (-.0014, .0014): b.lathe([(0, -.00062), (.00072, -.00062), (.00080, -.00054), (.00080, .00054), (.00072, .00062), (0, .00062)], M, (x, 0, 0), (0, 90, 0), 24, rim=(1, 2, 3)); b.box((.00124, .00075, .0016), (x, -.00045, -.00075), M, bev=.00012)
    b.box((.0034, .0011, .0011), (0, -.0009, -2 * R - .0011 - .00030), M, bev=.00035, seg=4)                                # where the nail goes
    fold(g, b, .0010); g.done("hull")


def chain(name, P, fine):
    """Links of drawn brass wire along a line, each a quarter turn from the last."""
    if not W_(name): return
    g = Geo(name); P = F(P, float); E = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; Q = []
    for p0, p1, p2, p3 in zip(E, E[1:], E[2:], E[3:]):
        u = np.linspace(0, 1, 160, endpoint=False)[:, None]; Q.append(.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    Q = np.concatenate(Q + [P[-1:]])
    cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; L, w, r = .0031, .0023, .00029; pitch = L - 2 * r - .00006; n = int(cum[-1] / pitch); k, m = (26, 9) if fine else (16, 6); t = np.linspace(0, 2 * PI, k, endpoint=False); ox, oy = np.sign(np.cos(t)) * np.maximum(0, (L - w) / 2) + (w / 2 - r) * np.cos(t), (w / 2 - r) * np.sin(t); lines = []; up = F((0, -1.0, .25)); prev = None
    for i in range(n):
        d = (i + .5) * pitch; p = F([np.interp(d, cum, Q[:, j]) for j in range(3)]); q = F([np.interp(d + .001, cum, Q[:, j]) for j in range(3)]); x = q - p; x /= np.linalg.norm(x); y = up - x * up.dot(x); y /= np.linalg.norm(y); z = np.cross(x, y); ang = (PI / 4 if i % 2 else -PI / 4) + rnd.uniform(-.22, .22); v = y * math.cos(ang) + z * math.sin(ang); tilt = rnd.uniform(-.07, .07); x2 = x * math.cos(tilt) + v * math.sin(tilt); v2 = v * math.cos(tilt) - x * math.sin(tilt); lines.append(p + x2 * ox[:, None] + v2 * oy[:, None])
    wires(g, lines, r, "WarChain", m, (.55, .35, .5), closed=True); return g, Q


def chains():
    half = [(0, .0017, .0062), (.0045, .0012, .0125), (.017, -.001, .032), (.036, .004, .066), (.054, .020, .100), (.066, .045, .128), (.068, .072, .146), (.056, .100, .156), (.030, .120, .160), (0, .126, .161)]
    P = F([(-x, y, z) for x, y, z in half[::-1]] + half[1:]); c = chain("SM_LocketChain", P, False)
    if c:
        g, Q = c; a = Asset("c"); e = Vector(Q[-1]); t = np.linspace(0, 2 * PI, 33)[:-1]; a.tube([tuple(e + Vector((.0030 * math.cos(v), .0001, .0030 * math.sin(v) - .0002))) for v in t], .00075, "WarChain", seg=10, closed=True, wear_all=.6); a.box((.0012, .0016, .0016), e + Vector((0, 0, .0034)), "WarChain", bev=.0003); a.add(_ball(.0007), "WarChain", Matrix.Translation(e + Vector((.0022, -.0009, .0022)))); fold(g, a, .001); g.done("none")
    h = [(0, .0017, .0062), (.004, .001, .0078), (.012, -.004, .0040), (.022, -.014, .0016), (.030, -.030, .0015), (.026, -.046, .0016), (.012, -.052, .0015), (-.002, -.046, .0017), (-.006, -.034, .0035), (.004, -.026, .0042), (.016, -.030, .0040), (.024, -.048, .0016), (.022, -.066, .0015), (.010, -.078, .0015)]
    back = [(0, .0017, .0062), (-.005, .002, .0075), (-.014, .004, .0035), (-.024, .000, .0016), (-.034, -.012, .0015), (-.036, -.028, .0015), (-.028, -.040, .0015), (-.016, -.062, .0016), (-.004, -.080, .0015)]
    c = chain("SM_LocketChainHand", F(back[::-1] + h[1:]), True)
    if c: c[0].done("none")
def _ball(r): b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=12, v_segments=8, radius=r); return b


W_ = None
def build(want):
    global W_; W_ = want; locket(); lid(); chains()
