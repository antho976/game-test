"""Shared tools for tailoring Elias's clothes in headless Blender: garments start as a loose shell round his real body,
get longer cloth than the shell has room for, and are dropped on him with a cloth simulation so the folds are real."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

WORK = os.environ.get("ELIAS_WORK", "/tmp/elias")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.scale_length = 1.0; s.render.fps = 24
    return s


def active(o):
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    return o


def apply(o, *names):
    active(o)
    for m in [m.name for m in o.modifiers if not names or m.name in names]: bpy.ops.object.modifier_apply(modifier=m)


def coords(o):
    a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)


def set_coords(o, a):
    o.data.vertices.foreach_set("co", np.asarray(a, dtype=np.float32).ravel()); o.data.update()


def normals(o):
    a = np.empty(len(o.data.vertices) * 3, dtype=np.float32); o.data.vertex_normals.foreach_get("vector", a); return a.reshape(-1, 3)


def import_body(keep_rig=False):
    """Body and head as one mesh in metres (world space), plus the armature."""
    for n in ("body", "face"): bpy.ops.import_scene.fbx(filepath=f"{WORK}/fbx/{n}.fbx")
    meshes = {("body" if "Body" in o.name else "face"): o for o in bpy.data.objects if o.type == "MESH"}
    for o in meshes.values():
        mw = o.matrix_world.copy()
        for m in list(o.modifiers): o.modifiers.remove(m)
        o.parent = None; o.data.transform(mw); o.matrix_world = Matrix(); o.data.update()
    face = meshes["face"]
    keep = [i for i, m in enumerate(face.data.materials) if m.name.startswith("Fbx Default")]
    bm = bmesh.new(); bm.from_mesh(face.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in keep], context="FACES"); bm.to_mesh(face.data); bm.free()
    meshes["body"].name, face.name = "Body", "Head"
    for o in (meshes["body"], face): o.data.materials.clear()
    return meshes["body"], face, [o for o in bpy.data.objects if o.type == "ARMATURE"]


def solid_body(body, head):
    """One watertight copy of him, used as the shell every garment starts from."""
    a, b = body.copy(), head.copy()
    for o in (a, b):
        o.data = o.data.copy(); o.vertex_groups.clear(); bpy.context.collection.objects.link(o)
    active(a); b.select_set(True); bpy.ops.object.join()
    bm = bmesh.new(); bm.from_mesh(a.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0006)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bm.to_mesh(a.data); bm.free(); a.name = "Solid"
    return a


def dup(o, name):
    n = o.copy(); n.data = o.data.copy(); n.name = name; bpy.context.collection.objects.link(n); return n


def voxel(o, size):
    active(o); o.data.remesh_voxel_size = size; o.data.remesh_voxel_adaptivity = 0; o.data.use_remesh_fix_poles = True
    bpy.ops.object.voxel_remesh()
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(o.data); bm.free(); return o


def clean(o, dist=.0015):
    """Welds slivers left by cutting, which would otherwise blow up the cloth."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=dist); bm.to_mesh(o.data); bm.free()


def smooth(o, it, f=0.5, keep=None):
    """Laplacian smoothing; keep is an optional 0..1 weight per vertex for how much is smoothed."""
    n = len(o.data.vertices); e = np.empty(len(o.data.edges) * 2, dtype=np.int64); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    deg = np.bincount(e.ravel(), minlength=n)[:, None].clip(1); c = coords(o)
    for _ in range(it):
        s = np.zeros_like(c)
        for k in range(3):
            s[:, k] = np.bincount(e[:, 0], c[e[:, 1], k], n) + np.bincount(e[:, 1], c[e[:, 0], k], n)
        d = (s / deg - c) * f
        c += d if keep is None else d * keep[:, None]
    set_coords(o, c)


