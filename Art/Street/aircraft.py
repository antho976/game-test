"""The airliner in the tower, its engine in the street, and the broken skyline behind. The tower and the plane share one origin: the middle of the tower's foot."""
import math, random
import numpy as np, bpy, bmesh
from mathutils import Matrix, Vector
import kit, street_kit as k, houses, ground
from kit import rr
from street_kit import Set, Z0, BW, SH, noise, step, put, obj, cube, prism, boo, copy, drop, bisect, xf, PI, blob_outline
HOME, HIT = (230, 10, Z0), Vector((-9.4, -10.6, 70.0))                                    # where the tower stands; where the plane went in (its own space)

class Bulk:
    """Many plain faces, quickly."""
    def __init__(self): self.V, self.F, self.I, self.S = [], [], [], []
    def slot(self, s): return self.S.index(s) if s in self.S else (self.S.append(s), len(self.S) - 1)[1]
    def face(self, pts, s): n = len(self.V); self.V += [tuple(p) for p in pts]; self.F.append(tuple(range(n, n + len(pts)))); self.I.append(self.slot(s))
    def box(self, a, b, s, M=None):
        (x0, y0, z0), (x1, y1, z1) = [[f(p, q) for p, q in zip(a, b)] for f in (min, max)]
        for q in ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]): self.face([M @ Vector(p) for p in q] if M else q, s)
    def obj(self): return obj("bulk", self.V, self.F, self.S, self.I)

def tower(b, nx, ny, nz, gone, seed, lod=0, wall="StreetFar", dark="StreetFarDark", lit=(), glass=.25, tops=("StreetBreak",)):
    """A concrete tower of bays, what is left of it. gone(x, y, z) -> is this room missing (metres, the middle of the room)."""
    q = random.Random(seed); X, Y = nx * BW / 2, ny * BW / 2; occ = {}
    for i in range(nx):
        for j in range(ny):
            for l in range(nz):
                if not gone((i + .5) * BW - X, (j + .5) * BW - Y, (l + .5) * SH): occ[i, j, l] = 1
    keep, todo = set(c for c in occ if c[2] == 0), [(c, 0) for c in occ if c[2] == 0]                              # only what still stands on something
    while todo:
        (i, j, l), out = todo.pop()
        for c, o in (((i, j, l + 1), out), ((i + 1, j, l), out + 1), ((i - 1, j, l), out + 1), ((i, j + 1, l), out + 1), ((i, j - 1, l), out + 1)):
            if c in occ and c not in keep and o < 3: keep.add(c); todo.insert(0, (c, 0 if c[2] > l else o))
    occ = {c: 1 for c in occ if c in keep}
    h = BW / 2; n = 2 if lod else 1; ring = [(x, z) for x, z in rr(3.2, 1.45, .28, n, 0, 1.475)] if lod else kit.rect(-1.6, .75, 1.6, 2.2); N = len(ring); dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for (i, j, l) in occ:
        cx, cy, z = (i + .5) * BW - X, (j + .5) * BW - Y, l * SH
        for dx, dy in dirs:
            o = (i + dx, j + dy, l)
            if o in occ: continue
            t = (-dy, dx); P = lambda u, w, d=0.0: (cx + dx * (h + d) + t[0] * u, cy + dy * (h + d) + t[1] * u, z + w); env = 0 <= o[0] < nx and 0 <= o[1] < ny
            near = sum(1 for e in ((i, j, l + 1), (i, j, l - 1), (i + t[0], j + t[1], l), (i - t[0], j - t[1], l)) if e not in occ and 0 <= e[2] < nz and 0 <= e[0] < nx and 0 <= e[1] < ny)
            if not env and not (near and q.random() < .22 * near):                                                # still a facade
                out = [(-h, 0), (h, 0), (h, SH), (-h, SH)]; c4 = [2, 3, 0, 1]
                if lod:                                                                                      # corners of the window: upper right, upper left, lower left, lower right
                    G = [ring[a * (n + 1):(a + 1) * (n + 1)] for a in range(4)]; C = [(h, SH), (-h, SH), (-h, 0), (h, 0)]
                    for a in range(4):
                        g = G[a]
                        for m in range(n): b.face([P(*C[a]), P(*g[m + 1]), P(*g[m])][::-1], wall)
                        e = G[(a + 1) % 4]; b.face([P(*C[a]), P(*C[(a + 1) % 4]), P(*e[0]), P(*g[-1])], wall)
                else:
                    for a in range(4): b.face([P(*out[a]), P(*out[(a + 1) % 4]), P(*ring[(a + 1) % 4]), P(*ring[a])], wall)
                for a in range(N): b.face([P(*ring[a]), P(*ring[(a + 1) % N]), P(*ring[(a + 1) % N], -.35), P(*ring[a], -.35)], wall)
                r = q.random(); s = "Strip" if (i, j, l, dx, dy) in lit else ("StreetGlass" if r < glass else dark); b.face([P(u, w, -.35) for u, w in ring], s)
                if lod: b.face([P(.6, .78, -.30), P(.68, .78, -.30), P(.68, 2.18, -.30), P(.6, 2.18, -.30)], "StreetFrame")
                if lod and q.random() < .3: u = q.choice((-1.4, 1.3)); A = P(u - .4, .1, .0); B = P(u + .4, .65, .35); b.box(A, B, "StreetSignBone")
            else:                                                                                            # torn open: a room with no front
                d = q.uniform(1.6, 3.2); s = q.choice(("StreetRoom", "StreetPaperGreen", "StreetPaperOchre", "StreetRoom")) if lod else dark; c1, c2 = q.uniform(-.5, .4), q.uniform(-.5, .4)
                b.face([P(-h, 0, -d), P(h, 0, -d), P(h, SH, -d), P(-h, SH, -d)], s if lod else dark); b.face([P(-h, .02, c1), P(h, .02, c2), P(h, .02, -d), P(-h, .02, -d)], wall); b.face([P(-h, -.25, c1), P(-h, -.25, -d), P(h, -.25, -d), P(h, -.25, c2)], dark); b.face([P(-h, -.25, c1), P(h, -.25, c2), P(h, .02, c2), P(-h, .02, c1)], "StreetBreak" if lod else wall)
                for u in (-h, h): w = q.uniform(-1.4, 0); b.face([P(u, 0, w), P(u, 0, -d), P(u, SH, -d), P(u, SH, w * .5)], s if lod else wall); b.face([P(u, 0, w), P(u, SH, w * .5), P(u, SH, -d), P(u, 0, -d)], s if lod else wall)
            # the edge of every floor and the ribs between the bays
            if not env: b.face([P(-h, -.16, .10), P(h, -.16, .10), P(h, .06, .10), P(-h, .06, .10)], wall); b.face([P(-h, .06, .10), P(h, .06, .10), P(h, .06, 0), P(-h, .06, 0)], wall); b.face([P(-h, -.16, 0), P(h, -.16, 0), P(h, -.16, .10), P(-h, -.16, .10)], wall); [b.box(P(-h - .17, 0, 0), P(-h + .17, SH, .17), wall)]
        if (i, j, l + 1) not in occ: r0 = 0.0; b.face([(cx - h, cy - h, z + SH), (cx + h, cy - h, z + SH), (cx + h, cy + h, z + SH), (cx - h, cy + h, z + SH)], wall); (l < nz - 1 and q.random() < .35) and [b.box((cx + q.uniform(-h, h * .6), cy + q.uniform(-h, h * .6), z + SH), (cx + q.uniform(0, h), cy + q.uniform(0, h), z + SH + q.uniform(.3, 1.3)), "StreetBreak" if lod else wall) for _ in range(2)]
        if (i, j, l - 1) not in occ and l: b.face([(cx - h, cy - h, z - .2), (cx - h, cy + h, z - .2), (cx + h, cy + h, z - .2), (cx + h, cy - h, z - .2)], dark)
    return occ
