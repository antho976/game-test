"""What the Street set adds to Art/Home/kit.py: noise, broken edges, ruined concrete, and a finish that paints dirt and wear by rule.
Metres, +Z up. Vertex colour as everywhere: R worn, G dirt, B random per part."""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector, bvhtree, geometry
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../Home"))
import kit
from kit import rr, rect, put, xf, grid, simulate, smooth, thicken

Z0 = 2.4                                     # level of the street
BW, SH = 5.10, 2.95                          # bay and storey: the building system of Halden, see Art/Home/city.py
LIB = None                                   # where the .blend copies go that look.py draws
PI, rad = math.pi, math.radians

# ---------------------------------------------------------------- noise (numpy, any number of points at once)
_p = np.random.RandomState(7).permutation(256); _p = np.concatenate([_p, _p, _p])
_g = np.random.RandomState(8).normal(size=(256, 3)); _g /= np.linalg.norm(_g, axis=1)[:, None]

def noise(P, scale=1.0, octaves=1, seed=0, gain=.5):
    """Gradient noise, about -0.7..0.7. P: (n, 3) or (n, 2). scale: size of one lump in metres."""
    P = np.asarray(P, float); P = np.column_stack([P, np.zeros(len(P))]) if P.shape[1] == 2 else P
    out, amp, Q = np.zeros(len(P)), 1.0, P / scale + np.array([seed * 13.7, seed * 7.3 + .37, seed * 3.1 + .61])
    for _ in range(octaves):
        i = np.floor(Q).astype(int); f = Q - i; i &= 255; w = f * f * f * (f * (f * 6 - 15) + 10); v = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    h = _p[_p[_p[(i[:, 0] + dx) & 255] + ((i[:, 1] + dy) & 255)] + ((i[:, 2] + dz) & 255)]
                    d = f - np.array([dx, dy, dz]); g = (d * _g[h]).sum(1)
                    v = v + g * (w[:, 0] if dx else 1 - w[:, 0]) * (w[:, 1] if dy else 1 - w[:, 1]) * (w[:, 2] if dz else 1 - w[:, 2])
        out += amp * v; amp *= gain; Q = Q * 2.03 + 5.1
    return out * 1.5

