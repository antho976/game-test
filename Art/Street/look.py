"""Draws the Street set, or single pieces of it, without the engine (Cycles on the processor), with M_Home's own sums for colour, shine and wear.

  blender -b --factory-startup -P Art/Street/look.py -- <picture> [<picture> ...] [samples=48] [w=960] [h=540]
  pictures: a camera from CAMS, or  SM_Name[:yaw[:pitch[:zoom]]]  for one piece by itself"""
import bpy, json, math, os, re, sys, time
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + "/../.."); LIB = ROOT + "/Saved/StreetShots/lib/"; OUT = ROOT + "/Saved/StreetShots/"
CAMS = {  # from, to, lens (mm on a 36 mm film)
    "reveal": ((11.2, 3, 3.6), (60, 4, 9), 24), "walk": ((24, 5, 4.0), (70, 3, 5), 24), "back": ((45, 8, 3.9), (12, 3, 4), 24), "plane": ((40, 5.5, 4.0), (230, 10, 70), 85), "stairs": ((8.3, 3, 1.65), (14, 3, 4.2), 20),
    "road": ((41.5, 4.6, 3.6), (49.5, 7.6, 2.2), 28), "hole": ((46, 5.0, 4.1), (53, 9.5, 1.4), 24), "bay": ((31, 6, 4.0), (37, -7, 14), 35), "mid": ((56, 4.5, 4.0), (90, 4, 8), 28), "end": ((70, 4, 4.0), (90, 6, 7), 24), "side": ((30, 4.5, 4.0), (26, 13, 5), 24), "top": ((10, -40, 75), (60, 3, 2), 28), "topback": ((120, 60, 70), (50, 3, 5), 28), "car": ((23.6, 3.9, 3.7), (25.6, -1.6, 3.3), 24), "face": ((20, 4.6, 3.6), (25.6, 7.9, 3.0), 35), "wreck": ((57.5, 4.3, 3.8), (61.2, 7.6, 3.1), 30), "bus": ((32, 5.2, 4.0), (41, -5, 4), 26), "engine": ((58.5, 4.2, 4.0), (66, -1, 3.4), 30)}
args = [a for a in sys.argv[sys.argv.index("--") + 1:]]; opt = dict(a.split("=", 1) for a in args if "=" in a and not a.startswith("SM_")); shots = [a for a in args if "=" not in a]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
FOG, DENS = (.40, .44, .465), float(opt.get("fog", .0034))

# ---- materials
src = open(ROOT + "/Tools/Editor/import_home.py").read(); ns = {}; blk = src[src.index("    S = lambda t=None"):]; blk = blk[:blk.index("\n    }\n") + 6]; exec("\n".join(l[4:] for l in blk.splitlines()), ns); HOME = ns["SLOTS"]
MINE = json.load(open(HERE + "/materials.json")); IMG = {}
def image(n, colour):
    if n not in IMG:
        f = next((d + n + x for d in (HERE + "/Textures/", ROOT + "/Art/Home/Textures/") for x in (".jpg", ".png") if os.path.exists(d + n + x)), None)
        IMG[n] = bpy.data.images.load(f) if f else None
        if IMG[n]: IMG[n].alpha_mode = "CHANNEL_PACKED"; IMG[n].colorspace_settings.name = "sRGB" if colour else "Non-Color"
    return IMG[n]
