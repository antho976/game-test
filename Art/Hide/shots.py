"""Renders the room from Saved/HideFbx the way the game's master material would show it: the same arithmetic as Tools/Editor/import_home.py, in OSL.

  blender -b --factory-startup --python-exit-code 1 -P Art/Hide/shots.py -- <camera or look:SM_Name ...> [--samples 48] [--size 960x540] [--man] [--out name]

Cycles on the processor only. Cameras: bed wide table map door. look:SM_HideRadio photographs one mesh alone.
"""
import bpy, json, math, os, re, sys
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); SRC, OUT = os.path.join(ROOT, "Saved/HideFbx"), os.path.join(ROOT, "Saved/HideShots"); os.makedirs(OUT, exist_ok=True)
A = sys.argv[sys.argv.index("--") + 1:]
def opt(n, d):
    if n in A: i = A.index(n); v = A[i + 1]; del A[i:i + 2]; return v
    return d
SAMPLES, SIZE, TAG, EXPO, LENS = int(opt("--samples", 48)), opt("--size", "960x540"), opt("--out", ""), float(opt("--ev", .7)), float(opt("--lens", 0)); MAN = "--man" in A; A = [a for a in A if a != "--man"]
CAMS = {"bed": ((2.6, 2.6, 1.5), (1.1, 1.2, .6)), "wide": ((7.4, .7, 1.7), (2, 5, .9)), "table": ((4.6, 3.6, 1.7), (4.7, 5.5, .9)), "map": ((5.4, 4.4, 1.6), (6.2, 6, 1.5)), "door": ((1.2, 4.8, 1.6), (8, 3, 1.2)),
        "cards": ((2.0, 2.9, 1.5), (3.2, .6, .5)), "packs": ((6.3, 3.0, 1.3), (7.6, 4.3, .45)), "boots": ((2.35, 2.25, .75), (1.55, 1.45, .25)), "pack": ((3.75, 4.1, 1.35), (3.55, 5.1, .35)), "shelf": ((2.6, 3.9, 1.5), (2.2, 5.9, 1.0)), "kitchen": ((6.4, 4.6, 1.5), (7.8, 5.3, .9)), "gen": ((5.0, 2.2, 1.3), (5.8, .5, .4)),
        "window": ((3.9, 2.3, 1.6), (3.4, 0, 2.1)), "props": ((4.45, 4.55, 1.18), (4.6, 5.25, .80)), "radio": ((7.1, 3.75, .85), (7.65, 4.05, .52)), "beds2": ((1.9, 3.2, 1.5), (.4, 4.2, .4))}

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
mats = json.load(open(os.path.join(HERE, "materials.json"))); home = {}
src = open(os.path.join(ROOT, "Tools/Editor/import_home.py")).read(); i = src.index("    S = lambda t=None"); j = src.index("    for slot, k in SLOTS.items()"); loc = {}; exec("if 1:\n" + src[i:j], {}, loc); SLOTS = loc["SLOTS"]
def recipe(slot):
    m = mats.get(slot, {"reuse": True})
    if m.get("reuse"): k = dict(SLOTS[slot]); return k.pop("parent"), k.pop("tex", None), k
    return m.get("parent", "Surface"), m.get("set"), m["params"]
def find(n):
    for d in (HERE, os.path.join(ROOT, "Art/Home")):
        for e in (".jpg", ".png"):
            p = os.path.join(d, "Textures", "T_" + n + e)
            if os.path.exists(p): return p

