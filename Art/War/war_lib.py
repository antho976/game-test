"""Shapes the Home kit does not have: noise, earth, wood, broken things. Metres, +Z up.

Vertex colour as everywhere: R worn edges, G dirt, B random. On mud R is where water stands: the worn look of those materials is a wet film.
"""
import bpy, bmesh, math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Home"))
import kit
from kit import Asset, xf
from mathutils import Matrix, Vector

PI = math.pi
rnd = random.Random(3)


# ---------------------------------------------------------------- noise

def _hash(i, j, k, seed):
    h = (i.astype(np.uint32) * np.uint32(1597334677)) ^ (j.astype(np.uint32) * np.uint32(3812015801)) ^ (k.astype(np.uint32) * np.uint32(2798796415)) ^ np.uint32((seed * 2654435761) & 0xffffffff)
    h = (h ^ (h >> np.uint32(15))) * np.uint32(2246822519); h = (h ^ (h >> np.uint32(13))) * np.uint32(3266489917)
    return h ^ (h >> np.uint32(16))


def noise(P, size=1.0, seed=0):
    """Gradient noise, about -1..1. P is (..., 2 or 3); size is the width of one bump in metres (a number or one per axis)."""
    P = np.asarray(P, float) / size; s = P.shape[:-1]; P = P.reshape(-1, P.shape[-1])
    if P.shape[1] == 2: P = np.c_[P, np.full(len(P), .37)]
    I = np.floor(P).astype(np.int64); f = P - I; u = f * f * f * (f * (f * 6 - 15) + 10); out = np.zeros(len(P))
    with np.errstate(over="ignore"):
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    h = _hash(I[:, 0] + a, I[:, 1] + b, I[:, 2] + c, seed)
                    gx, gy, gz = ((h & 1023) / 511.5 - 1), ((h >> 10 & 1023) / 511.5 - 1), ((h >> 20 & 1023) / 511.5 - 1)
                    w = (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2])
                    out += w * (gx * (f[:, 0] - a) + gy * (f[:, 1] - b) + gz * (f[:, 2] - c))
    return (out * 1.5).reshape(s)


def fbm(P, size=1.0, octaves=4, seed=0, gain=.5):
    t, a = 0, 1.0; size = np.asarray(size, float)
    for o in range(octaves): t = t + a * noise(P, size / 2 ** o, seed + o * 17); a *= gain
    return t
def ridged(P, size=1.0, octaves=3, seed=0, gain=.5):
    t, a = 0, 1.0; size = np.asarray(size, float)
    for o in range(octaves): t = t + a * (1 - 2 * np.abs(noise(P, size / 2 ** o, seed + o * 13))); a *= gain
    return t
def cells(P, size=1.0, seed=0):
    """Distance to the nearest scattered point and that point's own number, in cell widths."""
    P = np.asarray(P, float) / size; s = P.shape[:-1]; P = P.reshape(-1, P.shape[-1])
    if P.shape[1] == 2: P = np.c_[P, np.zeros(len(P))]
    I = np.floor(P).astype(np.int64); best, who = np.full(len(P), 9.0), np.zeros(len(P))
    with np.errstate(over="ignore"):
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for c in (-1, 0, 1):
                    h = _hash(I[:, 0] + a, I[:, 1] + b, I[:, 2] + c, seed)
                    q = np.c_[I[:, 0] + a + (h & 1023) / 1023., I[:, 1] + b + (h >> 10 & 1023) / 1023., I[:, 2] + c + (h >> 20 & 1023) / 1023.]
                    d = np.linalg.norm(P - q, axis=1); m = d < best; best[m] = d[m]; who[m] = ((h[m] >> 5) & 4095) / 4095.
    return best.reshape(s), who.reshape(s)
