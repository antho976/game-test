"""Halden, outside the window. Run by build_home.py (and by city_facade.py, which photographs some of it for the far towers).

Nothing in the city is lit by lamps in the engine: it would cost too much. What light there is has been worked out here, corner by
corner, and stored with the mesh. Vertex colour on walls, metal and cloth: R warm light from windows and lamps, G cold light, B how open
the corner is to the sky (all as square roots, to keep the dark end fine). On windows: R how bright the room is, G 1 if it is lit by
tubes or screens, B which room. On lamps: the colour itself.

Space of every facade piece: x along the wall, y out of it, z up, z = 0 a floor. Everything is laid out on one building system:
bays of 5.10 m, storeys of 2.95 m, and the same pressed rounded rectangle for windows, hatches, balconies, trains and tanks."""
import bpy, math, random
from mathutils import Matrix, Vector, bvhtree, geometry
import kit
from kit import rr

SH, BW, STREET = 2.95, 5.10, -97.35                          # storey, bay, level of the street (floor 31 is z = 0)
FACE = 7.50                                                   # x of our own tower's outer skin
CELL = lambda x, y, w, h: (x / 2048, 1 - (y + h) / 2048, (x + w) / 2048, 1 - y / 2048)     # places on T_CityPrint_D
UPRIGHT = [CELL(i * 160 + 2, 2, 156, 956) for i in range(8)]; LONG = [CELL(1282, i * 160 + 2, 764, 156) for i in range(6)]; WASH = [CELL(i * 256, 962, 256, 508) for i in range(8)]
FAN, FLOOR31, HOARD, SHOPS = CELL(0, 1472, 288, 288), CELL(0, 1760, 288, 288), [CELL(290 + k * 288, 1474, 284, 572) for k in range(2)], [CELL(866, 1474 + k * 288, 1180, 284) for k in range(2)]
TALL = [1.0, 1.0, .9, .68, 1.0, 1.0, .64, .88]               # how much of its cell each garment hangs down


def arc(cx, cy, r, a0, a1, n): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


