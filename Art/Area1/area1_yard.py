"""Everything south of the chemist's, except what can be carried: the yard with its gallery and dock, the passage, the plaza with the metro stairs, and the city beyond.
Walls are modelled lying along x with their face at y = 0, and turned into place by put(); the rest is modelled where it lies."""
import bpy, bmesh
from area1_kit import *
import houses as H
from kit import rr, rect
from layout import YARD, GALLERY, GALLERY_H, DOCK, DOCK_Z, PASSAGE, PASSAGE_H, PLAZA, STAIRS, STAIR_N, STAIR_RISE, OPEN
Y0, Y1, YS, YN = YARD                                                        # x from, to; south and north wall
CX, CY = (Y0 + Y1) / 2, (YS + YN) / 2
GH = 3.6                                                                    # height of the ground floors; the bays of the upper floors stand on it
BRICK, PAINTED, MOSSY, BONE = "Area1ConcreteBrick", "Area1ConcreteBrickPaint", "Area1ConcreteMossy", "StreetWall"

# ---------------------------------------------------------------- helpers
def coat(x0, x1, z0, z1, keep, cell=.06, t=.02, slot=MOSSY, y0=0.0, curl=.006, seed=0, rim="StreetBreak"):
    """A skin of render or tiles on a wall, gone where keep(X, Z) < 0: cut along the line itself, with its broken edge."""
    nx, nz = max(2, round((x1 - x0) / cell)), max(2, round((z1 - z0) / cell)); xs, zs = np.linspace(x0, x1, nx + 1), np.linspace(z0, z1, nz + 1); X, Z = np.meshgrid(xs, zs, indexing="ij"); f = np.asarray(keep(X.ravel(), Z.ravel()), float).reshape(X.shape) + 1e-7
    V, F, I, at = [], [], [], {}; P2 = []
    def vert(key, x, z, v):
        if key not in at: at[key] = len(V); V.append((x, 0.0, z)); P2.append(v)
        return at[key]
    for i in range(nx):
        for j in range(nz):
            c = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); v = [f[p] for p in c]
            if max(v) <= 0: continue
            poly, cuts = [], []
            for n in range(4):
                p, q, a, b = c[n], c[(n + 1) % 4], v[n], v[(n + 1) % 4]
                if a > 0: poly.append(vert(p, xs[p[0]], zs[p[1]], a))
                if (a > 0) != (b > 0): u = a / (a - b); k_ = (min(p, q), max(p, q)); w = vert(k_, xs[p[0]] + (xs[q[0]] - xs[p[0]]) * u, zs[p[1]] + (zs[q[1]] - zs[p[1]]) * u, 0.0); poly.append(w); cuts.append((w, a > 0))
            if len(poly) < 3: continue
            F.append(tuple(poly[::-1])); I.append(0)
            if len(cuts) == 2: (a, out), (b, _) = cuts; F.append(("rim", a, b) if out else ("rim", b, a)); I.append(1)
    n0 = len(V); V = np.array(V); P2 = np.array(P2); N2 = noise(V, .5, 3, seed); V[:, 1] = y0 + t + N2 * t * .35 + curl * np.exp(-P2 / .05); B = V.copy(); B[:, 1] = y0 - .004; V = np.concatenate([V, B]); G = []
    for q in F: G.append((q[1], q[2], q[2] + n0, q[1] + n0) if q[0] == "rim" else q)
    o = obj("coat", V, G, (slot, rim), I); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS"); b.to_mesh(o.data); b.free(); return o

def outside(X, Z, r, pad=0.0): return np.maximum(np.maximum(r[0] - X, X - r[1]), np.maximum(r[2] - Z, Z - r[3])) - pad            # > 0 outside a rectangle x0, x1, z0, z1
def decay(seed, thr=.12, low=1.1, holes=(), pad=.0, big=1.3):
    """Where render still holds: lost in clouds, mostly near the ground and the top."""
    def f(X, Z):
        P = np.column_stack([X, Z]); v = thr + .30 + noise(P, big, 3, seed) * .9 + noise(P, .16, 2, seed + 1) * .10 - np.clip(1 - Z / low, 0, 1) * .42 - np.clip(1 - (GH - Z) / .5, 0, 1) * .15
        for r in holes: v = np.minimum(v, outside(X, Z, r, pad))
        return v
    return f
def stained(stains=(), height=.6, streak=.65, seed=3, foot=0.0):
    """grime() with the marks under things that leak: (x, z, width, strength)."""
    g = grime(height, streak, 0.0, seed, foot)
    def f(P, N, m, R, G):
        R, G = g(P, N, m, R, G)
        for x, z, w, s in stains: d = z - P[:, 2]; G = np.maximum(G, np.where(d > -.04, s * np.exp(-((P[:, 0] - x - noise(P, .5, 2, 5) * .08) / (w * (1 + d * .12))) ** 2) * np.clip(1.1 - d * .30, 0, 1) * (.75 + noise(P * (1, 1, .12), .09, 2, seed) * .9), 0))
        return R, np.clip(G, 0, 1)
    return f
def downpipe(a, x, z0=.25, z1=GH, y=.09, r=.055, slot="Area1MetalGrate", gap=None, shoe=True):
    """An iron rain pipe in lengths. gap: (from, to) where a length is missing."""
    runs = [(z0, z1)] if not gap else [(z0, gap[0]), (gap[1], z1)]
    for i, (p, q) in enumerate(runs):
        a.tube([(x, y, p), (x, y, q)], r, slot, seg=16)
        for z in np.arange(p + (1.1 if i == 0 else .1), q, 1.2): a.lathe([(r, 0), (r * 1.28, .006), (r * 1.28, .09), (r, .10)], slot, (x, y, z), seg=16); a.box((r * 3.2, .012, .035), (x, y + r * .2, z + .16), slot, bev=.002); [a.box((.012, y, .03), (x + s * r * 1.45, y / 2, z + .16), slot, bev=.002) for s in (-1, 1)]
    if shoe: a.tube([(x, y, z0 + .02), (x, y, z0 - .06), (x, y + .10, z0 - .15)], r, slot, seg=16, bend=.07)
def cables(a, pts, n=3, seed=0, r=.008, slot="StreetTrim", clip=.8):
    """A bunch of cables clipped along a wall."""
    q = random.Random(seed)
    for i in range(n):
        P = [];
        for (x, z), (x2, z2) in zip(pts, pts[1:]): L = math.hypot(x2 - x, z2 - z); m = max(2, int(L / .25)); P += [(x + (x2 - x) * t / m + q.gauss(0, .006), .012 + r + q.uniform(0, .008), z + (z2 - z) * t / m + i * r * 2.6 + q.gauss(0, .005)) for t in range(m)]
        P.append((pts[-1][0], .02, pts[-1][1] + i * r * 2.6)); a.tube(P, r, slot, seg=6)
def vent(a, x, z, w=.5, h=.35, slot="Area1MetalGalvanised", y=.02):
    a.sheet(rr(w + .06, h + .06, .01, 1), [rr(w, h, .008, 1)], .02, slot, at=(x, y + .02, z), rot=(90, 0, 0), bev=.003); a.box((w, .01, h), (x, y - .015, z), "Dark", bev=0)
    for i in range(int(h / .045)): a.box((w, .003, .045), (x, y + .006, z - h / 2 + .025 + i * .045), slot, bev=0, rot=(40, 0, 0))
def door(a, x, w=1.0, h=2.1, slot="Area1MetalGreen", y=-.07, hand=1, z=0.0):
    """A shut steel door in a frame: it will not open."""
    a.sheet(rect(-w / 2 - .06, 0, w / 2 + .06, h + .06), [rect(-w / 2, -.01, w / 2, h)], .11, "StreetFrame", at=(x, .012, z), rot=(90, 0, 0), bev=.004)
    a.box((w + .14, .012, h + .12), (x, y - .065, z + h / 2 + .02), "Dark", bev=0)
    o = cube((-w / 2 + .004, -.045, .012), (w / 2 - .004, 0, h - .004), slot, .12); V = k.verts(o); V[:, 1] += (V[:, 1] > -.01) * (noise(V, .7, 2, int(x * 7)) * .010 - .02 * np.exp(-((V[:, 0] - .1) ** 2 + (V[:, 2] - .55) ** 2) / .03)); k.setverts(o, V); a.ob(o, xf((x, y, z)))
    a.box((w - .10, .004, .26), (x, y + .004, z + .18), "Area1MetalGalvanised", bev=.001); [a.lathe([(.013, -.03), (.013, .06), (0, .062)], "Steel", (x - hand * (w / 2 - .005), y + .012, z + d), seg=10) for d in (.25, 1.05, 1.8)]
    a.lathe([(.027, 0), (.027, .008), (.012, .012), (.012, .05), (0, .05)], "Steel", (x + hand * (w / 2 - .09), y, z + 1.05), (-90, 0, 0), 16); a.tube([(x + hand * (w / 2 - .09), y + .045, z + 1.05), (x + hand * (w / 2 - .22), y + .048, z + 1.04)], .010, "Steel", seg=10); a.box((.05, .006, .16), (x + hand * (w / 2 - .09), y + .004, z + 1.02), "Steel", bev=.002)
def bricked(a, x, z, w, h, seed=0):
    """A window somebody walled up."""
    o = cube((-w / 2, -.12, -h / 2), (w / 2, -.055, h / 2), BRICK, .09); k.pit(o, .02, .12, 2, seed); a.ob(o, xf((x, 0, z))); s = cube((-w / 2 - .12, -.1, -.06), (w / 2 + .12, .07, .0), "StreetKerb", .08); k.pit(s, .02, .1, 2, seed); a.ob(s, xf((x, 0, z - h / 2))); l = cube((-w / 2 - .18, -.1, 0), (w / 2 + .18, .035, .17), "StreetWall", .1); k.pit(l, .012, .15, 2, seed + 1); a.ob(l, xf((x, 0, z + h / 2)))
PRINTS = [("SUMMER FAIR", "StreetSignRed", 0), ("ROOM TO LET", "StreetPlaneBlue", 2), ("HALDEN F.C.", "StreetSignGreen", 1), ("LIVE MUSIC", "HideYellow", 1), ("BOAT TRIPS", "StreetPlaneBlue", 0), ("PIANO LESSONS", "StreetSignRed", 2)]
def poster(a, x, z, w, h, seed, slot="StreetPaper", left=.5, y=.028):
    """What is left of something pasted on the wall: the print is in the paper, the big letters lie on it."""
    def f(X, Z): P = np.column_stack([X, Z]); return np.minimum(left - .5 + noise(P, .30, 3, seed) * 1.6 + noise(P, .05, 2, seed) * .18 + .25, -np.maximum(np.abs(X) - w / 2, np.abs(Z) - h / 2))
    word, ink, kind = PRINTS[seed % 6]; o = coat(-w / 2 - .02, w / 2 + .02, -h / 2 - .02, h / 2 + .02, f, .013, .002, slot, curl=.014, seed=seed, rim=slot); o.data.materials.append(k.mat(ink)); o.data.materials.append(k.mat("StreetFrame"))
    for q in o.data.polygons:
        if q.material_index: continue
        u, v = q.center.x / w, q.center.z / h; m = .5 - abs(u) < .05 or .5 - abs(v) < .04
        if kind == 0: q.material_index = 2 if not m and v > .20 else 3 if not m and -.28 < v < .16 and math.hypot(u * w, v * h + .05) < w * .30 and (v > -.08 or int((v + 1) * 40) % 2) else 0
        if kind == 1: q.material_index = 0 if m else 3 if math.hypot(u * w, (v - .12) * h) < w * .26 else 2
        if kind == 2: q.material_index = 2 if abs(v - .02) < .012 and not m else 3 if not m and -.36 < v < -.06 and int((v + 1) * 26) % 2 and u < .45 - .25 * (int((v + 1) * 13) % 3 == 0) else 0
    M = xf((x, y, z), (0, random.Random(seed).uniform(-2, 2), 0)); a.ob(o, M); lines = word.split(" ", 1) if kind else [word]; ls = []
    for n, t in enumerate(lines): size = min(.22, w * .84 / (len(t) * .47)); ls.append((t, size, (h * .5 * .62 if kind == 0 else (-h * .24 - n * size * .85) if kind == 1 else h * .30 - n * size * .85)))
    for t, size, zz in ls:
        zz = zz - size * .3 if kind == 0 else zz; cw = size * .47; cx = np.array([-(i + .5 - len(t) / 2) * cw for i in range(len(t))]); ok = np.min([f(cx + dx, np.full(len(t), zz + size * .35 + dz)) for dx in (-.03, 0, .03) for dz in (-.05, 0, .05)], 0) > .035
        e = len(a.bm.verts); H.text(a, t, size, (0, .0035, zz), (90, 0, 180), "StreetSignBone" if kind < 2 else "StreetFrame", .001, skip=tuple(i for i in range(len(t)) if not ok[i])); a.bm.verts.ensure_lookup_table(); bmesh.ops.transform(a.bm, matrix=M, verts=a.bm.verts[:][e:])
def band(a, L): o = cube((-L, -.2, GH - .16), (L, .10, GH + .05), "StreetWall"); bisect(o, .14, "xz"); k.pit(o, .014, .25, 3, int(L * 9), only=lambda V, N: V[:, 1] > .05); a.ob(o)
def pilaster(a, x, t=.12, z1=GH, w=.34): o = cube((x - w / 2, -.02, 0), (x + w / 2, t, z1), "StreetWall"); bisect(o, .09, "xz"); V = k.verts(o); e = np.clip(noise(V, .22, 3, int(x * 10) + 40) - .18, 0, 1) * (np.abs(V[:, 0] - x) > w / 2 - .02) * (V[:, 1] > t - .01); V[:, 1] -= e * .18; V[:, 0] -= np.sign(V[:, 0] - x) * e * .16; k.setverts(o, V); a.ob(o)
def base(a, x0, x1, holes=(), slot=BRICK, t=.2, seed=0, z1=GH - .02):
    o = cube((x0, -t, -.05), (x1, 0, z1), slot)
    for r in holes: boo(o, cube((r[0], -t - .1, r[2]), (r[1], .1, r[3]), slot))
    bisect(o, .13, "xz"); V = k.verts(o); inner = np.ones(len(V), bool)
    for r in holes: inner &= outside(V[:, 0], V[:, 2], r) > .01
    V[:, 1] += (V[:, 1] > -.01) * inner * noise(V, .5, 3, seed) * .016; k.setverts(o, V); a.ob(o)

