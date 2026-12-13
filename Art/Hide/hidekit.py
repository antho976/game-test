"""What the basement needs on top of Art/Home/kit.py: warped and subdivided parts, painted vertex colours, walls with damage,
boards that take one plank out of a scan, straps, quilts, and cloth that is a little too big for what it holds."""
import bpy, bmesh, math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Home"))
import kit
from kit import Asset, rr, rect, put, flat, grid, cushion, pillow, block, simulate, smooth, thicken, seam_loops, solid, xf
from mathutils import Matrix, Vector, noise, geometry, bvhtree

PI = math.pi
V = Vector
def ns(p, s=1.0, o=3, seed=0.0): return noise.fractal(V(p) * s + V((seed * 7.13, seed * 3.71, seed * 1.37)), 1.0, 2.0, o)      # about -1..1
def ss(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t


# ---------------------------------------------------------------- an Asset that can be bent, dented and painted

class A(Asset):
    """Extra keywords for every shape: sub=(dx, dy, dz) cuts it into pieces that long; warp=f(point)->point moves them."""
    def add(self, b, mat, m=None, grain="x", sub=None, warp=None, **k):
        if sub:
            for ax, s in enumerate(sub if isinstance(sub, (tuple, list)) else (sub,) * 3):
                if not s or not b.verts: continue
                lo, hi = min(v.co[ax] for v in b.verts), max(v.co[ax] for v in b.verts); n = int(round((hi - lo) / s))
                for i in range(1, n):
                    p, q = [0, 0, 0], [0, 0, 0]; p[ax] = lo + (hi - lo) * i / n; q[ax] = 1
                    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=q, dist=1e-6)
        if warp:
            M = m or Matrix(); I = M.inverted()
            for v in b.verts: v.co = I @ V(warp(M @ v.co))
        return super().add(b, mat, m, grain, **k)

    def done(self, collide="hull", ao=.10, sharp=50, paint=None):
        """paint(co, normal, r, g, slot) -> (r, g): what the engine gets, after the usual wear and dirt."""
        global PAINT; PAINT = paint
        try: return super().done(collide, ao, sharp)
        finally: PAINT = None


PAINT = None
_export = kit.export
def export(o, boxes, collide):
    if PAINT:
        me = o.data; c = me.color_attributes["Col"]; n = len(me.loops); col = np.empty(n * 4, np.float32); c.data.foreach_get("color", col); col = col.reshape(-1, 4)
        vi = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", vi); names = [m.name for m in me.materials]; memo = {}
        for f in me.polygons:
            for l in f.loop_indices:
                v = int(vi[l]); key = (v, f.material_index)
                if key not in memo: memo[key] = PAINT(me.vertices[v].co, me.vertices[v].normal, float(col[l, 0]), float(col[l, 1]), names[f.material_index])
                col[l, 0], col[l, 1] = memo[key]
        c.data.foreach_set("color", np.clip(col, 0, 1).reshape(-1))
    return _export(o, boxes, collide)
kit.export = export


def wobble(amp, scale=3.0, seed=0.0, o=2):
    return lambda p: p + V((ns(p, scale, o, seed), ns(p, scale, o, seed + 5), ns(p, scale, o, seed + 9))) * amp
def dents(*ds):
    """Each dent: (centre, radius, push vector)."""
    def f(p):
        p = V(p)
        for c, r, d in ds:
            q = (p - V(c)).length / r
            if q < 1: p = p + V(d) * (1 - ss(0, 1, q)) * (1 + .35 * ns(p, 4 / r, 2))
        return p
    return f
def chain(*fs):
    def f(p):
        for g in fs: p = g(p)
        return p
    return f


# ---------------------------------------------------------------- paths

def catmull(pts, n=8, closed=False):
    P = [V(p) for p in pts]; Q = []; N = len(P)
    for i in range(N if closed else N - 1):
        if closed: a, b, c, d = P[i - 1], P[i], P[(i + 1) % N], P[(i + 2) % N]
        else: b, c = P[i], P[i + 1]; a = P[i - 1] if i else b * 2 - c; d = P[i + 2] if i + 2 < N else c * 2 - b
        for k in range(n):
            t = k / n; Q.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed: Q.append(P[-1])
    return Q


