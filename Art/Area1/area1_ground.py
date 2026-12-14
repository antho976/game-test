"""The street and the alley: road, pavements, alley floor, weeds, leaves. Modelled where they lie, so nothing repeats."""
from area1_kit import *
import bpy, bmesh
from mathutils import geometry, kdtree
import ground as g0
from ground import voronoi, wiggle
X0, X1, KL, H = -12.0, 46.0, 4.5, 7.6          # from, to, the kerbs at +-KL, under the paving as far as H
CUTS = [X0, -1, 10, 21, 32, X1]
# Where water stands: x, y, half sizes, depth. Beside the way, one that has to be walked round at the crossing.
POOLS = [(2.6, 1.6, 1.9, 1.0, .05), (8.6, .6, 2.2, .9, .05), (14.6, -1.2, 2.4, 1.1, .055), (19.8, -3.0, 2.0, .8, .05), (21.4, 1.7, 2.6, 1.0, .06), (27.6, -2.1, 2.3, 1.2, .06), (30.6, 2.3, 1.6, 1.2, .05), (-5, -2, 2.5, 1.5, .05), (6.0, -4.1, 2.4, .35, .04), (17.5, 4.1, 3.0, .35, .04)]
def pool(P): P = np.asarray(P, float); return np.min([np.hypot((P[:, 0] - x) / rx, (P[:, 1] - y) / ry) * (1 + noise(P[:, :2], 1.3, 3, 9) * .75) for x, y, rx, ry, _ in POOLS], axis=0)
def road_z(P):
    P = np.asarray(P, float)[:, :2]; x, y = P[:, 0], P[:, 1]; z = .03 * (1 - (y / KL) ** 2) - .03 + noise(P, 7, 2, 21) * .035 + noise(P, 1.3, 3, 22) * .012
    for px, py, rx, ry, d in POOLS: z -= d * (1 - step(.25, 1.25, np.hypot((x - px) / rx, (y - py) / ry) * (1 + noise(P, 1.3, 3, 9) * .75)))
    return z
def pave_z(P): P = np.asarray(P, float)[:, :2]; return plan.KERB + noise(P, 5, 2, 12) * .035 + noise(P, 1.1, 2, 13) * .012
g0.pave_z, g0.sink = pave_z, lambda P: np.full(len(np.asarray(P)), 9.0)           # the paving maker of the Street set lays on these
AL = (10.38, 13.02, -24.95, -7.5)
def alley_z(P): P = np.asarray(P, float)[:, :2]; u = (P[:, 0] - 11.7) / 1.3; return -.045 * np.clip(1 - np.abs(u + .25) * 2.2, 0, 1) + noise(P, 1.6, 3, 31) * .022 + .01 + .12 * step(-8.6, -7.6, P[:, 1])

LINES = []
def cracks():
    if LINES: return LINES
    q = random.Random(21)
    def walk(x, y, ang, L, w, wander=.35, fork=.25):
        P, a = [(x, y)], ang
        while L > 0: a += q.gauss(0, wander) * .35 + (ang - a) * .12; s = q.uniform(.25, .55); x += s * math.cos(a); y += s * math.sin(a); L -= s; P.append((x, y))
        Q = np.concatenate([wiggle(p, r, .045, q)[:-1] for p, r in zip(P, P[1:])]); LINES.append((Q, w, .045))
        if q.random() < fork and len(P) > 4 and w > .008: i = q.randrange(1, len(P) - 1); walk(*P[i], a + q.choice((-1, 1)) * q.uniform(.6, 1.2), q.uniform(1.5, 5), w * .7, wander, fork * .6)
    for i in range(12): walk(q.uniform(X0, 34), q.choice((-3.6, -.2, .2, 3.4)) + q.gauss(0, .25), 0, q.uniform(8, 22), q.uniform(.010, .024))
    for i in range(22): s = q.choice((-1, 1)); walk(q.uniform(X0 + 1, X1 - 1), -s * 4.4, s * PI / 2, q.uniform(3, 8.6), q.uniform(.009, .026), .5)
    for cx, cy, r in ((5, -.5, 1.7), (12.5, .5, 2.2), (18, -1.6, 1.8), (24.5, 1.5, 2.2), (29, -.5, 1.8)):
        pts = [(cx + r * q.uniform(-1.3, 1.3), cy + r * q.uniform(-1.3, 1.3)) for _ in range(int(r * r * 13))]
        for a, b in voronoi(pts):
            if math.dist(a, (cx, cy)) < r * q.uniform(.7, 1.05) and .06 < math.dist(a, b) < .8: LINES.append((wiggle(a, b, .02, q), q.uniform(.006, .012), .025))
    return LINES