def step(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bump(x, c, w): return np.exp(-((np.asarray(x, float) - c) / w) ** 2)
def lerp(a, b, t): return a + (b - a) * t


# ---------------------------------------------------------------- big or sculpted meshes

class Geo:
    """A mesh from arrays. Corners carry UV (metres) and colour (r wear, g dirt, b random; linear)."""
    def __init__(self, name): self.name, self.mats, self.V, self.loops, self.sizes, self.uv, self.col, self.mi, self.sm, self.n, self.hulls = name, [], [], [], [], [], [], [], [], 0, []
    def slot(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def faces(self, V, F, mat, uv=None, col=(0, 0, .5), smooth=True, uvscale=1.0):
        """V (n,3), F (m,3 or 4). uv: per vertex (n,2) or None for box mapping; col: per vertex (n,3) or one colour."""
        V, F = np.asarray(V, float), np.asarray(F, int); k = F.shape[1]
        if uv is None:
            a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; N = np.abs(np.cross(b - a, c - a)); ax = N.argmax(1); r = np.array([[1, 2], [0, 2], [0, 1]])[ax]; P = V[F]
            luv = np.take_along_axis(P, np.repeat(r[:, None, :], k, 1), 2) * uvscale
        else: luv = np.asarray(uv, float)[F]
        col = np.asarray(col, float); lc = np.broadcast_to(col, (len(F), k, 3)) if col.ndim == 1 else col[F]
        self.V.append(V); self.loops.append((F + self.n).ravel()); self.sizes.append(np.full(len(F), k)); self.uv.append(luv.reshape(-1, 2)); self.col.append(lc.reshape(-1, 3)); self.mi.append(np.full(len(F), self.slot(mat))); self.sm.append(np.full(len(F), smooth)); self.n += len(V)
        return self
    def grid(self, P, mat, uv=None, col=(0, 0, .5), flip=False, wrap=False, mask=None, **k):
        """P (rows, columns, 3). mask: which cells to keep (rows-1, columns-1)."""
        P = np.asarray(P, float); ny, nx = P.shape[:2]; i = np.arange(ny * nx).reshape(ny, nx)
        if wrap: i = np.c_[i, i[:, :1]]
        F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)
        F = F[mask] if mask is not None else F.reshape(-1, 4)
        if flip: F = F[:, ::-1]
        col = np.asarray(col, float)
        return self.faces(P.reshape(-1, 3), F, mat, None if uv is None else np.asarray(uv, float).reshape(-1, 2), col if col.ndim == 1 else col.reshape(-1, 3), **k)
    def split(self, P, A, B, uv, col, f, at=.5, flip=False, mask=None):
        """A grid in two materials: B where the field f is above `at`, with a clean line between them instead of a staircase."""
        P, uv, col, f = np.asarray(P, float), np.asarray(uv, float), np.asarray(col, float), np.asarray(f, float) - at; f = np.where(np.abs(f) < 1e-3, 1e-3, f); on = (f > 0).astype(int); n = on[:-1, :-1] + on[1:, :-1] + on[:-1, 1:] + on[1:, 1:]; keep = np.ones_like(n, bool) if mask is None else mask
        if (keep & (n == 0)).any(): self.grid(P, A, uv, col, flip=flip, mask=keep & (n == 0))
        if (keep & (n == 4)).any(): self.grid(P, B, uv, col, flip=flip, mask=keep & (n == 4))
        X = np.concatenate([P, uv, col], -1); V = {A: [], B: []}; F3 = {A: [], B: []}
        for j, i in zip(*np.nonzero(keep & (n > 0) & (n < 4))):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q[::-1] if flip else q
            for mat, sg in ((B, 1), (A, -1)):
                out = []
                for a, b in zip(q, q[1:] + q[:1]):
                    fa, fb = f[a] * sg, f[b] * sg
                    if fa > 0: out.append(X[a])
                    if (fa > 0) != (fb > 0): t = fa / (fa - fb) if a < b else 1 - fb / (fb - fa); out.append(X[a] + (X[b] - X[a]) * t)
                k = len(V[mat]); V[mat] += out; F3[mat] += [(k, k + t, k + t + 1) for t in range(1, len(out) - 1)]
        for mat in (A, B):
            if F3[mat]: v = np.array(V[mat]); self.faces(v[:, :3], F3[mat], mat, v[:, 3:5], v[:, 5:8])
        return self
    def take(self, o, mat=None, m=None, col=None):
        """Takes the faces of a Blender object (or bmesh made into one)."""
        me = o.data if hasattr(o, "data") else o; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        if m is not None: V = V @ np.array(m.to_3x3()).T + np.array(m.translation)
        F = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", F); S = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_total", S)
        uv = np.zeros(len(F) * 2)
        if me.uv_layers: me.uv_layers.active.data.foreach_get("uv", uv)
        self.V.append(V); self.loops.append(F + self.n); self.sizes.append(S); self.uv.append(uv.reshape(-1, 2)); self.n += len(V)
        c = np.zeros((len(F), 3)) + (0, 0, .5) if col is None else (np.broadcast_to(np.asarray(col, float), (len(F), 3)) if np.ndim(col) == 1 else np.asarray(col, float)[F]); self.col.append(c)
        idx = np.empty(len(S), int); me.polygons.foreach_get("material_index", idx); names = [x.name for x in me.materials if x] or [mat]
        self.mi.append(np.full(len(S), self.slot(mat)) if mat else np.array([self.slot(n) for n in names])[np.minimum(idx, len(names) - 1)]); self.sm.append(np.ones(len(S), bool)); return self
    def hull(self, size, at=(0, 0, 0), rot=(0, 0, 0)): self.hulls.append((size, xf(at, rot))); return self
    def build(self):
        me = bpy.data.meshes.new(self.name); V, L, S = np.concatenate(self.V), np.concatenate(self.loops), np.concatenate(self.sizes)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L.astype(np.int32)); me.polygons.add(len(S))
        me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(S)[:-1]].astype(np.int32)); me.polygons.foreach_set("material_index", np.concatenate(self.mi).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.concatenate(self.sm))
        me.uv_layers.new(name="UV").data.foreach_set("uv", np.concatenate(self.uv).ravel())
        c = np.c_[np.clip(np.concatenate(self.col), 0, 1), np.ones(len(L))]; me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color", c.ravel().astype(np.float32))
        for m in self.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.validate(); me.update(); o = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(o); self.tris = int((S - 2).sum()); return o
    def done(self, collide="mesh"):
        o = self.build(); kit.export(o, self.hulls if collide == "boxes" else None, collide); print(f"  {self.name}: {self.tris} tris, {self.mats}"); return o