DEF = dict(Tiles=1, WearTiles=.85, Wear=.35, Scratch=0, Dirt=.5, Dust=.15, Tint=(1, 1, 1), Lum=.5, Contrast=1, Recolor=0, Vary=.1, Blotch=.25, DirtTint=(.42, .36, .28), WearTint=(.4, .4, .4), RMin=0, RMax=1, Smear=.2, WearRough=.4, BumpAmount=1, Metal=0, WearMetal=0, Specular=.5)
def build(slot):
    m = bpy.data.materials.get(slot) or bpy.data.materials.new(slot); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()
    d = MINE.get(slot)
    if d and not d.get("reuse"): tex, p = d["set"], {**DEF, **d["params"]}
    else: h = dict(HOME.get(slot, {})); tex = h.get("tex"); p = {**DEF, **h}; p["parent"] = h.get("parent")
    def node(t, **k):
        n = N.new(t)
        for a, v in k.items(): setattr(n, a, v)
        return n
    def M(op, *a):
        n = node("ShaderNodeMath", operation=op)
        for i, v in enumerate(a): (L.new(v, n.inputs[i]) if hasattr(v, "links") or hasattr(v, "is_linked") else setattr(n.inputs[i], "default_value", v))
        return n.outputs[0]
    sat = lambda x: M("MINIMUM", M("MAXIMUM", x, 0.0), 1.0)
    def V(op, a, b):
        n = node("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate((a, b)):
            if hasattr(v, "is_linked"): L.new(v, n.inputs[i])
            elif isinstance(v, (int, float)): n.inputs[i].default_value = (v, v, v)
            else: n.inputs[i].default_value = tuple(v)
        return n.outputs[0]
    def sv(v, s):
        n = node("ShaderNodeVectorMath", operation="SCALE"); L.new(v, n.inputs[0]); (L.new(s, n.inputs[3]) if hasattr(s, "is_linked") else setattr(n.inputs[3], "default_value", s)); return n.outputs[0]
    def mix(a, b, t): return V("ADD", sv(a, M("SUBTRACT", 1.0, t)), sv(b, t))
    const = lambda c: (lambda n: ([setattr(n.inputs[i], "default_value", c[i]) for i in range(3)], n.outputs[0])[1])(node("ShaderNodeCombineXYZ"))
    uv = node("ShaderNodeUVMap").outputs[0]; vc = node("ShaderNodeVertexColor", layer_name="Col"); s = node("ShaderNodeSeparateColor"); L.new(vc.outputs[0], s.inputs[0]); R, G, B = s.outputs[:3]
    def img(n, scale, colour):
        i = image(n, colour)
        if not i: return None
        t = node("ShaderNodeTexImage", image=i); L.new(sv(uv, scale), t.inputs[0]); return t
    w = img("T_Wear_M", p["WearTiles"], False); ws = node("ShaderNodeSeparateColor"); L.new(w.outputs[0], ws.inputs[0]); Wr, Wg, Wb, Wa = *ws.outputs[:3], w.outputs[1]
    D = img(f"T_{tex}_D", p["Tiles"], True) if tex else None; Dc = D.outputs[0] if D else const((.5,) * 3 if False else (1, 1, 1)); Mm = img(f"T_{tex}_M", p["Tiles"], False) if tex else None
    lum = M("DIVIDE", V("DOT_PRODUCT", Dc, (.3, .59, .11)), max(p["Lum"], .01)) if D else None
    if D: ld = node("ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(Dc, ld.inputs[0]); ld.inputs[1].default_value = (.3, .59, .11); lum = M("DIVIDE", ld.outputs[1], max(p["Lum"], .01))
    else: lum = M("ADD", 1.0, 0.0)
    T = const(p["Tint"][:3]); c = mix(V("MULTIPLY", Dc, T), sv(T, M("ADD", 1 - p["Contrast"], M("MULTIPLY", lum, p["Contrast"]))), min(1.0, p["Recolor"]) + 0.0) if True else None
    c = sv(c, M("ADD", 1.0, M("MULTIPLY", M("SUBTRACT", B, .5), p["Vary"]))); c = sv(c, M("ADD", 1.0, M("MULTIPLY", M("SUBTRACT", Wb, .5), p["Blotch"])))
    g = sat(M("MULTIPLY", G, 1.3)); d_ = sat(M("ADD", M("MULTIPLY", g, p["Dirt"]), M("MULTIPLY", sat(M("SUBTRACT", M("MULTIPLY", Wa, 1.4), .2)), p["Dust"] * .5)))
    c = mix(c, V("MULTIPLY", c, p["DirtTint"][:3]), d_)
    x = M("MULTIPLY", R, M("ADD", M("ADD", M("MULTIPLY", Wb, .55), M("MULTIPLY", Wa, .75)), .12)); t = sat(M("DIVIDE", M("SUBTRACT", x, 1 - p["Wear"]), .12)); t = M("MULTIPLY", M("MULTIPLY", t, t), M("SUBTRACT", 3.0, M("MULTIPLY", t, 2.0))); wear = sat(M("ADD", t, M("MULTIPLY", Wg, p["Scratch"])))
    c = mix(c, const(p["WearTint"][:3]), wear)
    if Mm: ms = node("ShaderNodeSeparateColor"); L.new(Mm.outputs[0], ms.inputs[0]); mg = ms.outputs[1]
    else: mg = M("ADD", .5, 0.0)
    r = M("ADD", p["RMin"], M("MULTIPLY", sat(mg), p["RMax"] - p["RMin"])); r = M("ADD", r, M("ADD", M("MULTIPLY", M("SUBTRACT", Wr, .42), p["Smear"]), M("MULTIPLY", M("SUBTRACT", Wa, .3), p["Dust"] * .5)))
    dr = sat(M("MULTIPLY", g, p["Dirt"])); r = M("ADD", r, M("MULTIPLY", dr, .22)); r = M("ADD", M("MULTIPLY", r, M("SUBTRACT", 1.0, wear)), M("MULTIPLY", wear, p["WearRough"])); r = M("MINIMUM", M("MAXIMUM", r, .035), 1.0)
    me = M("ADD", M("MULTIPLY", M("MULTIPLY", M("SUBTRACT", 1.0, M("MULTIPLY", dr, .6)), p["Metal"]), M("SUBTRACT", 1.0, wear)), M("MULTIPLY", wear, p["WearMetal"]))
    b = node("ShaderNodeBsdfPrincipled"); L.new(c, b.inputs["Base Color"]); L.new(r, b.inputs["Roughness"]); L.new(me, b.inputs["Metallic"]); b.inputs["Specular IOR Level"].default_value = p["Specular"]
    nt_ = img(f"T_{tex}_N", p["Tiles"], False) if tex else None
    if nt_:
        sp = node("ShaderNodeSeparateColor"); L.new(nt_.outputs[0], sp.inputs[0]); cb = node("ShaderNodeCombineColor"); L.new(sp.outputs[0], cb.inputs[0]); L.new(M("SUBTRACT", 1.0, sp.outputs[1]), cb.inputs[1]); L.new(sp.outputs[2], cb.inputs[2]); nm = node("ShaderNodeNormalMap"); nm.inputs[0].default_value = p["BumpAmount"]; L.new(cb.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs["Normal"])
    sh = b.outputs[0]
    if opt.get("clay"): e = node("ShaderNodeBsdfDiffuse"); e.inputs[0].default_value = (.4, .4, .4, 1); sh = e.outputs[0]
    if opt.get("fog") != "0":        # fog: only where the eye looks
        cam = node("ShaderNodeCameraData"); lp = node("ShaderNodeLightPath"); f = M("MULTIPLY", M("SUBTRACT", 1.0, M("POWER", 2.71828, M("MULTIPLY", cam.outputs[2], -DENS))), lp.outputs[0]); e = node("ShaderNodeEmission"); e.inputs[0].default_value = (*FOG, 1); e.inputs[1].default_value = .95; mx = node("ShaderNodeMixShader"); L.new(f, mx.inputs[0]); L.new(sh, mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); sh = mx.outputs[0]
    L.new(sh, node("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"

# ---- scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt.get("samples", 48)); sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.denoising_use_gpu = False
sc.render.threads_mode = "FIXED"; sc.render.threads = int(opt.get("threads", 10)); sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.render.resolution_x, sc.render.resolution_y = int(opt.get("w", 960)), int(opt.get("h", 540))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt.get("exp", .85)); sc.render.image_settings.file_format = "PNG"
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes["Background"]; tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs[0], sx.inputs[0]); ramp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(sx.outputs[2], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0])
el = ramp.color_ramp.elements; el[0].position, el[0].color = 0.0, (*[c * .95 for c in FOG], 1); el[1].position, el[1].color = 1.0, (.95, 1.05, 1.15, 1); e = el.new(.10); e.color = (*FOG, 1); e = el.new(.35); e.color = (.62, .68, .72, 1)
ns_ = nt.nodes.new("ShaderNodeTexNoise"); ns_.inputs["Scale"].default_value = 2.2; ns_.inputs["Detail"].default_value = 5; mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 3.2); nt.links.new(tc.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], ns_.inputs[0]); ml = nt.nodes.new("ShaderNodeMath"); ml.operation = "MULTIPLY_ADD"; ml.inputs[1].default_value = .6; ml.inputs[2].default_value = .70; nt.links.new(ns_.outputs[0], ml.inputs[0]); nt.links.new(ml.outputs[0], bg.inputs[1])
su = bpy.data.lights.new("sun", "SUN"); su.energy = 1.3; su.angle = rad_ = math.radians(28); su.color = (1, .93, .84); so = bpy.data.objects.new("sun", su); sc.collection.objects.link(so); so.rotation_euler = (math.radians(58), 0, math.radians(58))      # low, ahead to the right, behind cloud

