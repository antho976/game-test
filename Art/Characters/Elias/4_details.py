"""Everything sewn or fixed to the clothes: collar, pockets, straps, cuffs, zip, buttons, plus the army chip and ring."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from tailor import *
from mathutils import noise
reset(); body, head, rigs = import_body()
jk, = load("jacket", "Jacket"); sh, = load("shirt", "Shirt"); tr, = load("trousers", "Trousers")
def weights(o, name):
    w = np.zeros(len(o.data.vertices)); g = o.vertex_groups[name].index
    for v in o.data.vertices:
        for q in v.groups:
            if q.group == g: w[v.index] = q.weight
    return w


# Sewn cuffs: an even oval band sized to his wrist. The sleeve is gathered into it and trimmed inside it.
D = np.array([.503, -.616, -.605]); D /= np.linalg.norm(D); E1 = np.cross(D, [0, 0, 1]); E1 /= np.linalg.norm(E1); E2 = np.cross(D, E1); cuffs = []
for s in (1, -1):
    flip = np.array([s, 1, 1]); W = np.array([.508, -.163, 1.080]); bc = (coords(body) * flip - W); t = bc @ D; arm_ = (np.abs(t + .030) < .03) & (np.linalg.norm(bc, axis=1) < .09)
    q = np.column_stack([bc[arm_] @ E1, bc[arm_] @ E2]); m = (q.max(0) + q.min(0)) / 2; r = (q.max(0) - q.min(0)) / 2 + .0105; print("cuff radii", r)
    jc = coords(jk) * flip - W; t = jc @ D; near = (np.linalg.norm(jc, axis=1) < .17) & (jc[:, 0] > -.13); k = smoothstep(-.085, -.056, t) * near
    uv = np.column_stack([jc @ E1, jc @ E2]) - m; f = np.linalg.norm(uv / r, axis=1).clip(1e-4); tgt = uv / f[:, None] * .97; new = uv * (1 - k[:, None]) + tgt * k[:, None]
    jc = jc + np.outer(new[:, 0] - uv[:, 0], E1) + np.outer(new[:, 1] - uv[:, 1], E2); set_coords(jk, (jc + W) * flip)
    cut(jk, W * flip - D * flip * .030, D * flip, only=lambda p, s=s: p.x * s > .36)
    v, f, K = [], [], 56; prof = [(-.0585, .0002), (-.0575, .0022), (-.054, .0030), (-.030, .0032), (-.009, .0030), (-.0055, .0020), (-.0050, .0004), (-.0060, -.0018), (-.030, -.0018)]
    for tt, o in prof:
        for a in np.linspace(0, 2 * math.pi, K, endpoint=False):
            lap = .0016 * smoothstep(.0, .06, a % (2 * math.pi)) * (a % (2 * math.pi) < .95)
            v.append((W + D * tt + E1 * (m[0] + (r[0] + o + lap) * math.cos(a)) + E2 * (m[1] + (r[1] + o + lap) * math.sin(a))) * flip)
    f = [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for j in range(len(prof) - 1) for i in range(K)]
    if s < 0: f = [x[::-1] for x in f]
    cuffs.append((v, f, (W + D * -.032 + E1 * (m[0] + (r[0] + .0046) * math.cos(.72)) + E2 * (m[1] + (r[1] + .0046) * math.sin(.72))) * flip, (E1 * math.cos(.72) + E2 * math.sin(.72)) * flip))
clean(jk, .0008)
# The simulation leaves a fine saw-tooth where the sleeve was pushed together: relax it, strongest near the cuff, keeping the big folds.
smooth(jk, 5, .5, keep=smoothstep(.30, .40, np.abs(coords(jk)[:, 0])))
c = coords(tr); smooth(tr, 120, .6, keep=smoothstep(.085, .03, np.abs(c[:, 0])) * smoothstep(.83, .88, c[:, 2]) * (c[:, 1] < -.04))      # a flat fly
push_out(tr, tree_of(body), .0045); smooth(tr, 3, .4, keep=smoothstep(.085, .03, np.abs(c[:, 0])) * smoothstep(.83, .88, c[:, 2]) * (c[:, 1] < -.04))
T = tree_of(jk); parts = []


def mesh(name, v, f):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], f); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def solidify(o, thick, offset=1.0):
    m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = thick; m.offset = offset; apply(o); return o


def lay(name, at, look, up, w, h, lift, shape=None, cell=.005, spread=2):
    """A flat piece of cloth laid on the jacket. lift(u, v) is its height, u and v run -1..1; shape(u, v) moves its outline."""
    hit, n, *_ = T.ray_cast(Vector(at) - Vector(look).normalized() * .25, Vector(look).normalized())
    near = [T.find_nearest(hit + Vector(d) * .03)[1] for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0))]; n = (n + sum(near, Vector())).normalized()
    up = (Vector(up) - n * Vector(up).dot(n)).normalized(); right = up.cross(n).normalized()
    nu, nv = max(6, int(w / cell)) + 1, max(6, int(h / cell)) + 1; P = np.zeros((nv, nu, 3)); N = np.zeros((nv, nu, 3)); U, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv))
    for j in range(nv):
        for i in range(nu):
            u, v = U[j, i], V[j, i]; du, dv = shape(u, v) if shape else (0, 0)
            o = hit + right * (u * w / 2 + du) + up * (v * h / 2 + dv) + n * .07; q, m, _, d = T.ray_cast(o, -n, .16)
            if q is None: q, m, *_ = T.find_nearest(o - n * .07)
            P[j, i], N[j, i] = q, m
    for _ in range(6): N[1:-1, 1:-1] = (N[:-2, 1:-1] + N[2:, 1:-1] + N[1:-1, :-2] + N[1:-1, 2:]) / 4
    N /= np.linalg.norm(N, axis=2)[..., None]; base = P.copy()
    for _ in range(spread * 4): P[1:-1, 1:-1] = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4
    sink = np.clip(((base - P) * N).sum(2), 0, None); P += N * sink[..., None]
    L = np.array([[lift(U[j, i], V[j, i]) for i in range(nu)] for j in range(nv)]); P += N * L[..., None]
    # sides go down into the jacket so there is never a gap
    v = [p for r in P for p in r]; f = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
    ring = [(0, i) for i in range(nu)] + [(j, nu - 1) for j in range(1, nv)] + [(nv - 1, i) for i in range(nu - 2, -1, -1)] + [(j, 0) for j in range(nv - 2, 0, -1)]; k = len(v)
    v += [base[j, i] - N[j, i] * .0025 for j, i in ring]; R = len(ring); f += [(ring[a][0] * nu + ring[a][1], k + a, k + (a + 1) % R, ring[(a + 1) % R][0] * nu + ring[(a + 1) % R][1]) for a in range(R)]
    o = mesh(name, v, f); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if (np.array(normals(o)[:nu * nv]) * N.reshape(-1, 3)).sum() < 0: o.data.flip_normals()
    o["grid"] = [nu, nv]; return o, P, N


edge = lambda u, v, s=.10: float(np.clip((1 - abs(u)) / s, 0, 1) ** .5 * np.clip((1 - abs(v)) / s, 0, 1) ** .5)
def button(P, n, r=.0088, name="Button"):
    n = Vector(n).normalized(); prof = [(0, .0016), (r * .50, .0016), (r * .62, .0030), (r * .86, .0034), (r, .0022), (r, -.001)]; K = 20
    v = [(0, 0, prof[0][1])] + [(a * math.cos(t), a * math.sin(t), z) for a, z in prof[1:] for t in np.linspace(0, 2 * math.pi, K, endpoint=False)]
    f = [(0, 1 + i, 1 + (i + 1) % K) for i in range(K)] + [(1 + q * K + i, 1 + (q + 1) * K + i, 1 + (q + 1) * K + (i + 1) % K, 1 + q * K + (i + 1) % K) for q in range(len(prof) - 2) for i in range(K)]
    o = mesh(name, v, f); o.data.transform(Matrix.Translation(Vector(P)) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4()); return o


cloth, hard = [], []
def pocket(name, s, at, look, w, h, tilt, puff, fh):
    up = (tilt * s, 0, 1)
    sag = lambda u, v: puff * edge(u, v, .22) * (1 + .35 * math.cos(v * 1.4 + .5)) + .0022 * edge(u, v, .03) + .0016 * noise.noise(Vector((u * 2.2 + at[2] * 9, v * 2.0 + s * 3, 1.7)))
    b, _, _ = lay(name, at, look, up, w, h, sag); cloth.append(b)
    top = np.array(at) + np.array([tilt * s, 0, 1]) / math.hypot(tilt, 1) * (h / 2 - fh * .30)
    point = lambda u, v: (0, -(1 - abs(u)) * fh * .20 * (v < 0) * abs(v))      # flap comes to a shallow point
    under = lambda u, v: puff * 1.15 * edge(u, v * .6 - .3, .22) + .0050 * edge(u, v, .04) + .0020 * (1 - v) * .5 + .0012 * noise.noise(Vector((u * 2.5 + s, v, 4.2)))
    f, P, N = lay(name + "Flap", tuple(top), look, up, w * 1.06, fh, under, shape=point); cloth.append(f)
    nv, nu = P.shape[:2]; hard.append(button(P[int(nv * .24), nu // 2] + N[int(nv * .24), nu // 2] * .0006, N[int(nv * .24), nu // 2]))


for s in (1, -1):
    pocket("Chest" + "LR"[s < 0], s, (.118 * s, -.12, 1.285), (-.28 * s, 1, 0), .128, .145, -.10, .0055, .056)
    pocket("Hip" + "LR"[s < 0], s, (.142 * s, -.11, .965), (-.45 * s, 1, 0), .158, .178, -.04, .0085, .062)
    # shoulder strap: sewn in at the sleeve, buttoned near the collar
    pt = lambda u, v: (0, 0) if v > -.70 else (-u * .010 * (abs(v) - .7) / .3, 0)
    o, P, N = lay("Strap" + "LR"[s < 0], (.170 * s, .022, 1.60), (0, 0, -1), (s, 0, 0), .040, .098, lambda u, v: .0034 * edge(u, v, .05) + .0016, shape=pt, cell=.004); cloth.append(o)
    nv, nu = P.shape[:2]; hard.append(button(P[int(nv * .30), nu // 2] + N[int(nv * .30), nu // 2] * .0006, N[int(nv * .30), nu // 2]))

# Collar: stands 3 cm off the neckline, folds over, and lies on the shoulders with a point at each front end.
x, vv, h = neck_space(coords(jk)); ids = [v.index for v in jk.data.vertices]; bm = bmesh.new(); bm.from_mesh(jk.data); bm.verts.ensure_lookup_table()
rim = [v for v in bm.verts if v.is_boundary and math.hypot(x[v.index] / .096, vv[v.index] / .100) < 1.16 and v.co.z > 1.44]; R = np.array([v.co for v in rim]); bm.free()
rx, rv, rh = neck_space(R); ang = np.arctan2(rx, rv); o = np.argsort(ang); R, ang = R[o], ang[o]; A = np.linspace(ang[0], ang[-1], 121); C = np.column_stack([np.interp(A, ang, R[:, i]) for i in range(3)])
for _ in range(10): C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
cx, cv, ch = neck_space(C); rad = np.column_stack([cx, np.zeros(len(cx)), np.zeros(len(cx))]) + np.outer(cv, NECK_V); rad /= np.linalg.norm(rad, axis=1)[:, None]
prof = np.array([(0, -.003), (-.004, .009), (-.0065, .020), (-.006, .030), (-.001, .0365), (.007, .0375), (.0135, .032), (.019, .022), (.0255, .010), (.032, -.003), (.038, -.016), (.0425, -.028)])
rows = []
e = np.abs(np.linspace(-1, 1, len(A))); end = smoothstep(.80, 1.0, e)
tan = np.gradient(C, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; tan *= np.sign(np.linspace(-1, 1, len(A)))[:, None]
for k, (r, z) in enumerate(prof):
    fall = max(0, k - 5) / 6; p = C + rad * (r * (1 + .25 * end * fall))[:, None] + np.outer(z - .022 * fall * end, NECK_N) - tan * (.016 * end * fall)[:, None] * -1
    rows.append(p)
K = len(rows); M = len(A); v = np.array(rows).reshape(-1, 3); f = [(k * M + i, k * M + i + 1, (k + 1) * M + i + 1, (k + 1) * M + i) for k in range(K - 1) for i in range(M - 1)]
col = mesh("Collar", v, f); push = coords(col); leaf = np.repeat(np.arange(K), M) >= 7
for _ in range(3):
    c = coords(col)
    for i in np.nonzero(leaf)[0]:
        q, n, _, d = T.find_nearest(Vector(c[i])); g = .0045
        if q is not None and (Vector(c[i]) - q).dot(n) < g: c[i] = np.array(q + n * g)
    set_coords(col, c); smooth(col, 2, .4, keep=leaf * .9)
m = col.modifiers.new("ss", "SUBSURF"); m.levels = 1; apply(col); c = coords(col); wob = np.array([noise.noise(Vector(p) * 22) for p in c]) * .0016; set_coords(col, c + normals(col) * wob[:, None]); solidify(col, .0024, 0); cloth.append(col)


def band(name, keep, out, trims=()):
    """A second layer of cloth over part of the jacket."""
    d = dup(jk, name); d.vertex_groups.clear(); bm = bmesh.new(); bm.from_mesh(d.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(keep[v.index] for v in f.verts)], context="FACES"); bm.to_mesh(d.data); bm.free()
    for p, n in trims: cut(d, p, n)
    set_coords(d, coords(d) + normals(d) * out); solidify(d, .0022, 1); return d


c = coords(jk)
for i, (v, f, at, n) in enumerate(cuffs):
    o = mesh("Cuff" + "LR"[i], v, f); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if ((coords(o)[:56] - coords(o)[:56].mean(0)) * normals(o)[:56]).sum() < 0: o.data.flip_normals()
    cloth.append(o); hard.append(button(at, n))
fz = np.linspace(.84, 1.50, 60); fr = c[:, 1] < -.02
def front_edge(s): return np.array([min([abs(x) for x in c[fr & (c[:, 0] * s > 0) & (np.abs(c[:, 2] - h) < .012), 0]] or [.04]) for h in fz])
E = {1: front_edge(1), -1: front_edge(-1)}
near = np.where(c[:, 0] > 0, np.abs(c[:, 0]) - np.interp(c[:, 2], fz, E[1]), np.abs(c[:, 0]) - np.interp(c[:, 2], fz, E[-1]))
x0, x1 = np.interp(.86, fz, E[1]) + .044, np.interp(1.44, fz, E[1]) + .044; inside = fr & (c[:, 0] > 0) & (near < .075) & (c[:, 2] < 1.49)
cloth.append(band("Placket", inside, .0016, trims=[((x0, 0, .86), (1.44 - .86, 0, -(x1 - x0))), ((0, 0, 1.470), (0, 0, 1))]))
# Zip down the other edge, open: tape and teeth.
teeth_v, teeth_f, tape = [], [], []
for s in (1, -1):
    for h in np.arange(.852, 1.462, .0042):
        ex = np.interp(h, fz, E[s]); q, n, _, d = T.ray_cast(Vector(((ex + .003) * s, -.6, h)), Vector((0, 1, 0)))
        if q is None: continue
        p = np.array(q) + np.array([-.0055 * s, .0012, 0]); k = len(teeth_v); sx, sy, sz = .0030, .0016, .0012
        teeth_v += [tuple(p + [a * sx, b * sy, d_ * sz]) for a in (-1, 1) for b in (-1, 1) for d_ in (-1, 1)]; teeth_f += [tuple(k + i for i in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        tape.append((s, p))
hard.append(mesh("ZipTeeth", teeth_v, teeth_f)); bm = bmesh.new(); bm.from_mesh(hard[-1].data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(hard[-1].data); bm.free()
for s in (1, -1):
    P = [p for q, p in tape if q == s]; v = [tuple(p + [dx * s, .0008, 0]) for p in P for dx in (-.0012, .007, .015)]; f = [(3 * i + a, 3 * i + a + 1, 3 * i + a + 4, 3 * i + a + 3) for i in range(len(P) - 1) for a in (0, 1)]
    cloth.append(solidify(mesh("ZipTape" + "LR"[s < 0], v, f), .0012, 0))

# The old army chip, clipped to the bone behind his right ear: the side the camera looks over.
H = tree_of(head); q, n, *_ = H.ray_cast(Vector((-.30, .150, 1.702)), Vector((.235, -.098, 0)).normalized())
print("chip at", tuple(round(a, 4) for a in q), "normal", tuple(round(a, 3) for a in n)); chip = []
F = n.to_track_quat("Z", "Y").to_matrix().to_4x4(); F = Matrix.Translation(q) @ F @ Matrix.Rotation(math.radians(8), 4, "Z")
def box(name, sx, sy, sz, at, bevel, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name; o.data.transform(Matrix.Diagonal((sx, sy, sz, 1))); m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = seg; m.limit_method = "NONE"; apply(o)
    o.data.transform(F @ Matrix.Translation(at)); return o
def cyl(name, r, h, at, bevel=.0003, n=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=n); o = bpy.context.object; o.name = name; m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = 2; m.limit_method = "ANGLE"; apply(o); o.data.transform(F @ Matrix.Translation(at)); return o
chip += [box("ChipBase", .0215, .0345, .0050, (0, 0, .0008), .0021), box("ChipBody", .0180, .0300, .0042, (0, 0, .0042), .0013), box("ChipPlate", .0120, .0130, .0012, (0, .0050, .0066), .0004, 2), box("ChipSlot", .0100, .0016, .0010, (0, -.0040, .0063), .0003, 2), box("ChipSlot2", .0100, .0016, .0010, (0, -.0070, .0063), .0003, 2)]
chip += [cyl("ChipScrew", .0012, .0010, (a * .0070, b * .0130, .0066)) for a in (-1, 1) for b in (-1, 1)]; led = cyl("ChipLight", .0011, .0012, (0.0042, -.0108, .0065), .0003)
# wedding ring
B = {b.name: b for r in rigs for b in r.data.bones}; arm = [r for r in rigs if "ring_01_l" in r.data.bones][0]; a, b = (arm.matrix_world @ arm.data.bones[k].head_local for k in ("ring_01_l", "ring_02_l")); d = (b - a).normalized(); mid = a.lerp(b, .46)
bt = tree_of(body); r = np.array([(bt.ray_cast(mid, (Matrix.Rotation(t, 3, d) @ d.orthogonal()))[0] - mid).length if bt.ray_cast(mid, (Matrix.Rotation(t, 3, d) @ d.orthogonal()))[0] else .010 for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]); r = np.minimum(r, np.median(r) * 1.15); print("ring radius", r.min(), r.max())
v, f = [], []; sec = [(0, -.0023), (.0011, -.0021), (.0016, -.0010), (.0017, 0), (.0016, .0010), (.0011, .0021), (0, .0023)]; K = 40
for i, t in enumerate(np.linspace(0, 2 * math.pi, K, endpoint=False)):
    w = Matrix.Rotation(t, 3, d) @ d.orthogonal().normalized(); rr = np.interp(t, np.linspace(0, 2 * math.pi, 25), np.r_[r, r[0]]) * .4 + r.mean() * .6
    v += [tuple(mid + w * (rr - .0001 + o) + d * z) for o, z in sec]
S_ = len(sec); f = [(i * S_ + j, i * S_ + j + 1, ((i + 1) % K) * S_ + j + 1, ((i + 1) % K) * S_ + j) for i in range(K) for j in range(S_ - 1)]; ring = mesh("Ring", v, f)
bm = bmesh.new(); bm.from_mesh(ring.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ring.data); bm.free()
for o in cloth: o["kind"] = "cloth"
for o in hard: o["kind"] = "metal"
for o in chip: o["kind"] = "chip"
led["kind"] = "led"; ring["kind"] = "gold"
dup(jk, "JacketSheet")                                  # single layer, for the game mesh and the bake
solidify(jk, .0020, -1)
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/details.blend")
G = (.155, .165, .105); skin = (.5, .35, .28); boots = boot_colliders()
pal = [(jk, G), (sh, (.33, .33, .33)), (tr, (.10, .10, .11)), (body, skin), (head, skin), (led, (.9, .3, .02)), (ring, (.7, .5, .2))] + [(o, (.17, .18, .115)) for o in cloth] + [(o, (.35, .33, .28)) for o in hard] + [(o, (.12, .13, .11)) for o in chip] + [(b, (.1, .065, .045)) for b in boots]
show(f"{WORK}/shots/dt", pal, target=(0, 0, 1.18), views=((.7, -2.6, 1.4), (-1.0, 2.4, 1.4)), samples=32, lens=64, size=(900, 1000))
show(f"{WORK}/shots/dc", pal, target=(0, -.02, 1.48), views=((.35, -1.3, 1.62), (-.9, .9, 1.75)), samples=32, lens=70, size=(900, 900))
show(f"{WORK}/shots/dh", pal, target=(.46, -.12, 1.10), views=((.75, -.95, 1.25), (.95, .35, 1.25)), samples=32, lens=85, size=(900, 700))