def dirt_of(P, reach=.3):
    """How deep each point of a height grid lies among its neighbours: 0 on ridges, 1 in hollows. P (ny,nx) heights."""
    H = P.copy()
    for _ in range(6): H = (np.roll(H, 1, 0) + np.roll(H, -1, 0) + np.roll(H, 1, 1) + np.roll(H, -1, 1) + H) / 5
    return np.clip((H - P) / reach, 0, 1)


# ---------------------------------------------------------------- wood. The scan is nine boards side by side: each of ours is cut from one of them.

JOINTS = (.125, .342, .558, .783, 1.008, 1.233, 1.458, 1.683, 1.904)


def _wood(a, rings, mat, m, wear_at, offset=None, cap=True, width=None):
    """Skins between rings of points, with the grain along the rings' axis."""
    b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); fw = b.faces.layers.float.new("wear"); R = [[b.verts.new(p) for p in r] for r in rings]; n = len(R[0])
    k = rnd.randrange(8); v0 = rnd.random() * 2; girth = [0.0]
    for j in range(n): girth.append(girth[-1] + (Vector(rings[0][(j + 1) % n]) - Vector(rings[0][j])).length)
    room = .200; run = 0.0
    tri = lambda g: JOINTS[k] + .010 + abs((g + .07) % (2 * room) - room)         # back and forth over one board of the scan, never over a gap
    for i in range(len(R) - 1):
        l = (Vector(rings[i + 1][0]) - Vector(rings[i][0])).length if i else 0; l = sum((Vector(q) - Vector(p)).length for p, q in zip(rings[i], rings[i + 1])) / n
        for j in range(n):
            f = b.faces.new((R[i][j], R[i][(j + 1) % n], R[i + 1][(j + 1) % n], R[i + 1][j])); f[fw] = wear_at(i, j)
            for lp, uv in zip(f.loops, ((tri(girth[j]), v0 + run), (tri(girth[j + 1]), v0 + run), (tri(girth[j + 1]), v0 + run + l), (tri(girth[j]), v0 + run + l))): lp[luv].uv = uv
        run += l
    if cap:
        for r, f in ((R[0], b.faces.new(R[0][::-1])), (R[-1], b.faces.new(R[-1]))):
            f[fw] = .5; c = sum((v.co for v in r), Vector()) / n
            for l in f.loops: l[luv].uv = (tri((l.vert.co - c).x), v0 + (l.vert.co - c).length * .1)
    a.add(b, mat, m, uv="kept"); return a


