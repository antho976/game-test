"""Photographs the War set in Cycles, as it lies in Saved/WarFbx, with materials that follow the engine's recipe (COLOUR, ROUGH, METAL in Tools/Editor/import_home.py).

  blender -b --factory-startup --python-exit-code 1 -P Art/War/preview.py -- <shot or asset:SM_Name> ... [samples=48] [size=960x540] [out=folder] [man] [flat]
"""
import bpy, json, math, os, re, sys
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../.."); FBX = os.path.join(ROOT, "Saved/WarFbx"); args = sys.argv[sys.argv.index("--") + 1:]
opt = dict(a.split("=", 1) for a in args if "=" in a); shots = [a for a in args if "=" not in a and a not in ("man", "flat")]; MAN, FLAT = "man" in args, "flat" in args
OUT = opt.get("out", os.path.join(ROOT, "Saved/WarShots")); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; D = bpy.data

# ---------------------------------------------------------------- materials
src = open(os.path.join(ROOT, "Tools/Editor/import_home.py")).read(); env = {}
exec("S = lambda t=None, size=1.0, **k: dict(parent='Surface', tex=t, Tiles=1 / size, **k)\nF = lambda t, size, **k: dict(parent='Cloth', tex=t, Tiles=1 / size, Wear=0, **k)\nY = lambda *a, **k: dict(parent='City')\nsteel, bone = (.50, .50, .49), (.46, .43, .36)\n" + re.search(r"    SLOTS = \{.*?\n    \}\n", src, re.S).group(0).replace("    SLOTS", "SLOTS", 1), env); SLOTS = env["SLOTS"]
for k, v in json.load(open(os.path.join(HERE, "materials.json"))).items():
    if v.get("reuse"): continue
    SLOTS[k] = dict(parent=v.get("parent", "Surface"), tex=v.get("set"), **{p: tuple(x) if isinstance(x, list) else x for p, x in v["params"].items()})
DEF = dict(Tint=(1, 1, 1), Lum=.5, Contrast=1, Recolor=0, Vary=.1, Blotch=.25, Dirt=.5, Grime=0, Dust=.15, DirtTint=(.42, .36, .28), Wear=.35, Scratch=0, WearTint=(.4, .4, .4), RMin=0, RMax=1, Smear=.2, WearRough=.4, BumpAmount=1, Metal=0, WearMetal=0, Specular=.5, Tiles=1, WearTiles=.85)


def image(name, colour):
    for d in (os.path.join(HERE, "Textures"), os.path.join(HERE, "../Home/Textures")):
        for e in ("jpg", "png"):
            p = os.path.join(d, f"T_{name}.{e}")
            if os.path.exists(p): i = D.images.load(p, check_existing=True); i.colorspace_settings.name = "sRGB" if colour else "Non-Color"; return i