OSL = '''
shader hide(color D = 1, color M = color(1,.5,0), color W = .5, float WA = .3, color VC = 0, float WZ = 100, color Tint = 1, float Lum = .5, float Contrast = 1, float Recolor = 0, float Vary = .1, float Blotch = .25, float Dirt = .5, float Grime = 0, float Dust = .15, color DirtTint = color(.42,.36,.28), float Wear = .35, float Scratch = 0, color WearTint = .4, float RMin = 0, float RMax = 1, float Smear = .2, float WearRough = .4, float Metal = 0, float WearMetal = 0, color Fuzz = 0,
 output color Base = 0, output float Rough = .5, output float Met = 0, output float Glo = 1) {
 float sat(float x) { return clamp(x, 0, 1); }
 float l = dot(vector(D), vector(.3,.59,.11)) / max(Lum, .01); color c = mix(D * Tint, Tint * mix(1, l, Contrast), Recolor); c *= 1 + (VC[2] - .5) * Vary; c *= 1 + (W[2] - .5) * Blotch;
 float g0 = sat(1 - WZ / 45) * .8; float g = g0 + sat((WZ - 225) / 45) * .35; float d = sat(sat(VC[1] * 1.3) * Dirt + g * Grime * sat(W[2] * 1.6 - .2) + Dust * sat(WA * 1.4 - .2) * .5); c = mix(c, c * DirtTint, d);
 float w = sat(smoothstep(1 - Wear, 1.12 - Wear, VC[0] * (W[2] * .55 + WA * .75 + .12)) + W[1] * Scratch); Base = mix(c, WearTint, w) + Fuzz * .6;
 float dr = sat(sat(VC[1] * 1.3) * Dirt + g0 * Grime * W[2]); float r = mix(RMin, RMax, sat(M[1])) + (W[0] - .42) * Smear + (WA - .3) * Dust * .5; Rough = clamp(mix(r + dr * .22, WearRough, w), .035, 1);
 Met = mix(Metal * (1 - sat(sat(VC[1] * 1.3) * Dirt) * .6), WearMetal, w); Glo = .35 + .65 * dot(vector(D), vector(.333)) / max(Lum, .01); }
'''
txt = bpy.data.texts.new("hide.osl"); txt.write(OSL); IMG = {}
def image(path, data):
    k = (path, data)
    if k not in IMG: im = bpy.data.images.load(path); im = im if not data else im; im.colorspace_settings.name = "Non-Color" if data else "sRGB"; IMG[k] = im
    return IMG[k]
