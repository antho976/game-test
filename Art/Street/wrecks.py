"""Cars, a bus and a truck of a near future nobody got to use for long. x forward, y to the left, z up, standing on z = 0.
A body is a closed skin drawn from a few curves; doors, lids, lamps and glass are then cut out of it, so every gap is a real gap and follows the shape. Last of all it is wrecked."""
import math, random
import numpy as np, bpy, bmesh
from mathutils import Matrix, Vector
import kit, street_kit as k, ground
from kit import rr
from street_kit import Set, Z0, noise, step, put, obj, cube, prism, boo, copy, drop, bisect, xf, PI

def curve(P, soft=.10):
    """A soft line through points, as a function."""
    P = sorted(P); x = np.array([p[0] for p in P]); y = np.array([p[1] for p in P]); g = np.linspace(x[0] - .5, x[-1] + .5, 900); v = np.interp(g, x, y); v[g < x[0]] = y[0] + (g[g < x[0]] - x[0]) * (y[1] - y[0]) / (x[1] - x[0]); v[g > x[-1]] = y[-1] + (g[g > x[-1]] - x[-1]) * (y[-1] - y[-2]) / (x[-1] - x[-2])
    s = soft / (g[1] - g[0]); n = int(s * 3); w = np.exp(-.5 * (np.arange(-n, n + 1) / s) ** 2); w /= w.sum(); u = np.convolve(np.pad(v, n, mode="edge"), w, "valid"); return lambda q: np.interp(q, g, u)
def inset(P, d):
    """Moves an outline inwards."""
    A = np.array(P, float); ar = np.sum(A[:, 0] * np.roll(A[:, 1], -1) - np.roll(A[:, 0], -1) * A[:, 1]); A = A if ar > 0 else A[::-1]; a, b = A - np.roll(A, 1, 0), np.roll(A, -1, 0) - A
    na, nb = [np.column_stack([-v[:, 1], v[:, 0]]) / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None] for v in (a, b)]; m = na + nb; m /= np.maximum((m * na).sum(1), .35)[:, None]; return [tuple(p) for p in A + m * d]
def soften(P, r=.05, n=4):
    """Rounds the corners of an outline."""
    out = []
    for i, c in enumerate(P):
        a, b = np.array(P[i - 1], float), np.array(P[(i + 1) % len(P)], float); c = np.array(c, float); u, v = a - c, b - c; l = min(r, np.linalg.norm(u) * .45, np.linalg.norm(v) * .45); s, e = c + u / np.linalg.norm(u) * l, c + v / np.linalg.norm(v) * l
        out += [tuple(s * (1 - t) ** 2 + c * 2 * t * (1 - t) + e * t * t) for t in [j / n for j in range(n + 1)]]
    return out

class Body:
    def __init__(self, L, W, top, belt, wide, roof, low=.20, r=.30, dx=.05, crown=.05, boxy=False):
        self.L, self.W, self.r, self.dx, self.boxy = L, W, r, dx, boxy; self.top, self.belt, self.wide, self.roof, self.low, self.crown = curve(top), curve(belt), curve(wide), curve(roof), (low if callable(low) else (lambda x, c=low: np.full(np.shape(x), c, float))), crown
    def section(self, x, e=0.0):
        """Half the outline at x, from the middle of the floor up to the middle of the roof. e: how far inside the skin."""
        h = self.L / 2; t = np.clip((abs(x) - (h - self.r)) / self.r, 0, 1); d = self.r * (1 - math.sqrt(max(0, 1 - t * t))); w = float(self.wide(x)) * self.W / 2 - d - e; zb = float(self.low(x)) + d * .55 + e; zt = float(self.top(x)) - d * .75 - e; ze = min(float(self.belt(x)) - d * .6, zt - .02); g = max(zt - ze, .015); wr = min(float(self.roof(x)) * self.W / 2 - d - e, w - .06); c = min(.09, g * .45); s = self.crown
        if self.boxy: K = [(0, zb), (w * .5, zb), (w - .10, zb), (w - .02, zb + .06), (w, zb + .3), (w, (zb + ze) / 2), (w, ze), (w - .004, ze + .02), (w - .012, ze + g * .5), (w - .03, zt - c * 1.6), (w - .07, zt - c * .8), (w - .16, zt - .02), (w * .5, zt + s * .6), (0, zt + s)]
        else: K = [(0, zb), (w * .55, zb), (w - .13, zb), (w - .045, zb + .055), (w - .012, zb + .20), (w, zb + (ze - zb) * .55), (w - .012, ze - .10), (w - .022, ze - .02), (w - .055, ze + .012), ((w - .06 + wr) / 2 + .018, ze + g * .5), (wr, zt - c), (wr - .045, zt - c * .42), (wr - .13, zt - .008), (0, zt + s)]
        n = (2, 2, 2, 2, 4, 4, 2, 2, 5, 5, 2, 2, 6); P = []
        for i, m in enumerate(n):
            p0, p1, p2, p3 = [np.array(K[max(0, min(len(K) - 1, j))]) for j in (i - 1, i, i + 1, i + 2)]
            for j in range(m):
                u = j / m
                if i in (0, 1, 2, 7) or (i in (8, 9) and g < .1): q = p1 + (p2 - p1) * u
                else: a, b = (p2 - p0) * .5, (p3 - p1) * .5; l = np.linalg.norm(p2 - p1); a, b = a * min(1, l / max(np.linalg.norm(a), 1e-6)), b * min(1, l / max(np.linalg.norm(b), 1e-6)); q = (2 * u ** 3 - 3 * u * u + 1) * p1 + (u ** 3 - 2 * u * u + u) * a + (-2 * u ** 3 + 3 * u * u) * p2 + (u ** 3 - u * u) * b
                P.append((max(0.0, float(q[0])), float(q[1])))
        return P + [K[-1]]
    def solid(self, e=0.0, slot="StreetCarTeal", dx=None):
        dx = dx or self.dx; h = self.L / 2 - e; m = np.arange(0, int(self.r / dx * 2.4) + 1); end = h - self.r + self.r * np.sin(np.linspace(0, PI / 2 * .985, len(m))); n = round(2 * (h - self.r) / dx); X = np.concatenate([-end[::-1], np.linspace(-(h - self.r), h - self.r, n + 1)[1:-1], end]); S = []
        for x in X: s = self.section(x * (self.L / 2) / h if abs(x) > h - self.r else x, e); S.append([(x, y, z) for y, z in s] + [(x, -y, z) for y, z in s[-2:0:-1]])
        N = len(S[0]); V = np.array(S).reshape(-1, 3); F = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(len(X) - 1) for j in range(N)]
        for i, flip in ((0, 1), (len(X) - 1, 0)):                                               # nose and tail: rows across, so they can crumple too
            M = len(self.section(0)); ri = lambda j: i * N + j % N
            for j in range(M - 1):
                a, b, c, d = ri(j), ri(j + 1), ri(N - j - 1), ri(N - j); q = [v for v in dict.fromkeys((a, b, c, d))]
                if len(q) > 2: F.append(tuple(q if flip == 0 else q[::-1]))
        o = obj("body", V, F, (slot,)); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); bmesh.ops.dissolve_degenerate(b, dist=1e-5, edges=b.edges)
        if b.calc_volume() < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        b.to_mesh(o.data); b.free(); return o
    def y(self, x, z):
        """Where the side is at (x, z)."""
        s = self.section(x); up = [(b, a) for a, b in s if a > .3 * self.W / 2]; up.sort(); return float(np.interp(z, [p[0] for p in up], [p[1] for p in up]))

def cut(a, b): return boo(a, b)
def common(a, b): return boo(a, b, "INTERSECT")
def side(poly, s, y0=.25, y1=1.6): return prism(poly, *(sorted((s * y0, s * y1))), "y", "StreetTrim")
def retag(o, fn):
    """fn(centres, normals, slots) -> slots. Gives faces another material by where they are."""
    b = o.data; n = len(b.polygons); C, N = np.empty(n * 3), np.empty(n * 3); b.polygons.foreach_get("center", C); b.polygons.foreach_get("normal", N); i = np.empty(n, int); b.polygons.foreach_get("material_index", i); names = np.array([m.name for m in b.materials], dtype=object); s = fn(C.reshape(-1, 3), N.reshape(-1, 3), names[i]); u = list(dict.fromkeys(s)); b.materials.clear(); [b.materials.append(k.mat(x)) for x in u]; b.polygons.foreach_set("material_index", [u.index(x) for x in s]); b.update(); return o

