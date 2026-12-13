"""Turns the sculpted clothes into the game mesh: fewer polygons, UV seams where a tailor would sew, weights from his body.
Writes b/game.blend (low and high pieces) and fbx/outfit.fbx."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from tailor import *
reset(); body, head, rigs = import_body(); rig = [r for r in rigs if "ring_01_l" in r.data.bones][0]
with bpy.data.libraries.load(f"{WORK}/b/details.blend") as (src, dst): dst.objects = [n for n in src.objects if n not in ("Body", "Head", "Jacket") and not n.startswith(("SKM_", "root"))]
D = {o.name: o for o in dst.objects}
for o in D.values(): bpy.context.collection.objects.link(o)
BOOT = load("boots", "BootUpper", "BootWelt", "BootMidsole", "BootOutsole", "BootTread", "BootEyelets", "BootLaces")
bone = lambda n: np.array(rig.matrix_world @ rig.data.bones[n].head_local)
NAMES = [b.name for b in rig.data.bones]; IDX = {n: i for i, n in enumerate(NAMES)}


# ---- weights
def matrix(o):
    W = np.zeros((len(o.data.vertices), len(NAMES)), dtype=np.float32); g = [IDX.get(x.name, -1) for x in o.vertex_groups]
    for v in o.data.vertices:
        for q in v.groups:
            if g[q.group] >= 0: W[v.index, g[q.group]] = q.weight
    return W / W.sum(1, keepdims=True).clip(1e-6)


def sampler(o, W):
    """Weights at the nearest point of a surface."""
    o.data.calc_loop_triangles(); tri = np.array([t.vertices for t in o.data.loop_triangles]); c = coords(o); t = BVHTree.FromPolygons([tuple(p) for p in c], [tuple(map(int, q)) for q in tri])
    def at(P):
        out = np.zeros((len(P), W.shape[1]), dtype=np.float32)
        for i, p in enumerate(P):
            q, _, f, _ = t.find_nearest(Vector(p)); a, b, d = c[tri[f]]; q = np.array(q); v0, v1, v2 = b - a, d - a, q - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; k = d00 * d11 - d01 * d01
            y, z = ((d11 * d20 - d01 * d21) / k, (d00 * d21 - d01 * d20) / k) if abs(k) > 1e-18 else (0, 0); B = np.clip([1 - y - z, y, z], 0, 1); out[i] = B / B.sum() @ W[tri[f]]
        return out
    return at


def spread(o, W, it, keep=None):
    """Evens weights out over neighbouring cloth, so it bends as one sheet instead of copying every muscle."""
    n = len(W); e = np.array([x.vertices for x in o.data.edges]); deg = np.bincount(e.ravel(), minlength=n)[:, None].clip(1)
    for _ in range(it):
        s = np.zeros_like(W); np.add.at(s, e[:, 0], W[e[:, 1]]); np.add.at(s, e[:, 1], W[e[:, 0]]); d = (s / deg - W) * .6; W = W + (d if keep is None else d * keep[:, None])
    return W


def give(o, W):
    bad = ~np.isfinite(W).all(1) | (W.sum(1) < .5)
    if bad.any():                                        # points on no face: take the nearest good point's weights
        c = coords(o); ok = np.nonzero(~bad)[0]; W = np.nan_to_num(W); print('GAME repaired weights', o.name, int(bad.sum())); assert bad.mean() < .01, (o.name, bad.mean())
        for i in np.nonzero(bad)[0]: W[i] = W[ok[np.argmin(((c[ok] - c[i]) ** 2).sum(1))]]
    k = np.argsort(-W, 1)[:, 8:]; W = W.copy(); np.put_along_axis(W, k, 0, 1); W[W < .004] = 0; W /= W.sum(1, keepdims=True).clip(1e-6); o.vertex_groups.clear()
    for j in np.nonzero(W.max(0) > 0)[0]:
        g = o.vertex_groups.new(name=NAMES[j])
        for i in np.nonzero(W[:, j])[0]: g.add([int(i)], float(W[i, j]), "REPLACE")


def move(W, test, to):
    """Hands the share of some bones to another bone."""
    W = W.copy(); j = [i for i, n in enumerate(NAMES) if test(n) and n != to]; W[:, IDX[to]] += W[:, j].sum(1); W[:, j] = 0; return W


def only(name, n): W = np.zeros((n, len(NAMES)), dtype=np.float32); W[:, IDX[name]] = 1; return W


# ---- mesh tools
def reduce(o, tris):
    active(o); m = o.modifiers.new("t", "TRIANGULATE"); apply(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, tris / len(o.data.polygons)); m.use_collapse_triangulate = True; apply(o); return o


def plain(o):
    o.vertex_groups.clear(); o.data.materials.clear()
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    for e in o.data.edges: e.use_seam = False
    if "kind" not in o.data.attributes: o.data.attributes.new("kind", "INT", "EDGE")
    for n in ("panel", "layer"): o.data.attributes.new(n, "INT", "FACE")      # layer: 0 as built, 1 baked from the sculpt, 2 inside
    return o


def seam(o, field, where=None, kind=1):
    """Cuts the mesh along the line where field is zero and marks that line as a sewn seam."""
    bm = bmesh.new(); bm.from_mesh(o.data); K = bm.edges.layers.int["kind"]; bm.verts.ensure_lookup_table(); F = {v: float(field[v.index]) for v in bm.verts}; ok = {v: True if where is None else bool(where[v.index]) for v in bm.verts}
    for e in list(bm.edges):                             # lines passing very near a vertex go through it: no slivers
        a, b = e.verts
        if ok[a] and ok[b] and F[a] * F[b] < 0:
            t = F[a] / (F[a] - F[b])
            if t < .14 and not a.is_boundary: a.co = a.co.lerp(b.co, t); F[a] = 0
            elif t > .86 and not b.is_boundary: b.co = b.co.lerp(a.co, 1 - t); F[b] = 0
    for e in list(bm.edges):
        a, b = e.verts
        if ok[a] and ok[b] and F[a] * F[b] < 0: t = F[a] / (F[a] - F[b]); _, v = bmesh.utils.edge_split(e, a, t); F[v] = 0; ok[v] = True
    for f in list(bm.faces):
        z = [v for v in f.verts if F[v] == 0 and ok[v]]
        if len(z) == 2 and not any(set(e.verts) == set(z) for e in f.edges): bmesh.utils.face_split(f, z[0], z[1])
    for e in bm.edges:
        if all(F[v] == 0 and ok[v] for v in e.verts) and not e.is_boundary:
            s = [sum(F[v] for v in f.verts) for f in e.link_faces]
            if len(s) == 2 and s[0] * s[1] < 0: e.seam = True; e[K] = kind
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); n = sum(e.seam for e in bm.edges); bm.to_mesh(o.data); bm.free(); return n


def panels(o, label, small=.03):
    """Seams run between panels and nowhere else. Scraps smaller than a share of the garment join the panel they touch most."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); K = bm.edges.layers.int["kind"]; lab = [int(x) for x in label]; area = sum(f.calc_area() for f in bm.faces)
    for _ in range(6):
        seen, scraps = set(), 0
        for f in bm.faces:
            if f.index in seen: continue
            st, part = [f], []; seen.add(f.index)
            while st:
                g = st.pop(); part.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen and lab[h.index] == lab[f.index]: seen.add(h.index); st.append(h)
            if sum(g.calc_area() for g in part) > small * area: continue
            touch = {}
            for g in part:
                for e in g.edges:
                    for h in e.link_faces:
                        if lab[h.index] != lab[f.index]: touch[lab[h.index]] = touch.get(lab[h.index], 0) + e.calc_length()
            if touch:
                scraps += 1; to = max(touch, key=touch.get)
                for g in part: lab[g.index] = to
        if not scraps: break
    Z = bm.faces.layers.int["panel"]
    for f in bm.faces: f[Z] = lab[f.index]
    for e in bm.edges: e.seam = len(e.link_faces) == 2 and lab[e.link_faces[0].index] != lab[e.link_faces[1].index]; e[K] = int(e.seam)
    bm.to_mesh(o.data); bm.free(); print("GAME panels", o.name, {k: lab.count(k) for k in sorted(set(lab))})