def rags(a, b, occ, nx, ny, nz, seed, n, lod=1, zone=None):
    """Slabs and bars that hang from the torn edges."""
    q = random.Random(seed); X, Y = nx * BW / 2, ny * BW / 2; E = [(i, j, l, dx, dy) for (i, j, l) in occ for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (i + dx, j + dy, l) not in occ and 0 <= i + dx < nx and 0 <= j + dy < ny]
    if zone: E = [e for e in E if zone((e[0] + .5) * BW - X, (e[1] + .5) * BW - Y, e[2] * SH)] or E
    if not E: return
    for _ in range(n):
        i, j, l, dx, dy = q.choice(E); p = Vector(((i + .5 + dx * .5) * BW - X + abs(dy) * q.uniform(-2, 2), (j + .5 + dy * .5) * BW - Y + abs(dx) * q.uniform(-2, 2), l * SH)); w, L = q.uniform(.8, 3.2), q.uniform(.8, 2.6); M = Matrix.Translation(p) @ Matrix.Rotation(math.atan2(dy, dx), 4, "Z") @ Matrix.Rotation(math.radians(q.uniform(25, 100)), 4, "Y"); b.box((0, -w / 2, -.25), (L, w / 2, -.02), "StreetBreak" if lod else "StreetFar", M)
        if a is not None:
            for _ in range(q.randint(2, 5)): s = p + Vector((abs(dy), abs(dx), 0)) * q.uniform(-2, 2); d = Vector((dx, dy, 0)); L = q.uniform(.6, 3.5); a.tube([s, s + d * L * .4 + Vector((0, 0, -.1 * L)), s + d * L * .55 + Vector((q.uniform(-.2, .2), q.uniform(-.2, .2), -.8 * L))], .028, "StreetRust", seg=4, bend=.4, cap=False)
def tower_paint(soot=None, seed=0, run=1.0):
    def f(P, N, m, R, G):
        side = np.abs(N[:, 2]) < .5; s = np.clip(noise(P * (1, 1, .10), 1.5, 4, seed) * 1.5 + .28, 0, 1); g = np.where(side, s * .75 * run, .5) + np.clip(noise(P, 9, 3, seed + 3), 0, 1) * .5
        if soot is not None: g = np.maximum(g * .8, soot(P))
        return np.clip(noise(P, 5, 4, seed + 5) * 1.5, 0, 1), np.where(m == "StreetGlass", .3 + g * .4, np.clip(g, 0, 1))
    return f

