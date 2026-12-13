"""Lace-up combat boots, built on his feet. The left one is modelled, the right is its mirror image."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from tailor import *
TOP = 0.235
SOLE = 0.026      # thickness under the foot; the character stands this much higher in the game
reset(); body, head, rigs = import_body(); solid = solid_body(body, head)
print("solid", len(solid.data.vertices), coords(solid).max(0))

ankle, ball = np.array([0.140, -0.004]), np.array([0.166, -0.149])
fwd = (ball - ankle) / np.linalg.norm(ball - ankle); side = np.array([-fwd[1], fwd[0]])   # side points outwards for the left foot
if side[0] < 0: side = -side


def local(c):
    """(along the foot, toe positive; across, outside positive; height)"""
    d = c[:, :2] - ankle
    return d @ fwd, d @ side, c[:, 2]


def world(a, s, z):
    p = ankle + np.outer(np.atleast_1d(a), fwd) + np.outer(np.atleast_1d(s), side)
    return np.column_stack([p, np.broadcast_to(z, len(p))])


# Upper: swell the foot until the toes merge, then bring the skin back in, which leaves one smooth leather shape.
u = dup(solid, "BootUpper")
cut(u, (0, 0, TOP + 0.05), (0, 0, 1)); cut(u, (0.0, 0, 0), (-1, 0, 0)); biggest(u)
bm = bmesh.new(); bm.from_mesh(u.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(u.data); bm.free()
set_coords(u, coords(u) + normals(u) * 0.016); voxel(u, 0.0035); smooth(u, 14, 0.6)
set_coords(u, coords(u) - normals(u) * 0.0085); voxel(u, 0.003)
a, s, z = local(coords(u)); smooth(u, 260, 0.6, keep=smoothstep(0.10, 0.16, a) * smoothstep(0.000, 0.012, z)); smooth(u, 12, 0.5)
c = coords(u); a, s, z = local(c)
# Rounded, roomier toe box and a shaft that stands off the leg a little.
toe = smoothstep(0.12, 0.21, a); c[:, 2] += toe * smoothstep(0.0, 0.03, z) * 0.016
shaft = smoothstep(0.10, 0.22, z); n = normals(u); c += n * (shaft * 0.004)[:, None]; set_coords(u, c)
cut(u, (0, 0, TOP), (0, 0.10, 1)); cut(u, (0, 0, 0.001), (0, 0, -1)); biggest(u)
c = coords(u); a, s, z = local(c); L0, L1 = a.min(), a.max(); print("boot length", L1 - L0, "width", s.max() - s.min(), "verts", len(c))

# Outline of the sole, from the widest part of the upper at each step along the foot.
st = np.linspace(L0, L1, 90); lo, hi = [], []
low = z < 0.045
for x in st:
    k = low & (np.abs(a - x) < 0.004); lo.append(s[k].min() if k.any() else np.nan); hi.append(s[k].max() if k.any() else np.nan)
def tidy(v):
    v = np.array(v); ok = ~np.isnan(v); v = np.interp(st, st[ok], v[ok])
    for _ in range(6): v[1:-1] = (v[:-2] + 2 * v[1:-1] + v[2:]) / 4
    return v
lo, hi = tidy(lo), tidy(hi)
pts = np.vstack([np.column_stack([st, hi]), np.column_stack([st[::-1], lo[::-1]])])
d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([pts, pts[:1]]), axis=0), axis=1))]
t = np.linspace(0, d[-1], 161)[:-1]; ring = np.column_stack([np.interp(t, d, np.r_[pts[:, k], pts[0, k]]) for k in (0, 1)])
for _ in range(10): ring = (np.roll(ring, 1, 0) + 2 * ring + np.roll(ring, -1, 0)) / 4
tan = np.roll(ring, -1, 0) - np.roll(ring, 1, 0); out = np.column_stack([tan[:, 1], -tan[:, 0]]); out /= np.linalg.norm(out, axis=1)[:, None]
if ((ring - ring.mean(0)) * out).sum() < 0: out = -out


def spring(a): return smoothstep(0.10, 0.22, a) * 0.007      # the toe lifts off the ground slightly


def loft(name, levels, shape=None):
    """Closed ring of sections. levels = [(height, offset)]"""
    v, f = [], []; N = len(ring)
    for h, o in levels:
        r = ring + out * o
        v.append(world(r[:, 0], r[:, 1], h + spring(r[:, 0]) if shape is None else shape(r, h)))
    for j in range(len(levels) - 1):
        for i in range(N): f.append((j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i))
    f.append(tuple(range(N))[::-1]); k = (len(levels) - 1) * N; f.append(tuple(range(k, k + N)))
    me = bpy.data.meshes.new(name); me.from_pydata(np.vstack(v).tolist(), [], f); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return o


welt = loft("BootWelt", [(0.000, 0.0035), (0.0005, 0.0062), (0.0045, 0.0062), (0.0055, 0.005), (0.0055, -0.004)])
mid = loft("BootMidsole", [(-0.010, 0.0035), (-0.010, 0.0048), (-0.001, 0.0050), (0.0002, 0.0035)])
# Lugged outsole: a slab, a heel block, and tread blocks round the edge.
slab = loft("BootOutsole", [(-0.018, 0.0030), (-0.017, 0.0052), (-0.0105, 0.0052), (-0.0100, 0.0040)])
lugs = []
def block(a0, a1, s0, s1, z0, z1, r=0.0012):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
    v = np.array([[(-.5 <= 0) * 0, 0, 0]] * 8, dtype=float)
    cs = np.array([list(x.co) for x in o.data.vertices]) + 0.5
    aa = a0 + cs[:, 0] * (a1 - a0); ss = np.where(cs[:, 0] < .5, s0[0] + cs[:, 1] * (s0[1] - s0[0]), s1[0] + cs[:, 1] * (s1[1] - s1[0]))
    p = world(aa, ss, 0.0); p[:, 2] = z0 + cs[:, 2] * (z1 - z0) + spring(aa); set_coords(o, p)
    m = o.modifiers.new("b", "BEVEL"); m.width = r; m.segments = 2; apply(o); lugs.append(o)
edge = lambda x: (np.interp(x, st, lo) - 0.004, np.interp(x, st, hi) + 0.004)
x = L0 + 0.004
heel_end = L0 + 0.082
while x < L1 - 0.008:
    heel = x < heel_end; w = 0.0115; x1 = min(x + w, heel_end if heel else L1 - 0.004)
    if x1 - x > 0.004 and not (heel_end < x < heel_end + 0.028):
        e0, e1 = edge(x), edge(x1); g = 0.0035
        for fa, fb in ((0.0, 0.30), (0.36, 0.64), (0.70, 1.0)):
            block(x, x1 - g, (e0[0] + fa * (e0[1] - e0[0]), e0[0] + fb * (e0[1] - e0[0])), (e1[0] + fa * (e1[1] - e1[0]), e1[0] + fb * (e1[1] - e1[0])), -SOLE, -0.0175)
    x = x1 if x1 < heel_end or not heel else heel_end + 0.0281
active(lugs[0]); [o.select_set(True) for o in lugs]; bpy.ops.object.join(); tread = bpy.context.object; tread.name = "BootTread"

# Leather panels: raised layers with stitched edges, as steps in the surface.
m = u.modifiers.new("s", "SUBSURF"); m.levels = 1; apply(u)
c = coords(u); n = normals(u); a, s, z = local(c); print("upper verts", len(c))
mid_s = np.interp(a, st, (lo + hi) / 2)
# The opening follows a line up the instep and shin: (along, height) with the direction it faces.
G = np.array([(.128, .066), (.100, .083), (.076, .104), (.061, .130), (.055, .165), (.055, TOP)]); GN = np.array([(.35, .94), (.48, .88), (.75, .66), (.95, .3), (1, .04), (1, 0.0)])
gd = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=1))]; gt = np.linspace(0, gd[-1], 200)
gp = np.column_stack([np.interp(gt, gd, G[:, k]) for k in (0, 1)]); gn = np.column_stack([np.interp(gt, gd, GN[:, k]) for k in (0, 1)]); gn /= np.linalg.norm(gn, axis=1)[:, None]
WID = lambda t: np.interp(t, [0, .05, .10, gd[-1]], [.0115, .0165, .019, .023])
near = np.argmin((a[:, None] - gp[None, :, 0]) ** 2 + (z[:, None] - gp[None, :, 1]) ** 2, axis=1)
CEN = lambda t: np.interp(t, [0, .06, .12], [.003, .001, 0.0])
face_front = (n[:, :2] @ fwd) * gn[near, 0] + n[:, 2] * gn[near, 1]
end = smoothstep(0.004, 0.010, gt[near] + np.where(near == 0, -1, 0) * 1.0 + WID(0) * 0 )
open_ = smoothstep(0.0012, -0.0012, np.abs(s - CEN(gt[near])) - WID(gt[near])) * end * (face_front > 0.25)
cap = smoothstep(-0.0008, 0.0008, a - (L1 - 0.072 + 0.9 * (s - mid_s) ** 2 / 0.05))
counter = smoothstep(-0.0008, 0.0008, (L0 + 0.055 + (z - 0.03) * -0.35) - a) * smoothstep(0.0995, 0.098, z)
quarter = smoothstep(-0.0008, 0.0008, (0.088 - 0.35 * np.clip(0.06 - z, -0.02, 0.1)) - a) * smoothstep(0, 1, 1 - open_)
collar = smoothstep(-0.0008, 0.0008, z - (TOP - 0.030))
h = 0.0016 * cap + 0.0016 * counter + 0.0015 * quarter - 0.0024 * open_ + 0.0022 * collar * np.exp(-((z - TOP + 0.013) / 0.011) ** 2)
# Wear: flex creases across the vamp, slack leather round the ankle.
from mathutils import noise
nz = np.array([noise.noise(Vector(p) * 38) for p in c]); n2 = np.array([noise.noise(Vector((p[0] * 14, p[1] * 14, p[2] * 46)) + Vector((3, 1, 0))) for p in c])
for at, dep in ((.126, .0011), (.117, .0016), (.108, .0012), (.099, .0009)):
    h -= dep * np.exp(-((a - at - 0.005 * nz - 0.9 * (s - mid_s) ** 2) / 0.0021) ** 2) * smoothstep(0.018, 0.034, z) * (1 - open_)
h += 0.0034 * n2 * smoothstep(0.065, 0.10, z) * smoothstep(0.205, 0.15, z) * (1 - open_) + 0.0007 * nz
set_coords(u, c + n * h[:, None])
for nm, w in (("cap", cap), ("counter", counter), ("quarter", quarter), ("tongue", open_), ("collar", collar)): group(u, nm, w)

# Eyelets and laces, laid on the finished surface.
T = tree_of(u)
def on(t, off, lift):
    """Point on the boot at distance t up the opening, off to one side."""
    p = np.array([np.interp(t, gt, gp[:, k]) for k in (0, 1)]); d = np.array([np.interp(t, gt, gn[:, k]) for k in (0, 1)]); d /= np.linalg.norm(d)
    o = world(p[0] + d[0] * .12, CEN(t) + off, p[1] + d[1] * .12)[0]
    hit, nn, *_ = T.ray_cast(Vector(o), Vector((*(-fwd * d[0]), -d[1])))
    return None if hit is None else (hit + nn * lift, nn)
rows = np.linspace(0.012, gd[-1] - 0.012, 9); eye = {}
metal = []
for i, hgt in enumerate(rows):
    w = float(WID(hgt)) + 0.0065
    for sd in (-1, 1):
        r = on(hgt, sd * w, 0.0012)
        if r is None: print("miss", i, sd); continue
        eye[i, sd] = r
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0031, minor_radius=0.0010, major_segments=20, minor_segments=8, location=r[0], rotation=r[1].to_track_quat("Z", "Y").to_euler())
        metal.append(bpy.context.object)
active(metal[0]); [o.select_set(True) for o in metal]; bpy.ops.object.join(); eyelets = bpy.context.object; eyelets.name = "BootEyelets"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
curves = []
def lace(pa, pb, lift, r=0.00165):
    cu = bpy.data.curves.new("l", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3; sp = cu.splines.new("NURBS"); N = 9; sp.points.add(N - 1)
    for j in range(N):
        t = j / (N - 1); p = pa[0].lerp(pb[0], t); nn = pa[1].lerp(pb[1], t).normalized(); hit, hn, _, dd = T.find_nearest(p)
        if (p - hit).dot(hn) < r + 0.0006: p = hit + hn * (r + 0.0006)
        p = p + nn * lift * math.sin(math.pi * t); sp.points[j].co = (*p, 1)
    sp.use_endpoint_u = True; sp.order_u = 3; o = bpy.data.objects.new("l", cu); bpy.context.collection.objects.link(o); curves.append(o)
lace(eye[0, -1], eye[0, 1], 0.001)
for i in range(len(rows) - 1):
    if all(k in eye for k in ((i, -1), (i + 1, 1), (i, 1), (i + 1, -1))): lace(eye[i, -1], eye[i + 1, 1], 0.0012); lace(eye[i, 1], eye[i + 1, -1], 0.0046)
active(curves[0]); [o.select_set(True) for o in curves]; bpy.ops.object.convert(target="MESH"); bpy.ops.object.join(); laces = bpy.context.object; laces.name = "BootLaces"
m = u.modifiers.new("t", "SOLIDIFY"); m.thickness = 0.0028; m.offset = -1; apply(u)
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/boots.blend")
L, B, R = (.10, .065, .045), (.02, .02, .02), (.3, .28, .25)
show(f"{WORK}/shots/bt", [(u, L), (welt, (.12, .08, .05)), (mid, B), (slab, B), (tread, B), (eyelets, R), (laces, (.05, .045, .04)), (body, (.5, .35, .28))],
     target=(.155, -.06, .09), views=((1.0, -.75, .45), (-.45, -.95, .5), (.75, .85, .3)), lens=85, size=(900, 800), samples=32)