def needles(o, least=3):
    """Needle triangles share their long edge with a healthier neighbour after this; seam lines are left alone."""
    bm = bmesh.new(); bm.from_mesh(o.data); done = 0
    for f in list(bm.faces):
        if not f.is_valid or len(f.edges) != 3: continue
        e = max(f.edges, key=lambda e: e.calc_length())
        if 2 * f.calc_area() / max(e.calc_length(), 1e-9) ** 2 < math.tan(math.radians(least)) and len(e.link_faces) == 2 and not e.seam:
            g = [h for h in e.link_faces if h is not f][0]
            if f.normal.dot(g.normal) < .2 and f.calc_area() > 1e-8: continue
            try: r = bmesh.utils.edge_rotate(e, True); done += r is not None
            except Exception: pass
    bmesh.ops.dissolve_degenerate(bm, edges=[e for e in bm.edges if not e.is_boundary], dist=2e-4); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.normal_update(); bm.to_mesh(o.data); bm.free(); print("GAME needles", o.name, done)


def faces(o, v):
    """A value per vertex, averaged over each triangle."""
    return np.array([np.mean([v[i] for i in p.vertices]) for p in o.data.polygons])


def mark(o, test, kind, cut=False):
    k = o.data.attributes["kind"].data
    for e in o.data.edges:
        if test(e): k[e.index].value = kind; e.use_seam = e.use_seam or cut