# ---------------------------------------------------------------- the tower and the plane
def gone_plane(x, y, z):
    p = np.array([[x, y, z]]); n = float(noise(p, 7, 2, 3)[0]); d = Vector((x, y, z)) - HIT; a = Vector((.68, .66, -.13)).normalized(); t = d.dot(a); r = (d - a * t).length
    if -6 < t < 17 and r < 7.6 + n * 5 - max(0, t) * .16: return True                                        # the way it went
    if (Vector((x + 10, y + 11, (z - 79) * .55))).length < 5.5 + n * 3: return True                                  # what fell in above it
    top = 103 + x * .30 - y * .42 + n * 11; return z > top
def plane_tower():
    b = Bulk(); a = Set("SM_StreetPlaneTower"); occ = tower(b, 4, 5, 37, gone_plane, 5, 1); rags(a, b, occ, 4, 5, 37, 2, 70, zone=lambda x, y, z: (Vector((x, y, z)) - HIT).length < 17); rags(a, b, occ, 4, 5, 37, 3, 24, zone=lambda x, y, z: z > 88); o = b.obj(); a.ob(o, offset=False)
    def soot(P): d = P - np.array(HIT); n = noise(P, 5, 4, 8); up = np.clip(d[:, 2], 0, 60); r = np.hypot(d[:, 0] * .75, d[:, 1] * .75) / (8.5 + up * .12) + n * .75; return np.clip((1.45 - r) * 1.5, 0, 1) * np.clip(1.15 - np.maximum(d[:, 2] - 6, 0) / 30 + n * .5, 0, 1) * np.clip(1 + (d[:, 2] + 9) / 7, 0, 1)
    a.box((6, 4, 3), (2, 3, 37 * SH - 8), "StreetFar", bev=0); a.finish("mesh", tower_paint(soot, 4), ao=0, sharp=20, weld=1e-4)

def wing(root, tip, span, sweep, t=.11, dihedral=0.0, n=14, m=16, cut_=None, slot="StreetPlane", camber=.015):
    """An aerofoil from y = 0 to y = span; the leading edge at x = 0 of the root, x to the tail."""
    S = [(1 - math.cos(PI * i / m)) / 2 for i in range(m + 1)]; th = lambda c: 5 * t * (.2969 * math.sqrt(c) - .126 * c - .3516 * c * c + .2843 * c ** 3 - .1036 * c ** 4); up = [(c, th(c) + camber * 4 * c * (1 - c)) for c in S]; lo = [(c, -th(c) + camber * 4 * c * (1 - c)) for c in S]; prof = up + lo[-2:0:-1]; V, N = [], len(prof)
    for i in range(n + 1): u = i / n; c = root + (tip - root) * u; V += [(sweep * span * u + x * c, span * u, z * c + dihedral * span * u) for x, z in prof]
    F = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(n) for j in range(N)] + [tuple(range(N))[::-1], tuple(n * N + j for j in range(N))]; o = obj("wing", V, F, (slot,)); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o