def material(name):
    m = D.materials.new("MI_" + name); s = SLOTS.get(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = N["Principled BSDF"]
    if s is None: print("!! no such slot", name); b.inputs["Base Color"].default_value = (1, 0, 1, 1); return m
    k = {**DEF, **s}; par = s["parent"]
    if FLAT and par in ("Surface", "Cloth"): b.inputs["Base Color"].default_value = (.35, .35, .35, 1); b.inputs["Roughness"].default_value = .8; return m
    if par == "Glow": b.inputs["Base Color"].default_value = (*k["Tint"][:3], 1); b.inputs["Emission Color"].default_value = (*k["GlowTint"], 1); b.inputs["Emission Strength"].default_value = k.get("GlowPower", 1) * .35; return m
    if par == "Glass":
        mix, tr, gl, fr = N.new("ShaderNodeMixShader"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfGlossy"), N.new("ShaderNodeFresnel"); gl.inputs["Roughness"].default_value = .06; tr.inputs["Color"].default_value = (.86, .88, .86, 1); fr.inputs[0].default_value = 1.5
        L.new(fr.outputs[0], mix.inputs[0]); L.new(tr.outputs[0], mix.inputs[1]); L.new(gl.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], N["Material Output"].inputs[0]); return m
    def math_(op, a, c=None, d=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, c, d)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    mul, add, sub = (lambda a, c: math_("MULTIPLY", a, c)), (lambda a, c: math_("ADD", a, c)), (lambda a, c: math_("SUBTRACT", a, c)); sat = lambda a: math_("MINIMUM", math_("MAXIMUM", a, 0.0), 1.0)
    def mixc(f, a, c):
        n = N.new("ShaderNodeMix"); n.data_type = "RGBA"
        for i, v in ((0, f), (6, a), (7, c)):
            if isinstance(v, (tuple, int, float)): n.inputs[i].default_value = (*v, 1) if isinstance(v, tuple) else v
            else: L.new(v, n.inputs[i])
        return n.outputs[2]
    def scale(c, f): n = N.new("ShaderNodeVectorMath"); n.operation = "SCALE"; (L.new(c, n.inputs[0]) if not isinstance(c, tuple) else setattr(n.inputs[0], "default_value", c)); (L.new(f, n.inputs[3]) if not isinstance(f, (int, float)) else setattr(n.inputs[3], "default_value", f)); return n.outputs[0]
    def times(a, c): n = N.new("ShaderNodeVectorMath"); n.operation = "MULTIPLY"; L.new(a, n.inputs[0]); n.inputs[1].default_value = c; return n.outputs[0]
    uv = N.new("ShaderNodeUVMap").outputs[0]
    def tex(i, tiles): n = N.new("ShaderNodeTexImage"); n.image = i; L.new(scale(uv, tiles), n.inputs[0]); return n
    vc = N.new("ShaderNodeSeparateColor"); a = N.new("ShaderNodeVertexColor"); a.layer_name = "Col"; L.new(a.outputs[0], vc.inputs[0]); r, g, bl = vc.outputs; W = tex(image("Wear_M", False), k["WearTiles"]); ws = N.new("ShaderNodeSeparateColor"); L.new(W.outputs[0], ws.inputs[0]); wr, wg, wb = ws.outputs; wa = W.outputs[1]
    z = N.new("ShaderNodeSeparateXYZ"); L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], z.inputs[0]); gz = mul(sat(sub(1, mul(z.outputs[2], 1 / .45))), .8)
    T = s.get("tex")
    if T: dt = tex(image(T + "_D", True), k["Tiles"]); Dc = dt.outputs[0]; bw = N.new("ShaderNodeVectorMath"); bw.operation = "DOT_PRODUCT"; L.new(Dc, bw.inputs[0]); bw.inputs[1].default_value = (.3, .59, .11); lum = mul(bw.outputs["Value"], 1 / max(k["Lum"], .01)); c = mixc(k["Recolor"], times(Dc, k["Tint"]), scale(k["Tint"], add(1 - k["Contrast"], mul(lum, k["Contrast"]))))
    else: c = mixc(0.0, k["Tint"], k["Tint"])
    c = scale(c, mul(add(1, mul(sub(bl, .5), k["Vary"])), add(1, mul(sub(wb, .5), k["Blotch"]))))
    dirt = sat(add(add(mul(sat(mul(g, 1.3)), k["Dirt"]), mul(mul(gz, k["Grime"]), sat(sub(mul(wb, 1.6), .2)))), mul(sat(sub(mul(wa, 1.4), .2)), k["Dust"] * .5))); c = mixc(dirt, c, times(c, k["DirtTint"]))
    x = mul(r, add(add(mul(wb, .55), mul(wa, .75)), .12)); x = sat(mul(sub(x, 1 - k["Wear"]), 1 / .12)); x = mul(mul(x, x), sub(3, mul(x, 2))); wear = sat(add(x, mul(wg, k["Scratch"]))) if k["Wear"] or k["Scratch"] else None
    if wear: c = mixc(wear, c, k["WearTint"])
    L.new(c, b.inputs["Base Color"]); R = .8
    if T and image(T + "_M", False): ms = N.new("ShaderNodeSeparateColor"); L.new(tex(image(T + "_M", False), k["Tiles"]).outputs[0], ms.inputs[0]); R = add(k["RMin"], mul(ms.outputs[1], k["RMax"] - k["RMin"]))
    else: R = add(k["RMax"], 0)
    R = add(R, add(mul(sub(wr, .42), k["Smear"]), mul(sub(wa, .3), k["Dust"] * .5))); d2 = sat(mul(sat(mul(g, 1.3)), k["Dirt"])); R = add(R, mul(d2, .22))
    f = N.new("ShaderNodeMix"); f.data_type = "FLOAT"
    if wear: L.new(wear, f.inputs[0]); L.new(R, f.inputs[2]); f.inputs[3].default_value = k["WearRough"]; R = f.outputs[0]
    L.new(math_("MINIMUM", math_("MAXIMUM", R, .035), 1.0), b.inputs["Roughness"]); met = mul(sub(1, mul(d2, .6)), k["Metal"])
    if wear: q = N.new("ShaderNodeMix"); q.data_type = "FLOAT"; L.new(wear, q.inputs[0]); L.new(met, q.inputs[2]); q.inputs[3].default_value = k["WearMetal"]; met = q.outputs[0]
    L.new(met, b.inputs["Metallic"]); b.inputs["Specular IOR Level"].default_value = k["Specular"]
    if T and k["BumpAmount"]:
        n = tex(image(T + "_N", False), k["Tiles"]); sp, cb, nm = N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeCombineColor"), N.new("ShaderNodeNormalMap"); L.new(n.outputs[0], sp.inputs[0]); L.new(sp.outputs[0], cb.inputs[0]); L.new(sub(1, sp.outputs[1]), cb.inputs[1]); L.new(sp.outputs[2], cb.inputs[2]); L.new(cb.outputs[0], nm.inputs[1]); nm.inputs[0].default_value = k["BumpAmount"]; L.new(nm.outputs[0], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- meshes