# ---------------------------------------------------------------- wheels and what is inside
def wheel(a, at, s, r=.33, w=.215, flat=0.0, tyre=True, rim="StreetAlu", steer=0.0, spokes=5, lie=False, seed=0):
    """s: +1 the outside looks to +y. flat: how far the rubber has sunk."""
    M = xf(at, (0, 0, steer)) @ (Matrix() if s > 0 else Matrix.Rotation(PI, 4, "Z")); n0 = len(a.bm.verts); R = r * .64; q = random.Random(seed)
    T = lambda o: o
    if tyre:
        tr = [(R, -w * .40), (R + .012, -w * .47), (r * .84, -w * .52), (r * .95, -w * .48), (r * .985, -w * .40)] + [p for i in range(4) for p in ((r, -w * .36 + i * w * .19), (r, -w * .36 + i * w * .19 + w * .13), (r - .009, -w * .36 + i * w * .19 + w * .135), (r - .009, -w * .36 + i * w * .19 + w * .185))][:-2] + [(r * .985, w * .40), (r * .95, w * .48), (r * .84, w * .52), (R + .012, w * .47), (R, w * .40)]
        a.lathe(tr, "Rubber", seg=44, rot=(-90, 0, 0))
    a.lathe([(R - .02, -w * .36), (R + .008, -w * .42), (R + .010, -w * .36), (R - .012, -w * .30), (R - .03, 0), (R - .012, w * .30), (R + .010, w * .36), (R + .008, w * .43), (R - .012, w * .40), (R - .026, w * .28), (R - .045, 0), (R - .03, -w * .30)], rim, seg=40, rot=(-90, 0, 0)); a.lathe([(0, -.03), (.075, -.03), (.08, .04), (.062, .058), (.028, .062), (.027, .05), (0, .05)], rim, seg=20, rot=(-90, 0, 0)); a.lathe([(0, -.05), (.14, -.05), (.14, -.035), (0, -.035)], "StreetRust", seg=24, rot=(-90, 0, 0))
    for i in range(spokes):
        t = i / spokes * 2 * PI; c, sn = math.cos(t), math.sin(t); L = [[(c * u - sn * v, y, sn * u + c * v) for v, y in ((-h, .055 - dp), (h, .055 - dp), (h * .7, .055), (-h * .7, .055))] for u, h, dp in ((.05, .032, .03), (R * .55, .026, .026), (R - .025, .038, .03))]; a.loft(L, rim)
        a.lathe([(.008, 0), (.008, .012), (0, .012)], "StreetRust", (.047 * math.cos(t + .6), .058, .047 * math.sin(t + .6)), (-90, 0, 0), 6)
    a.bm.verts.ensure_lookup_table(); V = a.bm.verts[n0:]
    for v in V:
        if flat and tyre and v.co.z < -r + flat * 1.0 and math.hypot(v.co.x, v.co.z) > R * 1.02: d = -r + flat - v.co.z; v.co.z = -r + flat + d * .02 * 0; v.co.y *= 1 + d * 4.5; v.co.x *= 1 + d * .6
        if lie: v.co = v.co
    bmesh.ops.transform(a.bm, matrix=M, verts=V)

def seat(a, at, yaw=0, burnt=False, w=.50, slot="StreetSeat"):
    M = xf(at, (0, 0, yaw))
    if burnt:                                                                              # springs and tubes
        for x, z in ((.25, .18), (-.22, .18)): a.tube([M @ Vector((x, -w / 2, z)), M @ Vector((x, w / 2, z))], .012, "StreetBurntSteel", seg=6)
        a.tube([M @ Vector(p) for p in ((.27, -w / 2, .17), (-.22, -w / 2, .17), (-.36, -w / 2, .74), (-.36, w / 2, .74), (-.22, w / 2, .17), (.27, w / 2, .17))], .013, "StreetBurntSteel", seg=8, bend=.08)
        for i in range(7): y = -w / 2 + .05 + i * (w - .1) / 6; a.tube([M @ Vector((.25, y, .19)), M @ Vector((.0, y, .16 + .02 * (i % 2))), M @ Vector((-.22, y, .19)), M @ Vector((-.30, y, .46)), M @ Vector((-.36, y, .74))], .004, "StreetBurntSteel", seg=4)
        return
    P = lambda h, d, t, ww: [(y, z) for y, z in rr(ww, t, t * .35, 3)]
    L = [[M @ Vector((x, y, .16 + z + lift)) for y, z in rr(w * s, t, t * .4, 3)] for x, t, s, lift in ((-.24, .12, .8, .02), (-.15, .16, 1, .0), (.12, .16, 1, .02), (.24, .15, .98, .03), (.29, .08, .85, .02))]; a.loft(L, slot)
    L = [[M @ Vector((-.22 - .27 * h + t_, y, .18 + h * .62)) for y, t_ in rr(w * s, t, t * .4, 3)] for h, t, s in ((0, .12, .9), (.15, .15, 1), (.6, .13, .96), (.93, .10, .82), (1.0, .06, .7))]; a.loft(L, slot)
    L = [[M @ Vector((-.50 - .05 * h + t_, y, .83 + h * .17)) for y, t_ in rr(.27 * s, .08 * s, .03, 3)] for h, s in ((0, .8), (.3, 1), (.8, 1), (1, .7))]; a.loft(L, slot); [a.tube([M @ Vector((-.49, y, .76)), M @ Vector((-.50, y, .86))], .007, "Steel", seg=6) for y in (-.07, .07)]
def cabin(a, b, xd, seats, zf=.30, drv=1, burnt=False):
    """Dashboard, wheel, seats. xd: x of the dashboard."""
    w = b.W / 2 - .12; sl = "StreetBurntSteel" if burnt else "StreetTrim"; ze = float(b.belt(xd))
    L = [[(xd + x, y, ze + z) for x, z in ((.30, -.02), (.10, .03), (-.12, .0), (-.17, -.10), (-.10, -.24), (.28, -.30))] for y in np.linspace(-w, w, 9)]; a.loft(L, sl, cap=(True, True))
    if not burnt: a.box((.02, .62, .13), (xd - .15, .0, ze + .045), "BlackGlass", bev=.006, rot=(0, -12, 0)); a.span((xd - .9, -.11, zf), (xd - .05, .11, zf + .28), sl, bev=.03)
    c = Vector((xd - .36, drv * w * .5, ze - .02)); M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-64), 4, "Y"); a.tube([M @ Vector((.175 * math.cos(t), .175 * math.sin(t), 0)) for t in np.arange(26) / 26 * 2 * PI], .013, sl, seg=8, closed=True); [a.tube([M @ Vector((0, 0, -.03)), M @ Vector((.17 * math.cos(t), .17 * math.sin(t), 0))], .011, sl, seg=6) for t in (0, PI / 2, PI, -PI / 2)[1:]]; a.tube([M @ Vector((0, 0, .0)), M @ Vector((0, 0, -.25))], .025, sl, seg=8); a.lathe([(0, .022), (.05, .018), (.06, -.02), (0, -.03)], sl, c, (0, -64, 0), 16)
    for x, y in seats: seat(a, (x, y, zf - .06), burnt=burnt)

# ---------------------------------------------------------------- wrecking
def hits(H, seed=0, fold=1.0):
    """H: [(point, direction of the push, depth, reach)]. Metal gives way in folds."""
    def f(V):
        V = np.array(V, float); W = V.copy()
        for p, d, depth, reach in H:
            p, d = np.array(p, float), np.array(d, float); d /= np.linalg.norm(d); rel = V - p; along = -(rel @ d) ; along = (rel @ d); lat = np.linalg.norm(rel - along[:, None] * d, axis=1)
            t = np.clip(1 - np.maximum(along, 0) / reach, 0, 1); g = np.exp(-(lat / (reach * .95)) ** 2.4); s = (t ** 1.5) * g; W += d * (depth * s)[:, None]
            n = noise(V, .46, 1, seed) * 1.5 + (1 - np.abs(noise(V * (1, .55, 1), .34, 1, seed + 4)) * 4) * .40; up = np.array([0, 0, 1.0]) - d * d[2]; W += (up * .55 + np.cross(d, up) * .25 * np.sign(V[:, 1:2] + .001)) * (n * s * (1 - s) * 3.2 * min(depth, .5) * .42 * fold)[:, None]; W += np.column_stack([noise(V, .17, 1, seed + i) for i in (7, 8, 9)]) * (np.minimum(s, .6) * min(depth, .45) * .11 * fold)[:, None]
        return W
    return f