def plane():
    """Tail, half the cabin and one wing. Space while it is built: x to the tail, z up, 0 where it meets the wall."""
    a = Set("SM_StreetPlane"); RF, q = 2.95, random.Random(3); P = Vector((-.68, -.66, .13)).normalized(); X = P; Yv = Vector((0, 0, 1)).cross(X).normalized(); Zv = X.cross(Yv); T = Matrix.Translation(HIT) @ Matrix(((X.x, Yv.x, Zv.x), (X.y, Yv.y, Zv.y), (X.z, Yv.z, Zv.z))).to_4x4() @ Matrix.Rotation(math.radians(-9), 4, "X")
    def ringat(s, e=0.0):
        t = np.clip((s - 13) / 20, 0, 1); r = RF * (1 - .86 * t ** 1.55) - e; return r, 1.75 * t ** 1.7
    def skin(e, slot, x0=-9, x1=33, st=.36, sg=72):
        S = np.linspace(x0 + e, x1 - e, int((x1 - x0) / st)); V = []
        for s in S: r, c = ringat(s, e); V += [(s, r * math.sin(2 * PI * j / sg), c + r * math.cos(2 * PI * j / sg)) for j in range(sg)]
        n = len(S); F = [(i * sg + j, i * sg + (j + 1) % sg, (i + 1) * sg + (j + 1) % sg, (i + 1) * sg + j) for i in range(n - 1) for j in range(sg)] + [tuple(range(sg))[::-1], tuple((n - 1) * sg + j for j in range(sg))]; o = obj("skin", V, F, (slot,)); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o
    f = skin(0, "StreetPlane"); boo(f, skin(.09, "StreetAlu", -12, 30, .8, 48))
    boo(f, cube((-14, -6, -6), (-4.5, 6, 6), "StreetAlu")); t1 = prism(blob_outline(-4.2, .2, 3.1, 4.2, 40, .45, 2), -6, 6, "y", "StreetAlu"); boo(f, t1)                                            # where it was torn off
    hole = [(1.2, -1.0), (2.1, .6), (1.6, 1.9), (3.0, 2.5), (4.4, 1.7), (5.9, 2.2), (6.6, .8), (8.0, .3), (7.2, -.8), (5.6, -.5), (4.6, -1.7), (2.9, -1.2)]; boo(f, prism(hole, -6, -.5, "y", "StreetAlu")) ; boo(f, prism([(x * .7 + 9, z * .6 - .6) for x, z in hole], .8, 6, "y", "StreetAlu"))
    w = None
    for s in np.arange(-.5, 21.5, .62):                                                                # cabin windows
        r, c = ringat(s)
        if r > 1.9: b_ = prism(rr(.27, .40, .12, 3, s, .55 + c * .6), -6, 6, "y", "StreetAlu"); boo(f, b_)
    for s in (10.2, 19.8):
        for sd in (-1, 1): d = prism(rr(1.0, 1.95, .16, 4, s, .25 + ringat(s)[1] * .6), *sorted((sd * .8, sd * 6)), "y", "StreetAlu"); d2 = prism(kit.rr(.96, 1.91, .15, 4, s, .25 + ringat(s)[1] * .6), *sorted((sd * .8, sd * 6)), "y", "StreetAlu"); p = boo(copy(f), d2, "INTERSECT"); boo(f, d); a.ob(p, T) if not (s < 11 and sd < 0) else drop(p)
    def colour(c, n, s):
        s = s.copy(); r = np.array([ringat(x)[1] for x in c[:, 0]]); z = c[:, 2] - r; pl = s == "StreetPlane"; s[pl & (z < -1.35)] = "StreetAlu"; s[pl & (z > -.55 - .10 * (c[:, 0] - 12).clip(0)) & (c[:, 0] > 22)] = "StreetPlaneBlue"; return s
    import wrecks; wrecks.retag(f, colour); fn = wrecks.hits([((-4, 0, 3.0), (.3, 0, -1), 1.5, 5.5), ((5, -2.9, -1.5), (0, 1, .4), .6, 3.0)], 6, .5); wrecks.wreck(f, fn); a.ob(f, T)
    for s in np.arange(-4, 13, .62):                                                                       # frames, stringers
        r, c = ringat(s, .16); pts = [(s, r * math.sin(t), c + r * math.cos(t)) for t in np.arange(40) / 40 * 2 * PI]; pts = [tuple(v) for v in fn(np.array(pts))]; a.tube([T @ Vector(p) for p in pts], .055, "StreetAlu", seg=4, closed=True)
    for t in np.arange(16) / 16 * 2 * PI: a.tube([T @ Vector(v) for v in fn(np.array([(s, (RF - .11) * math.sin(t), (RF - .11) * math.cos(t)) for s in np.linspace(-4 + q.uniform(-1.5, 1), 12.5, 12)]))], .03, "StreetAlu", seg=4)
    o = cube((-5, -2.55, -1.0), (14, 2.55, -.9), "StreetAlu", .8); boo(o, prism(blob_outline(-4.6, 0, 1.6, 3, 20, .5, 4), -3, 3, "z", "StreetAlu")); a.ob(o, T)
    for s in np.arange(-2, 13, .85):
        for y in (-2.05, -1.55, -.45, .05, .55, 1.6, 2.1):
            if q.random() < .18: continue
            M = T @ Matrix.Translation((s + q.gauss(0, .04), y, -.88)) @ Matrix.Rotation(q.gauss(0, .06), 4, "Y"); a.ob(cube((-.22, -.22, .30), (.22, .22, .44), "StreetPlaneBlue"), M); a.ob(cube((.16, -.22, .38), (.28, .22, 1.12), "StreetPlaneBlue"), M)
    for i in range(26): t = q.uniform(0, 2 * PI); s = -4.4 + q.uniform(-.8, .9); p = T @ Vector(fn(np.array([(s, RF * .93 * math.sin(t), RF * .93 * math.cos(t))]))[0]); d = T.to_3x3() @ Vector((-1, q.uniform(-.3, .3), q.uniform(-.6, .1))); a.tube([p, p + d * .8, p + d * 1.3 + Vector((0, 0, -q.uniform(.5, 2.4)))], .03, "StreetTrim", seg=4, bend=.3, cap=False)
    # Tail: fin, rudder, the two stabilisers (one lost its end), the hole of the small engine at the very end.
    fin = wing(8.2, 3.0, 9.8, .80, .10, n=18, slot="StreetPlaneBlue", camber=0); gap = prism([(6.0, -.2), (6.06, -.2), (6.06 + 4.55, 10), (6.0 + 4.55, 10)], -2, 2, "z", "StreetTrim"); V = T @ Matrix.Translation((21.0, 0, 2.55)) @ Matrix.Rotation(PI / 2, 4, "X"); boo(fin, gap); boo(fin, prism(blob_outline(10.6, 9.9, 1.0, .9, 20, .5, 3), -2, 2, "z", "StreetAlu", wob=.05)); a.ob(fin, V)
    for sd in (-1, 1):
        s_ = wing(5.4, 2.0, 8.6, .62, .10, .12, 12, slot="StreetPlane", camber=0)
        if sd < 0: boo(s_, prism([(0, 6.1), (3, 5.6), (5, 6.5), (7, 5.9), (9, 6.4), (9, 10), (0, 10)], -4, 4, "z", "StreetAlu", wob=.10, seed=2))
        M = T @ Matrix.Translation((26.4, sd * .45, 2.15)) @ (Matrix() if sd > 0 else Matrix.Scale(-1, 4, (0, 1, 0))) @ Matrix.Rotation(math.radians(3 if sd > 0 else -13), 4, "X"); V2 = k.verts(s_); k.setverts(s_, np.array([tuple(M @ Vector(v)) for v in V2])); b = bmesh.new(); b.from_mesh(s_.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(s_.data); b.free(); a.ob(s_)
    a.lathe([(.30, 0), (.40, -.02), (.40, .12), (.32, .14), (.30, -.5), (0, -.5)], "StreetAlu", T @ Vector((32.9, 0, ringat(33)[1])), tuple(math.degrees(v) for v in (T.to_3x3() @ Matrix.Rotation(PI / 2, 3, "Y")).to_euler()), 20)
    # The wing: it hangs down the front of the tower by its skin.
    w = wing(8.4, 2.3, 23, .42, .12, 0, 26, 20, slot="StreetPlane"); boo(w, prism([(-1, -1), (-1, .9), (1.5, .2), (3, 1.3), (4.6, .5), (6.4, 1.6), (8, .7), (10, 1.5), (10, -1)], -3, 3, "z", "StreetAlu", wob=.12, seed=4))
    for y0, y1 in ((2.6, 9.0), (9.15, 14.6), (15.0, 20.6)):                                                        # flaps and aileron stand apart
        A = lambda y, f_: (.42 * y + f_ * (8.4 - 6.1 * y / 23), y); P_ = [A(y0, .74), A(y0, 1.1), A(y1, 1.1), A(y1, .74)]; fl = boo(copy(w), prism(wrecks.inset(P_, .03), -3, 3, "z", "StreetAlu"), "INTERSECT"); boo(w, prism(P_, -3, 3, "z", "StreetAlu")); hinge = A((y0 + y1) / 2, .74); a_ = q.uniform(14, 34); L = Matrix.Translation((*hinge, 0)) @ Matrix.Rotation(math.atan(.42 - .74 * 6.1 / 23), 4, "Z").inverted() @ Matrix.Rotation(math.radians(a_), 4, "Y") @ Matrix.Rotation(math.atan(.42 - .74 * 6.1 / 23), 4, "Z") @ Matrix.Translation((-hinge[0] + .18, -hinge[1], 0)); k.setverts(fl, np.array([tuple(L @ Vector(v)) for v in k.verts(fl)])); w2 = fl; w2.name = "flap"; bits = globals().setdefault("_flaps", []); bits.append(fl)
    S_ = Vector((-.13, -.34, -.93)).normalized(); N_up = Vector((1, .12, .0)); N_up = (N_up - S_ * N_up.dot(S_)).normalized(); C_ = S_.cross(N_up); M = Matrix.Translation((-11.6, -8.6, 66.0)) @ Matrix(((C_.x, S_.x, N_up.x), (C_.y, S_.y, N_up.y), (C_.z, S_.z, N_up.z))).to_4x4()      # the span goes down and out past the corner, flat side to the street
    wrecks.retag(w, lambda c, n, s: np.where((s == "StreetPlane") & (c[:, 0] - .42 * c[:, 1] < .06 * (8.4 - 6.1 * c[:, 1] / 23)), "StreetAlu", s)); fw = lambda V: np.column_stack([V[:, 0], V[:, 1], V[:, 2] + .012 * np.clip(V[:, 1] - 11, 0, 99) ** 2 + .05 * np.sin(V[:, 1] * 1.7 + V[:, 0])])
    for o in [w] + globals().pop("_flaps"): bisect(o, .6, "xy"); wrecks.wreck(o, fw); a.ob(o, M)
    for x in (1.6, 3.4, 5.2): a.tube([M @ Vector((x, 1.2, 0)), M @ Vector((x + .1, -1.0, .15)), M @ Vector((x, -2.6, 1.4))], .10, "StreetAlu", seg=6, bend=.6)
    for i in range(14): x = q.uniform(1, 7); p = M @ Vector((x, 1.0, q.uniform(-.3, .3))); a.tube([p, p + Vector((-.5, q.uniform(-.4, .4), 1.2)), p + Vector((q.uniform(.5, 1.5), q.uniform(-.8, .8), q.uniform(1.8, 4)))], .035, "StreetTrim", seg=4, bend=.5, cap=False)
    py = cube((1.2, 6.4, -1.3), (6.6, 6.9, -.2), "StreetAlu", .5); a.ob(py, M)
    Ti = T.inverted(); Mi = np.array(Ti)
    def paint(P, N, m, R, G):
        Q = np.column_stack([P, np.ones(len(P))]) @ Mi.T; inf = np.clip((6 - Q[:, 0]) / 12 + noise(P, 2.5, 4, 4) * .9, 0, 1) * (np.abs(Q[:, 1]) < 5) * (np.abs(Q[:, 2]) < 5); run = np.clip(noise(P * (1, 1, .16), .8, 4, 2) * 1.2 + .15, 0, 1); pan = np.maximum(np.clip(1 - np.abs((Q[:, 0] / 2.48) % 1 - .0) * 60, 0, 1), 0) * .4
        return np.clip(noise(P, 1.6, 4, 7) * 1.6 + R * .4, 0, 1), np.clip(np.maximum(run * .55 + G * .3 + pan, inf), 0, 1)
    a.finish("mesh", paint, ao=1.2, sharp=30)

def engine():
    """Came down by itself. Axis along x, the fan at +x; origin on the ground under its middle."""
    a = Set("SM_StreetEngine"); q = random.Random(7); R = 1.62; A = (0, 90, 0); z0 = 1.38; T = xf((0, 0, z0), (0, 6, 0)); n0 = len(a.bm.verts)
    import wrecks; fn = wrecks.hits([((1.2, .3, -1.6), (-.1, 0, 1), .55, 1.7), ((2.4, -1.2, .8), (-.6, .7, -.2), .35, 1.2), ((-1.8, 0, 1.6), (0, 0, -1), .30, 1.2)], 5, .6)
    def lath(prof, slot, seg=72, cuts=()):
        """prof: (x, r), closed ring of metal."""
        N = len(prof); V = [(x, r * math.cos(2 * PI * j / seg), r * math.sin(2 * PI * j / seg)) for x, r in prof for j in range(seg)]; F = [(i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % N) * seg + (j + 1) % seg, ((i + 1) % N) * seg + j) for i in range(N) for j in range(seg)]; o = obj("l", V, F, (slot,)); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if b.calc_volume() < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        b.to_mesh(o.data); b.free()
        for c in cuts: boo(o, c)
        bisect(o, .16, "x"); return o
    lip = lath([(2.18, R - .02), (2.36, R - .10), (2.42, R - .20), (2.36, R - .31), (2.18, R - .37), (2.18, R - .33), (2.30, R - .22), (2.18, R - .06)], "StreetAlu"); wrecks.wreck(lip, fn); a.ob(lip, T)
    split = prism([(1.9, .3), (2.5, -.4), (1.2, -.5), (.2, .25), (-.8, -.15), (-1.0, .7), (-.1, 1.0), (.3, 2.2), (1.2, 2.2), (1.1, 1.0)], -3, -.3, "y", "StreetAlu", wob=.04, seed=3)
    cowl = lath([(2.17, R - .015), (1.6, R + .01), (.6, R), (-.45, R - .10), (-.45, R - .14), (.6, R - .05), (1.6, R - .05), (2.17, R - .06)], "StreetPlane", cuts=[split]); wrecks.wreck(cowl, fn); a.ob(cowl, T)
    back = lath([(-.50, R - .11), (-1.4, R - .30), (-1.9, R - .46), (-1.9, R - .49), (-1.4, R - .34), (-.50, R - .15)], "StreetPlaneBlue", cuts=[prism(blob_outline(-1.2, .9, .8, .7, 26, .5, 6), -3, 0, "y", "StreetAlu", wob=.04)]); wrecks.wreck(back, fn); a.ob(back, T)
    inner = lath([(2.17, R - .37), (1.5, R - .32), (.9, R - .30), (.3, R - .34), (.3, R - .31), (.9, R - .27), (1.5, R - .29), (2.17, R - .34)], "StreetTrim"); wrecks.wreck(inner, fn); a.ob(inner, T); core = lath([(1.35, .52), (.8, .62), (-.2, .78), (-1.6, .70), (-2.5, .52), (-2.5, .48), (-1.6, .64), (-.2, .70), (.8, .55), (1.35, .45)], "StreetBurntSteel"); wrecks.wreck(core, fn); a.ob(core, T)
    a.lathe([(0, 0), (.10, -.02), (.26, -.16), (.40, -.42), (.46, -.60), (0, -.60)][::-1], "StreetTrim", T @ Vector((2.02, 0, 0)), tuple(math.degrees(v) for v in (T.to_3x3() @ Matrix.Rotation(PI / 2, 3, "Y")).to_euler()), 36); a.lathe([(0, 0), (.14, .05), (.42, .9), (.44, 1.0), (0, 1.0)], "StreetBurntSteel", T @ Vector((-3.25, 0, 0)), tuple(math.degrees(v) for v in (T.to_3x3() @ Matrix.Rotation(PI / 2, 3, "Y")).to_euler()), 32)
    for i in range(24):                                                                                  # the fan: broad twisted blades, some snapped, all bent one way
        t = i / 24 * 2 * PI; br = q.choice((1, 1, 1, 1, .55, .75, .35)) if 8 < i < 19 else 1; L = []
        for u in np.linspace(0, br, 8): r = .42 + (R - .36 - .42) * u; tw = math.radians(18 + 44 * u); c = .30 + .16 * math.sin(u * 2.6); lean = .16 * u * u * (1 + (br < 1) * 1.2); th = .016; L.append([tuple(T @ (Matrix.Rotation(t + lean, 3, "X") @ Vector((1.62 + dx * math.cos(tw) - .05 * u + dy * math.sin(tw), dx * math.sin(tw) - dy * math.cos(tw), r)))) for dx, dy in ((-c / 2, 0), (-c * .2, th), (c * .2, th), (c / 2, 0), (c * .2, -th), (-c * .2, -th))])
        V0 = len(a.bm.verts); a.loft(L, "StreetAlu")
    for i in range(30): t = i / 30 * 2 * PI; L = [[tuple(T @ (Matrix.Rotation(t, 3, "X") @ Vector((.55 + dx, dy, r)))) for dx, dy in ((-.14, -.02), (-.14, .0), (.14, .02), (.14, .0))] for r in (.62, R - .33)]; a.loft(L, "StreetTrim")
    for s, r in ((-.1, .86), (-.6, .84), (-1.3, .80)): a.tube([T @ Vector((s, r * math.cos(t), r * math.sin(t))) for t in np.arange(36) / 36 * 6.2832], .03, "StreetRust", seg=6, closed=True)
    for i in range(26): t = q.uniform(0, 6.28); x = q.uniform(-1.4, .6); L_ = q.uniform(.5, 1.6); r = q.uniform(.82, .98); a.tube([T @ Vector((x + L_ * j / 5, (r + .03 * (j % 2)) * math.cos(t + .14 * j * q.choice((0, 1))), (r + .03 * (j % 2)) * math.sin(t + .14 * j))) for j in range(6)], q.choice((.014, .022, .035)), q.choice(("StreetRust", "Steel", "StreetTrim", "StreetBurntSteel")), seg=7, bend=.08)
    for i in range(7): t = q.uniform(0, 6.28); a.box((q.uniform(.25, .5), q.uniform(.15, .3), q.uniform(.15, .25)), T @ Vector((q.uniform(-1.2, .4), .95 * math.cos(t), .95 * math.sin(t))), q.choice(("StreetAlu", "StreetBurntSteel", "StreetTrim")), bev=.02, rot=(math.degrees(t), 0, 0))
    o = cube((-2.3, -.16, 1.25), (1.0, .16, 2.35), "StreetPlane", .16); boo(o, prism([(-3, 1.9), (-1.7, 2.1), (-1.1, 1.75), (-.3, 2.15), (.4, 1.8), (1.3, 1.5), (1.3, 3), (-3, 3)], -1, 1, "y", "StreetAlu", wob=.05, seed=8)); a.ob(o, T @ Matrix.Rotation(math.radians(-35), 4, "X")); [a.tube([T @ (Matrix.Rotation(math.radians(-35), 3, "X") @ Vector(p)) for p in ((x, y, 1.6), (x + .1, y, 2.2), (x - .3, y + .3, 2.2 + q.uniform(.1, .6)))], .02, "StreetTrim", seg=6, bend=.15) for x in (-1.6, -.9, .1) for y in (-.06, .06)]
    for i in range(34): an, r = q.uniform(0, 6.28), q.uniform(1.4, 2.9); s = q.uniform(.08, .42); a.ob(k.chunk((s, s * .9, s * .5), q.randrange(999), face="StreetAsphalt", cell=max(.05, s * .3)), xf((r * math.cos(an) * 1.2, r * math.sin(an), s * .12), (q.uniform(-30, 30), q.uniform(-30, 30), q.uniform(0, 360))))
    g = np.linspace(-1, 1, 44); X, Y = np.meshgrid(g * 4.0, g * 3.2); P = np.column_stack([X.ravel(), Y.ravel()]); r = np.hypot(P[:, 0] / 3.3, P[:, 1] / 2.5) + noise(P, 1.1, 3, 4) * .35; z = .42 * np.exp(-((r - .82) / .20) ** 2) * (1 + noise(P, 1.0, 2, 5) * .7 + noise(P, .32, 2, 15) * .25) - .07 - .30 * np.clip(r - 1.05, 0, 1); n_ = 44; o = obj("g", np.column_stack([P, z]), [(j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i) for j in range(n_ - 1) for i in range(n_ - 1)], ("StreetDebris",)); a.ob(o)
    a.hull((4.6, 2.9, 2.6), (-.1, 0, 1.4), (0, 6, 0))
    a.finish("boxes", lambda P, N, m, R_, G: (np.clip(R_ * .4 + noise(P, .5, 4, 2) * 1.5 + .05, 0, 1), np.clip(G * .6 + np.clip(-.3 - P[:, 0] + noise(P, .6, 4, 3) * 1.5, 0, 1) * .75 * np.isin(m, ("StreetPlane", "StreetPlaneBlue", "StreetAlu")) + np.clip(noise(P, .4, 3, 6), 0, .5), 0, 1)), ao=.35, sharp=35)

