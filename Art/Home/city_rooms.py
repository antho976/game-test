"""Other people's evenings: 32 small furnished rooms, each rendered once from straight outside its window.
usage: blender -b --factory-startup -P Art/Home/city_rooms.py [-- <room numbers>]      writes Art/Home/Textures/T_CityRooms_E.png

Every room is 4.6 wide, 2.7 high and 4.6 deep and is seen from 4.6 m in front, so its back wall fills the middle half of the picture.
The window material (CityRoom) uses that to look into the picture at an angle as if it were a real room.
8 x 4 on the sheet: the first three rows are lamp-lit, the last is lit by tubes and screens."""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, "../../Saved/CityRooms"); os.makedirs(CACHE, exist_ok=True)
W, H, D, CW, CH = 4.6, 2.7, 4.6, 512, 256
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def room(n):
    r = random.Random(n * 7 + 3); cool = n >= 24; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mats = {}
    def mat(c, rough=.7, glow=0.0, metal=0.0, through=0.0):
        k = (tuple(round(v, 3) for v in c), rough, glow, metal, through)
        if k in mats: return mats[k]
        m = bpy.data.materials.new("m"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; N, L = m.node_tree.nodes, m.node_tree.links
        p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal
        t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = r.uniform(2, 9); t.inputs["Detail"].default_value = 8; x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (*[v * .72 for v in c], 1); x.inputs[7].default_value = (*[min(1, v * 1.2) for v in c], 1); co = N.new("ShaderNodeTexCoord"); L.new(co.outputs["Object"], t.inputs[0]); L.new(t.outputs[0], x.inputs[0]); L.new(x.outputs[2], p.inputs["Base Color"])
        if glow: p.inputs["Emission Color"].default_value = (*c, 1); p.inputs["Emission Strength"].default_value = glow
        if through:
            a = N.new("ShaderNodeBsdfTranslucent"); a.inputs[0].default_value = (*c, 1); b = N.new("ShaderNodeMixShader"); b.inputs[0].default_value = through; L.new(p.outputs[0], b.inputs[1]); L.new(a.outputs[0], b.inputs[2]); L.new(b.outputs[0], N["Material Output"].inputs[0])
        mats[k] = m; return m
    def obj(b, m, at=(0, 0, 0), yaw=0, smooth=False):
        me = bpy.data.meshes.new("o"); b.to_mesh(me); b.free(); me.materials.append(m); o = bpy.data.objects.new("o", me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        if smooth: me.shade_smooth()
        return o
    def box(s, at, m, bev=.015, yaw=0):
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((*s, 1)))
        if bev: bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bev, min(s) * .45), segments=2, profile=.5, affect="EDGES")
        return obj(b, m, at, yaw)
    def ball(rad, at, m, sc_=(1, 1, 1)):
        b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=16, v_segments=10, radius=rad, matrix=Matrix.Diagonal((*sc_, 1))); return obj(b, m, at, smooth=True)
    def rod(a, c, r0, m, r1=None):
        a, c = Vector(a), Vector(c); b = bmesh.new(); bmesh.ops.create_cone(b, segments=12, radius1=r0, radius2=r1 if r1 is not None else r0, depth=(c - a).length, cap_ends=True); o = obj(b, m, smooth=True); o.matrix_world = Matrix.Translation((a + c) / 2) @ (c - a).to_track_quat("Z", "Y").to_matrix().to_4x4(); return o
    def lamp(at, power, col, size=.06):
        l = bpy.data.lights.new("l", "POINT"); l.energy, l.color, l.shadow_soft_size = power, col, size; o = bpy.data.objects.new("l", l); o.location = at; sc.collection.objects.link(o)
    pick = lambda *a: r.choice(a); warm = pick((1, .56, .25), (1, .62, .32), (1, .50, .20), (1, .70, .42)); cold = pick((.75, .92, 1), (.62, .86, 1), (.80, 1, .88))
    # The shell.
    wallc = pick((.50, .42, .30), (.36, .40, .36), (.55, .50, .42), (.42, .28, .20), (.30, .36, .40), (.52, .46, .28), (.46, .34, .34)); wall = mat(wallc, .9); trim = mat(pick((.10, .11, .10), (.5, .48, .42), (.16, .10, .06)), .5)
    floor = mat(pick((.22, .13, .07), (.16, .10, .06), (.28, .26, .22), (.12, .13, .13)), .45); wood = mat(pick((.24, .13, .06), (.15, .08, .045), (.34, .21, .11)), .5); dark = mat((.03, .032, .035), .5); cloth = mat(pick((.30, .07, .04), (.06, .14, .16), (.32, .20, .05), (.10, .12, .07), (.22, .20, .18)), 1); cloth2 = mat(pick((.45, .38, .26), (.28, .06, .05), (.08, .10, .16), (.40, .24, .06)), 1)
    box((W, D, .1), (0, D / 2, -.05), floor, 0); box((W, D, .1), (0, D / 2, H + .05), mat((.55, .53, .48), .95), 0); box((W, .1, H), (0, D + .05, H / 2), wall, 0)
    for s in (-1, 1): box((.1, D, H), (s * (W / 2 + .05), D / 2, H / 2), wall, 0)
    box((W, .03, .09), (0, D - .01, .045), trim, .004)
    for s in (-1, 1): box((.03, D, .09), (s * (W / 2 - .01), D / 2, .045), trim, .004)
    if r.random() < .7:                                        # the door to the rest of the flat, sometimes with a light behind it
        dx = pick(-1.6, 1.6, 1.2, -1.1); box((.92, .05, 2.1), (dx, D - .01, 1.05), trim, .01); lit = r.random() < .3; box((.80, .05, 2.02), (dx, D - .03, 1.01), mat((1, .62, .34), .9, .5) if lit else mat((.16, .11, .07), .5), .01)
    else: dx = 9
    for _ in range(r.randint(1, 4)):                           # pictures
        x = r.uniform(-1.9, 1.9)
        if abs(x - dx) > .75: w, h = r.uniform(.22, .6), r.uniform(.25, .6); z = r.uniform(1.45, 1.8); box((w + .05, .03, h + .05), (x, D - .02, z), dark, .004); box((w, .03, h), (x, D - .03, z), mat(pick((.5, .45, .35), (.12, .22, .25), (.45, .16, .08), (.15, .15, .14)), .8), 0)
    def shelf(x, y, w, side=0):
        yaw = 90 if side else 0; hgt = pick(1.2, 1.9, 2.2); n = int(hgt / .36)
        def P(u, v, z): return (x + (v if side else u), y + (u if side else v), z)
        for s in (-1, 1): box((.03, .3, hgt), P(s * w / 2, 0, hgt / 2), wood, .004, yaw)
        for k in range(n + 1):
            z = .05 + k * .36; box((w, .3, .025), P(0, 0, z), wood, .004, yaw)
            u = -w / 2 + .05
            while u < w / 2 - .08 and k < n:
                if r.random() < .75: t, hh = r.uniform(.02, .05), r.uniform(.17, .28); box((t, .2, hh), P(u, -.02, z + .015 + hh / 2), mat(pick((.4, .08, .05), (.06, .16, .18), (.5, .4, .2), (.5, .48, .42), (.1, .1, .1), (.2, .24, .1)), .8), .002, yaw); u += t + .003
                else: u += r.uniform(.05, .2)
                if r.random() < .12: q = r.uniform(.04, .08); box((q, q, q * 2), P(u + q, 0, z + .015 + q), cloth2, .02, yaw); u += 2.4 * q
    def person(x, y, yaw, pose):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); P = lambda a, b, z: (x + a * c - b * s, y + a * s + b * c, z); skin = mat(pick((.42, .24, .16), (.16, .08, .05), (.55, .34, .24)), .6); top = mat(pick((.28, .07, .05), (.07, .12, .16), (.45, .42, .36), (.12, .15, .08), (.40, .26, .08)), .95); leg = mat(pick((.05, .06, .09), (.10, .08, .06), (.16, .15, .14)), .95); hair = mat(pick((.02, .015, .01), (.12, .05, .02), (.3, .28, .26)), .9)
        hip = {"stand": .92, "sit": .48}[pose]; sh = hip + .50
        rod(P(0, 0, hip), P(.02, 0, sh - .02), .135, top, .165); ball(.165, P(.02, 0, sh - .02), top, (.75, 1.05, .55)); rod(P(.03, 0, sh), P(.045, 0, sh + .13), .05, skin); ball(.105, P(.06, 0, sh + .20), skin, (.95, .80, 1.18)); ball(.112, P(.035, 0, sh + .235), hair, (.98, .88, .98))
        for q in (-1, 1):
            if pose == "stand": rod(P(0, q * .085, hip + .03), P(.01 + .05 * q, q * .10, .05), .085, leg, .055); k = P(.02, q * .10, 0)
            else: rod(P(0, q * .09, hip), P(.44, q * .12, hip + .02), .085, leg, .07); rod(P(.44, q * .12, hip + .02), P(.42, q * .12, .05), .065, leg, .05)
            e = P(.10 + .08 * (q > 0), q * .26, sh - .27); hnd = P(.32, q * .16, sh - .24 + .12 * (q > 0)); rod(P(.02, q * .18, sh - .02), e, .052, top, .045); rod(e, hnd, .042, top, .034); ball(.045, hnd, skin)
    def plant(x, y, z, s):
        box((.26 * s, .26 * s, .24 * s), (x, y, z + .12 * s), mat((.36, .15, .08), .9), .03); g = mat(pick((.05, .14, .04), (.08, .17, .06)), .6)
        for _ in range(26): a = r.uniform(0, 6.28); l = r.uniform(.2, .6) * s; b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=8, v_segments=5, radius=1, matrix=Matrix.Diagonal((.10 * s, .045 * s, .008, 1))); o = obj(b, g, smooth=True); o.matrix_world = Matrix.Translation((x + math.cos(a) * l * .5, y + math.sin(a) * l * .5, z + .28 * s + r.uniform(.05, .65) * s)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(r.uniform(-.9, .9), 4, "Y")
    def pendant(x, y, z, p):
        rod((x, y, H), (x, y, z + .1), .006, dark); rod((x, y, z - .06), (x, y, z + .12), pick(.16, .22, .28), pick(dark, cloth2, cloth), .05); ball(.06, (x, y, z - .07), mat(warm, .5, 9)); lamp((x, y, z - .16), p, warm, .08)
    def standing(x, y, p):
        rod((x, y, 0), (x, y, 1.45), .012, dark); rod((x, y, 0), (x, y, .03), .14, dark); rod((x, y, 1.32), (x, y, 1.62), .20, mat(warm, .9, 2.2, 0, .5), .14); lamp((x, y, 1.70), p * .5, warm); lamp((x, y, 1.26), p * .5, warm)
    def table(x, y, w=1.3, d=.8):
        box((w, d, .04), (x, y, .74), wood, .015); [rod((x + sx * (w / 2 - .06), y + sy * (d / 2 - .06), 0), (x + sx * (w / 2 - .06), y + sy * (d / 2 - .06), .73), .02, dark) for sx in (-1, 1) for sy in (-1, 1)]
        for _ in range(r.randint(3, 7)): rod((x + r.uniform(-.5, .5) * w * .8, y + r.uniform(-.5, .5) * d * .7, .76), (0, 0, 0), .001, dark) if False else box((r.uniform(.05, .16), r.uniform(.05, .16), r.uniform(.03, .22)), (x + r.uniform(-.4, .4) * w, y + r.uniform(-.35, .35) * d, .80), pick(cloth2, wood, mat((.5, .48, .42), .4)), .02)
        for s in (-1, 1): box((.42, .42, .04), (x + s * (w / 2 + .2), y + r.uniform(-.1, .1), .46), wood, .02); box((.04, .42, .42), (x + s * (w / 2 + .40), y, .70), wood, .02); [rod((x + s * (w / 2 + .2 + a), y + b, 0), (x + s * (w / 2 + .2 + a), y + b, .46), .014, dark) for a in (-.17, .17) for b in (-.17, .17)]
    def sofa(x, y, yaw=0):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); P = lambda a, b, z: (x + a * c - b * s, y + a * s + b * c, z)
        box((1.9, .85, .30), P(0, 0, .25), cloth, .06, yaw); box((1.9, .22, .62), P(0, .36, .52), cloth, .08, yaw); [box((.2, .88, .5), P(q * .95, 0, .36), cloth, .07, yaw) for q in (-1, 1)]; [box((.4, .16, .4), P(q, .18, .60), cloth2, .07, yaw + 8) for q in (-.6, .5)]
    def screen(x, y, z, w, p, yaw=0): box((w, .05, w * .58), (x, y, z), dark, .01, yaw); o = box((w * .95, .02, w * .54), (x - .035 * math.sin(math.radians(yaw)) * -1, y - .035 * math.cos(math.radians(yaw)), z), mat(cold, .5, p), 0, yaw); return o
    kind = n % 8 if not cool else 8 + n % 8
    if kind in (0, 4): sofa(r.uniform(-.6, .6), 3.6); standing(pick(-1.75, 1.75), 3.5, 70); box((.9, .5, .05), (0, 2.3, .38), wood, .02); shelf(pick(-2.1, 2.1), 2.0, 1.2, 1); pendant(0, 2.4, 2.1, 45) if kind else None; plant(pick(-1.8, 1.8), .9, 0, 1.2)
    if kind in (1, 5):
        for k in range(5): box((.58, .6, .86), (-1.2 + k * .6, D - .32, .45), mat((.08, .16, .13) if kind == 1 else (.5, .46, .36), .4), .012)
        box((3.0, .62, .04), (0, D - .32, .90), mat((.4, .4, .38), .3), .006); box((2.4, .32, .6), (-.2, D - .18, 1.85), mat((.08, .16, .13) if kind == 1 else (.5, .46, .36), .4), .012); box((2.3, .04, .015), (-.2, D - .30, 1.54), mat(warm, .5, 16), 0)
        for _ in range(9): box((r.uniform(.06, .18), .12, r.uniform(.08, .32)), (r.uniform(-1.3, 1.3), D - .25, 1.0), pick(cloth, cloth2, wood, dark), .02)
        table(r.uniform(-.5, .5), 2.1); pendant(0, 2.1, 1.75, 75); box((.6, .6, 1.8), (1.95, D - .32, .9), mat((.5, .48, .42), .3), .04)
    if kind in (2, 6): box((1.6, 2.1, .30), (pick(-.8, .8), 3.4, .30), wood, .03); bx = -.8; box((1.55, 2.0, .18), (bx, 3.4, .52), cloth2, .07); box((1.58, 1.3, .10), (bx, 2.95, .60), cloth, .05); [box((.6, .38, .16), (bx + q, 4.2, .68), mat((.55, .52, .46), .95), .07) for q in (-.36, .36)]; box((.45, .4, .5), (bx + 1.1, 4.2, .25), wood, .015); rod((bx + 1.1, 4.2, .5), (bx + 1.1, 4.2, .72), .03, dark); rod((bx + 1.1, 4.2, .70), (bx + 1.1, 4.2, .95), .16, mat(warm, .9, 2.6, 0, .5), .10); lamp((bx + 1.1, 4.2, 1.05), 45, warm); lamp((bx + 1.1, 4.0, .66), 18, warm); box((1.3, .58, 2.1), (1.6, 3.9, 1.05), wood, .015); standing(-1.95, 1.2, 25)
    if kind in (3, 7): shelf(-1.0, D - .2, 2.0); shelf(1.2, D - .2, 1.6); shelf(2.1, 2.3, 1.6, 1); table(-.4, 2.6, 1.5, .8); rod((.1, 2.6, .76), (.1, 2.6, 1.15), .015, dark); rod((.1, 2.6, 1.10), (.1, 2.6, 1.24), .12, dark, .05); ball(.04, (.1, 2.6, 1.09), mat(warm, .5, 12)); lamp((.1, 2.6, 1.04), 40, warm); pendant(.9, 1.6, 2.15, 40); plant(-1.8, 1.0, 0, 1.3)
    if kind == 8: screen(.2, D - .10, 1.35, 1.5, 7); lamp((.2, D - .7, 1.35), 60, cold, .4); sofa(.1, 1.9, 180); shelf(-2.1, 3.0, 1.2, 1)
    if kind in (9, 13): box((.06, 1.3, .05), (-.7, 2.4, H - .05), mat(cold, .5, 20), 0); lamp((-.7, 2.4, H - .25), 110, cold, .3); table(.2, 2.6, 1.8, .9); shelf(-1.0, D - .2, 2.2); shelf(1.5, D - .2, 1.2); [box((r.uniform(.3, .6), r.uniform(.3, .5), r.uniform(.25, .5)), (r.uniform(-1.9, 1.9), r.uniform(.9, 1.8), .2), mat((.35, .25, .14), .95), .01, r.uniform(-30, 30)) for _ in range(6)]
    if kind in (10, 14): [screen(-1.1 + k * .75, D - .9, 1.05 + .02 * k, .62, 6, r.uniform(-8, 8)) for k in range(3)]; lamp((-.2, 3.0, 1.2), 50, cold, .4); box((2.6, .7, .04), (-.2, D - .7, .74), wood, .01); box((.6, .5, .9), (1.7, D - .6, .45), dark, .02); standing(1.9, 2.2, 12)
    if kind in (11, 15): [box((1.2, .07, .05), (q, 2.6, H - .06), mat(cold, .5, 18), 0) for q in (-.9, .9)]; lamp((0, 2.6, H - .3), 120, cold, .4); [box((.7, 1.9, .5), (q, 3.4, .35), mat((.4, .45, .45), .6), .04) for q in (-1.4, 0, 1.4)]; box((4.4, .05, 1.9), (0, 4.5, 1.2), mat((.20, .32, .32), .9), .01)
    if kind == 12: lamp((1.5, 3.2, 1.0), 26, (.35, .8, 1), .3); box((.9, .4, .7), (1.5, 3.6, .9), mat((.10, .55, .65), .3, 3.5), .02); sofa(-.8, 3.5); plant(1.9, 1.4, 0, 1.5); shelf(-2.1, 2.2, 1.4, 1)
    for _ in range(r.choice((0, 1, 1, 1, 2)) if kind not in (9,) else 1): pose = pick("stand", "stand", "sit"); person(r.uniform(-1.1, 1.1), r.uniform(1.0, 2.0) if pose == "stand" else 2.3, r.uniform(0, 360), pose); (box((.45, .45, .06), (0, 0, -1), wood) if pose == "sit" else None)
    # What hangs at the window: curtains drawn some of the way, or a blind.
    hang = r.random()
    if hang < .62:
        m = mat(pick((.55, .44, .30), (.40, .13, .07), (.30, .36, .34), (.52, .50, .44), (.42, .30, .12)), 1, 0, 0, .55); cover = pick((.28, .28), (.42, .2), (.2, .55), (.3, .9), (.75, .35), (.22, .22))
        for s, c in zip((-1, 1), cover):
            b = bmesh.new(); V = []; k = 60; w = 1.75 * c + .25; f = r.uniform(9, 14); x0 = s * 1.75
            for i in range(k + 1): t = i / k; V.append([b.verts.new((x0 - s * w * t, .16 + .05 * math.sin(t * w * f * 2.4 + 1.3 * math.sin(t * 7)), z)) for z in (.1, 2.45)])
            for p, q in zip(V, V[1:]): b.faces.new((p[0], q[0], q[1], p[1]))
            obj(b, m, smooth=True)
        rod((-2.2, .16, 2.47), (2.2, .16, 2.47), .012, dark)
    elif hang < .80:
        m = mat((.55, .52, .45), .8, 0, 0, .25); z = 2.35; low = r.uniform(.9, 1.9)
        while z > low: o = box((3.4, .045, .002), (0, .14, z), m, 0); o.rotation_euler[0] = .6; z -= .045
    for _ in range(r.randint(0, 4)): rod((0, 0, 0), (0, 0, .001), .001, dark); x = r.uniform(-1.4, 1.4); box((r.uniform(.08, .16), .10, r.uniform(.12, .3)), (x, .12, .82), pick(cloth, cloth2, wood, mat((.06, .14, .05), .8)), .03)
    cam = bpy.data.cameras.new("c"); cam.sensor_fit = "HORIZONTAL"; cam.angle = 2 * math.atan(W / 2 / D); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); co.matrix_world = Matrix.Translation((0, -D, H / 2)) @ Matrix.Rotation(math.pi / 2, 4, "X"); sc.camera = co
    sc.render.engine = "CYCLES"; sc.cycles.samples = 72; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.resolution_x, sc.render.resolution_y = CW, CH; sc.render.pixel_aspect_x, sc.render.pixel_aspect_y = 1, (H / CH) / (W / CW)
    sc.view_settings.view_transform = "Raw"; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "16"
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); sc.cycles.device = "GPU" if any(d.type == "OPTIX" for d in p.devices) else "CPU"
    for d in p.devices: d.use = d.type == "OPTIX"
    sc.render.filepath = os.path.join(CACHE, f"{n:02d}.exr"); bpy.ops.render.render(write_still=True); print("room", n)