MESH, MATS = {}, {}
def mesh(name):
    if name in MESH: return MESH[name]
    p = os.path.join(FBX, name + ".fbx")
    if not os.path.exists(p): print("!! missing", name); MESH[name] = None; return None
    before = set(D.objects); bpy.ops.import_scene.fbx(filepath=p, colors_type="LINEAR", use_custom_normals=True); new = [o for o in D.objects if o not in before]; o = next(x for x in new if not x.name.startswith("UCX")); me = o.data; me.transform(o.matrix_world)
    for i, m in enumerate(me.materials):
        n = re.sub(r"\.\d+$", "", m.name)
        if n not in MATS: MATS[n] = material(n)
        me.materials[i] = MATS[n]
    for x in new: D.objects.remove(x)
    MESH[name] = me; return me
def place(name, M):
    me = mesh(name)
    if me: o = D.objects.new(name, me); sc.collection.objects.link(o); o.matrix_world = M; return o
def look(at, to, lens=24):
    c = D.objects.new("cam", D.cameras.new("cam")); sc.collection.objects.link(c); c.location = at; c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); c.data.lens = lens; c.data.clip_start = .005; c.data.clip_end = 500; sc.camera = c; return c
def light(kind, at, power, rgb, to=None, size=.1, **k):
    l = D.lights.new("l", kind); l.energy, l.color = power, rgb; o = D.objects.new("l", l); sc.collection.objects.link(o); o.location = at
    if to: o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    if kind == "AREA": l.size = size
    elif kind != "SUN": l.shadow_soft_size = size
    for a, v in k.items(): setattr(l, a, v)
    return o
def kelvin(t):
    t /= 100; r = 1 if t <= 66 else 1.29 * (t - 60) ** -.133; g = (.39 * math.log(t) - .632) if t <= 66 else 1.13 * (t - 60) ** -.0755; b = 1 if t >= 66 else 0 if t <= 19 else .543 * math.log(t - 10) - 1.196; return [max(0, min(1, c)) ** 2.2 for c in (r, g, b)]


sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt.get("samples", 48)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.volume_bounces = 0; sc.cycles.use_adaptive_sampling = True; sc.cycles.sample_clamp_indirect = 4
sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in opt.get("size", "960x540").split("x")); sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt.get("exposure", 1.6)); sc.render.use_persistent_data = True
w = sc.world = D.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]
def shoot(name): sc.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True); print("shot", sc.render.filepath)
def fog(lo, hi, density, colour=(.75, .78, .82)):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = "fog"; o.location = [(a + b) / 2 for a, b in zip(lo, hi)]; o.scale = [b - a for a, b in zip(lo, hi)]; m = D.materials.new("fog"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); v, out = t.nodes.new("ShaderNodeVolumePrincipled"), t.nodes.new("ShaderNodeOutputMaterial")
    v.inputs["Density"].default_value = density; v.inputs["Color"].default_value = (*colour, 1); v.inputs["Anisotropy"].default_value = .35; t.links.new(v.outputs[0], out.inputs[1]); o.data.materials.append(m); return o