# ---------------------------------------------------------------- the four sides, ground floor
def north(name, x0, x1, holes, deco, stains, seed, pil=()):
    """Seen from the yard, so its x runs the other way: local x = CXp - world x."""
    def make():
        a = Set("SM_Area1" + name); c = (x0 + x1) / 2; L = (x1 - x0) / 2; hs = [(c - r[1], c - r[0], r[2], r[3]) for r in holes]
        base(a, -L, L, hs, PAINTED, .13, seed); x0 < 10 and base(a, c - 13.0, L, hs[:1], PAINTED, .30, seed + 1); a.ob(coat(-L, L, 1.15, GH, decay(seed, .06, 1.9, hs, .10), .06, .02, MOSSY, seed=seed)); band(a, L)
        for x in pil: pilaster(a, c - x)
        deco(a, lambda x: c - x); a.finish("mesh", stained([(c - x, z, w, s) for x, z, w, s in stains], seed=seed), ao=.45)
    return make
def north_a(a, X):
    """The gate to the alley, the store room's barred window."""
    g = OPEN["gate"]; x0, x1, h = g[0] - g[2] / 2, g[0] + g[2] / 2, g[3]
    for x in (x0 - .05, x1 + .05): a.box((.10, .16, h + .1), (X(x), -.06, h / 2 + .05), "StreetRail", bev=.005)
    a.box((x1 - x0 + .3, .22, .18), (X(g[0]), -.04, h + .11), "StreetRust", bev=.006)
    w, hh, z, x = 1.3, .8, 2.0, X(15.9); a.sheet(rr(w + .14, hh + .14, .05, 3), [rr(w, hh, .04, 3)], .09, "StreetFrame", at=(x, .03, z), rot=(90, 0, 0), bev=.006); a.box((w, .01, hh), (x, -.06, z), "Area1GlassFrost", bev=0); a.box((w + .02, .02, hh + .02), (x, -.12, z), "Dark", bev=0)
    for i in range(10): a.tube([(x - w / 2 - .0 + .07 + i * .13, .07, z - hh / 2 - .10), (x - w / 2 + .07 + i * .13, .07, z + hh / 2 + .10)], .009, "StreetRust", seg=8)
    for d in (-.46, 0, .46): a.box((w + .16, .008, .035), (x, .07, z + d * .95), "StreetRust", bev=.002)
    o = cube((-w / 2 - .12, -.06, -.07), (w / 2 + .12, .08, .0), "StreetKerb", .08); k.pit(o, .02, .1, 2, 4); a.ob(o, xf((x, 0, z - hh / 2 - .07)))
    downpipe(a, X(13.35), gap=(1.5, 2.1)); H.cooler(a, X(18.2), 2.75, 3); vent(a, X(17.6), .55, .6, .3); cables(a, [(X(19.3), 3.2), (X(14.0), 3.2), (X(13.9), 1.2)], 4, 1); a.box((.42, .16, .62), (X(14.35), .08, 1.35), "Area1MetalGalvanised", bev=.008); a.box((.36, .012, .54), (X(14.35), .166, 1.36), "Area1MetalWhite", bev=.004); a.tube([(X(14.35), .05, 1.0), (X(14.35), .05, .0)], .02, "Conduit", seg=10)
    for i, (px, pz, pw, ph) in enumerate(((19.0, 1.55, .6, .84), (9.85, 1.6, .5, .7))): poster(a, X(px), pz, pw, ph, 11 + i, left=.62)
def north_b(a, X):
    """The chemist's back door, with the lamp bracket and everything that runs into a shop."""
    b = OPEN["back"]; h = b[3] + .15; x0, x1 = b[0] - b[2] / 2, b[0] + b[2] / 2
    for x in (x0 - .05, x1 + .05): a.box((.10, .15, h + .1), (X(x), -.055, h / 2 + .05), "StreetFrame", bev=.005)
    a.box((b[2] + .2, .15, .10), (X(b[0]), -.055, h + .05), "StreetFrame", bev=.005); o = cube((X(x1) - .1, -.13, -.05), (X(x0) + .1, .03, .15), "StreetKerb", .07); k.pit(o, .014, .12, 3, 7, only=lambda V, N: V[:, 1] > -.02); a.ob(o)
    o = cube((X(x1) - .35, -.12, h + .30), (X(x0) + .35, .75, h + .40), "StreetWall", .1); k.pit(o, .02, .2, 3, 9); a.ob(o)                                                                     # a little roof of concrete over the door
    [a.tube([(X(x), .70, h + .36), (X(x), .03, h + .75)], .012, "StreetRust", seg=8) for x in (x0 - .2, x1 + .2)]
    downpipe(a, X(28.9)); downpipe(a, X(24.7), .25, GH, gap=None); H.cooler(a, X(22.6), 2.55, 8); H.cooler(a, X(21.2), 2.6, 5, tilt=7); vent(a, X(20.3), 2.2, .45, .45); vent(a, X(23.5), .5, .5, .25)
    for i in range(3): a.lathe([(.0, .16), (.10, .16), (.11, .13), (.11, .0), (0, 0)], "Area1MetalGalvanised", (X(24.0 - i * .34), .12, .95), (0, 0, 0), 20); a.tube([(X(24.0 - i * .34), .12, .95), (X(24.0 - i * .34), .12, .05)], .018, "Copper" if i else "Conduit", seg=10); a.tube([(X(24.0 - i * .34), .12, 1.1), (X(24.0 - i * .34), .12, 1.5), (X(24.6), .06, 1.9)], .014, "Conduit", seg=8, bend=.08)
    cables(a, [(X(19.5), 3.2), (X(28.2), 3.2), (X(28.2), 1.6)], 4, 2); a.box((.5, .18, .8), (X(28.2), .09, 1.35), "Area1MetalGalvanised", bev=.008); a.box((.44, .012, .72), (X(28.2), .186, 1.36), "Area1MetalGreen", bev=.004); poster(a, X(21.9), 1.5, .6, .84, 23, left=.5)

def west(name, s, seed):
    """The back wall of the gallery. s: which half, 0 north, 1 south. Local x runs south, 0 in the middle of the half."""
    def make():
        a = Set("SM_Area1" + name); L = 5.1; W_ = 1.05
        D = [(-3.6, "d")] if s == 0 else [(-.2, "d"), (3.9, "d")]; B = [(-.95, "b")] if s == 0 else [(2.0, "b")]; hs = [(x - W_ / 2 - .06, x + W_ / 2 + .06, -.06, 2.2) for x, _ in D] + [(x - .7, x + .7, 1.0, 2.2) for x, _ in B]
        base(a, -L, L, hs, BRICK, .24, seed); a.ob(coat(-L, L, 0, GH, decay(seed, .16, 1.3, hs, .09), .06, .022, "Area1ConcretePeelGreen" if False else MOSSY, seed=seed)); band(a, L); pilaster(a, -L); pilaster(a, 0.0); pilaster(a, L)
        for i, (x, _) in enumerate(D): door(a, x, W_, 2.12, ("Area1MetalGreen", "Area1MetalWhite")[(i + s) % 2], -.10, 1 if i else -1); a.box((W_ + .5, .05, .16), (x, .0, 2.28), "StreetWall", bev=.006)
        for x, _ in B: bricked(a, x, 1.6, 1.4, 1.2, seed)
        z = 2.62; a.tube([(-L, .13, z), (L, .13, z)], .045, "HidePipePaint", seg=16); a.tube([(-L, .10, z - .15), (L, .10, z - .15)], .022, "Copper", seg=12)
        for x in np.arange(-L + .5, L, 1.25): a.box((.03, .19, .03), (x, .095, z - .07), "StreetRust", bev=.003); a.box((.03, .012, .30), (x, .006, z - .04), "StreetRust", bev=.002)
        for x in (-2.2, 2.8): a.lathe([(.045, -.06), (.062, -.05), (.062, .05), (.045, .06)], "HidePipePaint", (x, .13, z), (0, 90, 0), 18)
        cables(a, [(-L, 2.30), (L, 2.32)], 3, seed); poster(a, -2.2 if s == 0 else -2.6, 1.5, .62, .88, 31 + s, left=.7); poster(a, -2.9 if s == 0 else -3.4, 1.45, .5, .7, 41 + s, left=.45)
        H.text(a, ("STAFF ONLY", "BOILER")[s], .13, (D[0][0], .030 - .10, 1.62), (90, 0, 180), "StreetSignBone", .003, skip=(2,) if s else (6,))
        a.finish("mesh", stained([(-2.2, z - .05, .16, .9), (2.8, z - .05, .22, 1.0), (.6, 3.4, .25, .7), (-4.6, 3.4, .3, .8)], .7, seed=seed), ao=.45)
    return make
def east(name, s, seed):
    """Behind the dock. Local x runs north. s: 0 the south half (cage, one goods door), 1 the north half (the other goods door, the steps)."""
    def make():
        a = Set("SM_Area1" + name); L = 5.1; X = lambda y: y - (YS + L + s * 10.2); gd = (-37.2, -33.6)[s]; w, h, zd = 2.4, 2.35, DOCK_Z; hs = [(X(gd) - w / 2, X(gd) + w / 2, zd - .02, zd + h)]
        base(a, -L, L, hs, PAINTED, .24, seed); a.ob(coat(-L, L, 2.2 if s else 1.0, GH, decay(seed, .02, 2.4, hs, .22), .06, .02, MOSSY, seed=seed)); band(a, L); pilaster(a, -L); pilaster(a, 0.0, w=.34) if abs(X(gd)) > 1.6 else None; pilaster(a, L)
        dents = ((-.5, .7, .4, .08), (.6, 1.3, .35, .06), (.1, .35, .5, .10)) if s else ((.4, .6, .6, .12),)
        H.shutter(a, 0, h, w - .04, -.10, dents, 0, seed, "StreetShutter", xf((X(gd), 0, zd))); [a.box((.09, .12, h), (X(gd) + d * (w / 2 + .02), -.05, zd + h / 2), "StreetFrame", bev=.005) for d in (-1, 1)]; a.box((w + .25, .30, .30), (X(gd), .10, zd + h + .13), "Area1MetalGalvanised", bev=.01); a.box((w - .05, .05, .07), (X(gd), -.085, zd + .04), "StreetFrame", bev=.006)
        for d in (-1, 1): a.box((.10, .05, 1.0), (X(gd) + d * (w / 2 + .14), .025, zd + .5), "HideYellow", bev=.008)
        a.box((w + .1, .01, h + .1), (X(gd), -.23, zd + h / 2), "Dark", bev=0); H.text(a, "12"[s], .55, (X(gd) + w / 2 + .62, .004, zd + 1.35), (90, 0, 180), "StreetSignBone", .004)
        if s: downpipe(a, X(-30.2)); cables(a, [(X(-35.4), 3.15), (X(-26), 3.15)], 4, 3); vent(a, X(-28.0), 1.4, .8, .5); door(a, X(-26.9), 1.0, 2.1, "Area1MetalWhite", .046, 1)
        else: cables(a, [(X(-45.6), 3.1), (X(-35.6), 3.1)], 3, 4); H.cooler(a, X(-44.4), 2.6, 6); downpipe(a, X(-43.5), gap=(1.9, 2.6)); poster(a, X(-40.6), 2.3, .62, .88, 51, left=.6)
        g = stained([(X(gd) - 1.3, 3.4, .3, .8), (X(-43.5), 1.9, .2, 1.0), (X(-29.2), 3.4, .25, .9)], .8, seed=seed, foot=DOCK_Z if not s else 0); leaf = lambda P: (P[:, 1] < -.03) & (np.abs(P[:, 0] - X(gd)) < w / 2)
        def paint(P, N, m, R, G): R, G = g(P, N, m, R, G); q = leaf(P); return np.where(q, np.clip(R * .25 + np.clip(.5 - (P[:, 2] - zd), 0, 1) * .5, 0, 1), R), np.where(q, G * .6, G)
        a.finish("mesh", paint, ao=.45)
    return make
