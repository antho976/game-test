"""Modelling helpers for the Home kit. Metres, +Z up.

UV0 is in metres, so every surface keeps its real scale and the wood grain follows `grain`.
Vertex colour: R worn edges, G dirt in corners, B a random value per part.
"""
import bpy, bmesh, math, os, random
from mathutils import Matrix, Vector, bvhtree, geometry

rnd = random.Random(11)
AX = {"x": 0, "y": 1, "z": 2}
OUT = None
PLACED = []          # what goes where: read by the map script


def rr(w, h, r, seg=8, cx=0.0, cy=0.0):
    """A rounded rectangle, counter-clockwise."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5); p = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(seg + 1):
            a = math.pi / 2 * (k + i / seg)
            p.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return p


def rect(x1, y1, x2, y2): return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


def xf(at=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.Translation(at) @ Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X")


class Asset:
    def __init__(self, name):
        self.name, self.mats, self.hulls = name, [], []
        self.bm = bmesh.new()
        for l in ("wear", "part"): self.bm.faces.layers.float.new(l)
        self.bm.loops.layers.uv.new("UV")

    def slot(self, mat):
        if mat not in self.mats: self.mats.append(mat)
        return self.mats.index(mat)

    def add(self, b, mat, m=None, grain="x", uv="box", wear=(), wear_all=0.0, offset=True, uvscale=1.0):
        """Folds a finished part into the asset. UVs are laid before it is moved, so grain stays with the part."""
        fw, fp = b.faces.layers.float.get("wear") or b.faces.layers.float.new("wear"), b.faces.layers.float.get("part") or b.faces.layers.float.new("part")
        luv = b.loops.layers.uv.get("UV") or b.loops.layers.uv.new("UV")
        part, ou, ov, worn, s = rnd.random(), (rnd.random() * 3 if offset else 0), (rnd.random() * 3 if offset else 0), set(wear), self.slot(mat)
        b.normal_update()
        g = AX[grain]
        for f in b.faces:
            f.material_index, f.smooth = s, True
            f[fp] = part
            f[fw] = max(f[fw], 1.0 if f in worn else wear_all)
            if uv == "box":
                n = [abs(c) for c in f.normal]; a = n.index(max(n)); rest = [i for i in (0, 1, 2) if i != a]
                if g in rest: rest = [g] + [i for i in rest if i != g]
                for l in f.loops: l[luv].uv = (l.vert.co[rest[0]] * uvscale + ou, l.vert.co[rest[1]] * uvscale + ov)
        if m is not None: b.transform(m)
        if m is not None and m.determinant() < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        me = bpy.data.meshes.new("part"); b.to_mesh(me); b.free()
        self.bm.from_mesh(me); bpy.data.meshes.remove(me)
        return self

    # ---- shapes
    def box(self, size, at=(0, 0, 0), mat="BlackSteel", bev=0.0015, seg=2, rot=(0, 0, 0), grain="x", **k):
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((*size, 1)))
        worn = bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bev, min(size) * .45), segments=seg, profile=.5, affect="EDGES")["faces"] if bev else []
        return self.add(b, mat, xf(at, rot), grain, wear=worn, **k)

    def span(self, a, b, mat, **k):
        """A box between two corners."""
        return self.box([abs(q - p) for p, q in zip(a, b)], [(p + q) / 2 for p, q in zip(a, b)], mat, **k)

    def sheet(self, outer, holes, t, mat, at=(0, 0, 0), rot=(0, 0, 0), bev=0.0015, seg=2, back=True, **k):
        """A flat outline in XY with holes, t thick (from z=0 up)."""
        b = bmesh.new(); edges = []
        for loop in [outer] + list(holes):
            v = [b.verts.new((x, y, 0)) for x, y in loop]; edges += [b.edges.new((v[i], v[(i + 1) % len(v)])) for i in range(len(v))]
        if holes:
            bmesh.ops.triangle_fill(b, use_beauty=True, use_dissolve=False, edges=edges)
            bmesh.ops.dissolve_limit(b, angle_limit=.001, verts=b.verts[:], edges=[e for e in b.edges if len(e.link_faces) == 2])
        else: b.faces.new(v)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if b.faces[:] and sum(f.normal.z * f.calc_area() for f in b.faces) > 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        r = bmesh.ops.extrude_face_region(b, geom=b.faces[:]); new = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(b, verts=new, vec=(0, 0, t)); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if b.calc_volume() < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        worn = []
        if bev:
            b.normal_update()
            es = [e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 1.0]
            worn = bmesh.ops.bevel(b, geom=es, offset=bev, segments=seg, profile=.5, affect="EDGES", clamp_overlap=True)["faces"]
        return self.add(b, mat, xf(at, rot), wear=worn, **k)

    def lathe(self, prof, mat, at=(0, 0, 0), rot=(0, 0, 0), seg=40, rim=(), uv="box", inside=False, **k):
        """Turns an (r, z) outline. rim: indices of profile points whose bands are worn. inside: a lining, seen from within."""
        b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); rings = []
        for r, z in prof:
            rings.append([b.verts.new((0, 0, z))] if r < 1e-6 else [b.verts.new((r * math.cos(6.283185 * i / seg), r * math.sin(6.283185 * i / seg), z)) for i in range(seg)])
        worn, run = [], 0.0; rmax = max(r for r, _ in prof)
        for j in range(len(rings) - 1):
            A, B = rings[j], rings[j + 1]; step = math.hypot(prof[j + 1][0] - prof[j][0], prof[j + 1][1] - prof[j][1])
            for i in range(seg):
                i2 = (i + 1) % seg
                vs = [A[0], B[i2], B[i]] if len(A) == 1 and len(B) > 1 else [A[i], A[i2], B[0]] if len(B) == 1 and len(A) > 1 else [A[i], A[i2], B[i2], B[i]]
                if len(set(vs)) < 3: continue
                f = b.faces.new(vs)
                for l in f.loops:
                    u = i if l.vert in (A[i % len(A)], B[i % len(B)]) else i + 1
                    l[luv].uv = (u / seg * 6.283185 * rmax, run + (step if l.vert in B else 0))
                if j in rim: worn.append(f)
            run += step
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if inside: bmesh.ops.reverse_faces(b, faces=b.faces)
        return self.add(b, mat, xf(at, rot), wear=worn, uv="kept" if uv == "wrap" else "box", **k)

    def tube(self, pts, r, mat, seg=12, bend=0.0, at=(0, 0, 0), rot=(0, 0, 0), cap=True, closed=False, **k):
        """A round bar through points; corners are turned with radius `bend`. UV runs along the bar."""
        P = [Vector(p) for p in pts]
        if bend:
            Q = [P[0]]
            for a, c, d in zip(P, P[1:], P[2:]):
                i, o = (a - c), (d - c); l = min(bend, i.length * .49, o.length * .49); s, e = c + i.normalized() * l, c + o.normalized() * l
                n = 8; Q += [(s * (1 - t) ** 2 + c * 2 * t * (1 - t) + e * t * t) for t in [j / n for j in range(n + 1)]]
            P = Q + [P[-1]]
        b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); rings, n, run = [], None, [0.0]
        for i, p in enumerate(P):
            q, s = (P[(i + 1) % len(P)] if closed else P[min(i + 1, len(P) - 1)]), (P[i - 1] if closed else P[max(i - 1, 0)])
            t = (q - s).normalized()
            n = (n - t * n.dot(t)).normalized() if n is not None else t.orthogonal().normalized()
            w = t.cross(n); rad = r(i / max(1, len(P) - 1)) if callable(r) else r
            rings.append([b.verts.new(p + (n * math.cos(6.283185 * j / seg) + w * math.sin(6.283185 * j / seg)) * rad) for j in range(seg)])
            if i: run.append(run[-1] + (p - P[i - 1]).length)
        R = r(.5) if callable(r) else r
        N = len(rings) if closed else len(rings) - 1
        for i in range(N):
            A, B = rings[i], rings[(i + 1) % len(rings)]; u2 = run[i + 1] if i + 1 < len(run) else run[i] + (P[0] - P[-1]).length
            for j in range(seg):
                f = b.faces.new((A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j]))
                for l, (u, v) in zip(f.loops, ((run[i], j), (run[i], j + 1), (u2, j + 1), (u2, j))): l[luv].uv = (u, v / seg * 6.283185 * R)
        if cap and not closed: b.faces.new(list(reversed(rings[0]))); b.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return self.add(b, mat, xf(at, rot), uv="kept", **k)

    def bolt(self, at, rot=(0, 0, 0), r=.004, mat="Steel"):
        return self.lathe([(0, .0026), (r * .55, .0025), (r * .9, .0016), (r, .0004), (r, 0)], mat, at, rot, 14)

    def mesh(self, obj, mat, m=None, **k):
        """Takes over an ordinary object, such as a simulated cloth, with the UVs it has."""
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg)); me.transform(obj.matrix_world)
        b = bmesh.new(); b.from_mesh(me); bpy.data.meshes.remove(me)
        luv = b.loops.layers.uv.active
        if luv and luv.name != "UV":
            n = b.loops.layers.uv.new("UV"); luv = b.loops.layers.uv[0]
            for f in b.faces:
                for l in f.loops: l[n].uv = l[luv].uv
        return self.add(b, mat, m, uv="kept", **k)

    # ---- collision
    def hull(self, size, at=(0, 0, 0), rot=(0, 0, 0)):
        self.hulls.append((size, xf(at, rot))); return self

    # ---- finish
    def done(self, collide="hull", ao=.10, sharp=50):
        """collide: hull (one convex), boxes (what hull() added) or mesh (the engine uses the triangles)."""
        me = bpy.data.meshes.new(self.name); b = self.bm
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
        b.normal_update()
        for e in b.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp))
        b.verts.ensure_lookup_table()
        tree = bvhtree.BVHTree.FromBMesh(b); dirt = {}
        rays = [Vector((math.cos(a) * s, math.sin(a) * s, c)) for c, s, a in [(math.sqrt(1 - u), math.sqrt(u), 2.39996 * i) for i, u in [(i, (i + .5) / 14) for i in range(14)]]]
        if ao and len(b.verts) < 120000:
            for v in b.verts:
                n = v.normal
                if n.length < .1: continue
                q = Vector((0, 0, 1)).rotation_difference(n); o = v.co + n * 4e-4
                dirt[v.index] = sum(1 - (h[3] / ao) for h in [tree.ray_cast(o, q @ d, ao) for d in rays] if h[0] is not None) / len(rays)
        col = b.loops.layers.color.new("Col"); fw, fp = b.faces.layers.float["wear"], b.faces.layers.float["part"]
        for f in b.faces:
            for l in f.loops: l[col] = (f[fw], min(1, dirt.get(l.vert.index, 0) * 1.5), f[fp], 1)
        b.to_mesh(me); tris = sum(len(f.verts) - 2 for f in b.faces); b.free()
        o = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(o)
        for m in self.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        mod = o.modifiers.new("N", "WEIGHTED_NORMAL"); mod.keep_sharp = True; mod.weight = 60
        export(o, self.hulls if collide == "boxes" else None, collide)
        print(f"  {self.name}: {tris} tris, {self.mats}")
        return o


def export(o, boxes, collide):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); extra = []
    if boxes:
        for i, (size, m) in enumerate(boxes):
            b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=m @ Matrix.Diagonal((*size, 1)))
            extra.append(b)
    elif collide == "hull":
        b = bmesh.new(); b.from_mesh(o.data); r = bmesh.ops.convex_hull(b, input=b.verts, use_existing_faces=False)
        bmesh.ops.delete(b, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert) and g.is_valid}), context="VERTS")
        hull = bpy.data.meshes.new("h"); bmesh.ops.delete(b, geom=[f for f in b.faces if f not in set(r["geom"])], context="FACES") if False else None
        v = [x.co.copy() for x in b.verts]; b.free()
        # Few corners: the physics engine wants simple hulls.
        d = max((max(c[i] for c in v) - min(c[i] for c in v)) for i in range(3)) * .045; keep = []
        for c in v:
            if all((c - k).length > d for k in keep): keep.append(c)
        b = bmesh.new(); [b.verts.new(c) for c in keep]; r = bmesh.ops.convex_hull(b, input=b.verts)
        bmesh.ops.delete(b, geom=[x for x in b.verts if not x.link_faces], context="VERTS"); extra.append(b)
    for i, b in enumerate(extra):
        me = bpy.data.meshes.new("c"); b.to_mesh(me); b.free(); c = bpy.data.objects.new(f"UCX_{o.name}_{i:02d}", me)
        bpy.context.collection.objects.link(c); c.select_set(True); extra[i] = c
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, o.name + ".fbx"), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True, use_triangles=True, mesh_smooth_type="FACE",
                             colors_type="LINEAR", axis_forward="-Z", axis_up="Y", global_scale=1.0, apply_unit_scale=True, bake_space_transform=False, add_leaf_bones=False, use_tspace=False)
    for c in extra: bpy.data.objects.remove(c)
    o.hide_set(True)


def put(mesh, at, yaw=0.0, kind="Static", rot=None, **props):
    """Says where a mesh goes in the room and what it does there."""
    PLACED.append(dict(mesh=mesh, at=[round(v, 4) for v in at], rot=list(rot) if rot else [0, 0, yaw], kind=kind, **props))


# ---------------------------------------------------------------- cloth

def grid(name, w, h, step, fn=lambda u, v: (u, v, 0)):
    """A cloth pattern w x h metres. UVs are the flat pattern, so the weave follows the folds."""
    nx, ny = max(2, round(w / step)), max(2, round(h / step)); me = bpy.data.meshes.new(name); V, F = [], []
    for j in range(ny + 1):
        for i in range(nx + 1): V.append(fn(w * i / nx, h * j / ny))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    me.from_pydata(V, [], F); uv = me.uv_layers.new(name="UV")
    for p in me.polygons:
        for l in p.loop_indices: k = me.loops[l].vertex_index; uv.data[l].uv = (w * (k % (nx + 1)) / nx, h * (k // (nx + 1)) / ny)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o["nx"], o["ny"] = nx, ny
    return o


def cushion(name, w, d, h, step=.017, r=.045, bulge=0.0):
    """A boxed cushion: top, bottom and a side band meeting at two seams, ready to be blown up."""
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((w, d, h, 1)))
    vertical = [e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > h * .5]
    bmesh.ops.bevel(b, geom=vertical, offset=r, segments=5, profile=.5, affect="EDGES")
    for ax, L in ((0, w), (1, d), (2, h)):
        n = max(2, round(L / step))
        for i in range(1, n):
            p = [0, 0, 0]; q = [0, 0, 0]; p[ax] = -L / 2 + L * i / n; q[ax] = 1
            bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=q, dist=1e-5)
    luv = b.loops.layers.uv.new("UV"); b.normal_update()
    for f in b.faces:
        n = [abs(c) for c in f.normal]; a = n.index(max(n)); i, j = [(1, 2), (0, 2), (0, 1)][a]
        for l in f.loops: l[luv].uv = (l.vert.co[i], l.vert.co[j])
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new(name); seam = [v.index for v in b.verts if abs(abs(v.co.z) - h / 2) < 1e-4 and any(abs(f.normal.z) < .5 for f in v.link_faces)]
    b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    g = o.vertex_groups.new(name="seam"); g.add(seam, 1.0, "REPLACE")
    return o


def pillow(name, w, h, step=.014):
    """Two squares sewn along the edge."""
    b = bmesh.new(); nx, ny = round(w / step), round(h / step); luv = b.loops.layers.uv.new("UV"); V = {}
    for s in (0, 1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                edge = i in (0, nx) or j in (0, ny)
                if s and edge: V[s, i, j] = V[0, i, j]; continue
                V[s, i, j] = b.verts.new((w * (i / nx - .5), h * (j / ny - .5), 0 if edge else (.012 if s else -.012)))
    for s in (0, 1):
        for j in range(ny):
            for i in range(nx):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q if s else q[::-1]; f = b.faces.new([V[s, a, c] for a, c in q])
                for l, (a, c) in zip(f.loops, q): l[luv].uv = (w * a / nx + s * .37, h * c / ny)
    b.verts.index_update(); seam = sorted({V[0, i, j].index for i in range(nx + 1) for j in range(ny + 1) if i in (0, nx) or j in (0, ny)})
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.vertex_groups.new(name="seam").add(seam, 1.0, "REPLACE"); return o


def solid(o, thickness=.004, friction=12):
    m = o.modifiers.new("Hit", "COLLISION"); o.collision.thickness_outer = thickness; o.collision.cloth_friction = friction
    return o


def block(size, at, rot=(0, 0, 0), bev=.01):
    """Something for cloth to fall on. Not part of the kit."""
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((*size, 1)))
    if bev: bmesh.ops.bevel(b, geom=b.edges[:], offset=bev, segments=3, profile=.5, affect="EDGES")
    b.transform(xf(at, rot)); me = bpy.data.meshes.new("solid"); b.to_mesh(me); b.free(); o = bpy.data.objects.new("solid", me); bpy.context.collection.objects.link(o)
    return solid(o)


def simulate(o, frames, pin=None, pressure=0.0, shrink=0.0, seam_shrink=0.0, stiff=15, bend=.5, mass=.3, gravity=1.0, selfhit=False, quality=8, gap=.004, air=1.0):
    c = o.modifiers.new("Cloth", "CLOTH"); s = c.settings; s.quality, s.mass, s.air_damping = quality, mass, air
    s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * .4; s.bending_stiffness = bend; s.effector_weights.gravity = gravity
    s.tension_damping = s.compression_damping = 8; s.bending_damping = 1
    if pin: s.vertex_group_mass = pin
    if pressure: s.use_pressure, s.uniform_pressure_force = True, pressure
    s.shrink_min = shrink
    if seam_shrink: s.vertex_group_shrink, s.shrink_max = "seam", seam_shrink
    k = c.collision_settings; k.use_collision, k.distance_min, k.use_self_collision, k.self_distance_min, k.collision_quality = True, gap, selfhit, gap, 3
    c.point_cache.frame_start, c.point_cache.frame_end = 1, frames
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear(); o.data = me; sc.frame_set(1)
    return o


def smooth(o, levels=1):
    if not levels: return o
    o.modifiers.new("Sub", "SUBSURF").levels = levels; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    return o


def thicken(o, t):
    m = o.modifiers.new("T", "SOLIDIFY"); m.thickness, m.offset = t, 0; m.use_rim = True
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    return o


def seam_loops(o):
    """The seam vertices as ordered closed loops, for piping."""
    g = o.vertex_groups["seam"].index; on = {v.index for v in o.data.vertices if any(q.group == g and q.weight > .5 for q in v.groups)}; link = {}
    for e in o.data.edges:
        a, b = e.vertices
        if a in on and b in on: link.setdefault(a, []).append(b); link.setdefault(b, []).append(a)
    loops, seen = [], set()
    for s in on:
        if s in seen or s not in link: continue
        loop, cur, prev = [s], s, None; seen.add(s)
        while True:
            n = [x for x in link[cur] if x != prev and x not in seen]
            if not n: break
            prev, cur = cur, n[0]; seen.add(cur); loop.append(cur)
        loops.append([o.matrix_world @ o.data.vertices[i].co for i in loop])
    return loops


# ---------------------------------------------------------------- breakage

def shatter(src, n, seed=1, thin=False):
    """Splits a closed object into n pieces: each keeps what is nearest its own seed point. Broken faces get a Fracture slot."""
    r = random.Random(seed); V = [v.co.copy() for v in src.data.vertices]; seeds = []
    while len(seeds) < n:
        c = r.choice(V) + Vector([r.gauss(0, .004) for _ in range(3)])
        if all((c - s).length > .016 for s in seeds) or r.random() < .02: seeds.append(c)
    names = []
    for i, s in enumerate(seeds):
        b = bmesh.new(); b.from_mesh(src.data); frac = len(src.data.materials)
        for j, t in enumerate(seeds):
            if i == j or not b.faces: continue
            q = (t - s).normalized(); tilt = Vector([r.gauss(0, .10) for _ in range(3)]); q = (q + tilt).normalized()
            cut = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(s + t) / 2, plane_no=q, clear_outer=True, dist=1e-6)
            edges = [g for g in cut["geom_cut"] if isinstance(g, bmesh.types.BMEdge) and g.is_valid and g.is_boundary]
            if edges:
                new = bmesh.ops.holes_fill(b, edges=edges, sides=0)["faces"] if not thin else bmesh.ops.triangle_fill(b, use_beauty=True, edges=edges)["geom"]
                for f in new:
                    if isinstance(f, bmesh.types.BMFace): f.material_index, f.smooth = frac, False
        if len(b.verts) < 4 or (b.calc_volume() if b.faces else 0) == 0: b.free(); continue
        c = sum((v.co for v in b.verts), Vector()) / len(b.verts); bmesh.ops.translate(b, verts=b.verts, vec=-c)
        me = bpy.data.meshes.new("x"); b.to_mesh(me); b.free(); name = f"{src.name}_S{len(names):02d}"; o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        for m in list(src.data.materials) + [bpy.data.materials.get("Fracture") or bpy.data.materials.new("Fracture")]: me.materials.append(m)
        export(o, None, "hull"); names.append(dict(mesh=name, at=[round(v, 5) for v in c]))
    print(f"  {src.name}: {len(names)} shards"); return names


# ---------------------------------------------------------------- more shapes

def loft(self, loops, mat, cap=(True, True), wear=(), at=(0, 0, 0), rot=(0, 0, 0), m=None, **k):
    """Skins between loops of equal length (lists of 3D points). wear: indices of worn bands."""
    b = bmesh.new(); R = [[b.verts.new(p) for p in l] for l in loops]; n, worn = len(R[0]), []
    for i in range(len(R) - 1):
        for j in range(n):
            f = b.faces.new((R[i][j], R[i][(j + 1) % n], R[i + 1][(j + 1) % n], R[i + 1][j]))
            if i in wear: worn.append(f)
    if cap[0]: b.faces.new(R[0][::-1])
    if cap[1]: b.faces.new(R[-1])
    if cap[0] and cap[1]: bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return self.add(b, mat, m or xf(at, rot), wear=worn, **k)


def ply(self, w, d, t, mat, bend, k=.30, n=18, at=(0, 0, 0), rot=(0, 0, 0), edge="PlyEdge", **kw):
    """A pressed plywood shell: a rounded square bent by bend(x, y) -> z, with the plies showing at the edge."""
    b = bmesh.new(); T, B = [], []
    for s, V in ((1, T), (-1, B)):
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = 2 * i / n - 1, 2 * j / n - 1; x, y = u * math.sqrt(1 - k * v * v) * w / 2, v * math.sqrt(1 - k * u * u) * d / 2
                rim = max(abs(u), abs(v)); V.append(b.verts.new((x, y, bend(x, y) + s * (t / 2 - (.0012 if rim > .999 else 0)))))
    a = lambda i, j: j * (n + 1) + i
    for j in range(n):
        for i in range(n):
            q = [a(i, j), a(i + 1, j), a(i + 1, j + 1), a(i, j + 1)]; b.faces.new([T[c] for c in q]); b.faces.new([B[c] for c in q[::-1]])
    self.add(b, mat, xf(at, rot), **kw)
    b = bmesh.new(); ring = [a(i, 0) for i in range(n)] + [a(n, j) for j in range(n)] + [a(i, n) for i in range(n, 0, -1)] + [a(0, j) for j in range(n, 0, -1)]
    P = lambda c, s: ((lambda u, v: (u * math.sqrt(1 - k * v * v) * w / 2, v * math.sqrt(1 - k * u * u) * d / 2))(2 * (c % (n + 1)) / n - 1, 2 * (c // (n + 1)) / n - 1), s)
    L = []
    for s in (-1, 1):
        row = []
        for c in ring: (x, y), _ = P(c, s); row.append(b.verts.new((x, y, bend(x, y) + s * (t / 2 - .0012))))
        L.append(row)
    for i in range(len(ring)): j = (i + 1) % len(ring); b.faces.new((L[0][i], L[0][j], L[1][j], L[1][i]))
    return self.add(b, edge, xf(at, rot))


Asset.loft, Asset.ply = loft, ply


def flat(outline, z): return [(x, y, z) for x, y in outline]