# ---------------------------------------------------------------- the skyline
def lean(o, deg, ax="Y", z0=0.0): V = k.verts(o); M = np.array(Matrix.Rotation(math.radians(deg), 3, ax)); hi = V[:, 2] > z0; V[hi] = (V[hi] - (0, 0, z0)) @ M.T + (0, 0, z0); k.setverts(o, V); return o
def far(name, nx, ny, nz, gone, seed, tilt=0, ax="Y", lit=(), hang=24, mast=True, split=None):
    b = Bulk(); a = Set(name); occ = tower(b, nx, ny, nz, gone, seed, 0, lit=lit); rags(None, b, occ, nx, ny, nz, seed, hang, 0); o = b.obj()
    if split: V = k.verts(o); z, dg, sh = split; M = np.array(Matrix.Rotation(math.radians(dg), 3, "Y")); hi = V[:, 2] > z + V[:, 0] * .5; V[hi] = (V[hi] - (0, 0, z)) @ M.T + (sh, 0, z - abs(sh) * .5); k.setverts(o, V)
    if tilt: lean(o, tilt, ax)
    a.ob(o, offset=False); q = random.Random(seed)
    for i in range(22): t = q.uniform(0, 6.28); r = q.uniform(.8, 1.5); s = q.uniform(1.5, 5); a.ob(k.chunk((s, s * .8, s * .5), q.randrange(999), "StreetFar", "StreetFar", cell=s * .6), xf((nx * BW / 2 * r * math.cos(t), ny * BW / 2 * r * math.sin(t), s * .1), (q.uniform(-30, 30), q.uniform(-30, 30), q.uniform(0, 360))))
    a.finish("none", tower_paint(None, seed), ao=0, sharp=20, weld=1e-4)