def south(name, x0, x1, seed):
    """Left and right of the passage. Local x = world x - middle."""
    def make():
        a = Set("SM_Area1" + name); c = (x0 + x1) / 2; L = (x1 - x0) / 2; hs = [(PASSAGE[0] - c, PASSAGE[1] - c, -.1, PASSAGE_H)]; W_ = [(v - c - .75, v - c + .75, 1.15, 2.35) for v in ((13.6,) if x0 < 12 else (23.0, 26.6))]
        base(a, -L, L, hs + W_, PAINTED if x0 > 12 else BRICK, .22, seed); a.ob(coat(-L, L, 0, GH, decay(seed, .04 if x0 > 12 else .12, 1.6, hs + W_, .10), .06, .022, MOSSY, seed=seed)); band(a, L); [pilaster(a, v) for v in np.arange(-L, L + .1, 5.1) if outside(np.array([v]), np.array([1.0]), hs[0])[0] > .2]
        for i, r in enumerate(W_): bricked(a, (r[0] + r[1]) / 2, 1.75, 1.5, 1.2, seed + i) if i != 1 else (a.sheet(rr(1.5, 1.2, .05, 3), [rr(1.36, 1.06, .04, 3)], .08, "StreetFrame", at=((r[0] + r[1]) / 2, -.02, 1.75), rot=(90, 0, 0), bev=.005), a.box((1.4, .01, 1.1), ((r[0] + r[1]) / 2, -.07, 1.75), "StreetGlass", bev=0), a.box((1.5, .01, 1.2), ((r[0] + r[1]) / 2, -.18, 1.75), "Dark", bev=0), [a.tube([((r[0] + r[1]) / 2 - .6 + j * .15, .03, 1.1), ((r[0] + r[1]) / 2 - .6 + j * .15, .03, 2.4)], .009, "StreetRust", seg=8) for j in range(9)])
        # the stone edge of the passage, worn by everything that ever turned in here
        for sx in (PASSAGE[0], PASSAGE[1]):
            if not x0 < sx < x1: continue
            d = -1 if sx < 18.5 else 1
            for j in range(6): o = cube((min(0, d * (.42 if j % 2 else .28)), -.20, j * .49 + .004), (max(0, d * (.42 if j % 2 else .28)), .05, (j + 1) * .49 - .004), "StreetKerb", .07); V = k.verts(o); e = np.clip(1.2 - V[:, 2] / 1.6, 0, 1) * (np.abs(V[:, 0]) < .02) * (V[:, 1] > .0); V[:, 0] += d * e * .05; V[:, 1] -= e * .05; k.setverts(o, V); k.pit(o, .012, .16, 3, j + seed); a.ob(o, xf((sx - c, 0, 0)))
        ln = [(max(x0, PASSAGE[0] - .42), min(x1, PASSAGE[1] + .42))]
        o = cube((ln[0][0] - c, -.20, PASSAGE_H), (ln[0][1] - c, .06, PASSAGE_H + .34), "StreetKerb", .1); k.pit(o, .014, .2, 3, seed); a.ob(o)
        if x0 < 12: downpipe(a, 12.9 - c, gap=(2.2, 2.8)); door(a, 10.9 - c, 1.0, 2.1, "Area1MetalGreen", .05); cables(a, [(-L, 3.15), (L, 3.2)], 3, 6)
        else: downpipe(a, 21.1 - c); cables(a, [(-L, 3.2), (L, 3.1)], 4, 7); poster(a, 21.75 - c, 1.6, .6, .84, 61, left=.62); poster(a, 24.8 - c, 1.55, .6, .84, 63, left=.5); H.cooler(a, 28.4 - c, 2.5, 12)
        a.finish("mesh", stained([(12.9 - c, 2.2, .2, 1.0), (24.8 - c, 3.4, .5, .8), (PASSAGE[0] - c - .3, 3.0, .4, .7), (PASSAGE[1] - c + .5, 3.2, .3, .7)], .7, seed=seed), ao=.45)
    return make

# ---------------------------------------------------------------- the ground
PUDDLES = [(15.6, -31.6, 1.7, 1.0, .050), (23.9, -27.2, 1.5, .8, .045), (22.6, -35.7, 1.4, .9, .030), (17.2, -42.3, 1.9, 1.0, .050), (13.6, -35.8, 1.0, 1.6, .045), (24.2, -44.0, 1.8, .9, .050), (18.3, -49.6, .6, 1.5, .022), (14.2, -27.4, 1.5, .7, .045), (18.0, -36.6, .8, 1.2, .035)]
CHAN = 20.2                                                                    # the drain runs north to south here
APRON = (23.4, 25.7, -43.2, -29.2)
def yz(P):
    """Height of the cobbles."""
    P = np.asarray(P, float)[:, :2]; x, y = P[:, 0], P[:, 1]; z = noise(P, 3.2, 2, 21) * .020 + noise(P, .7, 2, 22) * .008 + noise(P, .17, 1, 23) * .004 - .008
    for px, py, rx, ry, d in PUDDLES: r = np.hypot((x - px) / rx, (y - py) / ry) * (1 + noise(P, 1.0, 3, 24) * .7); z -= d * (1 - step(.15, 1.2, r))
    z -= .014 * np.exp(-((x - CHAN) / .55) ** 2) * (y > YS)
    for wx in (Y0, Y1): z += .02 * np.exp(-(np.abs(x - wx) / .35) ** 2) * (y > YS)
    return np.clip(z, -.07, .022)
def cobbles(name, x0, x1, y0, y1, skip=()):
    def make():
        n, m = round((x1 - x0) / .085), round((y1 - y0) / .085); X, Y = np.meshgrid(np.linspace(x0, x1, n + 1), np.linspace(y0, y1, m + 1), indexing="ij"); P = np.column_stack([X.ravel(), Y.ravel()]); V = np.column_stack([P, yz(P)]); i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij"); i, j = i.ravel(), j.ravel(); w = m + 1
        F = np.column_stack([i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1]); c = V[F].mean(1); keep = (np.abs(c[:, 0] - CHAN) > .16) | (c[:, 1] > YN - .86) if y0 > YS - .1 else np.ones(len(c), bool)
        for r in skip: keep &= ~((c[:, 0] > r[0]) & (c[:, 0] < r[1]) & (c[:, 1] > r[2]) & (c[:, 1] < r[3]))
        F = F[keep]; yard = y0 > YS - .1; a = Set("SM_Area1" + name); a.ob(obj("g", V, F.tolist(), ("Area1ConcreteCobble",)), offset=False)
        def mud(X, Y):                                                                              # earth and moss that closed over the stones
            P = np.column_stack([X, Y]); side = np.minimum.reduce([X - Y0, Y1 - X, Y - YS, YN - Y]) if yard else np.minimum(X - x0, x1 - X); v = noise(P, 1.5, 3, 30) + noise(P, .16, 2, 34) * .20 + np.clip(.5 - side, 0, 1) * .5 - .46
            if yard: v = np.minimum(v, np.abs(X - CHAN) - .25)
            for r in skip: v = np.minimum(v, outside(X, Y, r, .02))
            return np.clip(v, -1, 1)
        o = coat(x0, x1, y0, y1, mud, .06, .009, "StreetMud", curl=-.006, seed=33, rim="StreetMud")
        if len(o.data.polygons): v = k.verts(o); k.setverts(o, np.column_stack([v[:, 0], v[:, 2], yz(v[:, [0, 2]]) + v[:, 1]])); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.reverse_faces(b, faces=b.faces); b.to_mesh(o.data); b.free(); a.ob(o, offset=False)
        def paint(P, N, m, R, G): z = P[:, 2]; return np.clip(noise(P, 1.2, 3, 31) * 1.2, 0, 1), np.clip(np.clip(-.016 - z, 0, 1) * 16 + np.clip(noise(P, 1.1, 4, 32) * 1.5, 0, .6), 0, 1)
        a.finish("mesh", paint, ao=0, sharp=180)
    return make
def drain():
    """The gutter across the yard with its iron grates; a few are missing and one lies beside it."""
    a = Set("SM_Area1YardDrain"); q = random.Random(3); y = YN - .9; i = 0; w = .30
    for s in (-1, 1): o = cube((CHAN + s * .15, YS + .02, -.22), (CHAN + s * .235, YN - .85, -.004), "StreetKerb"); bisect(o, .16, "y"); k.pit(o, .010, .2, 2, 5 + s); a.ob(o, offset=False)
    a.span((CHAN - .16, YS, -.24), (CHAN + .16, YN - .85, -.19), "StreetMud", bev=0); a.span((CHAN - .15, YS + .1, -.175), (CHAN + .15, YN - .9, -.17), "StreetPuddle", bev=0)
    while y > YS + .5:
        gone = i in (7, 21, 22) ; M = xf((CHAN, y - .25, -.026 + q.gauss(0, .002)), (q.gauss(0, .5), q.gauss(0, .8), q.gauss(0, .4))) if not gone else None
        if i == 7: M = xf((CHAN + .42, y - .3, .012), (0, 3, 24))
        if M:
            e = len(a.bm.verts); slots = [rect(-.115 + .0, -.205 + j * .0455, .115, -.205 + j * .0455 + .024) for j in range(10)]; a.sheet(rr(.285, .492, .006, 2), slots, .024, "Area1MetalGrate", bev=.0025, seg=1); a.bm.verts.ensure_lookup_table(); bmesh.ops.transform(a.bm, matrix=M, verts=a.bm.verts[:][e:])
        y -= .5; i += 1
    for x, y_ in ((13.4, -33.0), (24.6, -45.0)):
        z = float(yz([[x, y_]])[0]); a.sheet(rr(.42, .42, .02, 3), [rect(-.16, -.16 + j * .046, .16, -.16 + j * .046 + .025) for j in range(7)], .03, "Area1MetalGrate", at=(x, y_, z - .022), bev=.003, seg=1); a.span((x - .18, y_ - .18, z - .16), (x + .18, y_ + .18, z - .13), "Dark", bev=0)
    for j in range(30): x, yy = CHAN + q.gauss(0, .10), q.uniform(YS + .3, YN - 1); l = q.uniform(.04, .08); k.leaf(a, (x, yy, -.165 if q.random() < .4 else -.004), q.uniform(0, 6.28), l, l * .65, q.uniform(0, .3), "StreetLeaf", fold=q.uniform(-.4, .5))
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(R + .25, 0, 1), np.clip(G + noise(P, .4, 3, 4) * .8, 0, 1)), ao=.2)
def slabs(a, x0, x1, y0, y1, nx, ny, slot, seed, top=lambda x, y: .012, t=.16, crack=.5, tilt=.25, jitter=.004, gap=.012, skip=lambda x, y: False, lost=0.0):
    """A floor of slabs, some cracked through, none quite level."""
    q = random.Random(seed); px, py = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + .5) * px, y0 + (j + .5) * py
            if skip(x, y) or q.random() < lost: continue
            b = bmesh.new(); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((px - gap, py - gap, t, 1))); parts = [b]
            for c in range(q.choice((1, 1, 2, 3)) if q.random() < crack else 0):
                an, off, new = q.uniform(0, PI), q.uniform(-.25, .25) * min(px, py), []
                for p in parts:
                    for sg in (1, -1):
                        d = p.copy(); n = Vector((math.cos(an) * sg, math.sin(an) * sg, 0)); r = bmesh.ops.bisect_plane(d, geom=d.verts[:] + d.edges[:] + d.faces[:], plane_co=n * (off * sg - .0035), plane_no=n, clear_outer=True, dist=1e-5); es = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
                        if es: bmesh.ops.holes_fill(d, edges=es, sides=0)
                        if len(d.verts) > 5: new.append(d)
                parts = new
            for p in parts:
                bmesh.ops.bevel(p, geom=[e for e in p.edges if max(v.co.z for v in e.verts) > 0 and e.calc_length() > .02], offset=.007, segments=2, profile=.5, affect="EDGES", clamp_overlap=True); p.normal_update(); w = [f for f in p.faces if .1 < f.normal.z < .98]; lim = min(1, .9 / max(px, py))
                a.add(p, slot, xf((x, y, top(x, y) - t / 2 + q.gauss(0, jitter)), (q.gauss(0, tilt) * lim, q.gauss(0, tilt) * lim, q.gauss(0, .15))), wear=w)
def floor_paint(seed, edge=None):
    def f(P, N, m, R, G): return np.clip(R * .8 + np.clip(noise(P, .8, 4, seed) * 1.5 - .2, 0, .6), 0, 1), np.clip(G * .6 + np.clip(noise(P, 1.3, 4, seed + 1) * 1.7, 0, .75) + (edge(P) if edge else 0), 0, 1)
    return f
def apron():
    a = Set("SM_Area1YardApron"); x0, x1, y0, y1 = APRON; slabs(a, x0, x1, y0, y1, 1, 6, "Area1ConcreteDock", 5, lambda x, y: .024, .18, .9, .10, .003, .02); a.span((x0 + .03, y0 + .03, -.20), (x1, y1 - .03, -.06), "StreetMud", bev=0)
    k.rubble(a, 25.3, -42.0, .01, .3, 1.0, 14, (.02, .09), 4); a.finish("mesh", floor_paint(8, lambda P: np.clip(P[:, 0] - 25.0, 0, 1) * .9), ao=.2)
def gallery_floor():
    a = Set("SM_Area1GalleryFloor"); slabs(a, 9.15, 12.62, YS - .02, -27.0, 3, 15, "Area1ConcreteFloor", 9, lambda x, y: .025, .12, .35, .18, .003, .014); a.span((9.1, YS, -.15), (12.6, -27.03, -.07), "StreetMud", bev=0)
    a.finish("mesh", floor_paint(12, lambda P: np.clip(9.7 - P[:, 0], 0, 1) * 1.4 + np.clip(noise(P, 2.0, 3, 5), 0, 1) * .4), ao=.12)
def puddles():
    """Standing water, where the ground is low: one flat sheet each, cut off by the stones themselves."""
    a = Set("SM_Area1YardPuddles")
    for x, y, rx, ry, d in PUDDLES:
        if y < YS: continue
        z = -.008 - d * .42; n = 40; a.ob(obj("w", [(x, y, z)] + [(x + rx * 1.5 * math.cos(t), y + ry * 1.5 * math.sin(t), z) for t in np.arange(n) / n * 2 * PI], [(0, i + 1, (i + 1) % n + 1) for i in range(n)], ("StreetPuddle",)), offset=False)
    a.finish("none", ao=0)
def weeds(name, seed, n, spots, zf, tall=1.0, leaves=0, slot="StreetWeed"):
    """spots(q) -> (x, y, how tall there 0..1)"""
    def make():
        q = random.Random(seed); a = Set("SM_Area1" + name)
        for i in range(n):
            x, y, s = spots(q); d = float(noise([[x, y]], 1.6, 2, seed)[0])
            if d + q.uniform(-.08, .5) < 0 and s < .9: continue
            h = (.08 + .30 * max(0, d) + q.uniform(0, .16)) * s * tall; z = zf(x, y) - .015; k.tuft(a, (x, y, z), h, q.randint(6, 15), q.random(), spread=.04 + h * .10, w=.005 + h * .012)
            if q.random() < .18 * s: k.weed(a, (x, y, z), h * 1.9 + .12, q.random())
        for i in range(leaves): x, y, s = spots(q); l = q.uniform(.035, .085); k.leaf(a, (x + q.gauss(0, .25), y + q.gauss(0, .25), zf(x, y) + .006 + q.random() * .01), q.uniform(0, 6.28), l, l * q.uniform(.5, .8), q.uniform(-.05, .35), "StreetLeaf", fold=q.uniform(-.4, .5), tip=q.uniform(-.3, .5), wear=q.uniform(0, .5))
        a.finish("none", lambda P, N, m, R, G: (R, G * 0 + .15), ao=0, sharp=180, weld=1e-7)
    return make