def strap(a, pts, w, t, mat, side=(1, 0, 0), n=8, wave=0.0, closed=False, **k):
    """Flat webbing along a path. side: which way its width lies, one vector or one for each point. UV along and across."""
    P = catmull(pts, n, closed); S = [V(side)] * len(P) if not isinstance(side[0], (tuple, list, Vector)) else catmull(side, n, closed)
    b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); R, run = [], [0.0]
    for i, p in enumerate(P):
        T = (P[(i + 1) % len(P)] - P[i - 1]) if closed else (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])
        T.normalize(); s = (S[i] - T * S[i].dot(T)).normalized(); N = T.cross(s)
        if wave: p = p + N * wave * ns(p, 14, 2); s = (s + N * wave * 9 * ns(p, 9, 1, 3)).normalized()
        R.append([b.verts.new(p + s * (w / 2 * x) + N * (t / 2 * y)) for x, y in ((-1, -.4), (-.94, -1), (.94, -1), (1, -.4), (1, .4), (.94, 1), (-.94, 1), (-1, .4))])
        if i: run.append(run[-1] + (p - P[i - 1]).length)
    vs = (0, .03, .97, 1, 1, .97, .03, 0, 0); N_ = len(R) if closed else len(R) - 1
    for i in range(N_):
        B, u2 = R[(i + 1) % len(R)], run[i + 1] if i + 1 < len(run) else run[i] + .01
        for j in range(8):
            f = b.faces.new((R[i][j], R[i][(j + 1) % 8], B[(j + 1) % 8], B[j]))
            for l, uv in zip(f.loops, ((run[i], vs[j] * w), (run[i], vs[j + 1] * w), (u2, vs[j + 1] * w), (u2, vs[j] * w))): l[luv].uv = uv
    if not closed: b.faces.new(R[0][::-1]); b.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return a.add(b, mat, uv="kept", **k)


def buckle(a, at, rot=(0, 0, 0), w=.034, mat="Rubber"):
    """A ladder lock: frame and crossbar, lying in XY, webbing along y."""
    a.sheet(rr(w, .030, .004, 4), [rr(w - .010, .0065, .002, 3, 0, .007), rr(w - .010, .0065, .002, 3, 0, -.006)], .0042, mat, at=at, rot=rot, bev=.0008, seg=1)


# ---------------------------------------------------------------- wood out of T_HideBoard: nine planks of 222 mm, grain along V

def board(a, size, at=(0, 0, 0), rot=(0, 0, 0), mat="HideBoard", bev=.002, rough=.0012, warp=None, seed=None, m=None, sub=.09):
    """A sawn board: size (length, width, thickness), length along x. Its edges wander, its ends are ragged."""
    L, W, T = size; b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((L, W, T, 1)))
    r = kit.rnd; sd = r.random() * 50 if seed is None else seed
    worn = set(bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bev, T * .4), segments=1, profile=.5, affect="EDGES")["faces"])
    fw = b.faces.layers.float.new("wear")
    for f in worn:
        if f.is_valid: f[fw] = 1
    n = int(L / sub)
    for i in range(1, n): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(-L / 2 + L * i / n, 0, 0), plane_no=(1, 0, 0), dist=1e-6)
    luv = b.loops.layers.uv.new("UV"); k = r.randrange(9); w_ = min(W, .19); cu = (.114 + k * .2222); ov = r.random() * 2; b.normal_update()
    for f in b.faces:
        nn = [abs(c) for c in f.normal]; ax = nn.index(max(nn))
        for l in f.loops:
            c = l.vert.co
            if ax == 2: l[luv].uv = (cu + c.y / W * w_, c.x + ov)
            elif ax == 1: l[luv].uv = (cu + c.z + (.04 if c.y > 0 else -.04), c.x + ov)
            else: l[luv].uv = (cu + c.y / W * w_, ov + c.z * .4)
    for v in b.verts:
        c = v.co; q = V((c.x * 2.2 + sd, c.y * 6, c.z * 9)); e = 1 if abs(c.x) > L / 2 - .004 else 0
        v.co = c + V(((ns((c.y * 30, sd, c.z * 20)) * rough * 2.2) * e, ns(q) * rough * 1.6 * (c.y / W * 2), ns((c.x * 3, sd, c.y * 12)) * rough))
    M = (m or Matrix()) @ xf(at, rot)
    return a.add(b, mat, M, uv="kept", warp=warp)


def nail(a, at, rot=(0, 0, 0), r=.0032): a.lathe([(0, .0014), (r * .8, .0012), (r, .0004), (r, -.001)], "HideRust", at, rot, 10)