SHOTS = {"trench": ((2, 0, 1.6), (12, .25, 1.45), 22), "gate": ((28, .2, 1.5), (41, 0, 1.7), 24), "out": ((46, .6, 1.7), (34, 0, 1.2), 22), "dugout": ((-1.1, 31.2, 1.3), (.8, 29.8, .8), 20), "land": ((41.0, -14, 3), (20, 0, 0), 24),
         "bend": ((14.5, 1.7, 1.6), (24, 1.2, 1.4), 22), "ladder": ((17.3, 1.5, 1.6), (14.6, .8, 1.5), 22), "gatewide": ((34.6, -2.5, 1.7), (41, .8, 3.0), 20), "lever": ((43.4, -.4, 1.6), (41.3, -2.5, 1.2), 28), "tunnel": ((41.3, -.6, 1.6), (50, .3, 1.5), 22), "bed": ((.9, 31.3, 1.5), (-.4, 28.6, .9), 20),
         "shut": ((45.6, 1.0, 1.6), (41.0, -.7, 1.45), 22), "car": ((28.5, -9.0, 3.2), (22, -14, 1.6), 26), "curtain": ((.5, 28.7, 1.5), (-.5, 31.8, 1.0), 20), "back": ((8, 0, 1.6), (-3, 0, 1.2), 24), "top": ((17, -26, 26), (19, 0, 0), 24), "step": ((3.2, -.3, 1.6), (6.5, 1.2, .9), 22), "south": ((24.5, .5, 1.6), (20.2, .3, 1.4), 22)}
assets_, views = [s[6:] for s in shots if s.startswith("asset:")], [s for s in shots if not s.startswith("asset:")]

if assets_:                                                                          # one piece on a grey floor, three-quarter view
    import bmesh
    bg.inputs[0].default_value = (.35, .42, .5, 1); bg.inputs[1].default_value = .35; me = D.meshes.new("f"); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); fl = D.objects.new("f", me); sc.collection.objects.link(fl); fm = D.materials.new("f"); fm.use_nodes = True; fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.10, .10, .10, 1); me.materials.append(fm); made = []
    for a in assets_:
        n, *deg = a.split("@"); az, el = (float(v) for v in (deg[0].split(",") if deg else ("-55", "22"))); zoom = float(deg[1]) if len(deg) > 1 else 1
        for o in made: D.objects.remove(o)
        o = place(n, Matrix()); made = [o]; V = [Vector(c) for c in o.bound_box]; lo, hi = Vector([min(v[i] for v in V) for i in range(3)]), Vector([max(v[i] for v in V) for i in range(3)]); c, r = (lo + hi) / 2, (hi - lo).length / 2; fl.location.z = lo.z - r * .002; d = Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
        look(c + d * r * 4.3 / zoom, c, 50); side_ = Vector((-d.y, d.x, 0)); made += [light("AREA", c + d * r * 1.5 + side_ * r * 2.4 + Vector((0, 0, r * 2)), 420 * r * r, (1, .86, .70), c, r * 1.2), light("AREA", c - d * r * 2 - side_ * r * 2 + Vector((0, 0, r * 1.6)), 260 * r * r, (.6, .78, 1), c, r * 1.5)]
        shoot("asset_" + n)
if any(v.startswith("locket") for v in views):                                          # the necklace on a dark wet cloth: open, shut, and on its chain
    import bmesh
    bg.inputs[0].default_value = (.10, .13, .17, 1); bg.inputs[1].default_value = .25; b = bmesh.new(); l = b.loops.layers.uv.new("UV"); bmesh.ops.create_grid(b, x_segments=160, y_segments=160, size=.12); l = b.loops.layers.uv["UV"]
    from mathutils import noise as mn
    for v in b.verts: v.co.z = .0016 * mn.noise(v.co * 38) + .0035 * mn.noise(v.co * 14) - .004
    for f in b.faces:
        f.smooth = True
        for q in f.loops: q[l].uv = q.vert.co.xy
    me = D.meshes.new("cloth"); b.to_mesh(me); b.free(); me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); me.materials.append(material("WarCanvas")); sc.collection.objects.link(D.objects.new("cloth", me))
    for s in [v for v in views if v.startswith("locket")]:
        made = []; tip = Matrix.Translation((0, .012, .0042)) @ Matrix.Rotation(math.radians(-90 + 4), 4, "X")                    # laid on its back
        made.append(place("SM_Locket", tip)); made.append(place("SM_LocketLid", tip @ Matrix.Rotation(math.radians(0 if s == "locketshut" else -140), 4, "X"))); made.append(place("SM_LocketChainHand", Matrix.Translation((0, .012 + .006, -.0015)) @ Matrix.Rotation(math.radians(180), 4, "Z") @ Matrix.Translation((0, -.0017, -.0005))))
        to, at, f = {"locket": ((0, .004, .003), (.010, -.052, .060), 60), "locketshut": ((0, -.0005, .004), (-.010, -.032, .058), 66), "locketchain": ((0, .03, 0), (.02, -.09, .16), 50)}[s]; c = look(at, to, f); c.data.clip_start = .001; c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(at) - Vector(to)).length; c.data.dof.aperture_fstop = 22
        made += [light("AREA", (-.10, .06, .09), .085, (1, .62, .30), to, .035), light("AREA", (.16, .10, .10), .05, (.5, .72, 1), to, .08), light("AREA", (.02, -.16, .16), .02, (1, .85, .7), to, .10)]; shoot(s)
        for o in made: D.objects.remove(o)
    views = [v for v in views if not v.startswith("locket")]
