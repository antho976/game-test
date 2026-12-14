"""Blender. Puts the simulated folds (drape.py) on the sculpted clothes and on the game mesh.

blender -b --python fold.py -- <who>      reads <CLOTHES_WORK>/<who>/{game.blend, mesh.npz, idle.npz, bent.npz}
Writes <who>/idle/b/game.blend and <who>/bent/b/game.blend for the bakers (Art/Characters/*/6_bake.py and the like), <who>/masks.npz
for the textures that say which limb a fold belongs to, and <who>/outfit.fbx: the standing shape, with one shape key per limb that bends."""
import bpy, os, sys
import numpy as np
from mathutils.kdtree import KDTree
WORK = os.environ["CLOTHES_WORK"]; who = sys.argv[sys.argv.index("--") + 1]; HOME = f"{WORK}/{who}"; LIMBS = ("ArmL", "ArmR", "LegL", "LegR")
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
TOP = "Jacket" if who == "elias" else "Jumper"


class cKDTree:
    """The little of scipy's tree that is used here: Blender has no scipy."""
    def __init__(s, P):
        s.n = len(P); s.t = KDTree(s.n); [s.t.insert(p, i) for i, p in enumerate(P)]; s.t.balance()
    def query(s, c, k): r = [s.t.find_n(p, k) for p in c]; return np.array([[x[2] for x in q] for q in r]), np.array([[x[1] for x in q] for q in r])


def coords(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3).astype(float)
def put(o, c): o.data.vertices.foreach_set("co", np.asarray(c, np.float32).ravel()); o.data.update()


def field(P, D, size=.006, reach=.03):
    """How far the cloth near a point has moved: an average over the closest sheet points, fading out away from the cloth."""
    t = cKDTree(P)
    def at(c):
        d, i = t.query(c, 32); w = np.exp(-((d - d[:, :1]) / size) ** 2); w /= w.sum(1, keepdims=True); return (D[i] * w[..., None]).sum(1) * step(reach, reach * .5, d[:, 0])[:, None]
    return at


bpy.ops.wm.open_mainfile(filepath=f"{HOME}/game.blend"); O = bpy.data.objects; z = np.load(f"{HOME}/mesh.npz", allow_pickle=True); pose = {p: np.load(f"{HOME}/{p}.npz") for p in ("idle", "bent")}
rest = {g: z[f"{g}_high/v"] for g in (TOP, "Trousers")}; move = {p: {g: field(rest[g], pose[p][f"{g}_high/rest"] - rest[g]) for g in rest} for p in pose}
own = {TOP: TOP, "Trousers": "Trousers"}; hang = [n for n in ("Collar_high",) if n in O]; hard = [n for n in ("Hardware",) if n in O]
base = {n: coords(O[n]) for n in (*own, *hang, *hard)}; new = {}
for p in pose:
    new[p] = {n: base[n] + move[p][g](base[n]) for n, g in own.items()}
    for g in rest: new[p][g + "_high"] = pose[p][f"{g}_high/rest"]


# ---- no layer may turn inside out or show through the one above it
def triangles(o): o.data.calc_loop_triangles(); return np.array([t.vertices for t in o.data.loop_triangles])
def facing(c, T): n = np.cross(c[T[:, 1]] - c[T[:, 0]], c[T[:, 2]] - c[T[:, 0]]); return n / np.linalg.norm(n, axis=1, keepdims=True).clip(1e-12)


def eased(o, start, d, most, flat=.55):
    """The same movement, held back where it would fold a surface onto itself or pull it further than cloth goes."""
    T = triangles(o); e = np.array([x.vertices for x in o.data.edges]); n = len(start); deg = np.bincount(e.ravel(), minlength=n).clip(1); k = np.minimum(1, most / np.linalg.norm(d, axis=1).clip(1e-9)); before = facing(start, T)
    def even(k): a = np.bincount(e[:, 0], k[e[:, 1]], n) + np.bincount(e[:, 1], k[e[:, 0]], n); return np.minimum(k, (a / deg + k) / 2)
    for i in range(90):
        for _ in range(3): k = even(k)
        bad = (facing(start + d * k[:, None], T) * before).sum(1) < flat
        if not bad.any(): break
        k[np.unique(T[bad])] *= .8
    return d * k[:, None], int(bad.sum())


