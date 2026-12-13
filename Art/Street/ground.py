"""The road, the pavements, the sinkhole, the stairs and what grows there. All of it is modelled where it lies, so nothing repeats."""
import math, random
import numpy as np, bpy, bmesh
from mathutils import Matrix, Vector, geometry, kdtree
import kit, street_kit as k
from street_kit import Set, Z0, noise, step, put, obj, cube, prism, boo, bisect, xf, PI

PATH = np.array([(12.5, 3), (25, 4.5), (40, 6), (48, 4.4), (56, 4.1), (60, 3.5), (80, 3)], float)          # kept clear and level
X0, X1, YR, YL, KR, KL = 12.0, 96.0, -7.0, 13.0, -4.0, 10.0                    # street from, to; house lines right and left; kerbs right and left
WELL = (7.6, 12.2, 2.0, 4.0)                                                  # the hole of the stairs, with its walls
SINK = (52.2, 9.5, 4.1, 3.25)
PUDDLES = [(15.6, 5.8, 1.5, .8, .05), (19.5, 1.2, 1.7, .9, .05), (23.2, 7.2, 1.9, .9, .06), (30.8, 2.2, 2.1, 1.0, .06), (36.5, 7.6, 1.6, 1.0, .06), (43.4, 1.2, 2.4, 1.5, .08), (43.2, 6.4, 1.1, .8, .05), (57.5, .9, 2.0, 1.3, .07), (60.8, 5.6, 1.9, 1.0, .06), (67.5, 4.6, 2.6, 1.1, .07), (73.8, .4, 2.2, 1.4, .07), (77.5, 5.9, 1.9, 1.3, .07), (10.2, -2.5, 1.1, 2.2, .06), (9.9, 8.6, 1.0, 1.9, .06), (34.0, -2.6, 2.2, .8, .05), (50.5, 1.6, 1.8, 1.0, .07), (27.4, 9.2, 2.4, .6, .05)]

def to_path(P):
    P = np.asarray(P, float)[:, :2]; d = np.full(len(P), 1e9)
    for a, b in zip(PATH, PATH[1:]): t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.linalg.norm(P - (a + t[:, None] * (b - a)), axis=1))
    return d
def sink(P):
    """1 at the rim, 0 in the middle."""
    P = np.asarray(P, float); q = np.column_stack([(P[:, 0] - SINK[0]) / SINK[2], (P[:, 1] - SINK[1]) / SINK[3]]); r = np.linalg.norm(q, axis=1); a = q / np.maximum(r, 1e-6)[:, None]
    return r / (1 + noise(a * 1.4, .7, 3, 5) * .22)
_rs = np.random.RandomState(4); CELLS = np.column_stack([_rs.uniform(42, 64, 420), _rs.uniform(-4.2, 10.2, 420)])
_keep = []
for c in CELLS:
    if all(np.hypot(*(c - d)) > (.75 + .5 * abs(noise(c[None], 3, 1, 2)[0]) * 2) for d in _keep): _keep.append(c)
CELLS = np.array(_keep); TILT = _rs.normal(size=(len(CELLS), 3)) * (.085, .085, .075)
def cell(P): d = ((np.asarray(P, float)[:, None, :2] - CELLS[None]) ** 2).sum(2); return d.argmin(1)
def buckled(P): P = np.asarray(P, float); return step(43, 47, P[:, 0]) * (1 - step(58.5, 63, P[:, 0])) * step(.75, 1.9, to_path(P)) * (1 - step(9.2, 10, P[:, 1])) * step(-4, -3.2, P[:, 1])

def ground(P, plates=True):
    """Height of the road surface."""
    P = np.asarray(P, float)[:, :2]; x, y = P[:, 0], P[:, 1]; calm = .45 + .55 * step(.8, 2.0, to_path(P)); z = np.full(len(P), Z0)
    road = step(11.5, 13.5, x); z += road * (.035 * (1 - ((y - 3) / 7) ** 2) - .035) + noise(P, 7, 2, 1) * .045 * calm * step(12.2, 14.5, x) + noise(P, 1.3, 3, 2) * .014 * calm
    for px, py, rx, ry, d in PUDDLES:
        r = np.hypot((x - px) / rx, (y - py) / ry) * (1 + noise(P, 1.3, 3, 9) * .75); z -= d * (1 - step(.25, 1.25, r))
    b = buckled(P)
    if plates:
        i = cell(P); d = P - CELLS[i]; near = np.clip(1.9 - sink(P), 0, 1); dip = 1 + 1.6 * near; z += b * (TILT[i, 2] * 1.1 + (d * TILT[i, :2]).sum(1) * dip + .05)
    s = sink(P); z -= .30 * np.clip((1.55 - s) / .55, 0, 1) ** 2 * step(.55, 1.4, to_path(P))
    return z
def at(x, y, plates=True): return float(ground(np.array([[x, y]]), plates)[0])
def pave_z(P): P = np.asarray(P, float)[:, :2]; s = sink(P); return Z0 + .14 + noise(P, 5, 2, 12) * .05 + noise(P, 1.1, 2, 13) * .016 - .45 * np.clip((1.45 - s) / .45, 0, 1) ** 2

# ---------------------------------------------------------------- cracks
def voronoi(pts):
    r = geometry.delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-6); V, T = r[0], r[2]; C, E = [], {}
    for i, t in enumerate(T):
        a, b, c = [V[j] for j in t]; d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y)); d = d if abs(d) > 1e-9 else 1e-9
        C.append((((a.length_squared) * (b.y - c.y) + b.length_squared * (c.y - a.y) + c.length_squared * (a.y - b.y)) / d, (a.length_squared * (c.x - b.x) + b.length_squared * (a.x - c.x) + c.length_squared * (b.x - a.x)) / d))
        for j in range(3): E.setdefault(tuple(sorted((t[j], t[(j + 1) % 3]))), []).append(i)
    return [(C[e[0]], C[e[1]]) for e in E.values() if len(e) == 2]