def step(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- objects
def mat(name): return bpy.data.materials.get(name) or bpy.data.materials.new(name)

def obj(name, V, F, mats=("StreetWall",), idx=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    for m in mats: me.materials.append(mat(m))
    if idx is not None: me.polygons.foreach_set("material_index", idx)
    me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o

def from_bm(b, name="tmp", mats=("StreetWall",)):
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    for m in mats: me.materials.append(mat(m))
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o

def drop(*os_):
    for o in os_:
        me = o.data; bpy.data.objects.remove(o)
        if me and me.users == 0: bpy.data.meshes.remove(me)

def verts(o): V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); return V.reshape(-1, 3)
def setverts(o, V): o.data.vertices.foreach_set("co", np.asarray(V, float).ravel()); o.data.update()
def normals(o): V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("normal", V); return V.reshape(-1, 3)

def cube(a, b, m="StreetWall", cell=None, rot=None):
    """A box between two corners, cut up into cells so that it can be bent and painted."""
    (x0, y0, z0), (x1, y1, z1) = [[f(p, q) for p, q in zip(a, b)] for f in (min, max)]
    n = [max(1, round((q - p) / cell)) if cell else 1 for p, q in zip((x0, y0, z0), (x1, y1, z1))]; V, F, key = [], [], {}
    def v(i, j, k):
        if (i, j, k) not in key: key[i, j, k] = len(V); V.append((x0 + (x1 - x0) * i / n[0], y0 + (y1 - y0) * j / n[1], z0 + (z1 - z0) * k / n[2]))
        return key[i, j, k]
    for i in range(n[0]):
        for j in range(n[1]): F += [(v(i, j, 0), v(i, j + 1, 0), v(i + 1, j + 1, 0), v(i + 1, j, 0)), (v(i, j, n[2]), v(i + 1, j, n[2]), v(i + 1, j + 1, n[2]), v(i, j + 1, n[2]))]
    for i in range(n[0]):
        for k in range(n[2]): F += [(v(i, 0, k), v(i + 1, 0, k), v(i + 1, 0, k + 1), v(i, 0, k + 1)), (v(i, n[1], k), v(i, n[1], k + 1), v(i + 1, n[1], k + 1), v(i + 1, n[1], k))]
    for j in range(n[1]):
        for k in range(n[2]): F += [(v(0, j, k), v(0, j, k + 1), v(0, j + 1, k + 1), v(0, j + 1, k)), (v(n[0], j, k), v(n[0], j + 1, k), v(n[0], j + 1, k + 1), v(n[0], j, k + 1))]
    return obj("cube", V, F, (m,))

def prism(poly, a, b, axis="y", m="StreetWall", n=1, wob=0.0, seed=0, fine=.05):
    """A closed column over a 2D outline from a to b along an axis. wob: the side is rough, as if broken (the outline is cut up to `fine`)."""
    if wob:
        q = []
        for i, p in enumerate(poly):
            r = poly[(i + 1) % len(poly)]; k = max(1, round(math.dist(p, r) / fine)); q += [(p[0] + (r[0] - p[0]) * t / k, p[1] + (r[1] - p[1]) * t / k) for t in range(k)]
        poly = q; n = max(n, round(abs(b - a) / fine))
    A = np.array(poly, float); N = len(A); area = np.sum(A[:, 0] * np.roll(A[:, 1], -1) - np.roll(A[:, 0], -1) * A[:, 1])
    if area < 0: A = A[::-1]
    L = [np.column_stack([A, np.full(N, a + (b - a) * k / n)]) for k in range(n + 1)]; V = np.concatenate(L)
    if wob:
        t = np.roll(A, -1, 0) - np.roll(A, 1, 0); nn = np.column_stack([t[:, 1], -t[:, 0]]); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-6)[:, None]; nn = np.tile(nn, (n + 1, 1))
        d = noise(V, .30, 2, seed) * wob * 1.3 + noise(V, .07, 2, seed + 3) * wob * .55; V[:, :2] += nn * d[:, None]
    F = [(k * N + i, k * N + (i + 1) % N, (k + 1) * N + (i + 1) % N, (k + 1) * N + i) for k in range(n) for i in range(N)]
    caps = [list(range(N))[::-1], [n * N + i for i in range(N)]]
    if axis == "y": V = np.column_stack([V[:, 0], -V[:, 2], V[:, 1]]); V[:, 1] *= 1                # (x, z) outline; a..b runs along -y, so flip below
    if axis == "y": V[:, 1] = V[:, 1] + (a + b)
    if axis == "x": V = np.column_stack([V[:, 2], V[:, 0], V[:, 1]])
    return obj("prism", V, F + caps, (m,))

def ravel(b, hem, rounds=2):
    """Cloth torn face by face has edges like stairs: drops loose crumbs and lets the torn edges run straight and fray. hem: the corners of the whole sheet's rim, which stay."""
    q = random.Random(len(b.faces)); seen = set(); b.faces.ensure_lookup_table()
    for f in list(b.faces):
        if f in seen: continue
        heap, part = [f], [f]; seen.add(f)
        while heap:
            for e in heap.pop().edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); heap.append(g); part.append(g)
        if len(part) < 14: bmesh.ops.delete(b, geom=part, context="FACES")
    for _ in range(rounds):
        to = {v: sum((e.other_vert(v).co for e in v.link_edges if e.is_boundary), Vector()) / 2 for v in b.verts if v not in hem and sum(e.is_boundary for e in v.link_edges) == 2}
        for v, c in to.items(): v.co = v.co.lerp(c, .6)
    for v in to: v.co.z -= q.random() ** 3 * .03; v.co.x += q.uniform(-.004, .004)
def clip(P, at, n):
    """A convex outline cut by a line through `at`: the side that n points to stays."""
    out = []; side = [(p[0] - at[0]) * n[0] + (p[1] - at[1]) * n[1] for p in P]
    for i, p in enumerate(P):
        r, a, b = P[(i + 1) % len(P)], side[i], side[(i + 1) % len(P)]
        if a >= 0: out.append(p)
        if a * b < 0: t = a / (a - b); out.append((p[0] + (r[0] - p[0]) * t, p[1] + (r[1] - p[1]) * t))
    return out