class Block:
    """Plain triangles, kept few, with their own light."""
    def __init__(self, name): self.name, self.V, self.F, self.UV, self.M, self.S, self.C, self.mats, self.lights, self.m, self.r = name, [], [], [], [], [], [], [], [], Matrix(), random.Random(name)
    def vert(self, p): self.V.append(self.m @ Vector(p)); return len(self.V) - 1
    def _face(self, idx, mat, uv, col, smooth, out):
        P = [self.V[i] for i in idx]; n = geometry.normal(P) if len(P) < 5 else sum((geometry.normal([P[0], P[i], P[i + 1]]) * geometry.area_tri(P[0], P[i], P[i + 1]) for i in range(1, len(P) - 1)), Vector())
        flip = out is not None and n.dot(self.m.to_3x3() @ Vector(out)) < 0; idx = idx[::-1] if flip else idx; P = P[::-1] if flip else P
        if uv is None:                                                                # metres, kept small so the engine's short UV numbers stay exact
            a = max(range(3), key=lambda i: abs(n[i])); i, j = [(1, 2), (0, 2), (0, 1)][a]; T = 2.16; oi, oj = math.floor(min(p[i] for p in P) / T) * T, math.floor(min(p[j] for p in P) / T) * T; uv = [(p[i] - oi, p[j] - oj) for p in P]
        else: uv = uv[::-1] if flip else uv
        if mat not in self.mats: self.mats.append(mat)
        self.F.append(tuple(idx)); self.UV.append(uv); self.M.append(self.mats.index(mat)); self.C.append(col); self.S.append(smooth)
    def face(self, pts, mat, uv=None, col=None, out=None): self._face([self.vert(p) for p in pts], mat, uv, col, False, out)
    def strip(self, loops, mat, inward=False, closed=True, smooth=True, col=None, axis=None):
        """Skins between loops of equal length."""
        R = [[self.vert(p) for p in l] for l in loops]; n = len(R[0]); ce = [sum((Vector(p) for p in l), Vector()) / n for l in loops]
        for a in range(len(R) - 1):
            for i in range(n if closed else n - 1):
                j = (i + 1) % n; q = [R[a][i], R[a][j], R[a + 1][j], R[a + 1][i]]; c = (Vector(loops[a][i]) + Vector(loops[a][j]) + Vector(loops[a + 1][j]) + Vector(loops[a + 1][i])) / 4; o = axis if axis is not None else (c - (ce[a] + ce[a + 1]) / 2) * (-1 if inward else 1)
                self._face(q, mat, None, col, smooth, o)
    def ring(self, a, b, mat, out=(0, 1, 0)):                                         # a flat band between two loops
        A, B = [self.vert(p) for p in a], [self.vert(p) for p in b]; n = len(A)
        for i in range(n): j = (i + 1) % n; self._face([A[i], A[j], B[j], B[i]], mat, None, None, False, out)
    def wall(self, outer, holes, mat, y=0.0, out=(0, 1, 0)):
        """A flat piece of facade with openings. Outlines are (x, z)."""
        P = [[Vector((x, z, 0)) for x, z in l] for l in [outer] + holes]; flat_ = [v for l in P for v in l]; idx = [self.vert((v.x, y, v.y)) for v in flat_]
        for t in geometry.tessellate_polygon(P): self._face([idx[i] for i in t], mat, None, None, False, out)
    def box(self, a, b, mat, skip="", col=None, uv=None):
        """Between two corners. skip: sides nobody sees, as in "xYz" (small: low side, capital: high side)."""
        (x0, y0, z0), (x1, y1, z1) = [[f(p, q) for p, q in zip(a, b)] for f in (min, max)]
        for k, o, q in (("x", (-1, 0, 0), [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)]), ("X", (1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]), ("y", (0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
                        ("Y", (0, 1, 0), [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]), ("z", (0, 0, -1), [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]), ("Z", (0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])):
            if k not in skip: self.face(q, mat, None, col, o)
    def tube(self, pts, r, mat, seg=5, cap=False):
        P = [Vector(p) for p in pts]; L, n = [], None
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); n = (n - t * n.dot(t)).normalized() if n is not None else t.orthogonal().normalized(); w = t.cross(n); rad = r(i / (len(P) - 1)) if callable(r) else r
            L.append([tuple(p + (n * math.cos(6.28319 * k / seg) + w * math.sin(6.28319 * k / seg)) * rad) for k in range(seg)])
        self.strip(L, mat)
        if cap: self.face(L[0], mat, out=P[0] - P[1]); self.face(L[-1], mat, out=P[-1] - P[-2])
    def lathe(self, prof, mat, at, seg=10, top=True):
        L = [[(at[0] + r * math.cos(6.28319 * k / seg), at[1] + r * math.sin(6.28319 * k / seg), at[2] + z) for k in range(seg)] for r, z in prof]; self.strip(L, mat)
        if top: self.face(L[-1], mat, out=(0, 0, 1))
    def card(self, a, b, c, d, cell, mat, col=None, both=False):
        """A picture from the sheet: bottom left, bottom right, top right, top left as it is read."""
        u0, v0, u1, v1 = cell; uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; self._face([self.vert(p) for p in (a, b, c, d)], mat, uv, col, False, None)
        if both: self._face([self.vert(p) for p in (b, a, d, c)], mat, uv, col, False, None)
    def refine(self, since, size):
        """Cuts up the big wall faces made since then, so that light from a lamp beside them has somewhere to land."""
        mats = self.mats.index("CityWall"); todo = [(self.F[i], self.UV[i]) for i in range(since, len(self.F)) if self.M[i] == mats and len(self.F[i]) == 3]; keep = [i for i in range(len(self.F)) if i < since or self.M[i] != mats or len(self.F[i]) != 3]
        for k in "F UV M S C".split(): setattr(self, k, [getattr(self, k)[i] for i in keep])
        mid = {}
        while todo:
            f, uv = todo.pop(); e = [(self.V[f[i]] - self.V[f[(i + 1) % 3]]).length for i in range(3)]; i = max(range(3), key=lambda k: e[k])
            if e[i] <= size: self.F.append(f); self.UV.append(uv); self.M.append(mats); self.S.append(False); self.C.append(None); continue
            a, b, c = f[i], f[(i + 1) % 3], f[(i + 2) % 3]; k = (min(a, b), max(a, b))
            if k not in mid: self.V.append((self.V[a] + self.V[b]) / 2); mid[k] = len(self.V) - 1
            m = mid[k]; ua, ub, uc = uv[i], uv[(i + 1) % 3], uv[(i + 2) % 3]; um = ((ua[0] + ub[0]) / 2, (ua[1] + ub[1]) / 2); todo += [((a, m, c), [ua, um, uc]), ((m, b, c), [um, ub, uc])]
    def light(self, at, out, area, cool, power=1.0): self.lights.append((self.m @ Vector(at), (self.m.to_3x3() @ Vector(out)).normalized() if out else None, area, cool, power))

    def done(self, hull=False, ao=1.5):
        tree = bvhtree.BVHTree.FromPolygons(self.V, [f for f, m in zip(self.F, self.M) if self.mats[m] not in ("CityRoom", "CityLamp", "CityCloth")] or [(0, 0, 0)])
        rays = [Vector((math.cos(2.39996 * i) * math.sqrt((i + .5) / 10), math.sin(2.39996 * i) * math.sqrt((i + .5) / 10), math.sqrt(1 - (i + .5) / 10))) for i in range(10)]; seen, cols = {}, []
        for f, m, c in zip(self.F, self.M, self.C):
            thin = self.mats[m] in ("CityCloth", "CityLeaf")
            if c is not None: cols += [(*c, 1)] * len(f); continue
            n = geometry.normal([self.V[i] for i in f[:4]]) if len(f) < 5 else geometry.normal([self.V[f[0]], self.V[f[len(f) // 3]], self.V[f[2 * len(f) // 3]]]); ce = sum((self.V[i] for i in f), Vector()) / len(f); q = Vector((0, 0, 1)).rotation_difference(n)
            for i in f:
                key = (i, thin, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in seen:
                    p = self.V[i]; w = ce - p; p = p + w * min(.3, .38 / max(w.length, .01)) + n * .015      # a little way in: corners are often buried in a rib
                    shut = sum(1 - h[3] / ao for h in (tree.ray_cast(p, q @ d, ao) for d in rays) if h[0] is not None) / len(rays); L = [0.0, 0.0]
                    for at, o, area, cool, power in self.lights:
                        v = at - p; d2 = v.length_squared
                        if d2 > 90: continue
                        d = math.sqrt(d2); v /= max(d, 1e-4); c1 = abs(v.dot(n)) * .7 if thin else v.dot(n); c2 = -v.dot(o) if o else .5
                        if c1 <= 0 or c2 <= 0: continue
                        h = tree.ray_cast(p + v * .03 if thin else p, v, d - .07)
                        if h[0] is None: L[cool] += power * area * c1 * c2 / (math.pi * d2 + area)
                    seen[key] = (math.sqrt(min(1, L[0])), math.sqrt(min(1, L[1])), math.sqrt(max(0, 1 - shut)), 1)
                cols.append(seen[key])
        me = bpy.data.meshes.new(self.name); me.from_pydata(self.V, [], self.F); uv = me.uv_layers.new(name="UV"); co = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        uv.data.foreach_set("uv", [c for f in self.UV for q in f for c in q]); co.data.foreach_set("color", [c for q in cols for c in q]); me.polygons.foreach_set("material_index", self.M); me.polygons.foreach_set("use_smooth", self.S)
        for m in self.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.update(); o = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(o); tris = sum(len(f) - 2 for f in self.F); TRIS[self.name] = tris; print(f"  {self.name}: {tris} tris, {self.mats}")
        if EXPORT: kit.export(o, None, "none")
        return o


TRIS, EXPORT = {}, True
loop = lambda w, h, r, n, x, z, y: [(px, y, pz) for px, pz in rr(w, h, r, n, x, z)]


# ================================================================ the building system

def window(b, x, z, lod, lit=None, w=3.2, h=1.45, rad=.28, deep=.22, zc=1.475, sash=True):
    """The pressed window every builder in Halden was sent. Returns its outline, to be cut out of the wall."""
    r = b.r; n = (2, 4, 8)[lod]; c = z + zc; lit = (r.random() < .50) if lit is None else lit; cool = int(r.random() < .24); br = r.uniform(.30, 1.0) if lit else r.choice((0, 0, .03, .06))
    b.strip([loop(w, h, rad, n, x, c, .022 if lod else .0), loop(w, h, rad, n, x, c, -deep)], "CityWall", inward=True)
    if lod: e = .055; b.ring(loop(w + 2 * e, h + 2 * e, rad + e, n, x, c, .022), loop(w, h, rad, n, x, c, .022), "CityMetal"); b.strip([loop(w + 2 * e, h + 2 * e, rad + e, n, x, c, .0), loop(w + 2 * e, h + 2 * e, rad + e, n, x, c, .022)], "CityMetal")
    f = .06; b.ring(loop(w, h, rad, n, x, c, -deep + .06), loop(w - 2 * f, h - 2 * f, rad - f, n, x, c, -deep + .06), "CityMetal")
    if lod: b.strip([loop(w - 2 * f, h - 2 * f, rad - f, n, x, c, -deep + .06), loop(w - 2 * f, h - 2 * f, rad - f, n, x, c, -deep)], "CityMetal", inward=True)
    g = rr(w - 2 * f, h - 2 * f, rad - f, n, x, c); b.face([(px, -deep, pz) for px, pz in g], "CityRoom", [(.5 - (px - x) / 4.6, (pz - z) / 2.7) for px, pz in g], (br, cool, r.random()), (0, 1, 0))
    if w > 2:
        b.box((x + .59, -deep, c - h / 2 + .02), (x + .66, -deep + .075, c + h / 2 - .02), "CityMetal", "yzZ")
        if lod and sash: b.ring(loop(.86, 1.25, .19, n, x + 1.09, c, -deep + .045), loop(.76, 1.15, .15, n, x + 1.09, c, -deep + .045), "CityMetal")
    if lit: b.light((x, -deep + .01, c), (0, 1, 0), w * h * .85, cool, br * 1.15)
    if lod: b.box((x - w / 2 + .15, 0, c - h / 2 - .10), (x + w / 2 - .15, .10, c - h / 2 - .06), "CityMetal", "y")
    e = .054 if lod else 0; return rr(w + 2 * e, h + 2 * e, rad + e, n, x, c), lit                 # the cut is hidden under the edge of the frame


def cooler(b, x, z, lod, y=0.0):
    """Cooling unit on two brackets."""
    n = 2 if lod else 1; b.strip([loop(.86, .58, .08, n, x, z, y + .07), loop(.86, .58, .08, n, x, z, y + .38)], "CityEnamel"); b.face(loop(.86, .58, .08, n, x, z, y + .38), "CityEnamel", out=(0, 1, 0))
    q = .25; fx = x + .12; b.card((fx + q, y + .385, z - q), (fx - q, y + .385, z - q), (fx - q, y + .385, z + q), (fx + q, y + .385, z + q), FAN, "CityCloth")
    if lod:
        for s in (-.3, .3): b.box((x + s - .02, y, z - .36), (x + s + .02, y + .40, z - .31), "CityMetal", "y"); b.face([(x + s, y, z - .36), (x + s, y + .34, z - .36), (x + s, y, z - .62)], "CityMetal", out=(1, 0, 0)); b.face([(x + s, y, z - .36), (x + s, y + .34, z - .36), (x + s, y, z - .62)], "CityMetal", out=(-1, 0, 0))
        b.tube([(x - .43, y + .2, z + .1), (x - .55, y + .2, z + .1), (x - .60, y + .06, z + .16), (x - .60, y - .02, z + .34)], .022, "CityMetal", 4)


def washing(b, x0, x1, y, z, n, big=1.0):
    """A line across, with what is on it."""
    r = b.r; b.tube([(x0, y, z), ((x0 + x1) / 2, y, z - .05), (x1, y, z)], .006, "CityMetal", 3); x = x0 + .12
    for _ in range(n):
        k = r.randrange(8); w = r.uniform(.55, .72) * big * (1.5 if k in (3, 4, 6) else 1); h = w * (1.25 if k in (3, 4, 6) else 1.9) * 1.0
        if x + w > x1: break
        t = r.uniform(-.06, .06); b.card((x + w, y + t, z - .02 - h), (x, y + t, z - .02 - h), (x, y, z - .02), (x + w, y, z - .02), WASH[k], "CityCloth"); x += w + r.uniform(.02, .3)


def skin(b, z, holes, lod, top=SH, mat="CityWall"):
    """One storey of one bay: the panel, its floor edge."""
    b.wall([(-BW / 2, z), (BW / 2, z), (BW / 2, z + top), (-BW / 2, z + top)], holes, mat)
    b.box((-BW / 2, 0, z - .16), (BW / 2, .07, z + .05), "CityWall", "yxX")


def rib(b, z0, z1, lod): b.box((-BW / 2 - .17, 0, z0), (-BW / 2 + .17, .17, z1), "CityWall", "yzZ")


def storey_window(b, z, lod, extra=True):
    r = b.r; o, lit = window(b, 0, z, lod); skin(b, z, [o], lod)
    if r.random() < .35: n = (1, 2, 4)[lod]; L = loop(3.1, .44, .10, n, 0, z + .37, .03); b.strip([loop(3.1, .44, .10, n, 0, z + .37, 0), L], "CityPaint"); b.face(L, "CityPaint", out=(0, 1, 0))
    if not extra: return
    q = r.random()
    if q < .42: cooler(b, r.choice((-1.0, -.4, .7, 1.1)), z + .40, lod)
    if .36 < q < .56 and lod: washing(b, -1.5, 1.5, .42, z + .72, 4, .8); [b.tube([(s * 1.5, 0, z + .60), (s * 1.5, .46, z + .72)], .012, "CityMetal", 3) for s in (-1, 1)]
    if .62 < q < .74: b.box((-1.1, .02, z + .62), (.4, .24, z + .76), "CityPaint", "y"); [b.card((x + .22, .13, z + .72), (x - .22, .13, z + .72), (x - .22, .13, z + 1.0), (x + .22, .13, z + 1.0), (WASH[7][0] + .03, WASH[7][1] + .1, WASH[7][0] + .06, WASH[7][1] + .13), "CityLeaf", both=True) for x in (-.8, -.45, -.1, .2)] if lod else None
    if .74 < q < .86: s = r.choice((-1, 1)) * 1.95; dish(b, (s, .12, z + r.uniform(1.0, 2.0)), .34, lod)
    if q > .80: w = r.uniform(.35, .95); b.box((-1.5, -.15, z + 2.16 - w), (1.5, -.10, z + 2.19), "CityEnamel", "yZxX")                # a shutter part of the way down
    if lod and r.random() < .4: x = r.choice((-2.15, 2.15)); b.box((x - .09, 0, z + 1.2), (x + .09, .09, z + 1.5), "CityMetal", "y"); b.tube([(x, .04, z + 1.5), (x + .03, .03, z + 2.2), (x, .04, z + SH)], .014, "CityMetal", 3)


def dish(b, at, r0, lod):
    x, y, z = at; n = 8 if lod else 6; L = []
    for q, d in ((.15, 0), (.7, .05), (1.0, .12)): L.append([(x + r0 * q * math.cos(6.2832 * k / n), y + d + .10 + .10 * math.sin(6.2832 * k / n), z + r0 * q * math.sin(6.2832 * k / n)) for k in range(n)])
    b.strip(L, "CityEnamel", axis=(0, 1, .1)); b.strip([[(p[0], p[1] - .012, p[2]) for p in l] for l in L], "CityEnamel", axis=(0, -1, -.1)); b.face(L[0], "CityEnamel", out=(0, 1, 0)); b.tube([(x, 0, z - .1), (x, y + .12, z)], .02, "CityMetal", 3); b.tube([(x, y + .12, z - r0 * .9), (x, y + .42, z - .05)], .010, "CityMetal", 3)


def storey_loggia(b, z, lod):
    """A balcony pressed into the facade."""
    r = b.r; n = (2, 4, 8)[lod]; w, h, rad, d = 4.35, 2.35, .34, 1.25; c = z + 1.30; skin(b, z, [rr(w, h, rad, n, 0, c)], lod); b.strip([loop(w, h, rad, n, 0, c, 0), loop(w, h, rad, n, 0, c, -d)], "CityWall", inward=True)
    sub = b.m; b.m = sub @ Matrix.Translation((0, -d, 0)); lit = r.random() < .6; o, lit = window(b, r.choice((-.55, .55)), z, min(lod, 1), lit, 2.7, 1.95, .26, .10, 1.22, False); b.wall(rr(w, h, rad, n, 0, c), [o], "CityPaint"); b.m = sub
    z0, z1 = z + .16, z + 1.06; holes = [rr(1.05, .30, .15, (1, 2, 4)[lod], x, z + .62) for x in (-1.3, 0, 1.3)]; b.wall([(-w / 2, z0), (w / 2, z0), (w / 2, z1), (-w / 2, z1)], holes, "CityWall", .05); b.wall([(-w / 2, z0), (w / 2, z0), (w / 2, z1), (-w / 2, z1)], holes, "CityWall", -.04, (0, -1, 0))
    if lod: [b.strip([[(x, .05, q) for x, q in o_], [(x, -.04, q) for x, q in o_]], "CityWall", inward=True) for o_ in holes]
    b.box((-w / 2, -.06, z1), (w / 2, .07, z1 + .05), "CityMetal", "xX")
    if r.random() < .55: cool = int(r.random() < .3); b.box((-.22, -.75, z + 2.44), (.22, -.62, z + 2.475), "CityLamp", "Z", (.55, .85, 1.0) if cool else (1.0, .58, .26)); b.light((0, -.68, z + 2.40), None, .55, cool, 7.0)
    if r.random() < .75: washing(b, -2.0, 2.0, -.35, z + 2.22, r.randint(3, 6))
    if r.random() < .5: cooler(b, r.choice((-1.6, 1.6)), z + .5, 0, -.95)
    if r.random() < .5: x = r.uniform(-1.6, 1.2); b.box((x, -.8, z + .13), (x + r.uniform(.4, .8), -.4, z + r.uniform(.9, 1.5)), r.choice(("CityPaint", "CityEnamel", "CityMetal")), "z")


def storey_balcony(b, z, lod):
    """One bolted on afterwards."""
    r = b.r; o, lit = window(b, 0, z, lod, None if r.random() < .5 else True); skin(b, z, [o], lod); w, d = 3.9, 1.15; k = 3 if lod else 1; path = [(w / 2, .0)] + arc(w / 2 - .25, d - .25, .25, 0, 90, k) + arc(-w / 2 + .25, d - .25, .25, 90, 180, k) + [(-w / 2, .0)]
    b.face([(x, y, z + .02) for x, y in path], "CityWall", out=(0, 0, 1)); b.face([(x, y, z - .16) for x, y in path], "CityWall", out=(0, 0, -1)); b.strip([[(x, y, z - .16) for x, y in path], [(x, y, z + .02) for x, y in path]], "CityWall", closed=False)
    if r.random() < .55:
        m = r.choice(("CityPaint", "CityWall", "CityEnamel")); inn = [(x * .975, max(0, y - .05)) for x, y in path]; a, e = z + .10, z + .98
        b.strip([[(x, y, a) for x, y in path], [(x, y, e) for x, y in path]], m, closed=False); b.strip([[(x, y, a) for x, y in inn], [(x, y, e) for x, y in inn]], m, inward=True, closed=False); b.strip([[(x, y, e) for x, y in path], [(x, y, e) for x, y in inn]], "CityMetal", closed=False, axis=(0, 0, 1))
    else:
        for q in (.14, .98): b.tube([(x, y, z + q) for x, y in path], .022 if q > .5 else .014, "CityMetal", 3)
        L = [Vector((x, y, 0)) for x, y in path]; run = [0]; [run.append(run[-1] + (q - p).length) for p, q in zip(L, L[1:])]; bars = 30 if lod else 12
        for i in range(bars):
            s = run[-1] * (i + .5) / bars; j = max(q for q in range(len(L) - 1) if run[q] <= s); p = L[j].lerp(L[j + 1], (s - run[j]) / (run[j + 1] - run[j])); t = .011 if lod else .02; b.tube([(p.x, p.y, z + .14), (p.x, p.y, z + .98)], t, "CityMetal", 3)
    if r.random() < .65: washing(b, -1.7, 1.7, .85, z + 2.05, r.randint(3, 5)); [b.tube([(s * 1.75, .85, z + .9), (s * 1.75, .85, z + 2.1)], .014, "CityMetal", 3) for s in (-1, 1)]
    if r.random() < .5: cooler(b, r.choice((-1.35, 1.35)), z + .42, 0, .1)
    if r.random() < .5: x = r.uniform(-1.5, .9); b.box((x, .5, z + .02), (x + r.uniform(.4, .9), .95, z + r.uniform(.5, 1.2)), r.choice(("CityPaint", "CityEnamel")), "z")
    if r.random() < .3: b.face([(-1.95, 0, z + 2.5), (1.95, 0, z + 2.5), (1.95, 1.2, z + 2.28), (-1.95, 1.2, z + 2.28)], "CityEnamel", out=(0, 0, 1)); b.face([(-1.95, 0, z + 2.49), (1.95, 0, z + 2.49), (1.95, 1.2, z + 2.27), (-1.95, 1.2, z + 2.27)], "CityEnamel", out=(0, 0, -1))


def storey_stair(b, z, lod):
    """The stairs: open to the air, always lit, the same on every floor."""
    n = (2, 4, 8)[lod]; w, h, rad, d = 3.5, 2.15, .34, 1.7; c = z + 1.62; o = rr(w, h, rad, n, 0, c); skin(b, z, [o], lod); b.strip([loop(w, h, rad, n, 0, c, 0), loop(w, h, rad, n, 0, c, -d)], "CityWall", inward=True); b.face(loop(w, h, rad, n, 0, c, -d), "CityPaint", out=(0, 1, 0))
    def flight(xa, za, xb, zb, y0, y1):
        for s, off in (((0, 0, 1), 0), ((0, 0, -1), -.22)): b.face([(xa, y0, za + off), (xb, y0, zb + off), (xb, y1, zb + off), (xa, y1, za + off)], "CityWall", out=s)
        b.face([(xa, y1, za), (xb, y1, zb), (xb, y1, zb - .22), (xa, y1, za - .22)], "CityWall", out=(0, 1, 0)); b.tube([(xa, y1 - .05, za + .9), (xb, y1 - .05, zb + .9)], .025, "CityMetal", 4 if lod else 3)
        if lod: [b.tube([(xa + (xb - xa) * t, y1 - .05, za + (zb - za) * t), (xa + (xb - xa) * t, y1 - .05, za + (zb - za) * t + .9)], .012, "CityMetal", 3) for t in (.1, .3, .5, .7, .9)]
    flight(-1.5, z + .55, 1.1, z + 2.02, -1.65, -.95); flight(1.5, z + 2.02, -1.1, z + 3.5 - .85, -.85, -.15) if False else None
    b.box((.9, -1.65, z + 1.90), (1.74, -.1, z + 2.02), "CityWall", "X"); b.box((-.6, -1.02, z + 2.60), (.6, -.96, z + 2.64), "CityLamp", "Z", (.72, 1.0, .95)); b.light((0, -.99, z + 2.56), None, 1.5, 1, 9.0)
    b.tube([(-1.74, -.08, z + 1.45), (1.74, -.08, z + 1.45)], .03, "CityMetal", 4); b.tube([(-1.74, -.08, z + 1.12), (1.74, -.08, z + 1.12)], .02, "CityMetal", 3)


def storey_service(b, z, lod):
    """Where everything goes up and down."""
    r = b.r; o, lit = window(b, 1.55, z, lod, None, .95, .95, .22, .16, 1.65, False); skin(b, z, [o], lod, mat="CityWall"); n = 2 if lod else 1
    b.strip([[(x, y, q) for x, y in rr(1.0, .74, .14, n, -1.45, .40)] for q in (z, z + SH)], "CityEnamel"); b.strip([[(x, y, q) for x, y in rr(1.08, .82, .16, n, -1.45, .40)] for q in (z + .30, z + .40)], "CityMetal")
    if lod: b.ring([(x, y, z + .40) for x, y in rr(1.08, .82, .16, n, -1.45, .40)], [(x, y, z + .40) for x, y in rr(1.0, .74, .14, n, -1.45, .40)], "CityMetal", (0, 0, 1))
    for x, q, y in ((-.62, .10, .17), (-.36, .065, .13), (-.14, .065, .13), (.10, .045, .10), (.26, .03, .08)): b.tube([(x, y, z), (x, y, z + SH)], q, "CityMetal" if q != .065 else "CityPaint", 6 if lod else 4)
    b.box((-.75, 0, z + 1.1), (.34, .05, z + 1.16), "CityMetal", "y")
    if lod:
        for k in range(4): x = .55 + k * .05; b.tube([(x, .05, z), (x + .03 * math.sin(k * 2.1), .07, z + 1.0), (x - .02, .05, z + 2.0), (x, .05, z + SH)], .014, "CityMetal", 3)
        b.box((.46, 0, z + 2.0), (.80, .12, z + 2.45), "CityEnamel", "y")
    if r.random() < .6: b.strip([loop(.5, .5, .1, n, 1.55, z + .55, 0), loop(.5, .5, .1, n, 1.55, z + .55, .34)], "CityMetal"); b.face(loop(.5, .5, .1, n, 1.55, z + .55, .34), "CityMetal", out=(0, 1, 0))


KINDS = ("WWWW", "WLWW", "BBBB", "SSSS", "DDDD", "LLLL", "WBWB", "WWLW")
def fill(b, z, kind, lod): dict(W=storey_window, L=storey_loggia, B=storey_balcony, S=storey_stair, D=storey_service)[kind](b, z, lod)
def bay(name, kinds, lod):
    """Four storeys of one bay, the piece the near towers are stacked from. Its foot is z = 0."""
    b = Block(name); b.r = random.Random(name.rstrip("L"))
    for k, c in enumerate(kinds): fill(b, k * SH, c, lod)
    rib(b, 0, 4 * SH, lod); return b.done()


def bay_far(name, part, off, balconies):
    """The same four storeys for the foot of the near towers: the photograph, with only what sticks out of it built."""
    b = Block(name); relief(b, (BW / 2, 0), (-BW / 2, 0), 0, 4 * SH, part, off); rib(b, 0, 4 * SH, 0)
    for k in range(4):
        z = k * SH; b.box((-BW / 2 + .17, 0, z - .14), (BW / 2 - .17, .07, z + .05), "CityWall", "yxX")
        if balconies: b.box((-1.95, 0, z - .14), (1.95, 1.1, z + .02), "CityWall", "y"); b.box((-1.95, 1.0, z + .02), (1.95, 1.1, z + .95), b.r.choice(("CityPaint", "CityWall", "CityEnamel")), "z"); b.card((b.r.uniform(.2, 1.6), .7, z + .9), (b.r.uniform(-1.6, -.2), .7, z + .9), (-1.0, .7, z + 2.1), (1.0, .7, z + 2.1), WASH[b.r.randrange(8)], "CityCloth")
        elif b.r.random() < .7: x = b.r.uniform(-1.2, 1.2); b.box((x - .43, .05, z + .12), (x + .43, .38, z + .70), "CityEnamel", "y")
    return b.done()


# ================================================================ roofs

def rod(b, a, c, r, seg=3, mat="CityMetal"): b.tube([a, c], r, mat, seg)
def tank(b, x, y, z, r, h):
    for s in (-1, 1):
        for t in (-1, 1): rod(b, (x + s * r * .7, y + t * r * .7, z), (x + s * r * .6, y + t * r * .6, z + 1.9), .06, 4)
        rod(b, (x - r * .7, y + s * r * .7, z + .2), (x + r * .7, y + s * r * .7, z + 1.6), .03); rod(b, (x + s * r * .7, y - r * .7, z + .2), (x + s * r * .7, y + r * .7, z + 1.6), .03)
    b.lathe([(r * .75, 1.75), (r * .96, 1.85), (r, 2.0), (r, 1.9 + h * .5), (r * 1.015, 1.9 + h * .5 + .03), (r, 1.9 + h * .5 + .08), (r, 1.9 + h), (r * .86, 2.05 + h), (.25, 2.2 + h)], "CityPaint", (x, y, z), 14); rod(b, (x + r + .1, y, z), (x + r + .1, y, z + 2.1 + h), .03); rod(b, (x + r + .35, y, z), (x + r + .35, y, z + 2.1 + h), .03); [rod(b, (x + r + .1, y, z + .4 * k), (x + r + .35, y, z + .4 * k), .015) for k in range(1, int((2.1 + h) / .4))]
def plant(b, x, y, z, w, d, h, fans, lod=1):
    n = 2; b.box((x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + .25), "CityMetal", "zZ"); P = lambda q: [(px, py, z + q) for px, py in rr(w, d, .16, n, x, y)]; b.strip([P(.25), P(h)], "CityEnamel"); b.face(P(h), "CityEnamel", out=(0, 0, 1))
    for i in range(fans):
        cx = x - w / 2 + w * (i + .5) / fans; q = min(w / fans, d) * .42; b.lathe([(q * 1.08, h), (q * 1.08, h + .22), (q, h + .24)], "CityMetal", (cx, y, z), 12, False); b.card((cx - q, y - q, z + h + .10), (cx + q, y - q, z + h + .10), (cx + q, y + q, z + h + .10), (cx - q, y + q, z + h + .10), FAN, "CityCloth")
    for s in (-1, 1): b.box((x - w * .42, y + s * (d / 2 + .004), z + .5), (x + w * .42, y + s * (d / 2 + .012), z + h - .25), "CityMetal", "xXzZ")
def mast(b, x, y, z, h):
    q = .28
    for s, t in ((-1, -1), (1, -1), (0, 1)): rod(b, (x + s * q, y + t * q, z), (x + s * q * .35, y + t * q * .35, z + h), .03)
    for k in range(int(h / 1.2)):
        a, c = k * 1.2, (k + 1) * 1.2; f = lambda v: q * (1 - .65 * v / h); rod(b, (x - f(a), y - f(a), z + a), (x + f(c), y - f(c), z + c), .012); rod(b, (x + f(a), y - f(a), z + a), (x, y + f(c), z + c), .012); rod(b, (x, y + f(a), z + a), (x - f(c), y - f(c), z + c), .012)
    for k in range(3): g = 6.283 * k / 3 + .4; rod(b, (x, y, z + h * .8), (x + math.cos(g) * h * .35, y + math.sin(g) * h * .35, z), .008)
    rod(b, (x, y, z + h), (x, y, z + h + 1.6), .018); b.box((x - .09, y - .09, z + h + .05), (x + .09, y + .09, z + h + .25), "Beacon", "z", (1, 1, 1))
    for k in range(3): g = 2.1 * k; zz = z + h * (.55 + .13 * k); px, py = x + math.cos(g) * .42, y + math.sin(g) * .42; b.box((px - .10, py - .10, zz), (px + .10, py + .10, zz + 1.3), "CityEnamel")
def hut(b, x, y, z, w, d, h, lit=True, yaw=0, mat="CityWall"):
    s = b.m; b.m = s @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); n = 3
    o = rr(.95, 2.05, .14, n, 0, 1.06); b.wall([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], [o], mat, d / 2); b.box((-w / 2, -d / 2, 0), (w / 2, d / 2, h), mat, "Yz"); b.strip([loop(.95, 2.05, .14, n, 0, 1.06, d / 2), loop(.95, 2.05, .14, n, 0, 1.06, d / 2 - .12)], mat, inward=True); b.face(loop(.95, 2.05, .14, n, 0, 1.06, d / 2 - .12), "CityPaint", out=(0, 1, 0)); b.box((-w / 2 - .12, -d / 2 - .12, h), (w / 2 + .12, d / 2 + .35, h + .12), "CityMetal")
    if lit: b.box((-.16, d / 2, 2.26), (.16, d / 2 + .12, 2.36), "CityLamp", "y", (1, .62, .30)); b.light((0, d / 2 + .25, 2.24), None, 1.4, 0, 1.0)
    b.m = s
def shack(b, x, y, z, w, d, yaw):
    """Somebody lives up here: sheets and boards, a light on."""
    r = b.r; s = b.m; b.m = s @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); h = 2.3; o, _ = window(b, -w * .18, 0, 0, True, 1.5, .85, .18, .08, 1.45, False) if False else (None, 1); g = rr(1.5, .85, .18, 2, -w * .18, 1.45)
    b.wall([(-w / 2, 0), (w / 2, 0), (w / 2, h + .3), (-w / 2, h)], [g], "CityPaint", d / 2); b.face([(px, d / 2 - .05, pz) for px, pz in g], "CityRoom", [(.5 - (px + w * .18) / 4.6, pz / 2.7) for px, pz in g], (.95, 0, r.random()), (0, 1, 0)); b.light((-w * .18, d / 2 - .02, 1.45), (0, 1, 0), 1.2, 0, 1.2)
    b.box((-w / 2, -d / 2, 0), (w / 2, d / 2, h), "CityPaint", "YzZ"); b.face([(-w / 2 - .25, -d / 2 - .25, h + .02), (w / 2 + .25, -d / 2 - .25, h + .32), (w / 2 + .25, d / 2 + .5, h + .32), (-w / 2 - .25, d / 2 + .5, h + .02)], "CityEnamel", out=(0, 0, 1)); b.face([(-w / 2 - .25, -d / 2 - .25, h), (w / 2 + .25, -d / 2 - .25, h + .30), (w / 2 + .25, d / 2 + .5, h + .30), (-w / 2 - .25, d / 2 + .5, h)], "CityEnamel", out=(0, 0, -1))
    rod(b, (w * .3, 0, h), (w * .3, 0, h + 1.2), .08, 5); b.m = s
def lines(b, x, y, z, L, n, yaw=0):
    s = b.m; b.m = s @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for e in (-1, 1): rod(b, (e * L / 2, 0, 0), (e * L / 2, 0, 2.1), .03, 4); rod(b, (e * L / 2, -n * .35, 2.05), (e * L / 2, n * .35, 2.05), .02)
    for k in range(n): q = (k - (n - 1) / 2) * .7; washing(b, -L / 2, L / 2, q, 2.05, 9); 
    b.m = s
def beds(b, x, y, z, n):
    for k in range(n):
        px = x + k * 1.5; b.box((px - .55, y - 1.5, z), (px + .55, y + 1.5, z + .42), "CityPaint", "z")
        for j in range(8): yy = y - 1.3 + j * .37; t = b.r.uniform(.25, .6); b.card((px - .5, yy, z + .40), (px + .5, yy + .1, z + .40), (px + .5, yy + .1, z + .4 + t), (px - .5, yy, z + .4 + t), (WASH[7][0] + .03, WASH[7][1] + .1, WASH[7][0] + .06, WASH[7][1] + .13), "CityLeaf", both=True)
    g = "CityMetal"; w = n * 1.5
    for e in (-1.7, 1.7): rod(b, (x - .8, y + e, z), (x - .8, y + e, z + 2.0), .03); rod(b, (x + w - .7, y + e, z), (x + w - .7, y + e, z + 2.0), .03); rod(b, (x - .8, y + e, z + 2), (x + w - .7, y + e, z + 2), .02)
    for q in range(4): yy = y - 1.2 + q * .8; b.box((x + w / 2 - .8, yy, z + 1.96), (x + w / 2 - .5, yy + .05, z + 2.0), "CityLamp", "Z", (1, .45, .62))
    b.light((x + w / 2 - .65, y, z + 1.9), None, 2.4, 0, .8)


def deck(b, hx, hy, z=0.0):
    """Roof with its upstand, rounded at the corners like everything else."""
    P = lambda g, q: [(x, y, z + q) for x, y in rr(2 * hx + .5 - g, 2 * hy + .5 - g, 1.0, 4)]; b.strip([P(0, -.9), P(0, 1.05)], "CityWall"); b.strip([P(.06, 1.05), P(.06, 1.13)], "CityMetal") if False else None; b.ring(P(0, 1.05), P(.7, 1.05), "CityMetal", (0, 0, 1)); b.strip([P(.7, 1.05), P(.7, 0)], "CityWall", inward=True); b.face(P(.7, .0), "CityRoof", out=(0, 0, 1)); b.ring(P(0, -.9), P(1.4, -.9), "CityWall", (0, 0, -1))


def roof_busy():
    """The roof we look down on: plant, tanks, a garden, somebody's home, washing in the rain."""
    b = Block("SM_CityRoofBusy"); hx, hy = 10.2, 12.75; deck(b, hx, hy); r = b.r
    hut(b, 3.0, 6.6, 0, 4.2, 3.4, 2.9, True, 115); plant(b, 6.0, -5.2, 0, 4.6, 2.0, 1.7, 3); plant(b, 6.4, -8.6, 0, 3.0, 1.8, 1.5, 2); plant(b, .6, -9.6, 0, 2.2, 1.6, 1.3, 1); tank(b, 7.4, 10.2, 0, 1.35, 2.4); tank(b, 4.0, 10.6, 0, 1.15, 2.0)
    shack(b, -5.6, -7.0, 0, 5.0, 3.4, 62); shack(b, -1.8, -4.4, 0, 3.0, 2.4, 100); beds(b, -8.0, 1.2, 0, 4); lines(b, -5.6, 7.6, 0, 6.5, 3, 8); mast(b, 8.6, 1.6, 0, 8.4); mast(b, -8.8, 11.4, 0, 5.0); dish(b, (8.2, -1.0, 1.1), 1.0, 1); dish(b, (7.0, 3.8, 1.0), .7, 1)
    b.strip([[(x, y + 0, z) for x, z in rr(.8, .7, .16, 2, 2.4, .9)] for y in (-8.6, 4.6)], "CityEnamel"); [b.box((2.0, y, 0), (2.8, y + .08, .55), "CityMetal", "z") for y in (-7, -3, 1, 4)]
    for x, q in ((9.2, .09), (9.5, .06), (9.0, .05)): b.tube([(x, -11.8, .25), (x, 11.8, .25)], q, "CityPaint", 5)
    for k in range(5): x, y = -8.6 + k * 1.1, 4.2; b.face([(x, y, .35), (x + 1.0, y, .35), (x + 1.0, y + 1.4, 1.15), (x, y + 1.4, 1.15)], "CityMetal", out=(0, -.5, 1)); b.face([(x, y, .34), (x + 1.0, y, .34), (x + 1.0, y + 1.4, 1.14), (x, y + 1.4, 1.14)], "CityMetal", out=(0, .5, -1))
    for _ in range(16): x, y = r.uniform(-9, 1.5), r.uniform(-11, 11); w = r.uniform(.3, .9); b.box((x, y, 0), (x + w, y + r.uniform(.3, .9), r.uniform(.25, .8)), r.choice(("CityPaint", "CityEnamel", "CityMetal")), "z")
    b.tube([(-9.4, -11, 3.2), (-5, -3, 2.7), (-8.8, 11.4, 4.4)], .012, "CityMetal", 3); b.tube([(3, 5, 3.4), (-2, -3.6, 2.8), (-5.6, -6, 2.9)], .012, "CityMetal", 3)
    n = 9                                                                             # a string of bulbs over the garden
    for i in range(n): t = i / (n - 1); x, y, z = -8.8 + 6.2 * t, 3.4 - 1.2 * t, 2.7 - .5 * math.sin(math.pi * t); b.box((x - .035, y - .035, z - .09), (x + .035, y + .035, z), "CityLamp", "", (1, .60, .28)); b.light((x, y, z - .1), None, .10, 0, 1) if i % 2 == 0 else None
    b.tube([(-8.8, 3.4, 2.72), (-5.7, 2.8, 2.2), (-2.6, 2.2, 2.72)], .008, "CityMetal", 3); return b.done(ao=2.5)


def roof_plain():
    b = Block("SM_CityRoofPlain"); deck(b, 10.2, 12.75); hut(b, 4.0, 3.0, 0, 4.4, 5.0, 3.1, True, 90); plant(b, 4.0, -6.4, 0, 5.4, 2.4, 1.9, 3); plant(b, -4.4, 8.4, 0, 3.0, 2.0, 1.6, 2); tank(b, -2.4, 3.6, 0, 1.5, 2.6); mast(b, -7.4, -9.6, 0, 10.0); mast(b, 8.2, 10.4, 0, 6.0)
    b.strip([[(x, y, z) for x, z in rr(.9, .8, .18, 2, -1.2, .9)] for y in (-9, 2)], "CityEnamel"); dish(b, (-8.4, 2.2, 1.0), 1.1, 1); return b.done(ao=2.5)


# ================================================================ towers further off

def relief(b, p, q, z0, z1, part, off, out=0.0):
    """A wall of the photographed facade (city_facade.py): 8 bays by 8 storeys to a picture, two pictures on the sheet, which repeats."""
    (x0, y0), (x1, y1) = p, q; L = math.dist(p, q); n = ((y1 - y0) / L, -(x1 - x0) / L, 0); u0 = (off % 8) / 8; u1 = u0 + round(L / BW) / 8; v1 = .5 * part + .5; v0 = v1 - .5 * (z1 - z0) / (8 * SH); x0, x1, y0, y1 = x0 + n[0] * out, x1 + n[0] * out, y0 + n[1] * out, y1 + n[1] * out
    b.face([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], "Facade", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], (1, 1, 1), n)
def slab_tower(b, cx, cy, nx, ny, top, part, detail, yaw=0.0, depth=150.0):
    """A whole building, its foot lost in the street."""
    r = b.r; s = b.m; b.m = s @ Matrix.Translation((cx, cy, top)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); hx, hy = nx * BW / 2, ny * BW / 2; e = .45; C = [(hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy)]; foot = -depth
    for i in range(4):
        p, q = C[i], C[(i + 1) % 4]; relief(b, p, q, foot, 0, part, r.randrange(8))
        if detail:
            d = Vector((q[0] - p[0], q[1] - p[1])).normalized(); o = Vector((d.y, -d.x)); L = math.dist(p, q); F = lambda u, v, z: (p[0] + d.x * u + o.x * v, p[1] + d.y * u + o.y * v, z)
            for k in range(1, int(L / BW)):                                             # ribs, and stacks of balconies on some of them
                u = k * BW; b.face([F(u - .2, .3, foot), F(u + .2, .3, foot), F(u + .2, .3, 0), F(u - .2, .3, 0)], "CityWall", out=(o.x, o.y, 0)); [b.face([F(u + g * .2, 0, foot), F(u + g * .2, .3, foot), F(u + g * .2, .3, 0), F(u + g * .2, 0, 0)], "CityWall", out=(d.x * g, d.y * g, 0)) for g in (-1, 1)]
            if detail > 1:
                for k in r.sample(range(int(L / BW)), 2 if i in (1, 2) else 1):
                    u = (k + .5) * BW
                    for j in range(16):
                        z = -(j + 1) * SH; m = r.choice(("CityPaint", "CityWall", "CityEnamel", "CityMetal")); A, B_ = F(u - 1.9, .0, 0), F(u + 1.9, 1.1, 0); lit = r.random() < .25
                        for (a0, a1, n_) in (((u - 1.9, 1.1), (u + 1.9, 1.1), (o.x, o.y, 0)), ((u - 1.9, 0), (u - 1.9, 1.1), (-d.x, -d.y, 0)), ((u + 1.9, 1.1), (u + 1.9, 0), (d.x, d.y, 0))): b.face([F(*a0, z - .15), F(*a1, z - .15), F(*a1, z + .95), F(*a0, z + .95)], m, out=n_)
                        b.face([F(u - 1.9, 0, z - .15), F(u + 1.9, 0, z - .15), F(u + 1.9, 1.1, z - .15), F(u - 1.9, 1.1, z - .15)], "CityWall", out=(0, 0, -1))
    if detail: [b.box((x - e, y - e, foot), (x + e, y + e, .6), "CityWall", "zZ") for x, y in C]
    if detail: deck(b, hx, hy)
    else: b.box((-hx - .3, -hy - .3, -.6), (hx + .3, hy + .3, .9), "CityWall", "z"); 
    if detail > 1: plant(b, hx * .4, -hy * .5, 0, 4.4, 2.2, 1.9, 2); hut(b, -hx * .2, hy * .35, 0, 4.2, 4.6, 3.2, True, r.choice((0, 90, 180, 270))); tank(b, -hx * .5, -hy * .45, 0, 1.4, 2.4); mast(b, hx * .6, hy * .6, 0, 9)
    else:
        for _ in range(3): w, d_ = r.uniform(2.5, hx), r.uniform(2.5, hy); x, y = r.uniform(-hx * .4, hx * .4), r.uniform(-hy * .4, hy * .4); b.box((x - w / 2, y - d_ / 2, .0), (x + w / 2, y + d_ / 2, r.uniform(2.5, 5)), "CityWall", "z")
        if r.random() < .7: x, y = r.uniform(-hx * .5, hx * .5), r.uniform(-hy * .5, hy * .5); h = r.uniform(5, 14); rod(b, (x, y, 0), (x, y, h), .10); b.box((x - .22, y - .22, h), (x + .22, y + .22, h + .4), "Beacon", "z", (1, 1, 1))
    b.m = s


def spire():
    """The Safety Office. It can be seen from everywhere."""
    b = Block("SM_CitySpire"); z = -110
    for k, (w, h) in enumerate(((46, 150), (38, 70), (28, 60), (16, 46))):
        P = lambda q, g=0: [(x, y, q) for x, y in rr(w - g, w - g, w * .22, 4)]; L = [P(z), P(z + h)]; b.strip(L, "CityWall"); b.ring(P(z + h), P(z + h, w * .5), "CityMetal", (0, 0, 1)); b.face(P(z + h, w * .5), "CityMetal", out=(0, 0, 1))
        for i in range(4):
            for u in (-.28, -.14, 0, .14, .28):                                          # seams of cold light
                s = b.m; b.m = Matrix.Rotation(math.pi / 2 * i, 4, "Z"); x = u * w; b.box((x - .35, w / 2 - .1, z + 6), (x + .35, w / 2 + .25, z + h - 4), "CityLamp", "yzZ", (.10, .26, .30)); b.m = s
            s = b.m; b.m = Matrix.Rotation(math.pi / 2 * i, 4, "Z"); b.box((-w * .30, w / 2, z + h - 2.2), (w * .30, w / 2 + .6, z + h - 1.2), "CityLamp", "y", (.35, .80, .85)); b.m = s
        z += h
    rod(b, (0, 0, z), (0, 0, z + 42), 1.0, 6); [b.box((-.8, -.8, z + q), (.8, .8, z + q + 1.2), "Beacon", "", (1, 1, 1)) for q in (8, 24, 42)]; return b.done(ao=4)


# ================================================================ between the towers

def viaduct(name, fine):
    """Night line, 25.5 m of it: girder, parapets with the same rounded openings, rails, wires, one pier."""
    b = Block(name); L = 25.5; G = [(-1.0, -2.3), (1.0, -2.3), (1.75, -1.1), (2.35, -.75), (2.35, -.5), (-2.35, -.5), (-2.35, -.75), (-1.75, -1.1)]; b.strip([[(x, y, z) for x, z in G] for y in (-L / 2, -L / 6, L / 6, L / 2)], "CityWall", smooth=False)
    for s in (-1, 1):
        if not fine: b.box((s * 2.18, -L / 2, -.5), (s * 2.32, L / 2, .62), "CityWall", "zyY")
        for k in range(5 if fine else 0):                                                 # parapet panels
            y = -L / 2 + (k + .5) * L / 5; sv = b.m; b.m = Matrix.Translation((s * 2.25, y, 0)) @ Matrix.Rotation(-s * math.pi / 2, 4, "Z"); w = L / 5 - .06; H_ = [rr(1.5, .34, .17, 3, q, .02) for q in (-1.4, 1.4)]
            for o, yy in ((1, .07), (-1, -.07)): b.wall([(-w / 2, -.5), (w / 2, -.5), (w / 2, .55), (-w / 2, .55)], H_, "CityWall", yy, (0, o, 0))
            b.box((-w / 2, -.10, .55), (w / 2, .10, .62), "CityMetal", "z"); b.m = sv
        b.tube([(s * 2.45, -L / 2, -.95), (s * 2.45, L / 2, -.95)], .07, "CityMetal", 5); b.tube([(s * 2.45, -L / 2, -1.15), (s * 2.45, L / 2, -1.15)], .045, "CityPaint", 4)
        b.box((s * .72 - .04, -L / 2, -.5), (s * .72 + .04, L / 2, -.36), "CityMetal", "zyY"); b.tube([(s * 2.05, -L / 2, .40), (s * 2.05, L / 2, .40)], .03, "CityMetal", 3)
    for k in range(34 if fine else 0): y = -L / 2 + (k + .5) * .75; b.box((-1.25, y - .12, -.5), (1.25, y + .12, -.44), "CityWall", "zxX") if k % 1 == 0 else None
    for s in (-1, 1): b.tube([(s * 2.25, 0, -.4), (s * 2.25, 0, 4.9)], .10, "CityMetal", 6)           # portal for the wire
    b.box((-2.4, -.09, 4.75), (2.4, .09, 4.95), "CityMetal"); b.tube([(-.9, 0, 4.75), (0, 0, 4.0), (.9, 0, 4.75)], .025, "CityMetal", 3); b.tube([(0, -L / 2, 4.35), (0, -L / 4, 4.05), (0, 0, 4.0 + .9), (0, L / 4, 4.05), (0, L / 2, 4.35)], .014, "CityMetal", 3) if False else None
    b.tube([(0, -L / 2, 3.98), (0, L / 2, 3.98)], .012, "CityMetal", 3); b.tube([(0, y, 4.15 + .55 * (2 * abs(y) / L - 0) ** 2 if False else 4.7 - .5 * (1 - (2 * abs(y) / L)) if False else 4.65 - .45 * math.sin(math.pi * (abs(y) / (L / 2)))) for y in [L * (i / 8 - .5) for i in range(9)]], .012, "CityMetal", 3)
    for s in (-1, 1): b.box((s * 2.1 - .22, -.5, 3.9), (s * 2.1 + .22, .5, 4.0), "CityLamp", "Z", (1, .50, .20)); b.light((s * 2.1, 0, 3.85), None, 3.0, 0, 1.0)
    P = lambda w, d, z: [(x, y, z) for x, y in rr(w, d, .45, 3)]; b.strip([P(4.0, 2.2, -2.3), P(3.6, 2.0, -2.9), P(2.1, 1.9, -4.2), P(2.1, 1.9, -40), P(2.1, 1.9, -78)], "CityWall"); b.ring(P(4.0, 2.2, -2.3), P(2.0, 1.2, -2.3), "CityWall", (0, 0, 1))
    b.tube([(1.15, .4, -2.5), (1.15, .4, -78)], .09, "CityMetal", 5); b.tube([(1.10, -.3, -2.5), (1.10, -.3, -78)], .05, "CityPaint", 4); return b.done()


def bridge():
    """A closed footbridge, 20.4 m, from tower to tower. Along x."""
    b = Block("SM_CityBridge"); L, w, h = 20.4, 2.9, 2.9; B_ = lambda x, g=0: [(x, y, z) for y, z in rr(w + g, h + g, .7, 3, 0, 1.45)]; n = 4; seg = L / n
    for k in range(n):
        x0 = -L / 2 + k * seg
        for s in (-1, 1):
            sv = b.m; b.m = Matrix.Translation((x0 + seg / 2, s * w / 2, 0)) @ Matrix.Rotation(0 if s > 0 else math.pi, 4, "Z"); o = rr(4.3, 1.15, .36, 4, 0, 1.6); b.wall([(-seg / 2, .70), (seg / 2, .70), (seg / 2, 2.25), (-seg / 2, 2.25)], [o], "CityEnamel"); b.strip([[(x, 0, z) for x, z in o], [(x, -.1, z) for x, z in o]], "CityMetal", inward=True)
            b.face([(x, -.1, z) for x, z in o], "CityRoom", [(.5 - x / 4.6, z / 2.7) for x, z in o], (1.0, 1, .45 + .1 * k), (0, 1, 0)); b.box((.6, -.1, 1.03), (.68, 0, 2.17), "CityMetal", "yzZ"); b.m = sv
        for a, c in (((w / 2, .70), (w / 2 - .7, 0)), ((w / 2, 2.25), (w / 2 - .7, 2.9))):
            for s in (-1, 1): b.face([(x0, s * a[0], a[1]), (x0 + seg, s * a[0], a[1]), (x0 + seg, s * c[0], c[1]), (x0, s * c[0], c[1])], "CityEnamel", out=(0, s, -1 if c[1] < 1 else 1))
        b.strip([B_(x0 - .09, .16), B_(x0 + .09, .16)], "CityMetal"); b.ring(B_(x0 + .09, .16), B_(x0 + .09), "CityMetal", (1, 0, 0)); b.ring(B_(x0 - .09, .16), B_(x0 - .09), "CityMetal", (-1, 0, 0))
    for z, o in ((0, -1), (2.9, 1)): b.face([(-L / 2, -w / 2 + .7, z), (L / 2, -w / 2 + .7, z), (L / 2, w / 2 - .7, z), (-L / 2, w / 2 - .7, z)], "CityRoof" if o > 0 else "CityEnamel", out=(0, 0, o))
    for s in (-.6, .6): b.tube([(-L / 2, s, -.9), (L / 2, s, -.9)], .09, "CityMetal", 4); [b.tube([(-L / 2 + k * L / 12, s, -.9 if k % 2 else 0), (-L / 2 + (k + 1) * L / 12, s, 0 if k % 2 else -.9)], .05, "CityMetal", 3) for k in range(12)]
    b.tube([(-L / 2, .3, 3.05), (L / 2, .3, 3.05)], .10, "CityPaint", 5); b.tube([(-L / 2, -.2, 3.02), (L / 2, -.2, 3.02)], .06, "CityMetal", 4); return b.done()


def signs():
    for i in range(8):                                                               # blades, read from both sides, held out from the wall at y = 0
        b = Block(f"SM_CityBlade{i}"); w, h, t = 1.5, 9.0, .34; y0 = .55; P = lambda g, x: [(x, y, z) for y, z in rr(w + g, h + g, .30, 3, y0 + w / 2, 0)]; b.strip([P(.12, -t / 2), P(.12, t / 2)], "CityMetal")
        for s in (-1, 1):
            b.ring(P(.12, s * t / 2), P(-.02, s * t / 2), "CityMetal", (s, 0, 0)); q = P(-.02, s * t / 2 - s * .03); u0, v0, u1, v1 = UPRIGHT[i]; b.face(q, "CitySign", [(u0 + (u1 - u0) * ((y - y0) / w if s > 0 else 1 - (y - y0) / w), v0 + (v1 - v0) * (z / h + .5)) for _, y, z in q], (1, 1, 1), (s, 0, 0))
        for z in (-3.6, 0, 3.6): b.box((-.06, 0, z - .06), (.06, y0, z + .06), "CityMetal", "yY")
        b.done()
    for i in range(6):                                                               # boards on a wall, facing y
        b = Block(f"SM_CityBoard{i}"); w, h = 7.4, 1.55; P = lambda g, y: loop(w + g, h + g, .22, 3, 0, 0, y); b.strip([P(.14, .1), P(.14, .42)], "CityMetal"); b.ring(P(.14, .42), P(-.02, .42), "CityMetal"); q = P(-.02, .39); u0, v0, u1, v1 = LONG[i]; b.face(q, "CitySign", [(u0 + (u1 - u0) * (.5 - x / w), v0 + (v1 - v0) * (z / h + .5)) for x, _, z in q], (1, 1, 1), (0, 1, 0)); [b.box((x - .05, -1.4, q - .05), (x + .05, .1, q + .05), "CityMetal", "yY") for x in (-3, 0, 3) for q in (-.45, .45)]; b.done()
    b = Block("SM_CityHoarding")
    for k in range(2): x = (k - .5) * 4.6; w, h = 4.2, 8.4; b.strip([loop(w + .2, h + .2, .3, 3, x, 0, 0), loop(w + .2, h + .2, .3, 3, x, 0, .3)], "CityMetal"); b.ring(loop(w + .2, h + .2, .3, 3, x, 0, .3), loop(w, h, .25, 3, x, 0, .3), "CityMetal"); q = loop(w, h, .25, 3, x, 0, .28); u0, v0, u1, v1 = HOARD[k]; b.face(q, "CitySign", [(u0 + (u1 - u0) * (.5 - (a - x) / w), v0 + (v1 - v0) * (c / h + .5)) for a, _, c in q], (1, 1, 1), (0, 1, 0))
    b.done()
    # The public screens. Slot BroadcastTower has the whole picture, 16 by 9, from corner to corner.
    b = Block("SM_CityScreen"); w, h = 14.4, 8.1; P = lambda g, y: loop(w + g, h + g, .35 + g / 2, 4, 0, 0, y); b.strip([P(.9, .1), P(.9, .75)], "CityMetal"); b.ring(P(.9, .75), P(.0, .75), "CityMetal"); b.strip([P(0, .75), P(0, .62)], "CityMetal", inward=True); b.ring(P(.9, .1), P(-2, .1), "CityMetal", (0, -1, 0))
    b.face([(w / 2, .63, -h / 2), (-w / 2, .63, -h / 2), (-w / 2, .63, h / 2), (w / 2, .63, h / 2)], "BroadcastTower", [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 1, 1), (0, 1, 0))
    for x in (-5, 0, 5): b.box((x - .12, 0, -h / 2 - 1.2), (x + .12, .2, h / 2 + .8), "CityMetal"); [b.box((x - .08, -1.5, z - .08), (x + .08, 0, z + .08), "CityMetal", "yY") for z in (-h / 2 - 1.0, 0, h / 2 + .5)]
    b.box((-w / 2, .1, -h / 2 - 1.1), (w / 2, 1.2, -h / 2 - 1.0), "CityMetal"); b.tube([(-w / 2, 1.2, -h / 2 - .1), (w / 2, 1.2, -h / 2 - .1)], .03, "CityMetal", 3); [b.tube([(x, 1.2, -h / 2 - 1), (x, 1.2, -h / 2 - .1)], .02, "CityMetal", 3) for x in (-7, -5, -3, -1, 1, 3, 5, 7)]; b.done()


def street():
    """One sheet. The material draws the roads, lanes, lamps and traffic on it from where it is in the world."""
    b = Block("SM_CityGround"); n = 4; S_ = 900.0; q = 2 * S_ / n
    for i in range(n):
        for j in range(n): x, y = -S_ + i * q, -S_ + j * q; b.face([(x, y, 0), (x + q, y, 0), (x + q, y + q, 0), (x, y + q, 0)], "CityStreet", [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 1, 1), (0, 0, 1))
    b.done()
    b = Block("SM_CityShops"); L = 25.5                                               # faces y
    for k in range(2):
        x = (k - .5) * L / 2; u0, v0, u1, v1 = SHOPS[k]; b.face([(x + L / 4, .1, .0), (x - L / 4, .1, 0), (x - L / 4, .1, 3.1), (x + L / 4, .1, 3.1)], "CitySign", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], (.8, 1, 1), (0, 1, 0))
        b.face([(x + L / 4, .1, 3.3), (x - L / 4, .1, 3.3), (x - L / 4, 2.6, 3.0), (x + L / 4, 2.6, 3.0)], "CityPaint", out=(0, 0, 1)); b.box((x - L / 4, .1, 2.86), (x + L / 4, 2.6, 3.0), "CityMetal", "yz")
        for j in range(4): q = x - L / 4 + (j + .5) * L / 8; b.tube([(q, 2.5, 0), (q, 2.5, 3.0)], .06, "CityMetal", 4)
    b.done()


def sky():
    """Low cloud, all the way round and well below the street, so there is no edge to find."""
    b = Block("SM_CitySky"); R, n = 1000.0, 32; L = []
    for e in (-32, -14, -5, 0, 4, 10, 20, 34, 52, 72): L.append([(R * math.cos(math.radians(e)) * math.cos(6.28319 * k / n), R * math.cos(math.radians(e)) * math.sin(6.28319 * k / n), R * math.sin(math.radians(e))) for k in range(n)])
    b.strip(L, "CitySky", inward=True, col=(1, 1, 1)); b.face(L[-1], "CitySky", None, (1, 1, 1), (0, 0, -1)); b.done()


def home_face():
    """Our own floor, the one above and the one below, from outside. Origin at the centre of our window's bay, on our floor."""
    b = Block("SM_CityHome"); b.r = random.Random(77); base = b.m
    for k in (-1, 0, 1):
        for i in range(-4, 5):
            b.m = Matrix.Translation((i * BW, 0, k * SH)); near = abs(i) < 2; since = len(b.F)
            if i == 0 and k == 0:                                                       # ours: the opening is real and the frame is SM_WindowFrame
                o = rr(3.18, 1.43, .275, 8, 0, 1.475); skin(b, 0, [rr(3.308, 1.558, .334, 8, 0, 1.475)], 2); b.strip([[(x, .022, z) for x, z in o], [(x, -.252, z) for x, z in o]], "CityWall", inward=True); e = .055; b.ring(loop(3.2 + 2 * e, 1.45 + 2 * e, .28 + e, 8, 0, 1.475, .022), loop(3.18, 1.43, .275, 8, 0, 1.475, .022), "CityMetal"); b.strip([loop(3.2 + 2 * e, 1.45 + 2 * e, .28 + e, 8, 0, 1.475, 0), loop(3.2 + 2 * e, 1.45 + 2 * e, .28 + e, 8, 0, 1.475, .022)], "CityMetal"); b.light((0, -.12, 1.475), (0, 1, 0), 3.6, 0, 1.2)
                b.box((-1.45, 0, .65), (1.45, .10, .69), "CityMetal", "y"); b.card((-1.74, .012, 2.17), (-2.30, .012, 2.17), (-2.30, .012, 2.73), (-1.74, .012, 2.73), FLOOR31, "CityCloth")
                cooler(b, -1.05, .38, 1); b.tube([(1.95, .03, 0), (1.93, .05, .9), (1.98, .03, 1.8), (1.95, .04, SH)], .012, "CityMetal", 4); [b.box((1.91, 0, z), (1.99, .05, z + .03), "CityMetal", "y") for z in (.3, 1.2, 2.1)]
                L = loop(.26, .16, .05, 4, -1.70, 2.45, .16); b.strip([loop(.26, .16, .05, 4, 2.22, 2.42, 0), loop(.26, .16, .05, 4, 2.22, 2.42, .11)], "CityMetal"); b.face(loop(.21, .11, .04, 4, 2.22, 2.42, .112), "CityLamp", None, (1, .66, .36), (0, 1, 0)); b.light((2.22, .30, 2.38), None, .30, 0, 11)
            else: fill(b, 0, {-4: "S", 4: "D"}.get(i) or {(0, 1): "W", (0, -1): "L", (1, 0): "W", (-1, 0): "L", (1, 1): "B", (-1, -1): "W", (1, -1): "W", (-1, 1): "W"}.get((i, k), "W" if (i + k) % 3 else "B"), 2 if near else 1)
            if abs(i) + abs(k) < 2: b.refine(since, .55)
            rib(b, 0, SH, 1)
    b.m = base; b.box((4.5 * BW - .17, 0, -SH), (4.5 * BW + .17, .17, 2 * SH), "CityWall", "yzZ")
    # Things strung along the front over the years.
    for z, y in ((2.80, .20), (2.74, .22), (-.34, .20)): b.tube([(x, y + .015 * math.sin(x * 1.7), z - .10 * abs(math.sin(math.pi * x / BW + math.pi / 2))) for x in [(-4.5 + 9 * i / 36) * BW for i in range(37)]], .013, "CityMetal", 3)
    b.tube([(4.35, .16, -SH), (4.35, .16, 2 * SH)], .055, "CityPaint", 8); b.tube([(-4.2, .14, -SH), (-4.2, .14, 2 * SH)], .05, "CityMetal", 8); return b.done()


def rest():
    """The rest of our own tower: its corners, sides and roof."""
    b = Block("SM_CityOwnTower"); top = 2 * SH + 12 * SH; hx, hy = 10.2, 4.5 * BW; C = [(hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)]
    for i in range(3): relief(b, C[i + 1], C[i], STREET, top, i % 2, 3 * i)
    for x, y in C: b.box((x - .5, y - .5, STREET), (x + .30, y + .5, top + .4), "CityWall", "z")
    b.m = Matrix.Translation((0, 0, top)); deck(b, hx, hy); plant(b, 5, -10, 0, 5, 2.4, 1.9, 3); tank(b, 6.5, 8, 0, 1.6, 3.0); tank(b, 6.5, 12, 0, 1.6, 3.0); mast(b, 7.5, 17, 0, 14); mast(b, 8.0, -18, 0, 9); hut(b, 2, 0, 0, 6, 5, 3.4, True, -90); return b.done(ao=2.5)


def letters(name, text, size, mat, legs):
    """A roof sign: letters with sides, standing on a steel frame. Faces -x, like the old ones."""
    import os
    c = bpy.data.curves.new(name, "FONT"); c.body, c.size, c.extrude, c.align_x = text, size, .12, "CENTER"; c.resolution_u = 3
    try: c.font = bpy.data.fonts.load(os.path.join(os.environ.get("UE_ROOT", os.path.expanduser("~/Applications/UE_5.9.0")), "Engine/Content/Slate/Fonts/Roboto-Bold.ttf"))
    except RuntimeError: pass
    o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); m = kit.xf((0, 0, 0), (90, 0, -90)); b = Block(name); w = max(abs(v.co.x) for v in me.vertices); h = max(v.co.y for v in me.vertices)
    for f in me.polygons:
        front = f.normal.z > .5; b.face([tuple(m @ me.vertices[i].co) for i in f.vertices], mat if front else "CityMetal", None, (1, 1, 1) if front else None, tuple(m.to_3x3() @ f.normal))
    bpy.data.objects.remove(o); n = max(3, int(2 * w / 3.2))
    for i in range(n + 1):
        y = -w + 2 * w * i / n; b.tube([(.42, y, -legs), (.42, y, h + .2)], .06, "CityMetal", 4); b.tube([(1.9, y, -legs), (.42, y, h * .7)], .045, "CityMetal", 3)
    for z in (-.15, h * .5, h + .1): b.tube([(.36, -w - .2, z), (.36, w + .2, z)], .05, "CityMetal", 4)
    b.box((-.15, -w - .2, -.5), (.9, w + .2, -.42), "CityMetal"); return b.done()