def laid(o, c, sheet, T2, only):
    """Points where the game mesh is pinched (it was cut down from older wrinkles) are laid flat on the simulated sheet."""
    from mathutils.bvhtree import BVHTree
    T = triangles(o); e = np.array([x.vertices for x in o.data.edges]); n = len(c); deg = np.bincount(e.ravel(), minlength=n).clip(1); t = BVHTree.FromPolygons(sheet.tolist(), T2.tolist()); c = c.copy(); uses = np.zeros(n)
    around = lambda v: (np.bincount(e[:, 0], v[e[:, 1]], n) + np.bincount(e[:, 1], v[e[:, 0]], n)) / deg
    once = {}
    for f in o.data.polygons:
        for q in f.edge_keys: once[q] = once.get(q, 0) + 1
    hem = np.zeros(n); hem[[q for k, v in once.items() if v == 1 for q in k]] = 1
    for _ in range(5): hem = np.maximum(hem, (around(hem) > 0).astype(float))
    first = None
    for i in range(40):
        mid = c[T].mean(1); hit = [t.find_nearest(q, .02) for q in mid]; up = np.array([h[1][:] if h[0] is not None else (0, 0, 0) for h in hit]); wrong = ((facing(c, T) * up).sum(1) < .7) & (np.linalg.norm(up, axis=1) > .5)
        share = np.zeros(n); np.add.at(share, T.ravel(), np.repeat(wrong, 3).astype(float)); share /= np.bincount(T.ravel(), minlength=n).clip(1); wide = share
        for _ in range(3): wide = around(wide)
        at = (share > 0) & (wide < .4) & (hem == 0) & only          # a whole area that looks the other way is lining, not a pinch
        if first is None: first = int(at.sum())
        if not at.any(): break
        at = at.astype(float); at = np.maximum(at, (around(at) > 0) * .5 * (hem == 0) * only); near = np.stack([around(c[:, q]) for q in range(3)], 1); c += (near - c) * (.7 * at)[:, None]
        for q in np.where(at > 0)[0]:
            h = t.find_nearest(c[q], .015)
            if h[0] is not None: c[q] += (np.array(h[0]) - c[q]) * .8 * at[q]
    return c, first, int((at > 0).sum())


for n in own:
    if n == TOP:                                         # only the sleeves have old pinches; pockets and hems are meant to have edges
        arm = {g.index for g in O[n].vertex_groups if g.name.startswith(("upperarm", "lowerarm"))}; sleeve = np.array([sum(g.weight for g in v.groups if g.group in arm) > .3 for v in O[n].data.vertices])
        flat, pin, still = laid(O[n], base[n], rest[n], triangles(O[n + "_high"]), sleeve); print("FOLD", who, n, "points pinched in the old sleeves:", pin, "->", still); base[n] = flat
        for p in pose: new[p][n] = base[n] + move[p][n](base[n])
    d, left = eased(O[n], base[n], new["idle"][n] - base[n], .05); new["idle"][n] = base[n] + d; d, left2 = eased(O[n], new["idle"][n], new["bent"][n] - new["idle"][n], .035); new["bent"][n] = new["idle"][n] + d; print("FOLD", who, n, "still folded over:", left, left2)
for p in pose:                                           # the collar, zip and buttons go where the finished jacket went
    with_top = field(base[TOP], new[p][TOP] - base[TOP], .012, .03)
    for n in hang + hard: new[p][n] = base[n] + with_top(base[n])