# ---------------------------------------------------------------- walls

def lines(L, step, fine=(), extra=()):
    """Cuts from 0 to L: `step` apart, finer inside the (from, to, step) zones, and always at `extra`."""
    x, out = 0.0, [0.0]
    while x < L - 1e-6:
        s = min([step] + [f[2] for f in fine if f[0] <= x + 1e-9 < f[1]]); n = min([L] + [f[0] for f in fine if f[0] > x + 1e-6] + [e for e in extra if e > x + 1e-6])
        x = n if x + s * 1.45 > n else x + s; out.append(x)
    return out


def wall(a, o, U, L, H, N, depth, slot, holes=(), step=.035, fine_u=(), fine_v=(), rows=(), ou=0.0, flip=False):
    """A cast surface. o corner, U along it, N out of it (all 3D). depth(u, v) -> metres out; slot(u, v) -> material or None for a gap."""
    o, U, N = V(o), V(U), V(N); Z = V((0, 0, 1)) if abs(N.z) < .5 else U.cross(N) * (-1 if flip else 1)
    eu = [e for h in holes for e in (h[0], h[2])]; ev = [e for h in holes for e in (h[1], h[3])] + list(rows)
    us, vs = lines(L, step, fine_u, eu), lines(H, step, fine_v, ev); b = {}; flipw = U.cross(Z).dot(N) < 0; ix = {}
    D = {(i, j): depth(u, v) for i, u in enumerate(us) for j, v in enumerate(vs)}
    t_ = math.radians(24 if round(ou * 10) % 2 else -27); turn = lambda u, v: (u * math.cos(t_) - v * math.sin(t_) + ou * 3.7, u * math.sin(t_) + v * math.cos(t_) + ou * 1.9)      # so that the stains do not come back at the same height
    for j in range(len(vs) - 1):
        for i in range(len(us) - 1):
            cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if any(h[0] < cu < h[2] and h[1] < cv < h[3] for h in holes): continue
            s = slot(cu, cv, sum(D[q] for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))) / 4)
            if s not in b: b[s] = bmesh.new(); b[s].loops.layers.uv.new("UV"); ix[s] = {}
            B, I = b[s], ix[s]; luv = B.loops.layers.uv["UV"]; q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q[::-1] if flipw else q
            for c in q:
                if c not in I: I[c] = B.verts.new(o + U * us[c[0]] + Z * vs[c[1]] + N * D[c])
            f = B.faces.new([I[c] for c in q])
            for l, c in zip(f.loops, q): l[luv].uv = turn(us[c[0]] + ou, vs[c[1]]) if s == "HideStain" else (us[c[0]] + ou, vs[c[1]])
    for s, B in b.items(): a.add(B, s, uv="kept")


def spall(u0, v0, r, d, seed=0):
    """Where the cover has burst off the steel: a ragged hollow."""
    def f(u, v):
        q = math.hypot(u - u0, (v - v0)); e = r * (1 + .45 * ns((u * 5, v * 5, seed), 1, 3) + .12 * ns((u * 26, v * 26, seed), 1, 2))
        return -d * ss(0, .022, e - q) * (1 - .25 * ns((u * 14, v * 14, seed), 1, 2)) - .006 * ss(0, .01, e - q) * abs(ns((u * 60, v * 60, seed), 1, 2))
    return f


# ---------------------------------------------------------------- cloth