yzf = lambda x, y: float(yz([[x, y]])[0])
def free_yard(x, y): return not any(b[1] - .05 < x < b[2] + .05 and b[3] - .05 < y < b[4] + .05 for b in BOXES)
import layout
BOXES = [b for b in layout.grey() if b[5] < .4 and b[6] > .5 and b[0] not in ("Yard floor",)]
def yard_spots(q):
    while True:
        c = q.random()
        if c < .30: x, y, s = Y0 + .05 + abs(q.gauss(0, .12)), q.uniform(YS, -27), .5
        elif c < .48: x, y, s = q.uniform(13.0, 28.3), YN - .03 - abs(q.gauss(0, .12)), 1.0
        elif c < .62: x, y, s = q.uniform(13, 29.5), YS + .06 + abs(q.gauss(0, .12)), 1.0
        elif c < .72: x, y, s = 12.65 + abs(q.gauss(0, .08)), q.uniform(YS, -27), .9
        elif c < .80: x, y, s = 25.5 - abs(q.gauss(0, .07)), q.uniform(-43, -31), .8
        else: x, y, s = q.uniform(Y0 + 3.6, Y1 - .5), q.uniform(YS + .3, YN - .3), .55
        if abs(x - 18.5) < 1.4 and y < YS + 1.0 or abs(x - 26.4) < .95 and y > YN - 1.2 or abs(x - 11.7) < 1.3 and y > YN - 1: continue
        if free_yard(x, y) and not (APRON[0] < x < APRON[1] - .3 and APRON[2] < y < APRON[3]): return x, y, s

# ---------------------------------------------------------------- the gallery
PILLARS = (-27.4, -31.4, -35.4, -39.4, -43.4)
def pillars():
    a = Set("SM_Area1GalleryPillars")
    for i, y in enumerate(PILLARS):
        o = cube((12.1, y - .25, -.05), (12.6, y + .25, GALLERY_H + .02), "StreetWall"); q = random.Random(i + 2)
        for _ in range((1, 3, 1, 2, 2)[i]):                                                        # corners knocked off, down to the steel
            sx, sy, z = q.choice((12.1, 12.6)), y + q.choice((-.25, .25)), q.uniform(.3, 2.3); c = chunk((.26, .26, q.uniform(.35, .9)), q.randrange(999), "StreetBreak", "StreetBreak", .10, .06); boo(o, c.copy() if False else turned(c, (sx, sy, z), (0, 0, 45)))
        bisect(o, .09, "xyz"); V = k.verts(o); V += 0; a.ob(o)
        for sx in (12.155, 12.545):
            for sy in (y - .195, y + .195): a.tube([(sx, sy, 0), (sx, sy, GALLERY_H)], .010, "StreetRust", seg=8)
        for z in np.arange(.15, 2.9, .22): a.tube([(12.15, y - .2, z), (12.55, y - .2, z), (12.55, y + .2, z), (12.15, y + .2, z)], .005, "StreetRust", seg=5, closed=True)
        a.ob(bisect(cube((12.06, y - .29, -.05), (12.64, y + .29, .12), "StreetKerb"), .12)); a.box((.42, .006, .10), (12.35, y - .252, 1.5), "StreetSignBone", bev=0) if False else None
    def paint(P, N, m, R, G): g = grime(.9, .8, 0, 4)(P, N, m, R, G); low = (P[:, 2] < 1.15) & (np.abs(N[:, 2]) < .5); return g
    a.finish("mesh", paint, ao=.35)
def turned(o, at, rot): return k.turn(o, at, rot)
def parapets():
    a = Set("SM_Area1GalleryParapets")
    for i, (y0, y1) in enumerate(((-35.15, -31.65), (-43.15, -39.65))):
        o = cube((12.2, y0, -.05), (12.5, y1, .86), "StreetWall"); bisect(o, .11, "yz"); k.pit(o, .010, .3, 3, i, only=lambda V, N: V[:, 2] > .1); a.ob(o)
        y = y0
        while y < y1 - .01:
            e = min(y + .88, y1); o = cube((12.17, y + .004, .86), (12.53, e - .004, .95), "StreetKerb", .07); V = k.verts(o); c = np.clip(noise(V + i, .15, 3, int(-y * 10)) - .16, 0, 1) * (V[:, 2] > .9); V[:, 2] -= c * .12; k.setverts(o, V); a.ob(o, xf((0, 0, 0))); y = e
    for x, y, yaw in ((12.51, -33.2, 90), (12.51, -41.0, 90)): e = len(a.bm.verts); poster(a, 0, 0, .5, .34, int(-y), left=.55, y=.002); a.bm.verts.ensure_lookup_table(); bmesh.ops.transform(a.bm, matrix=xf((x, y, .5), (0, 0, -90)), verts=a.bm.verts[:][e:])
    a.finish("mesh", grime(.45, .9, 0, 6), ao=.35)
def gallery_roof(name, y0, y1, hole, seed):
    """The slab over the gallery. Its edge has come off in places and the bars hang out."""
    def make():
        a = Set("SM_Area1" + name); q = random.Random(seed); E = [(9.15, y0)]; n = int((y1 - y0) / .22)
        edge = lambda y: 12.66 - max(0, float(noise([[0, y]], 1.3, 3, seed)[0]) - .10) * 1.5 * (0 if min(abs(y - p) for p in PILLARS) < .45 else 1)
        E += [(edge(y0 + (y1 - y0) * i / n), y0 + (y1 - y0) * i / n) for i in range(n + 1)] + [(9.15, y1)]; o = prism(E, GALLERY_H, GALLERY_H + .28, "z", "StreetBreak", wob=.022, seed=seed, fine=.07); b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); o.data.materials.append(k.mat("StreetWall"))
        for f in b.faces: f.material_index = 1 if abs(f.normal.z) > .9 else 0
        b.to_mesh(o.data); b.free()
        if hole: boo(o, prism(blob_outline(hole[0], hole[1], hole[2], hole[3], 34, .35, seed), GALLERY_H - .3, GALLERY_H + .6, "z", "StreetBreak", wob=.05, seed=seed))
        bisect(o, .17, "xy"); V = k.verts(o); low = V[:, 2] < GALLERY_H + .01; V[:, 2] += low * np.clip(noise(V, .7, 3, seed + 4) - .12, 0, 1) * .16; k.setverts(o, V); a.ob(o)
        for y in PILLARS:                                                                          # beams from the wall to the pillars, and along them
            if y0 <= y < y1 or abs(y - y1) < .01: o = cube((9.18, y - .14, 2.74), (12.56, y + .14, GALLERY_H + .02), "StreetWall"); bisect(o, .14, "xz"); k.pit(o, .014, .25, 3, int(-y), only=lambda V, N: V[:, 2] < 2.9); a.ob(o)
        o = cube((12.2, y0, 2.76), (12.5, y1, GALLERY_H + .02), "StreetWall"); boo(o, prism(blob_outline((y0 + y1) / 2 + 1.4, 2.72, .55, .14, 20, .4, seed), 12.0, 12.36, "x", "StreetBreak", wob=.02, seed=seed)); bisect(o, .14, "yz"); k.pit(o, .012, .25, 3, seed); a.ob(o)
        for i in range(int((y1 - y0) / .24)):
            y = y0 + .12 + i * .24; x = edge(y)
            if x < 12.60: a.rebar((x - .02, y, GALLERY_H + q.choice((.07, .20))), (1, q.uniform(-.4, .4), q.uniform(-.5, .1)), 12.75 - x + q.uniform(.0, .45), .007, .6, .6, q.random())
        if hole:
            for i in range(9): t = i / 9 * 2 * PI; p = (hole[0] + hole[2] * 1.0 * math.cos(t), hole[1] + hole[3] * 1.0 * math.sin(t), GALLERY_H + .13); a.rebar(p, (-math.cos(t), -math.sin(t), -.35), q.uniform(.25, .6), .007, .7, .5, i)
        for j in range(26): k.tuft(a, (q.uniform(9.4, 12.4), q.uniform(y0, y1), GALLERY_H + .27), q.uniform(.1, .3), 9, q.random())
        for y in [p for p in (-29.4, -33.4, -37.4, -41.4) if y0 < p < y1]: a.box((.10, 1.25, .06), (10.9, y, 2.91), "Area1MetalWhite", bev=.006); a.tube([(10.9, y - .58, 2.862), (10.9, y + .58 - (.5 if y < -40 else 0), 2.862)], .013, "HideDeadTube", seg=10); a.tube([(10.9, y + .6, 2.93), (10.9, y + 2.0, 2.93)], .009, "Conduit", seg=8)
        def paint(P, N, m, R, G): dn = N[:, 2] < -.5; drip = np.clip(noise(P, .9, 4, seed) * 1.8, 0, 1); return np.clip(R * .7 + np.clip(noise(P, .7, 4, seed + 3) * 1.6 - .2, 0, .7), 0, 1), np.clip(G * .7 + drip * np.where(dn, .8, .5) + (P[:, 0] > 12.4) * .35, 0, 1)
        a.finish("mesh", paint, ao=.4)
    return make
def rubbish():
    """What the wind brought into the corners of the gallery."""
    a = Set("SM_Area1GalleryRubbish"); q = random.Random(5)
    for cx, cy, n in ((9.55, -45.2, 34), (9.5, -27.5, 22), (12.0, -45.3, 16)):
        k.rubble(a, cx, cy, .02, .42, .40, n, (.02, .13), int(-cy))
        for i in range(16): x, y = cx + q.gauss(0, .3), cy + q.gauss(0, .3); g = k.grid("p", .21, .297, .035); V = k.verts(g); s = q.randrange(99); V[:, 2] = .03 + np.clip(noise(V, .16, 2, s) + .12, 0, 1) * q.choice((.02, .05, .09)); V[:, :2] -= (.105, .148); k.setverts(g, V); g.data.materials.append(k.mat("StreetPaper")); a.ob(k.thicken(g, .0009), xf((max(9.35, min(12.0, x)), max(YS + .15, y), q.uniform(0, .05)), (q.uniform(-20, 20), q.uniform(-20, 20), q.uniform(0, 360))), uv="kept")
        for i in range(60): x, y = max(9.25, cx + q.gauss(0, .5)), max(YS + .05, cy + q.gauss(0, .5)); l = q.uniform(.04, .09); k.leaf(a, (x, y, .03 + q.random() * .03), q.uniform(0, 6.28), l, l * .65, q.uniform(-.1, .4), "StreetLeaf", fold=q.uniform(-.4, .5), wear=q.uniform(0, .5))
    a.finish("none", ao=.2, sharp=60)

# ---------------------------------------------------------------- the dock
def dock():
    a = Set("SM_Area1Dock"); x0, x1, y0, y1 = DOCK; q = random.Random(2)
    o = cube((x0 + .05, y0 + .02, -.05), (x1, y1, DOCK_Z - .10), "Area1ConcreteDock"); bisect(o, .2, "yz"); k.pit(o, .010, .4, 3, 3, only=lambda V, N: V[:, 0] < x0 + .1); a.ob(o)
    o = cube((x0, y0, DOCK_Z - .14), (x1, y1, DOCK_Z), "Area1ConcreteDock"); boo(o, turned(chunk((.5, .5, .3), 4, "StreetBreak", "StreetBreak", .1, .07), (x0 - .10, -34.9, DOCK_Z + .02), (0, 0, 40))); bisect(o, .14, "xy"); V = k.verts(o); top = (V[:, 2] > DOCK_Z - .01); V[:, 2] += top * (noise(V, 1.2, 3, 5) * .010 - .004); k.setverts(o, V); a.ob(o)
    for (p, r) in ((y0, -35.3), (-34.5, y1)): a.box((.05, r - p, .012), (x0 + .023, (p + r) / 2, DOCK_Z + .003), "Area1MetalGrate", bev=.002); a.box((.010, r - p, .11), (x0 - .004, (p + r) / 2, DOCK_Z - .05), "Area1MetalGrate", bev=.002)          # the steel edge, gone where a lorry hit it
    a.tube([(x0 - .0, -35.3, DOCK_Z - .03), (x0 - .03, -35.05, DOCK_Z - .05), (x0 - .13, -34.8, DOCK_Z - .16)], .012, "Area1MetalGrate", seg=6)
    for y in (-32.4, -34.6, -36.0, -38.4): o = cube((x0 - .025, y - .13, .42), (x0 + .05, y + .13, .84), "Rubber", .045); k.pit(o, .012, .09, 2, int(-y)); a.ob(o); [a.bolt((x0 - .028, y + dy, dz), (0, -90, 0), .014, "StreetRust") for dy in (-.08, .08) for dz in (.5, .76)]
    for gd in (-37.2, -33.6): a.span((28.6, gd - 1.2, DOCK_Z - .002), (28.64, gd + 1.2, DOCK_Z + .006), "StreetMark", bev=0)
    n = 5
    for i in range(n):                                                                            # steps at the north end
        ya, yb, z = y1 + (4 - i) * .32, y1 + (5 - i) * .32, .2 * (i + 1); o = cube((27.2, y1 - .01, z - .2), (x1, yb, z), "Area1ConcreteDock"); bisect(o, .10, "xyz"); V = k.verts(o); e = np.clip(1 - np.hypot(V[:, 1] - yb, V[:, 2] - z) / .04, 0, 1); c = np.clip(noise(V, .12, 2, i) - .08, 0, 1); V[:, 2] -= e * (.008 + c * .07); V[:, 1] -= e * (.008 + c * .06); k.setverts(o, V); a.ob(o); a.box((2.1, .035, .006), (28.4, yb - .05, z + .001), "Rubber", bev=.002) if i != 2 else None
    L = lambda y: min(DOCK_Z, max(0, (y1 + 1.6 - y) / 1.6))
    for y in (y1 + 1.45, y1 + .75, y1 + .02): z = .2 * math.ceil(L(y) * 5 - .05); a.tube([(27.26, y, z - .02), (27.26, y, L(y) + .95)], .019, "StreetRail", seg=10); a.lathe([(.05, 0), (.05, .008), (.02, .012)], "StreetRail", (27.26, y, z), seg=12)
    for h, r in ((.95, .021), (.5, .014)): a.tube([(27.26, y1 + 1.62, h + .0), (27.26, y1 + 1.45, h + .09), (27.26, y1, h + 1.0), (27.26, y1 - .25, h + 1.0)] if h > .9 else [(27.26, y1 + 1.45, h + .09), (27.26, y1 + .02, h + .99)], r, "StreetRail", seg=10, bend=.08)
    k.rubble(a, x0 + .35, -34.9, DOCK_Z, .25, .4, 10, (.02, .06), 8)
    def paint(P, N, m, R, G): g = grime(.5, .9, 0, 8)(P, N, m, R, G); edge = np.clip(1 - np.abs(P[:, 0] - x0) / .05, 0, 1) * np.clip(1 - np.abs(P[:, 2] - DOCK_Z) / .08, 0, 1); lane = sum(np.exp(-((P[:, 1] - gd) / .9) ** 2) for gd in (-37.2, -33.6)) * (N[:, 2] > .7); return np.clip(g[0] + edge * .7, 0, 1), np.clip(g[1] + lane * (.25 + noise(P, .5, 3, 3) * .6), 0, 1)
    a.finish("mesh", paint, ao=.4)