def plank(a, L, w=.18, t=.025, at=(0, 0, 0), rot=(0, 0, 0), mat="WarPlank", m=None, warp=.012, chip=.006, broken=(False, False), nails=(), seed=None, step_=.055):
    """A sawn board: length along x, width along y, thickness along z, middle at the origin. broken: which ends are splintered."""
    s = rnd.randrange(9999) if seed is None else seed; n = max(6, round(L / step_)); q = random.Random(s)
    e = min(.006, t * .3); sec = [(-w / 2 + e, -t / 2), (-w / 6, -t / 2), (w / 6, -t / 2), (w / 2 - e, -t / 2), (w / 2, -t / 2 + e), (w / 2, t / 2 - e), (w / 2 - e, t / 2), (w / 6, t / 2), (-w / 6, t / 2), (-w / 2 + e, t / 2), (-w / 2, t / 2 - e), (-w / 2, -t / 2 + e)]
    S = np.array(sec); X = np.linspace(-L / 2, L / 2, n + 1); P = np.zeros((n + 1, 12, 3)); P[..., 0] = X[:, None]; P[..., 1] = S[None, :, 0]; P[..., 2] = S[None, :, 1]
    edge = np.abs(P[..., 1]) / (w / 2); N3 = P + (s * 1.37, s * .71, 0)
    P[..., 1] += np.sign(P[..., 1]) * np.minimum(0, noise(N3 * (1, .3, .3), .16, 5) * chip * 2 + chip * .4 * noise(N3 * (1, 1, .3), .05, 9)) * (edge > .8)
    P[..., 1] += noise(np.stack([X + s, X * 0], -1), L * .7, 3)[:, None] * warp * .6
    P[..., 2] += (noise(np.stack([X + s, X * 0 + 5], -1), L * .6, 4) * warp)[:, None] + (X / L * q.uniform(-1, 1) * warp * 1.6)[:, None] * P[..., 1] / (w / 2) + (P[..., 1] / (w / 2)) ** 2 * q.uniform(-.3, .5) * warp * .4
    for end, yes in ((0, broken[0]), (-1, broken[1])):
        sg = -1 if end == 0 else 1
        if yes:
            spl = np.array([q.uniform(-.14, .05) + .05 * math.sin(S[j, 0] / w * 9 + s) for j in range(12)])
            for r, f in ((0, 1), (1, .55), (2, .25)):
                i = r if end == 0 else n - r; P[i, :, 0] += sg * spl * f * min(1, w / .12)
                if r == 0: P[i, :, 2] *= .35; P[i, :, 2] += noise(P[i] * 1.0 + s, .03, 2) * t * .5
        else: P[end, :, 0] += sg * noise(P[end] + s, .08, 2) * .004
    worn = lambda i, j: 1.0 if j in (3, 4, 5, 9, 10, 11) or (i < 2 and broken[0]) or (i > n - 3 and broken[1]) else .25
    M = m or xf(at, rot); _wood(a, [[tuple(p) for p in r] for r in P], mat, M, worn)
    for x, y in nails: a.add(_nail(), "BlackSteel", M @ Matrix.Translation((x, y, float(np.interp(x, X, P[:, 7:9, 2].mean(1))))))
    return a


def _nail():
    b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=8, radius1=.0055, radius2=.0035, depth=.0035); return b


def log(a, A, B, r=.065, mat="WarLog", taper=.9, seg=22, rough=.10, broken=False, seed=None, step_=.09, sharp=False):
    """A round post from A to B. rough: how uneven, as a part of r. sharp: hewn to a point at A."""
    s = rnd.randrange(9999) if seed is None else seed; A, B = Vector(A), Vector(B); d = B - A; L = d.length; n = max(4, round(L / step_)); z = d.normalized(); x = z.orthogonal().normalized(); y = z.cross(x)
    T = np.linspace(0, 1, n + 1); Th = np.linspace(0, 2 * PI, seg, endpoint=False); C, S = np.cos(Th), np.sin(Th)
    Q = np.stack([np.broadcast_to(C, (n + 1, seg)) * .5, np.broadcast_to(S, (n + 1, seg)) * .5, np.broadcast_to(T[:, None] * L, (n + 1, seg))], -1) + (s * .37, s * .91, 0)
    R = r * lerp(1, taper, T)[:, None] * (1 + rough * fbm(Q, (.4, .4, .9), 3, 1) + rough * .6 * noise(Q, (.16, .16, 1.4), 7))
    R = R * (1 - .16 * np.clip(1 - np.abs(noise(Q, (.075, .075, 1.6), 11)) * 9, 0, 1) + .03 * noise(Q, (.05, .05, .25), 12))            # the cracks of drying
    off = np.stack([noise(np.stack([T * L + s, T * 0 + k], -1), L * .6, 8) * r * .45 for k in (0, 5)], -1)
    along = np.repeat(T[:, None] * L, seg, 1)
    if sharp:
        for i in range(min(4, n)): R[i] *= (.10, .42, .74, .95)[i]
    if broken:
        sp = (noise(Q[-1] * (1, 1, 0), .16, 3) + .6 * noise(Q[-1] * (1, 1, 0), .07, 4)) * r * 2.6
        for k, f in enumerate((1, .5, .2)): along[-1 - k] += sp * f
        R[-1] *= .72
    else: R[-1] *= .93; R[0] *= .93 if not sharp else 1
    rings = [[tuple(A + x * (R[i, j] * C[j] + off[i, 0]) + y * (R[i, j] * S[j] + off[i, 1]) + z * along[i, j]) for j in range(seg)] for i in range(n + 1)]
    return _wood(a, rings, mat, None, lambda i, j: 1.0 if i >= n - 1 or i == 0 else .35 + .65 * max(0, float(noise([[j * .7, i * .3 + s]], 1.0, 2)[0])))


