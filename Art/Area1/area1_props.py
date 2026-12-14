"""Loose things of the first area: the chemist's fittings, the back rooms, doors, and what stands in the yard.
Metres. Origin: middle of the foot; the front looks towards +X, long things run along Y. Doors: the middle of the leaf in all three directions, thickness along X."""
from area1_kit import *
import bpy, bmesh
from labels_area1 import REG
PAPER = "Area1LabelPaper"
MED = [f"box{i}" for i in range(14)]
mix = lambda a, b, t: a + (b - a) * t
def ruv(reg, u, v): x, y, w, h = REG[reg]; e = .004; return ((x + w * mix(e, 1 - e, u)) / 2048, 1 - (y + h * mix(e, 1 - e, 1 - v)) / 2048)

# ---------------------------------------------------------------- helpers
def flat(a, reg, w, h, M=Matrix(), n=(2, 2), bend=None, t=0.0, back="StreetPaper", u=(0, 1)):
    """A printed piece in XY, facing +z and reading along +x. bend(x, y) -> z. t: its back, that far below. u: only this part of the print."""
    fn = bend or (lambda x, y: 0)
    for s in (1, -1) if t else (1,):
        b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); G = [[b.verts.new((w * (i / n[0] - .5), h * (j / n[1] - .5), fn(w * (i / n[0] - .5), h * (j / n[1] - .5)) - (t if s < 0 else 0))) for i in range(n[0] + 1)] for j in range(n[1] + 1)]
        for j in range(n[1]):
            for i in range(n[0]):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)][::s]; f = b.faces.new([G[y][x] for x, y in q])
                for l, (x, y) in zip(f.loops, q): l[luv].uv = ruv(reg, mix(*u, x / n[0]), y / n[1]) if s > 0 else (w * x / n[0], h * y / n[1])
        a.add(b, PAPER if s > 0 else back, M, uv="kept", offset=False)
FRONT = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))           # turns a printed piece upright: facing +X, reading along +Y
def sign(a, reg, w, h, at, yaw=0, M=Matrix(), **k): flat(a, reg, w, h, M @ Matrix.Translation(at) @ Matrix.Rotation(rad(yaw), 4, "Z") @ FRONT, **k)
def carton(a, i, size, M, crush=0.0, q=random):
    """A medicine box. size: width (y), height (z), depth (x); its front looks to +X, its foot is at z = 0."""
    w, h, d = size; b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); c = [[[b.verts.new(Vector((d * (x - .5), w * (y - .5), h * z)) + Vector([q.uniform(-1, 1) * crush for _ in range(3)])) for z in (0, 1)] for y in (0, 1)] for x in (0, 1)]
    for reg, vs in ((f"box{i}", (c[1][0][0], c[1][1][0], c[1][1][1], c[1][0][1])), (f"box{i}", (c[0][1][0], c[0][0][0], c[0][0][1], c[0][1][1])), (f"side{i}", (c[1][0][1], c[1][1][1], c[0][1][1], c[0][0][1])), (f"side{i}", (c[0][0][0], c[0][1][0], c[1][1][0], c[1][0][0])), (f"side{i}", (c[0][0][0], c[1][0][0], c[1][0][1], c[0][0][1])), (f"side{i}", (c[1][1][0], c[0][1][0], c[0][1][1], c[1][1][1]))):
        f = b.faces.new(vs); end = reg[0] == "s" and abs((vs[1].co - vs[0].co).y) < w * .5
        for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[luv].uv = ruv(reg, u * (.45 if end else 1), v)
    a.add(b, PAPER, M, uv="kept", offset=False)
SIZES = [(.115, .066, .036), (.10, .058, .030), (.092, .053, .046), (.13, .075, .042), (.105, .061, .024), (.12, .069, .050)]
def size_of(i): return SIZES[i * 5 % 6]
def wrap(a, reg, r, z0, z1, M, seg=14):
    b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); R = [[b.verts.new((r * math.cos(2 * PI * i / seg), r * math.sin(2 * PI * i / seg), z)) for i in range(seg + 1)] for z in (z0, z1)]
    for i in range(seg):
        f = b.faces.new((R[0][i], R[0][i + 1], R[1][i + 1], R[1][i]))
        for l, (u, v) in zip(f.loops, ((i / seg, 0), ((i + 1) / seg, 0), ((i + 1) / seg, 1), (i / seg, 1))): l[luv].uv = ruv(reg, u, v)
    a.add(b, PAPER, M, uv="kept", offset=False)
BOTTLE = [(.032, .165, "Area1GlassAmber", "Area1PlasticWhite"), (.031, .20, "Area1PlasticWhite", "Area1PlasticBlue"), (.038, .215, "Area1GlassPale", "Area1MetalFoil"), (.021, .085, "Area1GlassAmber", "Area1PlasticDark")]
def bottle(a, i, M, seg=14):
    r, h, m, cap = BOTTLE[i]; n = r * .42
    for prof, s in (([(0, 0), (r * .92, 0), (r, r * .1), (r, h * .66), (r * .86, h * .75), (n, h * .84), (n, h * .88)], m), ([(n * 1.2, h * .86), (n * 1.25, h * .985), (n * 1.1, h), (0, h)], cap)):
        b = Set("x"); b.lathe(prof, s, seg=seg); b.bm.transform(M); me = bpy.data.meshes.new("t"); b.bm.to_mesh(me); b.bm.free(); c = bmesh.new(); c.from_mesh(me); bpy.data.meshes.remove(me); a.add(c, s, uv="kept")
    wrap(a, f"bottle{i}", r * 1.012, h * .12, h * .60, M, seg)
def panel(a, lo, hi, m, cell=.08, bev=.004, dents=(), wob=.0015, seed=0, M=None, seg=2, axes="xyz"):
    """A pressed metal or wooden box with worn edges, fine enough to be dented. dents: (x, y, z, radius, (dx, dy, dz)) the push at its middle."""
    lo, hi = Vector(lo), Vector(hi); b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Translation((lo + hi) / 2) @ Matrix.Diagonal((*(hi - lo), 1))); fw = b.faces.layers.float.new("wear")
    if bev:
        for f in bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bev, min(hi - lo) * .45), segments=seg, profile=.5, affect="EDGES")["faces"]: f[fw] = 1.0
    if cell:
        for ax, c in enumerate("xyz"):
            n = int((hi[ax] - lo[ax]) / cell) if c in axes else 0
            for i in range(1, n + 1): p, q = [0, 0, 0], [0, 0, 0]; p[ax], q[ax] = lo[ax] + (hi[ax] - lo[ax]) * i / (n + 1), 1; bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=q, dist=1e-6)
    if dents or wob:
        P = np.array([v.co for v in b.verts]); D = np.zeros_like(P); thin = min(range(3), key=lambda i: hi[i] - lo[i]); D[:, thin] += noise(P, .35, 2, seed) * wob
        for x, y, z, r, push in dents: g = np.exp(-(np.linalg.norm(P - (x, y, z), axis=1) / r) ** 2 * 1.6) * (1 + noise(P, r * .5, 2, seed) * .6); D += g[:, None] * np.array(push)
        for v, d in zip(b.verts, D): v.co += Vector(d)
    return a.add(b, m, M)
def since(a, n, fn):
    """Moves everything added after corner n: fn is a matrix, or a function of the points."""
    a.bm.verts.ensure_lookup_table(); vs = a.bm.verts[:][n:]
    if isinstance(fn, Matrix): bmesh.ops.transform(a.bm, matrix=fn, verts=vs); return
    P = fn(np.array([v.co for v in vs]))
    for v, p in zip(vs, P): v.co = Vector(p)
count = lambda a: len(a.bm.verts)
def soft(pts, n=7):
    """A hanging cable: a smooth line through the points."""
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for a_, b, c, d in zip(P, P[1:], P[2:], P[3:]): out += [.5 * (2 * b + (c - a_) * t + (2 * a_ - 5 * b + 4 * c - d) * t * t + (3 * b - a_ - 3 * c + d) * t ** 3) for t in [i / n for i in range(n)]]
    return out + [P[-2]]
def no_crumbs(o):
    """Takes away what a bite cut loose: only the largest piece stays."""
    b = bmesh.new(); b.from_mesh(o.data); left, best = set(b.verts), []
    while left:
        todo, got = [left.pop()], []
        while todo: v = todo.pop(); got.append(v); new = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in left]; left.difference_update(new); todo += new
        best = [got] + best if not best or len(got) > len(best[0]) else best + [got]
    bmesh.ops.delete(b, geom=[v for g in best[1:] for v in g], context="VERTS"); b.to_mesh(o.data); b.free(); return o
class Pile:
    """Where things come to rest: a height field that grows with everything that is dropped."""
    def __init__(s, x0, x1, y0, y1, z=0.0, cell=.015): s.o, s.c = (x0, y0), cell; s.H = np.full((int((x1 - x0) / cell) + 2, int((y1 - y0) / cell) + 2), z)
    def rest(s, x, y, yaw, l, w, t, tilt=24, roll=.05):
        """The frame of a box l x w x t lying near x, y: its foot in the middle. It slides to the lowest place within reach."""
        if roll:
            tries = [(x, y)] + [(x + roll * random.uniform(-1, 1), y + roll * random.uniform(-1.6, 1.6)) for _ in range(9)]; best = []
            for p in tries:
                x_, y_ = min(max(p[0], s.o[0] + .03), s.o[0] + s.c * s.H.shape[0] - .04), min(max(p[1], s.o[1] + .05), s.o[1] + s.c * s.H.shape[1] - .06); c, n = abs(math.cos(yaw)), abs(math.sin(yaw)); e, d = (l * c + w * n) * .42, (l * n + w * c) * .42
                i, j = [int((v - o) / s.c) for v, o in ((x_ - e, s.o[0]), (y_ - d, s.o[1]))]; H = s.H[max(0, i):max(1, i + int(2 * e / s.c) + 1), max(0, j):max(1, j + int(2 * d / s.c) + 1)]; best.append((H.max() if H.size else 9, H.std() if H.size else 9, x_, y_))
            _, _, x, y = min(best)
        c, n = math.cos(yaw), math.sin(yaw); U, V = np.meshgrid(np.linspace(-.5, .5, max(3, int(l / s.c))), np.linspace(-.5, .5, max(3, int(w / s.c)))); U, V = U.ravel(), V.ravel(); X, Y = x + c * U * l - n * V * w, y + n * U * l + c * V * w
        i, j = np.clip(((X - s.o[0]) / s.c).astype(int), 0, s.H.shape[0] - 1), np.clip(((Y - s.o[1]) / s.c).astype(int), 0, s.H.shape[1] - 1); h = s.H[i, j]; g = lambda m: h[m].max() if m.any() else h.max()
        a, b, e, d = g(U > .15), g(U < -.15), g(V > .15), g(V < -.15); lim = math.tan(rad(tilt)); p, r = np.clip((a - b) / (l * .65), -lim, lim), np.clip((e - d) / (w * .65), -lim, lim); z = np.percentile(h - U * l * p - V * w * r, 90); s.H[i, j] = np.maximum(h, z + U * l * p + V * w * r + t)
        return Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-math.atan(p), 4, "Y") @ Matrix.Rotation(math.atan(r), 4, "X")
LIE = [Matrix.Rotation(rad(-90), 4, "Y"), Matrix.Rotation(rad(90), 4, "Y"), Matrix.Rotation(rad(90), 4, "X")]
def drop_carton(a, pile, q, x, y, i=None, yaw=None, crush=.002, end=True):
    i = q.randrange(14) if i is None else i; w, h, d = size_of(i); yaw = q.uniform(0, 2 * PI) if yaw is None else yaw; k_ = q.random()
    if k_ < .72: M = pile.rest(x, y, yaw, h, w, d) @ Matrix.Translation((0, 0, d / 2)) @ Matrix.Rotation(rad(-90), 4, "Y") @ Matrix.Translation((0, 0, -h / 2))          # on its back
    elif k_ < .9 or not end: M = pile.rest(x, y, yaw, d, w, h)                                                                                                                  # standing
    else: M = pile.rest(x, y, yaw, d, h, w) @ Matrix.Translation((0, 0, w / 2)) @ Matrix.Rotation(rad(90), 4, "X") @ Matrix.Translation((0, 0, -h / 2))                  # on its end
    carton(a, i, (w, h, d), M, crush if q.random() < .6 else .006, q)
def drop_bottle(a, pile, q, x, y, i=None, stand=False):
    i = q.randrange(4) if i is None else i; r, h = BOTTLE[i][:2]; yaw = q.uniform(0, 6.28)
    if stand: bottle(a, i, pile.rest(x, y, yaw, r * 1.6, r * 1.6, h, 4)); return
    bottle(a, i, pile.rest(x, y, yaw, h, r * 2, r * 2, 14) @ Matrix.Translation((-h / 2, 0, r)) @ Matrix.Rotation(rad(90), 4, "Y"))
def sheet_paper(a, q, M, reg="leaflet", w=.15, h=.21, curl=.012):
    s = q.randrange(99); f = lambda x, y: float(noise([[x, y, s]], .12, 2, s)[0]) * curl + curl * .6 + max(0, abs(x) / w - .28) * curl * 2.5 * (1 if s % 2 else .2); flat(a, reg, w, h, M, (6, 8), f, .0018)
def blister(a, M, q, w=.085, h=.052):
    """Ten pills under foil, most of them pressed out."""
    flat(a, "foil", w, h, M @ xf((0, 0, .0006)), (1, 1)); a.add(_cube((w, h, .0008)), "Area1MetalFoil", M)
    for i in range(5):
        for j in range(2):
            if q.random() < .7: dome(a, M @ xf((w * (i / 5 - .4), h * (j * .5 - .25), .0008)), .0065, .0045, "Area1Pill" if q.random() < .4 else "Area1GlassPale")
def _cube(s, bev=0.0):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((*s, 1)))
    if bev: bmesh.ops.bevel(b, geom=b.edges[:], offset=bev, segments=1, affect="EDGES")
    return b
def dome(a, M, r, h, m, seg=8):
    b = bmesh.new(); R = [b.verts.new((r * math.cos(2 * PI * i / seg), r * math.sin(2 * PI * i / seg), 0)) for i in range(seg)]; T = [b.verts.new((r * .62 * math.cos(2 * PI * i / seg), r * .62 * math.sin(2 * PI * i / seg), h)) for i in range(seg)]
    [b.faces.new((R[i], R[(i + 1) % seg], T[(i + 1) % seg], T[i])) for i in range(seg)]; b.faces.new(T); a.add(b, m, M)
def shards(a, q, n, rx, ry, z=0.0, m="Glass", size=(.01, .07), pile=None):
    for _ in range(n):
        s = size[0] + (size[1] - size[0]) * q.random() ** 2.2; k_ = q.randint(3, 5); t0 = q.uniform(0, 6.28); pts = [(s * q.uniform(.4, 1) * math.cos(t0 + 2 * PI * i / k_), s * q.uniform(.4, 1) * math.sin(t0 + 2 * PI * i / k_)) for i in range(k_)]; r, t = math.sqrt(q.random()), q.uniform(0, 6.28); x, y = rx * r * math.cos(t), ry * r * math.sin(t)
        b = bmesh.new(); lo, hi = [b.verts.new((*p, -.0022)) for p in pts], [b.verts.new((*p, .0022)) for p in pts]; b.faces.new(lo[::-1]); b.faces.new(hi); [b.faces.new((lo[i], lo[(i + 1) % k_], hi[(i + 1) % k_], hi[i])) for i in range(k_)]
        M = pile.rest(x, y, t, s, s, .005, 10) if pile else xf((x, y, z)); a.add(b, m, M @ xf((0, 0, .003), (q.gauss(0, 4), q.gauss(0, 4), 0)))
def stock(a, q, y0, y1, z, x0, sx, depth, full=.5, lie=.12, top=.25, kinds=None):
    """Goods on a shelf as a shop puts them there: the same box two to four times side by side and behind each other; then people took most of it."""
    y = y0 + q.uniform(.0, .06)
    while y < y1 - .12:
        if q.random() > full: y += q.uniform(.08, .32); continue
        if q.random() < .24:                                                                           # bottles
            i = q.randrange(4); r, h = BOTTLE[i][:2]
            if h > top - .02: i = 3; r, h = BOTTLE[3][:2]
            for c in range(q.randint(1, 4)):
                if y + r * 2 > y1: break
                for d in range(q.randint(1, max(1, int(depth / (r * 2.3))))):
                    if q.random() < .75: bottle(a, i, xf((x0 + sx * (r + .012 + d * r * 2.12 + q.uniform(0, .008)), y + r + q.uniform(-.004, .004), z), (0, 0, q.uniform(0, 360))), 12)
                y += r * 2.2
        else:
            i = q.choice(kinds) if kinds else q.randrange(14); w, h, d = size_of(i)
            for c in range(q.randint(1, 4)):
                if y + w > y1: break
                deep, high = q.randint(1, max(1, int((depth - .02) / (d + .002)))), q.randint(1, max(1, min(3, int(top / h))))
                if q.random() < lie: M = xf((x0 + sx * (h / 2 + q.uniform(.02, .1)), y + w / 2, z + d / 2), (0, 0, q.uniform(-30, 30))) @ Matrix.Rotation(rad(-90), 4, "Y") @ Matrix.Translation((0, 0, -h / 2)); carton(a, i, (w, h, d), M, .001, q)
                else:
                    for e in range(deep):
                        for g in range(high if e > 0 or q.random() < .6 else 1): carton(a, i, (w, h, d), xf((x0 + sx * (d / 2 + .010 + e * (d + .002) + q.uniform(0, .006)), y + w / 2 + q.gauss(0, .002), z + g * (h + .0004)), (0, 0, (0 if sx < 0 else 180) + q.gauss(0, 2.5))), .0008, q)
                y += w + q.uniform(.001, .006)
        y += q.uniform(.004, .05)
def wheel(a, at, r, w, m="Rubber", yaw=0, rim="Area1MetalGalvanised", fork=0.0):
    M = xf(at, (0, 0, yaw)); rot = M @ Matrix.Rotation(rad(90), 4, "X"); s = a.lathe; n = count(a)
    a.lathe([(r * .62, -w / 2), (r * .95, -w / 2), (r, -w * .3), (r, w * .3), (r * .95, w / 2), (r * .62, w / 2)], m, seg=24); a.lathe([(0, -w * .35), (r * .62, -w * .35), (r * .64, 0), (r * .62, w * .35), (0, w * .35)], rim, seg=20); a.lathe([(0, w * .6), (r * .16, w * .6), (r * .18, -w * .6), (0, -w * .6)], "BlackSteel", seg=10); since(a, n, rot)
    if fork: [a.box((r * .5, .004, fork), M @ Vector((0, s_ * w * .75, fork / 2)), "Area1MetalGalvanised", bev=.001, rot=(0, 0, yaw)) for s_ in (-1, 1)]; a.box((r * .9, w * 1.7, .005), M @ Vector((0, 0, fork)), "Area1MetalGalvanised", bev=.001, rot=(0, 0, yaw))
def aged(height=.25, streak=.45, base=.12, worn=.25, seed=3):
    """Three years of damp air: dirt where hands and feet were, stains that ran, rust along the edges."""
    g = grime(height, streak, base, seed)
    def f(P, N, m, R, G):
        r, g_ = g(P, N, m, R, G); paper = np.char.startswith(m.astype(str), "Area1Label"); return np.where(paper, R * 0, np.clip(r + np.clip(noise(P, .22, 4, seed + 9) * 1.6 - .28, 0, 1) * worn * 2, 0, 1)), np.where(paper, np.clip(G * .7 + noise(P, .3, 3, seed + 4) * .5, 0, .8), np.clip(g_ + np.clip(noise(P * (1, 1, .35), .09, 3, seed + 7) * 1.2 - .10, 0, .4), 0, 1))
    return f
LIGHT = aged()