def shatter(outline, c, broken, seed, y0, y1, slot="StreetGlass", lean=1.1):
    """What is left of a pane (convex outline, x and z) that was hit at c. The cracks run from c to the frame; between two of them the glass snapped off
    at its own length, and what still sits in the frame leans a little, so that each piece catches the sky by itself. broken: how much is gone, 0..1+."""
    q = random.Random(seed); n = q.randint(10, 15); gaps = [q.uniform(.45, 1.6) for _ in range(n)]; A, t = [], q.uniform(0, 2 * PI)
    for g in gaps: A.append(t); t += g / sum(gaps) * 2 * PI
    E = list(zip(outline, outline[1:] + outline[:1]))
    def reach(a):
        dx, dz = math.cos(a), math.sin(a); best = 9.0
        for (x0, z0), (x1, z1) in E:
            ex, ez = x1 - x0, z1 - z0; d = dx * ez - dz * ex
            if abs(d) > 1e-9:
                r, u = ((x0 - c[0]) * ez - (z0 - c[1]) * ex) / d, ((x0 - c[0]) * dz - (z0 - c[1]) * dx) / d
                if r > 0 and -1e-6 <= u <= 1 + 1e-6: best = min(best, r)
        return best
    out = []
    for i in range(n):
        a, b = A[i], A[i + 1] if i + 1 < n else A[0] + 2 * PI; kind = q.random()
        f = broken * (q.uniform(.30, .55) if kind < .22 else q.uniform(.55, .95) if kind < .78 else 1.4) * (1 + .16 * math.sin((a + b) / 2))     # more falls from above than from below
        if f >= .93: continue
        p, r = ((c[0] + reach(w) * g * math.cos(w), c[1] + reach(w) * g * math.sin(w)) for w, g in ((a, min(.97, f * q.uniform(.78, 1.2))), (b, min(.97, f * q.uniform(.78, 1.2)))))
        P = clip(clip(clip(list(outline), c, (-math.sin(a), math.cos(a))), c, (math.sin(b), -math.cos(b))), p, (r[1] - p[1], p[0] - r[0]))
        if len(P) < 3: continue
        L = sum(math.dist(u, v) for u, v in zip(P, P[1:] + P[:1])); S = abs(sum(u[0] * v[1] - v[0] * u[1] for u, v in zip(P, P[1:] + P[:1]))) / 2
        if S / L < .016: continue                                                                      # slivers: nobody sees them, and from afar they flicker
        j = min(range(len(P)), key=lambda m: math.dist(P[m], p)); e = q.uniform(-.07, .07); mid = ((p[0] + r[0]) / 2 - (r[1] - p[1]) * e, (p[1] + r[1]) / 2 + (r[0] - p[0]) * e)
        if math.dist(P[j], p) < .01 and (math.dist(P[(j + 1) % len(P)], r) < .01 or math.dist(P[j - 1], r) < .01): P.insert(j + 1 if math.dist(P[(j + 1) % len(P)], r) < .01 else j, mid)
        o = prism(P, y0, y1, "y", slot); F = max(P, key=lambda u: math.dist(u, c)); at = Matrix.Translation((F[0], (y0 + y1) / 2, F[1]))
        o.data.transform(at @ Matrix.Rotation(math.radians(q.uniform(-lean, lean)), 4, "X") @ Matrix.Rotation(math.radians(q.uniform(-lean, lean)), 4, "Z") @ at.inverted()); out.append(o)
    return out
def boo(a, b, op="DIFFERENCE", keep=False, solver=None):
    """Boolean a with b. Faces made by the cutter keep the cutter's material."""
    n0 = len(a.data.polygons)
    for s in ([solver] if solver else ["MANIFOLD", "EXACT"]):
        m = a.modifiers.new("b", "BOOLEAN"); m.object, m.operation, m.solver = b, op, s
        try: m.material_mode = "TRANSFER"
        except Exception: pass
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(a.evaluated_get(dg)); a.modifiers.clear()
        if len(me.polygons) and not (s == "MANIFOLD" and len(me.polygons) == n0 and solver is None and False): break
        bpy.data.meshes.remove(me); me = None
    if me is None: print("   boolean gave nothing"); me = bpy.data.meshes.new("x")
    old = a.data; a.data = me; bpy.data.meshes.remove(old)
    if not keep: drop(b)
    return a

def copy(o):
    c = bpy.data.objects.new(o.name, o.data.copy()); c.matrix_world = o.matrix_world; bpy.context.collection.objects.link(c); return c