def train():
    """Five cars of the night line. Runs along y."""
    b = Block("SM_Train"); w, L, h = 2.8, 18.6, 3.3
    for k in range(5):
        y0 = k * 19.0; P = lambda y, g=0: [(x, y, z) for x, z in rr(w - g, h - g, .55, 4, 0, .55 + h / 2)]; a, c = y0 - L / 2, y0 + L / 2; b.strip([P(a, .5), P(a + .3, .08), P(a + .6), P(c - .6), P(c - .3, .08), P(c, .5)], "CityEnamel"); b.face(P(a, .5), "CityMetal", out=(0, -1, 0)); b.face(P(c, .5), "CityMetal", out=(0, 1, 0))
        for s in (-1, 1):
            sv = b.m; b.m = Matrix.Translation((s * (w / 2 + .012), y0, 0)) @ Matrix.Rotation(-s * math.pi / 2, 4, "Z")
            for j in range(6): x = -7.4 + j * 2.95; dr = j in (1, 4); o = rr(1.25 if dr else 2.2, 1.9 if dr else 1.0, .24, 3, x, 2.0 if dr else 2.3); b.face([(px, 0, pz) for px, pz in o], "CityMetal", out=(0, 1, 0)); g = rr(1.05 if dr else 2.06, .9 if dr else .86, .20, 3, x, 2.35 if dr else 2.3); b.face([(px, .008, pz) for px, pz in g], "TrainLight", out=(0, 1, 0), col=(1, 1, 1))
            b.box((-L / 2 + .6, 0, 1.18), (L / 2 - .6, .006, 1.34), "SignRust", "yxXzZ", (1, 1, 1)) if False else b.face([(-L / 2 + .6, .004, 1.16), (L / 2 - .6, .004, 1.16), (L / 2 - .6, .004, 1.36), (-L / 2 + .6, .004, 1.36)], "CityPaint", out=(0, 1, 0)); b.m = sv
        b.box((-1.1, a + .8, .12), (1.1, c - .8, .62), "CityMetal", "Z"); b.box((-.8, y0 - 5, 3.85), (.8, y0 - 1.5, 4.15), "CityMetal", "z"); b.box((-.8, y0 + 2, 3.85), (.8, y0 + 5.5, 4.10), "CityMetal", "z")
    b.face([(x, -L / 2 - .01, z) for x, z in rr(1.9, .95, .3, 3, 0, 2.5)], "TrainLight", out=(0, -1, 0), col=(.5, .5, .5)); return b.done()