def open_edges(o, kind):
    bm = bmesh.new(); bm.from_mesh(o.data); K = bm.edges.layers.int["kind"]
    for e in bm.edges:
        if e.is_boundary: e[K] = kind
    bm.to_mesh(o.data); bm.free()


def sharp(o, deg, kind=0):
    bm = bmesh.new(); bm.from_mesh(o.data); K = bm.edges.layers.int["kind"]
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(deg): e.seam = True; e[K] = kind
    bm.to_mesh(o.data); bm.free()


def unwrap(objs, smart=False):
    for o in objs:
        if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
        active(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        if o.get("smart") or smart: bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=.002)
        else: bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=.002, iterations=600)
        bpy.ops.object.mode_set(mode="OBJECT")


def joined(objs, name):
    active(objs[0]); [o.select_set(True) for o in objs]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name; return o


def pack(o, px):
    active(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, rotate_method="ANY", margin_method="FRACTION", margin=6 / px, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(o.data.loops) * 2, dtype=np.float32); o.data.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); o.data.calc_loop_triangles(); T = np.array([t.loops for t in o.data.loop_triangles]); V = np.array([t.vertices for t in o.data.loop_triangles]); c = coords(o)
    a = uv[T]; A2 = np.abs(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])).sum() / 2 if False else np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])).sum() / 2
    p = c[V]; A3 = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum() / 2; o["metres"] = float(math.sqrt(A3 / A2)); print(f"GAME {o.name}: {len(T)} triangles, {A2:.0%} of the texture used, one texture is {o['metres']:.2f} m wide")


HIGH = {}
def high(o, name, level=1):
    """The sculpt to bake from: rounded once more and smooth shaded, so no facet ends up in the textures."""
    h = dup(o, name + "_high"); h.vertex_groups.clear(); h.hide_render = True; HIGH[name] = h
    if level: m = h.modifiers.new("r", "SUBSURF"); m.levels = level; apply(h)
    h.data.polygons.foreach_set("use_smooth", np.ones(len(h.data.polygons), dtype=bool)); h.data.update(); return h


# ---- his body's weights
bw = matrix(body); hw = matrix(head); skin = sampler(body, bw)
neckish = lambda n: n.startswith(("neck", "head"))

HARD = [(n, o, o["kind"]) for n, o in D.items() if o.get("kind") in ("metal", "chip", "led", "gold")]

# ---- hips: trousers and jacket take their weights from one shared, smooth field, so the outer layer always stays outside
def calfonly(W):
    for s in ("_l", "_r"): W = move(W, lambda n, s=s: n.endswith(s) and n.startswith(("foot", "ball", "ankle", "bigtoe", "indextoe", "middletoe", "ringtoe", "littletoe")), "calf" + s)
    return W