def wreck(o, fn): k.setverts(o, fn(k.verts(o))); return o
def craze(o, n, seed, hole=None, tilt=1.2, lost=.0):
    """Breaks a pane into pieces that still hang together."""
    q = random.Random(seed); V = k.verts(o); lo, hi = V.min(0), V.max(0); c = hole[:3] if hole else (lo + hi) / 2; S = []
    while len(S) < n:
        p = lo + (hi - lo) * np.array([q.random() for _ in range(3)])
        if q.random() < .55: p = np.array(c) + (p - np.array(c)) * q.random() ** 1.2
        S.append(V[np.argmin(((V - p) ** 2).sum(1))] + np.array([q.gauss(0, .02) for _ in range(3)]))
    parts = []
    for i, s in enumerate(S):
        if hole and np.linalg.norm(s - np.array(c)) < hole[3] * q.uniform(.7, 1.2) or q.random() < lost: continue
        b = bmesh.new(); b.from_mesh(o.data)
        for j, t in enumerate(S):
            if i == j or not b.faces: continue
            d = t - s; l = np.linalg.norm(d)
            if l < 1e-4 or l > .9: continue
            m = (s + t) / 2 - d / l * .0012; r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=tuple(m), plane_no=tuple(d), clear_outer=True, dist=1e-6); es = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if es: bmesh.ops.holes_fill(b, edges=es, sides=0)
        if len(b.verts) < 4: b.free(); continue
        ce = sum((v.co for v in b.verts), Vector()) / len(b.verts); b.transform(Matrix.Translation(ce) @ xf((0, 0, 0), [q.gauss(0, tilt) for _ in range(3)]) @ Matrix.Translation(-ce)); parts.append(k.from_bm(b, "cr", ("StreetGlass",)))
    drop(o); return parts