def obj(name, verts, faces, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
    if uvs:
        uv = me.uv_layers.new(name="UV")
        for p in me.polygons:
            for l, vi in zip(p.loop_indices, p.vertices): uv.data[l].uv = uvs[vi] if not callable(uvs) else uvs(p.index, vi)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def skin(name, loops, closed_ends=False, uvs=True):
    """Rings of points to a mesh, ring around = u. The seam is at the first point of each ring."""
    n = len(loops[0]); VV = [p for l in loops for p in l]; F, UV = [], {}
    per = [0.0]
    for j in range(n): per.append(per[-1] + (V(loops[len(loops) // 2][(j + 1) % n]) - V(loops[len(loops) // 2][j])).length)
    run = [0.0]
    for i in range(1, len(loops)): run.append(run[-1] + sum((V(p) - V(q)).length for p, q in zip(loops[i], loops[i - 1])) / n)
    me = bpy.data.meshes.new(name); cor = []
    for i in range(len(loops) - 1):
        for j in range(n): k = (j + 1) % n; F.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j)); cor += [(per[j], run[i]), (per[j + 1], run[i]), (per[j + 1], run[i + 1]), (per[j], run[i + 1])]
    if closed_ends: F += [tuple(range(n))[::-1], tuple((len(loops) - 1) * n + j for j in range(n))]; cor += [(p[0], p[1]) for p in loops[0]][::-1] + [(p[0], p[1]) for p in loops[-1]]
    me.from_pydata([tuple(v) for v in VV], [], F); uv = me.uv_layers.new(name="UV"); [setattr(uv.data[i], "uv", c) for i, c in enumerate(cor)]
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def group(o, name, fn):
    g = o.vertex_groups.new(name=name)
    for v in o.data.vertices:
        w = fn(v.co)
        if w > 0: g.add([v.index], min(1, w), "REPLACE")
    return o


def quilt(o, pitch, amp, base=.006, along=1, margin=.02, size=None):
    """Turns a settled sheet into padding sewn in channels: closed, thick between the seams, thin on them."""
    me = o.data; me.update(); uv = me.uv_layers[0].data; VU = {}
    for p in me.polygons:
        for l, vi in zip(p.loop_indices, p.vertices): VU[vi] = tuple(uv[l].uv)
    W = max(u for u, _ in VU.values()), max(v for _, v in VU.values()); n = len(me.vertices); T, B = [], []; NR = [v.normal.copy() for v in me.vertices]; nb = [[] for _ in range(n)]
    for e in me.edges: i, j = e.vertices; nb[i].append(j); nb[j].append(i)
    for _ in range(5): NR = [(NR[i] + sum((NR[j] for j in nb[i]), V((0, 0, 0))) * .6).normalized() for i in range(n)]      # padding does not follow every small crease
    for v in me.vertices:
        u = VU[v.index]; t = u[along] / pitch; e = min(min(u[0], W[0] - u[0]), min(u[1], W[1] - u[1]))
        puff = abs(math.sin(PI * t)) ** .55 * ss(0, margin * 1.6, e); cr = (u[0] * 34, u[1] * 8, 3) if along else (u[0] * 8, u[1] * 34, 3); h = base / 2 + amp / 2 * puff * (1 + .35 * ns((u[0] * 9, u[1] * 9, 1), 1, 2) + .16 * ns(cr, 1, 2))
        T.append(v.co + NR[v.index] * h); B.append(v.co - NR[v.index] * h * .8)
    F, UV = [], []
    for p in me.polygons: F.append(tuple(p.vertices)); F.append(tuple(i + n for i in p.vertices)[::-1])
    cnt = {}
    for p in me.polygons:
        q = list(p.vertices)
        for a, b in zip(q, q[1:] + q[:1]): cnt[(a, b)] = 1
    for (a, b) in cnt:
        if (b, a) not in cnt: F.append((b, a, a + n, b + n))
    VU.update({i + n: (u[0] + .013, u[1]) for i, u in list(VU.items())}); q = obj(o.name + "q", T + B, F, VU); bpy.data.objects.remove(o)
    return q


def lay(u, v, L, fold=None, r=.035, z=0.0):
    """A sheet lying flat whose far part is folded back over itself along a line. fold: (point, direction into the part that folds)."""
    p = V((u, v)); P0, d = V(fold[0]), V(fold[1]).normalized(); s = (p - P0).dot(d)
    if s <= 0: return V((p.x, p.y, z))
    if s < PI * r: q = p - d * s + d * (r * math.sin(s / r)); return V((q.x, q.y, z + r - r * math.cos(s / r)))
    q = p - d * s - d * (s - PI * r); return V((q.x, q.y, z + 2 * r))


def drop(*objs):
    for o in objs: bpy.data.objects.remove(o)


def body(name, loops, seed=0, lump=.012, lscale=7):
    """What is packed inside: a closed, lumpy solid for cloth to lie on."""
    o = skin(name, loops, True); c = sum((V(v.co) for v in o.data.vertices), V()) / len(o.data.vertices)
    for v in o.data.vertices: d = (v.co - c).normalized(); v.co += d * lump * ns(v.co, lscale, 2, seed)
    return solid(o, .003, 25)


def garment(name, outline, st, gap=.012, slit=None, seed=1):
    """Front and back cut from one outline and sewn along it. outline: (u, v, sewn) corner by corner, sewn for the edge that starts there.
    slit=(v0, v1): the front (layer 1) is open along u = 0 between those heights. Returns the object, u and v in its UVs, the front shifted by 2 m."""
    r = random.Random(seed); P, sewn, E = [], [], []; n = len(outline)
    for i in range(n):
        a, b = V(outline[i][:2]), V(outline[(i + 1) % n][:2]); m = max(1, round((b - a).length / st))
        for q in range(m): P.append(a.lerp(b, q / m)); sewn.append(outline[i][2] or (q == 0 and outline[i - 1][2]))
    N = len(P); E = [(i, (i + 1) % N) for i in range(N)]; mid = []
    if slit:
        m = round((slit[1] - slit[0]) / st); mid = [len(P) + i for i in range(1, m)]; P += [V((0, mix(slit[0], slit[1], i / m))) for i in range(1, m)]; P_ = P
    ring = [P[i] for i in range(N)]; inside = lambda p: geometry.intersect_point_tri_2d is not None and _in(p, ring); lo = [min(p[i] for p in ring) for i in (0, 1)]; hi = [max(p[i] for p in ring) for i in (0, 1)]; j = 0; y = lo[1]
    if slit: P = [P[i] for i in range(N)] + P[N:]; mid = list(range(N, len(P)))
    while y < hi[1]:
        x = lo[0] + (st / 2 if j % 2 else 0)
        while x < hi[0]:
            p = V((x + r.uniform(-.1, .1) * st, y + r.uniform(-.1, .1) * st))
            if inside(p) and min((p - q).length for q in ring) > st * .62 and (not slit or abs(p.x) > st * .62 or not slit[0] - st < p.y < slit[1] + st): P.append(p)
            x += st
        y += st * .87; j += 1
    VV, _, F, *_ = geometry.delaunay_2d_cdt(P, E, [], 1, 1e-6); VV = [V(p) for p in VV]; key = lambda p: (round(p.x, 5), round(p.y, 5)); ix = {key(p): i for i, p in enumerate(P)}; pts, uv, faces, memo = [], {}, [], {}
    for s in (0, 1):
        for f in F:
            c = sum((VV[i] for i in f), V((0, 0))) / len(f); q = []
            for i in f:
                o = ix.get(key(VV[i]), -1); on = 0 <= o < N and sewn[o]; cut = s and slit and abs(VV[i].x) < 1e-4 and slit[0] - 1e-4 <= VV[i].y < slit[1] - 1e-4; kk = (i, 2 if on and not cut else s, (c.x > 0) if cut else None)
                if kk not in memo: memo[kk] = len(pts); pts.append((VV[i].x, 0 if on and not cut else (-gap if s else gap), VV[i].y)); uv[memo[kk]] = (VV[i].x + 2 * s, VV[i].y)
                q.append(memo[kk])
            faces.append(q if s else q[::-1])
    return obj(name, pts, faces, uv)
def _in(p, ring):
    c = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x: c = not c
    return c
def patch(o, where, off=.004, t=.003):
    """A second layer of cloth sewn over part of a settled garment: pockets, plackets."""
    me = o.data; me.update(); uv = me.uv_layers[0].data; keep, VU = [], {}
    for p in me.polygons:
        q = [tuple(uv[l].uv) for l in p.loop_indices]
        if all(where(*c) for c in q): keep.append(p); VU.update(zip(p.vertices, q))
    ids = sorted(VU); ix = {v: i for i, v in enumerate(ids)}; q = obj("patch", [me.vertices[v].co + me.vertices[v].normal * off for v in ids], [tuple(ix[v] for v in p.vertices) for p in keep], {ix[v]: c for v, c in VU.items()}); return thicken(q, t)


def relax(o, k=.5, times=2):
    """Takes the finest buckles out of a settled sheet; the edge keeps its place."""
    me = o.data; n = len(me.vertices); nb = [[] for _ in range(n)]; cnt = {}
    for e in me.edges: i, j = e.vertices; nb[i].append(j); nb[j].append(i)
    for p in me.polygons:
        for e in p.edge_keys: cnt[e] = cnt.get(e, 0) + 1
    rim = {i for e, c in cnt.items() if c == 1 for i in e}; P = [v.co.copy() for v in me.vertices]
    for _ in range(times): P = [P[i] if i in rim else P[i].lerp(sum((P[j] for j in nb[i]), V((0, 0, 0))) / len(nb[i]), k) for i in range(n)]
    for v, p in zip(me.vertices, P): v.co = p
    me.update(); return o