# ---------------------------------------------------------------- the shop
def gondola(name, seed, full, wild):
    """A double shelf for the middle of the shop: 3.6 long, .9 deep, 1.45 high. wild: 0 only looted, 1 bent and emptied, 2 pushed over inside, one board hanging."""
    a = Set(name); q = random.Random(seed); MS = "Area1MetalShelf"
    panel(a, (-.41, -1.77, 0), (.41, 1.77, .105), "Area1PlasticDark", .2, .004); dents = [(0, q.uniform(-1.5, 1.5), q.uniform(.4, 1.2), q.uniform(.1, .25), (q.choice((-1, 1)) * q.uniform(.006, .02), 0, 0)) for _ in range(5)]
    for i in range(3): panel(a, (-.012, -1.785 + i * 1.19 + .004, .11), (.012, -1.785 + (i + 1) * 1.19 - .004, 1.385), MS, .10, .003, dents, seed=i)
    for y in (-1.785, -.595, .595, 1.785):
        for s in (-1, 1):
            yy = y * (1.0 if abs(y) < 1 else .99); a.box((.030, .042, 1.40), (s * .026, yy, .72), MS, bev=.003); [a.box((.002, .006, .018), (s * .0415, yy + o, .20 + j * .055), "Dark", bev=0) for j in range(21) for o in (-.010, .010)]
    for s in (-1, 1):                                                                                  # the closed ends, with a strip of wood on top
        o = rr(.86, 1.40, .05, 5, 0, .70); a.sheet(o, [], .022, "Area1MetalWhite", at=(0, s * 1.80 - .011, 0) if s > 0 else (0, -1.80 - .011 + .022, 0), rot=(90, 0, 0), bev=.004)
        a.tube([(-.40, s * 1.80, 1.405), (.40, s * 1.80, 1.405)], .014, "Area1PlasticDark", seg=8); sign(a, f"strip{q.randrange(8)}", .70, .062, (0, s * 1.8135, 1.28), 90 * s, n=(4, 1)); q.random() < .7 and sign(a, f"strip{q.randrange(8)}", .70, .062, (0, s * 1.8135, 1.19), 90 * s, n=(4, 1))
    LV = [(.118, .405, .27), (.50, .345, .25), (.82, .345, .24), (1.12, .30, .22)]
    for i in range(3):
        y0, y1 = -1.785 + i * 1.19 + .025, -1.785 + (i + 1) * 1.19 - .025
        for s in (-1, 1):
            sign(a, f"strip{(i * 2 + (s > 0) + seed) % 8}", 1.0, .084, (s * .0165, (y0 + y1) / 2, 1.335), 0 if s > 0 else 180, n=(4, 1))
            for L, (z, d, top) in enumerate(LV):
                n = count(a); gone = wild == 1 and L in (1, 2, 3) and q.random() < .22 or wild == 2 and L and q.random() < .12
                if gone: [a.box((.10, .003, .05), (s * .09, y, z - .03), "Area1MetalGalvanised", bev=.001) for y in (y0, y1)]; continue
                bent = []; sag = (q.uniform(.35, .65), q.uniform(.02, .045)) if wild and L and q.random() < (.5 if wild == 1 else .25) else None
                panel(a, (s * .042, y0, z - .022), (s * (.042 + d), y1, z), MS, .11, .003, bent, seed=L + i * 4, axes="xy"); panel(a, (s * (.042 + d), y0, z - .030), (s * (.050 + d), y1, z + .012), "Area1PlasticWhite", .11, .002, bent, axes="y")
                for u in range(5):
                    if q.random() < .72: sign(a, "price", .052, .030, (s * (.0512 + d), y0 + .10 + u * .225 + q.uniform(-.04, .04), z - .009), 0 if s > 0 else 180, n=(1, 1), u=(lambda v: (v / 4 + .008, v / 4 + .242))(q.randrange(4))) if not bent else None
                if L: [a.sheet([(0, 0), (d * .9, 0), (d * .9, -.014), (.0, -.075)], [], .003, MS, at=(s * .042, y, z - .022), rot=(90, 0, 0 if s > 0 else 180), bev=0) for y in (y0 + .004, y1 - .002)]
                tilted = wild == 2 and L in (2,) and (i, s) in ((1, 1), (0, -1))
                if not tilted and not bent: stock(a, q, y0 + .01, y1 - .01, z + .0005, s * (.042 + d - .012), -s, d - .03, full * (1.15 if L == 0 else 1), .12, top)
                if sag and not tilted:                                                                # trodden on: the front edge went down, and the goods with it
                    c_, am = mix(y0, y1, sag[0]), sag[1]
                    def down(P, c_=c_, am=am, d=d): t = np.clip(np.abs(P[:, 0]) / d, 0, 1); u = np.where(P[:, 1] < c_, (P[:, 1] - y0) / (c_ - y0), (y1 - P[:, 1]) / (y1 - c_)); P[:, 2] -= am * t ** 1.5 * np.sin(np.clip(u, 0, 1) * PI / 2) ** 1.6; return P
                    since(a, n, down)
                if tilted:                                                                             # one end has jumped off its hook: what stood there slid down
                    P = Pile(min(0, s * .5), max(0, s * .5), y0, y1, z + .001); [drop_carton(a, P, q, s * q.uniform(.11, d - .03), y1 - .08 - abs(q.gauss(0, .17)), yaw=q.gauss(0, .5) + (0 if s > 0 else PI)) for _ in range(20)]; drop_bottle(a, P, q, s * .2, y1 - .5, 0)
                    since(a, n, Matrix.Translation((0, y0, z)) @ Matrix.Rotation(-.27, 4, "X") @ Matrix.Translation((0, -y0, -z)))
    if wild == 2:
        for s in (-1, 1):
            P = Pile(min(s * .04, s * .46), max(s * .04, s * .46), -1.75, 1.75, .12)
            for _ in range(34): y = q.gauss(.5 * s, .7); abs(y) < 1.65 and drop_carton(a, P, q, s * q.uniform(.12, .36), y)
    a.finish("mesh", LIGHT, ao=.16, rays=10)

def wall_shelf(name, seed, full, wild):
    """Shelves against the wall: 2.4 long, .4 deep, 2.0 high."""
    a = Set(name); q = random.Random(seed); MS = "Area1MetalShelf"; panel(a, (-.19, -1.19, 0), (.18, 1.19, .10), "Area1PlasticDark", .2, .004)
    for i in range(2): panel(a, (-.195, -1.195 + i * 1.195, .10), (-.175, -1.195 + (i + 1) * 1.195 - .005, 1.86), MS, .12, .003, [(-.18, q.uniform(-1, 1), q.uniform(.4, 1.6), .2, (-.012, 0, 0))], seed=i)
    for y in (-1.175, 0, 1.175): a.box((.030, .042, 1.86), (-.160, y, .95), MS, bev=.003); [a.box((.002, .006, .018), (-.1445, y + o, .22 + j * .055), "Dark", bev=0) for j in range(29) for o in (-.010, .010)]
    panel(a, (-.195, -1.20, 1.80), (.185, 1.20, 2.00), "Area1MetalGreen", .12, .006, [(.18, q.uniform(-.8, .8), 1.9, .22, (-.03, 0, 0))], seed=seed)                                  # the light box with the names of the departments
    for i in range(2): sign(a, f"strip{(seed + i * 3) % 8}", 1.08, .092, (.1875, -.6 + i * 1.2, 1.90), n=(6, 1))
    for i in range(2):
        y0, y1 = -1.15 + i * 1.175, -.025 + i * 1.175
        for L, z in enumerate((.112, .44, .74, 1.04, 1.32, 1.58)):
            if L and q.random() < wild * .3: [a.box((.10, .003, .05), (-.10, y, z - .03), "Area1MetalGalvanised", bev=.001) for y in (y0, y1)]; continue
            n = count(a); panel(a, (-.145, y0, z - .022), (.165, y1, z), MS, .11, .003, seed=L, axes="xy"); panel(a, (.165, y0, z - .030), (.173, y1, z + .012), "Area1PlasticWhite", .11, .002, axes="y")
            for u in range(5):
                if q.random() < .7: v = q.randrange(4); sign(a, "price", .052, .030, (.1742, y0 + .10 + u * .22, z - .009), n=(1, 1), u=(v / 4 + .008, v / 4 + .242))
            stock(a, q, y0 + .01, y1 - .01, z + .0005, .155, -1, .28, full, .2, .22 if L == 5 else .25)
            if L and q.random() < wild * .5:
                c_, am = mix(y0, y1, q.uniform(.3, .7)), q.uniform(.02, .05)
                def down(P): t = np.clip((P[:, 0] + .145) / .31, 0, 1); u = np.where(P[:, 1] < c_, (P[:, 1] - y0) / (c_ - y0), (y1 - P[:, 1]) / (y1 - c_)); P[:, 2] -= am * t ** 1.5 * np.sin(np.clip(u, 0, 1) * PI / 2) ** 1.6; return P
                since(a, n, down)
    a.finish("mesh", LIGHT, ao=.16, rays=10)

def counter(name, kind):
    """One length of the counter, 3.0 x .6 x 1.02; customers stand at +X. 0 with the till, 1 with the broken glass case, 2 the closed end."""
    a = Set(name); q = random.Random(kind + 4); LM, TOP = "Area1WoodLaminate", "Area1MetalWhite"; T = 1.02; HL = 1.5
    panel(a, (-.24, -HL, 0), (.235, HL, .09), "Area1PlasticDark", .2, .003)
    glassy = kind == 1; open_ = (-.75, .75) if glassy else None
    for i in range(3):                                                                                  # the front, three boards; a rail for bags
        y0, y1 = -HL + i * 1.0 + .003, -HL + (i + 1) * 1.0 - .003; z1 = .56 if glassy and i == 1 else T - .045
        panel(a, (.235, y0, .09), (.262, y1, z1), LM, .12, .003, [(.26, q.uniform(y0, y1), q.uniform(.2, .5), .12, (-.012, 0, 0))] if i != 1 else (), seed=i + kind)
    if kind != 1: panel(a, (.2625, -HL, .80), (.2665, HL, .865), "Area1MetalGreen", .2, .0015)
    for y in (-HL + .012, -.5, .5, HL - .012): panel(a, (-.25, y - .011, .09), (.235, y + .011, T - .045), LM, .12, .002, axes="xz")
    panel(a, (-.25, -HL, .09), (.23, HL, .112), LM, .2, .002)
    for i in range(3):                                                                                  # behind it: drawers, shelves, what was left
        y0, y1 = -HL + i * 1.0 + .03, -HL + (i + 1) * 1.0 - .03
        if i == (2 if kind else 0):
            for j in range(4):
                o = q.choice((0, 0, .06, .24)) if j else .02; z = .13 + j * .205; panel(a, (-.272 - o, y0, z), (-.250 - o, y1, z + .192), LM, .15, .003, seed=j); a.tube([(-.272 - o, (y0 + y1) / 2 - .07, z + .12), (-.300 - o, (y0 + y1) / 2 - .07, z + .12), (-.300 - o, (y0 + y1) / 2 + .07, z + .12), (-.272 - o, (y0 + y1) / 2 + .07, z + .12)], .0055, "Area1MetalGalvanised", seg=8, bend=.012)
                if o > .03: [a.span((-.25 - o, y, z + .01), (.0 - o, y + .012, z + .16), "StreetWood", bev=.001) for y in (y0 + .02, y1 - .032)]; a.span((-.25 - o, y0 + .02, z + .01), (.0 - o, y1 - .02, z + .02), "StreetWood", bev=0); [drop_carton(a, Pile(-.25 - o, -.04 - o, y0 + .04, y1 - .04, z + .02), q, -.15 - o, q.uniform(y0 + .15, y1 - .15)) for _ in range(4)]
        else:
            z = .52; panel(a, (-.23, y0 - .02, z - .02), (.22, y1 + .02, z), LM, .2, .002) if not (glassy and i == 1) else None
            for z_ in (.113, .5205): P = Pile(-.24, .2, y0, y1, z_); [drop_carton(a, P, q, q.uniform(-.2, .1), q.uniform(y0 + .1, y1 - .1)) for _ in range(q.randint(4, 12))] if not (glassy and i == 1 and z_ > .2) else None
    if glassy:                                                                                          # the case in the middle: frame, dead lamp, one pane gone
        for y in (-.5, .5): a.box((.022, .022, .42), (.25, y * .985, .765), "Area1MetalGalvanised", bev=.002)
        for z in (.572, .966): a.box((.022, .96, .018), (.25, 0, z), "Area1MetalGalvanised", bev=.002)
        panel(a, (-.23, -.49, .545), (.24, .49, .562), "Area1MetalWhite", .15, .002); P = Pile(-.2, .23, -.48, .48, .5625); [drop_carton(a, P, q, q.uniform(-.1, .2), q.uniform(-.42, .42)) for _ in range(15)]; [drop_bottle(a, P, q, q.uniform(-.1, .18), q.uniform(-.4, .4), 3, True) for _ in range(4)]
        pts = [(-.48, .58), (.48, .58), (.48, .955), (.452, .955), (.43, .90), (.375, .83), (.365, .72), (.30, .675), (.215, .655), (.17, .60), (.06, .592), (.01, .615), (-.05, .59), (-.17, .60), (-.215, .665), (-.29, .64), (-.335, .70), (-.41, .735), (-.43, .83), (-.465, .86), (-.48, .955)]
        o = prism(pts, .247, .253, "x", "Glass"); a.ob(o); shards(a, q, 26, .2, .4, pile=P, size=(.015, .09)); a.tube([(.20, -.44, .955), (.20, .44, .955)], .008, "HideDeadTube", seg=10)
    panel(a, (-.30, -HL, T - .045), (.30, HL, T - .003), TOP, .10, .010, [(.3, .4 if kind == 0 else -.9, T, .10, (0, 0, -.004))], seed=kind, seg=3); P = Pile(-.28, .28, -HL, HL, T - .0028)
    if kind == 0:                                                                                       # the till, its drawer pulled out and emptied
        Y = -.55; panel(a, (-.26, Y - .21, T), (.14, Y + .21, T + .11), "Area1PlasticDark", .1, .006); o = .20; panel(a, (-.285 - o, Y - .195, T + .015), (-.262 - o, Y + .195, T + .098), "Area1PlasticDark", .1, .004); a.span((-.27 - o, Y - .19, T + .016), (-.2, Y + .19, T + .022), "Area1MetalGalvanised", bev=0); [a.span((-.27 - o, Y - .19 + i * .0745, T + .02), (-.22, Y - .187 + i * .0745, T + .07), "Area1PlasticDark", bev=0) for i in range(6)]; [a.span((-.27 - o, Y - s * .19 - .002, T + .016), (-.2, Y - s * .19 + .002, T + .08), "Area1MetalGalvanised", bev=0) for s in (-1, 1)]
        panel(a, (-.10, Y - .05, T + .11), (.0, Y + .05, T + .125), "Area1PlasticDark", 0, .004); a.tube([(-.05, Y, T + .12), (-.05, Y, T + .20)], .016, "Area1PlasticDark", seg=12); n = count(a); panel(a, (-.012, -.17, -.12), (.016, .17, .12), "Area1PlasticDark", .1, .008, seg=3); a.box((.002, .31, .205), (-.0125, 0, .004), "BlackGlass", bev=0); since(a, n, xf((-.06, Y, T + .30), (0, 14, 4)))
        n = count(a); panel(a, (-.045, -.04, 0), (.045, .04, .028), "Area1PlasticDark", 0, .006); [a.box((.010, .012, .004), (-.025 + i * .016, -.018 + j * .018, .029), "Area1PlasticWhite", bev=.001) for i in range(4) for j in range(3)]; since(a, n, xf((.18, -.18, T), (0, 0, 24))); a.tube([(.14, -.20, T + .012), (.02, -.28, T + .006), (-.06, -.36, T + .008)], .003, "Rubber", seg=6)
        sheet_paper(a, q, xf((.12, .55, T + .001), (0, 0, 70)), "recipe", .105, .148); sheet_paper(a, q, xf((-.08, .74, T + .001), (0, 0, 115)), "yellow", .11, .155); [drop_carton(a, P, q, q.uniform(-.1, .2), q.uniform(.2, 1.3)) for _ in range(7)]; bottle(a, 1, xf((.05, 1.2, T), (0, 0, 40)), 20); flat(a, "sticker", .085, .070, FRONT @ xf((-1.18, .68, .2634)))
    if kind == 1: [drop_carton(a, P, q, q.uniform(-.1, .2), q.uniform(-1.3, 1.3)) for _ in range(9)]; shards(a, q, 30, .22, .8, pile=P); sheet_paper(a, q, xf((0, -1.1, T + .001), (0, 0, 190)), "leaflet", .12, .18); sign(a, "strip7", .86, .072, (.2638, 0, .40), n=(4, 1))
    if kind == 2:
        panel(a, (-.285, HL - .012, 0), (.285, HL + .004, T - .046), "Area1WoodLaminate", .12, .004, seed=3); sign(a, "update", .28, .40, (.2634, -.15, .56), n=(6, 8), bend=lambda x, y: .0006 + .03 * max(0, (-y - x) / .34 - .55) ** 2); a.lathe([(0, 0), (.042, 0), (.046, .012), (.040, .10), (.036, .10), (.036, .012), (0, .012)], "HideEnamel", (-.02, .9, T), seg=24); [a.tube([(-.02 + .02 * math.cos(i * 2.2), .9 + .02 * math.sin(i * 2.2), T + .015), (-.02 + .05 * math.cos(i * 2.2), .9 + .05 * math.sin(i * 2.2), T + .15 + .008 * i)], .0038, ("Area1PlasticBlue", "Area1PlasticRed", "Area1PlasticDark")[i % 3], seg=6) for i in range(5)]
        sheet_paper(a, q, xf((.04, .25, T + .001), (0, 0, 78)), "note", .10, .135); [drop_carton(a, P, q, q.uniform(-.1, .2), q.uniform(-1.3, .0)) for _ in range(6)]; [blister(a, xf((q.uniform(-.1, .15), q.uniform(-.4, .6), T), (0, 0, q.uniform(0, 360))), q) for _ in range(3)]
    a.finish("mesh", aged(.35, .5, .10, .2, kind), ao=.2, rays=10)

def drawers():
    """The old drawer wall of the chemist: 2.0 wide, .38 deep, 2.2 high."""
    a = Set("SM_Area1Drawers"); q = random.Random(12); WD = "Area1WoodDrawer"; H = 2.2; X0, X1 = -.19, .165; a.ob(bisect(cube((X0, -1, 0), (X0 + .012, 1, H), WD), .25, "yz")); n_, rows = 8, 10; zb, zt = .76, 2.08; cw, ch = (2.0 - .04) / n_, (zt - zb) / rows
    panel(a, (X0, -1, 0), (X1 - .02, 1, .08), "Area1PlasticDark", .2, .003); panel(a, (X0, -1.0, zt), (X1 + .035, 1.0, H), WD, .15, .012, seg=3); panel(a, (X0, -1.0, .715), (X1 + .03, 1.0, .755), WD, .15, .010, seg=3)
    for y in (-.99, .99): panel(a, (X0, y - .010, .08), (X1, y + .010, zt), WD, .2, .003, axes="xz")
    for i in range(1, n_): a.span((X0, -.98 + i * cw - .005, zb), (X1 - .004, -.98 + i * cw + .005, zt), WD, bev=.001)
    for j in range(1, rows): a.span((X0, -.98, zb + j * ch - .005), (X1 - .004, .98, zb + j * ch + .005), WD, bev=.001)
    k_ = 0
    for j in range(rows):
        for i in range(n_):
            y, z = -.98 + (i + .5) * cw, zb + (j + .5) * ch; u = q.random(); o = 0 if u < .70 else q.uniform(.015, .05) if u < .78 else q.uniform(.08, .24); k_ += 1
            if u > .95: continue                                                                        # taken out whole
            n = count(a); w, h = cw - .016, ch - .016; panel(a, (-.010, -w / 2, -h / 2), (.010, w / 2, h / 2), WD, 0, .0035, seg=2); a.lathe([(0, 0), (.006, 0), (.005, .010), (.012, .017), (.013, .023), (.008, .028), (0, .029)], "HideBrass", (.010, 0, -.026), (0, 90, 0), 14); sign(a, f"tag{(k_ * 7) % 32}", .062, .0225, (.0106, 0, .026), n=(1, 1)) if q.random() < .9 else None; [a.box((.0016, .070 if s else .003, .003 if s else .028), (.0108, 0 if s else (t - .5) * .067, .026 + (t - .5) * .0255 if s else .026), "HideBrass", bev=0) for s in (0, 1) for t in (0, 1)]
            if o > .01:
                d = .30; [a.span((-d, s * (w / 2 - .010) - .005, -h / 2 + .006), (-.008, s * (w / 2 - .010) + .005, h / 2 - .02), "StreetWood", bev=.001) for s in (-1, 1)]; a.span((-d, -w / 2 + .01, -h / 2 + .006), (-.008, w / 2 - .01, -h / 2 + .012), "StreetWood", bev=0); a.span((-d, -w / 2 + .01, -h / 2 + .006), (-d + .009, w / 2 - .01, h / 2 - .02), "StreetWood", bev=0)
                if o > .08 and q.random() < .6: P = Pile(-o + .0, -.02, -w / 2 + .02, w / 2 - .02, -h / 2 + .0125); [drop_carton(a, P, q, q.uniform(-o * .8, -.05), 0, yaw=q.gauss(0, .2)) for _ in range(2)]
            since(a, n, xf((X1 - .004 + o, y, z), (0, (2.5 + o * 22) if o > .08 else 0, q.gauss(0, 1.5) if o else 0)))
    for i in range(4):                                                                                  # cupboards below
        y0 = -.98 + i * .49; op = {1: 38, 3: 0}.get(i, 0); n = count(a); panel(a, (-.012, .003, .0), (.010, .484, .615), WD, .12, .004, seed=i); a.sheet(rr(.40, .53, .01, 2, .2435, .3075), [rr(.35, .48, .01, 2, .2435, .3075)], .006, WD, at=(.010, 0, 0), rot=(90, 0, 90), bev=.002); a.lathe([(0, 0), (.007, 0), (.006, .012), (.015, .02), (.016, .027), (0, .033)], "HideBrass", (.010, .44, .52), (0, 90, 0), 16); since(a, n, xf((X1 - .006, y0, .09), (0, 0, -op)))
        if op: P = Pile(X0 + .02, X1 - .03, y0 + .02, y0 + .46, .084); [drop_carton(a, P, q, q.uniform(-.1, .1), q.uniform(y0 + .08, y0 + .4)) for _ in range(6)]
    a.finish("mesh", aged(.3, .45, .12, .22, 6), ao=.14, rays=10)

def scales():
    a = Set("SM_Area1Scales"); panel(a, (-.20, -.17, .025), (.24, .17, .085), "Area1MetalWhite", .08, .018, seg=4); panel(a, (-.10, -.145, .0855), (.21, .145, .091), "Rubber", 0, .002); [a.box((.29, .004, .003), (.055, -.12 + i * .03, .0922), "Rubber", bev=0) for i in range(9)]; [a.lathe([(0, 0), (.022, 0), (.018, .028), (0, .028)], "Rubber", (x, y, 0), seg=14) for x in (-.15, .19) for y in (-.12, .12)]
    panel(a, (-.195, -.05, .08), (-.135, .05, 1.28), "Area1MetalWhite", .1, .012, [(-.14, 0, .7, .1, (-.008, 0, 0))], seg=3); n = count(a); a.lathe([(0, -.03), (.135, -.03), (.15, -.018), (.15, .02), (.142, .034), (.128, .034), (.126, .024)], "Area1MetalWhite", seg=40); a.lathe([(0, .0235), (.127, .0235)], "HideEnamelIn", seg=40); [a.box((.002 if i % 5 else .0035, .010 if i % 5 else .018, .0006), (.112 * math.sin(i * 2 * PI / 50), .112 * math.cos(i * 2 * PI / 50), .0242), "Area1PlasticDark", bev=0, rot=(0, 0, -i * 7.2)) for i in range(50)]; a.box((.003, .10, .0012), (.018, .035, .027), "Area1PlasticRed", bev=0, rot=(0, 0, -28)); a.lathe([(0, .03), (.008, .028), (.008, .0235)], "BlackSteel", seg=12); since(a, n, xf((-.165, 0, 1.40), (0, 0, 0)) @ FRONT @ xf((0, 0, .02)))
    a.finish("mesh", aged(.2, .5, .12, .3, 2), ao=.12)