def dock_roof():
    """Corrugated sheets on brackets, three winters without care: holes, a sheet hanging."""
    a = Set("SM_Area1DockRoof"); x0, x1, y0, y1 = DOCK[0] - .6, DOCK[1], DOCK[2], DOCK[3]; Z = lambda x: 4.02 + (x - x0) * .055; sheets = [(y0 + i * 1.0, i) for i in range(12)]
    for y, i in sheets:
        if i == 8: continue
        keep = lambda X, Y, i=i: .50 + noise(np.column_stack([X, Y]), .5, 3, 60 + i) * 1.0 + noise(np.column_stack([X, Y]), .08, 2, i) * .12 - (.22 if i in (3, 7, 9) else 0) - np.clip(.4 - X, 0, 1) * .3
        o = coat(0, x1 - x0, 0, 1.06, keep, .028, .0012, "Area1MetalCorrugated", curl=.004, seed=i, rim="StreetRust"); V = k.verts(o); u, v, th = V[:, 0].copy(), V[:, 2].copy(), V[:, 1].copy(); dr = np.where(i == 9, np.clip(1.6 - u, 0, 2) ** 2 * .16, 0)
        k.setverts(o, np.column_stack([x0 + u, y + v, Z(x0 + u) + np.sin(v / .127 * 2 * PI) * .019 + th - dr + noise(np.column_stack([u, v]), 1.5, 2, i) * .012 + .003 * (i % 2)])); b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); up = sum(f.normal.z * f.calc_area() for f in b.faces)
        if up < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        back = b.copy(); b.to_mesh(o.data); b.free(); a.ob(o, offset=False); bmesh.ops.reverse_faces(back, faces=back.faces); bmesh.ops.translate(back, verts=back.verts, vec=(0, 0, -.0016)); a.ob(k.from_bm(back, "back", ("Area1MetalCorrugated", "StreetRust")), offset=False)
    for x in (x0 + .12, (x0 + x1) / 2, x1 - .15): a.box((.05, y1 - y0 + .1, .08), (x, (y0 + y1) / 2, Z(x) - .065), "StreetRust", bev=.004)
    for y in (y0 + .1, -39.0, -35.0, y1 - .1):
        a.tube([(x0 + .05, y, Z(x0) - .13), (x1, y, Z(x1) - .13)], .032, "StreetRail", seg=12); a.tube([(x0 + 1.2, y, Z(x0 + 1.2) - .15), (x1 - .02, y, 3.05)], .024, "StreetRail", seg=10); a.box((.02, .2, .26), (x1 - .012, y, 3.05), "StreetRust", bev=.003); a.box((.02, .2, .26), (x1 - .012, y, Z(x1) - .15), "StreetRust", bev=.003)
    a.tube([(x0 - .03, y0, Z(x0) - .05), (x0 - .03, y1 - 1.6, Z(x0) - .07), (x0 - .0, y1 - .5, Z(x0) - .32)], .05, "Area1MetalGalvanised", seg=10)
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(R + np.clip(noise(P, .6, 4, 4) * 1.6, 0, .9), 0, 1), np.clip(G * .6 + np.clip(noise(P, .9, 4, 8) * 1.6, 0, .7), 0, 1)), ao=.25)
def cage():
    """The fence round the best of what was delivered: crimped wire, 4 mm, every 5 cm."""
    a = Set("SM_Area1DockCage"); z0, h = DOCK_Z, 2.2; x0, x1, y0, y1 = DOCK[0] + .03, DOCK[1], -43.0, -39.0; q = random.Random(6)
    def panel(A, B, dent=None, bow=.0, gone=None, M=None):
        A, B = Vector((*A, 0)), Vector((*B, 0)); L = (B - A).length; d = (B - A) / L; n = Vector((-d.y, d.x, 0)); P = lambda u, v, w=0: A + d * u + n * (w + bow * math.sin(PI * u / L) * math.sin(PI * v / h) + (dent[3] * math.exp(-((u - dent[0]) ** 2 + (v - dent[1]) ** 2) / dent[2] ** 2) if dent else 0)) + Vector((0, 0, z0 + v))
        out = lambda u, v: gone and math.hypot((u - gone[0]) / gone[2], (v - gone[1]) / gone[3]) < 1 + .25 * math.sin(u * 40) * math.cos(v * 33)
        def wire(f, N):
            run = []
            for i in range(N + 1):
                if f(i) is None: len(run) > 1 and a.tube(run, .002, "Area1MetalGalvanised", seg=4, cap=False); run = []
                else: run.append(f(i))
            len(run) > 1 and a.tube(run, .002, "Area1MetalGalvanised", seg=4, cap=False)
        nu, nv = int((L - .08) / .05), int((h - .12) / .05)
        for i in range(nu + 1): u = .04 + i * (L - .08) / nu; wire(lambda j, u=u, i=i: None if out(u, .06 + j * .05) else P(u, .06 + j * .05, .0022 * (-1) ** (i + j)), nv)
        for j in range(nv + 1): v = .06 + j * .05; wire(lambda i, v=v, j=j: None if out(.04 + i * (L - .08) / nu, v) else P(.04 + i * (L - .08) / nu, v, -.0022 * (-1) ** (i + j)), nu)
        ang = math.degrees(math.atan2(d.y, d.x))
        for v in (.045, h - .03): a.box((L, .035, .035), P(L / 2, v), "Area1MetalGreen", bev=.003, rot=(0, 0, ang))
        for u in [0.0, L] + ([L / 2] if L > 2.5 else []): a.box((.045, .045, h), P(u, h / 2) - n * (bow if u == L / 2 else 0), "Area1MetalGreen", bev=.004, rot=(0, 0, ang)); a.box((.12, .12, .008), P(u, .004), "Area1MetalGreen", bev=.002, rot=(0, 0, ang))
    panel((x0, y0), (x0, y1), dent=(2.7, 1.0, .45, .07)); panel((x0, y1), (26.5, y1)); panel((27.7, y1), (x1 - .03, y1)); panel((x0, y0), (x1 - .03, y0), gone=(2.8, 1.75, .35, .25))
    a.box((1.2, .05, .05), (27.1, y1, z0 + h - .025), "Area1MetalGreen", bev=.004); A, t = (27.68, y1 - .04), math.radians(-70); panel(A, (A[0] + 1.12 * math.cos(t), A[1] + 1.12 * math.sin(t)))                # its door stands open, inwards
    a.lathe([(0, .0), (.024, .0), (.024, .035), (0, .035)], "HideBrass", (26.47, y1 + .03, z0 + 1.05), (90, 0, 0), 12); a.tube([(26.47 - .014, y1 + .03, z0 + 1.07), (26.47 - .014, y1 + .03, z0 + 1.11), (26.47 + .014, y1 + .03, z0 + 1.11), (26.47 + .014, y1 + .03, z0 + 1.07)], .004, "Steel", seg=8, bend=.012)
    H.text(a, "KEEP LOCKED", .10, (26.04, y1 + .030, z0 + 1.62), (90, 0, 180), "StreetSignBone", .002); a.box((.72, .004, .20), (26.04, y1 + .026, z0 + 1.655), "Area1MetalSignNight", bev=.001)
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(R * .8 + np.clip(noise(P, .5, 3, 4) * 1.5, 0, .8), 0, 1), np.clip(noise(P, .6, 3, 5) * 1.3, 0, .8)), ao=0, sharp=60)

# ---------------------------------------------------------------- the passage
def passage(name, side):
    """One wall of it, from the yard to the shutter. Modelled where it lies."""
    def make():
        a = Set("SM_Area1" + name); x0, x1, y0, y1 = PASSAGE; L = y1 - y0; hs = []; M = xf((x0, y1, 0), (0, 0, -90)) if side < 0 else xf((x1, y0, 0), (0, 0, 90)); e0 = len(a.bm.verts)                # local x: along the wall; y: into the passage
        base(a, .2, L, hs, BRICK if side < 0 else PAINTED, .2, 70 + side, z1=PASSAGE_H + .1); a.ob(coat(.2, L, 0, PASSAGE_H, decay(71 + side, .10, 1.2), .06, .018, "Area1ConcretePeelBone", seed=side + 3))
        W = lambda v: v if side < 0 else L - v                                                      # v: metres from the yard
        z = 2.70; a.tube([(0, .10, z), (L, .10, z)], .055, "HidePipePaint", seg=18); a.tube([(0, .085, z - .15), (L, .085, z - .15)], .03, "StreetRail", seg=14)
        if side > 0:
            for t in (.0, .17): a.box((L, .012, .05), (L / 2, .20 + t, 2.83), "Area1MetalGalvanised", bev=.001)                        # cable tray
            for i in range(int(L / .3)): a.box((.03, .18, .006), (.15 + i * .3, .285, 2.81), "Area1MetalGalvanised", bev=0)
            q = random.Random(4); [a.tube([(L * i / 40, .215 + c * .028 + .006 * math.sin(i * 1.7 + c), 2.825 + (c % 2) * .014 + q.uniform(0, .006)) for i in range(41)], .009, ("StreetTrim", "HideCableOrange", "StreetTrim", "StreetTrim", "Conduit")[c], seg=6) for c in range(5)]
        for i in range(8): v = .7 + i * 1.5; a.box((.035, .19, .03), (v, .095, z - .09), "StreetRust", bev=.003); a.box((.035, .012, .34), (v, .016, z - .05), "StreetRust", bev=.002); a.lathe([(.056, -.03), (.066, -.028), (.066, .028), (.056, .03)], "StreetRust", (v, .10, z), (0, 90, 0), 18)
        for i, (v, zz, w, h, l) in enumerate(((1.3, 1.55, .6, .84, .62), (2.0, 1.52, .6, .84, .5), (6.2, 1.5, .6, .84, .7), (6.95, 1.62, .42, .6, .5)) if side > 0 else ((2.4, 1.5, .6, .84, .6), (7.6, 1.55, .6, .84, .5))): poster(a, W(v), zz, w, h, 80 + i + (side > 0) * 9, left=l, y=.022)
        if side < 0: door(a, W(8.6), .95, 2.05, "Area1MetalGreen", .05); a.box((.35, .14, .5), (W(9.6), .07, 1.45), "Area1MetalGalvanised", bev=.006); a.tube([(W(9.6), .05, 1.7), (W(9.6), .05, 2.5)], .018, "Conduit", seg=10); H.text(a, "EXIT", .34, (W(10.6), .022, 1.75), (90, 0, 180), "StreetSignBone", .003, skip=())
        o = cube((.0, -.02, -.02), (L, .05, .20), "StreetKerb"); bisect(o, .12, "xz"); k.pit(o, .016, .22, 3, 8, only=lambda V, N: V[:, 1] > .03); a.ob(o)                         # wheel stones along the foot
        base_paint = stained([(W(4.1), 2.6, .22, 1.0), (W(9.9), 2.6, .3, .9), (W(1.0), 2.9, .5, .7)], .7, seed=75 + side)
        def paint(P, N, m, R, G):
            Q = (P - np.array(M.translation)) @ np.array(M.to_3x3()); R, G = base_paint(Q, np.asarray(N) @ np.array(M.to_3x3()), m, R, G); soot = np.exp(-((Q[:, 0] - W(7.0)) / 1.5) ** 2) * np.clip((Q[:, 2] - .2) / 1.6 + noise(Q, .5, 4, 9) * .7, 0, 1) if side < 0 else 0; return R, np.clip(G + soot, 0, 1)
        a.bm.verts.ensure_lookup_table(); bmesh.ops.transform(a.bm, matrix=M, verts=a.bm.verts[:][e0:]); a.finish("mesh", paint, ao=.4)
    return make