def bisect(o, size, axes="xyz", lo=None, hi=None):
    """Cuts long faces up on a grid, so there are corners to paint and bend."""
    b = bmesh.new(); b.from_mesh(o.data); V = verts(o); a0, a1 = V.min(0), V.max(0)
    for k, c in enumerate("xyz"):
        if c not in axes: continue
        l, h = a0[k] if lo is None else max(a0[k], lo[k]), a1[k] if hi is None else min(a1[k], hi[k]); n = int((h - l) / size)
        for i in range(1, n + 1):
            p, q = [0, 0, 0], [0, 0, 0]; p[k], q[k] = l + (h - l) * i / (n + 1), 1
            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=q, dist=1e-5)
    b.to_mesh(o.data); b.free(); return o

def turn(o, at=(0, 0, 0), rot=(0, 0, 0)): o.data.transform(xf(at, rot)); o.data.update(); return o

def pit(o, amount, scale=.25, octaves=3, seed=0, only=None, normal=True):
    """Moves every corner in or out by noise."""
    V, N = verts(o), normals(o); d = noise(V, scale, octaves, seed) * amount
    if only is not None: d = d * only(V, N)
    setverts(o, V + N * d[:, None]); return o

def blob_outline(cx, cy, rx, ry, n=40, rough=.2, seed=0):
    a = np.arange(n) / n * 2 * PI; r = 1 + noise(np.column_stack([np.cos(a) * 1.5, np.sin(a) * 1.5]), .8, 3, seed) * rough * 2; return [(cx + rx * r[i] * math.cos(a[i]), cy + ry * r[i] * math.sin(a[i])) for i in range(n)]