t0 = D["Trousers"]; c = coords(t0); Wt = spread(t0, calfonly(skin(c)), 10); hip = smoothstep(.70, .84, c[:, 2]); Wt = Wt + (spread(t0, Wt, 70) - Wt) * hip[:, None]; hips = sampler(t0, Wt)

# ---- jacket
jk = D["JacketSheet"]; high(jk, "Jacket"); reduce(plain(jk), 21000); c = coords(jk); Wj = move(skin(c), neckish, "spine_05")
arm = Wj[:, [i for i, n in enumerate(NAMES) if n.endswith(("_l", "_r")) and n.startswith(("upperarm", "lowerarm", "hand", "wrist", "thumb", "index", "middle", "ring", "pinky"))]].sum(1)
arm = spread(jk, arm[:, None], 12)[:, 0]; jk.data.attributes.new("arm", "FLOAT", "POINT").data.foreach_set("value", arm - .5); print("GAME armhole", seam(jk, arm - .5))
def get(o, n): a = np.empty(len(o.data.vertices), dtype=np.float32); o.data.attributes[n].data.foreach_get("value", a); return a
def armfield(c, on):
    """Front (negative) or back (positive) of each sleeve, measured from a smooth line through the middle of the cloth itself."""
    out = np.zeros(len(c)); B = np.array([bone("upperarm_l"), bone("lowerarm_l"), bone("hand_l")]); B = np.vstack([B[0] - (B[1] - B[0]) * .5, B, B[2] + (B[2] - B[1]) * .3]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]; ts = np.linspace(0, L[-1], 160)
    def soft(Q, k):
        for _ in range(k): Q = np.vstack([Q[:1], (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4, Q[-1:]])
        return Q
    for s in (1, -1):
        m = np.nonzero(c[:, 0] * s > .12)[0]; a = c[m] * [s, 1, 1]; live = on[m] > 0; Q = soft(np.column_stack([np.interp(ts, L, B[:, i]) for i in range(3)]), 260)
        for _ in range(4):
            i = np.array([np.argmin(((Q - p) ** 2).sum(1)) for p in a]); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; C = Q.copy()
            for k in range(len(Q)):
                q = live & (np.abs(i - k) < 7)
                if q.sum() > 12: d = (a[q].min(0) + a[q].max(0)) / 2 - Q[k]; C[k] = Q[k] + d - T[k] * (d @ T[k])
            Q = soft(C, 60)
        i = np.array([np.argmin(((Q - p) ** 2).sum(1)) for p in a]); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Y = np.array([0, 1.0, 0]) - T * T[:, 1:2]; Y /= np.linalg.norm(Y, axis=1)[:, None]; out[m] = ((a - Q[i]) * Y[i]).sum(1)
    return out
a = get(jk, "arm"); a[np.abs(a) < 1e-5] = 0; print("GAME sleeve seams", seam(jk, armfield(coords(jk), a), a >= 0)); a = get(jk, "arm"); a[np.abs(a) < 1e-5] = 0
print("GAME side seams", seam(jk, coords(jk)[:, 1] - .012, a <= 0))
c = coords(jk); fa, fs, fx, fy = faces(jk, get(jk, "arm")), faces(jk, armfield(c, get(jk, "arm"))), faces(jk, c[:, 0]), faces(jk, c[:, 1] - .012); panels(jk, [(3 + (s > 0) + 2 * (x > 0)) if a > 0 else (0 if y > 0 else 1 + (x > 0)) for a, s, x, y in zip(fa, fs, fx, fy)]); needles(jk); open_edges(jk, 2)
c = coords(jk); Wj = spread(jk, move(skin(c), neckish, "spine_05"), 10); ARM = [i for i, n in enumerate(NAMES) if n.startswith(("upperarm", "lowerarm", "hand", "wrist"))]
# Arm or body, with little in between: a wide blend stretches into a wing when the arm goes up.
A = Wj[:, ARM].sum(1); B = smoothstep(.16, .84, A); rest = np.delete(np.arange(len(NAMES)), ARM); Wj[:, ARM] *= (B / A.clip(1e-5))[:, None]; Wj[:, rest] *= ((1 - B) / (1 - A).clip(1e-5))[:, None]; empty = Wj.sum(1) < .5; Wj[empty] = move(skin(c[empty]), neckish, "spine_05"); Wj = spread(jk, Wj, 3)
k = (smoothstep(1.10, .97, c[:, 2]) * (1 - Wj[:, ARM].sum(1)).clip(0, 1) * (np.abs(c[:, 0]) < .30))[:, None]; Wj = Wj * (1 - k) + hips(c) * k
Wj /= Wj.sum(1, keepdims=True).clip(1e-6); print('GAME loose points', int((Wj.sum(1) < .5).sum()), 'not numbers', int(np.isnan(Wj).any(1).sum())); atjk = sampler(jk, Wj); jk["w"] = 0; WEIGHT = {"JacketSheet": Wj}
cloth = [jk]
for n, o in D.items():
    if o.get("kind") != "cloth": continue
    if n == "Collar": high(o, "Collar"); reduce(plain(o), 5200); sharp(o, 50, 2)
    else: plain(o)
    if "grid" in o:
        nu, nv = o["grid"]; N = nu * nv; border = lambda i: i < N and (i % nu in (0, nu - 1) or i // nu in (0, nv - 1)); mark(o, lambda e: all(border(i) for i in e.vertices) and (e.vertices[0] // nu == e.vertices[1] // nu or e.vertices[0] % nu == e.vertices[1] % nu), 2)
        k = len(o.data.vertices); corner = {0, nu - 1, N - 1, N - nu}; mark(o, lambda e: len(corner & set(e.vertices)) == 1 and max(e.vertices) >= N, 0, True)
    elif n.startswith("Cuff"): mark(o, lambda e: all(i // 56 in (2,) for i in e.vertices) or all(i // 56 == 5 for i in e.vertices), 2); mark(o, lambda e: all(i % 56 == 0 for i in e.vertices), 0, True)
    elif n == "Placket": sharp(o, 50, 2)
    elif n.startswith("ZipTape"): sharp(o, 50)
    WEIGHT[o.name] = atjk(coords(o)); cloth.append(o)
unwrap(cloth)
for o in (jk, D["Collar"]): o.data.attributes["layer"].data.foreach_set("value", np.ones(len(o.data.polygons), dtype=np.int32))
for o in cloth: give(o, WEIGHT[o.name])
sheet = dup(jk, "JacketEdges"); low = {}

# The inside of the jacket shows only near its open edges: give those a second layer and leave the rest open.
jk.data.attributes.remove(jk.data.attributes["arm"]); nf = len(jk.data.polygons); m = jk.modifiers.new("s", "SOLIDIFY"); m.thickness = .0022; m.offset = -1; m.use_rim = True; apply(jk)
bm = bmesh.new(); bm.from_mesh(jk.data); bm.faces.ensure_lookup_table(); from mathutils.kdtree import KDTree
sb = bmesh.new(); sb.from_mesh(sheet.data); E = [(e.verts[0].co + e.verts[1].co) / 2 for e in sb.edges if e.is_boundary]; sb.free(); kd = KDTree(len(E)); [kd.insert(p, i) for i, p in enumerate(E)]; kd.balance()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if nf <= f.index < 2 * nf and kd.find(f.calc_center_median())[2] > .085], context="FACES"); K = bm.edges.layers.int["kind"]; Y = bm.faces.layers.int["layer"]
for f in bm.faces:
    if f.index >= nf:
        f[Y] = 2
        for e in f.edges:
            if all(g.index >= nf for g in e.link_faces): e[K] = 0
bm.to_mesh(jk.data); bm.free(); low["Jacket"] = joined(cloth, "Jacket"); pack(low["Jacket"], 4096)

# ---- trousers
tr = D["Trousers"]; high(tr, "Trousers"); reduce(plain(tr), 17000); c = coords(tr)
def legfield(c):
    z = c[:, 2]; h = np.linspace(z.min(), z.max(), 60); out = np.zeros(len(c)); ax = np.abs(c[:, 0])
    mid = [(lambda q: (q.min() + q.max()) / 2)(c[np.abs(z - k) < .03, 1]) for k in h]; return c[:, 1] - np.interp(z, h, np.convolve(np.pad(mid, 3, "edge"), np.ones(7) / 7, "valid"))
seam(tr, c[:, 0], c[:, 2] > .70); seam(tr, legfield(coords(tr))); c = coords(tr); panels(tr, [(x > 0) + 2 * (y > 0) for x, y in zip(faces(tr, c[:, 0]), faces(tr, legfield(c)))]); needles(tr); open_edges(tr, 2)

# What the jacket always covers is left out; the front stays because the jacket hangs open there.
bm = bmesh.new(); bm.from_mesh(tr.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > .925 and not (f.calc_center_median().y < -.03 and abs(f.calc_center_median().x) < .085)], context="FACES"); bm.to_mesh(tr.data); bm.free()
tr.data.attributes["layer"].data.foreach_set("value", np.ones(len(tr.data.polygons), dtype=np.int32)); unwrap([tr]); give(tr, hips(coords(tr))); low["Trousers"] = joined([tr], "Trousers"); pack(tr, 4096)

# ---- shirt: only what shows in the jacket opening
sh = D["Shirt"]; high(sh, "Shirt"); bm = bmesh.new(); bm.from_mesh(plain(sh).data)
def hidden(p):
    x, v, h = neck_space(np.array(p)); return not ((abs(p.x) < .125 and p.y < .0) or (math.hypot(x / .096, v / .100) < 1.35 and p.z > 1.42))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if hidden(f.calc_center_median())], context="FACES"); bm.to_mesh(sh.data); bm.free(); biggest(sh); reduce(sh, 6500); seam(sh, coords(sh)[:, 1] - .012); panels(sh, [int(y > 0) for y in faces(sh, coords(sh)[:, 1] - .012)]); open_edges(sh, 2)