def wiggle(a, b, amp, q, n=None):
    """A crack never runs straight."""
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); n = n or max(2, int(L / .07)); t = np.arange(n + 1) / n; d = np.array([-(b - a)[1], (b - a)[0]]) / max(L, 1e-6); P = a + t[:, None] * (b - a); s = q.randrange(99)
    return P + d * ((noise(P, .5, 3, s) * amp * 1.3 + noise(P, .13, 2, s + 1) * amp * .4) * np.sin(PI * t) ** .5)[:, None]
def cracks():
    """[(points, half width, depth)]"""
    q = random.Random(12); out = []
    for a, b in voronoi(CELLS):
        m = np.array([[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]])
        if not (42 < m[0, 0] < 64 and -5 < m[0, 1] < 11) or math.dist(a, b) < .05 or math.dist(a, b) > 5: continue
        s = float(buckled(m)[0]); w = .010 + .030 * s * q.uniform(.5, 1.4); out.append((np.linspace(a, b, max(3, int(math.dist(a, b) / .06))), w, .03 + .07 * s))
    def walk(x, y, ang, L, w, wander=.35, fork=.25):
        P, a = [(x, y)], ang
        while L > 0: a += q.gauss(0, wander) * .35 + (ang - a) * .12; s = q.uniform(.25, .55); x += s * math.cos(a); y += s * math.sin(a); L -= s; P.append((x, y))
        Q = np.concatenate([wiggle(p, r, .045, q) [:-1] for p, r in zip(P, P[1:])]); n = len(Q); out.append((Q, w, .045))
        if q.random() < fork and len(P) > 4 and w > .008: i = q.randrange(1, len(P) - 1); walk(*P[i], a + q.choice((-1, 1)) * q.uniform(.6, 1.2), q.uniform(1.5, 5), w * .7, wander, fork * .6)
    for i in range(15): walk(q.uniform(12, 88), q.choice((-3.4, -.3, 2.8, 3.2, 6.4, 9.2)) + q.gauss(0, .25), 0 if q.random() < .6 else PI, q.uniform(8, 26), q.uniform(.010, .022))               # along the lanes
    for i in range(30): walk(q.uniform(13, 92), q.choice((-4.3, 10.3)), 0, 0.1, .01) if False else walk(q.uniform(13, 92), *((-4.2, PI / 2) if q.random() < .5 else (10.2, -PI / 2)), q.uniform(4, 14.5), q.uniform(.009, .024), .5)           # across
    for cx, cy, r in ((18, 1, 2.2), (28, 7, 2.6), (34, .5, 2.2), (41, 8, 2.0), (66, 5.5, 2.6), (71, -1, 2.2), (77, 4, 2.6), (22, 9, 1.4), (10, 8, 1.8), (10, -5, 2.0)):          # crazed patches
        pts = [(cx + r * q.uniform(-1.3, 1.3), cy + r * q.uniform(-1.3, 1.3)) for _ in range(int(r * r * 13))]
        for a, b in voronoi(pts):
            if math.dist(a, (cx, cy)) < r * q.uniform(.7, 1.05) and math.dist(a, b) < .8 and math.dist(a, b) > .06: out.append((wiggle(a, b, .02, q), q.uniform(.006, .012), .025))
    return out
CR = None
def crack_list():
    global CR
    CR = CR or cracks(); return CR

MARKS = [(13.6 + 0, KR + .35 + i * .98, 16.8, KR + .35 + i * .98 + .52) for i in range(14)] + [(17.5, KR + .4, 17.85, 2.85)] + [(20 + i * 6, 2.93, 23 + i * 6, 3.07) for i in range(12)]
def in_marks(P, pad=0): return np.any([(P[:, 0] > a - pad) & (P[:, 0] < c + pad) & (P[:, 1] > b - pad) & (P[:, 1] < d + pad) for a, b, c, d in MARKS], axis=0)

def rim(n=150):
    a = np.arange(n) / n * 2 * PI; d = np.column_stack([np.cos(a), np.sin(a)]); R = (1 + noise(d * 1.4, .7, 3, 5) * .22); return np.column_stack([SINK[0] + d[:, 0] * SINK[2] * R, SINK[1] + d[:, 1] * SINK[3] * R])

def road(asset):
    """One triangulation of the whole street, with the cracks drawn into it, then cut into pieces."""
    done = {}
    for s in range(7): asset(lambda s=s: (done.update(f=_road()) if not done else None, done["f"](s)), f"SM_StreetRoad{s}")