# ---------------------------------------------------------------- broken concrete and stone

def chunk(size, seed=1, cuts=7, rough=.02, sub=.05, mats=("WarBunker", "WarAggregate"), rebar=0):
    """A lump broken out of a slab: the old faces stay flat, the broken ones are rough and full of gravel. Returns a bmesh with two material numbers."""
    q = random.Random(seed); sx, sy, sz = size; b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1)))
    bmesh.ops.bevel(b, geom=b.edges[:], offset=min(size) * .03, segments=1, affect="EDGES")
    for _ in range(cuts):
        n = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, .45))).normalized(); reach = abs(n.x) * sx / 2 + abs(n.y) * sy / 2 + abs(n.z) * sz / 2
        c = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=n * reach * q.uniform(.42, .86), plane_no=n, clear_outer=True, dist=1e-6)
        es = [g for g in c["geom_cut"] if isinstance(g, bmesh.types.BMEdge) and g.is_boundary]
        if es:
            for f in bmesh.ops.holes_fill(b, edges=es, sides=0)["faces"]: f.material_index = 1
    bmesh.ops.triangulate(b, faces=b.faces)
    for _ in range(7):
        es = [e for e in b.edges if e.calc_length() > sub]
        if not es: break
        bmesh.ops.subdivide_edges(b, edges=es, cuts=1, use_grid_fill=False); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
    b.normal_update(); V = np.array([v.co for v in b.verts]); raw = np.array([1.0 if any(f.material_index for f in v.link_faces) else 0.0 for v in b.verts]); N = np.array([v.normal for v in b.verts]); P = V + seed * 3.1
    d, w = cells(P, .045, seed); D = raw * (fbm(P, .22, 4, seed) * rough * 1.6 + np.maximum(0, .42 - d) * .022 * (w > .35)) + (1 - raw) * fbm(P, .12, 2, seed) * rough * .10
    edge = np.array([1.0 if 0 < sum(f.material_index for f in v.link_faces) < len(v.link_faces) else 0.0 for v in b.verts]); D -= edge * rough * np.maximum(0, fbm(P, .08, 2, seed + 5)) * .9
    for v, dd, nn in zip(b.verts, D, N): v.co += Vector(nn) * float(dd)
    return b


def add_chunk(a, b, m=None, mats=("WarBunker", "WarAggregate"), wear=.25):
    """Puts a chunk in an Asset with its two surfaces."""
    b.normal_update()
    for i, mat in enumerate(mats):
        c = b.copy(); bmesh.ops.delete(c, geom=[f for f in c.faces if f.material_index != i], context="FACES")
        if c.faces: a.add(c, mat, m, wear_all=wear)
        else: c.free()
    b.free(); return a


def rebar(a, pts, r=.007, mat="WarRust"):
    """A bent ribbed bar."""
    P = [Vector(p) for p in pts]; Q = []
    for i in range(len(P) - 1):
        for t in np.linspace(0, 1, 7)[:-1]:
            p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            Q.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    Q.append(P[-1]); L = sum((b - a_).length for a_, b in zip(Q, Q[1:])); n = max(2, int(L / .012)); F = [];
    cum = np.r_[0, np.cumsum([(b - a_).length for a_, b in zip(Q, Q[1:])])]; A = np.array(Q)
    for t in np.linspace(0, L, n + 1): F.append(tuple(np.interp(t, cum, A[:, k]) for k in range(3)))
    return a.tube(F, lambda t: r * (1.16 if int(round(t * n)) % 2 else 1.0), mat, seg=8, wear_all=.4)


# ---------------------------------------------------------------- wire and rope