sh.data.attributes["layer"].data.foreach_set("value", np.ones(len(sh.data.polygons), dtype=np.int32)); unwrap([sh]); c = coords(sh); k = smoothstep(1.40, 1.30, c[:, 2])[:, None]; give(sh, spread(sh, spread(sh, move(skin(c), neckish, "spine_05"), 8) * (1 - k) + atjk(c) * k, 6)); low["Shirt"] = joined([sh], "Shirt"); pack(sh, 2048)

# ---- boots: one is unwrapped, the other is its mirror image
up = BOOT[0]; h = high(up, "BootUpper", 0); cu = coords(up); lowpart = cu[cu[:, 2] < .05]; mid_ = (lowpart.min(0) + lowpart.max(0)) / 2
for o in BOOT[1:5]:                                      # the sole follows the upper closely instead of standing out like a tray
    q = coords(o); span = (q.max(0) - q.min(0)) / 2; goal = (lowpart.max(0) - lowpart.min(0)) / 2 + (.0065 if o.name == "BootWelt" else .0050); k = np.minimum(1, goal / span); q[:, :2] = mid_[:2] + (q[:, :2] - (q.max(0) + q.min(0))[:2] / 2) * k[:2]; print("GAME sole", o.name, k[:2]); set_coords(o, q)