# ---------------------------------------------------------------- the asset
class Set(kit.Asset):
    def ob(self, o, m=None, keep=False, uv="box", wear_all=0.0, part=None, offset=True, worn=None):
        """Takes over an object with all its materials. UVs are laid in metres on its own axes."""
        b = bmesh.new(); b.from_mesh(o.data); mats = [x.name for x in o.data.materials] or ["StreetWall"]; luv = b.loops.layers.uv.get("UV")
        if luv is None and b.loops.layers.uv.active and uv == "kept":
            old = b.loops.layers.uv.active; luv = b.loops.layers.uv.new("UV")
            old = b.loops.layers.uv[0]
            for f in b.faces:
                for l in f.loops: l[luv].uv = l[old].uv
        luv = luv or b.loops.layers.uv.new("UV")
        for n in [l.name for l in b.loops.layers.uv if l.name != "UV"]: b.loops.layers.uv.remove(b.loops.layers.uv[n])
        luv = b.loops.layers.uv["UV"]; fw, fp = b.faces.layers.float.new("wear"), b.faces.layers.float.new("part"); p = kit.rnd.random() if part is None else part
        ou, ov = (kit.rnd.random() * 3, kit.rnd.random() * 3) if offset else (0, 0); b.normal_update(); S = [self.slot(n) for n in mats]; ax = ((1, 2), (0, 2), (0, 1))
        for f in b.faces:
            f.material_index, f.smooth = S[min(f.material_index, len(S) - 1)], True; f[fp], f[fw] = p, wear_all
            if uv == "box":
                n = f.normal; i, j = ax[max(range(3), key=lambda k: abs(n[k]))]
                for l in f.loops: c = l.vert.co; l[luv].uv = (c[i] + ou, c[j] + ov)
        if m is not None: b.transform(m)
        me = bpy.data.meshes.new("part"); b.to_mesh(me); b.free(); self.bm.from_mesh(me); bpy.data.meshes.remove(me)
        if not keep: drop(o)
        return self

    def rebar(self, p, d, length, r=.008, bend=.35, droop=.3, seed=0, mat="StreetRust", seg=5):
        """A bar that comes out of broken concrete at p in direction d and has been bent by what tore it."""
        q = random.Random(seed); p, d = Vector(p), Vector(d).normalized(); P, n = [p - d * .05, p], max(4, int(length / .07)); w = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1)))
        for i in range(n):
            d = (d + w * bend * .12 + Vector((0, 0, -droop * .10 * i / n * 2))).normalized()
            if q.random() < .10: w = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))) * 1.6
            p = p + d * (length / n); P.append(p)
        return self.tube(P, r, mat, seg=seg)

    def finish(self, collide="mesh", paint=None, ao=.5, sharp=42, gain=1.6, rays=12, weld=1e-5):
        """As done(), for big ruined things: ao is how far dirt reaches, paint(P, N, slot names, R, G) -> R, G has the last word."""
        b = self.bm; bmesh.ops.remove_doubles(b, verts=b.verts, dist=weld); bmesh.ops.dissolve_degenerate(b, dist=1e-5, edges=b.edges); b.normal_update(); ang = rad(sharp)
        for e in b.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > ang)
        me = bpy.data.meshes.new(self.name); W = b.faces.layers.float["wear"]; Pt = b.faces.layers.float["part"]; b.faces.ensure_lookup_table()
        fw, fp = np.array([f[W] for f in b.faces]), np.array([f[Pt] for f in b.faces]); b.to_mesh(me)
        nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons); V = np.empty(nv * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        # Corner normals by face, so that a hard edge does not smear dirt from one side to the other.
        fn = np.empty(nf * 3); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3); ls, lt, lv = np.empty(nf, int), np.empty(nf, int), np.empty(nl, int)
        me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); me.loops.foreach_get("vertex_index", lv); lf = np.repeat(np.arange(nf), lt); mi = np.empty(nf, int); me.polygons.foreach_get("material_index", mi)
        N, P = fn[lf], V[lv]; G = np.zeros(nl)
        if ao and nv < 260000:
            tree = bvhtree.BVHTree.FromBMesh(b); dirs = [Vector((math.cos(2.39996 * i) * math.sqrt((i + .5) / rays), math.sin(2.39996 * i) * math.sqrt((i + .5) / rays), math.sqrt(1 - (i + .5) / rays))) for i in range(rays)]; Zv = Vector((0, 0, 1)); seen = {}
            key = np.round(N * 2).astype(int); lvl, kl = lv.tolist(), [tuple(k) for k in key.tolist()]
            for l in range(nl):
                k = (lvl[l], kl[l])
                if k not in seen:
                    n = Vector(N[l]); o = Vector(P[l]) + n * .004; q = Zv.rotation_difference(n); t = 0.0
                    for d in dirs:
                        h = tree.ray_cast(o, q @ d, ao)
                        if h[0] is not None: t += 1 - h[3] / ao
                    seen[k] = t / rays
                G[l] = seen[k]
        b.free(); G = np.clip(G * gain, 0, 1); R = fw[lf].copy(); names = np.array(self.mats)[mi[lf]]
        if paint is not None: R, G = paint(P, N, names, R, G)
        col = np.column_stack([np.clip(R, 0, 1), np.clip(G, 0, 1), fp[lf], np.ones(nl)]).astype(np.float32); me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", col.ravel())
        for n in ("wear", "part"):
            if n in me.attributes: me.attributes.remove(me.attributes[n])
        o = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(o)
        for m in self.mats: me.materials.append(mat(m))
        mod = o.modifiers.new("N", "WEIGHTED_NORMAL"); mod.keep_sharp = True; mod.weight = 60
        kit.export(o, self.hulls if collide == "boxes" else None, collide); tris = int((lt - 2).sum()); o["tris"] = tris
        if LIB: bpy.data.libraries.write(os.path.join(LIB, self.name + ".blend"), {o}, fake_user=True)
        print(f"  {self.name}: {tris} tris, {self.mats}", flush=True)
        drop(o); return tris

def bend_bar(a, pts, r, m="StreetRust", seg=5): return a.tube(pts, r, m, seg=seg)

# ---------------------------------------------------------------- broken concrete
def chunk(size, seed, m="StreetBreak", face="StreetWall", rough=.085, cell=None, flats=2):
    """A lump of a wall: some sides still the old smooth face, the rest torn."""
    q = np.random.RandomState(seed); s = np.array(size, float); b = bmesh.new()
    P = (q.rand(16, 3) - .5); P /= np.maximum(np.abs(P).max(1), 1e-6)[:, None] * 2; P *= (.72 + .28 * q.rand(16, 1)); P[:, flats] = np.sign(P[:, flats]) * .5 * (1 if flats is not None else 1)
    for p in P * s: b.verts.new(p)
    r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS"); bmesh.ops.dissolve_limit(b, angle_limit=.12, verts=b.verts, edges=b.edges); b.normal_update()
    cell = cell or max(min(s) * .35, .02); cell = min(cell, max(.032, max(s) * .115)) if max(s) > .28 else cell; bmesh.ops.triangulate(b, faces=b.faces)
    for f in b.faces: f.material_index = 1 if abs(f.normal[flats]) > .98 else 0
    for _ in range(6):
        es = [e for e in b.edges if e.calc_length() > cell * 1.6]
        if not es: break
        bmesh.ops.subdivide_edges(b, edges=es, cuts=1, use_grid_fill=False); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
    b.normal_update(); V = np.array([v.co for v in b.verts]); R_ = noise(V, max(s) * .55, 2, seed); d = (noise(V, max(s) * .30, 3, seed + 1) * .9 + R_ * .8 - np.abs(noise(V, max(s) * .22, 2, seed + 2)) * .8) * rough * max(s) ; old = [any(f.material_index for f in v.link_faces) for v in b.verts]
    for v, k, o in zip(b.verts, d, old):
        if not o: v.co += v.normal * float(k)
        else: v.co += v.normal * float(k) * .08
    return from_bm(b, "chunk", (m, face))