N_ = lambda x, y, z, s, seed: float(noise([[x, y, z]], s, 3, seed)[0])
FAR = {
    "FarA": (4, 4, 34, lambda x, y, z: z > 78 + x * 1.5 + N_(x, y, z, 9, 1) * 22, 1, 0, "Y"),                                          # top torn off at a slant
    "FarB": (3, 5, 26, lambda x, y, z: z > 70 + N_(x, y, z, 9, 2) * 18 or (y > 2 and z > 38 + N_(x, y, z, 8, 3) * 16), 2, 7, "Y"),                # leaning, a shoulder gone
    "FarC": (5, 3, 40, lambda x, y, z: z > 110 + N_(x, y, z, 9, 4) * 16 or math.hypot(x - 7, (z - 62) * .7) < 9 + N_(x, y, z, 8, 5) * 8, 3, 0, "Y"),            # bitten in the side
    "FarD": (4, 3, 18, lambda x, y, z: z > 14 + abs(x - 3) * 3.4 + N_(x, y, z, 7, 6) * 24, 4, -4, "Y"),                                              # a shell: two walls
    "FarE": (3, 3, 30, lambda x, y, z: z > 84 + N_(x, y, z, 9, 7) * 12, 5, 13, "X"),                                                              # about to fall
    "FarF": (6, 3, 22, lambda x, y, z: z > 58 + N_(x, y, z, 10, 8) * 20 or abs(x - 2) < 4 + N_(x, y, z, 7, 9) * 6 and z > 12, 6, 0, "Y"),                # cut through the middle
    "FarG": (4, 4, 30, lambda x, y, z: z > 82 + N_(x, y, z, 8, 10) * 14, 7, 0, "Y"),                                                              # broken at the waist, see split
}
LIT = {"FarC": [(0, 2, 19, 0, 1), (0, 1, 11, -1, 0), (0, 0, 24, -1, 0)], "FarF": [(0, 1, 9, -1, 0)]}
#        name, x, y, yaw, scale
SKY = [("FarB", 150, 62, 20, .95), ("FarD", 138, -44, -35, 1.0), ("FarF", 172, -66, 70, .9), ("FarA", 185, 74, 10, .95), ("FarD", 205, 48, 120, 1.1), ("FarF", 128, 44, 80, .8),
       ("FarG", 262, -92, 25, 1.0), ("FarE", 300, 66, -20, 1.0), ("FarC", 285, 112, 40, 1.0), ("FarB", 330, -46, 200, 1.1), ("FarA", 345, -120, 60, 1.1), ("FarD", 320, 30, 10, 1.3), ("FarG", 372, 98, 160, 1.0), ("FarF", 290, -150, 30, 1.1),
       ("FarC", 455, 58, 90, 1.15), ("FarE", 470, -60, 150, 1.2), ("FarA", 520, 20, 200, 1.2), ("FarC", 540, -120, 10, 1.2), ("FarB", 500, 150, 80, 1.3), ("FarG", 590, 75, 45, 1.3), ("FarF", 600, -30, 100, 1.4), ("FarE", 570, -190, 30, 1.3)]