def basket():
    """A wire-look shopping basket of red plastic, on its side of use: upright, one handle down."""
    a = Set("SM_Area1Basket"); q = random.Random(2); L, W, H = .42, .28, .21; m = "Area1PlasticRed"; R = lambda t, g=0: rr(W * t + g, L * t + g, .04, 4)
    def ring(t, z, r): P = R(t); a.tube([(x, y, z) for x, y in P], r, m, seg=6, closed=True)
    ring(1, H, .008); ring(.93, H * .55, .0035); ring(.86, .02, .005); [ring(mix(.86, 1, i / 8), .02 + (H - .02) * i / 8, .0026) for i in range(1, 8)]
    top, bot = R(1), R(.86); n = len(top)
    for i in range(0, n): a.tube([(*bot[i], .02), (*top[i], H)], .0030, m, seg=5) if i % 5 in (0, 2) else None
    for y in np.linspace(-L * .40, L * .40, 15): a.tube([(-W * .43, y, .02), (W * .43, y, .02)], .003, m, seg=5)
    for x in np.linspace(-W * .40, W * .40, 10): a.tube([(x, -L * .43, .02), (x, L * .43, .02)], .003, m, seg=5)
    for t in np.linspace(-.38, .38, 9): [a.tube([(s * W * .43, t * L * .9, .02), (s * W * .5, t * L, H)], .0028, m, seg=5) for s in (-1, 1)]
    for t in np.linspace(-.36, .36, 6): [a.tube([(t * W * .9, s * L * .43, .02), (t * W, s * L * .5, H)], .0028, m, seg=5) for s in (-1, 1)]
    for s, up in ((-1, 12), (1, 100)): n_ = count(a); a.tube([(0, -L / 2, 0), (0, -L / 2, .11), (0, -.06, .17), (0, .06, .17), (0, L / 2, .11), (0, L / 2, 0)], .0045, "Area1MetalGalvanised", seg=8, bend=.05); a.tube([(0, -.06, .17), (0, .06, .17)], .011, "Area1PlasticDark", seg=10); since(a, n_, xf((s * .02, 0, H), (0, s * up, 0)))
    P = Pile(-.11, .11, -.17, .17, .024); [drop_carton(a, P, q, q.uniform(-.07, .07), q.uniform(-.11, .11)) for _ in range(7)]; drop_bottle(a, P, q, 0, .02, 1); a.finish("mesh", aged(.1, .2, .15, .2), ao=.10)

def litter(name, seed, n, papers=3, glass=0, rx=.78, ry=.58):
    """What people dropped on the way out. Flat enough to walk over."""
    a = Set(name); q = random.Random(seed); P = Pile(-rx, rx, -ry, ry, .0)
    for _ in range(papers): x, y = q.gauss(0, rx * .45), q.gauss(0, ry * .45); reg, w, h = q.choice((("leaflet", .12, .17), ("leaflet", .12, .17), ("recipe", .105, .148), ("yellow", .11, .155))); sheet_paper(a, q, xf((x, y, .0015), (0, 0, q.uniform(0, 360))), reg, w, h, .007)
    def free(w=.07):                                                                                  # a bare place, so that nothing gets higher than one box
        for _ in range(60):
            t, r = q.uniform(0, 6.28), math.sqrt(q.random()) * .95; x, y = rx * r * math.cos(t), ry * r * math.sin(t); i, j, c = int((x + rx) / P.c), int((y + ry) / P.c), int(w / P.c)
            if P.H[max(0, i - c):i + c + 1, max(0, j - c):j + c + 1].max() < .004: return x, y
    for _ in range(2): p = free(.11); p and drop_bottle(a, P, q, *p)
    for _ in range(n): p = free(); p and drop_carton(a, P, q, *p, crush=.004, end=False)
    for _ in range(n // 4): blister(a, xf((q.gauss(0, rx * .45), q.gauss(0, ry * .45), .001), (q.gauss(0, 3), q.gauss(0, 3), q.uniform(0, 360))), q)
    for _ in range(n): dome(a, xf((max(-rx, min(rx, q.gauss(0, rx * .5))), max(-ry, min(ry, q.gauss(0, ry * .5))), .0005), (0, 0, 0)), .0048, .0034, "Area1Pill", 7)
    if glass: shards(a, q, glass, rx, ry, .001, size=(.008, .06))
    a.finish("mesh", aged(0, 0, .25, .2, seed), ao=.06, rays=8)
def glass_litter():
    a = Set("SM_Area1GlassLitter"); q = random.Random(5); shards(a, q, 240, .75, .5, .001, size=(.005, .085)); shards(a, q, 260, .40, .28, .001, size=(.004, .035)); a.finish("mesh", aged(0, 0, .1, .4), ao=0)

def ceiling_tile():
    """A soft board from the ceiling, broken in two, soaked."""
    a = Set("SM_Area1CeilingTile"); cut = [(-.02, -.32), (.03, -.2), (-.03, -.09), (.05, .0), (.0, .10), (.06, .2), (.02, .32)]
    for s, at, rot in ((-1, (-.03, 0, .012), (2, 3, -4)), (1, (.07, .03, .022), (-3, -5, 9))):
        pts = cut + ([(.6, .32), (.6, -.32)] if s > 0 else [(-.6, .32), (-.6, -.32)]); o = cube((-.2975, -.2975, 0), (.2975, .2975, .018), "Area1ConcreteCeiling", .035); boo(o, prism(pts, -.1, .1, "z", "Area1ConcreteCeiling", wob=.006, seed=3, fine=.012), "INTERSECT"); V = k.verts(o); V[:, 2] += noise(V, .22, 3, s + 4) * .012 - .02 * np.clip(np.abs(V[:, 0]) / .3, 0, 1) ** 2 * (s > 0); k.setverts(o, V); a.ob(o, xf(at, rot))
    q = random.Random(4); [a.ob(chunk((s_, s_ * .8, .014), i, "Area1ConcreteCeiling", "Area1ConcreteCeiling", cell=.02), xf((q.gauss(0, .18), q.gauss(0, .22), .008), (q.gauss(0, 6), q.gauss(0, 6), q.uniform(0, 360)))) for i in range(22) for s_ in (q.uniform(.015, .06),)]
    a.finish("mesh", aged(0, 0, .25, .3, 8), ao=.08)

def stool():
    a = Set("SM_Area1Stool"); a.lathe([(0, .60), (.16, .60), (.174, .606), (.182, .618), (.185, .634), (.181, .650), (.170, .661), (.15, .667), (.12, .668), (.07, .664), (0, .661)], "Area1ClothSeat", seg=36); a.lathe([(.186, .612), (.190, .622), (.186, .634)], "Chrome", seg=36); a.tube([(0, 0, .13), (0, 0, .36)], .030, "Area1PlasticDark", seg=18); a.tube([(0, 0, .34), (0, 0, .60)], .015, "Steel", seg=14)
    for i in range(5):
        A = 2 * PI * i / 5 + .3; c, s = math.cos(A), math.sin(A); a.tube([(0, 0, .15), (c * .10, s * .10, .135), (c * .27, s * .27, .085)], lambda t: .022 - .009 * t, "Area1PlasticDark", seg=10); wheel(a, (c * .27 + .008, s * .27, .030), .030, .020, "Area1PlasticDark", yaw=math.degrees(A) + i * 40, rim="Area1PlasticDark", fork=.05)
    a.lathe([(.20, -.008), (.208, 0), (.20, .008), (.192, 0), (.20, -.008)], "Chrome", (0, 0, .30), seg=36); [a.tube([(.03 * math.cos(t), .03 * math.sin(t), .30), (.2 * math.cos(t), .2 * math.sin(t), .30)], .006, "Chrome", seg=8) for t in (0, 2.09, 4.19)]
    a.finish("mesh", aged(.1, .2, .12, .2), ao=.12)

# ---------------------------------------------------------------- the back rooms
def slope(M, *d): return M @ Vector(d)
def locker_door(a, y0, y1, M, q, inside=False):
    """One door of the locker, hinge at y0. Vents at the top and the foot, a handle, dents."""
    w = y1 - y0; n = count(a); panel(a, (-.010, .003, .09), (.010, w - .003, 1.955), "Area1MetalLocker", .07, .004, [(0, q.uniform(.08, w - .08), q.uniform(.3, 1.6), q.uniform(.07, .16), (-q.uniform(.006, .018), 0, 0)) for _ in range(3)], seed=q.randrange(99), seg=3)
    for z0 in (.24, 1.62):
        for i in range(6): z = z0 + i * .030; a.add(_louvre(w * .56), "Area1MetalLocker", xf((.0095, w / 2, z))); a.box((.0012, w * .54, .007), (.0108, w / 2, z - .0035), "Dark", bev=0)
    y = w - .05; panel(a, (.010, y - .020, .98), (.014, y + .020, 1.12), "Area1MetalGalvanised", 0, .002); a.tube([(.012, y, 1.005), (.036, y, 1.01), (.036, y, 1.08), (.012, y, 1.09)], .0065, "Area1MetalGalvanised", seg=10, bend=.012); a.lathe([(0, 0), (.009, 0), (.008, .004), (0, .004)], "HideBrass", (.013, y, 1.105), (0, 90, 0), 14)
    flat(a, "tag%d" % q.randrange(32), .075, .027, FRONT @ xf((w / 2, 1.53, .0112)), (1, 1)); [a.box((.012, .02, .10), (-.004, .006, z), "Area1MetalGalvanised", bev=.002) for z in (.35, 1.0, 1.7)]; since(a, n, M)
def _louvre(w):
    b = bmesh.new(); L = [(0, -.002), (.0085, -.001), (.0065, .010), (0, .017)]; R = [[b.verts.new((x, y, z)) for x, z in L] for y in (-w / 2, -w / 2 + .008, w / 2 - .008, w / 2)]
    for v in R[0] + R[3]: v.co.x *= .1
    for i in range(3): [b.faces.new((R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1])) for j in range(3)]
    return b
def drape(a, slot, w, h, M, seed=0, folds=.03, t=.004, n=(40, 30), pinch=.25):
    """A cloth hanging from its upper edge: gathered there, long folds that open towards the foot, an uneven hem. w along y, h down."""
    q = random.Random(seed); ph = [(q.uniform(2.2, 3.4), q.uniform(0, 6.28), 1.0), (q.uniform(4.5, 6.5), q.uniform(0, 6.28), .45), (q.uniform(8, 10), q.uniform(0, 6.28), .2)]
    def at(u, v): d = 1 - v; wob = float(noise([[u * .5, v * .6, seed]], .4, 2, seed)[0]); z = sum(A * math.sin(2 * PI * f * (u + wob * .22 * d) * .5 + p) for f, p, A in ph) * folds * (.35 + .65 * d ** .6) * .6; return (w * (u - .5) * (1 - pinch * (1 - d) ** 1.5 - .08 * d), -h * d * (1 + .035 * math.sin(u * 5 + seed)), z + .02 * d * wob)
    for s in (1, -1):
        b = bmesh.new(); G = [[b.verts.new(Vector(at(i / n[0], j / n[1])) + Vector((0, 0, s * t / 2 * (0 if i in (0, n[0]) or j in (0, n[1]) else 1)))) for i in range(n[0] + 1)] for j in range(n[1] + 1)]
        for j in range(n[1]):
            for i in range(n[0]): b.faces.new([G[y][x] for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))][::s])
        a.add(b, slot, M @ FRONT)
def shoe(a, M, slot="HideLeather", side=1):
    """A worn low shoe, 28 cm, toe towards +x."""
    R = []; prof = [(-.135, .030, .060, .062), (-.12, .036, .070, .078), (-.08, .038, .074, .082), (-.03, .038, .060, .076), (.02, .042, .052, .066), (.07, .049, .048, .052), (.11, .047, .046, .042), (.135, .034, .040, .036), (.148, .015, .030, .030)]
    b = bmesh.new()
    for x, w, h, top in prof: R.append([b.verts.new((x, w * math.cos(t) + side * .010 * math.sin(PI * (x + .14) / .29), .022 + max(0, math.sin(t)) * top * (1 if x > -.0 else 1.0) - max(0, -math.sin(t)) * .006)) for t in np.linspace(0, 2 * PI, 17)[:-1]])
    for i in range(len(R) - 1): [b.faces.new((R[i][j], R[i + 1][j], R[i + 1][(j + 1) % 16], R[i][(j + 1) % 16])) for j in range(16) if not (i in (1, 2) and 2 <= j <= 5)]
    b.faces.new(R[0]); b.faces.new(R[-1][::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); bmesh.ops.solidify(b, geom=b.faces[:], thickness=.004); a.add(b, slot, M)
    out = [(x, w + .004) for x, w, *_ in prof]; a.sheet([(x, y + side * .010 * math.sin(PI * (x + .14) / .29)) for x, y in out[::-1]] + [(x, -y + side * .010 * math.sin(PI * (x + .14) / .29)) for x, y in out], [], .020, "Rubber", M @ Vector((0, 0, 0)), rot=[math.degrees(v) for v in M.to_euler()], bev=.003)
    [a.tube([M @ Vector((x, -.018, .020 + z)), M @ Vector((x + .004, 0, .024 + z)), M @ Vector((x, .018, .020 + z))], .0022, "HideCotton", seg=5) for x, z in ((-.002, .070), (.018, .064), (.038, .058))]

def locker(open_=False):
    """The steel cupboard he hides in: .8 wide, .55 deep, 2.0 high, two doors."""
    a = Set("SM_Area1Locker" + ("Open" if open_ else "")); q = random.Random(4); m = "Area1MetalLocker"; X0, X1, W = -.275, .252, .4
    for s in (-1, 1): panel(a, (X0, s * W - .010 * (s > 0) - 0, .06), (X1, s * W + .010 * (s < 0), 1.985), m, .09, .004, [(0, s * W, q.uniform(.4, 1.5), .2, (0, -s * .014, 0))], seed=s + 4)
    panel(a, (X0, -W, .06), (X0 + .008, W, 1.985), m, .12, .002, seed=3); panel(a, (X0, -W, 1.965), (X1 + .022, W, 2.0), m, .10, .006, [(0, .1, 2, .18, (0, 0, -.012))], seed=5, seg=3); panel(a, (X0, -W, .06), (X1, W, .085), m, .12, .003); panel(a, (X0 + .01, -.008, .085), (X1 - .01, .008, 1.965), m, .12, .002) if open_ else panel(a, (X1 - .03, -.010, .085), (X1, .010, 1.965), m, .2, .002)
    [a.box((.04, .04, .062), (x, y, .031), m, bev=.003) for x in (X0 + .03, X1 - .03) for y in (-W + .03, W - .03)]
    A, B = (-118, 96) if open_ else (0, 0); H = X1 + .011
    locker_door(a, 0, W, Matrix.Translation((H, -W + .002, 0)) @ Matrix.Rotation(rad(0), 4, "Z") if not open_ else Matrix.Translation((H, -W + .002, 0)) @ Matrix.Rotation(rad(-112), 4, "Z"), q)
    locker_door(a, 0, W, (Matrix.Translation((H, W - .002, 0)) @ Matrix.Rotation(rad(100 if open_ else 0), 4, "Z") @ Matrix.Diagonal((1, -1, 1, 1))), q)
    if open_:
        a.bm.faces.ensure_lookup_table(); a.tube([(0, -W + .01, 1.66), (0, -.01, 1.66)], .011, "Area1MetalGalvanised", seg=10); a.tube([(0, .01, 1.66), (0, W - .01, 1.66)], .011, "Area1MetalGalvanised", seg=10); panel(a, (X0 + .01, -W + .012, 1.72), (X1 - .03, W - .012, 1.732), m, .15, .002)
        drape(a, "HideTowel", .25, .78, xf((.028, -.20, 1.672), (0, 2, 0)), 3); drape(a, "HideTowel", .25, .40, xf((-.030, -.20, 1.672), (0, -3, 0)), 8); drape(a, "Area1ClothSeat", .30, .95, xf((-.04, .20, 1.64), (0, 0, 14)), 12, .05, pinch=.45); a.tube([(0, .20, 1.672), (.0, .20, 1.69), (.012, .20, 1.70), (.018, .20, 1.685)], .0025, "Steel", seg=6); a.tube([(-.04, .06, 1.60), (-.02, .20, 1.662), (-.04, .34, 1.60)], .006, "StreetWood", seg=8)
        shoe(a, xf((-.02, -.27, .086), (0, 0, 8)), side=1); shoe(a, xf((-.04, -.14, .086), (0, 0, -14)), side=-1); P = Pile(X0 + .03, X1 - .05, .02, W - .03, .0855); [drop_carton(a, P, q, q.uniform(-.1, .1), q.uniform(.1, .3)) for _ in range(5)]; a.ob(cube((-.15, .08, 1.733), (.10, .33, 1.86), "HideCard", .06)); bottle(a, 2, xf((.02, -.2, 1.732)), 18)
    a.bm.normal_update(); a.finish("mesh", aged(.35, .55, .12, .30, 9), ao=.25, rays=12)

def board(a, s, M, seed=0, slot="StreetWood", cup=.004, cell=.06):
    """A sawn board: length along x (and so the grain), width y, thickness z; foot at z = 0. Cupped, a little twisted, edges rubbed round."""
    L, w, t = s; b = bmesh.new(); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation((0, 0, t / 2)) @ Matrix.Diagonal((L, w, t, 1))); fw = b.faces.layers.float.new("wear")
    for f in bmesh.ops.bevel(b, geom=b.edges[:], offset=min(.0035, t * .2), segments=2, affect="EDGES")["faces"]: f[fw] = 1.0
    for ax, c in ((0, cell * 2), (1, cell * .5)):
        m = min(24, int(s[ax] / c))
        for i in range(1, m + 1): p, n = [0, 0, 0], [0, 0, 0]; p[ax] = s[ax] * (i / (m + 1) - .5); n[ax] = 1; bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=n, dist=1e-6)
    P = np.array([v.co for v in b.verts]); Q = P * (1, 4, 0) + (seed * 3.1, 0, seed); dz = noise(Q, .5, 2, seed) * .004 - cup * (np.abs(P[:, 1]) / (w / 2)) ** 2 + noise(Q * (.2, 1, 1), .02, 2, seed) * .0012; dy = noise(P * (1, 0, 0) + (seed * 5.3, 0, 0), .8, 2, seed) * .004
    for v, z, y in zip(b.verts, dz, dy): v.co += Vector((0, y, z))
    a.add(b, slot, M)
def bench():
    a = Set("SM_Area1Bench"); q = random.Random(3)
    for i in range(4): x = -.188 + i * .125; board(a, (2.4, .108, .032), xf((x, q.uniform(-.012, .012), .418), (0, 0, 90)), i)
    for y in (-.95, 0, .95):
        a.box((.46, .045, .025), (0, y, .4045), "Area1MetalLocker", bev=.004); [a.box((.04, .04, .40), (s * .20, y, .20), "Area1MetalLocker", bev=.005) for s in (-1, 1)]; a.box((.36, .025, .025), (0, y, .10), "Area1MetalLocker", bev=.004); [a.lathe([(0, 0), (.028, 0), (.026, .012), (0, .012)], "Rubber", (s * .20, y, 0), seg=14) for s in (-1, 1)]; [a.bolt((-.188 + i * .125 + s * .03, y, .4505), r=.005, mat="Area1MetalGalvanised") for i in range(4) for s in (-1, 1)]
    a.tube([(0, -.95, .10), (0, .95, .10)], .012, "Area1MetalLocker", seg=10); a.finish("mesh", aged(.15, .3, .12, .4), ao=.2)

def card_box(a, M, s, q, open_=False, tape=True):
    """A shipping carton: s = depth, width, height; soft corners, tape, printed front."""
    d, w, h = s; b = k.new_bmesh() if hasattr(k, "new_bmesh") else bmesh.new(); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation((0, 0, h / 2)) @ Matrix.Diagonal((d, w, h, 1))); bmesh.ops.bevel(b, geom=b.edges[:], offset=.006, segments=2, affect="EDGES")
    for ax, L in enumerate(s):
        for i in range(1, 5): p, n = [0, 0, h / 2 if ax == 2 else 0], [0, 0, 0]; p[ax] += L * (i / 5 - .5); n[ax] = 1; bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=n, dist=1e-6)
    P = np.array([v.co for v in b.verts]); sd = q.randrange(99); D = noise(P, .16, 3, sd) * .005 - np.clip(P[:, 2:3] / h - .5, 0, 1)[:, 0] ** 2 * .006 * q.random()
    for v, e, p in zip(b.verts, D, P): v.co += Vector((e * (1 if p[0] > 0 else -1), e * (1 if p[1] > 0 else -1), -abs(e) * (p[2] > h * .5)))
    a.add(b, "HideCard", M)
    if tape: a.add(_cube((d * 1.004, .05, .0012)), "HideTape", M @ xf((0, 0, h * 1.0 + .0002))); [a.add(_cube((.0012, .05, .07)), "HideTape", M @ xf((sx * (d / 2 + .0036), 0, h - .036))) for sx in (-1, 1)]
    if w > .25: sign(a, "carton", min(.30, w * .8), min(.148, h * .6), (d / 2 + .0055, 0, h * .46), M=M, n=(2, 2)); sign(a, "carton", min(.30, w * .8), min(.148, h * .6), (-d / 2 - .0055, 0, h * .46), 180, M=M, n=(2, 2))