def _road():
    q = np.random.RandomState(3); pts, edges, centre = [], [], []
    def line(P, closed=False):
        i = len(pts); pts.extend(map(tuple, P)); n = len(P); edges.extend((i + j, i + j + 1) for j in range(n - 1)); closed and edges.append((i + n - 1, i))
    R = rim(); line(R, True); x0, x1, y0, y1 = WELL
    out = [(7.95, -24), (12.05, -24), (12.05, -7.4), (96, -7.4), (96, 13.4), (12.05, 13.4), (12.05, 30), (7.95, 30)]; line(np.concatenate([np.linspace(a, b, max(2, int(math.dist(a, b) / .35)))[:-1] for a, b in zip(out, out[1:] + out[:1])]), True)
    line([(x0 + .02, y0 + .03), (x1 - .01, y0 + .03), (x1 - .01, y1 - .03), (x0 + .02, y1 - .03)], True)
    for a, b, c, d in MARKS: line([(a, b), (c, b), (c, d), (a, d)], True)
    for P, w, dep in crack_list():
        keep = (P[:, 0] > 8.1) & (P[:, 0] < 95.8) & (P[:, 1] > -4.1) & (P[:, 1] < 10.1) & (sink(P) > 1.02) | (P[:, 0] > 8.1) & (P[:, 0] < 11.9) & (np.abs(P[:, 1] - 3) > 3.2); run = []
        for p, ok in list(zip(P, keep)) + [(None, False)]:
            if ok: run.append(p); continue
            if len(run) > 2:
                Q = np.array(run); t = np.gradient(Q, axis=0); n = np.column_stack([-t[:, 1], t[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; e = np.sin(PI * np.clip(np.arange(len(Q)) / (len(Q) - 1), 0, 1)) ** .35 * (1 + noise(Q, .35, 2, 4) * .9); e = np.clip(e, .15, 2)
                line(Q); line(Q + n * (w * e)[:, None]); line(Q - n * (w * e)[:, None]); centre += [(p[0], p[1], w * f, dep * f) for p, f in zip(Q, e)]
            run = []
    g = .24; gx, gy = np.meshgrid(np.arange(8, 96, g), np.arange(-24, 30, g)); G = np.column_stack([gx.ravel(), gy.ravel()]) + q.uniform(-.06, .06, (gx.size, 2)); G = G[(G[:, 0] > 12.1) & (G[:, 1] > -7.3) & (G[:, 1] < 13.3) | (G[:, 0] < 12.0)]; pts.extend(map(tuple, G))
    fine = q.uniform((43, -4), (64, 10), (9000, 2)); pts.extend(map(tuple, fine))
    r = geometry.delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5); V = np.array([tuple(v) for v in r[0]]); T = np.array([t for t in r[2] if len(t) == 3]); C = V[T].mean(1); print("  road", len(V), len(T))
    inside = ((C[:, 0] > 12.05) & (C[:, 1] > -7.4) & (C[:, 1] < 13.4) | (C[:, 0] < 12.05)) & (sink(C) > 1.0) & ~((C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0 + .03) & (C[:, 1] < y1 - .03)); T, C = T[inside], C[inside]
    a_, b_, c_ = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; cw = (b_[:, 0] - a_[:, 0]) * (c_[:, 1] - a_[:, 1]) - (b_[:, 1] - a_[:, 1]) * (c_[:, 0] - a_[:, 0]) < 0; T[cw] = T[cw][:, ::-1]
    z = ground(V); kd = kdtree.KDTree(len(centre))
    for i, c in enumerate(centre): kd.insert((c[0], c[1], 0), i)
    kd.balance(); near = np.full(len(V), 9.0); wid = np.zeros(len(V))
    for i, v in enumerate(V):
        _, j, d = kd.find((v[0], v[1], 0)); c = centre[j]; wid[i] = c[2]; near[i] = d
        if d < c[2]: z[i] -= c[3] * (1 - d / c[2])
        elif d < c[2] + .10: z[i] += .006 * (1 - (d - c[2]) / .10)
    side = (V[:, 1] > KL + .1) | (V[:, 1] < KR - .1); side &= V[:, 0] > 12.1; z = np.where(side, pave_z(V) - .085, z)                    # under the paving
    apron = (V[:, 0] < 13.2) & (np.abs(V[:, 1] - 3) < 3.25); z = np.where(apron & (V[:, 0] < 13.1) & (np.abs(V[:, 1] - 3) < 3.15), Z0 - .05, z)
    nd = near[T].mean(1); nw = wid[T].mean(1); mark = in_marks(C); lum = noise(C, 1.2, 3, 31); soil = (nd < nw * .72) | (C[:, 1] > KL + .08) & (C[:, 0] > 12.05) | (C[:, 1] < KR - .08) & (C[:, 0] > 12.05) | (np.abs(C[:, 1] - 3) < 3.15) & (C[:, 0] < 13.1)
    gut = np.minimum(np.abs(C[:, 1] - KL), np.abs(C[:, 1] - KR)); soil |= (gut < .10 + .28 * np.clip(noise(C, 1.6, 3, 33), 0, 1)) & (C[:, 0] > 12.05); P3 = np.column_stack([V, z]); e1, e2 = P3[T[:, 1]] - P3[T[:, 0]], P3[T[:, 2]] - P3[T[:, 0]]; nn = np.cross(e1, e2); steep = (nn[:, 2] / np.maximum(np.linalg.norm(nn, axis=1), 1e-12) < .72) & (np.ptp(z[T], axis=1) > .045) & (C[:, 1] < KL) & (C[:, 1] > KR); idx = np.where(steep, 3, np.where(soil, 1, np.where(mark, 2, 0)))
    dirt = lambda P, nd_: np.clip(1 - nd_ / .16, 0, 1) * .9
    kd2 = kd
    def paint(P, N, names, R, G):
        n = np.array([(lambda h: h[2] - centre[h[1]][2] * .5)(kd2.find((p[0], p[1], 0))) for p in P]); big = np.array([1.0]) ; gt = np.minimum(np.abs(P[:, 1] - KL), np.abs(P[:, 1] - KR))
        G = np.clip(np.clip(1 - n / .14, 0, 1) ** 1.5 * .8 + np.clip(.35 - gt, 0, 1) * 1.6 + np.clip(noise(P, 2.6, 4, 40) * 1.5 - .12, 0, .75), 0, 1); R = np.clip(np.clip(1 - np.abs(n - .03) / .05, 0, 1) * .85 + np.clip(noise(P, 3.5, 3, 41) * 1.3, 0, .6), 0, 1)
        for px, py, rx, ry, _ in PUDDLES: r = np.hypot((P[:, 0] - px) / rx, (P[:, 1] - py) / ry) * (1 + noise(P, 1.3, 3, 9) * .75); G = np.maximum(G, .95 * step(1.9, .95, r + noise(P, .5, 3, 14) * .5))
        return G * 0 + np.where(names == "StreetMark", .55 + noise(P, .9, 3, 44) * .8, R), G
    cuts = [7, 12.05, 26, 40, 54, 68, 82, 97]
    def make(s):
            m = (C[:, 0] >= cuts[s]) & (C[:, 0] < cuts[s + 1]); u, inv = np.unique(T[m], return_inverse=True); a = Set(f"SM_StreetRoad{s}")
            a.ob(obj("r", P3[u], inv.reshape(-1, 3), ("StreetAsphalt", "StreetMud", "StreetMark", "StreetBreak"), idx[m]), offset=False, part=.5); a.finish("mesh", paint, ao=0, sharp=35, weld=1e-6)
    return make

def sinkhole():
    """What is under the road: asphalt, hard core, clay, a broken pipe, water."""
    R = rim(); n = len(R); c = np.array(SINK[:2]); top = np.where((R[:, 1] > KL), pave_z(R) - .085, ground(R)); a = Set("SM_StreetSinkhole"); L, M = [np.column_stack([R, top])], []
    prof = [(-.04, .985, 0), (-.13, 1.0, 0), (-.16, 1.035, 1), (-.32, 1.02, 1), (-.52, 1.05, 1), (-.62, 1.0, 2), (-.95, .99, 2), (-1.35, .95, 2), (-1.75, .93, 2), (-2.1, .86, 2), (-2.45, .74, 2), (-2.7, .55, 2), (-2.78, .30, 2), (-2.80, .10, 2)]
    for d, s, m in prof:
        P = c + (R - c) * s; Q = np.column_stack([P, np.full(n, Z0 + d) + (top - Z0) * max(0, 1 + d / 1.2)]); w = noise(Q, .55, 4, 3) * (.05 if m == 0 else .16 if m == 1 else .34) ; nn = (R - c) / np.linalg.norm(R - c, axis=1)[:, None]; Q[:, :2] += nn * (w * (s > .4))[:, None]; Q[:, 2] += noise(Q, .6, 3, 8) * (.04 if m < 2 else .16); L.append(Q); M += [m] * n
    V = np.concatenate(L); F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(len(L) - 1) for j in range(n)]; F.append([(len(L) - 1) * n + j for j in range(n)][::-1]); M.append(2)
    o = obj("pit", V, F, ("StreetBreak", "StreetDebris", "StreetMud"), M); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if b.calc_volume() > 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > .16], cuts=1, use_grid_fill=True); b.to_mesh(o.data); b.free(); k.pit(o, .05, .16, 3, 5, only=lambda V, N: V[:, 2] < Z0 - .05); a.ob(o, offset=False)
    q = random.Random(6); a.lathe([(0, 0), (1, 0), (1, .01)], "StreetPuddle", (c[0] + .2, c[1] - .1, Z0 - 2.52), seg=40) if False else a.ob(obj("w", [(c[0] + 2.9 * math.cos(t), c[1] + 2.3 * math.sin(t), Z0 - 2.50) for t in np.arange(28) / 28 * 2 * PI], [list(range(28))], ("StreetPuddle",)), offset=False)
    for s, (y, z) in enumerate(((9.9, 1.35), (10.9, 1.05))):                                         # a water main and a sleeve with cables
        rr_ = (.19, .10)[s]; x = SINK[0] - 4.6; a.tube([(x, y, z), (x + 1.35 + s * .4, y, z)], rr_, ("StreetRail", "StreetTrim")[s], seg=20); a.lathe([(rr_ * 1.25, 0), (rr_ * 1.25, .10), (rr_, .12)], "StreetRail", (x + .9, y, z), (0, 90, 0), seg=20); a.tube([(x + 1.30 + s * .4, y, z), (x + 1.36 + s * .4, y, z)], rr_ * .88, "Dark", seg=20)
        X = SINK[0] + 4.5; a.tube([(X, y - .1, z - .05), (X - 1.0 - s * .3, y - .1, z - .1)], rr_, ("StreetRail", "StreetTrim")[s], seg=20)
    for i in range(7):
        y, z = 10.75 + q.uniform(0, .3), 1.05; P = [(SINK[0] - 4.3, y, z)] + [(SINK[0] - 3.2 + t * q.uniform(.5, .9), y + q.uniform(-.1, .1) * t * 3, z - t * t * q.uniform(.5, 1.3)) for t in (.0, .4, .8, 1.2)]; a.tube(P, .016, "Rubber", seg=6, bend=.15)
    def dump(n, size, seed):
        q = random.Random(seed)
        for i in range(n):
            t, r = q.uniform(0, 6.28), q.uniform(.35, .85); s = q.uniform(*size); x, y = c[0] + SINK[2] * r * math.cos(t), c[1] + SINK[3] * r * math.sin(t); z = Z0 - 2.75 + .75 * max(0, r - .45) + s * .15; a.ob(k.chunk((s, s * q.uniform(.6, 1), s * q.uniform(.3, .6)), q.randrange(999), face="StreetAsphalt", cell=max(.05, s * .25)), xf((x, y, z), (q.uniform(-40, 40), q.uniform(-40, 40), q.uniform(0, 360))))
    dump(46, (.12, .45), 2); dump(9, (.6, 1.1), 4)
    a.finish("mesh", lambda P, N, m, R_, G: (R_, np.clip(G * .8 + np.clip((Z0 - .6 - P[:, 2]) * .35, 0, .6), 0, 1)), ao=.9, gain=1.8)