def passage_roof():
    a = Set("SM_Area1PassageRoof"); x0, x1, y0, y1 = PASSAGE; q = random.Random(7)
    o = cube((x0 - .1, y0 + .46, PASSAGE_H), (x1 + .1, y1 - .05, PASSAGE_H + .2), "StreetWall"); bisect(o, .13, "xy"); V = k.verts(o); V[:, 2] += (V[:, 2] < PASSAGE_H + .01) * np.clip(noise(V, .6, 3, 4) - .10, 0, 1) * .14; k.setverts(o, V); a.ob(o)
    for y in np.arange(y0 + 1.4, y1 - .5, 2.4): o = cube((x0 - .02, y - .11, PASSAGE_H - .13), (x1 + .02, y + .11, PASSAGE_H + .02), "StreetWall"); bisect(o, .12, "xz"); k.pit(o, .012, .2, 3, int(-y)); a.ob(o)
    for i in range(7): a.rebar((q.uniform(17.6, 19.4), -50.8 + q.gauss(0, .5), PASSAGE_H + .02), (q.uniform(-1, 1), q.uniform(-1, 1), -.35), q.uniform(.15, .35), .006, .6, .2, i)
    for y in (-48.6, -54.6): a.box((.10, 1.25, .06), (18.35, y, PASSAGE_H - .03), "Area1MetalWhite", bev=.006); a.tube([(18.35, y - .58, PASSAGE_H - .075), (18.35, y + .58, PASSAGE_H - .075)], .013, "HideDeadTube", seg=10)
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(R + np.clip(noise(P, .7, 4, 2) * 1.6 - .2, 0, .7), 0, 1), np.clip(G * .7 + np.clip(noise(P, 1.0, 4, 3) * 1.8, 0, .9) + np.exp(-((P[:, 1] + 52.7) / 1.6) ** 2) * .8, 0, 1)), ao=.3)
def shutter_frame():
    """Wall, rails and drum box of the roller shutter. The leaf is a door of its own."""
    a = Set("SM_Area1ShutterFrame"); cx, cy, w, h = OPEN["shutter"][:4]; x0, x1 = cx - w / 2, cx + w / 2
    for s, (p, q_) in ((-1, (17.18, x0)), (1, (x1, 19.82))): o = cube((p, cy - .20, -.05), (q_, cy - .02, PASSAGE_H + .05), "StreetWall", .1); a.ob(o); e = x0 if s < 0 else x1; [a.box((.045, .012, h), (e + s * .022 - s * .0, cy + d, h / 2), "Area1MetalGalvanised", bev=.002) for d in (-.052, .052)]; a.box((.012, .116, h), (e + s * .042, cy, h / 2), "Area1MetalGalvanised", bev=.002)
    a.box((2.6, .42, .36), (cx, cy + .02, PASSAGE_H - .17), "Area1MetalGalvanised", bev=.012); a.box((2.62, .44, .03), (cx, cy + .02, PASSAGE_H - .35 + .01), "StreetFrame", bev=.004)
    for x in (17.5, 18.5, 19.5): a.box((.03, .43, .37), (x, cy + .02, PASSAGE_H - .17), "Area1MetalGalvanised", bev=.004)
    a.box((.16, .10, .24), (19.74, cy + .30, 1.25), "HideYellow", bev=.008); a.lathe([(.02, 0), (.02, .012), (0, .014)], "HideRedPaint", (19.69, cy + .30, 1.30), (0, -90, 0), 14); a.tube([(19.76, cy + .30, 1.37), (19.76, cy + .30, 2.7)], .014, "Conduit", seg=10)
    L = [(19.60 - .015 * (i % 2), cy + .27, 2.5 - i * .028) for i in range(46)]; a.tube(L, .006, "Steel", seg=6); a.box((2.4, .12, .02), (cx, cy, -.012), "Area1MetalGrate", bev=.003)
    a.finish("mesh", grime(.6, .7, 0, 9), ao=.3)

# ---------------------------------------------------------------- the plaza and the metro
PX0, PX1, PY0, PY1 = PLAZA; SX0, SX1, SY0, SY1 = STAIRS; LOW = -STAIR_N * STAIR_RISE; TREAD = (SY1 - SY0) / STAIR_N
pz = lambda x, y: float(noise([[x, y]], 4, 2, 50)[0]) * .012 - .004
def plaza(name, x0, x1, y0, y1, seed):
    def make():
        a = Set("SM_Area1" + name); nx, ny = max(1, round((x1 - x0) / .62)), max(1, round((y1 - y0) / .62)); slabs(a, x0, x1, y0, y1, nx, ny, "StreetPaving", seed, pz, .07, .14, .45, .0035, .012, lost=.025); a.span((x0, y0, -.20), (x1, y1, -.052), "StreetMud", bev=0)
        a.finish("mesh", floor_paint(seed), ao=.10)
    return make
def portal():
    """The way out of the passage, seen from the plaza: the middle bay of the house. Local x is turned: built facing +y, placed with yaw 180."""
    a = Set("SM_Area1PlazaPortal"); w, h = OPEN["shutter"][2], OPEN["shutter"][3]; hs = [(-w / 2 - .1, w / 2 + .1, -.1, PASSAGE_H - .35)]; base(a, -H.HB, H.HB, hs, "StreetWall", .2, 90); band(a, H.HB); pilaster(a, -H.HB, .17); a.ob(coat(-H.HB, H.HB, 0, GH, decay(90, .12, 1.2, hs, .16), .06, .02, MOSSY, seed=90))
    for s in (-1, 1): a.box((.16, .26, h + .1), (s * (w / 2 + .10), -.06, h / 2), "StreetKerb", bev=.012)
    a.box((w + .9, .28, .30), (0, -.04, h + .19), "StreetKerb", bev=.012); H.text(a, "COURT 7", .24, (0, .104, h + .105), (90, 0, 180), "StreetFrame", .012, skip=(3,)); cables(a, [(-2.5, 3.2), (2.5, 3.15)], 3, 9); poster(a, 1.95, 1.6, .6, .84, 95, left=.6); poster(a, -1.95, 1.5, .6, .84, 97, left=.5); downpipe(a, 2.3)
    a.finish("mesh", stained([(1.4, 2.9, .3, .8), (-1.6, 3.3, .3, .9)], .7, seed=91), ao=.4)
def stair_steps():
    """Twenty-two steps. Millions went down them: hollow in the lanes, chipped at the nose."""
    a = Set("SM_Area1MetroSteps"); P = [(SY0 + .0, LOW), (SY0, LOW - .3), (SY1, LOW - .3), (SY1, 0)]; P = [(SY1, LOW - .3), (SY1, 0.0)]
    for i in range(STAIR_N): y = SY1 - i * TREAD; P += [(y, -(i + 1) * STAIR_RISE), (y - TREAD, -(i + 1) * STAIR_RISE)]
    P += [(SY0, LOW - .3)]; P = [p for i, p in enumerate(P) if i == 0 or math.dist(p, P[i - 1]) > 1e-6]
    o = prism(P, SX0 - .02, SX1 + .02, "x", "StreetKerb"); bisect(o, .075, "x"); bisect(o, .0825, "z"); bisect(o, .078, "y"); V = k.verts(o); nose = np.zeros(len(V))
    for i in range(STAIR_N): nose = np.maximum(nose, np.clip(1 - np.hypot(V[:, 1] - (SY1 - (i + 1) * TREAD), V[:, 2] + (i + 1) * STAIR_RISE) / .05, 0, 1)) if i < STAIR_N - 1 else nose
    lane = np.exp(-((V[:, 0] - 17.3) / .45) ** 2) + np.exp(-((V[:, 0] - 19.6) / .45) ** 2); chip = np.clip(noise(V, .13, 2, 3) - .14, 0, 1); V[:, 2] -= nose * (.006 + chip * .075 + lane * .010); V[:, 1] += nose * (.006 + chip * .07); V[:, 2] -= lane * .004 * (V[:, 2] > LOW + .02); k.setverts(o, V); a.ob(o, offset=False)
    for i in range(STAIR_N - 1):
        y = SY1 - (i + 1) * TREAD + .045
        for x in (17.45, 19.55): (i * 7 + int(x)) % 6 and a.box((1.5, .034, .006), (x, y, -(i + 1) * STAIR_RISE + .0005), "Rubber", bev=.002)
    q = random.Random(8); at = lambda y: -STAIR_RISE * min(STAIR_N, max(0, math.floor((SY1 - y) / TREAD) + 1))
    for i in range(70): y = q.uniform(SY0 - 1.5, SY1 - .1); x = q.choice((SX0 + abs(q.gauss(0, .2)) + .05, SX1 - abs(q.gauss(0, .2)) - .05)); s = q.uniform(.015, .07); a.ob(k.chunk((s, s, s * .7), q.randrange(999), cell=.04), xf((x, y, at(y) + s * .2), (q.uniform(-40, 40), 0, q.uniform(0, 360))))
    for i in range(220): y = q.uniform(SY0 - 2.5, SY1); x = q.choice((SX0 + abs(q.gauss(0, .35)) + .04, SX1 - abs(q.gauss(0, .35)) - .04)); l = q.uniform(.04, .085); k.leaf(a, (x, y, at(y) + .006), q.uniform(0, 6.28), l, l * .65, q.uniform(0, .35), "StreetLeaf", fold=q.uniform(-.4, .5), wear=q.uniform(0, .5))
    for i in range(9): y = SY1 - q.uniform(.1, 4.5); k.tuft(a, (q.choice((SX0 + .03, SX1 - .03)), y, at(y)), q.uniform(.08, .2), 9, q.random())
    o = cube((SX0 - .02, PY0 - 6.0, LOW - .2), (SX1 + .02, SY0 + .02, LOW), "Area1ConcreteTile"); bisect(o, .3, "xy"); a.ob(o)
    def paint(P, N, m, R, G): up = N[:, 2] > .7; side = np.clip(np.abs(P[:, 0] - 18.5) - 1.5, 0, 1); d = np.abs((SY1 - P[:, 1]) / TREAD % 1 - 1) ; n = np.clip(noise(P, .7, 3, 12), 0, .5); return np.clip(R + up * np.clip(1 - d / .22, 0, 1) * .75 + n, 0, 1), np.clip(G * .7 + side * 1.3 * (.6 + noise(P, .4, 3, 5)) + np.where(up, np.clip(noise(P, .6, 3, 2), 0, .5), .25), 0, 1)
    a.finish("mesh", paint, ao=.3, gain=1.3)
def stair_wall(name, side):
    """Tiles from the landing to the street; they come off where the water gets behind them."""
    def make():
        a = Set("SM_Area1" + name); L = SY1 - PY0; x = SX0 if side < 0 else SX1; M = xf((x, SY1, 0), (0, 0, -90)) if side < 0 else xf((x, PY0, 0), (0, 0, 90)); D = (lambda v: v) if side < 0 else (lambda v: L - v)           # local x along, y into the well; D: metres from the top step
        line = lambda X: -np.clip((D(X)) / (SY1 - SY0), 0, 1) * -LOW if False else LOW * np.clip(D(X) / (SY1 - SY0), 0, 1)
        o = cube((0, -.2, LOW - .2), (L, -.012, 1.0 - .06), "StreetBreak"); bisect(o, .16, "xz"); k.pit(o, .02, .3, 3, 100 + side, only=lambda V, N: V[:, 1] > -.05); a.ob(o); o = cube((0, -.21, -.05), (L, -.19, .94), "StreetWall"); bisect(o, .2, "xz"); a.ob(o)
        keep = lambda X, Z: np.minimum(.46 + noise(np.column_stack([X, Z]), 1.0, 3, 101 + side) * 1.05 + np.where(np.floor(X / .0635) * 7 % 5 == 0, .02, 0) - np.clip(Z - .4, 0, 1) * .25, Z - line(X) + .25)
        a.ob(coat(0, L, LOW - .05, .94, keep, .0635, .012, "Area1ConcreteWallTile", y0=-.012, curl=0, seed=3, rim="Area1ConcreteWallTile"))
        o = coat(0, L, -.10, .02, lambda X, Z: .3 + noise(np.column_stack([X, Z]), .5, 2, 9), .05, .015, "Area1MetalSignNight", y0=0, curl=0, rim="StreetFrame") if False else None
        y = 0
        while y < L - .01: e = min(L, y + 1.22); o = cube((y + .004, -.24, .94), (e - .004, .04, 1.02), "StreetKerb", .08); k.pit(o, .012, .16, 3, int(y * 10)); a.ob(o); y = e                                         # coping
        R = [(0.35, .93), (0.0 + .6, .90)]; n = 12; pts = [(D(v), .075, LOW * min(1, v / (SY1 - SY0)) + .92) for v in (.15, SY1 - SY0, SY1 - SY0 + .6)]; a.tube(pts, .022, "Area1MetalGalvanised" if side > 0 else "StreetRail", seg=14, bend=.1)
        for v in np.arange(.5, SY1 - SY0 + .4, 1.25): z = LOW * min(1, v / (SY1 - SY0)) + .92; a.tube([(D(v), 0, z - .07), (D(v), .06, z - .07), (D(v), .075, z - .02)], .009, "StreetRail", seg=8, bend=.03); a.lathe([(.032, 0), (.032, .005), (0, .006)], "StreetRail", (D(v), 0, z - .07), (-90, 0, 0), 14)
        v = SY1 - SY0 + 1.7; a.box((1.5, .05, .42), (D(v), .025, LOW + 1.75), "Area1MetalSignNight", bev=.006); H.text(a, "HALDEN NORD", .24, (D(v), .05, LOW + 1.67), (90, 0, 180), "StreetSignBone", .004)
        bp = stained([(D(2.2), .9, .3, .9), (D(5.0), .3, .35, 1.0), (D(8.4), -1.0, .4, .8)], .0, .85, seed=104 + side); Mi = np.array(M.to_3x3())
        def paint(P, N, m, R, G): Q = (P - np.array(M.translation)) @ Mi; R, G = bp(Q, np.asarray(N) @ Mi, m, R, G); return R * .8, np.clip(G + np.clip(.35 - (Q[:, 2] - line(Q[:, 0])), 0, 1) * 1.5, 0, 1)
        a.bm.verts.ensure_lookup_table(); bmesh.ops.transform(a.bm, matrix=M, verts=a.bm.verts[:]); a.finish("mesh", paint, ao=.35)
    return make