def canister(a, M, slot="Area1PlasticBlue", s=1.0):
    """A ten litre can with a grip in the top."""
    n = count(a); panel(a, (-.11, -.14, 0), (.11, .14, .27), slot, .05, .03, [(.11, 0, .14, .09, (-.010, 0, 0))], .002, seg=4); panel(a, (-.032, -.10, .25), (.032, .02, .33), slot, .04, .018, seg=3); a.box((.10, .075, .030), (0, -.045, .293), "Dark", bev=.010); a.lathe([(0, .26), (.030, .26), (.030, .292), (.026, .298), (0, .298)], "Area1PlasticDark", (0, .09, .0), seg=20); [a.box((.228, .288, .008), (0, 0, z), slot, bev=.004) for z in (.05, .215)]; sign(a, "bottle1", .19, .10, (.1125, 0, .135), n=(2, 2)); since(a, n, M @ Matrix.Diagonal((s, s, s, 1)))

def store_rack():
    """A bolted metal rack with what the chemist kept at the back."""
    a = Set("SM_Area1StoreRack"); q = random.Random(17); m = "Area1MetalGalvanised"; LV = (.10, .58, 1.06, 1.52, 1.955)
    for x in (-.24, .24):
        for y in (-.99, .99):
            sx, sy = (1 if x < 0 else -1), (1 if y < 0 else -1); a.sheet([(0, 0), (.04 * sx, 0), (.04 * sx, .0025 * sy), (.0025 * sx, .0025 * sy), (.0025 * sx, .04 * sy), (0, .04 * sy)][:: sx * sy], [], 2.0, m, (x, y, 0), bev=0); [a.lathe([(0, 0), (.004, 0), (0, .0006)], "Dark", (x + .02 * sx, y - .0002 * sy, .06 + i * .05), (90 if y < 0 else -90, 0, 0), 8) for i in range(39)]
    for i, z in enumerate(LV):
        dent = [(0, q.uniform(-.6, .6), z, .35, (0, 0, -.025))]; panel(a, (-.236, -.985, z - .003), (.236, .985, z), m, .09, 0, dent, seed=i, axes="xy"); [panel(a, (x - .0015, -.985, z - .034), (x + .0015, .985, z), m, .09, 0, dent, seed=i, axes="y") for x in (-.236, .236)]; [a.bolt((s * .2395, t * .965, z - .018), (0, 90 * s, 0), .006, m) for s in (-1, 1) for t in (-1, 1)]
    for s in (-1, 1): a.sheet([(-.23, .12), (-.21, .12), (.23, .57), (.21, .57)], [], .003, m, (0, s * .9925, 0), (90, 0, 0), 0)
    R = lambda: q.gauss(0, 4)
    def row(z, items):
        y = -.95
        for kind, w, *r in items:
            if kind == "gap": y += w; continue
            M = xf((q.uniform(-.015, .015), y + w / 2, z + .0005), (0, 0, R()))
            if kind == "box": card_box(a, M, (r[0], w - .015, r[1]), q)
            if kind == "can": canister(a, xf((.06, y + w / 2, z), (0, 0, R())), r[0])
            if kind == "bot": [bottle(a, r[0], xf((x, y + .05 + j * .09, z), (0, 0, q.uniform(0, 360))), 14) for x in (-.06, .03, .12) for j in range(int(w / .09)) if q.random() < .8]
            y += w
    row(LV[0] + .0005, [("can", .32, "Area1PlasticBlue"), ("can", .33, "Area1PlasticWhite"), ("gap", .1), ("box", .48, .38, .34), ("box", .46, .40, .28)]); row(LV[1] + .0005, [("box", .42, .36, .30), ("gap", .05), ("bot", .5, 1), ("gap", .08), ("box", .55, .40, .36)]); row(LV[2] + .0005, [("bot", .42, 0), ("gap", .15), ("box", .38, .34, .24), ("gap", .5), ("bot", .3, 2)]); row(LV[3] + .0005, [("box", .50, .40, .32), ("box", .36, .36, .22), ("gap", .30), ("box", .44, .38, .30)])
    card_box(a, xf((-.01, .70, LV[0] + .281), (0, 0, 14)), (.28, .32, .17), q); P = Pile(-.2, .2, -.3, .5, LV[2] + .001); [drop_carton(a, P, q, q.uniform(-.12, .14), q.uniform(.12, .5)) for _ in range(12)]
    a.finish("mesh", aged(.2, .35, .12, .35, 4), ao=.22, rays=12)

def fridge():
    """The glass-door fridge for insulin. Its lamp still burns; the power here comes from somewhere."""
    a = Set("SM_Area1Fridge"); q = random.Random(9); m = "Area1MetalWhite"; X0, X1 = -.40, .33
    for s in (-1, 1): panel(a, (X0, s * .4 - .035 * (s > 0), .10), (X1, s * .4 + .035 * (s < 0), 1.72), m, .11, .006, [(0, s * .4, q.uniform(.5, 1.3), .18, (0, -s * .012, 0))], seed=s + 2)
    panel(a, (X0, -.4, .10), (X0 + .04, .4, 1.72), m, .15, .003); panel(a, (X0, -.4, 1.70), (X1 + .05, .4, 1.90), m, .12, .010, [(X1 + .05, -.2, 1.8, .15, (-.008, 0, 0))], seg=3); panel(a, (X0, -.4, .10), (X1, .4, .22), m, .15, .004); panel(a, (X0 + .03, -.39, 0), (X1 - .02, .39, .10), "Area1PlasticDark", .2, .004); [a.box((.004, .62, .007), (X1 - .019, 0, .025 + i * .015), "Dark", bev=0) for i in range(5)]
    panel(a, (X1 + .0505, -.36, 1.735), (X1 + .054, .36, 1.865), "Area1MetalGreen", 0, .001); sign(a, "strip7", .66, .055, (X1 + .0545, 0, 1.80), n=(4, 1)); a.box((.004, .07, .030), (X1 - .0, .30, .165), "BlackGlass", bev=.001); [a.lathe([(0, 0), (.003, 0), (0, .002)], "Area1LedGreen", (X1 + .002, .22, .165), (0, 90, 0), 8)]
    for z in (.28, .58, .88, 1.16, 1.42): [a.tube([(X0 + .06, y, z), (X1 - .05, y, z)], .0022, "Area1MetalGalvanised", seg=5) for y in np.linspace(-.35, .35, 25)]; [a.tube([(x, -.362, z - .004), (x, .362, z - .004)], .0035, "Area1MetalGalvanised", seg=6) for x in (X0 + .06, -.02, X1 - .05)]; a.box((.003, .70, .028), (X1 - .044, 0, z), "Area1PlasticWhite", bev=.001)
    [stock(a, q, -.34, .34, z + .003, X1 - .06, -1, .34, f, .2, .2, (9, 13, 7, 1)) for z, f in ((.28, .3), (.58, .55), (.88, .2), (1.16, .0), (1.42, .35))]; P = Pile(-.3, .2, -.33, .33, 1.163); [drop_carton(a, P, q, q.uniform(-.1, .15), q.uniform(-.25, .25), 13) for _ in range(4)]
    for s in (-1, 1): a.tube([(X1 - .035, s * .352, .26), (X1 - .035, s * .352, 1.66)], .008, "Area1FridgeGlow", seg=10)
    n = count(a); D0, D1 = 0, .045; w, h = .79, 1.49                                                                                          # the door stands a hand wide open
    a.sheet([(0, 0), (w, 0), (w, h), (0, h)], [[(.06, .08), (w - .06, .08), (w - .06, h - .07), (.06, h - .07)]], .045, "Area1PlasticDark", (0, 0, 0), (90, 0, 90), .004); a.add(_cube((.006, w - .10, h - .13)), "Glass", xf((.022, w / 2, h / 2 + .005))); a.tube([(.045, w - .03, .50), (.085, w - .03, .52), (.085, w - .03, .98), (.045, w - .03, 1.0)], .010, "Area1MetalGalvanised", seg=12, bend=.02); flat(a, "sticker", .10, .082, FRONT @ xf((.20, 1.25, .0262)), (1, 1)); sheet_paper(a, q, FRONT @ xf((.40, .95, .027), (0, 0, 3)), "note", .15, .20, .004); since(a, n, xf((X1 + .003, -.395, .215), (0, 0, -38)))
    a.finish("mesh", aged(.3, .5, .10, .22, 5), ao=.2, rays=12)

def gurney():
    """A folding trolley: 1.9 long in X, .6 wide, .9 high."""
    a = Set("SM_Area1Gurney"); m = "Area1MetalGalvanised"; q = random.Random(6)
    for s in (-1, 1):
        a.tube([(-.90, s * .27, .74), (.90, s * .27, .74)], .014, m, seg=12); a.tube([(-.86, s * .24, .20), (.86, s * .24, .20)], .012, m, seg=12); [a.tube([(x0, s * .255, .20), (-x0, s * .255, .74)], .011, m, seg=10) for x0 in (-.62, .62)]; a.lathe([(0, -.012), (.018, -.012), (.018, .012), (0, .012)], "BlackSteel", (0, s * .262, .47), (90, 0, 0), 14)
        a.tube([(-.35, s * .29, .77), (-.35, s * .31, .94), (.40, s * .31, .94), (.40, s * .29, .77)], .009, m, seg=10, bend=.05) if s > 0 else a.tube([(-.35, s * .29, .77), (-.35, s * .345, .62), (.40, s * .345, .62), (.40, s * .29, .77)], .009, m, seg=10, bend=.05)
    for x in (-.90, -.45, 0, .45, .90): a.tube([(x, -.27, .74), (x, .27, .74)], .011, m, seg=10)
    for x in (-.84, .84): a.tube([(x, -.24, .20), (x, .24, .20)], .012, m, seg=10); [wheel(a, (x + .03, s * .24, .075), .075, .030, yaw=q.uniform(-40, 40), fork=.115) for s in (-1, 1)]
    def pad(x0, x1, M, sd):
        n = count(a); o = rr(x1 - x0, .56, .05, 5, (x0 + x1) / 2, 0); b = cube((x0, -.28, 0), (x1, .28, .075), "Area1ClothSeat", .035); V = k.verts(b); c, hx = (x0 + x1) / 2, (x1 - x0) / 2; ex, ey = np.clip((np.abs(V[:, 0] - c) - hx + .04) / .04, 0, 1), np.clip((np.abs(V[:, 1]) - .24) / .04, 0, 1); r = np.sqrt(ex ** 2 + ey ** 2).clip(0, 1); mid = V[:, 2] - .0375; V[:, 2] = .0375 + mid * (1 - .55 * r ** 2) + (V[:, 2] > .05) * (noise(V, .18, 3, sd) * .007 - .012 * np.exp(-((V[:, 0] - c) / .3) ** 2 - (V[:, 1] / .16) ** 2)); V[:, 0] = c + (V[:, 0] - c) * (1 - .02 * ey); k.setverts(b, V); k.smooth(b) if hasattr(k, "smooth") else None; a.ob(b); a.tube([(x, y, .0375) for x, y in rr(x1 - x0 + .004, .564, .03, 4, c, 0)], .0042, "Area1PlasticDark", seg=6, closed=True); since(a, n, M)
    pad(-.93, .34, xf((0, 0, .765)), 1); pad(0, .60, xf((.35, 0, .765), (0, -24, 0)), 2); a.tube([(.36, 0, .75), (.75, 0, .90)], .008, m, seg=8)
    for x in (-.55, -.05): a.add(_strap(.285, .0015), "HideNylon", xf((x, 0, .842))); panel(a, (x - .028, .05, .846), (x + .028, .10, .856), "Area1PlasticRed", 0, .003)
    _bedsheet(a, xf((-.60, -.20, .845)))
    a.finish("mesh", aged(.15, .2, .18, .3, 8), ao=.2, rays=12)
def _strap(hw, t):
    b = bmesh.new(); pts = [(-hw - .004, -.09)] + [(y, 0 if abs(y) < hw - .02 else -.012) for y in np.linspace(-hw, hw, 15)] + [(hw + .004, -.09)]; L = [[b.verts.new((s * .024, y, z + u)) for s in (-1, 1)] for u in (0, t) for y, z in pts]; n = len(pts)
    for i in range(n - 1): b.faces.new((L[i][0], L[i + 1][0], L[i + 1][1], L[i][1])); b.faces.new((L[n + i][1], L[n + i + 1][1], L[n + i + 1][0], L[n + i][0])); [b.faces.new((L[i][s], L[n + i][s], L[n + i + 1][s], L[i + 1][s])[:: 1 if s else -1]) for s in (0, 1)]
    return b
def _bedsheet(a, M, l=.62, lie=.50, hang=.40, seed=3, slot="HideTowel", t=.004):
    """One sheet: pushed into long soft folds on the bed, then down over the edge (towards +y). x along the bed."""
    nx, ny = 64, 46; q = random.Random(seed); ph = [(q.uniform(2.5, 3.5), q.uniform(0, 6), 1), (q.uniform(5, 6.5), q.uniform(0, 6), .55), (q.uniform(10, 12), q.uniform(0, 6), .22)]; R = .03; tot = lie + hang
    U, V = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); P = np.column_stack([U.ravel(), V.ravel()]); wob = noise(P * (.8, 1.0), .45, 2, seed) * .5; wav = sum(A * np.sin(2 * PI * f * (P[:, 0] + wob * .5) + p) for f, p, A in ph) / 1.5; s_ = P[:, 1] * tot; on = s_ < lie; e = np.clip(np.minimum(P[:, 0], 1 - P[:, 0]) * 9, .12, 1) * np.where(on, np.clip(s_ / .07, .12, 1), 1)
    z = np.where(on, (wav * .5 + .5) ** 1.3 * .048 * e * (1 - .35 * np.clip((s_ - lie + .12) / .12, 0, 1)) + .004, 0); y = np.where(on, s_, lie + .012 + wav * .018 + .012 * (s_ - lie) / hang); z = np.where(on, z, -(s_ - lie) * (1 + .05 * np.sin(P[:, 0] * 6)) + .02); x = (P[:, 0] - .5) * l * (1 - .14 * np.where(on, .5 + .5 * np.sin(P[:, 1] * 5 + 1), .2)) + wob * .05
    G = np.column_stack([x, y, z]).reshape(ny + 1, nx + 1, 3)
    for it in range(2): G[1:-1, :, :] = G[1:-1, :, :] * .5 + (G[:-2, :, :] + G[2:, :, :]) * .25
    for sd in (1, -1):
        b = bmesh.new(); W = [[b.verts.new(Vector(G[j, i]) + (Vector((0, 0, sd * t / 2)) if j / ny * tot < lie else Vector((0, sd * t / 2, 0)))) for i in range(nx + 1)] for j in range(ny + 1)]
        for j in range(ny):
            for i in range(nx): b.faces.new([W[y_][x_] for x_, y_ in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))][::sd])
        a.add(b, slot, M)

def wheelchair():
    """A folding wheelchair, front towards +X."""
    a = Set("SM_Area1WheelChair"); m = "Chrome"; q = random.Random(1); R = .30
    for s in (-1, 1):
        y = s * .23; a.tube([(-.27, y, .93), (-.215, y, .92), (-.20, y, .50), (-.20, y, .16)], .0115, m, seg=12, bend=.04); a.tube([(-.36, y, .925), (-.25, y, .93)], .016, "Area1PlasticDark", seg=12); a.tube([(-.20, y, .50), (.24, y, .50), (.27, y, .40), (.30, y, .14)], .0115, m, seg=12, bend=.05); a.tube([(-.20, y, .22), (.20, y, .22), (.25, y, .42)], .0115, m, seg=12, bend=.04); a.tube([(-.20, y, .72), (.15, y, .72), (.18, y, .51)], .0105, m, seg=12, bend=.04); panel(a, (-.20, y - .022, .725), (.10, y + .022, .752), "Area1ClothSeat", .06, .010, seg=3); panel(a, (-.185, y - .003, .52), (.14, y + .003, .705), "Area1PlasticDark", .1, .002)
        Y = s * .295; M = xf((-.17, Y, R), (90, 0, 0)); a.add(_torus(R - .014, .014, 48, 10), "Rubber", M); a.add(_torus(R - .031, .0075, 48, 8), m, M); a.add(_torus(R - .050, .007, 48, 8), m, xf((-.17, Y + s * .045, R), (90, 0, 0))); a.tube([(-.17, Y - s * .05, R), (-.17, Y + s * .035, R)], .020, "BlackSteel", seg=16)
        for i in range(24): t = 2 * PI * i / 24; a.tube([(-.17 + .019 * math.cos(t + .9 * (-1) ** i), Y + s * .018 * (-1) ** (i // 2), R + .019 * math.sin(t + .9 * (-1) ** i)), (-.17 + (R - .034) * math.cos(t), Y, R + (R - .034) * math.sin(t))], .0011, "Steel", seg=4)
        for i in range(6): t = i * PI / 3 + .2; a.tube([(-.17 + (R - .032) * math.cos(t), Y, R + (R - .032) * math.sin(t)), (-.17 + (R - .05) * math.cos(t), Y + s * .045, R + (R - .05) * math.sin(t))], .003, "Steel", seg=5)
        wheel(a, (.235, y, .078), .078, .028, yaw=q.uniform(-30, 30), rim="Area1PlasticDark", fork=.12); a.tube([(.215, y, .20), (.215, y, .30)], .012, "BlackSteel", seg=10); n = count(a); panel(a, (-.01, -.075, -.006), (.14, .075, .006), "Area1PlasticDark", .05, .004); since(a, n, xf((.31, s * .135, .12), (0, 6, 0)) if s > 0 else xf((.315, s * .215, .16), (84 * 1, 6, 0)))
    for a0, b0 in ((-1, 1), (1, -1)): a.tube([(-.02 + .012 * a0, a0 * .225, .22), (-.02 + .012 * a0, b0 * .225, .49)], .011, m, seg=10)
    for (w, d, M, sag, sd) in ((.44, .40, xf((.0, 0, .512)), .035, 1), (.44, .40, xf((-.208, 0, .72), (0, 86, 0)), .030, 2)):
        o = cube((-d / 2, -w / 2, -.005), (d / 2, w / 2, .005), "Area1ClothSeat", .025); V = k.verts(o); V[:, 2] += -sag * (1 - (np.abs(V[:, 1]) / (w / 2)) ** 2) * 1.0 + noise(V, .12, 3, sd) * .004; k.setverts(o, V); a.ob(o, M)
    a.finish("mesh", aged(.15, .1, .12, .3, 7), ao=.2, rays=10)
def _torus(R, r, n, m):
    b = bmesh.new(); G = [[b.verts.new(((R + r * math.cos(v)) * math.cos(u), (R + r * math.cos(v)) * math.sin(u), r * math.sin(v))) for v in np.linspace(0, 2 * PI, m + 1)[:-1]] for u in np.linspace(0, 2 * PI, n + 1)[:-1]]
    [b.faces.new((G[i][j], G[(i + 1) % n][j], G[(i + 1) % n][(j + 1) % m], G[i][(j + 1) % m])) for i in range(n) for j in range(m)]; return b

def sink():
    """Wash basin with a cracked mirror, for a wall at -X: the wall plane is x = 0."""
    a = Set("SM_Area1Sink"); C = "Area1ConcreteEnamel"; n = 40
    def sec(t, x0, x1, hw, z): c = math.cos(t), math.sin(t); p = 3.2; f = (abs(c[0]) ** p + abs(c[1]) ** p) ** (-1 / p); return ((x0 + x1) / 2 + (x1 - x0) / 2 * c[0] * f, hw * c[1] * f, z)
    L = [(.02, .16, .10, .66), (.005, .30, .18, .69), (.0, .42, .25, .77), (.0, .455, .275, .835), (.0, .46, .28, .85), (.004, .455, .275, .857), (.115, .43, .245, .857), (.122, .42, .236, .848), (.13, .40, .22, .80), (.16, .35, .17, .735), (.22, .29, .06, .722), (.245, .265, .012, .720)]
    b = bmesh.new(); R = [[b.verts.new(sec(t, *l)) for t in np.linspace(0, 2 * PI, n + 1)[:-1]] for l in L]
    for i in range(len(R) - 1): [b.faces.new((R[i][j], R[i][(j + 1) % n], R[i + 1][(j + 1) % n], R[i + 1][j])) for j in range(n)]
    b.faces.new(R[0][::-1]); b.faces.new(R[-1]); a.add(b, C); a.lathe([(0, .002), (.016, .002), (.020, .0), (.020, -.004)], "Chrome", (.255, 0, .7225), seg=20)
    a.tube([(.06, 0, .855), (.06, 0, .965), (.11, 0, .985), (.185, 0, .955)], .0125, "Chrome", seg=14, bend=.03); a.lathe([(0, 0), (.027, 0), (.025, .012), (.015, .016), (0, .016)], "Chrome", (.06, 0, .855), seg=20)
    for s in (-1, 1): a.lathe([(0, 0), (.022, 0), (.020, .010), (.012, .016), (.012, .042), (0, .042)], "Chrome", (.06, s * .10, .855), seg=18); a.tube([(.06, s * .10 - .028, .902), (.06, s * .10 + .028, .902)], .008, "Chrome", seg=10); a.tube([(.032, s * .10, .902), (.088, s * .10, .902)], .008, "Chrome", seg=10)
    a.tube([(.255, 0, .70), (.255, 0, .56), (.255, 0, .47), (.17, 0, .47), (.17, 0, .58), (.0, 0, .58)], .0175, "Area1PlasticWhite", seg=14, bend=.04); a.lathe([(.0, 0), (.04, 0), (.036, .008), (.019, .010)], "Chrome", (.001, 0, .58), (0, 90, 0), 20); [a.tube([(.06, s * .10, .70), (.06, s * .13, .60), (.0, s * .13, .54)], .006, "Area1MetalGalvanised", seg=8, bend=.03) for s in (-1, 1)]
    W, H, Z = .55, .72, 1.14; panel(a, (.0, -W / 2 - .012, Z - .012), (.014, W / 2 + .012, Z + H + .012), "Area1MetalGalvanised", .3, .002); hit = (.10, .48); q = random.Random(8); ang = sorted([q.uniform(0, 2 * PI) for _ in range(9)]); corners = [(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)]
    def ray(t):
        dx, dy = math.cos(t), math.sin(t); T = min(v for v in ((W / 2 - hit[0]) / dx if dx > 0 else (-W / 2 - hit[0]) / dx, (H - hit[1]) / dy if dy > 0 else -hit[1] / dy)); return (hit[0] + dx * T, hit[1] + dy * T)
    for i, t in enumerate(ang):                                                                         # the mirror, broken in rays from one blow; each piece looks a little elsewhere
        t1 = ang[(i + 1) % 9] + (2 * PI if i == 8 else 0); p, r = ray(t), ray(t1 % (2 * PI)); cs = sorted([((math.atan2(c[1] - hit[1], c[0] - hit[0]) - t) % (2 * PI), c) for c in corners]); poly = [p] + [c for o, c in cs if o < t1 - t] + [r]; r0 = q.uniform(.03, .07); inner = [(hit[0] + r0 * math.cos(t1), hit[1] + r0 * math.sin(t1)), (hit[0] + r0 * math.cos(t), hit[1] + r0 * math.sin(t))]; pts = poly + inner
        if i == 5: continue
        g = (sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)); pts = [(x + (g[0] - x) * .008, y + (g[1] - y) * .008) for x, y in pts]; b = bmesh.new(); lo, hi = [b.verts.new((x, y, 0)) for x, y in pts], [b.verts.new((x, y, .004)) for x, y in pts]; b.faces.new(hi); [b.faces.new((lo[j], lo[(j + 1) % len(pts)], hi[(j + 1) % len(pts)], hi[j])) for j in range(len(pts))]
        a.add(b, "Area1GlassMirror", xf((.0155, 0, Z)) @ FRONT @ Matrix.Translation((*g, 0)) @ Matrix.Rotation(rad(q.gauss(0, 1.1)), 4, "X") @ Matrix.Rotation(rad(q.gauss(0, 1.1)), 4, "Y") @ Matrix.Translation((-g[0], -g[1], 0)))
    panel(a, (.0, -.26, 1.055), (.11, .26, 1.063), "Glass", 0, .001); [a.box((.10, .012, .012), (.05, s * .22, 1.049), "Chrome", bev=.002) for s in (-1, 1)]; bottle(a, 3, xf((.055, -.14, 1.063)), 16); a.lathe([(0, 0), (.030, 0), (.034, .09), (.031, .09), (.027, .006), (0, .006)], "Area1PlasticWhite", (.055, .12, 1.063), seg=20); [a.tube([(.055, .12, 1.07), (.055 + dx, .12 + dy, 1.21)], .0035, c, seg=6) for dx, dy, c in ((.02, .02, "Area1PlasticRed"), (-.015, .025, "Area1PlasticBlue"))]
    shards(a, q, 6, .10, .12, .735, "Area1GlassMirror", (.02, .06)); since(a, 0, xf((0, 0, 0))); a.finish("mesh", aged(0, .5, .12, .2, 11), ao=.2, rays=12)

def tube_lamp(name, dead):
    """A fluorescent fitting on two chains. Origin: the middle of the fitting's top at the ceiling, the lamp hangs below it: ceiling at z = .60, lamp at 0."""
    a = Set(name); m = "Area1MetalWhite"; n = count(a); panel(a, (-.045, -.625, .0), (.045, .625, .055), m, .12, .006, [(0, .2, .05, .12, (.004, 0, -.006))], seg=3)
    for s in (-1, 1):
        o = None
        b = bmesh.new(); prof = [(.044, .050), (.085, .040), (.125, .018), (.140, -.004), (.137, -.006), (.122, .015), (.083, .036), (.044, .045)]; rows = [[b.verts.new((s * x, y, z)) for x, z in prof] for y in np.linspace(-.62, .62, 13)]
        for i in range(12): [b.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][(j + 1) % 8], rows[i][(j + 1) % 8])) for j in range(8)]
        b.faces.new(rows[0]); b.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); a.add(b, m)
        for y in (-.60, .60):
            if dead and s > 0 and y > 0: pass
            panel(a, (s * .050 - .012, y - .010, -.050), (s * .050 + .012, y + .010, .004), "Area1PlasticWhite", 0, .003)
        if not (dead and s > 0): a.tube([(s * .050, -.588, -.028), (s * .050, .588, -.028)], .0135, "Area1TubeGlow" if not dead else "HideDeadTube", seg=14); [a.lathe([(0, 0), (.0142, 0), (.0142, .018), (0, .018)], "Area1MetalFoil", (s * .050, y, -.028), (90 if y > 0 else -90, 0, 0), 14) for y in (-.590, .590)]
    if dead: a.tube(soft([(0, .40, .0), (.02, .42, -.10), (-.01, .46, -.17)]), .004, "Area1PlasticWhite", seg=6)
    M = Matrix(); ch = .50; hang = [(-.45, .055), (.45, .055)]
    if dead: M = Matrix.Translation((0, -.45, .055)) @ Matrix.Rotation(rad(-33), 4, "X") @ Matrix.Rotation(rad(7), 4, "Y") @ Matrix.Translation((0, .45, -.055)); since(a, n, M)
    def chain(p, q_, m_="Area1MetalGalvanised"):
        p, q_ = Vector(p), Vector(q_); L = (q_ - p).length; c = max(2, int(L / .021)); d = (q_ - p) / c; Q = (q_ - p).to_track_quat("Z", "Y").to_matrix().to_4x4()
        for i in range(c): T = Matrix.Translation(p + d * (i + .5)) @ Q @ Matrix.Rotation(rad(90 * (i % 2)), 4, "Z"); a.tube([T @ Vector(v) for v in ((-.0055, 0, -.010), (.0055, 0, -.010), (.0055, 0, .010), (-.0055, 0, .010))], .0016, m_, seg=5, bend=.005, closed=True)
    for i, (y, z) in enumerate(hang):
        top = Vector((0, y, .597)); a.lathe([(0, 0), (.030, 0), (.026, -.010), (0, -.012)], m, (0, y, .60), seg=18)
        if dead and i: chain((0, y, .40), top); chain(M @ Vector((.0, y, z)), M @ Vector((.05, y + .10, z + .003)))
        else: chain(M @ Vector((0, y, z)), top); a.tube(soft([(0.012, y, .59), (.022, y + .02, .34), (.006, y + .05, .12), (0, y + .06, .055)], 5), .003, "Area1PlasticWhite", seg=6) if not dead else None
    a.finish("mesh", aged(0, 0, .18, .25, 3), ao=.12)