def slab(w, d, t, seed, bites=5, m="StreetWall", a=None, bars=True, cell=.12, at=(0, 0, 0), rot=(0, 0, 0), step_=.22, r=.008, out=(.15, .55), clean=()):
    """A piece of floor or wall, w x d, t thick (z 0..t), torn at the edges, its bars sticking out. clean: sides ("x", "X", "y", "Y") that are not torn."""
    q = random.Random(seed); A = []
    for (x0, y0, x1, y1, k) in ((-w / 2, -d / 2, w / 2, -d / 2, "y"), (w / 2, -d / 2, w / 2, d / 2, "X"), (w / 2, d / 2, -w / 2, d / 2, "Y"), (-w / 2, d / 2, -w / 2, -d / 2, "x")):
        n = max(2, int(math.dist((x0, y0), (x1, y1)) / .35)); nx, ny = {"y": (0, 1), "Y": (0, -1), "x": (1, 0), "X": (-1, 0)}[k]
        for i in range(n): u = i / n; z = 0 if k in clean or i == 0 and False else abs(q.gauss(0, .10)) + (.0 if q.random() < .7 else q.uniform(.1, .4) * min(w, d) * .35); A.append((x0 + (x1 - x0) * u + nx * z, y0 + (y1 - y0) * u + ny * z))
    o = prism(A, 0, t, "z", "StreetBreak", wob=.05 if not clean else .03, seed=seed, fine=min(.07, t / 2.5)); P = verts(o)
    b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); o.data.materials.append(mat(m))
    for f in b.faces: f.material_index = 1 if abs(f.normal.z) > .9 and len(f.verts) > 8 else 0
    b.to_mesh(o.data); b.free(); bisect(o, cell, "xy"); V = verts(o); z = V[:, 2]; V[:, 2] += noise(V, .8, 2, seed) * .02; setverts(o, V); M = xf(at, rot)
    if a is None: return o
    a.ob(o, M)
    if bars:
        for lay in (t * .28, t * .72):
            for ax, L, K in ((0, d, w), (1, w, d)):
                for i in range(int(L / step_)):
                    c = -L / 2 + step_ * (i + .6)
                    for s, key in ((-1, "xy"[ax]), (1, "XY"[ax])):
                        if key in clean or q.random() < .45: continue
                        p = [0, 0, lay]; p[ax], p[1 - ax] = s * (K / 2 - .16), c; e = [0, 0, 0]; e[ax] = s
                        a.rebar(M @ Vector(p), M.to_3x3() @ Vector(e), q.uniform(*out) + .14, r, .5, .35, q.random())
    return a

def rubble(a, cx, cy, z, rx, ry, n, size=(.05, .4), seed=0, height=lambda x, y: 0.0, face="StreetWall", power=2.2):
    """Loose lumps lying on a height field."""
    q = random.Random(seed)
    for i in range(n):
        t, r = q.uniform(0, 2 * PI), math.sqrt(q.random()); x, y = cx + rx * r * math.cos(t), cy + ry * r * math.sin(t); s = size[0] + (size[1] - size[0]) * q.random() ** power
        o = chunk((s * q.uniform(.7, 1.3), s * q.uniform(.6, 1.1), s * q.uniform(.35, .8)), q.randrange(9999), face=face, cell=max(.03, s * (.5 if s < .2 else .28)))
        a.ob(o, xf((x, y, z + height(x, y) + s * .12), (q.uniform(-35, 35), q.uniform(-35, 35), q.uniform(0, 360))))