# ---------------------------------------------------------------- a car
def car(name, b, paint, cfg):
    """cfg: what is special about this one. See below for examples."""
    a = Set(name); q = random.Random(name); C = dict(doors=[], axles=(-1.4, 1.4), screen=None, rear=None, hood=None, boot=None, lamps=None, tails=None, hits=[], glass={}, open={}, gone=(), burnt=False, half=None, flat=(0, 0, 0, 0), seats=[], dash=.7, drop=0.0, steer=0, tyre=True, rim="StreetAlu", spokes=5, leaves=0, rust=.35, r=.33, lid={}); C.update(cfg); L = b.L; W = b.W / 2; burnt = C["burnt"]
    solid = b.solid(0, paint); inner = b.solid(.034, "StreetTrim", .09); body = cut(copy(solid), inner); glass = cut(b.solid(.010, "StreetGlass", .07), b.solid(.016, "StreetGlass", .07)); fn = hits(C["hits"], q.randrange(99)); parts, panes = [], {}
    for x in C["axles"]:                                                                                                 # wheel houses
        for s in (-1, 1):
            R = C["r"] + .055; c = prism([(x + R * math.cos(t), C["r"] + .01 + R * math.sin(t)) for t in np.arange(30) / 30 * 2 * PI], *sorted((s * (W - .31), s * (W + .2))), "y", "StreetTrim"); cup = prism([(x + R * math.cos(t), C["r"] + .01 + R * math.sin(t)) for t in np.arange(30) / 30 * 2 * PI], *sorted((s * (W - .33), s * (W - .05))), "y", "StreetTrim"); cut(cup, prism([(x + (R - .008) * math.cos(t), C["r"] + .01 + (R - .008) * math.sin(t)) for t in np.arange(30) / 30 * 2 * PI], *sorted((s * (W - .32), s * (W + .2))), "y", "StreetTrim")); cut(cup, cube((x - 1, -2, -1), (x + 1, 2, float(b.low(x)) + .04), "StreetTrim")); cut(body, c); parts.append(("cup", cup))
    for nm, P in (C["lamps"] or {}).items(): l = common(copy(solid), prism(P, L / 2 - .32, L / 2 + .2, "x", "StreetLens")); retag(l, lambda c, n, s: np.full(len(c), "StreetLens" if not burnt else "Dark", object)); cut(body, prism(inset(P, -.005), L / 2 - .34, L / 2 + .2, "x", "StreetTrim")); parts.append(("lamp", l))
    for nm, P in (C["tails"] or {}).items(): l = common(copy(solid), prism(P, -L / 2 - .2, -L / 2 + .30, "x", "StreetRedLens")); retag(l, lambda c, n, s: np.full(len(c), "StreetRedLens" if not burnt else "Dark", object)); cut(body, prism(inset(P, -.005), -L / 2 - .2, -L / 2 + .32, "x", "StreetTrim")); parts.append(("lamp", l))
    for P in C.get("grille", ()):
        cut(body, prism(P, L / 2 - .10, L / 2 + .2, "x", "StreetTrim")); g = common(b.solid(.035, "StreetTrim", .09), prism(P, L / 2 - .12, L / 2 + .2, "x", "StreetTrim")); retag(g, lambda c, n, s: np.full(len(c), "Dark", object)); parts.append(("grille", g)); ys, zs = [p[0] for p in P], [p[1] for p in P]
        for z in np.arange(min(zs) + .03, max(zs) - .01, .045): parts.append(("bar", common(b.solid(.012, "StreetTrim", .09), cube((L / 2 - .2, min(ys) + .02, z), (L / 2 + .2, max(ys) - .02, z + .014), "StreetTrim"))))
    def window(key, cutter, where):
        g = common(copy(glass), copy(cutter)); cut(where, cutter); st = C["glass"].get(key, 0); panes[key] = (g, st); return g
    top_ = lambda P: prism(P, .60, 2.4, "z", "StreetTrim")
    if C["screen"]: window("screen", top_(C["screen"]), body)
    if C["rear"]: window("rear", top_(C["rear"]), body)
    for nm, P, win in C["doors"]:                                                                                        # panel and its window
        for s in (-1, 1):
            key = nm + "LR"[s < 0]; d = common(copy(body), side(inset(P, .0035), s)); cut(body, side(P, s)); hinge = max(p[0] for p in P)
            if win: g = window(key, side(win, s), d)
            parts.append(("door:" + key, d, hinge, s))
    for P, s_ in C.get("quarter", ()):
        for s in (-1, 1): window(s_ + "LR"[s < 0], side(P, s), body)
    if C["hood"]: P = C["hood"]; h_ = common(copy(body), prism(inset(P, .004), C.get("hz", .55), 1.6, "z", "StreetTrim")); cut(body, prism(P, C.get("hz", .55), 1.6, "z", "StreetTrim")); parts.append(("hood", h_))
    if C["boot"]: P = C["boot"]; h_ = common(copy(body), prism(inset(P, .004), .62, 2.4, "z", "StreetTrim")) if C.get("boot_top", True) else common(copy(body), prism(inset(P, .004), -L / 2 - .1, -L / 2 + .75, "x", "StreetTrim")); cut(body, prism(P, .62, 2.4, "z", "StreetTrim") if C.get("boot_top", True) else prism(P, -L / 2 - .1, -L / 2 + .75, "x", "StreetTrim")); parts.append(("boot", h_))
    drop(solid, glass); parts.append(("body", body)); low = C.get("clad", .36)
    def slots(c, n, s):
        s = s.copy(); m = (s == paint) & (c[:, 2] < low + .02 * np.sin(c[:, 0] * 3)); s[m] = "StreetTrim"
        if burnt: s[np.isin(s, (paint, "StreetTrim"))] = "StreetBurntSteel"
        return s
    def seat_open(M, key, o): return M
    def move(p):
        """Where an opened or bent panel has gone."""
        if p[0].startswith("door:"):
            key = p[0][5:]; ang = C["open"].get(key)
            if ang is None: return None
            y = p[3] * b.y(p[2], .6); return Matrix.Translation((p[2], y, 0)) @ xf((0, 0, 0), (C.get("sag", 1.5) * p[3], 0, -ang * p[3])) @ Matrix.Translation((-p[2], -y, 0))
        if p[0] in C["lid"]: x, z, ang, roll = C["lid"][p[0]]; return Matrix.Translation((x, 0, z)) @ xf((0, 0, 0), (roll, ang, 0)) @ Matrix.Translation((-x, 0, -z))
        return None
    for p in parts:
        nm, o = p[0], p[1]
        if nm in C["gone"] or nm.split(":")[-1] in C["gone"]: drop(o); continue
        if len(o.data.polygons) == 0: drop(o); continue
        retag(o, slots)
        if nm.split(":")[0] in ("body", "hood", "boot", "door"): wreck(o, lambda V: V + np.column_stack([np.zeros(len(V)), noise(V, .55, 2, 5) * .010, noise(V, .6, 2, 6) * .012]))
        wreck(o, fn); M = move(p); a.ob(o, M)
        if nm.startswith("door:") and not burnt and nm[-2] != "x":                                                                                  # handle, sill of the window
            s, x = p[3], min(v for v, _ in [pt for d in C["doors"] if d[0] == nm[5:-1] for pt in d[1]]) + .12; z = float(b.belt(x)) - .11; y = s * (b.y(x, z) + .004); V0 = len(a.bm.verts); a.box((.17, .022, .030), (x + .05, y, z), "StreetTrim", bev=.008); a.bm.verts.ensure_lookup_table(); W_ = fn(np.array([v.co for v in a.bm.verts[V0:]]))
            for v, c in zip(a.bm.verts[V0:], W_): v.co = (M @ Vector(c)) if M else Vector(c)
    for key, (g, st) in panes.items():
        door = next((p for p in parts if p[0] == "door:" + key), None); M = move(door) if door else None
        if burnt or st == "gone" or key in C["gone"]: drop(g); continue
        wreck(g, fn)
        if isinstance(st, tuple) or st == "craze": [a.ob(c, M) for c in craze(g, st[1] if isinstance(st, tuple) else 34, q.randrange(999), st[2] if isinstance(st, tuple) and len(st) > 2 else None, lost=.03)]
        else: a.ob(g, M)
        if isinstance(st, float): pass
    n0 = len(a.bm.verts); cabin(a, b, C["dash"], C["seats"], float(b.low(0)) + .10, burnt=burnt)
    if C["hood"]: x1 = L / 2 - .35; a.box((.62, .78, .34), (x1 - .30, .05, .56), "StreetBurntSteel" if burnt else "StreetRust", bev=.03); a.box((.45, .5, .12), (x1 - .30, .05, .78), "StreetBurntSteel" if burnt else "StreetTrim", bev=.02); a.box((.06, b.W - .5, .42), (x1 + .12, 0, .56), "StreetRust", bev=.01); [a.tube([(x1 - .5, y, .7), (x1 - .2, y * 1.5, .84), (x1 + .1, y, .72)], .02, "StreetTrim", seg=8, bend=.1) for y in (-.3, .2, .42)]
    if not burnt:
        for s in (-1, 1):
            if "mirror" + "LR"[s < 0] in C["gone"]: continue
            x = max(p[0] for p in C["doors"][0][1]) - .16 if C["doors"] else .8; z = float(b.belt(x)) + .06; y = b.y(x, z - .07); a.loft([[(x + dx_ * sc + off, s * yy, z + dz * sc) for dx_, dz in rr(.11, .15, .04, 4)] for yy, sc, off in ((y + .03, .4, 0), (y + .07, .9, 0), (y + .19, 1.0, -.02), (y + .22, .8, -.03))], "StreetTrim"); a.box((.006, .12, .11), (x - .078, s * (y + .14), z), "BlackGlass", bev=.002)
        if C["screen"]:
            xs = max(p[0] for p in C["screen"]); zc = float(b.top(xs)) + .012
            for y in (-.42, .22): a.tube([(xs + .02, y, zc), (xs - .22, y + .30, float(b.top(xs - .22)) + .022), (xs - .26, y + .42, float(b.top(xs - .26)) + .02)], .007, "StreetTrim", seg=5)
        a.box((.012, .50, .11), (-L / 2 - .004, 0, C.get("plate", .58)), "StreetSignBone", bev=.003)
    a.bm.verts.ensure_lookup_table(); VV = a.bm.verts[n0:]; P = np.array([v.co for v in VV])
    for v, c in zip(VV, fn(P)): v.co = c
    for x, rear in zip(C["axles"], (True, False)): a.tube([(x, -W + .15, C["r"]), (x, W - .15, C["r"])], .035, "StreetRust", seg=8)
    for i, (x, s) in enumerate(((x, s) for x in C["axles"] for s in (-1, 1))):
        if f"wheel{i}" in C["gone"]: a.lathe([(0, 0), (.15, 0), (.15, .03), (.06, .035), (.06, .09), (0, .09)], "StreetRust", (x, s * (W - .16), C["r"]), (-90 * s, 0, 0), 24); continue
        p = fn(np.array([[x, s * (W - .115), C["r"]]]))[0]; wheel(a, (float(p[0]), float(p[1]), C["r"] - C["flat"][i] * 0), s, C["r"], flat=C["flat"][i], tyre=C["tyre"], rim=C["rim"], steer=(C["steer"] + q.gauss(0, 2)) if x > 0 else 0, spokes=C["spokes"], seed=i)
    # It settles: sunk springs, or down on its rims.
    a.bm.verts.ensure_lookup_table(); q2 = random.Random(5)
    if C["drop"]:
        for v in a.bm.verts: v.co.z -= C["drop"]
    lv = C["leaves"]
    if lv:
        tree = __import__("mathutils").bvhtree.BVHTree.FromBMesh(a.bm)
        for i in range(lv):
            t = q2.random(); x = q2.choice((q2.gauss(max(p[0] for p in C["screen"]) + .03, .07), q2.gauss(min(p[0] for p in C["screen"]) - .5, .5), q2.gauss(L / 2 - .5, .3), q2.uniform(-L / 2, L / 2))); y = q2.uniform(-W + .1, W - .1); h = tree.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))
            if h[0] is None or h[0].z < .3 or h[1].z < .55: continue
            l = q2.uniform(.035, .068); Q = Vector((0, 0, 1)).rotation_difference(h[1]).to_matrix().to_4x4(); n1 = len(a.bm.verts); k.leaf(a, (0, 0, .002 + q2.random() * .006), q2.uniform(0, 6.28), l, l * q2.uniform(.5, .8), q2.uniform(0, .25), "StreetLeaf", fold=q2.uniform(-.3, .5), tip=q2.uniform(-.2, .5)); a.bm.verts.ensure_lookup_table(); bmesh.ops.transform(a.bm, matrix=Matrix.Translation(h[0]) @ Q, verts=a.bm.verts[n1:])
    ru, pw = C["rust"], C["axles"]
    def color(P, N, m, R, G):
        z = P[:, 2] + C["drop"]; up = np.clip(N[:, 2], 0, 1); low_ = np.clip(1 - (z - .22) / .30, 0, 1); arch = np.max([np.clip(1 - np.abs(np.hypot(P[:, 0] - x, z - C["r"]) - C["r"] - .06) / .10, 0, 1) for x in pw], axis=0); d = np.linalg.norm(fn(P) - P, axis=1) if C["hits"] else 0; n = noise(P, .30, 4, 11); r = np.clip(R * .4 + low_ * .55 + arch * .6 + np.clip(d * 2.2, 0, .6) + ru * .9 + n * 1.1 - .12, 0, 1)
        run = np.clip(noise(P * (1, 1, .15), .07, 3, 3) * 1.3 + .2, 0, 1) * (1 - up); g = np.clip(up ** 2 * (.62 + noise(P, .35, 4, 17) * .9) + low_ * .45 + run * .35 + G * .35, 0, 1); glass_ = m == "StreetGlass"; g = np.where(glass_, np.clip(.25 + up * .5 + noise(P, .3, 4, 8) * .8, 0, 1), g); r = np.where(glass_, 0, np.where(np.isin(m, ("StreetTrim", "StreetSeat")), R * .5 + np.clip(n, 0, 1), r))
        if C["half"]: e = np.clip((P[:, 0] - C["half"][0]) * C["half"][1] * 1.6 + noise(P, .5, 4, 3) * 1.3 + .5, 0, 1); pm = m == paint; r = np.where(pm, e, r); g = np.where(pm & (e > .5), g * .35, g)
        return r, g
    a.hull((L - .1, b.W - .06, float(b.belt(0)) - .18), (0, 0, (float(b.belt(0)) + .18) / 2 - C["drop"])); x0, x1 = C.get("cab", (-L / 2 + .3, .6)); a.hull((x1 - x0, b.W - .40, float(b.top(0)) - float(b.belt(0)) + .04), ((x0 + x1) / 2, 0, (float(b.belt(0)) + float(b.top(0))) / 2 - C["drop"])); a.finish("boxes", color, ao=.22, gain=1.5, sharp=38)