MARKS = [(x, -.06, x + 2.6, .06) for x in range(-10, 46, 5)] + [(18.2 + .0, -4.2 + i * .98, 21.6, -3.68 + i * .98) for i in range(9)]           # the crossing in front of the chemist's
def in_marks(P): return np.any([(P[:, 0] > a) & (P[:, 0] < c) & (P[:, 1] > b) & (P[:, 1] < d) for a, b, c, d in MARKS], axis=0)

def road(asset):
    done = {}
    for s in range(len(CUTS) - 1): asset(lambda s=s: (done.update(f=_road()) if not done else None, done["f"](s)), f"Road{s}")
def _road():
    q = np.random.RandomState(3); pts, edges, centre = [], [], []
    def line(P, closed=False):
        i = len(pts); pts.extend(map(tuple, P)); n = len(P); edges.extend((i + j, i + j + 1) for j in range(n - 1)); closed and edges.append((i + n - 1, i))
    out = [(X0, -H), (X1, -H), (X1, H), (X0, H)]; line(np.concatenate([np.linspace(a, b, int(math.dist(a, b) / .35))[:-1] for a, b in zip(out, out[1:] + out[:1])]), True)
    for a, b, c, d in MARKS: line([(a, b), (c, b), (c, d), (a, d)], True)
    for P, w, dep in cracks():
        keep = (P[:, 0] > X0 + .1) & (P[:, 0] < X1 - .1) & (np.abs(P[:, 1]) < KL - .08); run = []
        for p, ok in list(zip(P, keep)) + [(None, False)]:
            if ok: run.append(p); continue
            if len(run) > 2:
                Q = np.array(run); t = np.gradient(Q, axis=0); n = np.column_stack([-t[:, 1], t[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; e = np.clip(np.sin(PI * np.arange(len(Q)) / (len(Q) - 1)) ** .35 * (1 + noise(Q, .35, 2, 4) * .9), .15, 2) if len(Q) > 1 else 1
                line(Q); line(Q + n * (w * e)[:, None]); line(Q - n * (w * e)[:, None]); centre += [(p[0], p[1], w * f, dep * f) for p, f in zip(Q, e)]
            run = []
    g = .2; gx, gy = np.meshgrid(np.arange(X0 + .2, X1, g), np.arange(-H + .1, H, g)); pts.extend(map(tuple, np.column_stack([gx.ravel(), gy.ravel()]) + q.uniform(-.05, .05, (gx.size, 2))))
    r = geometry.delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5); V = np.array([tuple(v) for v in r[0]]); T = np.array([t for t in r[2] if len(t) == 3]); C = V[T].mean(1)
    inside = (np.abs(C[:, 1]) < H) & (C[:, 0] > X0) & (C[:, 0] < X1); T, C = T[inside], C[inside]
    a_, b_, c_ = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; cw = (b_[:, 0] - a_[:, 0]) * (c_[:, 1] - a_[:, 1]) - (b_[:, 1] - a_[:, 1]) * (c_[:, 0] - a_[:, 0]) < 0; T[cw] = T[cw][:, ::-1]
    z = road_z(V); kd = kdtree.KDTree(len(centre)); [kd.insert((c[0], c[1], 0), i) for i, c in enumerate(centre)]; kd.balance(); near, wid = np.full(len(V), 9.0), np.zeros(len(V))
    for i, v in enumerate(V):
        _, j, d = kd.find((v[0], v[1], 0)); c = centre[j]; wid[i], near[i] = c[2], d
        z[i] += -c[3] * (1 - d / c[2]) if d < c[2] else .006 * (1 - (d - c[2]) / .10) if d < c[2] + .10 else 0
    z = np.where(np.abs(V[:, 1]) > KL + .1, pave_z(V) - .085, z); nd, nw = near[T].mean(1), wid[T].mean(1); gut = KL - np.abs(C[:, 1])
    soil = (nd < nw * .72) | (gut < -.08) | (gut > 0) & (gut < .08 + .26 * np.clip(noise(C, 1.6, 3, 33), 0, 1)); idx = np.where(soil, 1, np.where(in_marks(C), 2, 0)); P3 = np.column_stack([V, z])
    def paint(P, N, names, R, G):
        n = np.array([(lambda h: h[2] - centre[h[1]][2] * .5)(kd.find((p[0], p[1], 0))) for p in P]); gt = KL - np.abs(P[:, 1])
        G = np.clip(np.clip(1 - n / .14, 0, 1) ** 1.5 * .8 + np.clip(.35 - gt, 0, 1) * 1.6 + np.clip(noise(P, 2.6, 4, 40) * 1.5 - .12, 0, .75), 0, 1); R = np.clip(np.clip(1 - np.abs(n - .03) / .05, 0, 1) * .85 + np.clip(noise(P, 3.5, 3, 41) * 1.3, 0, .6), 0, 1)
        G = np.maximum(G, .95 * step(1.9, .95, pool(P) + noise(P, .5, 3, 14) * .5)); return np.where(names == "StreetMark", .55 + noise(P, .9, 3, 44) * .8, R), G
    def make(s):
        m = (C[:, 0] >= CUTS[s]) & (C[:, 0] < CUTS[s + 1]); u, inv = np.unique(T[m], return_inverse=True); a = Set(f"SM_Area1Road{s}")
        a.ob(obj("r", P3[u], inv.reshape(-1, 3), ("StreetAsphalt", "StreetMud", "StreetMark"), idx[m]), offset=False, part=.5); a.finish("mesh", paint, ao=0, sharp=35, weld=1e-6)
    return make

def alley():
    a = Set("SM_Area1AlleyGround"); o = bisect(cube((AL[0], AL[2], -.3), (AL[1], AL[3], 0), "Area1ConcreteCobble"), .14, "xy"); V = verts(o); V[:, 2] += (V[:, 2] > -.01) * alley_z(V); setverts(o, V); a.ob(o, offset=False)
    for y in (-11.5, -18.8): a.box((.42, .42, .03), (11.35, y, float(alley_z([[11.35, y]])[0]) + .005), "StreetRust", bev=.004); [a.box((.36, .022, .012), (11.35, y - .15 + i * .05, float(alley_z([[11.35, y]])[0]) + .022), "StreetRail", bev=.003) for i in range(7)]
    a.finish("mesh", lambda P, N, m, R, G: (R, np.clip(.25 + np.clip(noise(P, 1.2, 4, 3) * 1.4, 0, .7) + np.clip(np.abs(P[:, 0] - 11.7) - .9, 0, 1) * 1.8, 0, 1)), ao=0)

def weeds(s):
    q = random.Random(60 + s); x0, x1 = CUTS[s], CUTS[s + 1]; a = Set(f"SM_Area1StreetWeeds{s}"); C = [(p[0], p[1]) for P, w, d in cracks() if w > .011 for p in P[::3]]; q.shuffle(C); n = 0
    for x, y in C:
        if n > 260: break
        if not x0 <= x < x1 or abs(y) > 4.4: continue
        d = float(noise([[x, y]], 2.4, 2, 70)[0])
        if d + q.uniform(-.18, .30) < .04: continue
        n += 1; h = .08 + .26 * max(0, d) + q.uniform(0, .10); z = float(road_z([[x, y]])[0]) - .03; k.tuft(a, (x, y, z), h, q.randint(6, 13), q.random(), spread=.045 + h * .08, w=.005 + h * .012)
        if q.random() < .08: k.weed(a, (x + .05, y, z), h * 1.5 + .10, q.random())
    for i in range(330):
        x, (y, c) = q.uniform(x0, x1), q.choice(((-4.42, .3), (4.42, .3), (-7.42, 0), (7.42, 0), (q.uniform(-7.2, -4.8), .8), (q.uniform(4.8, 7.2), .8))); d = float(noise([[x, y]], 3.0, 2, 71)[0])
        if d + q.uniform(-.2, .3) < .0 + c * .14 or (y < -6.8 and (19.4 < x < 21.9 or 10.3 < x < 13.1)): continue
        z = (float(road_z([[x, y]])[0]) if abs(y) < KL else float(pave_z([[x, y]])[0]) - .03) - .03; h = (.13 + .42 * max(0, d) + q.uniform(0, .15)) * (1 - .4 * c); k.tuft(a, (x, y + q.gauss(0, .03), z), h, q.randint(7, 15), q.random(), spread=.05 + h * .1, w=.005 + h * .012)
        if q.random() < .22: k.weed(a, (x, y, z), h * 2.0 + .15, q.random())
    a.finish("none", lambda P, N, m, R, G: (R, G * 0 + .15), ao=0, sharp=180, weld=1e-7)
def alley_weeds():
    q = random.Random(5); a = Set("SM_Area1AlleyWeeds")
    for i in range(190):
        x, y = q.choice((q.uniform(10.42, 10.62), q.uniform(12.78, 12.98), q.uniform(10.5, 12.9))), q.uniform(-24.8, -8.5)
        if -18.7 < y < -17.0 and x > 12: continue
        d = float(noise([[x, y]], 2.0, 2, 72)[0]) + q.uniform(-.15, .25) - (.22 if 10.7 < x < 12.7 else 0)
        if d < 0: continue
        z = float(alley_z([[x, y]])[0]) - .02; h = .10 + .5 * d; k.tuft(a, (x, y, z), h, q.randint(6, 13), q.random(), spread=.05 + h * .1, w=.005 + h * .012); q.random() < .25 and k.weed(a, (x, y, z), h * 1.8 + .1, q.random())
    a.finish("none", lambda P, N, m, R, G: (R, G * 0 + .15), ao=0, sharp=180, weld=1e-7)

def build(asset):
    road(asset); asset(alley, "AlleyGround"); asset(alley_weeds, "AlleyWeeds")
    for s in range(len(CUTS) - 1): asset(lambda s=s: weeds(s), f"StreetWeeds{s}")
    # the paving maker of the Street set, laid along this street
    src = open(os.path.join(HERE, "../Street/ground.py")).read(); src = src[src.index("def paving(asset):"):src.index("    def apron():")]
    src = src.replace("for s in range(6):\n        x0, x1 = 12 + 14 * s, 26 + 14 * s", "for s in range(5):\n        x0, x1 = CUTS[s], CUTS[s + 1]").replace('(("L", 10.16, 13.04, 10.08, 1), ("R", -7.04, -4.16, -4.08, -1))', '(("L", 4.66, 7.54, 4.58, 1), ("R", -7.54, -4.66, -4.58, -1))')
    src = src.replace('f"SM_StreetPave{name}{s}"); slabs(a, x0, x1, y0, y1, 14 / 29,', 'f"SM_Area1Pave{name}{s}"); slabs(a, x0, x1, y0, y1, (x1 - x0) / round((x1 - x0) / .48),').replace('asset(make, f"SM_StreetPave{name}{s}")', 'asset(make, f"Pave{name}{s}")').replace("P[:, 1] > 3, np.clip(P[:, 1] - 12.4, 0, 1), np.clip(-6.4 - P[:, 1], 0, 1)", "P[:, 1] > 0, np.clip(P[:, 1] - 6.9, 0, 1), np.clip(-6.9 - P[:, 1], 0, 1)")
    assert "CUTS[s]" in src and "Area1Pave" in src and "4.66" in src
    ns = dict(globals(), sink=g0.sink, pave_z=pave_z); exec(compile(src, "paving", "exec"), ns); ns["paving"](asset)

def place():
    for s in range(len(CUTS) - 1):
        for n in (f"Area1Road{s}", f"Area1PaveL{s}", f"Area1PaveR{s}"): put1(n, (0, 0, 0), wet=True)
        put1(f"Area1StreetWeeds{s}", (0, 0, 0), wet=True, collision=False)
    put1("Area1AlleyGround", (0, 0, 0), wet=True); put1("Area1AlleyWeeds", (0, 0, 0), wet=True, collision=False); q = random.Random(8)
    for i in range(22):
        x, y = q.uniform(-2, 33), q.choice((q.uniform(-4.4, -3.4), q.uniform(3.4, 4.4), q.uniform(-7.2, -5), q.uniform(5, 7.2), q.uniform(-3, 3))); z = float((road_z if abs(y) < KL else pave_z)([[x, y]])[0]); put("SM_StreetLeaves" + q.choice("AB"), (x, y, z + .004), q.uniform(0, 360), collision=False, wet=True)