if "Shirt" in O:                                         # under the jacket the shirt steps back: nobody sees it there
    from mathutils.bvhtree import BVHTree
    o = O["Shirt"]; c = coords(o); nn = np.empty(len(c) * 3, np.float32); o.data.vertex_normals.foreach_get("vector", nn); nn = nn.reshape(-1, 3); T = triangles(O[TOP]).tolist(); cover = np.zeros(len(c))
    for q in (new["idle"][TOP], new["bent"][TOP]):
        t = BVHTree.FromPolygons(q.tolist(), T); cover = np.maximum(cover, [float(t.ray_cast(p - v * .02, v, .07)[0] is not None) for p, v in zip(c.astype(float), nn.astype(float))])
    e = np.array([x.vertices for x in o.data.edges]); deg = np.bincount(e.ravel(), minlength=len(c)).clip(1); deep = cover.copy()
    for _ in range(3): deep = np.minimum(deep, (np.bincount(e[:, 0], deep[e[:, 1]], len(c)) + np.bincount(e[:, 1], deep[e[:, 0]], len(c))) / deg)
    for _ in range(8): deep = .5 * deep + .5 * (np.bincount(e[:, 0], deep[e[:, 1]], len(c)) + np.bincount(e[:, 1], deep[e[:, 0]], len(c))) / deg
    # At the neck it shows. There it lies a little off the skin and moves with it, so the two cannot cross when he turns his head.
    H = O["Head"]; hc = coords(H); skin = BVHTree.FromPolygons(hc.tolist(), triangles(H).tolist()); hit = [skin.find_nearest(p) for p in c]; far = np.array([h[3] for h in hit]); off = np.array([(p - np.array(h[0])) @ np.array(h[1]) for p, h in zip(c, hit)]); out = np.array([h[1][:] for h in hit])
    neck = step(.05, .02, far)
    uses = {}                                            # the open edge at the neck: from the highest point along edges with one face
    for f in o.data.polygons:
        for q in f.edge_keys: uses[q] = uses.get(q, 0) + 1
    rim = {}
    for (a, b), k in uses.items():
        if k == 1: rim.setdefault(a, []).append(b); rim.setdefault(b, []).append(a)
    edge = {max(rim, key=lambda q: c[q, 2])}; todo = list(edge)
    while todo:
        for q in rim[todo.pop()]:
            if q not in edge and c[q, 2] > 1.46: edge.add(q); todo.append(q)
    deep *= step(.02, .045, cKDTree(c[sorted(edge)]).query(c, 1)[0][:, 0]); print("FOLD", who, "points on the neck edge:", len(edge))
    lift = np.maximum(0, .005 - off) * neck
    def around(v): return (np.bincount(e[:, 0], v[e[:, 1]], len(c)) + np.bincount(e[:, 1], v[e[:, 0]], len(c))) / deg
    for _ in range(4): lift = np.maximum(lift, around(lift))
    for _ in range(4): out = np.stack([around(out[:, k]) for k in range(3)], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True).clip(1e-9)
    for p in pose: new[p]["Shirt"] = c - nn * (.020 * deep)[:, None] + out * lift[:, None]
    names = [g.name for g in H.vertex_groups]; as_body = [("neck_02" if "NeckA" in k or "NeckBackA" in k or "Adams" in k or k == "head" or "Hair" in k else "neck_01") if k.startswith("FACIAL") or k == "head" else k for k in names]
    W = [{} for _ in H.data.vertices]
    for v in H.data.vertices:
        for g in v.groups: W[v.index][as_body[g.group]] = W[v.index].get(as_body[g.group], 0) + g.weight
    d, i = cKDTree(hc).query(c, 6); old = [g.name for g in o.vertex_groups]
    for v in o.data.vertices:
        t = float(neck[v.index])
        if t <= 0: continue
        mix = {old[g.group]: g.weight * (1 - t) for g in v.groups}; w = 1 / d[v.index].clip(1e-4); w /= w.sum()
        for k, j in zip(w, i[v.index]):
            for b, q in W[j].items(): mix[b] = mix.get(b, 0) + t * k * q
        total = sum(mix.values())
        for b, q in mix.items(): (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v.index], q / total, "REPLACE")
    print("FOLD", who, "shirt points at the neck:", int((neck > 0).sum()), "lifted by up to", round(float(lift.max()) * 1000, 1), "mm")
    print("FOLD", who, "shirt points under the jacket:", int(cover.sum()), "of", len(c))

# ---- which limb moves which fold
def limbs(n):
    o = O[n]; names = [g.name for g in o.vertex_groups]; A = np.zeros(len(o.data.vertices))
    arm = {i for i, k in enumerate(names) if k.startswith(("upperarm", "lowerarm", "hand", "wrist"))}
    for v in o.data.vertices: A[v.index] = sum(g.weight for g in v.groups if g.group in arm)
    c = base[n]; legs = float(n == 'Trousers'); near = cKDTree(c)
    d, i = near.query(c, 24); ok = d < .07; w = np.where(ok, np.exp(-(np.where(ok, d, 1) / .035) ** 2), 0); A2 = (np.where(ok, A[np.where(ok, i, 0)], 0) * w).sum(1) / w.sum(1)
    A = A2.clip(0, 1); left = step(-.045, .045, c[:, 0]); return np.stack([A * (c[:, 0] > 0), A * (c[:, 0] <= 0), left * legs, (1 - left) * legs], 1)          # a hem that follows the thighs would ride up behind when he crouches: the legs fold only the trousers
share = {n: limbs(n) for n in (*own, *hard)}