def pod(): return Body(3.72, 1.74, [(-1.86, 1.36), (-1.72, 1.47), (-1.2, 1.57), (-.2, 1.61), (.45, 1.55), (1.22, 1.04), (1.55, .90), (1.86, .72)], [(-1.86, .95), (-1, .93), (.5, .90), (1.2, .86), (1.86, .62)], [(-1.86, .93), (-1.2, 1.0), (.8, 1.0), (1.86, .90)], [(-1.86, .74), (0, .78), (.8, .76), (1.3, .80), (1.86, .78)], r=.34)
def sedan(): return Body(4.78, 1.88, [(-2.39, .92), (-2.05, 1.00), (-1.62, 1.09), (-.95, 1.345), (-.15, 1.42), (.38, 1.375), (1.22, .985), (1.75, .915), (2.15, .81), (2.39, .68)], [(-2.39, .86), (-1.6, .97), (0, .92), (1.2, .885), (2.0, .77), (2.39, .60)], [(-2.39, .92), (-1.5, 1.0), (1.2, 1.0), (2.39, .88)], [(-2.39, .80), (-1.6, .78), (-.8, .70), (.3, .70), (1.2, .80), (2.39, .78)], r=.36)
def wagon(): return Body(4.58, 1.92, [(-2.29, 1.42), (-2.16, 1.56), (-1.6, 1.665), (-.3, 1.70), (.42, 1.65), (1.02, 1.175), (1.6, 1.10), (2.05, 1.00), (2.29, .86)], [(-2.29, 1.06), (-1.5, 1.04), (0, 1.02), (1.05, 1.01), (2.0, .92), (2.29, .76)], [(-2.29, .95), (-1.6, 1.0), (1.3, 1.0), (2.29, .92)], [(-2.29, .76), (0, .77), (.6, .76), (1.1, .82), (2.29, .80)], low=.27, r=.26)
def above(b, x0, x1, pad=.045, under=.085, n=7):
    """The outline of a side window between two x: along the belt, back under the roof."""
    X = np.linspace(x0, x1, n); lo = [(x, float(b.belt(x)) + pad) for x in X]; hi = [(x, max(float(b.belt(x)) + pad + .012, float(b.top(x)) - under)) for x in X[::-1]]; return lo + hi
def POD(**q):
    b = pod(); D = [("F", soften([(-.42, .34), (.98, .34), (1.10, .62), (1.10, .90), (.62, 1.33), (.40, 1.47), (-.42, 1.50)], .06), soften(above(b, -.36, 1.00), .05))]
    return b, {**dict(doors=D, quarter=[(soften(above(b, -1.52, -.50), .07), "Q")], axles=(-1.18, 1.20), screen=soften([(1.16, -.60), (1.16, .60), (.52, .53), (.52, -.53)], .07), rear=soften([(-1.835, -.50), (-1.835, .50), (-1.60, .50), (-1.60, -.50)], .04), hood=soften([(1.26, -.64), (1.26, .64), (1.62, .60), (1.66, 0), (1.62, -.60)], .06), hz=.75, lamps={"l": soften([(.38, .60), (.80, .62), (.80, .70), (.38, .685)], .03), "r": soften([(-.80, .62), (-.38, .60), (-.38, .685), (-.80, .70)], .03)}, boot=soften([(-.70, .50), (.70, .50), (.64, 1.44), (-.64, 1.44)], .09), boot_top=False, tails={"b": soften([(-.80, .98), (.80, .98), (.80, 1.05), (-.80, 1.05)], .03)}, grille=[soften([(-.5, .30), (.5, .30), (.42, .46), (-.42, .46)], .04)], seats=[(.05, .38), (.05, -.38), (-.85, .33), (-.85, -.33)], dash=.80, plate=.62, spokes=3, cab=(-1.6, .9)), **q}
def SEDAN(**q):
    b = sedan(); D = [("F", soften([(-.02, .33), (1.02, .33), (1.14, .60), (1.14, .86), (.60, 1.20), (.36, 1.295), (-.02, 1.325)], .05), soften(above(b, .04, .98, .04, .10), .04)), ("B", soften([(-1.02, .40), (-.86, .33), (-.04, .33), (-.04, 1.325), (-.60, 1.31), (-1.10, 1.16), (-1.26, .98), (-1.10, .62)], .05), soften(above(b, -1.02, -.10, .04, .10), .04))]
    return b, {**dict(doors=D, axles=(-1.42, 1.44), screen=soften([(1.16, -.62), (1.16, .62), (.44, .50), (.44, -.50)], .06), rear=soften([(-1.60, -.60), (-1.60, .60), (-.98, .50), (-.98, -.50)], .06), hood=soften([(1.27, -.72), (1.27, .72), (2.02, .64), (2.10, 0), (2.02, -.64)], .06), hz=.6, boot=soften([(-2.20, -.66), (-2.20, .66), (-1.68, .64), (-1.68, -.64)], .05), lamps={"l": soften([(.42, .56), (.86, .60), (.84, .665), (.42, .62)], .025), "r": soften([(-.86, .60), (-.42, .56), (-.42, .62), (-.84, .665)], .025)}, tails={"b": soften([(-.84, .76), (.84, .76), (.84, .815), (-.84, .815)], .025)}, grille=[soften([(-.62, .27), (.62, .27), (.5, .44), (-.5, .44)], .04)], seats=[(.02, .40), (.02, -.40), (-.66, .36), (-.66, -.36)], dash=.78, plate=.50, spokes=5, cab=(-1.5, .8)), **q}
def WAGON(**q):
    b = wagon(); D = [("F", soften([(-.10, .42), (.90, .42), (1.02, .70), (1.02, 1.0), (.62, 1.42), (.42, 1.56), (-.10, 1.60)], .05), soften(above(b, -.04, .92), .05)), ("B", soften([(-1.00, .50), (-.86, .42), (-.12, .42), (-.12, 1.60), (-.98, 1.585), (-1.10, 1.1), (-1.06, .80)], .05), soften(above(b, -.98, -.18), .05))]
    return b, {**dict(doors=D, quarter=[(soften(above(b, -1.95, -1.16), .07), "Q")], axles=(-1.36, 1.38), r=.36, screen=soften([(.98, -.68), (.98, .68), (.46, .58), (.46, -.58)], .06), rear=soften([(-2.265, -.56), (-2.265, .56), (-2.07, .56), (-2.07, -.56)], .04), hood=soften([(1.08, -.76), (1.08, .76), (1.94, .70), (2.04, 0), (1.94, -.70)], .06), hz=.75, lamps={"l": soften([(.48, .80), (.88, .80), (.88, .90), (.48, .90)], .03), "r": soften([(-.88, .80), (-.48, .80), (-.48, .90), (-.88, .90)], .03)}, boot=soften([(-.70, .62), (.70, .62), (.64, 1.56), (-.64, 1.56)], .09), boot_top=False, tails={"l": soften([(.74, .92), (.90, .92), (.86, 1.36), (.72, 1.36)], .03), "r": soften([(-.90, .92), (-.74, .92), (-.72, 1.36), (-.86, 1.36)], .03)}, grille=[soften([(-.44, .70), (.44, .70), (.44, .80), (-.44, .80)], .03), soften([(-.66, .36), (.66, .36), (.6, .54), (-.6, .54)], .04)], seats=[(.02, .42), (.02, -.42), (-.88, .38), (-.88, -.38)], dash=.68, clad=.46, plate=.80, spokes=6, cab=(-2.1, .7)), **q}

def car_a():
    """Burnt to the metal, down on its rims."""
    b, c = POD(burnt=True, tyre=False, rim="StreetBurntSteel", drop=.118, gone=("bar", "grille", "doorless"), open={"FL": 38}, lid={"hood": (1.26, .98, -24, 5)}, hits=[((-.4, 0, 1.75), (0, 0, -1), .20, 1.0), ((2.0, .5, .6), (-1, -.1, 0), .22, .7)]); car("SM_StreetCarA", b, "StreetCarTeal", c)
def car_b():
    """Head-on into something that did not move."""
    b, c = SEDAN(hits=[((2.42, .35, .55), (-1, -.08, .06), .72, 1.45), ((1.0, .9, 1.0), (-.2, -1, 0), .07, .8)], lid={"hood": (1.27, .98, -13, 2), "boot": (-1.66, 1.08, 9, 0)}, glass={"screen": (1, 52, (.75, .42, 1.2, .16)), "FL": "gone", "FR": 0, "BL": (1, 22)}, open={"FL": 24}, flat=(0, .05, .11, .06), steer=17, rust=.62, gone=("mirrorL",), leaves=40); car("SM_StreetCarB", b, "StreetCarRed", c)
def car_c():
    """Nearly whole: somebody stopped in time. Three years of dust and leaves."""
    b, c = WAGON(open={"FL": 52}, flat=(0, .07, .03, .09), leaves=330, rust=.16, glass={}); car("SM_StreetCarC", b, "StreetCarSand", c)