def landing():
    """Under the street: the ceiling, the grille somebody stopped half way, the dark hall behind it."""
    a = Set("SM_Area1MetroLanding"); top = -.9; END = PY0 - 5.8
    o = cube((SX0 - .2, PY0 - 6, top), (SX1 + .2, SY0 + .05, -.02), "StreetWall"); bisect(o, .16, "xz", hi=(99, 99, 99)); bisect(o, .4, "y"); V = k.verts(o); V[:, 2] += (V[:, 2] < top + .01) * np.clip(noise(V, .7, 3, 4) - .08, 0, 1) * .12; k.setverts(o, V); a.ob(o); g = -72.6
    o = cube((SX0, SY0 - .02, top - .34), (SX1, SY0 + .10, top + .02), "Area1ConcreteWallTile"); bisect(o, .2, "x"); a.ob(o); a.box((3.2, .05, .28), (18.5, SY0 + .125, top - .15), "Area1MetalSignNight", bev=.006); H.text(a, "METRO", .22, (19.35, SY0 + .15, top - .23), (90, 0, 180), "Area1MetroGlow", .006); H.text(a, "TO ALL TRAINS", .20, (17.85, SY0 + .15, top - .222), (90, 0, 180), "StreetSignBone", .006)
    o = cube((SX0, SY0 - .16, -.1), (SX1, SY0 + .04, .94), "StreetWall"); bisect(o, .14, "xz"); k.pit(o, .012, .3, 3, 21); a.ob(o)                                                   # the wall across the far end of the well, so that nobody walks off the roof of the hall
    for j in range(4): o = cube((SX0 + j + .004, SY0 - .20, .94), (SX0 + j + .996, SY0 + .08, 1.02), "StreetKerb", .08); k.pit(o, .012, .16, 3, 30 + j); a.ob(o)
    for s, x in ((-1, SX0), (1, SX1)):                                                            # the hall goes on behind the plaza's edge
        o = cube((x - .01 if s < 0 else x - .05, PY0 - 6, LOW - .1), (x + .05 if s < 0 else x + .01, PY0 + .02, top + .02), "Area1ConcreteWallTile"); bisect(o, .4, "yz"); a.ob(o); a.box((.10, .16, top - LOW), (x - s * .05, g, (top + LOW) / 2), "Area1MetalGalvanised", bev=.004)
    a.span((SX0 - .1, END - .1, LOW - .1), (SX1 + .1, END, top), "Dark", bev=0); a.box((SX1 - SX0, .42, .40), (18.5, g, top - .20), "Area1MetalGalvanised", bev=.01); bot = LOW + .95; zs = np.arange(top - .42, bot + .05, -.115); q = random.Random(3)
    sag = lambda x, z: .10 * math.exp(-((x - 19.1) / .8) ** 2) * (top - z) / 1.4
    for z in zs: a.tube([(SX0 + .06 + (SX1 - SX0 - .12) * i / 40, g + sag(SX0 + 4 * i / 40, z), z - .02 * math.exp(-((4 * i / 40 - 2.6) / .7) ** 2)) for i in range(41)], .0065, "Area1MetalGalvanised", seg=6)
    for j, (z, z2) in enumerate(zip(zs, zs[1:])):
        for i in range(27): x = SX0 + .15 + i * .145 + (j % 2) * .0725; a.box((.022, .010, .135), (x, g + sag(x, z), (z + z2) / 2), "Area1MetalGalvanised", bev=.002) if x < SX1 - .08 else None
    a.tube([(SX0 + .06 + (SX1 - SX0 - .12) * i / 20, g + sag(SX0 + 4 * i / 20, bot), bot - .03 * math.exp(-((4 * i / 20 - 2.6) / .7) ** 2)) for i in range(21)], .026, "StreetFrame", seg=10)
    for y in (-70.4,): a.box((.12, 1.3, .07), (18.5, y, top - .035), "Area1MetalWhite", bev=.006); a.box((.07, 1.2, .012), (18.5, y, top - .076), "HideDeadTube", bev=.003)
    for x in (17.2, 18.35, 19.5): a.box((.28, .9, .95), (x, PY0 - 1.2, LOW + .475), "Area1MetalGalvanised", bev=.02); a.box((.04, .5, .30), (x + .3, PY0 - 1.2, LOW + .80), "StreetRail", bev=.008)     # ticket gates, just seen
    bp = grime(.6, .7, 0, 9); a.finish("mesh", lambda P, N, m, R, G: (lambda r, g_: (r, np.clip(g_ * np.where((P[:, 1] > SY0 + .148), .3, 1) + np.clip(-72.8 - P[:, 1], 0, 1) * .6, 0, 1)))(*bp(P - np.array([0, 0, LOW]), N, m, R, G)), ao=.4)
def canopy():
    """Steel and glass over the stairs. Half the panes are down on the steps of three winters ago."""
    a = Set("SM_Area1MetroCanopy"); xa, xb, ya, yb = 16.38, 20.62, -73.6, -64.6; zt = lambda x: 2.86 + .20 * math.cos((x - 18.5) / 2.45 * PI / 2); q = random.Random(9)
    for y in (yb, -69.1, ya):
        for x in (xa, xb): a.box((.10, .10, 1.86), (x, y, 1.0 + .93), "StreetRail", bev=.006); a.box((.22, .22, .02), (x, y, 1.02), "StreetRail", bev=.003); [a.bolt((x + i * .08, y + j * .08, 1.03), r=.012, mat="StreetRust") for i in (-1, 1) for j in (-1, 1)]; a.tube([(x, y, 2.35), (x + (.55 if x < 18 else -.55), y, zt(x + (.55 if x < 18 else -.55)) - .05)], .022, "StreetRail", seg=8)
    ys = np.linspace(ya, yb, 8); xs = np.linspace(xa - .35, xb + .35, 6); R_ = lambda x: 2.86 + .34 * math.cos((x - 18.5) / 2.6 * PI / 2)
    for y in ys: a.tube([(x, y, R_(x)) for x in np.linspace(xs[0], xs[-1], 17)], .030, "StreetRail", seg=8)
    for x in xs: a.box((.05, yb - ya + .1, .07), (x, (ya + yb) / 2, R_(x) + .01), "StreetRail", bev=.005)
    gone = {(1, 5), (2, 2), (3, 4), (3, 5), (0, 1), (4, 0), (2, 6)}; half = {(1, 2), (2, 4), (4, 5), (0, 6), (3, 1)}
    for i in range(5):
        for j in range(7):
            if (i, j) in gone: continue
            x0_, x1_, y0_, y1_ = xs[i] + .025, xs[i + 1] - .025, ys[j] + .02, ys[j + 1] - .02; P = rect(0, 0, x1_ - x0_, y1_ - y0_); o = prism(P, -.004, .004, "z", "Area1GlassFrost")
            if (i, j) in half: boo(o, prism([(p[0], p[1]) for p in star(q, (x1_ - x0_) * q.uniform(.3, .8), (y1_ - y0_) * q.uniform(.3, .7), q.uniform(.35, .6))], -.1, .1, "z", "Area1GlassFrost"))
            if not len(o.data.polygons): continue
            za, zb = R_(x0_), R_(x1_); a.ob(o, xf((x0_, y0_, za + .05), (0, -math.degrees(math.atan2(zb - za, x1_ - x0_)), 0)))
    M_ = 18.5; a.box((4.96, .16, .62), (M_, yb + .16, 3.02), "Area1MetalSignNight", bev=.012); a.box((5.02, .20, .03), (M_, yb + .16, 3.345), "StreetFrame", bev=.004); a.box((5.02, .20, .03), (M_, yb + .16, 2.695), "StreetFrame", bev=.004); H.text(a, "HALDEN NORD", .50, (M_ - .78, yb + .24, 2.855), (90, 0, 180), "StreetSignBone", .022, skip=(8,), tilt={4: 7}); H.text(a, "METRO", .50, (M_ + 1.60, yb + .24, 2.855), (90, 0, 180), "Area1MetroGlow", .03)
    for i in range(26): y = q.uniform(ya, yb); x = q.uniform(xs[0], xs[-1]); a.ob(prism(star(q, 0, 0, q.uniform(.02, .06)), -.003, .003, "z", "Area1GlassFrost"), xf((x, q.choice((yb, ya)) if False else y, R_(x) + .07), (q.uniform(-5, 5), 0, q.uniform(0, 360))))
    k.tuft(a, (17.0, -70.0, R_(17.0) + .06), .25, 12, 3); k.tuft(a, (19.6, -72.2, R_(19.6) + .06), .3, 14, 5)
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(R * .8 + np.clip(noise(P, .5, 3, 4) * 1.5 - .1, 0, .8), 0, 1), np.clip(G * .6 + np.clip(noise(P, .8, 4, 5) * 1.8 + .15, 0, 1), 0, 1) * np.where(P[:, 1] > yb + .238, .25, 1)), ao=.2)
def star(q, cx, cy, r):
    n = q.randint(7, 12); P = []
    for i in range(n * 2): s = r * (q.uniform(.8, 1.3) if i % 2 == 0 else q.uniform(.4, .7)); t = PI * i / n + q.uniform(-.1, .1); P.append((cx + s * math.cos(t), cy + s * math.sin(t)))
    return P
def totem():
    """The mark you look for in a strange town. Runs on its own cell, so it is still lit, badly."""
    a = Set("SM_Area1MetroTotem"); a.ob(bisect(cube((-.35, -.3, -.1), (.35, .3, .16), "StreetKerb"), .1)); [a.box((.09, .09, 4.1), (x, 0, 2.05), "StreetRail", bev=.008) for x in (-.36, .36)]; z = 3.75; a.box((1.02, .26, 1.02), (0, 0, z), "Area1MetalSignNight", bev=.03)
    for s in (1, -1): a.sheet(rr(.98, .98, .05, 4), [rr(.86, .86, .03, 4)], .02, "StreetFrame", at=(0, s * .15 if s > 0 else -.13, z), rot=(90, 0, 0), bev=.004); H.text(a, "M", .92, (0, s * .132, z - .325), (90, 0, 180 if s > 0 else 0), "Area1MetroGlow", .03)
    a.box((.70, .05, 1.25), (0, .03, 1.75), "Area1MetalSignNight", bev=.01); a.box((.62, .006, 1.1), (0, .058, 1.75), "StreetPaper", bev=0); a.box((.66, .006, 1.16), (0, .075, 1.75), "Area1GlassFrost", bev=0) if False else None
    a.box((.62, .004, .13), (0, .062, 2.235), "Area1MetalSignNight", bev=0); H.text(a, "HALDEN METRO", .085, (0, .064, 2.205), (90, 0, 180), "StreetSignBone", .002)
    def line(p, c, w=.016, st=()):
        for (x0, z0), (x1, z1) in zip(p, p[1:]): a.box((math.hypot(x1 - x0, z1 - z0), .002, w), ((x0 + x1) / 2, .0625, (z0 + z1) / 2), c, bev=0, rot=(0, -math.degrees(math.atan2(z1 - z0, x1 - x0)), 0))
        for x, z_ in p: a.lathe([(w / 2, 0), (w / 2, .0016), (0, .0016)], c, (x, .062, z_), (-90, 0, 0), 14)
        for i_, u in st: (x0, z0), (x1, z1) = p[i_], p[i_ + 1]; x, z_ = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u; a.lathe([(.013, 0), (.013, .0028), (0, .0028)], "StreetFrame", (x, .062, z_), (-90, 0, 0), 16); a.lathe([(.008, 0), (.008, .0034), (0, .0034)], "StreetSignBone", (x, .062, z_), (-90, 0, 0), 14); a.box((.07, .0015, .008), (x - .062, .062, z_ + .012), "StreetFrame", bev=0)
    rv = lambda x: 1.62 + .045 * math.sin(x * 9) + .10 * x; a.ob(prism([(x, rv(x) + .020 + .008 * math.sin(x * 14)) for x in np.linspace(-.31, .31, 32)] + [(x, rv(x) - .020) for x in np.linspace(.31, -.31, 32)], .060, .0618, "y", "Area1MetalWhite")); R_ = lambda n, m: [(i_, u) for i_ in range(n) for u in m]
    line([(-.24, 1.30), (-.10, 1.44), (-.10, 1.92), (.12, 2.12)], "StreetSignRed", st=R_(3, (.02, .5)) + [(2, .98)]); line([(-.27, 2.04), (-.08, 1.85), (.25, 1.85)], "StreetSignGreen", st=R_(2, (.02, .45)) + [(1, .98)]); line([(-.14, 1.27), (.05, 1.46), (.18, 1.46), (.25, 1.98)], "StreetPlaneBlue", st=R_(3, (.02, .55)) + [(2, .98)])
    k.tuft(a, (.3, .33, 0), .3, 14, 3); a.finish("mesh", grime(.7, .7, 0, 11), ao=.3)
def railing():
    """The edge of the plaza: a low wall and a rail. The street falls away behind it."""
    a = Set("SM_Area1PlazaRailing"); y = PY0 + .1
    for x0, x1 in ((PX0 - .1, SX0 - .2), (SX0 - .2, SX1 + .2), (SX1 + .2, PX1 + .1)):
        o = cube((x0, y - .13, -1.2), (x1, y + .10, .46), "StreetWall"); bisect(o, .14, "xz"); k.pit(o, .010, .3, 3, int(x0 * 3)); a.ob(o); o = cube((x0, y - .17, .46), (x1, y + .14, .54), "StreetKerb"); bisect(o, .09, "x"); k.pit(o, .014, .15, 3, int(x0 * 5)); a.ob(o)
    X = list(np.linspace(PX0 + .1, PX1 - .1, 11))
    for i, x in enumerate(X): a.tube([(x, y, .5), (x, y, 1.1)], .022, "StreetRail", seg=10); a.lathe([(.05, 0), (.05, .008), (.025, .012)], "StreetRail", (x, y, .54), seg=12)
    for i, (p, q_) in enumerate(zip(X, X[1:])):
        b = .18 if i == 7 else 0
        for z, r in ((1.08, .024), (.82, .013), (.68, .013)): a.tube([(p + (q_ - p) * t / 6, y - b * math.sin(PI * t / 6), z - b * .5 * math.sin(PI * t / 6)) for t in range(7)], r, "StreetRail", seg=10)
    a.finish("mesh", grime(.4, .8, 0, 13), ao=.3)