def exit_sign():
    """EXIT box over a door: for a wall at -X, plane x = 0. Runs to the left, through the door."""
    a = Set("SM_Area1ExitSign"); panel(a, (0, -.19, 0), (.060, .19, .20), "Area1PlasticWhite", 0, .006, seg=3); panel(a, (.0600, -.172, .018), (.0625, .172, .182), "Area1ExitGlow", 0, .001); F = "Area1ExitFigure"
    lay = [0]; pl = lambda pts: (lay.__setitem__(0, lay[0] + 1), a.ob(prism([(y, z) for y, z in pts], .0622, .0632 + lay[0] * .00012, "x", F))); lim = lambda p, r, w: None
    def limb(p, r, w0=.017, w1=.013): p, r = Vector(p), Vector(r); d = (r - p).normalized(); e = Vector((-d.y, d.x)); pl([tuple(p - e * w0 / 2), tuple(r - e * w1 / 2), tuple(r + d * .003), tuple(r + e * w1 / 2), tuple(p + e * w0 / 2), tuple(p - d * .004)])
    c = (-.030, .150); pl([(c[0] + .0125 * math.cos(t), c[1] + .0125 * math.sin(t)) for t in np.linspace(0, 2 * PI, 17)[:-1]]); limb((-.022, .128), (.006, .084), .026, .022); limb((-.022, .128), (-.056, .118), .012, .010); limb((-.056, .118), (-.066, .096), .010, .008); limb((-.016, .126), (.026, .120), .012, .010); limb((.026, .120), (.040, .140), .010, .008); limb((.002, .088), (-.034, .076), .017, .013); limb((-.034, .076), (-.040, .042), .013, .011); limb((.008, .086), (.026, .056), .017, .013); limb((.026, .056), (.062, .050), .013, .010)
    for y0, y1, z0, z1 in ((.103, .147, .155, .163), (.095, .103, .035, .163), (.147, .155, .035, .163)): pl([(y0, z0), (y1, z0), (y1, z1), (y0, z1)])
    pl([(-.075, .096), (-.105, .096), (-.105, .112), (-.150, .090), (-.105, .068), (-.105, .084), (-.075, .084)]); a.tube([(.03, .13, .198), (.03, .13, .26), (.0, .13, .28)], .008, "Area1PlasticWhite", seg=8, bend=.02); since(a, 0, Matrix.Diagonal((1, 1, 1, 1))); a.finish("mesh", aged(0, .3, .08, .1), ao=.06)

# ---------------------------------------------------------------- doors: the origin is the MIDDLE of the leaf, x is the thickness. Seen along +X the hinges are at the left (+Y), the handles at the right (-Y).
def leaf_done(a, H, *paint, **k_):
    """Doors are modelled standing on z = 0 and hung by their middle."""
    p = aged(*paint); a.bm.normal_update(); since(a, 0, Matrix.Translation((0, 0, -H / 2))); a.finish("mesh", lambda P, N, m, R, G: p(P + (0, 0, H / 2), N, m, R, G), **k_)
UP = (90, 0, 90)                                                                     # lays a sheet's outline into y, z with its thickness towards +x
def handle(a, y, z, x, side=1, way=-1, m="Area1MetalGalvanised", plate=(.042, .24)):
    """A lever on a plate, on the face at x; way: where the lever points along y."""
    w, h = plate; panel(a, *sorted_box((x, y - w / 2, z - h * .62), (x + side * .006, y + w / 2, z + h * .38)), m, 0, .002); a.tube([(x, y, z), (x + side * .045, y, z), (x + side * .048, y + way * .02, z), (x + side * .048, y + way * .125, z - .004)], .0085, m, seg=12, bend=.014); a.lathe([(0, 0), (.015, 0), (.013, .010), (0, .010)], m, (x + side * .006, y, z), (0, 90 * side, 0), 18); n = count(a); a.lathe([(0, 0), (.009, 0), (.008, .003), (0, .003)], "HideBrass", (x + side * .006, y, z - .085), (0, 90 * side, 0), 14); a.box((.0012, .003, .010), (x + side * .0095, y, z - .088), "Dark", bev=0)
def sorted_box(p, q): return tuple(min(u, v) for u, v in zip(p, q)), tuple(max(u, v) for u, v in zip(p, q))
def hinges(a, y, zs, x=.02, m="Area1MetalGalvanised"): [a.tube([(x, y, z - .055), (x, y, z + .055)], .009, m, seg=12) for z in zs]
def door_wood():
    """Old painted frame-and-panel door of the back corridor, 1.2 x 2.2."""
    a = Set("SM_Area1DoorWood"); m = "Area1WoodDoor"; W, H = .6, 2.2; holes = [rect(-.46, 1.16, -.06, 2.04), rect(.06, 1.16, .46, 2.04), rect(-.46, .24, -.06, 1.00), rect(.06, .24, .46, 1.00)]
    a.sheet(rect(-W, .008, W, H), holes, .044, m, (-.022, 0, 0), UP, .003); panel(a, (-.010, -.5, .2), (.010, .5, 2.08), m, .12, 0, [(0, -.28, .5, .16, (-.010, 0, 0))])
    for h in holes:
        y0, y1, z0, z1 = h[0][0], h[2][0], h[0][1], h[2][1]
        for s in (-1, 1): a.sheet(rect(y0 + .05, z0 + .05, y1 - .05, z1 - .05), [], .007, m, (s * .010 - (.007 if s < 0 else 0), 0, 0), UP, .005); [a.tube([(s * .0135, *p), (s * .0135, *q_)], .0075, m, seg=6) for p, q_ in (((y0, z0 + .004), (y1, z0 + .004)), ((y0, z1 - .004), (y1, z1 - .004)), ((y0 + .004, z0), (y0 + .004, z1)), ((y1 - .004, z0), (y1 - .004, z1)))]
    for s in (-1, 1): handle(a, -.53, 1.04, s * .022, s, 1, m="HideBrass"); panel(a, *sorted_box((s * .022, -.57, .03), (s * .0235, .57, .20)), "Area1MetalGalvanised", .08, .0005, [(s * .022, .2, .1, .12, (-s * .001, 0, 0))])
    hinges(a, .597, (.3, 1.1, 1.9)); sign(a, "staff", .34, .119, (.0186, .26, 1.66), n=(3, 1), t=.0012, back="Area1PlasticWhite"); leaf_done(a, 2.2, .55, .5, .12, .5, 21, ao=.08, rays=12)
def wire_pane(a, y0, y1, z0, z1, x=0.0):
    a.add(_cube((.007, y1 - y0, z1 - z0)), "StreetGlass", xf((x, (y0 + y1) / 2, (z0 + z1) / 2)))
    for s in (-1, 1): [a.add(_cube((.0007, .0009, z1 - z0)), "Steel", xf((x + s * .0037, y, (z0 + z1) / 2))) for y in np.arange(y0 + .0125, y1, .025)]; [a.add(_cube((.0007, y1 - y0, .0009)), "Steel", xf((x + s * .0037, (y0 + y1) / 2, z))) for z in np.arange(z0 + .0125, z1, .025)]
def door_metal():
    """The back door: one wide leaf, 1.5 x 2.3, steel, wired glass, a push bar on the inside (-X) and a lever outside."""
    a = Set("SM_Area1DoorMetal"); q = random.Random(3); m = "Area1MetalDoor"; H, W = 2.3, .7475; g0, g1, h0, h1 = -.30, .30, 1.36, 1.98
    for (lo, hi) in (((-.024, -W, .008), (.024, g0, H)), ((-.024, g1, .008), (.024, W, H)), ((-.024, g0, .008), (.024, g1, h0)), ((-.024, g0, h1), (.024, g1, H))): panel(a, lo, hi, m, .06, 0, [(.02, .22, .55, .22, (-.014, 0, 0)), (.02, -.35, .80, .12, (-.010, 0, 0)), (-.02, -.1, .85, .16, (.006, 0, 0))], wob=.0010, seed=1, axes="yz")
    for f in (-1, 1):
        x0 = .0225 if f > 0 else -.0265; a.sheet(rect(-W, .008, W, H), [rect(-W + .09, .36, W - .09, 1.24), rect(-W + .09, 1.27, W - .09, H - .10)], .004, m, (x0, 0, 0), UP, .0015); a.sheet(rect(g0 - .024, h0 - .024, g1 + .024, h1 + .024), [rect(g0 + .006, h0 + .006, g1 - .006, h1 - .006)], .010, m, (.022 if f > 0 else -.032, 0, 0), UP, .003); [a.lathe([(0, 0), (.005, 0), (.004, .0022), (0, .003)], "Area1MetalGalvanised", (f * .032, y, z), (0, 90 * f, 0), 10) for y in np.linspace(g0 - .009, g1 + .009, 5) for z in (h0 - .009, h1 + .009)]
        panel(a, *sorted_box((f * .0262, -W + .04, .03), (f * .0278, W - .04, .33)), "Area1MetalGalvanised", .05, .0006, [(0, -.1, .15, .2, (-f * .0007, 0, 0))], axes="yz")
    wire_pane(a, g0, g1, h0, h1); a.tube([(-.090, -.62, 1.05), (-.090, .60, 1.05)], .0145, "Area1MetalRed", seg=16); [panel(a, (-.106, y - .030, .985), (-.024, y + .030, 1.115), "BlackSteel", 0, .008, seg=3) for y in (-.62, .60)]; a.tube([(-.034, -.655, 1.12), (-.034, -.655, 2.28)], .007, "Area1MetalGalvanised", seg=8); [a.box((.016, .035, .03), (-.031, -.655, z), "Area1MetalGalvanised", bev=.002) for z in (1.4, 1.85, 2.2)]
    handle(a, -.66, 1.05, .0265, 1, 1); hinges(a, W - .002, (.28, 1.15, 2.02), .030); sign(a, "noentry", .26, .26, (.0285, .0, 1.02), n=(2, 2), t=.0012, back="Area1MetalGalvanised"); leaf_done(a, H, .5, .6, .12, .5, 23, ao=.12, rays=12)
def door_side():
    """The steel door from the alley, 1.2 x 2.2: ribbed, a vent, a hasp somebody broke."""
    a = Set("SM_Area1DoorSide"); m = "Area1MetalDoor"; panel(a, (-.022, -.6, .008), (.022, .6, 2.2), m, .06, .003, [(.02, .15, .45, .18, (-.016, 0, 0)), (.02, -.2, 1.2, .14, (-.010, 0, 0)), (.02, .42, 1.05, .08, (-.012, 0, 0))], wob=.0012, seed=4, axes="yz")
    for f in (-1, 1): a.sheet(rect(-.6, .008, .6, 2.2), [rect(-.51, .12, .51, 2.09)], .004, m, (.0215 if f > 0 else -.0255, 0, 0), UP, .0015)
    for i in range(9): z = .26 + i * .03; a.add(_louvre(.46), m, xf((.0215, 0, z))); a.box((.002, .45, .008), (.0215, 0, z - .004), "Dark", bev=0)
    a.sheet(rect(-.26, .225, .26, .545), [rect(-.235, .245, .235, .53)], .004, m, (.0215, 0, 0), UP, .001); handle(a, -.535, 1.04, .0255, 1, 1); handle(a, -.535, 1.04, -.0255, -1, 1); hinges(a, .598, (.28, 1.1, 1.92), .027); panel(a, (.0255, -.59, 1.26), (.031, -.47, 1.31), "Area1MetalGalvanised", 0, .002); a.tube([(.031, -.50, 1.285), (.052, -.50, 1.285), (.056, -.515, 1.268), (.04, -.53, 1.262)], .005, "StreetRust", seg=8, bend=.006)
    sign(a, "voltage", .26, .26, (.0262, -.05, 1.62), n=(4, 4), t=.0012, back="Area1MetalGalvanised", bend=lambda x, y: .0015 + .04 * max(0, (x + y) / .26 - .72) ** 2); leaf_done(a, 2.2, .6, .7, .14, .6, 25, ao=.07, rays=12)
def corrugated(a, y0, y1, z0, z1, m, dents=(), seed=0, depth=.009, wave=.076):
    """Corrugated sheet in the plane x = 0, the waves really there, pushed in at dents (y, z, radius, depth)."""
    ys, zs = np.linspace(y0, y1, int((y1 - y0) / wave * 6) + 1), np.linspace(z0, z1, int((z1 - z0) / .09) + 1)
    for off, fl in ((.0008, 1), (-.0008, -1)):
        b = bmesh.new(); G = [[b.verts.new((off + depth * math.sin(2 * PI * y / wave) - sum(d * math.exp(-((y - dy) / r) ** 2 - ((z - dz) / r) ** 2) for dy, dz, r, d in dents), y, z)) for y in ys] for z in zs]; [b.faces.new([G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]][::fl]) for j in range(len(zs) - 1) for i in range(len(ys) - 1)]; a.add(b, m)
def yard_gate():
    """The gate of the dock cage, 2.4 x 2.4: tube frame, sheet below, mesh above, a chain."""
    a = Set("SM_Area1YardGate"); q = random.Random(7); m = "Area1MetalDoor"; W, H = 1.2, 2.4; r = .024
    def bar(p, q_): p, q_ = Vector(p), Vector(q_); t = .048 if p.y == q_.y else .0455; a.span(tuple(min(u, v) - t / 2 for u, v in zip(p, q_)), tuple(max(u, v) + t / 2 for u, v in zip(p, q_)), m, bev=.004)
    for y in (-W + r, 0, W - r): bar((0, y, .06 + r), (0, y, H - r))
    for s in (-1, 1):
        y0, y1 = s * r * .9, s * (W - r); [bar((0, y0, z), (0, y1, z)) for z in (.06 + r, 1.25, H - r)]; lo, hi = sorted((y0, y1)); corrugated(a, lo, hi, .075, 1.24, m, [((lo + hi) / 2 + q.uniform(-.25, .25), q.uniform(.35, .85), .26, .035), (lo + .2, .2, .12, .02)], 5 + s)
        for i in range(int(1.06 / .05)):                                                              # welded mesh, pushed in where somebody climbed
            y = lo + .03 + i * .05; a.tube([(.0 - .03 * math.exp(-((y - (lo + hi) / 2) / .3) ** 2 - ((z - 1.75) / .3) ** 2), y, z) for z in np.linspace(1.26, H - .03, 9)], .0021, "Area1MetalGalvanised", seg=4, cap=False)
        for i in range(21): z = 1.30 + i * .0512; a.tube([(.004 - .03 * math.exp(-((y - (lo + hi) / 2) / .3) ** 2 - ((z - 1.75) / .3) ** 2), y, z) for y in np.linspace(lo, hi, 9)], .0021, "Area1MetalGalvanised", seg=4, cap=False)
        [a.tube([(0, W - .004, z - .06), (0, W - .004, z + .06)], .029, "StreetRust", seg=14) for z in (.35, 2.05)] if s > 0 else (a.tube([(.034, -W + .10, .02), (.034, -W + .10, .50), (.075, -W + .10, .50)], .010, "StreetRust", seg=10, bend=.015), [a.box((.030, .05, .03), (.030, -W + .10, z), "StreetRust", bev=.002) for z in (.12, .40)])
    sign(a, "deliveries", .80, .286, (.0280, -.60, 1.50), n=(6, 2), t=.0015, back="Area1MetalGalvanised"); sign(a, "noentry", .30, .30, (.0280, .62, 1.55), n=(2, 2), t=.0015, back="Area1MetalGalvanised")
    def link(T): a.tube([T @ Vector(v) for v in ((-.010, 0, -.020), (.010, 0, -.020), (.010, 0, .020), (-.010, 0, .020))], .0035, "Area1MetalGalvanised", seg=6, bend=.0095, closed=True)
    YC = -W + r + .006; path = [Vector((.041 * math.cos(t), YC + .039 * math.sin(t), 1.08 + .015 * math.sin(2 * t))) for t in np.linspace(.2, 2 * PI - .2, 13)] + [Vector((.047, YC + .004, 1.08 - .031 * i)) for i in range(1, 9)]
    for i, (p, n_) in enumerate(zip(path, path[1:])): link(Matrix.Translation((p + n_) / 2) @ (n_ - p).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(rad(90 * (i % 2)), 4, "Z"))
    handle(a, -W + .085, 1.30, .026, 1, 1, "StreetRust", (.040, .16)); panel(a, (.036, YC - .022, 1.00), (.058, YC + .028, 1.055), "HideBrass", 0, .005, seg=3); a.tube([(.047, YC - .012, 1.05), (.047, YC - .012, 1.085), (.047, YC + .018, 1.085), (.047, YC + .018, 1.05)], .0045, "Steel", seg=10, bend=.012)
    handle(a, -W + .085, 1.30, -.026, -1, 1, "StreetRust", (.040, .16)); leaf_done(a, H, .6, .5, .14, .6, 27, ao=.12, rays=10)