# ---------------------------------------------------------------- weeds
def blade(a, p, yaw, h, w, lean, m="StreetWeed", n=4, curl=1.6, wear=0.0):
    """One leaf of grass, with both sides."""
    c, s = math.cos(yaw), math.sin(yaw); L = []
    for i in range(n + 1):
        t = i / n; ang = lean * t ** 1.0 * curl; x = h * (math.sin(ang) * t * .8); z = h * t * (math.cos(ang * .75)); k = w * (1 - t) ** .7 * (.6 + .8 * min(1, t * 3)) / 2
        L.append(((p[0] + c * x - s * k, p[1] + s * x + c * k, p[2] + z), (p[0] + c * x + s * k, p[1] + s * x - c * k, p[2] + z)))
    b = bmesh.new(); V = [(b.verts.new(l), b.verts.new(r)) for l, r in L]
    for i in range(n): b.faces.new((V[i][0], V[i][1], V[i + 1][1], V[i + 1][0]))
    f2 = [[v.co.copy() for v in f.verts] for f in b.faces]
    for f in f2: b.faces.new([b.verts.new(c_) for c_ in f[::-1]])
    fw = b.faces.layers.float.new("wear")
    for i, f in enumerate(b.faces): f[fw] = min(1, wear + (i % n) / n * .5)
    return a.add(b, m)

def leaf(a, p, yaw, l, w, up, m="StreetWeed", fold=.25, tip=0.3, jag=0, wear=0.0):
    """One broad leaf from its stem, with both sides: a lance outline folded along the middle, with teeth."""
    n = 5 + jag; mid, L, R = [], [], []
    for i in range(n + 1):
        t = i / n; k = w / 2 * math.sin(PI * min(1, t ** .75)) ** .8 * (1 - .28 * ((i % 2) if jag else 0)); ang = up - tip * t * 2.2
        mid.append((t, k, ang))
    x = z = 0.0; b = bmesh.new(); P = []
    for i, (t, k, ang) in enumerate(mid):
        if i: x += l / n * math.cos(ang); z += l / n * math.sin(ang)
        P.append((b.verts.new((x, 0, z)), b.verts.new((x - .02 * l * (i % 2), k, z + k * fold)), b.verts.new((x - .02 * l * (i % 2), -k, z + k * fold))))
    for i in range(n):
        A, B = P[i], P[i + 1]; b.faces.new((A[0], B[0], B[1], A[1])); b.faces.new((A[2], B[2], B[0], A[0]))
    for f in [[v.co.copy() for v in f.verts] for f in b.faces]: b.faces.new([b.verts.new(c) for c in f[::-1]])
    bmesh.ops.dissolve_degenerate(b, dist=1e-5, edges=b.edges); return a.add(b, m, Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, "Z"), wear_all=wear)

def tuft(a, p, h, n, seed, m="StreetWeed", spread=.05, w=.007, dry=.35):
    q = random.Random(seed)
    for i in range(n): t, r = q.uniform(0, 6.283), q.random() * spread; blade(a, (p[0] + r * math.cos(t), p[1] + r * math.sin(t), p[2] - .01), t + q.uniform(-.6, .6), h * q.uniform(.45, 1.1), w * q.uniform(.6, 1.4), q.uniform(.1, 1.1), "StreetStraw" if q.random() < dry else m, 4)

def weed(a, p, h, seed, m="StreetWeed"):
    """A dock or nettle kind of plant: stems with pairs of leaves."""
    q = random.Random(seed)
    for s in range(q.randint(2, 5)):
        t, ln = q.uniform(0, 6.283), q.uniform(.05, .35); H = h * q.uniform(.6, 1.1); P = [Vector(p) + Vector((math.cos(t) * ln * H * u * u, math.sin(t) * ln * H * u * u, H * u)) for u in [i / 6 for i in range(7)]]
        a.tube(P, lambda u: .0045 * (1 - .7 * u) * (h / .5) ** .5, "StreetStraw" if q.random() < .3 else m, seg=4, cap=False); y = q.uniform(0, 3)
        for i in range(2, 7):
            for k in (0, PI) if i < 6 else (0, PI / 2, PI, PI * 1.5): l = H * q.uniform(.22, .34) * (1.15 - i / 9); leaf(a, P[i], y + i * 1.4 + k, l, l * .42, q.uniform(.1, .6), m if q.random() > .15 else "StreetStraw", jag=2, tip=q.uniform(.2, .5))