# ---- the two sculpts for the bakers
# The body would show through as dark stains where the cloth lies close, so it steps back from everything it wears.
b = O["Body"]; c = coords(b); nn = np.empty(len(c) * 3, np.float32); b.data.vertex_normals.foreach_get("vector", nn); put(b, c - nn.reshape(-1, 3) * (.035 * step(.07, .03, np.minimum(cKDTree(rest[TOP]).query(c, 1)[0][:, 0], cKDTree(rest["Trousers"]).query(c, 1)[0][:, 0])))[:, None])
for p in pose:
    os.makedirs(f"{HOME}/{p}/b", exist_ok=True); os.makedirs(f"{HOME}/{p}/tex", exist_ok=True)
    for n, c in new[p].items():
        o = O[n]
        if "custom_normal" in o.data.attributes: o.data.attributes.remove(o.data.attributes["custom_normal"])
        put(o, c)
    bpy.ops.wm.save_as_mainfile(filepath=f"{HOME}/{p}/b/game.blend", copy=True)
M = {}
for n in own:
    me = O[n].data; me.calc_loop_triangles(); T = np.array([t.loops for t in me.loop_triangles]); V = np.array([t.vertices for t in me.loop_triangles]); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); M[n + "/uv"] = uv.reshape(-1, 2)[T]; M[n + "/w"] = share[n][V]
np.savez(f"{HOME}/masks.npz", **M)

# ---- the game mesh: standing shape, and what each bent limb changes
parts = [n for n in ("Jacket", "Jumper", "Trousers", "Shirt", "Hardware", "Boots", "Feet") if n in O]; foot = "Boots" if "Boots" in O else "Feet"; copies = []
def dup(o, name): n = o.copy(); n.data = o.data.copy(); n.name = name; bpy.context.collection.objects.link(n); n.hide_set(False); n.hide_render = False; return n
for n in parts:
    o = dup(O[n], n + "_x"); copies.append(o)
    if n in new["idle"]: put(o, new["idle"][n])
    d = new["bent"][n] - new["idle"][n] if n in new["idle"] else np.zeros((len(o.data.vertices), 3)); s = share.get(n, np.zeros((len(d), 4)))
    for k, l in enumerate(LIMBS): a = o.data.attributes.new("to" + l, "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", (d * s[:, k:k + 1]).astype(np.float32).ravel())
R = dup(copies[parts.index(foot)], foot + "R_x"); c = coords(R); c[:, 0] *= -1; put(R, c); R.data.flip_normals(); copies.append(R)
for g in R.vertex_groups: g.name = g.name[:-2] + "_r"
for o in copies:
    for a in [a.name for a in o.data.attributes if a.name in ("kind", "panel", "layer", "part", "arm")]: o.data.attributes.remove(o.data.attributes[a])
    o.parent = None
for x in bpy.context.selected_objects: x.select_set(False)
for o in copies: o.select_set(True)
bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join(); out = bpy.context.object; Who = who.capitalize(); out.name = out.data.name = f"SKM_{Who}_Outfit"; out.data.uv_layers[0].name = "UVMap"
none = sum(sum(q.weight for q in v.groups) < .9 for v in out.data.vertices); assert not none, none
c = coords(out); out.shape_key_add(name="Basis"); change = {}
for l in LIMBS:
    a = np.empty(len(c) * 3, np.float32); out.data.attributes["to" + l].data.foreach_get("vector", a); a = a.reshape(-1, 3); change[l] = (int((np.linalg.norm(a, axis=1) > .0005).sum()), round(float(np.linalg.norm(a, axis=1).max()), 3)); k = out.shape_key_add(name=l, from_mix=False); k.data.foreach_set("co", (c + a).astype(np.float32).ravel())
for l in LIMBS: out.data.attributes.remove(out.data.attributes["to" + l])
rig = [r for r in O if r.type == "ARMATURE" and "ring_01_l" in r.data.bones][0]
out.data.transform(rig.matrix_world.inverted(), shape_keys=True); out.parent = rig; m = out.modifiers.new("Armature", "ARMATURE"); m.object = rig
for o in bpy.context.selected_objects: o.select_set(False)
rig.hide_set(False); out.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=f"{HOME}/outfit.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, use_armature_deform_only=False, armature_nodetype="NULL", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", use_mesh_modifiers=False)
print("FOLD", who, len(c), "points, moved by each limb:", change, [m.name for m in out.data.materials])