def build(slot):
    m = bpy.data.materials.get(slot) or bpy.data.materials.new(slot); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = lambda t: nt.nodes.new("ShaderNode" + t); ln = nt.links.new; parent, t, p = recipe(slot); out = N("OutputMaterial"); P = lambda k, d: p.get(k, d)
    uv = N("UVMap"); uv.uv_map = "UV"
    def tex(path, scale, data):
        x = N("TexImage"); x.image = image(path, data); mp = N("Mapping"); mp.inputs["Scale"].default_value = (scale, scale, 1); ln(uv.outputs[0], mp.inputs[0]); ln(mp.outputs[0], x.inputs[0]); return x
    bs = N("BsdfPrincipled"); ln(bs.outputs[0], out.inputs[0])
    if parent == "Glow":
        em = N("Emission"); em.inputs[0].default_value = (*P("GlowTint", (1, 1, 1)), 1); em.inputs[1].default_value = P("GlowPower", 1) * P("Glow", 1) * .18; ln(em.outputs[0], out.inputs[0]); return
    if parent == "Glass":
        g, tr, mx, fr = N("BsdfGlossy"), N("BsdfTransparent"), N("MixShader"), N("LayerWeight"); g.inputs["Roughness"].default_value = .08; g.inputs[0].default_value = (.9, .95, 1, 1); fr.inputs[0].default_value = .35; b = P("Body", .06) * .5
        tr.inputs[0].default_value = (*[1 - b + b * min(1, c * 4) for c in P("Tint", (.02, .025, .024))], 1); mt = N("MapRange"); mt.inputs[3].default_value = .05; mt.inputs[4].default_value = P("Rim", .55); ln(fr.outputs[1], mt.inputs[0]); ln(mt.outputs[0], mx.inputs[0]); ln(tr.outputs[0], mx.inputs[1]); ln(g.outputs[0], mx.inputs[2]); ln(mx.outputs[0], out.inputs[0]); return
    if parent not in ("Surface", "Cloth", "Sheer"): bs.inputs[0].default_value = (.2, .2, .2, 1); return
    sn = N("Script"); sn.mode = "INTERNAL"; sn.script = txt; s = sn.inputs; ts = P("Tiles", 1)
    if t:
        f = find(t + "_D"); [ln(tex(find(t + "_" + k), ts, dat).outputs[0], s[i]) for k, i, dat in (("D", "D", False), ("M", "M", True)) if find(t + "_" + k)]
        if find(t + "_N") and P("BumpAmount", 1):
            nx = tex(find(t + "_N"), ts, True); sp, cb, iv, nm = N("SeparateColor"), N("CombineColor"), N("Math"), N("NormalMap"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1; ln(nx.outputs[0], sp.inputs[0]); ln(sp.outputs[0], cb.inputs[0]); ln(sp.outputs[1], iv.inputs[1]); ln(iv.outputs[0], cb.inputs[1]); ln(sp.outputs[2], cb.inputs[2]); ln(cb.outputs[0], nm.inputs["Color"]); nm.inputs["Strength"].default_value = P("BumpAmount", 1); nm.uv_map = "UV"; ln(nm.outputs[0], bs.inputs["Normal"])
        if not find(t + "_M"): f = tex(find("Plaster_M"), ts, True); ln(f.outputs[0], s["M"])
    w = tex(find("Wear_M"), P("WearTiles", .85), True); w.image.alpha_mode = "CHANNEL_PACKED"; ln(w.outputs[0], s["W"]); ln(w.outputs[1], s["WA"]); vc = N("VertexColor"); vc.layer_name = "Col"; ln(vc.outputs[0], s["VC"])
    ge, sx, mu = N("NewGeometry"), N("SeparateXYZ"), N("Math"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 100; ln(ge.outputs[0], sx.inputs[0]); ln(sx.outputs[2], mu.inputs[0]); ln(mu.outputs[0], s["WZ"])
    for k, v in p.items():
        if k in s and k not in ("D", "M", "W", "VC"): s[k].default_value = (*v, 1) if isinstance(v, (tuple, list)) else v
    ln(sn.outputs["Base"], bs.inputs["Base Color"]); ln(sn.outputs["Rough"], bs.inputs["Roughness"])
    if parent == "Surface": ln(sn.outputs["Met"], bs.inputs["Metallic"])
    else: bs.inputs["Specular IOR Level"].default_value = .25; bs.inputs["Sheen Weight"].default_value = .25; bs.inputs["Sheen Roughness"].default_value = .5
    if parent == "Sheer": mu = N("Math"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = P("GlowPower", 0) * P("Glow", 0) * .25; ln(sn.outputs["Glo"], mu.inputs[0]); ln(mu.outputs[0], bs.inputs["Emission Strength"]); bs.inputs["Emission Color"].default_value = (*P("GlowTint", (0, 0, 0)), 1)

MESH = {}
def load(name):
    if name in MESH: return MESH[name]
    before = set(bpy.data.objects); bpy.ops.wm.fbx_import(filepath=os.path.join(SRC, name + ".fbx")); new = [o for o in bpy.data.objects if o not in before]; me = None
    for o in new:
        if o.type == "MESH" and not o.name.startswith("UCX"): me = o.data; me.transform(o.matrix_world); me.name = name
    [bpy.data.objects.remove(o) for o in new]
    if me.color_attributes: me.color_attributes[0].name = "Col"
    if me.uv_layers: me.uv_layers[0].name = "UV"
    for i, m in enumerate(me.materials): n = re.sub(r"\.\d+$", "", m.name); me.materials[i] = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    MESH[name] = me; return me
E3 = lambda r: Matrix.Rotation(math.radians(r[2]), 4, "Z") @ Matrix.Rotation(math.radians(r[1]), 4, "Y") @ Matrix.Rotation(math.radians(r[0]), 4, "X")
def kelvin(k): t = k / 100; r = 255 if t <= 66 else 329.7 * (t - 60) ** -.1332; g = 99.47 * math.log(t) - 161.1 if t <= 66 else 288.1 * (t - 60) ** -.0755; b = 255 if t >= 66 else 0 if t <= 19 else 138.5 * math.log(t - 10) - 305; return [(min(255, max(0, v)) / 255) ** 2.2 for v in (r, g, b)]
LM = 1 / 55                                                  # lumens to Blender's watts, chosen so that the room is exposed at 0 EV
def light(at, l):
    ty = {"Point": "POINT", "Spot": "SPOT", "Rect": "AREA"}[l["type"]]; d = bpy.data.lights.new("l", ty); d.color = l.get("rgb") or kelvin(l["kelvin"]); d.energy = l["power"] * LM * (1 if ty != "SPOT" else 4 * math.pi / (2 * math.pi * (1 - math.cos(math.radians(l["cone"][1])))) * 1.0); o = bpy.data.objects.new("l", d); sc.collection.objects.link(o)
    if ty == "SPOT": d.spot_size = math.radians(2 * l["cone"][1]); d.spot_blend = 1 - l["cone"][0] / l["cone"][1]; d.shadow_soft_size = l.get("source", .03)
    if ty == "POINT": d.shadow_soft_size = l.get("source", .03)
    if ty == "AREA": d.shape = "RECTANGLE"; d.size, d.size_y = l["size"]; d.spread = math.radians(150)
    y, p = math.radians(l.get("yaw", 0)), math.radians(l.get("pitch", 0)); dr = Vector((math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), math.sin(p))); o.matrix_world = Matrix.Translation(at) @ dr.to_track_quat("-Z", "Z").to_matrix().to_4x4()

looks = [a[5:] for a in A if a.startswith("look:")]; cams = [a for a in A if not a.startswith("look:")] or ([] if looks else list(CAMS)[:5])
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.shading_system = True; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.denoising_use_gpu = False; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 4; sc.cycles.transparent_max_bounces = 16; sc.cycles.sample_clamp_indirect = 4; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = map(int, SIZE.split("x")); sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = EXPO; sc.render.use_persistent_data = True
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; bg = sc.world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.5, .6, .7, 1); bg.inputs[1].default_value = .0
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = 36; cam.data.clip_start = .02
def aim(a, b): cam.matrix_world = Matrix.Translation(a) @ (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
def shoot(n): [build(m.name) for m in bpy.data.materials if not m.get("built") and not m.update({"built": 1})] if False else None; sc.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True); print("shot", n, flush=True)

if looks:
    fl = bpy.data.meshes.new("f"); fl.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); fo = bpy.data.objects.new("f", fl); sc.collection.objects.link(fo); fm = bpy.data.materials.new("floor"); fm.use_nodes = True; fm.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.10, .10, .10, 1); fl.materials.append(fm); bg.inputs[1].default_value = .12
    for name in looks:
        name, _, ang = name.partition("@"); me = load(name); [build(m.name) for m in me.materials]; o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); co = [v.co for v in me.vertices]; lo, hi = [Vector([f(c[i] for c in co) for i in range(3)]) for f in (min, max)]; c, r = (lo + hi) / 2, (hi - lo).length / 2; fo.location.z = lo.z
        ls = [x for x in bpy.data.objects if x.type == "LIGHT"]; [bpy.data.objects.remove(x) for x in ls]; light(c + Vector((-1.6, -1.4, 2.2)) * r, dict(type="Rect", power=900 * r * r * 3, rgb=(1, .9, .78), size=(r, r), yaw=41, pitch=-46)); light(c + Vector((2.2, 1.2, 1.2)) * r, dict(type="Rect", power=420 * r * r * 3, rgb=(.6, .8, 1), size=(r, r * 2), yaw=209, pitch=-25))
        y = math.radians(float(ang or -60)); cam.data.lens = 50; aim(c + Vector((math.cos(y), math.sin(y), .55)) * r * 2.9, c); shoot("look_" + name[3:] + TAG); bpy.data.objects.remove(o)
else:
    room = json.load(open(os.path.join(SRC, "room.json")))
    for p in room:
        if p["kind"] == "Light": light(p["at"], p["light"]); continue
        if not p["mesh"] or not os.path.exists(os.path.join(SRC, p["mesh"] + ".fbx")): continue
        o = bpy.data.objects.new(p["mesh"], load(p["mesh"])); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(p["at"]) @ E3(p["rot"])
    for me in MESH.values(): [build(m.name) for m in me.materials if not m.get("ok") and (m.__setitem__("ok", 1) or True)]
    if MAN:
        bpy.ops.mesh.primitive_cylinder_add(radius=.17, depth=1.56, location=(6.35, 3.95, .78)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.12, location=(6.35, 3.95, 1.68))
    for n in cams: a, b = CAMS[n]; aim(a, b); cam.data.lens = LENS or (22 if n in list(CAMS)[:5] else 30); shoot(n + TAG)