def roll_shutter():
    """The shutter before the metro passage, 2.4 x 2.6: curved slats, dented, a handle and a lock at the foot."""
    a = Set("SM_Area1RollShutter"); q = random.Random(5); m = "StreetShutter"; W, H = 1.2, 2.6; p_ = .0825; n = int((H - .09) / p_); dents = [(q.uniform(-.9, .9), q.uniform(.4, 1.9), q.uniform(.15, .4), q.uniform(.02, .05)) for _ in range(5)] + [(.2, .7, .45, .06)]; ys = np.linspace(-W, W, 27); prof = [(0, 0), (.010, .006), (.017, .020), (.019, .037), (.017, .054), (.010, .068), (.002, .074), (.0015, .0795)]
    b = bmesh.new(); back = bmesh.new()
    for i in range(n):
        j = [q.gauss(0, .0012), q.gauss(0, .0012)]
        for bb, off, flip in ((b, 0, 1), (back, -.0022, -1)):
            R = [[bb.verts.new((x + off - sum(d * math.exp(-((y - dy) / r) ** 2 - ((.09 + i * p_ + z - dz) / r) ** 2) for dy, dz, r, d in dents) * (1 + .25 * math.sin(i * 2.1 + y * 9)) + j[0] * y, y, .09 + i * p_ + z + j[1] * y)) for x, z in prof + [(0, p_)]] for y in ys]
            [bb.faces.new([R[u][v], R[u + 1][v], R[u + 1][v + 1], R[u][v + 1]][::flip]) for u in range(len(ys) - 1) for v in range(len(prof))]
    for bb in (b, back): a.add(bb, m)
    panel(a, (-.022, -W, .006), (.026, W, .096), "Area1MetalGalvanised", .12, .005, [(.02, .25, .05, .2, (-.02, 0, 0))], seg=2); a.box((.030, W * 2, .014), (.002, 0, .007), "Rubber", bev=.003); [a.tube([(.024, y - .09, .050), (.070, y - .09, .050), (.070, y + .09, .050), (.024, y + .09, .050)], .009, "Area1MetalGalvanised", seg=12, bend=.022) for y in (0,)]; a.lathe([(0, 0), (.028, 0), (.026, .010), (.014, .014), (0, .014)], "HideBrass", (.026, .20, .052), (0, 90, 0), 20); a.box((.0016, .004, .016), (.0405, .20, .052), "Dark", bev=0)
    for s in (-1, 1): [a.box((.030, .012, .040), (.006, s * (W - .008), .13 + i * p_ * 2), "Area1MetalGalvanised", bev=.002) for i in range(n // 2)]
    leaf_done(a, H, .5, .6, .14, .55, 29, ao=.12, rays=10)

# ---------------------------------------------------------------- the yard
def dumpster():
    """A steel container on four wheels: 1.05 deep, 2.0 long, 1.35 high."""
    a = Set("SM_Area1Dumpster"); q = random.Random(4); m = "Area1MetalDumpster"; Z0, Z1 = .22, 1.16; n = count(a)
    for lo, hi in (((.452, -.93, Z0), (.46, .93, Z1)), ((-.46, -.93, Z0), (-.452, .93, Z1)), ((-.46, -.93, Z0), (.46, -.922, Z1)), ((-.46, .922, Z0), (.46, .93, Z1)), ((-.46, -.93, Z0), (.46, .93, Z0 + .008))):
        c = [(u + v) / 2 for u, v in zip(lo, hi)]; out = (1 if c[0] > .2 else -1 if c[0] < -.2 else 0, 1 if c[1] > .5 else -1 if c[1] < -.5 else 0, 0); panel(a, lo, hi, m, .07, 0, [(c[0] + (0 if out[0] else q.uniform(-.3, .3)), c[1] + (0 if out[1] else q.uniform(-.7, .7)), q.uniform(.4, 1.0), q.uniform(.12, .3), tuple(-o * q.uniform(.012, .035) for o in out)) for _ in range(4)], seed=q.randrange(99), axes="xyz")
    for s in (-1, 1): [panel(a, *sorted_box((s * .458, y - .035, Z0 + .02), (s * .482, y + .035, Z1 - .04)), m, .12, .008, axes="z") for y in (-.60, -.2, .2, .60)]; [panel(a, *sorted_box((x - .035, s * .928, Z0 + .02), (x + .035, s * .950, Z1 - .04)), m, .12, .008, axes="z") for x in (-.25, .25)]
    def taper(P): t = np.clip((Z1 - P[:, 2]) / (Z1 - Z0), 0, 1); P[:, 0] *= 1 - .16 * t; P[:, 1] *= 1 - .035 * t; return P
    since(a, n, taper); [a.tube([(x, y, Z1) for x, y in rr(.97, 1.91, .05, 5)], .024, m, seg=10, closed=True)]
    for s in (-1, 1): a.tube([(0, s * .95, 1.02), (0, s * 1.0, 1.02)], .034, "Area1MetalGalvanised", seg=18); panel(a, *sorted_box((-.09, s * .942, .93), (.09, s * .955, 1.11)), m, 0, .004); a.tube([(.40, s * .95, 1.00), (.40, s * .99, 1.00), (.10, s * .99, 1.00), (.10, s * .95, 1.00)], .009, "Area1MetalGalvanised", seg=8, bend=.02) if s > 0 else None
    for x in (-.33, .33): [wheel(a, (x, y, .10), .10, .045, yaw=q.uniform(-60, 60), fork=.125) for y in (-.74, .74)]
    for k_, (y0, y1, op) in enumerate(((-.955, -.006, 0), (.006, .955, 17))):                              # two lids; rubbish keeps one open
        n = count(a); L = 1.02; N = 14; b = bmesh.new(); prof = [(L * i / N, .13 * math.sin(PI * min(1, (i / N) * .62 + .18)) - .075) for i in range(N + 1)]; prof = [(-.0, -.04)] + prof + [(L + .012, prof[-1][1] - .05)]; ys = [y0, y0 + .006] + list(np.linspace(y0 + .05, y1 - .05, 9)) + [y1 - .006, y1]
        for off, fl in ((0, 1), (-.006, -1)):
            R = [[b.verts.new((x, y, z + off - (.05 if y in (y0, y1) else .0) + .010 * (1 if 0.12 < ((y - y0) / (y1 - y0) * 3) % 1 < .88 and .08 < x < L - .06 else 0) + float(noise([[x, y, k_]], .4, 2, 3)[0]) * .012)) for x, z in prof] for y in ys]; [b.faces.new([R[u][v], R[u][v + 1], R[u + 1][v + 1], R[u + 1][v]][::-fl]) for u in range(len(ys) - 1) for v in range(len(prof) - 1)]
        a.add(b, "Area1PlasticDark"); a.tube([(.80, (y0 + y1) / 2 - .16, .035), (.86, (y0 + y1) / 2 - .16, .055), (.86, (y0 + y1) / 2 + .16, .055), (.80, (y0 + y1) / 2 + .16, .035)], .010, "Area1PlasticDark", seg=8, bend=.02); since(a, n, Matrix.Translation((-.50, 0, Z1 + .075)) @ Matrix.Rotation(rad(-op), 4, "Y"))
    a.tube([(-.505, -.94, Z1 + .045), (-.505, .94, Z1 + .045)], .012, "Area1MetalGalvanised", seg=10); P = Pile(-.4, .44, .1, .88, 1.10)
    for (x, y, r, sd) in ((.16, .33, .26, 1), (.17, .66, .21, 2), (-.16, .5, .25, 3)): a.add(_bag(r, sd), "Area1PlasticBag", xf((x, y, .90), (sd * 5 - 9, 6, sd * 70)))
    card_box(a, xf((.30, .20, 1.13), (0, 8, 24)), (.24, .30, .12), q, tape=False); sign(a, "yellow", .12, .17, (.4585, -.40, .86), n=(2, 2)) ; sign(a, "plate", .30, .022, (.483, 0, 1.135), n=(1, 1)); a.finish("mesh", aged(.6, .7, .16, .6, 31), ao=.25, rays=12)
def _bag(r, seed):
    """A tied rubbish bag: slack, lumpy, its creases running up into a twisted neck."""
    b = bmesh.new(); nu, q = 40, random.Random(seed); prof = [(.02, .0), (.45, .0), (.78, .05), (.95, .20), (1.0, .42), (.95, .66), (.82, .86), (.62, 1.03), (.40, 1.15), (.20, 1.23), (.085, 1.28), (.060, 1.32), (.075, 1.36), (.15, 1.44), (.20, 1.52)]; R = []
    for i, (w, z) in enumerate(prof):
        t = np.linspace(0, 2 * PI, nu + 1)[:-1]; P = np.column_stack([np.cos(t) * w, np.sin(t) * w, np.full(nu, z)]); crease = np.sin(t * 9 + seed + z * 2 + 1.5 * np.sin(t * 2 + seed)) * .5 + np.sin(t * 17 + seed * 2) * .3; k_ = (.30 if w < .25 else .10) * np.clip((z - .3) / .8, 0, 1) if z < 1.4 else .25; f = 1 + noise(P + seed, .75, 2, seed) * .45 * min(1, w * 1.3) + crease * k_
        R.append([b.verts.new((r * p[0] * f_, r * p[1] * f_, r * (z + float(n_) * .12 * (z > .1)))) for p, f_, n_ in zip(P, f, noise(P * 1.5 + 7, .8, 2, seed))])
    [b.faces.new((R[i][j], R[i][(j + 1) % nu], R[i + 1][(j + 1) % nu], R[i + 1][j])) for i in range(len(R) - 1) for j in range(nu)]; b.faces.new(R[0][::-1]); back = [[b.verts.new(v.co * .985) for v in row] for row in R[-3:]]; [b.faces.new((back[i + 1][j], back[i + 1][(j + 1) % nu], back[i][(j + 1) % nu], back[i][j])) for i in range(2) for j in range(nu)]; return b
def bin_a():
    """A wheeled bin, 240 litres: .73 deep, .58 wide, 1.07 high."""
    a = Set("SM_Area1BinA"); m = "Area1PlasticGreen"; n = count(a); L = []; H = .96
    for z, d, w, r in ((.045, .44, .44, .05), (.06, .46, .46, .06), (.30, .50, .475, .06), (.60, .56, .505, .06), (.88, .61, .535, .06), (.90, .655, .575, .07), (H, .66, .58, .07), (H, .61, .53, .06), (.80, .58, .50, .06)): L.append([(x - .0 + (d - .46) * .18, y, z) for x, y in rr(d, w, r, 6)])
    b = bmesh.new(); R = [[b.verts.new(p) for p in l] for l in L]; c = len(R[0]); [b.faces.new((R[i][j], R[i][(j + 1) % c], R[i + 1][(j + 1) % c], R[i + 1][j])) for i in range(len(R) - 1) for j in range(c)]; b.faces.new(R[0][::-1]); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, .2), plane_no=(0, 0, 1)); a.add(b, m)
    for y in (-.15, 0, .15): panel(a, (.235, y - .012, .12), (.262, y + .012, .55), m, .1, .004, axes="z")
    n2 = count(a); b = bmesh.new()
    for off, fl in ((0, 1), (-.0035, -1)):
        G = [[b.verts.new((x + .335, y, z + off + (.010 * max(0, 1 - abs(y) / .10) if t < .8 else 0))) for x, y in rr(.70 * t, .62 * t, .085 * t, 7)] for t, z in ((1.0, -.032), (1.0, -.006), (.985, .004), (.95, .010), (.90, .016), (.84, .034), (.6, .050), (.3, .057), (.02, .058))]; c = len(G[0]); [b.faces.new([G[i][j], G[i][(j + 1) % c], G[i + 1][(j + 1) % c], G[i + 1][j]][::fl]) for i in range(len(G) - 1) for j in range(c)]; b.faces.new(G[-1][::fl])
    a.add(b, m); a.box((.035, .30, .012), (.695, 0, -.022), m, bev=.004); since(a, n2, xf((-.335, 0, H + .018), (0, -5, 1.5)))
    a.tube([(-.29, -.24, .93), (-.385, -.24, .95), (-.385, .24, .95), (-.29, .24, .93)], .014, m, seg=10, bend=.03); a.tube([(-.215, -.27, .10), (-.215, .27, .10)], .010, "Area1MetalGalvanised", seg=10); [wheel(a, (-.215, s * .262, .10), .10, .045, rim=m) for s in (-1, 1)]; [a.box((.10, .05, .045), (.17, s * .17, .0225), m, bev=.006) for s in (-1, 1)]
    sign(a, "sticker", .15, .124, (.294, 0, .70), n=(1, 1), M=Matrix.Translation((.008, 0, 0))); n3 = count(a); a.add(_bag(.20, 5), "Area1PlasticBag", xf((.05, .0, .69), (0, 14, 30))); a.finish("mesh", aged(.5, .6, .2, .5, 33), ao=.2, rays=12)
def pallet(a, M, d=1.0, w=1.1, seed=0, miss=()):
    """A wooden pallet: d along x, w along y, .144 high. Boards on top run along y."""
    q = random.Random(seed); R = Matrix.Rotation(rad(90), 4, "Z"); n = max(5, int(d / .165))
    for i in range(n):
        if i in miss: continue
        x = -d / 2 + .05 + (d - .10) * i / (n - 1); board(a, (w, q.choice((.095, .10, .12)) if 0 < i < n - 1 else .10, .022), M @ xf((x, q.gauss(0, .003), .122), (0, 0, q.gauss(0, .5))) @ R, seed * 9 + i, cell=.14); [a.bolt(M @ Vector((x + q.gauss(0, .02), y, .1438)), r=.0035, mat="StreetRust") for y in (-w / 2 + .05, 0, w / 2 - .05)]
    for y in (-w / 2 + .05, 0, w / 2 - .05): board(a, (d, .10, .022), M @ xf((0, y, .10)), seed * 5 + 3, cup=.001, cell=.2); board(a, (d, .10, .022), M @ xf((0, y, 0)), seed * 7 + 5, cup=.001, cell=.2); [a.add(_cube((.10, .10, .078), .004), "StreetWood", M @ xf((x, y, .061), (0, 0, q.gauss(0, 2)))) for x in (-d / 2 + .05, 0, d / 2 - .05)]
def wood_crate(a, M, s, seed=0, lid=True, brace=True):
    """A slatted crate: d x w x h, posts in the corners, gaps between the boards."""
    d, w, h = s; q = random.Random(seed); R = Matrix.Rotation(rad(90), 4, "Z"); [a.add(_cube((.04, .04, h - .02), .003), "StreetWood", M @ xf((x, y, h / 2 - .01))) for x in (-d / 2 + .038, d / 2 - .038) for y in (-w / 2 + .038, w / 2 - .038)]; n = max(2, round(h / .115)); p = h / n
    for i in range(n):
        for s_ in (-1, 1): board(a, (w, p - .012, .016), M @ Matrix.Translation((s_ * (d / 2 - .016), 0, (i + .5) * p - .006)) @ R @ Matrix.Rotation(rad(90 * s_ * -1), 4, "X"), seed * 31 + i * 2 + s_, cup=.0015, cell=.12); board(a, (d - .034, p - .012, .016), M @ Matrix.Translation((0, s_ * (w / 2 - .016), (i + .5) * p - .006)) @ Matrix.Rotation(rad(-90 * s_), 4, "X"), seed * 17 + i * 2 + s_, cup=.0015, cell=.12)
    if lid: m = max(3, round(w / .13)); [board(a, (d, w / m - .006, .016), M @ xf((0, -w / 2 + (j + .5) * w / m, h - .020)), seed * 13 + j, cup=.002, cell=.12) for j in range(m)]
    if brace:
        ang = math.degrees(math.atan2(h - .16, w - .14)); L = math.hypot(h - .16, w - .14); [board(a, (L, .085, .015), M @ Matrix.Translation((s_ * (d / 2 - .0005), 0, h / 2 - .004)) @ R @ Matrix.Rotation(rad(90 * -s_), 4, "X") @ Matrix.Rotation(rad(-s_ * ang), 4, "Z"), seed + 77, cup=.001) for s_ in (-1, 1)]
        [board(a, (h - .03, .085, .015), M @ Matrix.Translation((s_ * (d / 2 - .0002), t * (w / 2 - .045), h / 2 - .006)) @ R @ Matrix.Rotation(rad(90 * -s_), 4, "X") @ Matrix.Rotation(rad(90), 4, "Z"), seed + 5 + t, cup=.001) for s_ in (-1, 1) for t in (-1, 1)]
def tray(a, M, slot, s=(.40, .60, .205)):
    """A plastic stacking crate with a ribbed wall, hand holes and a grid floor."""
    d, w, h = s; nn = count(a)
    for (L, off, yaw) in ((w, d / 2, 0), (w, d / 2, 180), (d, w / 2, 90), (d, w / 2, -90)):
        n = count(a); hole = [rect(-.055, h * .68, .055, h * .84)] if L == d else []; a.sheet(rect(-L / 2 + .004, .006, L / 2 - .004, h - .004), hole, .004, slot, (-.012, 0, 0), UP, .001); [a.box((.010, L - .004, .012), (-.004, 0, z), slot, bev=.002) for z in (.010, h * .35, h * .60, h - .010)]; k_ = int(L / .10); [a.box((.009, .005, h - .02), (-.0045, -L / 2 + .02 + i * (L - .04) / k_, h / 2), slot, bev=.001) for i in range(k_ + 1) if not (hole and abs(-L / 2 + .02 + i * (L - .04) / k_) < .06)]; since(a, n, xf((0, 0, 0), (0, 0, yaw)) @ Matrix.Translation((off, 0, 0)))
    [a.box((.006, w - .03, .010), (x, 0, .010), slot, bev=0) for x in np.linspace(-d / 2 + .03, d / 2 - .03, 5)]; [a.box((d - .03, .006, .010), (0, y, .010), slot, bev=0) for y in np.linspace(-w / 2 + .03, w / 2 - .03, 7)]; since(a, nn, M)
def crates():
    """What blocks the alley: 2.6 long, .7 deep, .95 high. He climbs over it, so the top is level."""
    a = Set("SM_Area1Crates"); q = random.Random(8); pallet(a, xf((0, -.655, 0)), .70, 1.28, 1, (2,)); pallet(a, xf((0, .655, 0), (0, 0, .6)), .70, 1.28, 2); z = .144
    wood_crate(a, xf((-.005, -.87, z), (0, 0, 1.2)), (.66, .84, .80), 3); wood_crate(a, xf((.01, .03, z), (0, 0, -1.5)), (.64, .84, .40), 5, brace=False); wood_crate(a, xf((-.012, .02, z + .400), (0, 0, 1.0)), (.64, .86, .40), 6, brace=False)
    for c, y in enumerate((.70, 1.10)): [tray(a, xf((q.gauss(0, .006) + .0, y + q.gauss(0, .004), z + j * .200), (0, 0, 90 + q.gauss(0, 1.2))), ("Area1PlasticBlue", "Area1PlasticRed", "Area1PlasticBlue", "Area1PlasticDark", "Area1PlasticRed", "Area1PlasticBlue", "Area1PlasticBlue", "Area1PlasticDark")[j + c * 4]) for j in range(4)]
    for i in range(4): board(a, (.98, .145, .020), xf((-.24 + i * .16 + q.gauss(0, .005), .80 + q.gauss(0, .02), z + .801), (0, 0, 90 + q.gauss(0, 1.5))), 60 + i)
    a.finish("mesh", aged(.4, .3, .16, .5, 35), ao=.18, rays=10)
def pallets():
    a = Set("SM_Area1Pallets"); q = random.Random(2); [pallet(a, xf((q.gauss(0, .012), q.gauss(0, .014), i * .1445), (0, 0, q.gauss(0, 1.6))), .98, 1.08, 10 + i, {2: (3,), 5: (0,), 6: (4,)}.get(i, ())) for i in range(7)]; a.finish("mesh", aged(.3, .2, .14, .5, 37), ao=.16, rays=8)
def crate_stack():
    a = Set("SM_Area1CrateStack"); pallet(a, xf((0, 0, 0)), 1.0, 1.0, 31); wood_crate(a, xf((.0, .0, .144), (0, 0, 2)), (.94, .94, .856), 33); sign(a, "carton", .34, .168, (.4862, .02, .86), 2, n=(2, 1)); a.finish("mesh", aged(.4, .3, .16, .5, 39), ao=.18, rays=10)
