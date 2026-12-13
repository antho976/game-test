"""Shared tools for turning sculpted clothes into a game mesh: bone weights, sewn seams, texture layout. Used by every character.
Call bones(rig) first."""
from tailor import *
NAMES, IDX = [], {}


def bones(rig):
    NAMES[:] = [b.name for b in rig.data.bones]; IDX.clear(); IDX.update({n: i for i, n in enumerate(NAMES)})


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


def whole_skin(body, head, rigs):
    """Weights of the nearest skin, on the body or on the head. The neck down to the collarbones belongs to the head mesh, whose
    many small face bones the clothes do not have: their share goes to the first bone above them that the body does have."""
    rig = [r for r in rigs if any(b.name not in IDX for b in r.data.bones)][0]; names = [g.name for g in head.vertex_groups]; to = []
    for n in names:
        b = rig.data.bones.get(n)
        while b and b.name not in IDX: b = b.parent
        to.append(IDX[b.name] if b else IDX["neck_01"])
    H = np.zeros((len(head.data.vertices), len(NAMES)), dtype=np.float32)
    for v in head.data.vertices:
        for q in v.groups: H[v.index, to[q.group]] += q.weight
    W = np.vstack([matrix(body), H / H.sum(1, keepdims=True).clip(1e-6)]); o = joined([dup(body, "Skin"), dup(head, "SkinHead")], "Skin"); at = sampler(o, W); bpy.data.objects.remove(o); return at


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


def straighten(o, times=40):
    """Pulls every sewn line taut along the cloth, so it runs like a real seam instead of stepping from triangle to triangle."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); tree = BVHTree.FromBMesh(bm); line = {}
    for v in bm.verts:
        e = [x for x in v.link_edges if x.seam]
        if len(e) == 2 and not v.is_boundary: line[v] = [x.other_vert(v) for x in e]
    near = {w for v in line for x in v.link_edges for w in (x.other_vert(v),) if w not in line and not w.is_boundary and not any(y.seam for y in w.link_edges)}
    for _ in range(2): near |= {x.other_vert(v) for v in list(near) for x in v.link_edges if not x.other_vert(v).is_boundary and x.other_vert(v) not in line and not any(y.seam for y in x.other_vert(v).link_edges)}
    for _ in range(times):
        new = {v: v.co * .4 + (a.co + b.co) * .3 for v, (a, b) in line.items()}; new.update({v: v.co * .6 + sum((x.other_vert(v).co for x in v.link_edges), Vector()) * (.4 / len(v.link_edges)) for v in near})
        for v, q in new.items(): v.co = tree.find_nearest(q)[0]
    bm.normal_update(); bm.to_mesh(o.data); bm.free(); print("GAME straightened", o.name, len(line))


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


# ---- people
neckish = lambda n: n.startswith(("neck", "head"))


def calfonly(W):
    for s in ("_l", "_r"): W = move(W, lambda n, s=s: n.endswith(s) and n.startswith(("foot", "ball", "ankle", "bigtoe", "indextoe", "middletoe", "ringtoe", "littletoe")), "calf" + s)
    return W


def legfield(c):
    z = c[:, 2]; h = np.linspace(z.min(), z.max(), 60); out = np.zeros(len(c)); ax = np.abs(c[:, 0])
    mid = [(lambda q: (q.min() + q.max()) / 2)(c[np.abs(z - k) < .03, 1]) for k in h]; return c[:, 1] - np.interp(z, h, np.convolve(np.pad(mid, 3, "edge"), np.ones(7) / 7, "valid"))


def get(o, n): a = np.empty(len(o.data.vertices), dtype=np.float32); o.data.attributes[n].data.foreach_get("value", a); return a


def armfield(c, on, joints, near=.12):
    """Front (negative) or back (positive) of each sleeve, measured from a smooth line through the middle of the cloth itself."""
    out = np.zeros(len(c)); B = np.asarray(joints); B = np.vstack([B[0] - (B[1] - B[0]) * .5, B, B[2] + (B[2] - B[1]) * .3]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]; ts = np.linspace(0, L[-1], 160)
    def soft(Q, k):
        for _ in range(k): Q = np.vstack([Q[:1], (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4, Q[-1:]])
        return Q
    for s in (1, -1):
        m = np.nonzero(c[:, 0] * s > near)[0]; a = c[m] * [s, 1, 1]; live = on[m] > 0; Q = soft(np.column_stack([np.interp(ts, L, B[:, i]) for i in range(3)]), 260)
        for _ in range(4):
            i = np.array([np.argmin(((Q - p) ** 2).sum(1)) for p in a]); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; C = Q.copy()
            for k in range(len(Q)):
                q = live & (np.abs(i - k) < 7)
                if q.sum() > 12: d = (a[q].min(0) + a[q].max(0)) / 2 - Q[k]; C[k] = Q[k] + d - T[k] * (d @ T[k])
            Q = soft(C, 60)
        i = np.array([np.argmin(((Q - p) ** 2).sum(1)) for p in a]); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Y = np.array([0, 1.0, 0]) - T * T[:, 1:2]; Y /= np.linalg.norm(Y, axis=1)[:, None]; out[m] = ((a - Q[i]) * Y[i]).sum(1)
    return out