def wires(g, lines, r, mat, sides=4, col=(.6, .2, .5), closed=False):
    """Many thin tubes at once. lines: (count, points, 3), all equally long. g is a Geo."""
    P = np.asarray(lines, float); n, k = P.shape[:2]; T = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if closed else np.gradient(P, axis=1); T /= np.maximum(np.linalg.norm(T, axis=-1, keepdims=True), 1e-9)
    ref = np.where(np.abs(T[..., 2:3]) > .9, (1.0, 0, 0), (0, 0, 1.0)); A = np.cross(T, ref); A /= np.maximum(np.linalg.norm(A, axis=-1, keepdims=True), 1e-9); B = np.cross(T, A); th = np.arange(sides) / sides * 2 * PI
    R = np.asarray(r, float); R = np.broadcast_to(R if R.ndim == 2 else R.reshape(1, 1) if R.ndim == 0 else R[:, None], (n, k))
    V = P[:, :, None] + (A[:, :, None] * np.cos(th)[None, None, :, None] + B[:, :, None] * np.sin(th)[None, None, :, None]) * R[:, :, None, None]
    run = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1); idx = np.arange(n * k * sides).reshape(n, k, sides); i2 = np.roll(idx, -1, 2); j = np.roll(idx, -1, 1) if closed else None
    a, b, c, d = (idx, i2, np.roll(i2, -1, 1), j) if closed else (idx[:, :-1], i2[:, :-1], i2[:, 1:], idx[:, 1:]); F = np.stack([a, b, c, d], -1).reshape(-1, 4)
    uv = np.stack([np.broadcast_to(run[:, :, None], (n, k, sides)), np.broadcast_to(th[None, None] * .01, (n, k, sides))], -1).reshape(-1, 2); rb = np.random.default_rng(n * 7 + k).random(n)
    C = np.empty((n, k, sides, 3)); C[..., 0], C[..., 1], C[..., 2] = col[0], col[1], rb[:, None, None]
    return g.faces(V.reshape(-1, 3), F[:, ::-1], mat, uv, C.reshape(-1, 3))


# ---------------------------------------------------------------- sandbags: filled cloth, dropped one on the other

class Bags:
    def __init__(self, step_=.036):
        for o in [o for o in bpy.data.objects if o.collision]: bpy.data.objects.remove(o)                        # another pile's bags would still push these
        self.step, self.done, self.drawn = step_, [], []
    def wall(self, size, at): self.done.append(kit.block(size, at, bev=0)); return self
    def drop(self, x, y, yaw=0, size=(.64, .37), fill=1.0, z=None, frames=42, tilt=0):
        q = rnd; size = (size[0] * q.uniform(.95, 1.04), size[1] * q.uniform(.95, 1.04)); vol = .0190 * fill * q.uniform(.88, 1.06) * (size[0] * size[1]) / (.64 * .37); o = kit.pillow("bag", *size, self.step); sd = q.random() * 90
        for v in o.data.vertices: a, b = v.co.x / (size[0] / 2), v.co.y / (size[1] / 2); v.co.z = math.copysign(.045 * (1 - a ** 4) * (1 - b ** 4), v.co.z) if abs(v.co.z) > 1e-6 else .004 * math.sin(a * 5 + sd)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); top = 0.0
        for k in self.done:                                                          # rest it just above what is already there
            if k.name.startswith("solid"): continue
            for u in np.linspace(-.46, .46, 7):
                for v in np.linspace(-.42, .42, 5):
                    p = Vector((x + c * u * size[0] - s * v * size[1], y + s * u * size[0] + c * v * size[1], 9)); hit = k.ray_cast(p, Vector((0, 0, -1)))
                    if hit[0]: top = max(top, hit[1].z)
        o.matrix_world = Matrix.Translation((x, y, (top if z is None else z) + .060)) @ Matrix.Rotation(math.radians(yaw + q.uniform(-3, 3)), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "Y"); bpy.context.view_layer.update(); box = [o.matrix_world @ Vector(v) for v in o.bound_box]
        for k in self.done:                                                          # only neighbours matter
            near = k.name.startswith("solid") or (Vector(k["mid"]) - o.location).length < .95; m = k.modifiers.get("Hit"); m.show_viewport = m.show_render = near
            if k.collision: k.collision.use = near
        m = o.modifiers.new("Cloth", "CLOTH"); t = m.settings; t.quality, t.mass, t.air_damping = 7, .3, 3; t.tension_stiffness = t.compression_stiffness = 30; t.shear_stiffness, t.bending_stiffness = 15, 1.5; t.tension_damping = t.compression_damping = 12; t.bending_damping = 1
        t.use_pressure = t.use_pressure_volume = True; t.target_volume, t.uniform_pressure_force, t.pressure_factor, t.fluid_density = vol, 0, 1800, 12; h = m.collision_settings; h.distance_min, h.collision_quality = .004, 3; m.point_cache.frame_start, m.point_cache.frame_end = 1, frames; sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames
        for f in range(1, frames + 1): sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bpy.data.objects.remove(o); sc.frame_set(1); b = bpy.data.objects.new("B", me); bpy.context.collection.objects.link(b); kit.solid(b, .004, 30); b["mid"] = list(sum((v.co for v in me.vertices), Vector()) / len(me.vertices)); b["n"] = [round(size[0] / self.step), round(size[1] / self.step)]; self.done.append(b); self.drawn.append(b); bpy.context.view_layer.update(); return b
    def into(self, g, mat="WarHessian", wet=.5, m=None, fine=1):
        """Sewn ends, creases and dirt; then into the Geo."""
        for b in self.drawn:
            nx, ny = b["n"]; sd = rnd.random() * 50; tint = rnd.random(); raw = np.array([v.co for v in b.data.vertices]); cen = raw.mean(0)
            row0 = [j * (nx + 1) + nx for j in range(ny + 1)]; inner = [max(0, i - 1) for i in row0]; E = raw[row0]; out_ = E - raw[inner]; out_ /= np.maximum(np.linalg.norm(out_, axis=1, keepdims=True), 1e-6)           # the hem at one end
            o = b.copy(); o.data = b.data.copy(); bpy.context.collection.objects.link(o); o.modifiers.clear()
            if fine: kit.smooth(o, fine)
            me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); N = np.empty_like(V).ravel(); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
            uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); U = np.zeros((len(V), 2)); U[li] = uv; w, h = raw.ptp(0)[:2] if hasattr(raw, "ptp") else (np.ptp(raw[:, 0]), np.ptp(raw[:, 1]))
            uu, vv = (U[:, 0] % (nx * self.step + .37001)) , U[:, 1]; L, H = nx * self.step, ny * self.step; end = np.exp(-np.minimum(np.abs(U[:, 0] % L), L - np.abs(U[:, 0] % L)) / .07); rim = np.exp(-np.minimum(vv, H - vv) / .045)
            d = .0035 * fbm(V + sd, .11, 3, 1) + .0055 * ridged(np.c_[U[:, 0] * 1.2, U[:, 1] * 5, U[:, 0] * 0 + sd], .16, 2, 2) * end + .004 * ridged(np.c_[U[:, 0] * 5, U[:, 1] * 1.2, U[:, 0] * 0 + sd], .18, 2, 3) * rim
            V = V + N * d[:, None]; me.vertices.foreach_set("co", V.ravel()); under = np.clip(-N[:, 2] * .6 + .25, 0, 1)
            C = np.stack([np.clip(wet * (.5 + noise(V + sd, .22, 4)) + .35 * rim, 0, 1), np.clip(under + .35 * fbm(V, .3, 2, 5) + .25 * rim, 0, 1), np.full(len(V), tint)], -1); g.take(o, mat, m, C); bpy.data.objects.remove(o)
            k = 26; T = np.linspace(0, 1, (len(row0) - 1) * 2 + 1); B = np.stack([np.interp(T, np.linspace(0, 1, len(row0)), E[:, i]) for i in range(3)], -1); O = np.stack([np.interp(T, np.linspace(0, 1, len(row0)), out_[:, i]) for i in range(3)], -1); J = np.stack([T * 0, T * 0, noise(np.c_[T * 3 + sd, T * 0], .35, 6) * .012], -1)
            R = np.stack([B - O * .008, B + O * .014 + J * .5, B + O * (.028 + .006 * noise(np.c_[T * 9, T * 0 + sd], .5, 7))[:, None] + J]); UV = np.stack([np.broadcast_to(np.array([0, .02, .035])[:, None], (3, len(T))), np.broadcast_to(T[None] * H, (3, len(T)))], -1)
            if m is not None: R = R @ np.array(m.to_3x3()).T + np.array(m.translation)
            for f in (False, True): g.grid(R + (0, 0, -.0012 if f else .0012), mat, UV, (.5, .45, tint), flip=f)
        return g