def cut(o, point, normal, clear=True, only=None, seam=False):
    """Slices along a plane. clear removes the side the normal points to. only(face centre) limits where it cuts."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    faces = [f for f in bm.faces if only is None or only(f.calc_center_median())]
    geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
    r = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=point, plane_no=normal, clear_outer=False)
    if seam:
        for e in r["geom_cut"]:
            if isinstance(e, bmesh.types.BMEdge): e.seam = True
    if clear:
        p, n = Vector(point), Vector(normal)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (only is None or only(f.calc_center_median())) and (f.calc_center_median() - p).dot(n) > 0], context="FACES")
    bm.to_mesh(o.data); bm.free()


def biggest(o):
    """Drops everything that is not joined to the largest piece."""
    bm = bmesh.new(); bm.from_mesh(o.data); seen, parts = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, part = [v], []; seen.add(v)
        while st:
            a = st.pop(); part.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        parts.append(part)
    parts.sort(key=len); bmesh.ops.delete(bm, geom=[v for p in parts[:-1] for v in p], context="VERTS")
    bm.to_mesh(o.data); bm.free()


def push_out(o, tree, gap):
    """Moves vertices that are inside, or closer than gap to, the surface out to it."""
    c = coords(o)
    for i, p in enumerate(c):
        hit, n, _, d = tree.find_nearest(Vector(p))
        if hit is None: continue
        s = (Vector(p) - hit).dot(n)
        if s < gap: c[i] = np.array(hit + n * gap) if s < 0 or d < gap else p
    set_coords(o, c)


def tree_of(*objs):
    v, f = [], []
    for o in objs:
        k = len(v); v += [tuple(p) for p in coords(o)]; f += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f)


def group(o, name, w):
    g = o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
    for i in np.nonzero(w > 0.001)[0]: g.add([int(i)], float(w[i]), "REPLACE")
    return g


def simulate(o, colliders, frames, pull=None, slack=None, pin=None, gap=0.003, mass=0.35, stiff=18, bend=0.8, quality=8, self_gap=0.0025, grow=0.0, gravity=1.0, friction=12, damp=0.6):
    for c in colliders:
        if not c.collision or not c.modifiers.get("Collision"):
            c.modifiers.new("Collision", "COLLISION")
        c.collision.thickness_outer = gap; c.collision.thickness_inner = 0.02; c.collision.cloth_friction = friction
        c.collision.use_culling = False
    if pull is not None:                                 # held parts travel by this much during the first half
        o.shape_key_add(name="Basis"); k = o.shape_key_add(name="Pull"); k.data.foreach_set("co", np.asarray(coords(o) + pull, dtype=np.float32).ravel())
        k.value = 0; k.keyframe_insert("value", frame=4); k.value = 1; k.keyframe_insert("value", frame=int(frames * .55))
    m = o.modifiers.new("Cloth", "CLOTH"); s = m.settings
    s.quality = quality; s.mass = mass
    s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * 0.45; s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = s.shear_damping = 6; s.bending_damping = 0.6; s.air_damping = 1.5 + damp
    s.shrink_min = 0
    if slack is not None:                                # extra cloth, as a share of its size, where slack is 1
        group(o, "Slack", slack); s.vertex_group_shrink = "Slack"; s.shrink_max = -grow
    s.effector_weights.gravity = gravity
    if pin is not None: group(o, "Pin", pin); s.vertex_group_mass = "Pin"; s.pin_stiffness = 1.0
    cs = m.collision_settings; cs.use_collision = True; cs.distance_min = gap; cs.collision_quality = 6
    cs.use_self_collision = self_gap > 0; cs.self_distance_min = max(self_gap, 0.001); cs.self_friction = 5
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
        if f % 10 == 0:
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); z = [v.co.z for v in e.data.vertices]; print(f"   {o.name} frame {f}/{frames} lowest {min(z):.3f} highest {max(z):.3f}", flush=True)
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c); ev.to_mesh_clear()
    o.modifiers.remove(m)
    if pull is not None: o.shape_key_clear()
    set_coords(o, c.reshape(-1, 3))
    for x in colliders: x.modifiers.remove(x.modifiers["Collision"])
    sc.frame_set(1)
    return o


def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def show(path, named, **kw):
    """Clay preview. named is [(object, colour)]; materials already on the objects are ignored."""
    keep = {}
    for o, col in named:
        keep[o.name] = list(o.data.materials); o.data.materials.clear()
    r = preview(path, [o for o, _ in named], colours=[c for _, c in named], **kw)
    for o, _ in named:
        o.data.materials.clear()
        for m in keep[o.name]: o.data.materials.append(m)
    return r


def preview(path, objs, views=((0.9, -3.6, 1.15), (-1.2, 3.4, 1.15)), target=(0, 0, 0.95), lens=50, size=(700, 1000), colours=None, samples=40):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = size
    hidden = [o for o in bpy.data.objects if o.type == "MESH" and o not in objs and not o.hide_render]
    for o in hidden: o.hide_render = True
    tmp = []
    for i, o in enumerate(objs):
        if colours and not o.data.materials:
            m = bpy.data.materials.new("pv"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*colours[i], 1); b.inputs["Roughness"].default_value = 0.8; o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth = True
    w = bpy.data.worlds.get("pv") or bpy.data.worlds.new("pv"); w.use_nodes = True; sc.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.38, 0.42, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    for loc, e, s in (((2.2, -2.2, 2.8), 170, .8), ((-2.6, -1.2, 1.6), 30, 1.5), ((-1.2, 2.6, 2.4), 120, .8)):
        l = bpy.data.lights.new("pv", "AREA"); l.energy, l.size = e, s; lo = bpy.data.objects.new("pv", l); bpy.context.collection.objects.link(lo)
        lo.location = loc; lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); tmp.append(lo)
    cam = bpy.data.objects.new("pvc", bpy.data.cameras.new("pvc")); bpy.context.collection.objects.link(cam); sc.camera = cam; cam.data.lens = lens; tmp.append(cam)
    out = []
    for i, v in enumerate(views):
        cam.location = v; cam.rotation_euler = (Vector(target) - Vector(v)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{path}_{i}.png"; bpy.ops.render.render(write_still=True); out.append(sc.render.filepath)
    for o in tmp: bpy.data.objects.remove(o)
    for o in hidden: o.hide_render = False
    return out


def load(blend, *names):
    with bpy.data.libraries.load(f"{WORK}/b/{blend}.blend") as (src, dst): dst.objects = [n for n in src.objects if n in names]
    for o in dst.objects: bpy.context.collection.objects.link(o)
    return [bpy.data.objects[n] for n in names]


def mirrored(o, name):
    n = dup(o, name); c = coords(n); c[:, 0] *= -1; set_coords(n, c); n.data.flip_normals(); return n


def boot_colliders():
    """Both boot uppers as light collision shapes."""
    u, = load("boots", "BootUpper"); a = dup(u, "BootColL"); bpy.data.objects.remove(u)
    set_coords(a, coords(a) + normals(a) * 0.002); voxel(a, 0.006); b = mirrored(a, "BootColR"); return [a, b]


NECK_C = np.array([0, .004, 1.537]); NECK_N = np.array([0, -.42, 1.0]) / np.hypot(.42, 1); NECK_V = np.array([0, 1.0, .42]) / np.hypot(.42, 1)


def neck_space(c):
    """(left-right, front-back across the collar, height above the collar line)"""
    d = np.asarray(c) - NECK_C; return d[..., 0], d @ NECK_V, d @ NECK_N


def neck_hole(o, rx, rv):
    """Round neckline: removes an oval column round the neck and tidies the edge onto the oval."""
    x, v, h = neck_space(coords(o)); f = np.hypot(x / rx, v / rv); kill = (f < 1) & (h > np.where(v > 0, -.030, -.075))
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    todo = [int(np.argmax(np.where(kill, h, -9)))]; seen = set(todo)      # only the patch that holds the neck itself
    while todo:
        for e in bm.verts[todo.pop()].link_edges:
            for w in e.verts:
                if kill[w.index] and w.index not in seen: seen.add(w.index); todo.append(w.index)
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in seen], context="VERTS")
    for _ in range(2):                                   # no hanging corners
        bmesh.ops.delete(bm, geom=[w for w in bm.verts if len(w.link_faces) < 2 and abs(w.co.x) < rx * 1.4 and w.co.z > NECK_C[2] - .117], context="VERTS")
    edge = [w for w in bm.verts if w.is_boundary and abs(w.co.x) < rx * 1.5 and w.co.z > NECK_C[2] - .117]
    for w in edge:
        x, v, h = neck_space(np.array(w.co)); f = max(math.hypot(x / rx, v / rv), 1e-6); w.co += Vector(np.array([1, 0, 0]) * x * (1 / f - 1) + NECK_V * v * (1 / f - 1))
    for _ in range(12):
        new = {w: (w.co + sum((e.other_vert(w).co for e in w.link_edges if e.is_boundary), Vector()) / max(1, sum(e.is_boundary for e in w.link_edges))) / 2 for w in edge if sum(e.is_boundary for e in w.link_edges) == 2}
        for w, p in new.items(): w.co = p
    bm.to_mesh(o.data); bm.free()


def sleeves(o, at, direction):
    """Cuts both sleeves at a point, at right angles to the arm."""
    for s in (1, -1): cut(o, (at[0] * s, at[1], at[2]), (direction[0] * s, direction[1], direction[2]), only=lambda p, s=s: p.x * s > at[0] - .13 and p.x * s > .235)


def dressed_form(solid, *clothes, size=.007):
    """Body and clothes fused into one closed shape, for the next layer to fall on."""
    parts = [dup(solid, "Form")]
    for o in clothes:
        d = dup(o, "FormPart"); d.vertex_groups.clear()
        bm = bmesh.new(); bm.from_mesh(d.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(d.data); bm.free(); parts.append(d)
    active(parts[0]); [o.select_set(True) for o in parts]; bpy.ops.object.join(); f = bpy.context.object
    f.data.materials.clear(); voxel(f, size); biggest(f); smooth(f, 2, .5); return f