def build():
    for i, k in enumerate(KINDS): bay(f"SM_CityBay{i}", k, 1); bay(f"SM_CityBay{i}L", k, 0)
    for i in range(6): bay_far(f"SM_CityBayF{i}", i % 2, (1, 2, 4, 0, 7, 6)[i], i in (0, 4, 5))
    roof_busy(); roof_plain(); viaduct("SM_CityViaduct", True); viaduct("SM_CityViaductL", False); bridge(); signs(); street(); sky(); home_face(); rest(); spire(); train()
    letters("SM_SignQuay", "NORTH QUAY", 2.6, "SignRust", .9); letters("SM_SignHalden", "HALDEN", 5.2, "SignTeal", 4.2)
    # Near towers are stacked from bays on the sides that can be seen; this is the rest of them.
    for name, sides in (("SM_CityCoreA", "XY"), ("SM_CityCoreB", "Xy"), ("SM_CityCoreC", "XYy")):
        b = Block(name); hx, hy = 10.2, 12.75; P = dict(X=((hx, -hy), (hx, hy)), Y=((hx, hy), (-hx, hy)), y=((-hx, -hy), (hx, -hy)))
        for i, s in enumerate(sides): relief(b, *P[s], -142, 0, i % 2, 2 * i)
        for x in (-hx, hx):
            for y in (-hy, hy): b.box((x - .42, y - .42, -142), (x + .42, y + .42, 0), "CityWall", "zZ")
        b.done()
    for i, (nx, ny, part) in enumerate(((4, 5, 0), (5, 4, 1), (3, 8, 1))): b = Block(f"SM_CityMid{i}"); slab_tower(b, 0, 0, nx, ny, 0, part, 2); b.done(ao=3)
    for i in range(4):                                                                  # a whole city block, 59 x 52
        b = Block(f"SM_CityBlock{i}"); r = b.r
        for cx, cy in ((-17, -14), (-18, 15), (3, 1), (19, -14), (18, 14)): slab_tower(b, cx + r.uniform(-2, 2), cy + r.uniform(-1.5, 1.5), r.choice((2, 3, 3, 4)), r.choice((2, 3, 4, 4)), r.choice((-58, -44, -36, -30, -22, -14, -4, 8, 22, 40)) + r.uniform(-4, 4), r.randrange(2), 0, r.uniform(-4, 4))
        b.done(ao=4)
    print("  one of each:", sum(TRIS.values()), "tris")