def plates(a_seed=3):
    """Slabs of asphalt that slid into the hole or stand up round it."""
    a = Set("SM_StreetPlates"); q = random.Random(a_seed)
    R = rim(); hang = []
    for t, tilt, w, d, over in ((-148, 33, 1.7, 1.25, .35), (-112, 52, 1.6, 1.3, .22), (-76, 38, 1.9, 1.2, .40), (-38, 47, 1.6, 1.4, .30), (-8, 62, 1.5, 1.0, .18), (172, 58, 1.5, 1.2, .2), (38, 44, 1.3, 1.0, .3)):                   # lying over the rim, sliding in
        p = R[int((t % 360) / 360 * len(R))]; c = np.array(SINK[:2]); n = (c - p) / np.linalg.norm(c - p); ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); m = p + n * (w / 2 - over) * ct; hang.append((m[0], m[1], math.degrees(math.atan2(n[1], n[0])) + q.uniform(-9, 9), tilt, w, d, float(ground([p])[0] if p[1] < KL else pave_z([p])[0]) - Z0 - (w / 2 - over) * st - .03))
    for x, y, yaw, tilt, w, d, dz in hang + [(51.9, 9.0, 100, 14, 1.6, 1.2, -2.45), (47.2, 6.9, 200, -13, 1.4, 1.1, .10), (57.2, 6.6, -30, -16, 1.5, 1.0, .10), (45.6, 1.3, 70, -11, 1.3, 1.1, .07), (58.6, -1.2, 10, -12, 1.4, 1.2, .08)]:
        z = (at(x, y, False) if sink([[x, y]])[0] > 1.15 else Z0) + dz; M = xf((x, y, z), (0, tilt, yaw)); o = k.slab(w, d, .13, q.randrange(999), m="StreetAsphalt", bars=False, cell=.2); a.ob(o, M)
        for i in range(0 if -2 < dz < -.02 or tilt > 30 else 3): s = q.uniform(.1, .25); a.ob(k.chunk((s, s, s * .6), q.randrange(999), face="StreetAsphalt", cell=.07), xf((x + q.uniform(-.9, .9), y + q.uniform(-.8, .8), z + (.02 if dz > -.2 else -.25)), (q.uniform(-30, 30), 0, q.uniform(0, 360))))
    a.finish("mesh", ao=.3)