for n in [int(a) for a in args] or range(32): room(n)
sheet = np.zeros((CH * 4, CW * 8, 3), np.float32)
for n in range(32):
    f = os.path.join(CACHE, f"{n:02d}.exr")
    if not os.path.exists(f): continue
    i = bpy.data.images.load(f, check_existing=False); i.colorspace_settings.name = "Non-Color"; a = np.empty(CW * CH * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(CH, CW, 4)[::-1, :, :3]
    k = .19 / max(1e-4, float(np.mean(np.clip(a, 0, 4)))); a = a * k; a = a / (1 + np.maximum(a.max(-1, keepdims=True) - .55, 0) * .75)      # every room at its own exposure, lamps rolled off
    sheet[n // 8 * CH:(n // 8 + 1) * CH, n % 8 * CW:(n % 8 + 1) * CW] = a
s = np.clip(sheet, 0, 1); s = np.where(s <= .0031308, s * 12.92, 1.055 * s ** (1 / 2.4) - .055)
o = bpy.data.images.new("sheet", CW * 8, CH * 4); o.colorspace_settings.name = "Non-Color"; px = np.ones((CH * 4, CW * 8, 4), np.float32); px[..., :3] = s[::-1]; o.pixels.foreach_set(px.ravel()); o.filepath_raw = os.path.join(HERE, "Textures/T_CityRooms_E.png"); o.file_format = "PNG"; o.save(); print("rooms done")
