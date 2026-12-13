"""Work trousers, cut like real ones: each leg is one sheet of cloth from the inseam round to the inseam, and the two
halves meet along the front and back rise."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from tailor import *
CELL, BEND, LONG, STIFF, SOFT, HEMPIN = (float(x) for x in os.environ.get("TR", "0.007,10,1.07,18,.35,.5").split(",")); TAG = os.environ.get("TAG", "")
WAIST, CROTCH, HEM = 1.035, 0.826, 0.040
reset(); body, head, rigs = import_body(); solid = solid_body(body, head); boots = boot_colliders()
# Cloth spans from belly to thigh at the front, so the body it falls on gets a straight line there instead of its hollows.
b = coords(solid); lv = np.linspace(.79, 1.02, 47); near_mid = np.abs(b[:, 0]) < .13
prof = np.array([b[near_mid & (np.abs(b[:, 2] - h) < .006), 1].min() for h in lv]); hp = [0]
for i in range(1, len(lv)):
    while len(hp) > 1 and (prof[hp[-1]] - prof[hp[-2]]) * (lv[i] - lv[hp[-2]]) >= (prof[i] - prof[hp[-2]]) * (lv[hp[-1]] - lv[hp[-2]]): hp.pop()
    hp.append(i)
line = np.interp(b[:, 2], lv[hp], prof[hp]); k = smoothstep(.12, .05, np.abs(b[:, 0])) * smoothstep(.80, .83, b[:, 2]) * smoothstep(1.02, .99, b[:, 2]) * (b[:, 1] < -.06)
b[:, 1] = np.where(k > 0, np.minimum(b[:, 1], b[:, 1] * (1 - k) + line * k), b[:, 1]); set_coords(solid, b)
T = tree_of(solid)


def ray(o, d):
    h, *_ = T.ray_cast(Vector(o), Vector(d)); return None if h is None else np.array(h)


def arc(p, n, closed=False):
    if closed: p = np.vstack([p, p[:1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, d[-1], n)
    return np.column_stack([np.interp(t, d, p[:, k]) for k in range(p.shape[1])])


def hull(p):
    """Convex outline, so cloth spans hollows instead of following muscle."""
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    def half(q):
        h = []
        for r in q:
            while len(h) > 1 and np.cross(h[-1] - h[-2], r - h[-2]) <= 0: h.pop()
            h.append(r)
        return h
    a, b = half(p), half(p[::-1]); return np.array(a[:-1] + b[:-1])


N = 2 * int(0.50 / CELL / 2); rows = np.linspace(HEM, WAIST, int((WAIST - HEM) / CELL))
ease = lambda z: np.interp(z, [0, .30, .52, .75, .88, .96, 1.04], [.030, .027, .024, .019, .014, .010, .007])
sheet = []
for z in rows:
    if z < CROTCH:
        zc = max(z, 0.27); cx = np.interp(zc, [.27, .52, .83], [.133, .121, .105]); cy = np.interp(zc, [.27, .52, .83], [0.012, -.018, -.028])
        th = np.linspace(0, 2 * np.pi, 120, endpoint=False); p = []
        for t in th:
            d = (math.cos(t), math.sin(t), 0); h = ray((cx, cy, zc), d)
            if h is not None: p.append(np.array([min(np.linalg.norm(h[:2] - (cx, cy)), .13) * d[0] + cx, min(np.linalg.norm(h[:2] - (cx, cy)), .16) * d[1] + cy]))
        p = hull(np.array(p)); m = p.mean(0); q = p - m; p = m + q * (1 + ease(z) / np.linalg.norm(q, axis=1)[:, None])
        p = arc(p, 400, True)[:-1]
        if z < 0.36:                                    # hem: an oval over the boot
            k = smoothstep(0.36, 0.10, z); ang = np.arctan2((p[:, 1] - m[1]), p[:, 0] - m[0])
            oval = np.column_stack([.146 + .071 * np.cos(ang), -.010 + .094 * np.sin(ang)]); p = p * (1 - k) + oval * k
        p[:, 0] = np.maximum(p[:, 0], 0.0045)
        i = np.argmin(p[:, 0] * 4 + np.abs(p[:, 1] - m[1])); p = np.roll(p, -i, axis=0); p = np.vstack([p, p[:1]])
        if p[len(p) // 4, 1] > p[3 * len(p) // 4, 1]: p = p[::-1]
        p = arc(p, N + 1)
    else:
        pts = []
        for t in np.linspace(-np.pi / 2, np.pi / 2, 100):
            d = (math.cos(t), math.sin(t), 0); h, *_ = T.ray_cast(Vector((d[0] * .5, -0.02 + d[1] * .5, z)), Vector((-d[0], -d[1], 0)), .5)
            if h is not None and abs(h.x) < .24: pts.append([h.x, h.y])
        p = np.array(pts); p = hull(np.vstack([p, p * [-1, 1]])); m = np.array([0, p[:, 1].mean()]); q = p - m; p = m + q * (1 + ease(z) / np.linalg.norm(q, axis=1)[:, None])
        p = arc(p, 600, True)[:-1]; p = p[p[:, 0] >= -1e-6]; p = p[np.argsort(np.arctan2(p[:, 1] - m[1], p[:, 0]))]
        dip = smoothstep(CROTCH + .13, CROTCH, z)       # the seat curves in under him towards the crotch
        yf = p[0, 1] * (1 - dip ** 2.2) + (-.030) * dip ** 2.2; yb = p[-1, 1] * (1 - dip ** 2.2) + (-.022) * dip ** 2.2
        p = np.vstack([[0, yf], [.02 + .02 * dip, yf * .55 + p[0, 1] * .45], p[6:-6], [.02 + .02 * dip, yb * .55 + p[-1, 1] * .45], [0, yb]]); p = arc(p, N + 1)
    tilt = 0.045 * smoothstep(0.30, 0.04, z) * (-(p[:, 1] + .01) / .094)      # the hem sits higher over the laces
    sheet.append(np.column_stack([p, z + tilt]))
sheet = np.array(sheet)
for _ in range(14):                                     # even out the cut between rows and along them
    s = sheet.copy(); s[1:-1] = (sheet[:-2] + 2 * sheet[1:-1] + sheet[2:]) / 4; s[:, 1:-1] = (s[:, :-2] + 2 * s[:, 1:-1] + s[:, 2:]) / 4
    up = rows >= CROTCH; s[up, 0, 0] = s[up, -1, 0] = 0; a = (s[~up, 0] + s[~up, -1]) / 2; s[~up, 0] = s[~up, -1] = a; sheet = s
J, I = sheet.shape[:2]
dz = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sheet, axis=0), axis=2).mean(1))]; dx = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sheet, axis=1), axis=2).mean(0))]
verts, faces, uvs = [], [], []
for sgn in (1, -1):
    k = len(verts); verts += [(sgn * p[0], p[1], p[2]) for r in sheet for p in r]
    for j in range(J - 1):
        for i in range(I - 1):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q if sgn > 0 else q[::-1]
            faces.append([k + a * I + b for a, b in q]); uvs += [((.02 if sgn > 0 else .53) + dx[b], dz[a]) for a, b in q]
me = bpy.data.meshes.new("Trousers"); me.from_pydata(verts, [], faces); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array(uvs, dtype=np.float32).ravel())
t = bpy.data.objects.new("Trousers", me); bpy.context.collection.objects.link(t)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
if (normals(t) * (coords(t) - [0, -.02, 0]))[:, :2].sum() < 0: t.data.flip_normals()
BT = tree_of(solid, *boots)
for _ in range(4): push_out(t, BT, 0.0085); smooth(t, 2, 0.5, keep=((coords(t)[:, 2] > .3) & (coords(t)[:, 2] < 1.0)).astype(float))
push_out(t, BT, 0.0075)
c = coords(t); z = c[:, 2]; print("trousers", len(c), c.min(0), c.max(0), "hem/waist edge verts", sum(1 for e in t.data.edges if e.is_loose))
# Extra cloth from the knee down, while the hem is held: the slack buckles into folds.
slack = np.interp(z, [0, .09, .13, .45, .60, .78, .86], [0, 0, 1, 1, .5, .25, 0])
hemz = HEM + 0.045 * (-(c[:, 1] + .01) / .094)
pin = np.maximum(np.maximum(smoothstep(0.985, 1.02, z), SOFT * smoothstep(0.50, 0.74, z)), HEMPIN * smoothstep(0.022, 0.010, z - hemz) * (z < .12))
seat = smoothstep(.115, .05, np.abs(c[:, 0])) * smoothstep(.775, .825, z)      # the rise seams are doubled and stiff
pin = np.maximum(pin, .9 * seat)
simulate(t, [solid, *boots], 70, slack=slack, grow=LONG - 1, pin=pin, gap=0.004, mass=0.45, stiff=STIFF, bend=BEND, quality=10)
smooth(t, 3, 0.5, keep=seat); smooth(t, 1, 0.35); push_out(t, BT, 0.003)
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/trousers{TAG}.blend")
show(f"{WORK}/shots/tr{TAG}", [(t, (.16, .16, .17)), (body, (.5, .35, .28)), (head, (.5, .35, .28)), (boots[0], (.1, .065, .045)), (boots[1], (.1, .065, .045))], target=(0, 0, .55), views=((0.9, -3.0, .9), (-1.2, 2.8, .9)), samples=24, lens=75, size=(600, 1000))