# ================================================================ where it all stands. World is the room's: x out of the window, our floor z = 0

def layout(put, WY):
    r = random.Random(8); P = {}
    def place(what, x, y, z, yaw=0.0, scale=1.0, **swap): P.setdefault((what, tuple(sorted(swap.items()))), []).append([round(x, 3), round(y, 3), round(z, 3), round(yaw, 2), scale])
    FAR = {0: 1, 1: 1, 2: 0, 3: 3, 4: 1, 5: 5, 6: 4, 7: 2}                             # the cheap piece that looks most like it
    def facade(cx, cy, yaw, side, top, plan, swap, high, low=-46):
        """Stacks bays on one side of a tower. side: degrees from +y. plan: what stands in each bay, as bay numbers to choose from. high: how far down the finer pieces go."""
        a = math.radians(yaw + side); half = 12.75 if side in (0, 180) else 10.2; n = len(plan)
        for i, kinds in enumerate(plan):
            t = (i - (n - 1) / 2) * BW; z = top - 4 * SH
            while z > STREET - 1:
                fine = z + 4 * SH > high; k = r.choice(kinds); place(f"SM_CityBay{k}" + ("" if fine else "L") if z + 4 * SH > low else f"SM_CityBayF{FAR[k]}", cx + t * math.cos(a) - half * math.sin(a), cy + t * math.sin(a) + half * math.cos(a), z, yaw + side, **swap); z -= 4 * SH
    LEVEL = lambda k: STREET + 4 * SH * k                                               # floors line up all over the city
    W_, B_, S_, D_, L_, M_ = (0, 7, 1), (2, 6), (3,), (4,), (5, 1), (0, 1, 6, 7)
    warm, rust, pale = dict(CityWall="CityWallWarm"), dict(CityPaint="CityPaintRust"), dict(CityWall="CityWallPale", CityPaint="CityPaintOchre")
    # Our own tower.
    place("SM_CityHome", FACE, WY, 0, -90); place("SM_CityOwnTower", FACE - 10.2, WY, 0)
    plan = [S_, M_, L_, W_, W_, M_, B_, W_, D_]
    for i, kinds in enumerate(plan):
        y = WY - (i - 4) * BW
        for k in range(3): place(f"SM_CityBay{r.choice(kinds)}" + ("" if abs(i - 4) < 3 and k < 1 else "L"), FACE, y, 2 * SH + k * 4 * SH, -90)
        for k in range(8): n = r.choice(kinds); place(f"SM_CityBay{n}" + ("" if abs(i - 4) < 3 and k < 1 else "L") if k < 4 else f"SM_CityBayF{FAR[n]}", FACE, y, -SH - (k + 1) * 4 * SH, -90)
    # The two we look out between.
    T1 = (53.3, 23.6, 7); facade(*T1, 90, LEVEL(10), [D_, B_, W_, L_, S_], rust, -11); facade(*T1, 180, LEVEL(10), [M_, S_, B_, W_], rust, 9); place("SM_CityCoreA", T1[0], T1[1], LEVEL(10), T1[2], **rust); place("SM_CityRoofPlain", T1[0], T1[1], LEVEL(10), T1[2])
    T2 = (61.3, -23.0, -5); facade(*T2, 90, LEVEL(7), [L_, W_, D_, B_, M_], warm, -27); facade(*T2, 0, LEVEL(7), [B_, M_, S_, W_], warm, -27); place("SM_CityCoreB", T2[0], T2[1], LEVEL(7), T2[2], **warm); place("SM_CityRoofBusy", T2[0], T2[1], LEVEL(7), T2[2])
    # Behind the gap: the tower that carries HALDEN, and the big screen over its shoulder.
    T3 = (100.5, -2.6, 3); facade(*T3, 90, LEVEL(7), [M_, B_, S_, W_, L_], pale, 99, -34); place("SM_CityCoreC", T3[0], T3[1], LEVEL(7), T3[2], **pale); place("SM_CityRoofPlain", T3[0], T3[1], LEVEL(7), T3[2] + 180)
    place("SM_CityMid0", 156, -6.4, LEVEL(10) + 2, 2); place("SM_CityScreen", 156 - 10.6, -6, LEVEL(10) - 6.6, 92, 1.65)
    # Up and down the avenue, where the glass lets you look when your cheek is against it.
    R1 = (58.5, 64.5, -4); facade(*R1, 90, LEVEL(9), [W_, S_, M_, B_, W_], pale, 99, -34); facade(*R1, 180, LEVEL(9), [B_, W_, D_, M_], pale, 99, -34); place("SM_CityCoreA", R1[0], R1[1], LEVEL(9), R1[2], **pale); place("SM_CityRoofPlain", R1[0], R1[1], LEVEL(9), R1[2])
    L1 = (57.5, -63.5, 4); facade(*L1, 90, LEVEL(11), [B_, W_, L_, S_, M_], {}, 99, -34); facade(*L1, 0, LEVEL(11), [W_, D_, B_, M_], {}, 99, -34); place("SM_CityCoreB", L1[0], L1[1], LEVEL(11), L1[2]); place("SM_CityRoofPlain", L1[0], L1[1], LEVEL(11), L1[2])
    for x, y, z, yaw, m, s in ((60, 107, -12, 3, 0, warm), (61, 146, 26, -4, 1, {}), (59, -106, 9, -3, 1, rust), (62, -147, -22, 4, 0, pale), (104, 42, -20, 6, 1, warm), (118, 84, 12, -5, 2, {}), (116, -50, 31, 9, 0, rust), (104, -98, -8, -4, 2, pale), (140, 34, 38, -8, 0, {}), (158, -62, -18, 5, 2, warm), (102, 128, -34, 3, 0, {}), (108, -140, 18, 2, 1, {}),
                              (-6, 45, 22, 0, 0, pale), (-3.5, 78, -20, 2, 1, rust), (2, 116, 31, -3, 0, {}), (-4, -39, -16, -2, 0, rust), (-1.5, -72, 37, 3, 1, {}), (1, -112, 2, 0, 2, warm), (-44, 12, 63, 5, 2, {}), (-52, -38, 49, -6, 0, warm), (-40, 58, 30, 8, 1, {}), (-58, -86, 24, 3, 2, pale), (-62, 96, 58, -5, 0, {})): place(f"SM_CityMid{m}", x, y, z, yaw, **s)
    for kx in range(-7, 9):                                                             # and the rest of it, block after block
        for ky in range(-8, 9):
            x, y = 29 + 95 * kx + 47.5, 1 + 88 * ky - 44
            if (-100 < x < 170 and -170 < y < 170) or math.hypot(x - 7, y - 2) > 720 or (kx == 3 and ky == 4): continue
            place(f"SM_CityBlock{r.randrange(4)}", x, y, r.choice((-16, -6, 0, 6, 14, 24)) + .03 * min(400, abs(x)), r.choice((0, 180)), 1.0, **r.choice((warm, rust, pale, {}, {})))
    place("SM_CitySpire", 362, 262, 0, 20)
    for k in range(-13, 14): place("SM_CityViaduct" + ("" if abs(k) < 4 else "L"), 37.35, k * 25.5 + 2, -19.4)
    for x, y, z, yaw in ((56.5, .55, -35.4, 90), (60.5, .55, -76.7, 90), (57, 43.4, -41.3, 92), (59, -43.3, -29.5, 88)): place("SM_CityBridge", x, y, z, yaw)
    # Signs. Blades hang at corners, boards lie on walls, screens look at people.
    def on(T, side, along, z, what, out=0.0, scale=1.0): a = math.radians(T[2] + side); half = (12.75 if side in (0, 180) else 10.2) + out; place(what, T[0] + along * math.cos(a) - half * math.sin(a), T[1] + along * math.sin(a) + half * math.cos(a), z, T[2] + side, scale)
    on(T1, 90, -12.9, -9, "SM_CityBlade1", .2); on(T1, 90, 12.9, 6, "SM_CityBlade3", .2); on(T1, 90, 2.5, -14.0, "SM_CityBoard4", 1.3, 1.15); on(T1, 180, 0, 12.5, "SM_CityScreen", 1.3, .9); on(T1, 180, 10.2, -22, "SM_CityBlade5", .2); on(T1, 90, -5.1, 12.2, "SM_CityScreen", 1.3, .62)
    on(T2, 90, 12.9, -24, "SM_CityBlade0", .2); on(T2, 90, -12.6, -31, "SM_CityBlade6", .2); on(T2, 0, 2.5, -19.2, "SM_CityBoard2", 1.3); on(T2, 0, -10.2, -44, "SM_CityBlade4", .2); on(T3, 90, 0, -21.0, "SM_CityBoard3", 1.3, 1.6)
    on(R1, 180, -10.0, -14, "SM_CityBlade2", .2); on(R1, 90, 12.8, -30, "SM_CityBlade7", .2); on(R1, 180, 3, -6, "SM_CityHoarding", 1.3); on(L1, 0, 10, -8, "SM_CityBlade6", .2); on(L1, 90, -12.8, -20, "SM_CityBlade1", .2); on(L1, 0, 0, 4, "SM_CityBoard1", 1.3, 1.3); on(L1, 90, 4, 12, "SM_CityScreen", 1.3, .75)
    for x, y, z, yaw, w in ((49.5, 96, -30, 93, 5), (50.4, 135, -2, 86, 0), (51, -93.5, -22, 87, 3), (51.4, -134, -44, 94, 2)): place(f"SM_CityBlade{w}", x - .4, y, z, yaw)
    for y, z, what, sc in ((WY + 3.5 * BW, -9.5, "SM_CityBlade1", 1.0), (WY - 2.5 * BW, -13, "SM_CityBlade7", 1.0), (WY - 3.5 * BW, 13, "SM_CityBlade3", 1.1), (WY + 2.5 * BW, 16, "SM_CityBlade4", 1.0), (WY + 1.5 * BW, -19.2, "SM_CityBoard0", 1.25)): place(what, FACE + (1.3 if "Board" in what else .17), y, z, -90, sc)
    for y in range(-330, 331, 44):
        place("SM_CityShops", 47.0, y + 16, STREET, 90); place("SM_CityShops", 11.0, y - 4, STREET, -90)
    place("SM_CityGround", 7, 2, STREET); place("SM_CitySky", 7, 2, 0)
    for (what, swap), many in P.items(): put(None, (0, 0, 0), kind="City", what=what, many=many, swap=dict(swap))
    return P