bl = {"BootUpper": 9000, "BootLaces": 5200, "BootEyelets": 1700, "BootTread": 4200}; F0, B0, C0 = bone("foot_l"), bone("ball_l"), bone("calf_l")
for o in BOOT:
    n = o.name
    if n == "BootLaces": high(o, n)
    plain(o); o["part"] = n
    if n in bl: reduce(o, bl[n])
    if n == "BootUpper":
        c = coords(o); mid = np.median(c[:, 0]); back = np.interp(c[:, 2], [.02, .30], [.0, .0]); print("GAME boot", c.min(0), c.max(0), "ankle", F0, "ball", B0); half = lambda c: c[:, 0] - np.interp(c[:, 1], [B0[1] - .08, B0[1], F0[1] + .06], [B0[0] + .004, B0[0], F0[0]]); seam(o, half(c)); panels(o, [int(x > 0) for x in faces(o, half(coords(o)))]); needles(o); open_edges(o, 0)
    else: o["smart"] = 1
    c = coords(o); z = c[:, 2]; ball = smoothstep(B0[1] + .030, B0[1] - .020, c[:, 1]) * smoothstep(.16, .10, z); calf = smoothstep(F0[2] + .01, F0[2] + .10, z) * (1 - ball)
    W = np.zeros((len(c), len(NAMES)), dtype=np.float32); W[:, IDX["ball_l"]] = ball; W[:, IDX["calf_l"]] = calf; W[:, IDX["foot_l"]] = 1 - ball - calf; give(o, W)
    a = o.data.attributes.new("part", "FLOAT", "POINT"); a.data.foreach_set("value", np.full(len(c), float([x.name for x in BOOT].index(n)), dtype=np.float32))
