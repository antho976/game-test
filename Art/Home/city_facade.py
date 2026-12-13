"""Photographs the city's own facade pieces, straight on, for the towers that are too far away to need them: Textures/T_City_E.png.

  blender -b --factory-startup -P Art/Home/city_facade.py          (after city_rooms.py and make_city_print.py)

Two walls of 8 bays by 8 storeys (40.8 x 23.6 m), one above the other, light and shade included. Colour is light / 4, alpha is glass (never quite 0: some programs throw away the colour of a pixel that is clear)."""
import bpy, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
bpy.ops.wm.read_factory_settings(use_empty=True)
import numpy as np
import city
from mathutils import Matrix
city.EXPORT = False; TEX = HERE + "/Textures/"; TMP = os.path.join(HERE, "../../Saved/CityRooms/"); BW, SH = city.BW, city.SH
TINT = dict(CityWall=("Concrete", 5, (.20, .205, .20), .30), CityMetal=("Plaster", 2.5, (.105, .11, .112), .42), CityEnamel=("Plaster", 2.5, (.34, .345, .32), .42), CityPaint=("Plaster", 2.5, (.085, .175, .165), .42), CityPaintRust=("Plaster", 2.5, (.28, .105, .055), .42), CityPaintOchre=("Plaster", 2.5, (.30, .205, .075), .42))
s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.render.threads_mode = "FIXED"; s.render.threads = 12; s.cycles.samples = 32; s.cycles.use_denoising = False; s.cycles.max_bounces = 0; s.cycles.transparent_max_bounces = 16; s.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0
IMG = {}
def image(n, e=""):
    if n not in IMG: IMG[n] = bpy.data.images.load(next(TEX + n + x for x in (".jpg", ".png") if os.path.exists(TEX + n + x)))
    return IMG[n]
def mat(slot, mask):
    name = f"{slot}{'#' if mask else ''}~"
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear(); out, e = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeEmission"); sh = e.outputs[0]; m.cycles.emission_sampling = "NONE"
    cut = slot in ("CityCloth", "CityLeaf"); v = N.new("ShaderNodeVertexColor"); v.layer_name = "Col"; uv = N.new("ShaderNodeUVMap")
    if mask: e.inputs[0].default_value = (1, 1, 1, 1) if slot == "CityRoom" else (0, 0, 0, 1)
    if cut or not mask and slot != "CityLamp":
        i = N.new("ShaderNodeTexImage"); sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[3].default_value = 1 / TINT[slot][1] if slot in TINT else 1; L.new(uv.outputs[0], sc.inputs[0]); L.new(sc.outputs[0], i.inputs[0]); i.image = image("T_CityRooms_E" if slot == "CityRoom" else "T_CityPrint_D" if cut else f"T_{TINT[slot][0]}_D")
        if not mask:
            x = N.new("ShaderNodeVectorMath"); x.operation = "MULTIPLY"; L.new(v.outputs[0], x.inputs[1]); q = i.outputs[0]
            if slot in TINT: b = N.new("ShaderNodeRGBToBW"); L.new(q, b.inputs[0]); q = b.outputs[0]
            L.new(q, x.inputs[0]); L.new(x.outputs[0], e.inputs[0])
        if cut: t = N.new("ShaderNodeBsdfTransparent"); g = N.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .4; y = N.new("ShaderNodeMixShader"); L.new(i.outputs[1], g.inputs[0]); L.new(g.outputs[0], y.inputs[0]); L.new(t.outputs[0], y.inputs[1]); L.new(sh, y.inputs[2]); sh = y.outputs[0]
    elif not mask: L.new(v.outputs[0], e.inputs[0])
    L.new(sh, out.inputs[0]); return m