def car_d():
    """Hit from behind."""
    b, c = SEDAN(hits=[((-2.42, -.25, .62), (1, .05, .05), .66, 1.35)], lid={"boot": (-1.66, 1.09, 22, -4)}, glass={"rear": (1, 40, (-1.35, -.1, 1.2, .25)), "BR": "gone"}, open={"BR": 9}, flat=(.10, .07, 0, .05), steer=-9, rust=.34, leaves=110); car("SM_StreetCarD", b, "StreetCarNight", c)
def car_e():
    """Hit in the side, then pushed along."""
    b, c = POD(hits=[((.15, 1.0, .70), (0, -1, .02), .42, 1.05), ((1.9, -.6, .6), (-1, .2, 0), .25, .7)], glass={"FL": "gone", "QL": (1, 20), "screen": (1, 44)}, flat=(.04, .10, .08, .10), steer=24, rust=.46, gone=("mirrorL",), leaves=70, lid={"hood": (1.26, .98, -5, -2)}); car("SM_StreetCarE", b, "StreetCarTeal", c)
def car_f():
    """The fire started at the engine and stopped half way."""
    b, c = WAGON(half=(.15, 1), hits=[((2.35, -.3, .7), (-1, .1, 0), .46, 1.1), ((.2, 0, 1.8), (0, 0, -1), .09, .9)], lid={"hood": (1.08, 1.15, -33, -3)}, glass={"screen": "gone", "FL": "gone", "FR": "gone", "BL": (1, 26), "BR": 0}, flat=(.04, .05, .15, .15), rust=.5, gone=("mirrorL", "mirrorR", "bar"), open={"BL": 31}); car("SM_StreetCarF", b, "StreetCarScorched", c)

# ---------------------------------------------------------------- bus
def bus():
    """Town bus, 11.6 m. Its nose is inside a shop."""
    L, W = 11.6, 2.52; b = Body(L, W, [(-5.8, 3.02), (-5.5, 3.10), (5.2, 3.10), (5.8, 2.98)], [(-5.8, 1.15), (5.8, 1.15)], [(-5.8, .985), (-5, 1), (5, 1), (5.8, .97)], [(-5.8, .98), (5.8, .98)], low=.30, r=.26, dx=.11, crown=.04, boxy=True); a = Set("SM_StreetBus"); pt = "StreetBusPaint"
    body = cut(b.solid(0, pt), b.solid(.05, "StreetSignBone", .3)); G = cut(b.solid(.012, "StreetGlass", .3), b.solid(.020, "StreetGlass", .3)); fn = hits([((5.9, -.5, 1.2), (-1, .05, .0), 1.0, 2.1), ((5.8, .3, 3.0), (-.8, 0, -.5), .55, 1.6), ((-3.2, -1.3, 2.4), (0, 1, 0), .18, 1.2), ((-1, 0, 3.2), (0, 0, -1), .10, 2.4)], 4); q = random.Random(2); glass = []
    xs = [-5.35 + i * 1.42 for i in range(8)]; doors = {1: (2, 5), -1: ()}                                                       # doors on the kerb side, y > 0
    for s in (-1, 1):
        for i, x in enumerate(xs[:-1]):
            if s > 0 and i in (2, 6): P = soften([(x + .06, .42), (x + 1.36, .42), (x + 1.36, 2.62), (x + .06, 2.62)], .08)
            else: P = soften([(x + .04, 1.28), (x + 1.38, 1.28), (x + 1.38, 2.60), (x + .04, 2.60)], .13)
            c = side(P, s, .9, 1.6); st = 0 if s > 0 and i in (2, 6) else q.random(); g = common(copy(G), copy(c)); cut(body, c)
            if st == 0 or s > 0 and i in (2, 6): drop(g); [glass.append(common(b.solid(.02, "StreetFrame", .3) if False else cube((x + .07 + j * .66, s * 1.18, .46), (x + .70 + j * .66, s * 1.225, 2.58), "StreetFrame"), side(P, s, .9, 1.6))) for j in (0, 1) if not (i == 2 and j == 1)]; [cut(glass[-1 - j], side(soften([(x + .15 + jj * .66, .62), (x + .62 + jj * .66, .62), (x + .62 + jj * .66, 2.45), (x + .15 + jj * .66, 2.45)], .05), s, .9, 1.6)) for j, jj in (((0, 1), (1, 0)) if i != 2 else ((0, 0),))]
            elif st < .30: drop(g)
            elif st < .65: glass += craze(g, 22, i + 10 * s, (x + .7, s * 1.24, 2.0, q.uniform(.15, .55)), .8)
            else: glass.append(g)
    ws = prism(soften([(-1.12, 1.15), (1.12, 1.15), (1.12, 2.55), (-1.12, 2.55)], .14), L / 2 - .5, L / 2 + .4, "x", "StreetTrim"); g = common(copy(G), copy(ws)); cut(body, ws); glass += craze(g, 60, 5, (5.8, -.3, 1.8, .55), 1.5); rw = prism(soften([(-1.0, 1.55), (1.0, 1.55), (1.0, 2.5), (-1.0, 2.5)], .14), -L / 2 - .4, -L / 2 + .5, "x", "StreetTrim"); g = common(copy(G), copy(rw)); cut(body, rw); glass += craze(g, 30, 6, (-5.8, .5, 2.1, .3), .8); drop(G)
    for P, x0, x1, sl in ((soften([(-1.0, 2.68), (1.0, 2.68), (1.0, 2.94), (-1.0, 2.94)], .05), L / 2 - .4, L / 2 + .3, "BlackGlass"), (soften([(-1.05, .58), (-.65, .58), (-.65, .74), (-1.05, .74)], .04), L / 2 - .4, L / 2 + .3, "StreetLens"), (soften([(.65, .58), (1.05, .58), (1.05, .74), (.65, .74)], .04), L / 2 - .4, L / 2 + .3, "StreetLens"), (soften([(.98, .8), (1.14, .8), (1.14, 1.35), (.98, 1.35)], .03), -L / 2 - .3, -L / 2 + .4, "StreetRedLens"), (soften([(-1.14, .8), (-.98, .8), (-.98, 1.35), (-1.14, 1.35)], .03), -L / 2 - .3, -L / 2 + .4, "StreetRedLens")):
        l = common(copy(body), prism(P, x0, x1, "x", sl)); retag(l, lambda c, n, s, sl=sl: np.full(len(c), sl, object)); cut(body, prism(inset(P, -.004), x0, x1, "x", "StreetTrim")); wreck(l, lambda V: V - np.array([.012, 0, 0]) * np.sign(x0)); glass.append(l)
    gr = prism(soften([(-.95, .55), (.95, .55), (.95, 1.25), (-.95, 1.25)], .05), -L / 2 - .3, -L / 2 + .4, "x", "StreetTrim"); cut(body, gr); [glass.append(cube((-L / 2 + .02, -.95, .57 + i * .062), (-L / 2 + .05, .95, .60 + i * .062), "StreetTrim", .2)) for i in range(11)]; glass.append(cube((-L / 2 + .3, -1.1, .4), (-L / 2 + .34, 1.1, 1.4), "Dark"))
    R = .50
    for x in (-3.15, 2.95):
        for s in (-1, 1): P = [(x + (R + .09) * math.cos(t), R + .02 + (R + .09) * math.sin(t)) for t in np.arange(32) / 32 * 2 * PI]; cut(body, side(P, s, .80, 1.6)); cup = side(P, s, .78, 1.22); cut(cup, side(inset(P, .01), s, .80, 1.6)); cut(cup, cube((x - 1, -2, -1), (x + 1, 2, .32), "StreetTrim")); glass.append(cup)
    retag(body, lambda c, n, s: np.where((s == pt) & (c[:, 2] < .52), "StreetTrim", np.where((s == pt) & (c[:, 2] > 1.20) & (c[:, 2] < 2.68), "StreetTrim", np.where((s == pt) & (c[:, 2] > 2.68) & (np.abs(c[:, 1]) > .9), "StreetSignBone", s)))); bisect(body, .13, "x")
    n0 = len(a.bm.verts); a.ob(body); [a.ob(g) for g in glass if len(g.data.polygons)]
    for s in (-1, 1): [a.box((.46, .02, .40), (x, s * 1.265, .78), pt, bev=.006) for x in (-4.6, -1.8, -.9, .6, 1.5) if False]; a.span((-5.4, s * 1.262 - .004, 1.17), (5.2, s * 1.262 + .006, 1.205), "StreetAlu", bev=.003)
    a.ob(bisect(cube((-5.6, -1.15, .34), (5.5, 1.15, .40), "StreetTrim"), .4, "xy"))
    for i, x in enumerate(np.arange(-5.0, 3.6, .86)):
        for y in (-.98, -.50, .50, .98):
            if y > 0 and (-2.8 < x < -.9 or x > 2.6) or q.random() < .07: continue
            seat(a, (x, y, .40), 0 if i % 5 else 180, w=.43, slot="StreetSeat" if q.random() < .85 else "StreetBurntSteel"); a.tube([(x - .3, y - .22, .40), (x - .3, y - .22, .60)], .015, "Steel", seg=6)
    for x in (-4.2, -2.6, -1.0, .9, 2.5, 4.1): a.tube([(x, -.28, .40), (x, -.28, 2.98)], .017, "StreetSignRed", seg=10); a.tube([(x, .28, 2.2), (x, .28, 2.98)], .017, "StreetSignRed", seg=8)
    for y in (-.28, .28): a.tube([(-5, y, 2.45), (4.2, y, 2.45)], .016, "StreetSignRed", seg=8)
    a.box((1.5, 1.2, .24), (-3.8, 0, 3.24), "StreetSignBone", bev=.05); a.box((1.1, 1.0, .18), (1.2, 0, 3.20), "StreetSignBone", bev=.04); M = __import__("houses"); M.text(a, "31", .24, (L / 2 - .27 + .27, .55, 2.71), (90, 0, 90), "StreetSignBone", .006); M.text(a, "HAVNA", .20, (L / 2, -.25, 2.72), (90, 0, 90), "StreetSignBone", .006); M.text(a, "HALDEN TRANSIT", .30, (-1.0, 1.268, .82), (90, 0, 180), "StreetSignBone", .004)
    a.bm.verts.ensure_lookup_table(); VV = a.bm.verts[n0:]; P = fn(np.array([v.co for v in VV]))
    for v, c in zip(VV, P): v.co = c
    for i, (x, s) in enumerate(((x, s) for x in (-3.15, 2.95) for s in (-1, 1))): wheel(a, (x - (.35 if x > 0 else 0), s * 1.08, R - (.10 if i in (1, 3) else .0)), s, R, .30, flat=.14 if i in (1, 3) else .05, rim="StreetRust", steer=-14 if x > 0 else 0, spokes=8)
    def color(P, N, m, R_, G): up = np.clip(N[:, 2], 0, 1); n = noise(P, .5, 4, 11); lo = np.clip(1 - (P[:, 2] - .35) / .5, 0, 1); d = np.linalg.norm(fn(P) - P, axis=1); run = np.clip(noise(P * (1, 1, .12), .12, 3, 3) * 1.5 + .22, 0, 1) * (1 - up); gl = m == "StreetGlass"; return np.where(gl, 0, np.clip(R_ * .3 + lo * .6 + np.clip(d * 1.3, 0, .7) + .30 + n * 1.2, 0, 1)), np.where(gl, np.clip(.3 + noise(P, .4, 4, 8) * 1.0, 0, 1), np.clip(up * .8 + lo * .5 + run * .75 + G * .4 + n * .3, 0, 1))
    a.hull((L - .3, W - .04, 2.6), (-.15, 0, 1.75)); a.finish("boxes", color, ao=.4, gain=1.3, sharp=38)