def puddles():
    a = Set("SM_StreetPuddles"); q = random.Random(1)
    for x, y, rx, ry, d in PUDDLES:
        e = [(x + rx * f * math.cos(t), y + ry * f * math.sin(t)) for f in (1.36, 1.45) for t in np.arange(60) / 60 * 6.2832]; z = float(ground(np.array(e), False).min()) - .004
        G = [(x + rx * u * 1.45 * math.cos(t), y + ry * u * 1.45 * math.sin(t)) for u in (.45, .7, .85, 1.0) for t in np.arange(36) / 36 * 6.2832]; V = [(x, y, z)] + [(p, r, z) for p, r in G]; F = [(0, 1 + i, 1 + (i + 1) % 36) for i in range(36)] + [(1 + j * 36 + i, 1 + (j + 1) * 36 + i, 1 + (j + 1) * 36 + (i + 1) % 36, 1 + j * 36 + (i + 1) % 36) for j in range(3) for i in range(36)]
        V = np.array(V); keep = [f for f in F if (ground(V[list(f)], False) < z + .025).any() and (np.abs(V[list(f), 1] - 3) < 6.95).all()]
        if keep: a.ob(obj("p", V, keep, ("StreetPuddle",)), offset=False)
    a.finish("mesh", lambda P, N, m, R, G: (R * 0, G * 0), ao=0)

# ---------------------------------------------------------------- pavements
def paving(asset):
    q0 = random.Random(5)
    def slabs(a, x0, x1, y0, y1, px, py, zf, seed, miss=.035, thick=.07, skip=lambda x, y: False):
        q = random.Random(seed); nx, ny = round((x1 - x0) / px), round((y1 - y0) / py)
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + (i + .5) * px, y0 + (j + .5) * py; s = float(sink([[x, y]])[0])
                if skip(x, y) or s < 1.06 or q.random() < miss or (s < 1.25 and q.random() < .35): continue
                z = float(zf(np.array([[x, y]]))[0]); e = np.array([[x + .3, y], [x - .3, y], [x, y + .3], [x, y - .3]]); g = zf(e); bad = 1 + 4 * (s < 1.6) + 3 * (q.random() < .06); ry_, rx_ = -math.degrees(math.atan((g[0] - g[1]) / .6)) + q.gauss(0, .55) * bad, math.degrees(math.atan((g[2] - g[3]) / .6)) + q.gauss(0, .55) * bad
                b = bmesh.new(); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((px - .012, py - .012, thick, 1))); cut = q.random() < (.16 if s > 1.5 else .7); parts = [b]
                for c in range(q.choice((1, 1, 2, 3)) if cut else 0):                                          # cracked right through
                    an, off, new = q.uniform(0, PI), q.uniform(-.13, .13), []
                    for p in parts:
                        for sg in (1, -1):
                            d = p.copy(); n = Vector((math.cos(an) * sg, math.sin(an) * sg, 0)); r = bmesh.ops.bisect_plane(d, geom=d.verts[:] + d.edges[:] + d.faces[:], plane_co=n * (off * sg - .003), plane_no=n, clear_outer=True, dist=1e-5); es = [g_ for g_ in r["geom_cut"] if isinstance(g_, bmesh.types.BMEdge)]
                            if es: bmesh.ops.holes_fill(d, edges=es, sides=0)
                            if len(d.verts) > 5: new.append(d)
                    parts = new
                for p in parts:
                    bmesh.ops.bevel(p, geom=[e_ for e_ in p.edges if max(v.co.z for v in e_.verts) > 0 and e_.calc_length() > .02], offset=.006, segments=2, profile=.5, affect="EDGES", clamp_overlap=True); w = [f for f in p.faces if f.calc_area() < .012 * px * 2 and f.normal.z > .05]; p.normal_update()
                    w = [f for f in p.faces if .1 < f.normal.z < .98]; a.add(p, "StreetPaving", xf((x, y, z - thick / 2 + q.gauss(0, .004)), (rx_ + (q.gauss(0, 1.2) if cut else 0), ry_ + (q.gauss(0, 1.2) if cut else 0), q.gauss(0, .4))), wear=w)
    def kerb(a, x0, x1, y, side, seed):
        q = random.Random(seed); x = x0
        while x < x1 - .01:
            s = float(sink([[x + .5, y]])[0])
            if s > 1.10 and q.random() > .02:
                z = float(pave_z([[x + .5, y]])[0]); t = 2.2 if s < 1.7 else 1; b = bmesh.new(); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((.99, .16, .30, 1))); up = [e for e in b.edges if min(v.co.z for v in e.verts) > 0]; w = bmesh.ops.bevel(b, geom=up, offset=.022, segments=3, profile=.5, affect="EDGES")["faces"]
                for i in range(1, 10): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(-.5 + i * .1, 0, 0), plane_no=(1, 0, 0), dist=1e-5)
                P = np.array([v.co for v in b.verts]); sd = q.randrange(99); chip = np.clip(noise(P + sd, .16, 2, sd) - .22, 0, 1) * .16
                for v, c in zip(b.verts, chip):
                    if v.co.z > .05: v.co.z -= c; v.co.y *= 1 - c * 1.5
                w = [f for f in b.faces if f.is_valid and .05 < f.normal.z < .97]; a.add(b, "StreetKerb", xf((x + .5, y, z - .15 + .012 + q.gauss(0, .004) * t), (q.gauss(0, .7) * t, q.gauss(0, .5) * t, q.gauss(0, .5) * t)), wear=w)
            x += 1.0
    def paint(P, N, m, R, G): return np.clip(R * (.75 + noise(P, .5, 2, 5)) + np.clip(noise(P, 1.5, 3, 6) * 1.2, 0, .5), 0, 1), np.clip(G * .6 + np.clip(noise(P, 1.9, 4, 7) * 1.7, 0, .7) + np.where(P[:, 1] > 3, np.clip(P[:, 1] - 12.4, 0, 1), np.clip(-6.4 - P[:, 1], 0, 1)) * 1.3, 0, 1)
    for s in range(6):
        x0, x1 = 12 + 14 * s, 26 + 14 * s
        for name, y0, y1, ky, sd in (("L", 10.16, 13.04, 10.08, 1), ("R", -7.04, -4.16, -4.08, -1)):
            def make(x0=x0, x1=x1, name=name, y0=y0, y1=y1, ky=ky, sd=sd, s=s):
                a = Set(f"SM_StreetPave{name}{s}"); slabs(a, x0, x1, y0, y1, 14 / 29, 2.88 / 6, pave_z, 100 * s + (name == "L")); kerb(a, x0, x1, ky, sd, 7 * s + (name == "L")); a.finish("mesh", paint, ao=.12, gain=1.1)
            asset(make, f"SM_StreetPave{name}{s}")
    def apron():
        a = Set("SM_StreetApron"); slabs(a, 8.0, 13.0, -.1, 6.1, .5, 6.2 / 13, lambda P: np.full(len(P), Z0 + .012), 77, miss=.02, skip=lambda x, y: x < 12.25 and 1.75 < y < 4.25)
        for y0, y1 in ((1.79, 2.0), (4.0, 4.21)): a.span((8.0, y0, Z0 - .06), (12.2, y1 - (.0), Z0 + .006), "StreetPaving", bev=.005)
        for x, y, w, d in ((13.08, 3, .14, 6.3), (10.5, -.18, 5.0, .14), (10.5, 6.18, 5.0, .14)): a.box((w, d, .2), (x, y, Z0 - .085), "StreetKerb", bev=.012)
        a.finish("mesh", paint, ao=.12, gain=1.1)
    asset(apron, "SM_StreetApron")