def fold(g, a, ao=.08):
    """Finishes an Asset and takes it into a Geo, wear and dirt included, so that both kinds of modelling end in one mesh."""
    keep = kit.export; kit.export = lambda *_: None; name, a.name = a.name, a.name + "_part"
    try: o = a.done("none", ao=ao)
    finally: kit.export = keep
    dg = bpy.context.evaluated_depsgraph_get(); g.take(o); cl = o.data.color_attributes["Col"].data; c = np.empty(len(cl) * 4, np.float32); cl.foreach_get("color", c); g.col[-1] = c.reshape(-1, 4)[:, :3].astype(float); g.hulls += a.hulls; bpy.data.objects.remove(o); return g


def patch(g, o, u, v, mat, step_=.08, amp=.004, size=.5, seed=1, wet=0.0, dirt=None, raw=(), inside=None, keep=None):
    """A flat concrete (or other) surface from corner o along u and v, a little uneven; normal is u x v. raw: (point, radius, depth) places where it has come off."""
    o, u, v = np.array(o, float), np.array(u, float), np.array(v, float); U, V = np.linalg.norm(u), np.linalg.norm(v); n = np.cross(u, v); n /= np.linalg.norm(n); nu, nv = max(1, round(U / step_)), max(1, round(V / step_))
    s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); P = o + s[..., None] * u + t[..., None] * v; d = amp * fbm(P, size, 3, seed); R = np.zeros_like(s); rim = np.minimum.reduce([s * U, (1 - s) * U, t * V, (1 - t) * V]); hold = step(0, .12, rim)
    for c, rad, dep in raw: q = np.linalg.norm(P - np.array(c, float), axis=-1) / rad * (1 + .38 * fbm(P, rad * .9, 3, seed + 7)); w = step(1.0, .62, q); d = d - w * dep * (1 + .5 * fbm(P, .13, 3, seed + 9)); R = np.maximum(R, w)
    P = P + n * (d * hold)[..., None]; dk = .25 + .35 * fbm(P, .9, 3, seed + 3) + .45 * np.exp(-rim / .16) if dirt is None else dirt(P, rim); C = np.stack([np.clip(wet if not callable(wet) else wet(P), 0, 1) + 0 * s, np.clip(dk, 0, 1), np.clip(.5 + .5 * fbm(P, 1.8, 2, seed + 4), 0, 1)], -1); UV = np.stack([s * U, t * V], -1) + np.array([o @ u / U, o @ v / V]); return g.split(P, mat, "WarAggregate", UV, C, R, .35, mask=None if keep is None else keep(P)[:-1, :-1])


