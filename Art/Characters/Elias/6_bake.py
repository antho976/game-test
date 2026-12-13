"""Bakes the sculpted folds, contact shadows and positions of every garment to images, and writes the seam lines for 7_paint.py."""
import sys, os, time; sys.path.insert(0, os.path.dirname(__file__))
from tailor import *
bpy.ops.wm.open_mainfile(filepath=f"{WORK}/b/game.blend"); OUT = f"{WORK}/tex"; os.makedirs(OUT, exist_ok=True)
SETS = globals().get("SETS") or {"Jacket": (4096, ["Jacket_high", "Collar_high"]), "Trousers": (4096, ["Trousers_high"]), "Shirt": (2048, ["Shirt_high"]), "Boots": (2048, ["BootUpper_high", "BootLaces_high"]), "Hardware": (1024, [])}
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(SETS)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = False; sc.render.bake.margin = 0
sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.light_settings.distance = .045
low = {n: bpy.data.objects[n] for n in SETS}
for o in bpy.data.objects: o.hide_render = o.name not in ("Body", "Head") and o.name not in SETS


def bake(o, name, size, kind, samples, high=(), emit=None):
    t = time.time(); im = bpy.data.images.new(name, size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.generated_color = (0, 0, 0, 0)
    m = bpy.data.materials.new("bake"); m.use_nodes = True; nt = m.node_tree; tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = im; nt.nodes.active = tex; o.data.materials.clear(); o.data.materials.append(m)
    if emit:
        nt.nodes.clear(); tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = im; nt.nodes.active = tex; e = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], out.inputs[0])
        if emit == "pos": g = nt.nodes.new("ShaderNodeNewGeometry"); v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "ADD"; v.inputs[1].default_value = (2, 2, 2); nt.links.new(g.outputs["Position"], v.inputs[0]); nt.links.new(v.outputs[0], e.inputs[0])
        else: g = nt.nodes.new("ShaderNodeAttribute"); g.attribute_name = emit; nt.links.new(g.outputs["Fac"], e.inputs[0])
    sc.cycles.samples = samples
    for x in bpy.context.selected_objects: x.select_set(False)
    for h in high: h.hide_render = False; h.hide_set(False); h.select_set(True)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    kw = dict(use_selected_to_active=True, cage_extrusion=.006, max_ray_distance=.014) if high else {}
    bpy.ops.object.bake(type=kind, margin=0, use_clear=True, **kw)
    for h in high: h.hide_render = True
    a = np.empty(size * size * 4, dtype=np.float32); im.pixels.foreach_get(a); np.save(f"{OUT}/{name}.npy", a.reshape(size, size, 4)[::-1, :, :3]); bpy.data.images.remove(im); print(f"BAKE {name} {time.time() - t:.0f}s", flush=True)


for n in only:
    size, hi = SETS[n]; o = low[n]; me = o.data; a = np.empty(len(me.polygons), dtype=np.int32); me.attributes["layer"].data.foreach_get("value", a)
    b = dup(o, n + "_bake"); b.hide_render = False; bm = bmesh.new(); bm.from_mesh(b.data); Y = bm.faces.layers.int["layer"]; bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[Y] == 2], context="FACES"); bm.to_mesh(b.data); bm.free(); me = b.data
    # ---- seam lines: which texture edges are sewn, how far along the seam each one is, and which piece it belongs to
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table(); U = bm.loops.layers.uv[0]; K = bm.edges.layers.int["kind"]; Y = bm.faces.layers.int["layer"]; Z = bm.faces.layers.int["panel"]
    isl = np.full(len(bm.faces), -1); count = 0
    def same(l, e):
        m = [x for x in e.link_loops if x is not l]; return [x.face for x in m if (x[U].uv - l.link_loop_next[U].uv).length < 1e-6 and (x.link_loop_next[U].uv - l[U].uv).length < 1e-6]
    for f in bm.faces:
        if isl[f.index] >= 0: continue
        st = [f]; isl[f.index] = count
        while st:
            g = st.pop()
            for l in g.loops:
                for h in same(l, l.edge):
                    if isl[h.index] < 0: isl[h.index] = count; st.append(h)
        count += 1
    pos = {}                                             # distance along each chain of seam edges, per (edge, vertex)
    for e0 in bm.edges:
        if not e0[K] or e0 in pos: continue
        for start in (0, 1):
            e, v, s = e0, e0.verts[start], 0.0 if start == 0 else None
            if start == 0: pos[e0] = {e0.verts[0]: 0.0, e0.verts[1]: e0.calc_length()}; v = e0.verts[1]; s = e0.calc_length(); sign = 1
            else: v = e0.verts[0]; s = 0.0; sign = -1
            while True:
                nx = [x for x in v.link_edges if x[K] == e0[K] and x not in pos]
                if not nx: break
                d = (v.co - e.other_vert(v).co).normalized(); nx.sort(key=lambda x: -d.dot((x.other_vert(v).co - v.co).normalized())); x = nx[0]; w = x.other_vert(v); t = s + sign * x.calc_length(); pos[x] = {v: s, w: t}; e, v, s = x, w, t
    lines, tris = [], []
    for f in bm.faces:
        L = list(f.loops)
        for i in range(1, len(L) - 1): tris.append((*L[0][U].uv, *L[i][U].uv, *L[i + 1][U].uv, isl[f.index], f[Y], f[Z]))
        for l in L:
            if l.edge[K] and l.edge in pos:
                q = pos[l.edge]; nb = [g[Z] for g in l.edge.link_faces if g is not f]; m = (l.vert.co + l.link_loop_next.vert.co) / 2
                lines.append((*l[U].uv, *l.link_loop_next[U].uv, q[l.vert], q[l.link_loop_next.vert], l.edge[K], isl[f.index], 1 if nb and f[Z] > nb[0] else 0, *m))
    bm.free(); np.savez(f"{OUT}/{n}_lines.npz", lines=np.array(lines, dtype=np.float32), tris=np.array(tris, dtype=np.float32), metres=o["metres"], size=size); print("BAKE", n, "pieces", count, "seam edges", len(lines), flush=True)
    o.hide_render = True
    if hi: bake(b, n + "_nrm", size, "NORMAL", 4, [bpy.data.objects[h] for h in hi])
    bake(b, n + "_pos", size // 2, "EMIT", 1, emit="pos")
    if "part" in o.data.attributes: bake(b, n + "_part", size, "EMIT", 1, emit="part")
    bake(b, n + "_ao", size // 2, "AO", 48)
    bpy.data.objects.remove(b); o.hide_render = False