for o in BOOT:
    if o.name in ("BootUpper", "BootLaces"): o.data.attributes["layer"].data.foreach_set("value", np.ones(len(o.data.polygons), dtype=np.int32))
unwrap(BOOT); b = low["Boots"] = joined(BOOT, "Boots"); pack(b, 2048)

# ---- buttons, zip, chip, ring
hw_ = []
for n, o, k in HARD:
    plain(o); o["smart"] = 1; c = coords(o)
    if k in ("chip", "led"): W = only("head", len(c))
    elif k == "gold": W = only("ring_01_l", len(c))
    elif n == "ZipTeeth": W = np.repeat(atjk(c.reshape(-1, 8, 3).mean(1)), 8, 0)
    else: W = np.repeat(atjk(c.mean(0)[None]), len(c), 0)
    give(o, W); a = o.data.attributes.new("part", "FLOAT", "POINT"); a.data.foreach_set("value", np.full(len(c), {"metal": 0., "chip": 1., "led": 2., "gold": 3.}[k] + (.5 if n == "ZipTeeth" else 0) + (.25 if n == "ChipPlate" else 0), dtype=np.float32)); hw_.append(o)
teeth = [o for o in hw_ if o.name == "ZipTeeth"][0]; rest = [o for o in hw_ if o is not teeth]; unwrap(rest); h = joined(rest, "Hardware"); pack(h, 1024)
uv = np.empty(len(h.data.loops) * 2, dtype=np.float32); h.data.uv_layers[0].data.foreach_get("uv", uv); h.data.uv_layers[0].data.foreach_set("uv", uv * .95)
teeth.data.uv_layers.new(name=h.data.uv_layers[0].name); n = len(teeth.data.loops); teeth.data.uv_layers[0].data.foreach_set("uv", (np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (n // 4, 1)) * .025 + .965).astype(np.float32).ravel())      # every tooth shares one patch
low["Hardware"] = joined([h, teeth], "Hardware")

total = 0
for n, o in low.items():
    m = bpy.data.materials.new("M_Elias_" + n); o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True; p.material_index = 0
    o.data.update(); o.data.calc_loop_triangles(); total += len(o.data.loop_triangles) * (2 if n == "Boots" else 1); active(o)
    if n in ("Hardware", "Boots"): bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
print("GAME total triangles", total)
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/game.blend")

# ---- export on his own skeleton
R = dup(low["Boots"], "BootsR"); c = coords(R); c[:, 0] *= -1; set_coords(R, c); R.data.flip_normals()
for g in R.vertex_groups: g.name = g.name[:-2] + "_r"
parts = [low[n] for n in ("Jacket", "Trousers", "Shirt", "Hardware", "Boots")] + [R]; copies = [dup(o, o.name + "_x") for o in parts]
for o in copies:
    for a in [a.name for a in o.data.attributes if a.name in ("kind", "panel", "layer", "part", "arm")]: o.data.attributes.remove(o.data.attributes[a])
out = joined(copies, "SKM_Elias_Outfit"); out.data.uv_layers[0].name = "UVMap"; none = sum(sum(q.weight for q in v.groups) < .9 for v in out.data.vertices); print("GAME points without weights", none); assert not none; print("GAME materials", [m.name for m in out.data.materials], "bones", len(out.vertex_groups))
out.data.transform(rig.matrix_world.inverted()); out.parent = rig; m = out.modifiers.new("Armature", "ARMATURE"); m.object = rig
for o in bpy.context.selected_objects: o.select_set(False)
out.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=f"{WORK}/fbx/outfit.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, use_armature_deform_only=False, armature_nodetype="NULL", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/export.blend")