if views:
    for p in json.load(open(os.path.join(FBX, "room.json"))):
        if opt.get("shut") == "1": p["at"], p["rot"] = p.get("shut", p["at"]), [a + b for a, b in zip(p["rot"], p.get("pull", (0, 0, 0)))]
        rz, ry, rx = p["rot"][2], p["rot"][1], p["rot"][0]; M = Matrix.Translation(p["at"]) @ Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Diagonal((*(p.get("scale") if isinstance(p.get("scale"), (list, tuple)) else [p.get("scale", 1)] * 3), 1))
        if p["mesh"]: place(p["mesh"], M)
        if "light" in p:
            l = p["light"]; rgb = l.get("rgb") or kelvin(l["kelvin"]); a, e = math.radians(l.get("yaw", 0)), math.radians(l.get("pitch", 0)); to = Vector(p["at"]) + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
            o = light({"Point": "POINT", "Spot": "SPOT", "Rect": "AREA"}[l["type"]], p["at"], l["power"] / 12, rgb, to, l.get("source", .05))
            if l["type"] == "Spot": o.data.spot_size = math.radians(l["cone"][1] * 2); o.data.spot_blend = .5
    # The night: a cold sky, fires beyond the ridge, and a flare hanging to the north (flare=0 puts it out).
    bg.inputs[0].default_value = (.10, .16, .24, 1); bg.inputs[1].default_value = float(opt.get("sky", .10)); fl = float(opt.get("flare", 1))
    if fl: light("SPOT", (9, 16, 30), 16000 * fl, (.80, .90, 1.0), (19, -2, 0), .6, spot_size=math.radians(120), spot_blend=.6)
    for at, e, r in (((20, 62, 11), 15000, 6), ((66, 40, 12), 10000, 6), ((8, -72, 9), 12000, 6), ((-42, 6, 10), 10000, 5)): light("POINT", at, e, (1, .34, .09), None, r)
    if opt.get("fog", "1") != "0": fog((-40, -50, -1), (80, 55, 16), float(opt.get("fog", .016)) if opt.get("fog") not in (None, "1") else .016)
    if MAN:
        for at in ((5, 0, 0), (36, 1.2, 0), (44, -1, 0), (.55, 30.9, 0)): bpy.ops.mesh.primitive_cylinder_add(radius=.22, depth=1.8, location=(at[0], at[1], .9))
    if "pick" in opt:                                                                       # pick=x,y (0..1 from the top left): says what is seen there
        a, b_, f = SHOTS[views[0]]; c = look(a, b_, f); bpy.context.view_layer.update(); fr = c.data.view_frame(scene=sc); dg = bpy.context.evaluated_depsgraph_get()
        for q in opt["pick"].split(";"):
            u, v = (float(x) for x in q.split(",")); tl, tr, bl = fr[3], fr[0], fr[2]; o = c.matrix_world.translation.copy(); d = (c.matrix_world.to_3x3() @ (tl + (tr - tl) * u + (bl - tl) * v)).normalized()
            for _ in range(6):
                hit, p_, n_, i_, ob, _m = sc.ray_cast(dg, o, d)
                if not hit or ob.name != "fog": break
                o = p_ + d * .001
            print("shot pick", q, ob and ob.name, [round(x, 2) for x in p_], hit and [round(x, 2) for x in n_], hit and ob.data.materials[ob.data.polygons[i_].material_index].name)
        views = []
    for s in views: a, b_, f = SHOTS[s]; look(a, b_, f); shoot(s + ("_man" if MAN else ""))