def barrier():
    """A road barrier: 2.0 long, .5 wide, 1.0 high, chipped, with a rusty bar showing."""
    a = Set("SM_Area1Barrier"); C = "Area1ConcreteStone"; prof = [(-.25, 0), (.25, 0), (.25, .085), (.135, .34), (.085, .97), (.065, 1.0), (-.065, 1.0), (-.085, .97), (-.135, .34), (-.25, .085)]; o = prism(prof, -1, 1, "y", C); o = boo(o, cube((-.4, -.75, -.1), (.4, -.35, .075), C), "DIFFERENCE") or o; boo(o, cube((-.4, .35, -.1), (.4, .75, .075), C), "DIFFERENCE")
    for x, y, z, s_, sd in ((.07, -.98, .98, .17, 1), (.24, .55, .07, .13, 2), (-.08, .2, 1.0, .12, 3), (.09, 1.0, .5, .14, 4), (.08, -.45, 1.0, .07, 5)):
        c = None; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=s_); P = np.array([v.co for v in b.verts]); D = 1 + noise(P, s_ * .8, 3, sd) * .7
        for v, d in zip(b.verts, D): v.co = Vector((v.co.x * d + x, v.co.y * d * 1.3 + y, v.co.z * d * .8 + z))
        boo(o, obj("bite", [tuple(v.co) for v in b.verts], [[v.index for v in f.verts] for f in b.faces], ["StreetBreak"]), "DIFFERENCE"); b.free()
    no_crumbs(o); bisect(o, .07); V = k.verts(o); V += np.column_stack([noise(V, .3, 3, i) * .005 for i in (1, 2, 3)]) * (V[:, 2:3] > .005); k.setverts(o, V); a.ob(o); a.tube([(.045, -1.03, .925), (.048, -.93, .915), (.045, -.80, .91)], .006, "StreetRust", seg=8); [a.tube([(x, y, .98), (x * 1.0, y, 1.05), (x, y + .12, 1.05), (x, y + .12, .98)], .009, "StreetRust", seg=8, bend=.03) for x, y in ((0, -.66), (0, .54))]
    for s in (-1, 1): None
    a.finish("mesh", aged(.35, .6, .14, .5, 41), ao=.1, rays=10)

# ---------------------------------------------------------------- what grows
def shrub(a, p, h, seed, green=.1, spread=.6, m="Area1WoodTwig"):
    """A dead bush: stems from one root, forking four times, a few leaves that never fell."""
    q = random.Random(seed)
    def grow(p, d, l, r, lv):
        pts = [Vector(p)]; n = 4
        for i in range(n): d = (d + Vector((q.gauss(0, .16), q.gauss(0, .16), q.gauss(.05, .10)))).normalized(); pts.append(pts[-1] + d * l / n)
        a.tube(pts, lambda t: r * (1 - .45 * t), m, seg=6 if lv < 2 else 4 if lv < 3 else 3, cap=False)
        if lv < 4:
            for _ in range(q.choice((2, 2, 3)) if lv < 3 else 2): i = q.randint(2, n); v = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(.15, .6))).normalized(); grow(pts[i], (d * .75 + v * .75).normalized(), l * q.uniform(.55, .8), r * .55, lv + 1)
        if lv >= 3 and q.random() < green: leaf(a, pts[-1], q.uniform(0, 6.28), .045, .022, q.uniform(-.9, .3), "StreetLeaf" if q.random() < .75 else "Area1EarthIvy", tip=.5)
    for i in range(q.randint(4, 6)): t = q.uniform(0, 6.28); grow(Vector(p) + Vector((.05 * math.cos(t), .05 * math.sin(t), -.03)), Vector((math.cos(t) * spread, math.sin(t) * spread, 1)).normalized(), h * q.uniform(.32, .44), .0085 * h / .8 + .003, 0)
def ivy_leaf(q, s):
    """A five-pointed leaf with both sides, its stem at the origin, hanging along -y, facing +z."""
    O = [(0, .02), (.30, .16), (.50, -.08), (.36, -.30), (.44, -.58), (.17, -.62), (0, -1.02)]; O = [(x * q.uniform(.9, 1.1), y * q.uniform(.92, 1.08)) for x, y in O]; b = bmesh.new(); f_ = q.uniform(.1, .45); cup = q.uniform(.0, .22)
    Z = lambda x, y: s * (abs(x) * f_ - cup * y * y); mid = [(0, .02), (0, -.28), (0, -.62), (0, -1.02)]
    for fl in (1, -1):
        for sx in (1, -1):
            v = lambda p: b.verts.new((s * p[0] * sx, s * p[1], Z(*p) + fl * .0009)); M_ = [v(p) for p in mid]; E = [v(p) for p in O[1:6]]
            for t in ((M_[0], M_[1], E[1], E[0]), (M_[1], E[2], E[1]), (M_[1], M_[2], E[3], E[2]), (M_[2], E[4], E[3]), (M_[2], M_[3], E[4])): b.faces.new(t[::-1] if sx * fl < 0 else t) if sx * fl > 0 else b.faces.new(t)
    return b
def creeper(a, q, W, H, n, leaves, at=lambda y, z: Vector((.006, y, z)), size=(.035, .085), out=Vector((1, 0, 0)), m="Area1EarthIvy", foot=None):
    """Stems that climb a wall and fork; leaves stand off it, thicker where the stems meet."""
    P = []
    def climb(y, z, d, l, r, lv):
        pts, n_ = [], int(l / .07)
        for i in range(n_):
            pts.append((y, z)); d += q.gauss(0, .20) - (d * .06 if lv == 0 else 0); y += .07 * math.sin(d); z += .07 * math.cos(d)
            if z > H or z < 0 or abs(y) > W / 2: break
            if lv < 2 and q.random() < .16: climb(y, z, d + q.choice((-1, 1)) * q.uniform(.6, 1.2), l * q.uniform(.3, .6), r * .6, lv + 1)
        if len(pts) > 1: a.tube([at(*p) + out * q.uniform(0, .006) for p in pts], lambda t: r * (1 - .7 * t), "Area1WoodTwig", seg=5, cap=False); P.extend(pts)
    for i in range(n): climb((foot(i) if foot else q.uniform(-W * .38, W * .38)), 0, q.gauss(0, .25), H * q.uniform(.7, 1.25), .011, 0)
    F = Matrix((Vector((0, 1, 0)), Vector((0, 0, 1)), out)).transposed().to_4x4() if abs(out.x) > .5 else Matrix()
    for i in range(leaves):
        y, z = q.choice(P); y += q.gauss(0, .045); z += q.gauss(0, .045); s = q.uniform(*size) * (1 if q.random() < .85 else .6)
        if not (0.01 < z < H + .06 and abs(y) < W / 2 + .05): continue
        dry = q.random() < .10; M = Matrix.Translation(at(y, z) + out * (q.uniform(.012, .075) if not dry else .02)) @ F @ Matrix.Rotation(rad(q.gauss(0, 38)), 4, "Z") @ Matrix.Rotation(rad(-q.uniform(2, 42)), 4, "X") @ Matrix.Rotation(rad(q.gauss(0, 18)), 4, "Y"); a.add(ivy_leaf(q, s), "StreetLeaf" if dry else m, M, wear_all=q.random() ** 3)
def ivy():
    """Creeper on a wall: 2.5 wide, 3 high; the wall is the plane x = 0."""
    a = Set("SM_Area1Ivy"); q = random.Random(14); creeper(a, q, 2.5, 3.0, 9, 1480, size=(.06, .135)); a.finish("mesh", aged(0, 0, 0, .1), ao=.10, rays=8)
def earth(a, x, y, z, seed, hump=.10):
    o = cube((-x, -y, z - .38), (x, y, z), "Area1EarthBed", .05); V = k.verts(o); t = V[:, 2] > z - .01; V[:, 2] += t * (hump * (1 - (np.abs(V[:, 0]) / x) ** 2) * (1 - (np.abs(V[:, 1]) / y) ** 4) + noise(V, .16, 4, seed) * .05 + noise(V, .7, 2, seed + 1) * .04); k.setverts(o, V); a.ob(o)
    return lambda X, Y: z + hump * (1 - (abs(X) / x) ** 2) * (1 - (abs(Y) / y) ** 4) + float(noise([[X, Y, z]], .16, 4, seed)[0]) * .05 + float(noise([[X, Y, z]], .7, 2, seed + 1)[0]) * .04
def planter(name, kind):
    """A walled bed, 3.0 x 1.1 x 1.0. 0: brick with stone on top. 1: cast concrete with a corner broken off."""
    a = Set(name); q = random.Random(5 + kind); hx, hy, H = .55, 1.5, 1.0; T = .13; B = "Area1ConcreteBrick" if kind == 0 else "Area1ConcreteStone"
    if kind == 0:
        o = cube((-hx + .02, -hy + .02, -.02), (hx - .02, hy - .02, .93), B); boo(o, cube((-hx + T, -hy + T, .5), (hx - T, hy - T, 1.2), B)); bisect(o, .10); V = k.verts(o); V += np.column_stack([noise(V, .5, 3, i) * .010 for i in (1, 2)] + [np.zeros(len(V))]); k.setverts(o, V); a.ob(o)
        L = 0
        for s in (-1, 1):
            y = -hy
            for w in (.72, .78, .74, .76):                                                                # the stones on top, one slid, one split
                c = cube((-.10, -w / 2 + .004, 0), (.10, w / 2 - .004, .068), "Area1ConcreteStone", .06); V = k.verts(c); V += np.column_stack([noise(V + L, .12, 3, i) * .006 for i in (1, 2, 3)]); k.setverts(c, V); L += 1; a.ob(c, xf((s * (hx - .085) + (.035 * s if L == 6 else 0), y + w / 2, .93), (q.gauss(0, .4), q.gauss(0, .5), q.gauss(0, .6) + (4 if L == 6 else 0)))); y += w
            c = cube((-hx + .19, -.10, 0), (hx - .19, .10, .068), "Area1ConcreteStone", .06); V = k.verts(c); V += np.column_stack([noise(V + L, .12, 3, i) * .006 for i in (1, 2, 3)]); k.setverts(c, V); a.ob(c, xf((0, s * (hy - .10), .93)))
        z = .80
    else:
        o = cube((-hx, -hy, 0), (hx, hy, H), B); boo(o, cube((-hx + T, -hy + T, .45), (hx - T, hy - T, 1.2), B)); boo(o, prism([(-hx - .1, -.01), (-hx + .05, -.01), (-hx + .05, .09), (-hx - .1, .09)], -2, 2, "y", B)); boo(o, cube((hx - .05, -2, -.01), (hx + .1, 2, .09), B))
        for (x, y, z, s_, sd) in ((.55, 1.42, 1.0, .34, 1), (-.5, -1.5, 1.02, .20, 2)):
            b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=s_); P = np.array([v.co for v in b.verts]); D = 1 + noise(P, s_ * .7, 3, sd) * .8; boo(o, obj("bite", [tuple(v.co * d + Vector((x, y, z))) for v, d in zip(b.verts, D)], [[v.index for v in f.verts] for f in b.faces], ["StreetBreak"]), "DIFFERENCE"); b.free()
        no_crumbs(o); bisect(o, .09); V = k.verts(o); V += np.column_stack([noise(V, .4, 3, i) * .006 for i in (1, 2, 3)]) * (V[:, 2:3] > .01); k.setverts(o, V); a.ob(o); z = .84; [a.tube([(.50, 1.5 - i * .0 - .40 + .05 * i, .80 + .06 * i), (.50, 1.40, .84 + .05 * i), (.47 - .05 * i, 1.52 + .05 * i, .83 + .05 * i)], .006, "StreetRust", seg=8) for i in range(2)]; rubble(a, .42, 1.62, 0, .16, .12, 14, (.03, .10), 4)
    h = earth(a, hx - T + .02, hy - T + .02, z, 3 + kind); I = lambda: (q.uniform(-.34, .34), q.uniform(-1.30, 1.30))
    for i, (x, y, s_) in enumerate(((-.05, -.75, .95), (.08, .55, .70), (.0, 1.15, .45)) if kind == 0 else ((.0, .2, 1.05), (-.1, -1.0, .5))): shrub(a, (x, y, h(x, y)), s_, 20 + i + kind * 10, .35)
    for i in range(16): x, y = I(); weed(a, (x, y, h(x, y) - .01), q.uniform(.16, .46), 50 + i)
    for i in range(21): x, y = I(); tuft(a, (x, y, h(x, y)), q.uniform(.14, .42), q.randint(10, 22), 90 + i, dry=.5, spread=.07)
    for i in range(60): x, y = I(); leaf(a, (x, y, h(x, y) + .008), q.uniform(0, 6.28), .055, .036, q.uniform(-.1, .25), "StreetLeaf", tip=.1)
    for s in (1,) if kind == 0 else (1, -1):                                                             # some of it hangs over the edge
        def over(y, z_, s=s): return Vector((s * (hx + .012 - (.02 if kind == 0 and z_ > .08 else 0)), y, 1.0 - z_))
        creeper(a, q, 1.3, .62, 4, 120, lambda y, z_, s=s: over(y + (-.5 if s > 0 else .4), z_), (.03, .06), Vector((s, 0, 0)))
    for i in range(14): s = q.choice((-1, 1)); y = q.uniform(-1.4, 1.4); tuft(a, (s * (hx + .02), y, 0), q.uniform(.06, .20), q.randint(6, 12), 150 + i, dry=.4, spread=.04)
    a.finish("mesh", aged(.45, .7, .12, .45, 43 + kind), ao=.2, rays=8)

# ---------------------------------------------------------------- fixed to walls (the wall is the plane x = 0, z = 0 the lowest point)
def gas_bottles():
    """Three gas bottles chained to a rail: .36 deep, 1.0 wide, 1.55 high."""
    a = Set("SM_Area1GasBottles"); q = random.Random(6)
    for i, (y, m, h) in enumerate(((-.31, "Area1MetalBlue", 1.36), (.0, "Area1MetalGalvanised", 1.36), (.31, "Area1MetalRed", 1.10))):
        M = xf((.02 + q.uniform(-.01, .01), y, 0), (0, q.uniform(-1, 1), q.uniform(0, 360))); n = count(a); r = .112; a.lathe([(.07, .012), (r * .92, 0), (r, .012), (r, .05)] + [(r, .05 + (h - .30) * t) for t in (.2, .4, .6, .8, 1)] + [(r * .985, h - .20), (r * .86, h - .12), (r * .60, h - .065), (.042, h - .04), (.042, h - .01), (.034, h), (0, h)], m, seg=32)
        a.lathe([(.030, 0), (.030, .03), (.018, .036), (.018, .085), (0, .085)], "HideBrass", (0, 0, h), seg=16); a.tube([(0, 0, h + .05), (.055, 0, h + .05)], .011, "HideBrass", seg=10); a.lathe([(.012, -.006), (.034, -.008), (.038, 0), (.034, .008), (.012, .006)], "BlackSteel", (0, 0, h + .095), seg=18)
        if i != 1: [a.tube([(.05 * math.cos(t), .05 * math.sin(t), h - .03), (.062 * math.cos(t), .062 * math.sin(t), h + .03), (.062 * math.cos(t), .062 * math.sin(t), h + .13)], .006, m, seg=6) for t in (0, PI / 2, PI, PI * 1.5)]; a.tube([(.062 * math.cos(t), .062 * math.sin(t), h + .135) for t in np.linspace(0, 2 * PI, 25)[:-1]], .0075, m, seg=8, closed=True)
        since(a, n, M); flat(a, "gas", .13, .13, xf((.02, y, .86)) @ FRONT @ Matrix.Translation((0, 0, r + .0015)), (8, 1), lambda x, y_: math.sqrt(max(0, r * r - x * x)) - r)
    for z in (.42, 1.02): panel(a, (-.145, -.50, z - .025), (-.125, .50, z + .025), "Area1MetalGalvanised", .2, .003); [a.box((.04, .03, .05), (-.16, y, z), "Area1MetalGalvanised", bev=.002) for y in (-.4, .4)]
    pts = [Vector((x, y, 1.02 - .035 * math.sin((y + .47) * 9) ** 2)) for x, y in [(-.12, -.47), (.0, -.455), (.10, -.40), (.142, -.31), (.125, -.2), (.11, -.14), (.142, -.02), (.12, .1), (.115, .2), (.142, .31), (.10, .40), (0, .455), (-.12, .47)]]; path = []
    for p, n_ in zip(pts, pts[1:]): c = max(1, round((n_ - p).length / .034)); path += [p.lerp(n_, i / c) for i in range(c)]
    path.append(pts[-1])
    for i, (p, n_) in enumerate(zip(path, path[1:])): T = Matrix.Translation((p + n_) / 2) @ (n_ - p).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(rad(90 * (i % 2)), 4, "Z"); a.tube([T @ Vector(v) for v in ((-.009, 0, -.018), (.009, 0, -.018), (.009, 0, .018), (-.009, 0, .018))], .003, "Area1MetalGalvanised", seg=5, bend=.0085, closed=True)
    a.finish("mesh", aged(.3, .6, .14, .55, 47), ao=.14, rays=12)
def meter_box():
    """The electric cabinet on the yard wall: .30 deep, .80 wide, 1.10 high, its door ajar."""
    a = Set("SM_Area1MeterBox"); m = "Area1MetalGreen"; D, W, H = .26, .40, 1.10
    for lo, hi in (((0, -W, 0), (.006, W, H)), ((0, -W, 0), (D, -W + .004, H)), ((0, W - .004, 0), (D, W, H)), ((0, -W, 0), (D, W, .004)), ((0, -W, H - .004), (D, W, H))): panel(a, lo, hi, m, .10, 0)
    n = count(a); panel(a, (-.02, -W - .03, 0), (D + .05, W + .03, .012), m, .12, .004); since(a, n, xf((0, 0, H + .012), (0, 5, 0))); panel(a, (.01, -W + .02, .05), (.03, W - .02, H - .05), "Area1PlasticDark", 0, .001)
    n = count(a); panel(a, (0, 0, .004), (.020, .397, H - .006), m, .07, .004, [(.02, .2, .4, .15, (-.010, 0, 0))], seed=2, axes="yz"); sign(a, "voltage", .20, .20, (.0215, .20, .78), n=(1, 1)); sign(a, "meter", .24, .128, (.0215, .20, .22), n=(1, 1)); a.lathe([(0, 0), (.014, 0), (.012, .008), (0, .008)], "HideBrass", (.02, .36, .55), (0, 90, 0), 16); since(a, n, xf((D, -W, 0), (0, 0, -16)))
    n = count(a); panel(a, (0, -.397, .004), (.020, 0, H - .006), m, .07, .004, seed=3, axes="yz"); [a.add(_louvre(.24), m, xf((.0195, -.2, .84 + i * .03))) for i in range(5)]; since(a, n, xf((D, W, 0), (0, 0, 2)))
    for j in range(2): panel(a, (.03, -.34 + j * .33, .62), (.13, -.08 + j * .33, 1.00), "Area1PlasticDark", 0, .012, seg=3); a.add(_cube((.004, .20, .12)), "BlackGlass", xf((.131, -.21 + j * .33, .87))); [a.lathe([(0, 0), (.004, 0), (0, .003)], "Area1LedRed" if j else "Dark", (.1305, -.28 + j * .33, .72), (0, 90, 0), 8)]
    [panel(a, (.03, -.33 + i * .06, .30), (.10, -.28 + i * .06, .42), "Area1PlasticWhite", 0, .003) or a.box((.018, .018, .03), (.105, -.305 + i * .06, .36 + (.012 if i % 3 else -.012)), "Area1PlasticDark", bev=.002) for i in range(11)]; q = random.Random(2); [a.tube([(.07, -.30 + i * .055, .30), (.08, -.30 + i * .055 + q.gauss(0, .02), .2), (.10, -.2 + i * .03, .09), (.10, -.1 + i * .02, .0)], .0045, ("Area1PlasticRed", "Area1PlasticBlue", "Area1PlasticDark", "Area1PlasticWhite")[i % 4], seg=6) for i in range(11)]
    [a.tube([(.10, y, .02), (.10, y, -.0)], .022, "Area1MetalGalvanised", seg=12) for y in (-.1, .0, .1)]; a.finish("mesh", aged(.3, .6, .14, .55, 49), ao=.15, rays=12)
def drain_pipe():
    """A cast pipe down a wall, 6 m, with a shoe at the foot and one leaking joint."""
    a = Set("SM_Area1DrainPipe"); m = "HidePipePaint"; x = .085; a.tube([(x, 0, .30), (x, 0, 6.0)], .050, m, seg=20); a.tube([(x, 0, .34), (x, 0, .20), (x + .13, 0, .06)], .052, m, seg=20, bend=.07)
    for z in (.36, 2.2, 4.1, 5.9): a.lathe([(.050, 0), (.064, .004), (.066, .05), (.064, .085), (.052, .092)], m, (x, 0, z), seg=24)
    for z in (.95, 2.9, 4.8): a.tube([(x + .057 * math.cos(t), .057 * math.sin(t), z) for t in np.linspace(0, 2 * PI, 21)[:-1]], .0065, "StreetRust", seg=6, closed=True); a.box((.04, .035, .028), (.018, 0, z), "StreetRust", bev=.002); [a.bolt((.02, s * .068, z), (0, 90, 0), .007, "StreetRust") for s in (-1, 1)]; a.box((.006, .165, .03), (.018, 0, z), "StreetRust", bev=.001)
    a.finish("mesh", lambda P, N, t, R, G: (np.clip(R + np.exp(-((P[:, 2] - 1.6) / .55) ** 2) * .7 + noise(P * (1, 1, .3), .2, 3, 2) * .5, 0, 1), np.clip(G + np.clip(1 - P[:, 2] / .6, 0, 1) * .6 + noise(P * (1, 1, .2), .12, 3, 5) * .4, 0, 1)), ao=.08, rays=8)