have = {}
def mesh(n):
    if n not in have:
        f = LIB + n + ".blend"
        if not os.path.exists(f): print("no", n); have[n] = None; return None
        with bpy.data.libraries.load(f, link=False) as (a, b): b.objects = list(a.objects)
        o = b.objects[0]; o.modifiers.clear(); have[n] = o.data; m = o.modifiers
    return have[n]
def place(n, M):
    me = mesh(n)
    if not me: return
    o = bpy.data.objects.new(n, me); o.matrix_world = M; sc.collection.objects.link(o); return o
def mats():
    for m in list(bpy.data.materials):
        if not m.get("made"): build(re.sub(r"\.\d+$", "", m.name)) if not re.search(r"\.\d+$", m.name) else None; m["made"] = 1
    for me in have.values():
        if me:
            for i, m in enumerate(me.materials):
                q = re.sub(r"\.\d+$", "", m.name)
                if q != m.name:
                    if q not in bpy.data.materials: bpy.data.materials.new(q); build(q); bpy.data.materials[q]["made"] = 1
                    me.materials[i] = bpy.data.materials[q]
def view(a, b, lens, name):
    c = bpy.data.cameras.new("c"); c.lens = lens; c.clip_end = 2000; c.clip_start = .03; o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); d = Vector(b) - Vector(a); o.matrix_world = Matrix.Translation(a) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4(); sc.camera = o
    sc.render.filepath = OUT + name + opt.get("tag", "") + ".png"; t = time.time(); bpy.ops.render.render(write_still=True); print("shot", sc.render.filepath, round(time.time() - t), "s", flush=True)