# ---------------------------------------------------------------- weeds, leaves, litter
def greens(asset):
    """Where water and earth are: cracks, gutters, the foot of the walls. Not on the path, where feet have been."""
    for s in range(6):
        def make(s=s):
            q = random.Random(60 + s); x0, x1 = (8.2 if s == 0 else 12 + 14 * s), 26 + 14 * s; a = Set(f"SM_StreetWeeds{s}"); C = [(p[0], p[1]) for P, w, d in crack_list() if w > .012 for p in P[::3]]; q.shuffle(C); n = 0
            def ok(x, y, c=1.0): return not (7.5 < x < 12.6 and 1.6 < y < 4.4) and to_path([[x, y]])[0] > c and sink([[x, y]])[0] > 1.03
            def z_(x, y): return (at(x, y) - .03) if KR - .02 < y < KL + .02 or x < 12 else float(pave_z([[x, y]])[0]) - .06
            for x, y in C:
                if n > 440: break
                if not x0 <= x < x1 or not -4 < y < 10 or not ok(x, y, .95): continue
                d = float(noise([[x, y]], 2.4, 2, 70)[0])
                if d + q.uniform(-.18, .34) < .0: continue
                n += 1; h = .10 + .34 * max(0, d) + q.uniform(0, .12); k.tuft(a, (x, y, z_(x, y)), h, q.randint(6, 14), q.random(), spread=.045 + h * .08, w=.005 + h * .012)
                if q.random() < .10: k.weed(a, (x + .05, y, z_(x, y)), h * 1.7 + .12, q.random())
            for i in range(370):                                                                     # gutters, joints, foot of walls
                x, (y, c) = q.uniform(max(12.2, x0), x1), q.choice(((-3.95, .3), (9.95, .3), (-6.93, .0), (12.93, .0), (q.uniform(-6.8, -4.3), .8), (q.uniform(10.3, 12.8), .8))); d = float(noise([[x, y]], 3.0, 2, 71)[0])
                if d + q.uniform(-.2, .3) < .0 + c * .12 or not ok(x, y): continue
                h = .14 + .42 * max(0, d) + q.uniform(0, .15); h *= 1 - .4 * c; k.tuft(a, (x, y + q.gauss(0, .03), z_(x, y)), h, q.randint(7, 15), q.random(), spread=.05 + h * .1, w=.005 + h * .012)
                if q.random() < .22: k.weed(a, (x, y, z_(x, y)), h * 2.0 + .15, q.random())
            a.finish("none", lambda P, N, m, R, G: (R, G * 0 + .15), ao=0, sharp=180, weld=1e-7)
        asset(make, f"SM_StreetWeeds{s}")
    def litter(name, seed, n):
        def make():
            """Dead leaves and papers, flat on the ground over 3 x 2 m; thrown about by wind, so drawn together in strings."""
            q = random.Random(seed); a = Set(name)
            for i in range(n):
                x = q.gauss(0, .75); y = .35 * math.sin(x * 2 + seed) + q.gauss(0, .30); l = q.uniform(.035, .085); k.leaf(a, (x, y, .004 + q.random() * .012), q.uniform(0, 6.28), l, l * q.uniform(.5, .8), q.uniform(-.05, .35), "StreetLeaf", fold=q.uniform(-.4, .5), tip=q.uniform(-.3, .5), wear=q.uniform(0, .5))
            a.finish("none", ao=0, sharp=180)
        asset(make, name)
    litter("SM_StreetLeavesA", 1, 150); litter("SM_StreetLeavesB", 2, 90)
    def papers():
        q = random.Random(9); a = Set("SM_StreetPapers")
        for i in range(9):
            x, y, yaw, w, h = q.gauss(0, .9), q.gauss(0, .6), q.uniform(0, 6.28), .21, .297; g = k.grid("p", w, h, .035); V = k.verts(g); s = q.randrange(99); V[:, 2] = .006 + np.clip(noise(V, .16, 2, s) + .12, 0, 1) * q.choice((.012, .02, .05)); V[:, :2] -= (w / 2, h / 2); k.setverts(g, V); g.data.materials.append(k.mat("StreetPaper")); g = k.thicken(g, .0009); a.ob(g, xf((x, y, 0), (0, 0, math.degrees(yaw))), uv="kept")
        a.finish("none", lambda P, N, m, R, G: (np.clip(noise(P, .2, 2, 3), 0, 1), np.clip(noise(P, .3, 3, 4) * 1.5, 0, 1)), ao=0, sharp=60)
    asset(papers, "SM_StreetPapers")