def truck():
    """A delivery truck; its load has slid out of the back."""
    a = Set("SM_StreetTruck"); pt = "StreetTruckPaint"; q = random.Random(5); fn = hits([((4.05, .4, 1.0), (-1, 0, .05), .55, 1.3)], 8); cb = Body(1.95, 2.28, [(-.975, 2.62), (.1, 2.70), (.45, 2.60), (.93, 1.52), (.975, 1.2)], [(-.975, 1.42), (.975, 1.36)], [(-.975, 1), (.6, 1), (.975, .95)], [(-.975, .90), (.4, .86), (.975, .9)], low=.52, r=.24, dx=.055); sh = lambda o: k.turn(o, (3.05, 0, 0))
    body = cut(cb.solid(0, pt), cb.solid(.04, "StreetTrim", .09)); G = cut(cb.solid(.012, "StreetGlass", .09), cb.solid(.02, "StreetGlass", .09)); bits = []
    sc = prism(soften([(.885, -.92), (.885, .92), (.50, .84), (.50, -.84)], .07), 1.3, 3, "z", "StreetTrim"); g = common(copy(G), copy(sc)); cut(body, sc); bits += craze(g, 55, 3, (.7, .35, 2.05, .22), 1.3)
    D = soften([(-.62, .60), (.10, .60), (.40, 1.0), (.62, 1.36), (.60, 1.75), (.30, 2.36), (-.62, 2.40)], .06); Wn = soften([(-.54, 1.50), (.58, 1.46), (.54, 1.74), (.25, 2.28), (-.54, 2.32)], .07)
    for s in (-1, 1): d = common(copy(body), side(inset(D, .004), s)); cut(body, side(D, s)); c = side(Wn, s); g = common(copy(G), copy(c)); cut(d, c); bits.append(d); (bits.append(g) if s < 0 else drop(g)); a.loft([[(.62 + 3.05 + dx_ * sc_, s * yy, 1.95 + dz * sc_) for dx_, dz in rr(.10, .42, .04, 4)] for yy, sc_ in ((1.14, .5), (1.20, 1), (1.40, 1), (1.43, .8))], "StreetTrim")
    for P, sl in ((soften([(.62, .80), (1.02, .80), (1.02, 1.0), (.62, 1.0)], .04), "StreetLens"), (soften([(-1.02, .80), (-.62, .80), (-.62, 1.0), (-1.02, 1.0)], .04), "StreetLens"), (soften([(-.5, .75), (.5, .75), (.5, 1.22), (-.5, 1.22)], .04), "Dark")): l = common(copy(body), prism(P, .6, 1.3, "x", sl)); retag(l, lambda c, n, s, sl=sl: np.full(len(c), sl, object)); wreck(l, lambda V: V - np.array([.015 if sl != "Dark" else .06, 0, 0])); cut(body, prism(inset(P, -.004), .6, 1.3, "x", "StreetTrim")); bits.append(l)
    for i in range(6): bits.append(bisect(cube((.925, -.50, .795 + i * .07), (.965, .50, .825 + i * .07), "StreetAlu"), .08, "y"))
    bits.append(bisect(cube((.90, -1.02, .44), (1.06, 1.02, .66), "StreetTrim"), .1, "y")); bits.append(bisect(cube((1.058, -.26, .49), (1.068, .26, .60), "StreetSignBone"), .1, "y")); bits.append(bisect(cube((.93, -.95, 1.335), (.995, .95, 1.365), "StreetTrim"), .1, "y"))
    drop(G); c = prism([(.05 + .60 * math.cos(t), .50 + .60 * math.sin(t)) for t in np.arange(30) / 30 * 2 * PI], -2, 2, "y", "StreetTrim"); cut(body, c); retag(body, lambda c, n, s: np.where((s == pt) & (c[:, 2] < .72), "StreetTrim", s))
    a.bm.verts.ensure_lookup_table(); MV = list(a.bm.verts)                                      # so far only the mirrors: they go with the doors
    for v, c in zip(MV, fn(np.array([v.co for v in MV]))): v.co = c
    bits.append(bisect(cube((.18, -.86, 1.22), (.52, .86, 1.44), "StreetTrim"), .12, "xy"))
    for s in (-1, 1): bits.append(bisect(cube((.56, min(s * .90, s * 1.2), 1.91), (.62, max(s * .90, s * 1.2), 1.96), "StreetTrim"), .06, "y"))
    for o in [body] + bits: o = sh(o); wreck(o, fn); a.ob(o)
    seat(a, (2.75, .55, .85)); seat(a, (2.75, -.55, .85)); a.tube([(3.35 + .2 * math.cos(t) * .4, .55 + .22 * math.sin(t), 1.62 + .2 * math.cos(t)) for t in np.arange(20) / 20 * 6.283], .014, "StreetTrim", seg=8, closed=True)
    for y in (-.42, .42): a.span((-4.0, y - .05, .72), (3.4, y + .05, .94), "StreetRust", bev=.008)
    for x in np.arange(-3.8, 2.2, .8): a.span((x - .04, -1.12, .94), (x + .04, 1.12, 1.02), "StreetRust", bev=.005)
    # The box: ribbed sheet on a frame, bulged and split on one side.
    X0, X1, H0, H1, B = -4.05, 1.80, 1.03, 3.45, 1.20; fb = hits([((1.9, .5, 3.4), (-.6, -.2, -.6), .35, 1.5), ((-1.5, 1.25, 2.2), (0, -1, 0), .22, 1.4), ((-3.0, -1.25, 2.0), (0, -1, 0), .16, 1.3)], 12)
    def sheet_(p0, u, v, nu, nv, rib, nrm, sl): p0, u, v, nrm = [np.array(t, float) for t in (p0, u, v, nrm)]; V = [p0 + u * i / nu + v * j / nv + nrm * (.018 if (i // 2) % 2 and rib else 0) for j in range(nv + 1) for i in range(nu + 1)]; o = obj("s", V, [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], (sl,)); wreck(o, fb); return k.thicken(o, .004)
    LX = X1 - X0; a.ob(sheet_((X0, -B, H0), (LX, 0, 0), (0, 0, H1 - H0), 116, 18, 1, (0, -1, 0), pt)); s_ = sheet_((X0, B, H0), (LX, 0, 0), (0, 0, H1 - H0), 116, 18, 1, (0, 1, 0), pt); cut(s_, prism([(-2.6, 1.2), (-1.9, 1.5), (-1.5, 2.6), (-1.25, 1.7), (-.5, 1.25), (-.6, 1.12), (-2.4, 1.1)], .6, 1.6, "y", "StreetRust", wob=.03, seed=3)); a.ob(s_); a.ob(sheet_((X0, -B, H1), (LX, 0, 0), (0, 2 * B, 0), 60, 18, 0, (0, 0, 1), "StreetSignBone")); a.ob(sheet_((X1, -B, H0), (0, 2 * B, 0), (0, 0, H1 - H0), 36, 18, 0, (1, 0, 0), pt)); o = cube((X0, -B, H0), (X1, B, H0 + .05), "StreetWood", .4); a.ob(o)
    n0 = len(a.bm.verts)
    for x in (X0, X1):
        for y in (-B, B): a.box((.07, .07, H1 - H0 + .06), (x, y, (H0 + H1) / 2), "StreetAlu", bev=.008, seg=1)
        for z in (H0, H1): a.box((.07, 2 * B, .07), (x, 0, z), "StreetAlu", bev=.008)
    for y in (-B, B):
        for z in (H0, H1): o = cube((X0, y - .035, z - .035), (X1, y + .035, z + .035), "StreetAlu", .25); a.ob(o)
    M_ = __import__("houses"); M_.text(a, "VEY & SON", .62, (-1.0, -B - .022, 2.35), (90, 0, 0), "StreetSignGreen", .004); M_.text(a, "FREIGHT HALDEN", .24, (-1.0, -B - .022, 1.95), (90, 0, 0), "StreetSignGreen", .004); a.bm.verts.ensure_lookup_table(); VV = a.bm.verts[n0:]
    for v, c in zip(VV, fb(np.array([v.co for v in VV]))): v.co = c
    for s, ang in ((-1, 115), (1, 78)): o = cube((-.02, 0, 0), (.02, 1.17, H1 - H0 - .1), "StreetTruckPaint", .25); a.ob(o, xf((X0 - .04, s * B, H0 + .04), (3 * s, 0, (90 + 90 - ang + 90) if s < 0 else -(ang))) if s > 0 else xf((X0 - .04, -B, H0 + .04), (2, 0, ang)))
    for i in range(15): s = q.uniform(.35, .6); x = q.uniform(-3.8, -1.5) if i < 8 else q.uniform(-6.0, -4.3); y = q.uniform(-.75, .75) * (1 if i < 8 else 1.5); z = H0 + .05 if i < 8 else 0; a.box((s, s * q.uniform(.7, 1), s * q.uniform(.6, .9)), (x, y, z + s * .37), q.choice(("StreetWood", "StreetPaper", "StreetWood")), bev=.012, rot=(q.uniform(-9, 9) if i < 8 else q.choice((0, 14, 90)), q.uniform(-6, 6), q.uniform(0, 90)))
    for x, y in ((3.10, 1), (3.10, -1), (-2.45, 1), (-2.45, -1)): wheel(a, (x, y * .98, .50), y, .50, .27, flat=.13 if (x > 0) == (y > 0) else .03, rim="StreetRust", spokes=8, steer=9 if x > 0 else 0)
    for x in (3.10, -2.45): a.tube([(x, -.95, .5), (x, .95, .5)], .06, "StreetRust", seg=10)
    a.lathe([(0, 0), (.28, 0), (.30, .03), (.30, .95), (.28, .98), (0, .98)], "StreetAlu", (.2, -.82, .62), (0, 90, 0), 24); a.box((.10, 2.1, .10), (-4.05, 0, .55), "StreetRust", bev=.01); [a.tube([(-4.02, y, .58), (-3.9, y, .8)], .025, "StreetRust", seg=6) for y in (-.5, .5)]
    def color(P, N, m, R_, G): up = np.clip(N[:, 2], 0, 1); n = noise(P, .5, 4, 11); lo = np.clip(1 - (P[:, 2] - .55) / .5, 0, 1) + np.clip(1 - np.abs(P[:, 2] - 1.1) / .25, 0, 1) * .6; run = np.clip(noise(P * (1, 1, .10), .10, 3, 3) * 1.5 + .25, 0, 1) * (1 - up); gl = m == "StreetGlass"; return np.where(gl, 0, np.clip(R_ * .3 + lo * .5 + .30 + n * 1.2, 0, 1)), np.where(gl, np.clip(.3 + noise(P, .4, 4, 8), 0, 1), np.clip(up * .7 + lo * .4 + run * .8 + G * .5 + n * .3, 0, 1))
    a.hull((5.9, 2.4, 2.5), (-1.12, 0, 2.2)); a.hull((1.9, 2.2, 2.2), (3.0, 0, 1.55)); a.hull((7, 1.9, .7), (-.6, 0, .6)); a.finish("boxes", color, ao=.4, gain=1.3, sharp=38)

# name, x, y, heading, extra height, roll, pitch (nose down +)
WRECKS = [
    # right lane: everybody into the one in front
    ("CarD", 18.2, -1.35, 4, 0, 0, 0), ("CarB", 22.75, -1.7, -7, 0, 0, 0), ("CarC", 27.6, -1.15, 9, 0, 0, 0), ("CarE", 24.55, -1.55, -14, 1.27, 4, -16), ("CarF", 32.3, -1.75, -4, 0, 0, 0),
    # oncoming lane: the truck braked, two behind it did not
    ("Truck", 33.6, 8.45, 176, 0, 0, 0), ("CarA", 25.6, 7.9, 12, 0, 0, 0), ("CarB", 41.6, 8.5, 171, 0, 0, 0),
    ("CarE", 20.9, 13.1, 82, .12, 0, 2),                                                    # into the shop
    ("Bus", 41.9, -3.05, -66, 0, 2, 0),
    ("CarF", 50.9, 9.3, 12, -2.05, 12, 47),                                                # in the hole
    ("CarA", 60.6, -2.1, 64, 0, 0, 0), ("CarC", 61.4, 7.3, 152, 0, 0, 0), ("CarD", 66.0, 7.9, 196, 0, 0, 0), ("CarE", 70.4, 7.2, 175, 0, 0, 0), ("CarB", 73.0, -2.3, 14, 0, 0, 0), ("CarF", 77.2, 8.0, 222, .10, -8, -6), ("CarD", 77.6, -2.6, -28, .25, 14, 4)]
def build(asset):
    for f, n in ((car_a, "CarA"), (car_b, "CarB"), (car_c, "CarC"), (car_d, "CarD"), (car_e, "CarE"), (car_f, "CarF"), (bus, "Bus"), (truck, "Truck")): asset(f, "SM_Street" + n)
def place():
    for n, x, y, yaw, dz, roll, pitch in WRECKS:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); g = lambda u, v: (ground.at(x + c * u - s * v, y + s * u + c * v) if ground.KR < y + s * u + c * v < ground.KL else float(ground.pave_z([[x + c * u - s * v, y + s * u + c * v]])[0])); e = 1.4
        if abs(dz) < .3: f, r, l, t = g(e, 0), g(-e, 0), g(0, .8), g(0, -.8); z = (f + r + l + t) / 4; pitch, roll = pitch - math.degrees(math.atan((f - r) / (2 * e))), roll + math.degrees(math.atan((l - t) / 1.6))
        else: z = Z0
        put("SM_Street" + n, (x, y, z + dz), rot=(round(roll, 2), round(pitch, 2), yaw))