def air_unit():
    """An air conditioner on two brackets: .42 deep, .86 wide, .74 high."""
    a = Set("SM_Area1AirUnit"); m = "Area1MetalWhite"; X0, X1, W, Z0, H = .08, .40, .42, .14, .60; c = (-.10, Z0 + H / 2); R = .235
    for lo, hi in (((X0, -W, Z0), (X0 + .006, W, Z0 + H)), ((X0, -W, Z0), (X1, -W + .006, Z0 + H)), ((X0, W - .006, Z0), (X1, W, Z0 + H)), ((X0, -W, Z0), (X1, W, Z0 + .006)), ((X0 - .004, -W - .004, Z0 + H - .012), (X1 + .006, W + .004, Z0 + H + .004))): panel(a, lo, hi, m, .09, .0015, [((X0 + X1) / 2, .1, Z0 + H, .16, (0, 0, -.015))] if hi[2] > Z0 + H else (), seed=2)
    o = cube((X1 - .006, -W, Z0), (X1, W, Z0 + H), m); boo(o, prism([(c[0] + R * math.cos(t), c[1] + R * math.sin(t)) for t in np.linspace(0, 2 * PI, 49)[:-1]], X1 - .05, X1 + .05, "x", m, fine=1)); bisect(o, .05, "yz"); a.ob(o); a.lathe([(R, 0), (R, -.10)], "Area1PlasticDark", (X1, *c), (0, 90, 0), 40); a.add(_cube((.004, .60, .56)), "Dark", xf((X0 + .06, *c)))
    for i in range(1, 12): a.tube([(X1 + .004 + .012 * (1 - (i / 11) ** 2), c[0] + R * i / 11 * math.cos(t), c[1] + R * i / 11 * math.sin(t)) for t in np.linspace(0, 2 * PI, 41)[:-1]], .0017, "Area1MetalGalvanised", seg=4, closed=True)
    for i in range(8): t = i * PI / 4; a.tube([(X1 + .016, c[0], c[1]), (X1 + .010, c[0] + R * .6 * math.cos(t), c[1] + R * .6 * math.sin(t)), (X1 + .002, c[0] + (R + .012) * math.cos(t), c[1] + (R + .012) * math.sin(t))], .0026, "Area1MetalGalvanised", seg=5)
    n = count(a); a.lathe([(0, .03), (.045, .025), (.05, 0), (.05, -.04), (0, -.04)], "Area1PlasticDark", seg=20)
    for i in range(3):
        b = bmesh.new(); G = [[b.verts.new(((.04 + .17 * u) * math.cos(v * (.55 + .5 * u)), (.04 + .17 * u) * math.sin(v * (.55 + .5 * u)), -.03 * v + .015)) for v in np.linspace(0, 1.4, 7)] for u in np.linspace(0, 1, 6)]; [b.faces.new((G[y][x], G[y + 1][x], G[y + 1][x + 1], G[y][x + 1])) for y in range(5) for x in range(6)]; bmesh.ops.solidify(b, geom=b.faces[:], thickness=.004); a.add(b, "Area1PlasticDark", Matrix.Rotation(i * 2 * PI / 3 + .4, 4, "Z"))
    since(a, n, Matrix.Translation((X1 - .06, *c)) @ Matrix.Rotation(rad(90), 4, "Y")); [a.box((.002, .16, .006), (X1 + .001, .28, Z0 + .10 + i * .014), "Dark", bev=0) for i in range(14)]; sign(a, "plate", .12, .010, (X1 + .0015, .28, Z0 + .50), n=(1, 1)); panel(a, (X0 + .05, W, Z0 + .06), (X1 - .06, W + .035, Z0 + .28), "Area1PlasticWhite", 0, .006)
    for y in (-.30, .30): a.box((.40, .035, .035), (.20, y, Z0 - .020), "Area1MetalGalvanised", bev=.003); a.box((.012, .035, .14), (.006, y, .07 + .0), "Area1MetalGalvanised", bev=.002); a.tube([(.01, y, .02), (.33, y, Z0 - .035)], .009, "Area1MetalGalvanised", seg=8); [a.lathe([(0, 0), (.018, 0), (.016, .014), (0, .014)], "Rubber", (x, y, Z0 - .006), seg=12) for x in (.14, .34)]
    a.tube([(.26, W + .03, Z0 + .12), (.26, W + .09, Z0 + .10), (.10, W + .10, Z0 + .05), (.022, W + .10, .10), (.022, W + .10, .0)], .018, "Rubber", seg=10, bend=.05); a.tube([(.22, W + .03, Z0 + .18), (.20, W + .11, Z0 + .16), (.02, W + .13, Z0 + .10), (.018, W + .13, 0)], .007, "Area1PlasticDark", seg=8, bend=.04); a.finish("mesh", aged(.2, .7, .16, .45, 51), ao=.14, rays=12)
def cable_run():
    """Cables along a wall: 3.0 long in Y, two tubes, one loose wire, a box in the middle. z = 0 is the loop's lowest point."""
    a = Set("SM_Area1CableRun"); Z = .34; [a.tube([(.018, -1.5, Z + i * .045), (.018, 1.5, Z + i * .045)], .0125, "Area1PlasticWhite" if i else "Area1MetalGalvanised", seg=12) for i in range(2)]; [a.box((.030, .020, .085), (.015, y, Z + .022), "Area1MetalGalvanised", bev=.002) for y in (-1.3, -.75, .62, 1.25)]; panel(a, (0, -.11, Z - .06), (.065, .11, Z + .11), "Area1PlasticWhite", 0, .008, seg=3); [a.lathe([(0, 0), (.005, 0), (0, .002)], "Steel", (.065, y, z), (0, 90, 0), 8) for y in (-.09, .09) for z in (Z - .04, Z + .09)]
    a.tube(soft([(.012, -1.5, Z + .10), (.013, -1.1, Z + .098), (.014, -.76, Z + .095), (.03, -.50, Z - .11), (.05, -.12, Z - .31), (.045, .18, Z - .27), (.02, .60, Z + .085), (.012, 1.0, Z + .10), (.012, 1.5, Z + .098)]), .0055, "Area1PlasticDark", seg=8); a.tube(soft([(.03, .04, Z - .055), (.035, .05, Z - .16), (.028, .075, Z - .25)]), .004, "Area1PlasticDark", seg=6); [a.tube([(.028, .075, Z - .25), (.03 + i * .006, .08 + i * .012, Z - .275), (.026, .086 + i * .016, Z - .29)], .0014, ("Area1PlasticRed", "Area1PlasticBlue", "HideBrass")[i], seg=5) for i in range(3)]; a.finish("mesh", aged(0, .5, .18, .3, 53), ao=.04, rays=8)
def wall_lamp():
    """The yard lamp: a swan neck and an enamel shade, .62 out from the wall. The bulb's slot shines."""
    a = Set("SM_Area1WallLamp"); m = "Area1MetalGreen"; Z = .30; panel(a, (0, -.055, Z - .09), (.014, .055, Z + .09), m, 0, .004); [a.bolt((.015, 0, Z + s * .07), (0, 90, 0), .007, "Area1MetalGalvanised") for s in (-1, 1)]; a.tube([(.01, 0, Z), (.10, 0, Z + .02), (.24, 0, Z + .19), (.40, 0, Z + .20), (.46, 0, Z + .08), (.46, 0, Z - .02)], .013, m, seg=14, bend=.09); n = count(a)
    a.lathe([(.0, .045), (.035, .045), (.042, .0), (.050, -.05), (.075, -.075), (.135, -.115), (.180, -.165), (.186, -.185), (.181, -.186), (.174, -.168), (.130, -.121), (.070, -.083), (.040, -.060), (.0, -.058)], m, (.46, 0, Z), seg=40); a.lathe([(0, -.052), (.024, -.055), (.028, -.085), (.026, -.095)], "Area1PlasticWhite", (.46, 0, Z), seg=20); a.lathe([(.022, -.092), (.034, -.118), (.045, -.152), (.047, -.175), (.040, -.199), (.024, -.215), (0, -.221)], "Area1LampGlow", (.46, 0, Z), seg=24)
    for i in range(6): t = i * PI / 3; a.tube([(.46 + .135 * math.cos(t), .135 * math.sin(t), Z - .13), (.46 + .11 * math.cos(t), .11 * math.sin(t), Z - .205), (.46 + .03 * math.cos(t), .03 * math.sin(t), Z - .245)], .0028, "Area1MetalGalvanised", seg=6)
    [a.tube([(.46 + r * math.cos(t), r * math.sin(t), Z - z) for t in np.linspace(0, 2 * PI, 31)[:-1]], .0028, "Area1MetalGalvanised", seg=6, closed=True) for r, z in ((.112, .203), (.03, .245))]; a.tube([(.008, .03, Z - .08), (.010, .03, Z - .20), (.010, .03, 0)], .008, "Area1MetalGalvanised", seg=8); a.finish("mesh", aged(0, .5, .14, .5, 55), ao=.08, rays=10)
def mast_lamp():
    """A yard mast, 5 m, an arm of .9 towards +X."""
    a = Set("SM_Area1MastLamp"); m = "Area1MetalGalvanised"; o = cube((-.19, -.19, 0), (.19, .19, .02), m); a.ob(o); [a.bolt((x, y, .02), r=.013, mat="StreetRust") for x in (-.15, .15) for y in (-.15, .15)]; a.lathe([(.085, .02), (.082, .9), (.080, 1.0), (.060, 1.06)] + [(.060 - .012 * t, 1.06 + 3.75 * t) for t in (.1, .25, .4, .55, .7, .85, 1)] + [(.0, 4.82)], m, seg=24); [a.sheet([(0, 0), (.085, 0), (0, .12)], [], .006, m, (.075 * math.cos(t), .075 * math.sin(t), .02), (90, 0, math.degrees(t)), .001) for t in (0, PI / 2, PI, PI * 1.5)]
    panel(a, (.070, -.045, .45), (.0885, .045, .80), m, .1, .003); a.lathe([(0, 0), (.008, 0), (0, .003)], "Dark", (.0888, .03, .62), (0, 90, 0), 10); sign(a, "voltage", .08, .08, (.0892, -.0, .74), n=(1, 1)); a.tube([(0, 0, 4.70), (.03, 0, 4.90), (.30, 0, 5.02), (.62, 0, 5.02)], .024, m, seg=14, bend=.12); n = count(a); L = [(0, .035, .03), (.06, .075, .045), (.18, .115, .058), (.36, .12, .055), (.48, .09, .04), (.52, .04, .02)]; b = bmesh.new(); R = [[b.verts.new((x, w * math.cos(t), max(0, math.sin(t)) ** .8 * h if math.sin(t) >= 0 else -.012)) for t in np.linspace(0, 2 * PI, 25)[:-1]] for x, w, h in L]
    [b.faces.new((R[i][j], R[i + 1][j], R[i + 1][(j + 1) % 24], R[i][(j + 1) % 24])) for i in range(len(L) - 1) for j in range(24)]; b.faces.new(R[0]); b.faces.new(R[-1][::-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); a.add(b, m)
    b = bmesh.new(); G = [[b.verts.new((.28 + .17 * r * math.cos(t), .085 * r * math.sin(t), -.013 - .038 * (1 - r * r) ** .5)) for t in np.linspace(0, 2 * PI, 25)[:-1]] for r in (1, .9, .7, .4, .1)]; [b.faces.new((G[i][j], G[i + 1][j], G[i + 1][(j + 1) % 24], G[i][(j + 1) % 24])) for i in range(4) for j in range(24)]; b.faces.new(G[-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); [f.normal_flip() for f in b.faces if f.normal.z > 0]; a.add(b, "Area1LampGlow"); since(a, n, xf((.56, 0, 5.02), (0, 5, 0)))
    a.finish("mesh", aged(.5, .4, .10, .4, 57), ao=.1, rays=8)
def cross_sign():
    """The chemist's green cross: .9 m, both faces to +-Y, standing .15 off the wall at x = 0. z = 0 is the foot of the cross."""
    a = Set("SM_Area1CrossSign"); q = random.Random(11); S, w, T = .45, .155, .075; C = (.15 + S, S)
    def outline(d): s, v = S - d, w - d; return [(-v, -s), (v, -s), (v, -v), (s, -v), (s, v), (v, v), (v, s), (-v, s), (-v, v), (-s, v), (-s, -v), (-v, -v)]
    at = lambda p, y: Vector((C[0] + p[0], y, C[1] + p[1])); f = [(C[0] + x, C[1] + z) for x, z in outline(0)]; a.sheet(f, [], T * 2 - .012, "Area1MetalGreen", (0, T - .006, 0), (90, 0, 0), .004)
    for s in (-1, 1): a.sheet([(C[0] + x, C[1] + z) for x, z in outline(-.004)], [[(C[0] + x, C[1] + z) for x, z in outline(.018)]], .012, "Area1MetalGalvanised", (0, (T + .004 if s > 0 else -T + .008), 0), (90, 0, 0), .002); a.sheet([(C[0] + x, C[1] + z) for x, z in outline(.019)], [], .002, "Area1CrossPanel", (0, (T - .004 if s > 0 else -T + .006), 0), (90, 0, 0), 0)
    for s in (-1, 1):
        for i, d in enumerate((.040, .068, .096, .124)):
            O = outline(d); dead = [(q.uniform(0, 12), q.uniform(.5, 2.5)) for _ in range((1, 2, 2, 3)[i])]
            for j in range(12):
                p, r = Vector(O[j]), Vector(O[(j + 1) % 12]); c = max(1, round((r - p).length / .0215))
                for u in range(c): t = j + u / c; off = any(d0 <= t <= d0 + l for d0, l in dead) or q.random() < .05; dome(a, Matrix.Translation(at(p.lerp(r, u / c), s * (T - .0035))) @ Matrix.Rotation(rad(-90 * s), 4, "X"), .0068, .0050, "Area1CrossDead" if off else "Area1CrossGlow", 6)
    for z in (S - .09, S + .09): a.tube([(0, 0, z), (.17, 0, z)], .016, "Area1MetalGalvanised", seg=12); a.lathe([(0, 0), (.04, 0), (.036, .010), (.017, .012)], "Area1MetalGalvanised", (0, 0, z), (0, 90, 0), 20)
    a.tube(soft([(.004, .03, S + .28), (.012, .03, S + .16), (.05, .025, S + .02), (.12, .01, S + .0), (.16, 0, S + .04)]), .006, "Area1PlasticDark", seg=8); a.finish("mesh", aged(0, .6, .14, .5, 59), ao=.08, rays=8)

# ---------------------------------------------------------------- paper and plates on walls: x = 0 is the wall, z = 0 the lower edge
def poster(name, reg, w, h, seed, torn=.0, curl=.05, tape=True, extra=None):
    """Paper on a wall: bubbled, its corners coming off, pieces torn away."""
    a = Set(name); q = random.Random(seed); c = [(q.choice((-1, 1)), q.choice((-1, 1)), q.uniform(.6, 1)) for _ in range(2)]; nx = 64 if torn else 30; ny = max(8, int(nx * h / w)); U, V = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); keep = np.ones((ny, nx), bool); L = .30 * min(w, h)
    if torn:                                                                                           # a corner pulled off: the edge follows the tear, not the grid
        sx, sy = q.choice((-1, 1)), -1 if q.random() < .7 else 1; F = lambda U, V: np.hypot(U - (sx > 0), (V - (sy > 0)) * h / w) - torn + noise(np.column_stack([(U * w).ravel(), (V * h).ravel()]), .16 * w / .6 + .03, 2, seed + 5).reshape(U.shape) * .17 + noise(np.column_stack([(U * w).ravel(), (V * h).ravel()]), .022, 2, seed + 6).reshape(U.shape) * .035
        f = F(U, V); keep = (f[:-1, :-1] + f[1:, :-1] + f[:-1, 1:] + f[1:, 1:]) > 0; n_ = np.zeros((ny + 3, nx + 3)); kk = np.pad(keep, 1); touch = np.zeros_like(U, bool); full = np.ones_like(U, bool)
        for dj in (0, 1):
            for di in (0, 1): m_ = kk[dj:dj + ny + 1, di:di + nx + 1]; touch |= m_; full &= m_ | ~np.pad(np.ones((ny, nx), bool), 1)[dj:dj + ny + 1, di:di + nx + 1]
        edge = touch & ~full; e = 1e-3
        for _ in range(3): f = F(U, V); gx, gy = (F(U + e, V) - f) / e, (F(U, V + e) - f) / e; g = np.maximum(gx ** 2 + gy ** 2, .2); U, V = np.where(edge, np.clip(U - np.clip(f * gx / g, -.8 / nx, .8 / nx), 0, 1), U), np.where(edge, np.clip(V - np.clip(f * gy / g, -.8 / ny, .8 / ny), 0, 1), V)
    X, Y = (U - .5) * w, V * h; P_ = np.column_stack([X.ravel(), Y.ravel()]); D = .0022 + np.abs(noise(P_, .16, 3, seed)).reshape(X.shape) * .006 + np.abs(noise(P_ * (2.5, .6), .09, 2, seed + 2)).reshape(X.shape) * .004
    for sx_, sy_, k_ in c: r = np.clip(1 - (np.abs(U - (sx_ > 0)) * w + np.abs(V - (sy_ > 0)) * h) / 1.41 / L, 0, 1); D = D + r ** 1.5 * curl * k_; X = X - sx_ * r ** 2 * L * .30 * k_; Y = Y - sy_ * r ** 2 * L * .30 * k_
    for s in (1, -1):
        b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); G = {}
        def v(i, j):
            if (i, j) not in G: G[i, j] = b.verts.new((X[j, i], Y[j, i], D[j, i] + (.0004 if s > 0 else -.0016)))
            return G[i, j]
        for j in range(ny):
            for i in range(nx):
                if not keep[j, i]: continue
                o = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)][::s]; f_ = b.faces.new([v(*p) for p in o])
                for l, (x, y) in zip(f_.loops, o): l[luv].uv = ruv(reg, U[y, x], V[y, x]) if s > 0 else (w * U[y, x], h * V[y, x])
        a.add(b, PAPER if s > 0 else "StreetPaper", FRONT, uv="kept", offset=False)
    if tape: [a.add(_cube((.0008, .07, .022)), "HideTape", xf((.0052, sx * (w / 2 - .02), h - .012), (q.uniform(25, 60) * -sx, 0, 0))) for sx in (-1, 1)]
    extra and extra(a, q); a.finish("mesh", aged(0, 0, .0, 0), ao=0)
def plate(name, reg, w, h, bend=0.0, seed=0):
    """A printed tin plate with four screws."""
    a = Set(name); flat(a, reg, w, h, FRONT @ Matrix.Translation((0, h / 2, .006)), (10, 10), lambda x, y: bend * max(0, (x / w + y / h) - .45) ** 2 + float(noise([[x, y, seed]], .2, 2, seed)[0]) * .002, .0016, "Area1MetalGalvanised"); [a.bolt((.0075, sx * (w / 2 - .02), h / 2 + sy * (h / 2 - .02)), (0, 90, 0), .0055, "StreetRust") for sx in (-1, 1) for sy in (-1, 1) if not (bend and sx > 0 and sy > 0)]; a.finish("mesh", aged(0, 0, .0, 0), ao=0)

BUILD = []
def add(name, fn): BUILD.append((name, fn))
add("ShelfA", lambda: gondola("SM_Area1ShelfA", 3, .46, 0)); add("ShelfB", lambda: gondola("SM_Area1ShelfB", 8, .16, 1)); add("ShelfC", lambda: gondola("SM_Area1ShelfC", 5, .32, 2)); add("WallShelfA", lambda: wall_shelf("SM_Area1WallShelfA", 3, .46, .2)); add("WallShelfB", lambda: wall_shelf("SM_Area1WallShelfB", 7, .18, .9))
for i, n in enumerate("ABC"): add("Counter" + n, lambda i=i, n=n: counter("SM_Area1Counter" + n, i))
add("Drawers", drawers); add("Scales", scales); add("Basket", basket); add("LitterA", lambda: litter("SM_Area1LitterA", 1, 34, 4)); add("LitterB", lambda: litter("SM_Area1LitterB", 2, 20, 6, 40)); add("LitterC", lambda: litter("SM_Area1LitterC", 3, 10, 8, 20)); add("GlassLitter", glass_litter); add("CeilingTile", ceiling_tile); add("Stool", stool)
add("Locker", locker); add("LockerOpen", lambda: locker(True)); add("Bench", bench); add("StoreRack", store_rack); add("Fridge", fridge); add("Gurney", gurney); add("WheelChair", wheelchair); add("Sink", sink); add("TubeLamp", lambda: tube_lamp("SM_Area1TubeLamp", False)); add("TubeLampDead", lambda: tube_lamp("SM_Area1TubeLampDead", True)); add("ExitSign", exit_sign)
add("DoorWood", door_wood); add("DoorMetal", door_metal); add("DoorSide", door_side); add("YardGate", yard_gate); add("RollShutter", roll_shutter)
add("Dumpster", dumpster); add("BinA", bin_a); add("Crates", crates); add("Pallets", pallets); add("CrateStack", crate_stack); add("Barrier", barrier); add("PlanterA", lambda: planter("SM_Area1PlanterA", 0)); add("PlanterB", lambda: planter("SM_Area1PlanterB", 1)); add("GasBottles", gas_bottles); add("MeterBox", meter_box); add("DrainPipe", drain_pipe); add("AirUnit", air_unit); add("CableRun", cable_run); add("WallLamp", wall_lamp); add("MastLamp", mast_lamp); add("CrossSign", cross_sign); add("Ivy", ivy)
add("PosterA", lambda: poster("SM_Area1PosterA", "update", .59, .84, 3, .0, .045, False)); add("PosterB", lambda: poster("SM_Area1PosterB", "clinic", .59, .84, 5, .34, .04, False)); add("PosterC", lambda: poster("SM_Area1PosterC", "missing", .297, .42, 8, 0, .03)); add("PosterD", lambda: poster("SM_Area1PosterD", "lost2", .25, .30, 9, .20, .02))
add("PosterMetro", lambda: poster("SM_Area1PosterMetro", "metro", 1.10, .772, 12, .24, .04, False)); add("PosterHours", lambda: plate("SM_Area1PosterHours", "hours", .42, .516)); add("PosterNote", lambda: poster("SM_Area1PosterNote", "note", .15, .20, 13, 0, .012))
add("SignDeliveries", lambda: plate("SM_Area1SignDeliveries", "deliveries", .84, .30, .25, 2)); add("SignNoEntry", lambda: plate("SM_Area1SignNoEntry", "noentry", .40, .40, .0, 3)); add("SignVoltage", lambda: plate("SM_Area1SignVoltage", "voltage", .25, .25, .0, 4)); add("SignStaff", lambda: plate("SM_Area1SignStaff", "staff", .40, .14, .0, 5)); add("SignFire", lambda: plate("SM_Area1SignFire", "fire", .20, .20, .0, 6)); add("SignGas", lambda: plate("SM_Area1SignGas", "gas", .25, .25, .0, 7))

def build(asset):
    for n, f in BUILD: asset(f, n)