# ---------------------------------------------------------------- the stairs up from the basement
def stairs():
    a = Set("SM_StreetStairs"); n, rise, tread = 14, 2.4 / 14, 3.8 / 14; prof = [(7.98, -.25), (12.2, -.25), (12.2, Z0 - .0)]; top = [(12.2 - i * tread, Z0 - i * rise) for i in range(n)]; P = [(7.98, -.25), (12.2, -.25)]
    for i in range(n): x, z = 12.2 - i * tread, Z0 - i * rise; P += [(x, z), (x - tread, z)]
    P += [(8.4, 0), (7.98, 0)]; P = [p for i, p in enumerate(P) if i == 0 or math.dist(p, P[i - 1]) > 1e-6]
    o = prism(P, 2.19, 3.81, "y", "StreetWall"); bisect(o, .055, "y"); bisect(o, .07, "x"); bisect(o, .06, "z"); V = k.verts(o); nose = np.zeros(len(V))
    for i in range(n): x, z = 8.4 + i * tread, (i + 1) * rise; nose = np.maximum(nose, np.clip(1 - np.hypot(V[:, 0] - x, V[:, 2] - z) / .04, 0, 1))
    mid = np.exp(-((V[:, 1] - 3) / .42) ** 2); chip = np.clip(noise(V, .11, 2, 3) - .10, 0, 1); V[:, 2] -= nose * (.012 + chip * .085 + mid * .012); V[:, 0] += nose * (.010 + chip * .07); V[:, 2] -= mid * .006 * (np.abs(V[:, 2]) > .01); V[:, 2] += noise(V, .35, 2, 4) * .006; k.setverts(o, V); a.ob(o, offset=False)
    for i in range(n): x = 8.4 + (i + .0) * tread; a.box((.035, 1.40, .006), (x + .062, 3, (i + 1) * rise - .001), "Rubber", bev=.002) if i % 1 == 0 and i not in (3, 8, 9) else None          # strips against slipping, three are gone
    for s, y0, y1 in ((-1, 2.0, 2.2), (1, 3.8, 4.0)):
        w = prism([(7.98, -.25), (12.2, -.25), (12.2, Z0 + .9), (7.98, Z0 + .9)], y0, y1, "y", "StreetWall")
        if s > 0: k.boo(w, prism(k.blob_outline(12.25, Z0 + .95, .85, .55, 30, .35, 3), y0 - .2, y1 + .2, "y", "StreetBreak", wob=.04, seed=3))                # the corner a car took with it
        else: k.boo(w, prism(k.blob_outline(10.2, Z0 + 1.0, .5, .27, 24, .4, 8), y0 - .2, y1 + .2, "y", "StreetBreak", wob=.03, seed=4))
        bisect(w, .16); V = k.verts(w); V[:, 1] += noise(V, 1.5, 2, 6) * .006; k.setverts(w, V); a.ob(w, offset=False)
        for x in (9.25, 10.5, 11.75) if s < 0 else (9.25, 10.5): a.span((x - .006, y0 + (.196 if s < 0 else -.002), 0.2), (x + .006, y0 + (.203 if s < 0 else .006), Z0 + .86), "Dark", bev=0)       # joints
    for x, z in ((11.85, Z0 + .70), (11.95, Z0 + .52), (12.08, Z0 + .40)): a.rebar((x, 3.9, z), (.8, .1, .5), .45, .007, .7, .2, x)
    # Railing: a handrail on brackets along the wall, torn off half way on one side; posts and bars on the wall, one panel bent out and one gone.
    line = lambda x: max(0, (x - 8.4) / 3.8 * 2.4)
    R = [(8.25, 2.27, .92)] + [(x, 2.27, line(x) + .92) for x in (8.5, 9.5, 10.6, 11.7)] + [(12.15, 2.27, Z0 + .70)]; a.tube(R, .021, "StreetRail", seg=14, bend=.1)
    for x in (8.7, 9.8, 10.9, 11.9): z = line(x) + .92; a.tube([(x, 2.20, z - .07), (x, 2.255, z - .07), (x, 2.27, z - .02)], .008, "StreetRail", seg=8, bend=.03); a.lathe([(.028, 0), (.028, .005), (0, .006)], "StreetRail", (x, 2.20, z - .07), (-90, 0, 0), 14)
    a.tube([(8.3, 3.73, .92), (8.5, 3.73, .97), (9.4, 3.73, line(9.4) + .92), (9.9, 3.66, line(9.9) + .80), (10.25, 3.45, line(10.25) + .42), (10.45, 3.36, line(10.45) + .10)], .021, "StreetRail", seg=14, bend=.15)
    for x in (8.7, 9.4): z = line(x) + .92; a.tube([(x, 3.80, z - .07), (x, 3.745, z - .07), (x, 3.73, z - .02)], .008, "StreetRail", seg=8, bend=.03)
    def panel(x0, x1, y, lean=0, M=None, gap=()):
        T = M or Matrix(); L = x1 - x0; pt = lambda x, z: T @ Vector((x, y + lean * z * z, Z0 + .9 + z))
        for z in (.10, .42): a.tube([pt(x0 + L * i / 6, z + (.03 * math.sin(i * 2.1) * abs(lean) * 4)) for i in range(7)], .016, "StreetRail", seg=8)
        for i in range(int(L / .12)):
            if i in gap: continue
            x = x0 + .06 + i * .12; a.tube([pt(x, .10), pt(x + lean * .05, .26), pt(x, .42)], .007, "StreetRail", seg=6)
        for x in (x0, x1): a.tube([pt(x, -.06), pt(x, .45)], .019, "StreetRail", seg=8); a.lathe([(.05, 0), (.05, .008), (.02, .012)], "StreetRail", T @ Vector((x, y, Z0 + .9)), seg=12)
    panel(8.2, 9.5, 2.1, gap=(4,)); panel(10.85, 12.05, 2.1, lean=-.9, gap=(2, 3, 7)); panel(8.2, 9.8, 3.9, gap=(7, 8)); a.span((7.98, 1.98, Z0 + .28), (8.05, 4.02, Z0 + .9), "StreetWall", bev=.004) if False else None
    q = random.Random(4)
    for i in range(46): x = q.triangular(8.0, 11.9, 8.2); y = 3 + q.choice((-1, 1)) * (.8 - abs(q.gauss(0, .16))); s = q.uniform(.02, .09); st = math.floor((x - 8.4) / tread) + 1; a.ob(k.chunk((s, s, s * .7), q.randrange(999), cell=.04), xf((x, min(3.76, max(2.24, y)), max(0, st * rise) + s * .2), (q.uniform(-40, 40), 0, q.uniform(0, 360))))
    for i in range(120): x = q.uniform(8.0, 12.1); y = 3 + q.choice((-1, 1)) * (.76 - abs(q.gauss(0, .22))); st = max(0, math.floor((x - 8.4) / tread) + 1); l = q.uniform(.04, .08); k.leaf(a, (x, y, st * rise + .006), q.uniform(0, 6.28), l, l * .65, q.uniform(0, .4), "StreetLeaf", fold=q.uniform(-.4, .5))
    for x, y in ((9.0, 2.24), (10.1, 3.77), (11.2, 2.23), (12.1, 3.75), (8.3, 3.77)): st = max(0, math.floor((x - 8.4) / tread) + 1); k.tuft(a, (x, y, st * rise), .16, 9, x)
    def paint(P, N, m, R, G):
        c = np.isin(m, ("StreetWall",)); side = np.abs(N[:, 1]) > .7; up = N[:, 2] > .7; run = np.clip(noise(P * np.array([1, 1, .12]), .16, 3, 9) * 1.6 + .10, 0, 1); G = np.where(c & side, np.clip(G * .6 + run * .7 * np.clip(1.15 - (P[:, 2] - .0) / 3.6, 0, 1) + np.clip(.35 - (P[:, 2] - np.clip((P[:, 0] - 8.4) / 3.8, 0, 1) * 2.4), 0, 1) * 1.6, 0, 1), G); G = np.where(c & up, np.clip(G * .8 + np.clip(np.abs(P[:, 1] - 3) - .45, 0, 1) * 1.7 + noise(P, .4, 3, 2) * .4, 0, 1), G)
        nose_ = np.zeros(len(P))
        for i in range(n): nose_ = np.maximum(nose_, np.clip(1 - np.hypot(P[:, 0] - 8.4 - i * tread, P[:, 2] - (i + 1) * rise) / .05, 0, 1))
        top_ = np.clip(1 - np.abs(P[:, 2] - Z0 - .9) / .05, 0, 1); return np.where(c, np.clip(nose_ * .9 + top_ * .7 + np.clip(noise(P, .7, 3, 12), 0, .5), 0, 1), R), G
    a.finish("mesh", paint, ao=.35, gain=1.3)