def cast(g, lo, hi, step_=.07, seed=1, chip=.03, raw=(), mat="WarBunker", taper=None, skip=()):
    """A cast block with worn, chipped edges. raw: (point, radius, depth) shell marks. taper(P) may move its points."""
    lo, hi = np.array(lo, float), np.array(hi, float); mid_ = (lo + hi) / 2
    for ax in range(3):
        for sg in (-1, 1):
            if (ax, sg) in skip: continue
            a, b = [(1, 2), (2, 0), (0, 1)][ax]; na, nb = max(2, round((hi - lo)[a] / step_)), max(2, round((hi - lo)[b] / step_)); e = .012
            la, lb = (np.unique(np.r_[l, l + e, np.linspace(l + e, h - e, n), h - e, h]) for l, h, n in ((lo[a], hi[a], na), (lo[b], hi[b], nb))); A, B = np.meshgrid(la, lb); P = np.empty(A.shape + (3,)); P[..., a], P[..., b], P[..., ax] = A, B, hi[ax] if sg > 0 else lo[ax]
            r = .006 + chip * np.maximum(0, fbm(P, .32, 3, seed) * 1.3 - .1); r = np.minimum(r, (hi - lo).min() * .4)[..., None]; q = np.clip(P, lo + r, hi - r); d = P - q; l = np.linalg.norm(d, axis=-1, keepdims=True); Q = q + d / np.maximum(l, 1e-9) * r; N = np.zeros(3); N[ax] = sg; R = np.zeros(A.shape); edge = np.sum(np.minimum(P - lo, hi - P) < r[..., 0:1] * 1.05 + 1e-6, -1) > 1; broken = step(.010, .020, r[..., 0]) * edge
            Q = Q + N * (.003 * fbm(P, .4, 2, seed + 2) - broken * .006 * np.abs(noise(P, .035, seed + 5)))[..., None]
            for c, rad, dep in raw:
                c = np.array(c, float); w = step(1.0, .55, np.linalg.norm(P - c, axis=-1) / rad * (1 + .38 * fbm(P, rad * .9, 3, seed + 7))); inn = mid_ - c; inn = np.where(np.abs(c - mid_) > (hi - lo) / 2 - .06, inn, 0); inn = inn / max(np.linalg.norm(inn), 1e-6); Q = Q + inn * (w * dep * (1 + .5 * fbm(P, .12, 3, seed + 9)))[..., None]; R = np.maximum(R, w)
            if taper: Q = taper(Q)
            C = np.stack([.0 * R, np.clip(.25 + .35 * fbm(P, .7, 3, seed + 3) + .35 * (N[2] < -.5), 0, 1), np.clip(.5 + .5 * fbm(P, 1.5, 2, seed + 4), 0, 1)], -1); UV = np.stack([A, B], -1) if ax == 2 else np.stack([B, A], -1) if ax == 1 else np.stack([A, B], -1)
            g.split(Q, mat, "WarAggregate", UV, C, np.maximum(R / .7, broken), .5, flip=sg < 0)
    return g


def bars(g, P, r=.008, mat="WarRust"):
    """Reinforcement: ribbed rods through smooth curves. P: list of (points, 3)."""
    for p in P:
        p = np.array(p, float); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(6, int(cum[-1] / .016)); s = np.linspace(0, cum[-1], n); q = np.stack([np.interp(s, cum, p[:, k]) for k in range(3)], -1)
        for _ in range(6): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        wires(g, [q], (r * (1 + .13 * (np.arange(n) % 2)))[None], mat, 7, (.45, .35, .5))
    return g