def build(asset):
    for f, n in ((plane_tower, "PlaneTower"), (plane, "Plane"), (engine, "Engine")): asset(f, "SM_Street" + n)
    for n, v in FAR.items(): asset(lambda n=n, v=v: far("SM_Street" + n, *v, lit=LIT.get(n, ()), split=(44, 9, 2.0) if n == "FarG" else None), "SM_Street" + n)

def fallen():
    """The tower across the street: real bays, laid on their side in three pieces. Up is now towards +y, its front looks back at you."""
    q = random.Random(9); kinds = "adcwouabcdtsrev"; names = []
    R = Matrix(((0, -1, 0), (0, 0, 1), (-1, 0, 0))).to_4x4()                                  # bay x -> down, out -> back to the player, up -> +y
    def piece(y0, rows, top, x, yaw, roll, pitch, seed, cols=3):
        P = Matrix.Translation((x, y0, top)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(pitch), 4, "X"); q = random.Random(seed)
        def lay(n, M): e = M.to_euler("XYZ"); put("SM_Street" + n, tuple(M.translation), rot=[round(math.degrees(v), 3) for v in e])
        for j in range(rows):
            for i in range(cols):
                c = q.choice("aacbdwc" if 0 < j < rows - 1 else "rvru"); lay(houses.KIND[c], P @ Matrix.Translation((0, j * SH, -(i + .5) * BW)) @ R); lay("BayBack", P @ Matrix.Translation((0, j * SH, -(i + .5) * BW)) @ R)
            lay("GableA" if j % 3 else "GableC", P @ Matrix.Translation((houses.BACK, j * SH, 0)) @ R @ Matrix.Rotation(PI, 4, "Z"))
    piece(-8.6, 4, 20.0, 86.2, -7, 6, -13, 1); piece(4.2, 5, 15.0, 87.6, 9, -9, -6, 2); piece(20.4, 5, 11.6, 85.8, -12, 12, -11, 3)
def place():
    put("SM_StreetPlaneTower", HOME); put("SM_StreetPlane", HOME); put("SM_StreetEngine", (66.2, -1.15, ground.at(66.2, -1.15) - .02), 152)
    for n, x, y, yaw, s in SKY: put("SM_Street" + n, (x, y, Z0 - .5), yaw, scale=s, collision=False)
    fallen()