def far_ground():
    """The land round the city: level ground with heaps, only ever seen through fog."""
    n = 90; g = np.linspace(-1, 1, n); s = np.sign(g) * np.abs(g) ** 1.6; X, Y = np.meshgrid(s * 420 + 330, s * 420); P = np.column_stack([X.ravel(), Y.ravel()]); z = Z0 - .12 + np.clip(noise(P, 26, 3, 3), 0, 1) * 5 * step(112, 135, P[:, 0]) + np.clip(noise(P, 7, 2, 4), 0, 1) * 1.2 * step(100, 120, P[:, 0])
    V = np.column_stack([P, z]); F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]; F = [f for f in F if (V[list(f), 0] > 95).all()]
    a = Set("SM_StreetGround"); a.ob(obj("g", V, F, ("StreetDebris",)), offset=False)
    for x0, x1, y0, y1 in ((12.04, 100, -40, -7.2), (12.04, 100, 13.2, 46), (8.2, 12.1, -40, -23.8), (8.2, 12.1, 29.8, 46)):                                            # yards behind the houses, seen through the gaps
        o = cube((x0, y0, Z0 - .2), (x1, y1, Z0 + .07), "StreetMud", 1.6); V = k.verts(o); V[:, 2] += np.clip(noise(V, 3, 3, 8), 0, 1) * .25 * (V[:, 2] > Z0) * step(.0, 3, np.minimum(np.abs(V[:, 1] + 7.2), np.abs(V[:, 1] - 13.2))); k.setverts(o, V); a.ob(o, offset=False)
    a.finish("mesh", lambda P, N, m, R, G: (R, np.clip(noise(P, 12, 3, 2) + .4, 0, 1)), ao=0)

def build(asset):
    road(asset); paving(asset); greens(asset)
    for f, n in ((sinkhole, "SM_StreetSinkhole"), (plates, "SM_StreetPlates"), (puddles, "SM_StreetPuddles"), (stairs, "SM_StreetStairs"), (far_ground, "SM_StreetGround")): asset(f, n)

def place():
    for i in range(7): put(f"SM_StreetRoad{i}", (0, 0, 0))
    for i in range(6): put(f"SM_StreetPaveL{i}", (0, 0, 0)); put(f"SM_StreetPaveR{i}", (0, 0, 0)); put(f"SM_StreetWeeds{i}", (0, 0, 0), collision=False)
    for n in ("Apron", "Sinkhole", "Plates", "Stairs", "Ground"): put("SM_Street" + n, (0, 0, 0))
    put("SM_StreetPuddles", (0, 0, 0), shadow=False, collision=False); q = random.Random(8)
    for i in range(26):
        x, y = q.uniform(13, 80), q.choice((q.uniform(-3.8, -2.6), q.uniform(8.6, 9.8), q.uniform(-6.4, -5), q.uniform(11, 12.4), q.uniform(-2, 8)))
        if sink([[x, y]])[0] < 1.4 or (44 < x < 62): continue
        z = at(x, y) if KR < y < KL else float(pave_z([[x, y]])[0]); put("SM_StreetLeaves" + q.choice("AB"), (x, y, z + .004), q.uniform(0, 360), collision=False)
    for x, y, yaw in ((17.2, 4.9, 20), (33.5, 3.2, 140), (64.5, 5.4, 250), (22.5, 11.4, 80)): z = at(x, y) if KR < y < KL else float(pave_z([[x, y]])[0]); put("SM_StreetPapers", (x, y, z), yaw, collision=False)