# ---------------------------------------------------------------- the city beyond the railing
TOWER = (27.0, -232.0)                                                          # in front of him and a little to the left as he steps out
def fz(P):
    """The land to the south: a wide road that falls away from the plaza."""
    P = np.asarray(P, float); x, y = P[:, 0], P[:, 1]; d = -74 - y; z = -.55 - 4.6 * step(0, 60, d) + np.clip(noise(P, 22, 3, 3), 0, 1) * 5 * step(115, 150, d) + np.clip(noise(P, 6, 3, 4), 0, 1) * 1.1 * step(8, 30, np.abs(x - 20)) + noise(P, 5, 2, 6) * .12; return z
def far_land():
    a = Set("SM_Area1FarLand"); g = np.linspace(0, 1, 100); ys = -74.05 - g ** 2.0 * 640; s = np.linspace(-1, 1, 90); xs = 20 + np.sign(s) * np.abs(s) ** 1.8 * 420; X, Y = np.meshgrid(xs, ys); P = np.column_stack([X.ravel(), Y.ravel()]); V = np.column_stack([P, fz(P)]); n = len(xs); F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(ys) - 1) for i in range(n - 1)]; road = [1 if abs(V[list(f), 0].mean() - 20) < 7.5 and V[list(f), 1].mean() > -205 else 0 for f in F]
    a.ob(obj("g", V, F, ("StreetDebris", "StreetAsphalt"), road), offset=False); a.finish("mesh", lambda P, N, m, R, G: (R, np.clip(noise(P, 12, 3, 2) + .4, 0, 1)), ao=0, sharp=180)
SKY = [("FarB", 62, -110, 20, .95), ("FarD", -22, -92, -35, 1.0), ("FarF", -48, -130, 70, .9), ("FarA", 78, -142, 10, .95), ("FarD", 60, -165, 120, 1.1), ("FarG", -60, -222, 25, 1.0), ("FarE", 92, -258, -20, 1.0), ("FarC", 122, -240, 40, 1.0), ("FarB", -24, -290, 200, 1.1), ("FarA", -98, -305, 60, 1.1), ("FarD", 48, -282, 10, 1.3), ("FarG", 116, -330, 160, 1.0), ("FarF", -130, -250, 30, 1.1), ("FarC", 76, -412, 90, 1.15), ("FarE", -42, -428, 150, 1.2), ("FarA", 38, -478, 200, 1.2), ("FarC", -102, -498, 10, 1.2), ("FarB", 168, -458, 80, 1.3), ("FarF", -12, -558, 100, 1.4)]

# ---------------------------------------------------------------- build and place
def build(asset):
    n = [(OPEN["gate"][0] - 1.2, OPEN["gate"][0] + 1.2, -.1, OPEN["gate"][3]), (15.25, 16.55, 1.6, 2.4)]; b = OPEN["back"]
    asset(north("YardNorthA", 9.2, 19.4, n, north_a, [(13.35, 1.5, .2, 1.0), (18.2, 2.5, .35, .8), (15.9, 1.5, .6, .6)], 11, (14.3,)), "YardNorthA"); asset(north("YardNorthB", 19.4, 29.6, [(b[0] - b[2] / 2, b[0] + b[2] / 2, -.1, b[3] + .15)], north_b, [(22.6, 2.3, .4, .9), (21.2, 2.3, .4, 1.0), (24.7, 3.4, .2, .7), (28.9, 3.4, .25, .9)], 12, (19.4, 24.5)), "YardNorthB")
    for n_, f in (("YardWestA", west("YardWestA", 0, 21)), ("YardWestB", west("YardWestB", 1, 22)), ("YardEastA", east("YardEastA", 0, 31)), ("YardEastB", east("YardEastB", 1, 32)), ("YardSouthA", south("YardSouthA", 9.2, 18.5, 41)), ("YardSouthB", south("YardSouthB", 18.5, 29.6, 42))): asset(f, n_)
    skip = [(9, 12.5, YS - 1, -27.1), (APRON[0] + .11, APRON[1] - .11, APRON[2] + .11, APRON[3] - .11), (25.7, 30, -42.9, -31.1)]
    for i, (x0, x1, y0, y1) in enumerate(((Y0 - .1, CX, CY, YN + .06), (CX, Y1 + .1, CY, YN + .06), (Y0 - .1, CX, YS, CY), (CX, Y1 + .1, YS, CY))): asset(cobbles(f"YardGround{i}", x0, x1, y0, y1, skip), f"YardGround{i}")
    asset(cobbles("PassageGround", PASSAGE[0] - .05, PASSAGE[1] + .05, PASSAGE[2], YS), "PassageGround")
    for n_, f in (("YardDrain", drain), ("YardApron", apron), ("YardPuddles", puddles), ("GalleryFloor", gallery_floor), ("GalleryPillars", pillars), ("GalleryParapets", parapets), ("GalleryRubbish", rubbish), ("Dock", dock), ("DockRoof", dock_roof), ("DockCage", cage), ("PassageWest", passage("PassageWest", -1)), ("PassageEast", passage("PassageEast", 1)), ("PassageRoof", passage_roof), ("ShutterFrame", shutter_frame)): asset(f, n_)
    asset(gallery_roof("GalleryRoofA", -36.4, -27.0, None, 5), "GalleryRoofA"); asset(gallery_roof("GalleryRoofB", YS - .05, -36.4, (10.9, -42.0, .75, .95), 8), "GalleryRoofB")
    for i in range(3): asset(weeds(f"YardWeeds{i}", 70 + i, 460, yard_spots, yzf, 1.15, 420), f"YardWeeds{i}")
    asset(plaza("PlazaFloorW", PX0, SX0 - .2, PY0 + .1, PY1 + .1, 51), "PlazaFloorW"); asset(plaza("PlazaFloorE", SX1 + .2, PX1, PY0 + .1, PY1 + .1, 52), "PlazaFloorE"); asset(plaza("PlazaFloorN", SX0 - .2, SX1 + .2, SY1, PY1 + .1, 53), "PlazaFloorN"); asset(plaza("PlazaFloorS", SX0 - .2, SX1 + .2, PY0 + .1, SY0, 54), "PlazaFloorS")
    for n_, f in (("PlazaPortal", portal), ("MetroSteps", stair_steps), ("MetroWallW", stair_wall("MetroWallW", -1)), ("MetroWallE", stair_wall("MetroWallE", 1)), ("MetroLanding", landing), ("MetroCanopy", canopy), ("MetroTotem", totem), ("PlazaRailing", railing), ("FarLand", far_land)): asset(f, n_)
    def spots(q):
        c = q.random()
        if c < .3: return PX0 + .04 + abs(q.gauss(0, .12)), q.uniform(PY0 + .4, PY1), 1.0
        if c < .6: return PX1 - .04 - abs(q.gauss(0, .12)), q.uniform(PY0 + .4, PY1), 1.0
        if c < .8: return q.choice((SX0 - .25 - abs(q.gauss(0, .06)), SX1 + .25 + abs(q.gauss(0, .06)))), q.uniform(PY0 + .3, SY1), .7
        if c < .9: return q.uniform(PX0, PX1), PY0 + .25 + abs(q.gauss(0, .1)), .9
        x, y = q.uniform(PX0, PX1), q.uniform(PY0, PY1); return (x, y, .45) if not (SX0 - .2 < x < SX1 + .2 and y < -60) else (PX0 + .1, y, 1.0)
    asset(weeds("PlazaWeeds", 81, 420, spots, pz, 1.1, 320), "PlazaWeeds")

def house(corner, yaw, rows, gl="A", gr="A", zb=GH, shops=False, far=False):
    """As Art/Street/houses.py builds its houses: rows from the roof down, seen from outside, left to right. corner: the front corner at the left as you face it."""
    M = Matrix.Translation((*corner, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); n = len(rows[-1]); rows = rows[::-1]; e = dict(collision=False) if far else {}
    for j, row in enumerate(rows):
        z = zb + (0 if j == 0 else H.GH * shops + (j - shops) * SH)
        for i, c in enumerate(row):
            if c != " ": p = M @ Vector((-(i + .5) * BW, 0, 0)); put1("Street" + H.KIND[c], (p.x, p.y, z), yaw, wet=True, **e)
        if j == len(rows) - 1 or not row.strip(): continue
        L = [i for i, c in enumerate(row) if c != " "]
        for s, g, i in ((1, gl, L[0]), (-1, gr, L[-1])):
            if row[i] in "RQXY": continue
            kind = g if (s > 0 and i == 0) or (s < 0 and i == n - 1) else "C"; x = -(i if s > 0 else i + 1) * BW; p = M @ Vector((x, 0 if s > 0 else -H.BACK, 0))
            for zz in ([z] if not (j == 0 and shops) else [z, z + H.GH - SH]): put1("StreetGable" + kind, (p.x, p.y, zz), yaw + (0 if s > 0 else 180), wet=True, **e)
def place():
    w = lambda n, at=(0, 0, 0), yaw=0, **e: put1("Area1" + n, at, yaw, wet=True, **e)
    w("YardNorthA", ((9.2 + 19.4) / 2, YN, 0), 180); w("YardNorthB", ((19.4 + 29.6) / 2, YN, 0), 180); w("YardWestA", (Y0, YN - 5.1, 0), -90); w("YardWestB", (Y0, YS + 5.1, 0), -90); w("YardEastA", (Y1, YS + 5.1, 0), 90); w("YardEastB", (Y1, YN - 5.1, 0), 90); w("YardSouthA", ((9.2 + 18.5) / 2, YS, 0)); w("YardSouthB", ((18.5 + 29.6) / 2, YS, 0))
    for n in ("YardGround0", "YardGround1", "YardGround2", "YardGround3", "YardDrain", "YardApron", "GalleryPillars", "GalleryParapets", "GalleryRoofA", "GalleryRoofB", "Dock", "DockRoof", "DockCage", "PlazaFloorW", "PlazaFloorE", "PlazaFloorN", "PlazaFloorS", "MetroSteps", "MetroWallW", "MetroWallE", "MetroCanopy", "PlazaRailing", "FarLand"): w(n)
    for n in ("PassageGround", "GalleryFloor", "PassageWest", "PassageEast", "PassageRoof", "ShutterFrame", "MetroLanding"): put1("Area1" + n, (0, 0, 0))
    put1("Area1GalleryRubbish", (0, 0, 0), collision=False); w("YardPuddles", shadow=False, collision=False)
    for n in ("YardWeeds0", "YardWeeds1", "YardWeeds2", "PlazaWeeds"): w(n, collision=False)
    w("PlazaPortal", (18.5, PY1, 0), 180); w("MetroTotem", (14.4, -62.4, 0), 14)
    for x, y, yaw, s in ((14.6, -36.6, 20, 1), (21.2, -44.6, 80, 1), (27.6, -28.0, 140, .9), (16.6, -27.2, 10, 1), (13.0, -59.4, 30, 1), (23.6, -70.0, 100, 1), (22.4, -59.0, 200, .9), (18.6, -55.8, 80, .8)): put1("StreetLeaves" + "AB"[int(x) % 2], (x, y, .006 + (yzf(x, y) if y > YS else 0)), yaw, scale=s, collision=False, wet=y > YS or y < PY1)
    for x, y, yaw in ((22.0, -31.6, 30), (13.2, -60.6, 70)): put1("StreetPapers", (x, y, .004), yaw, collision=False, wet=True)
    # the upper floors: the corner in the south-east is torn open, and the morning comes in there
    house((Y0, YN), 180, ["RRQR", "gcdb", "pvca", "bgew"]); house((Y0, YS), -90, ["RQRR", "cpdb", "bogd", "dqbe", "gwcp"]); house((Y1, YN), 90, ["RQ  ", "gdX ", "cbtY", "poas"]); house((Y1, YS), 0, ["  RQ", " Xcg", "Ytbd", "sogp"])
    house((10.85, PY1), 180, ["RQR", "cab", "dvc", "oea"]); put1("StreetShopShut", (13.4, PY1, 0), 180, wet=True); put1("StreetShopEntry", (23.6, PY1, 0), 180, wet=True)
    for s, x, ys in ((0, PX0, (-57.7, -67.2)), (180, PX1, (-67.2, -76.7))):
        for c, y in enumerate(ys):
            for j in range(4 if s == 0 else 3): put1("StreetGable" + (("ACBC", "CABA")[c] if s == 0 else ("BAC", "ACA")[c])[j], (x, y, -.1 + j * SH), s, wet=True)
    # the road down into the city, and what stands at its end
    house((32.5, -84.0), 90, ["RQYX ", "acdtX", "gbcas", "dogbc", "cadga", "KLEBK"], "C", "C", -2.4, True, True); house((7.5, -84.0 - 5 * BW), -90, [" XYRQ", "tspcq", "pqbpv", "cpadp", "EKLKB"], "C", "C", -2.6, True, True)
    house((33.0, -118.0), 90, ["XYQR", "tvac", "sbda", "bcad", "MKLE"], "C", "A", -4.9, True, True); house((6.5, -122.0 - 4 * BW), -90, ["RX  ", "atsY", "dbct", "cagb", "KBEL"], "B", "C", -5.0, True, True)
    z = lambda x, y: float(fz([[x, y]])[0])
    for n, x, y, yaw in (("CarB", 16.6, -86, 70), ("CarD", 23.4, -92, 110), ("Bus", 22.0, -108, 78), ("CarE", 14.2, -101, 95), ("Truck", 15.0, -124, 100), ("CarA", 25.0, -121, 60), ("HeapA", 9.5, -92, 10), ("HeapB", 29.8, -100, 60), ("HeapC", 27.5, -138, 80), ("HeapC", 11.0, -146, 30)): put1("Street" + n, (x, y, z(x, y) - .05), yaw, wet=True, collision=False)
    for x, y, yaw in ((12.2, -90, 0), (27.8, -104, 180), (12.2, -118, 0)): put1("StreetLamp", (x, y, z(x, y) - .05), yaw, wet=True, collision=False)
    for n in ("PlaneTower", "Plane"): put1("Street" + n, (*TOWER, -4.5), -90, collision=False)
    for n, x, y, yaw, s in SKY: put1("Street" + n, (x, y, -6.0), yaw, scale=s, collision=False)