def light(me, r):
    """Turns what the mesh carries into plain colour: the same sums as the city materials, at half height."""
    slots = [m.name.split(".")[0] for m in me.materials]; C = np.empty(len(me.loops) * 4); me.color_attributes["Col"].data.foreach_get("color", C); C = C.reshape(-1, 4); U = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", U); U = U.reshape(-1, 2); swap = {"CityPaint": r.choice(("CityPaint", "CityPaint", "CityPaintRust", "CityPaintOchre"))}; slots = [swap.get(q, q) for q in slots]
    for p in me.polygons:
        q = slots[p.material_index]; l = slice(p.loop_start, p.loop_start + p.loop_total); nz = p.normal.z
        if q == "CityRoom":
            b, cool, k = C[l][0][:3]; c = int(8 * ((k * 7.31) % 1)); row = 3 if cool > .5 else int(3 * ((k * 3.17) % 1)); u = (U[l] - .5) * .5 + .5; U[l] = np.stack([(c + u[:, 0]) / 8, 1 - (row + 1 - u[:, 1]) / 4], 1); C[l, :3] = b * 7.0
        elif q == "CityLamp": C[l, :3] *= 26
        else:
            W2, G2, A2 = C[l, 0:1] ** 2, C[l, 1:2] ** 2, C[l, 2:3] ** 2; T = TINT.get(q); t = np.array(T[2]) / T[3] if T else np.array((.85,) * 3 if q == "CityCloth" else (.1, .2, .1))
            C[l, :3] = t * (np.array((1.08, 1.42, 1.51)) * (.60 + .45 * nz) * A2 + 3.6 * (np.array((1, .54, .22)) * W2 + np.array((.55, .86, .95)) * G2))
    me.color_attributes["Col"].data.foreach_set("color", C.ravel()); me.uv_layers[0].data.foreach_set("uv", U.ravel()); me["slots"] = slots

made = []
for part, plan in enumerate(("0D1B30L7", "65031426")):                                 # what stands in each bay
    r = random.Random(40 + part)
    for i, c in enumerate(plan):
        for half in range(2):
            k = {"D": 4, "B": 2, "L": 5}.get(c) if not c.isdigit() else int(c); b = city.bay(f"wall{part}{i}{half}", city.KINDS[k], 1); light(b.data, r); b.matrix_world = Matrix.Translation(((3.5 - i) * BW, 0, half * 4 * SH + part * 100)); made.append(b)
c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = 8 * BW; o = bpy.data.objects.new("c", c); bpy.context.collection.objects.link(o); s.camera = o; s.render.resolution_x, s.render.resolution_y = 2048, 1024; s.render.pixel_aspect_x, s.render.pixel_aspect_y = 1, (8 * SH / 1024) / (8 * BW / 2048)
s.render.image_settings.media_type = "IMAGE" if hasattr(s.render.image_settings, "media_type") else None; s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "16"; os.makedirs(TMP, exist_ok=True); got = {}
for mask in (0, 1):
    for b in made:
        for i, q in enumerate(b.data["slots"]): b.data.materials[i] = mat(q, mask)
    for part in (0, 1):
        o.matrix_world = Matrix.Translation((0, 30, 4 * SH + part * 100)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"); f = s.render.filepath = os.path.abspath(f"{TMP}facade{part}{mask}.exr"); bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(f); im.colorspace_settings.name = "Linear Rec.709"; px = np.empty(2048 * 1024 * 4, np.float32); im.pixels.foreach_get(px); got[part, mask] = px.reshape(1024, 2048, 4)
E_ = np.concatenate([got[0, 0], got[1, 0]])[..., :3] / 4; M = np.concatenate([got[0, 1], got[1, 1]])[..., 0]; E_ = np.clip(E_, 0, 1); E_ = np.where(E_ < .0031308, E_ * 12.92, 1.055 * E_ ** (1 / 2.4) - .055)
img = bpy.data.images.new("atlas", 2048, 2048, alpha=True); img.alpha_mode = "CHANNEL_PACKED"; img.pixels.foreach_set(np.dstack([E_, np.clip(M, .03, 1)]).astype(np.float32).ravel()); img.filepath_raw = TEX + "T_City_E.png"; img.file_format = "PNG"; img.save(); print("facade done", E_.mean())