rooms = [s for s in shots if s in CAMS]
if rooms or opt.get("cam"):
    for p in json.load(open(ROOT + "/Saved/StreetFbx/room.json")):
        if p.get("mesh"):
            r = p["rot"]; s = p.get("scale", 1); place(p["mesh"], Matrix.Translation(p["at"]) @ Matrix.Rotation(math.radians(r[2]), 4, "Z") @ Matrix.Rotation(math.radians(r[1]), 4, "Y") @ Matrix.Rotation(math.radians(r[0]), 4, "X") @ Matrix.Scale(s, 4))
    if opt.get("man"):
        x, y, z = map(float, opt["man"].split(",")); bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, y, z + .9)); o = bpy.context.object; o.scale = (.22, .22, .9); g = bpy.data.materials.new("Man"); g["made"] = 1; o.data.materials.append(g)
    mats()
    for s in rooms: view(*CAMS[s], s)
    if opt.get("cam"): q = [float(v) for v in opt["cam"].split(",")]; view(q[:3], q[3:6], q[6], opt.get("name", "cam"))
else:
    for s in shots:
        n, *q = s.split(":"); q = [float(v) for v in q] + [None] * 3; yaw, pitch, zoom = q[0] if q[0] is not None else -35, q[1] if q[1] is not None else 18, q[2] or 1
        for o in list(sc.collection.objects):
            if o.type == "MESH" or o.type == "CAMERA": bpy.data.objects.remove(o)
        o = place(n, Matrix()); mats(); V = [Vector(c) for c in o.bound_box]; lo, hi = [Vector([f(v[i] for v in V) for i in range(3)]) for f in (min, max)]; c = (lo + hi) / 2; R = (hi - lo).length / 2
        if opt.get("floor"): bpy.ops.mesh.primitive_plane_add(size=60, location=(c.x, c.y, lo.z)); bpy.context.object.data.materials.append(bpy.data.materials.get("StreetPaving") or bpy.data.materials.new("StreetPaving")); mats()
        d = Vector((math.cos(math.radians(yaw)) * math.cos(math.radians(pitch)), math.sin(math.radians(yaw)) * math.cos(math.radians(pitch)), math.sin(math.radians(pitch)))); view(tuple(c + d * R * 2.9 / zoom), tuple(c), 42, s.replace(":", "_"))
