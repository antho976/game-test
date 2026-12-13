"""Rubble, masts, wires, the dead screen, barricades, and the few things people dropped."""
import math, random
import numpy as np, bpy, bmesh
from mathutils import Matrix, Vector
import kit, street_kit as k, houses, ground, wrecks
from kit import rr
from street_kit import Set, Z0, BW, SH, noise, step, put, obj, cube, prism, boo, bisect, xf, PI, blob_outline

def heap(name, rx, ry, h, seed, n, slabs, big=(.15, .8), wall="StreetWall"):
    """What lies under a broken house: dust and gravel, lumps, slabs with their bars, a window frame, a pipe."""
    a = Set(name); q = random.Random(seed); N = 60; g = np.linspace(-1, 1, N); X, Y = np.meshgrid(g * rx * 1.15, g * ry * 1.15); P = np.column_stack([X.ravel(), Y.ravel()]); s = seed
    def H(P): P = np.asarray(P, float); r = np.hypot(P[:, 0] / rx, P[:, 1] / ry) + noise(P, max(rx, ry) * .45, 2, s) * .35; return h * np.clip(1 - r, -.1, 1) ** 1.15 * (1 + noise(P, 1.1, 3, s + 1) * .7) if False else h * np.sign(1 - r) * np.abs(np.clip(1 - r, -.12, 1)) ** 1.15 * (1 + noise(P, 1.9, 2, s + 1) * .40) + noise(P, .8, 3, s + 5) * .10 * min(1, h) + noise(P, .28, 2, s + 2) * .05 - .02
    z = H(P); o = obj("h", np.column_stack([P, z]), [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)], ("StreetDebris",)); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if max(v.co.z for v in f.verts) < -.06], context="FACES"); b.to_mesh(o.data); b.free(); a.ob(o); hz = lambda x, y: float(H([[x, y]])[0])
    for i in range(n): t, r = q.uniform(0, 6.283), math.sqrt(q.random()) * 1.12; x, y = rx * r * math.cos(t), ry * r * math.sin(t); d = big[0] * .35 + (big[1] - big[0] * .35) * q.random() ** 2.6; a.ob(k.chunk((d * q.uniform(.8, 1.3), d * q.uniform(.6, 1), d * q.uniform(.3, .7)), q.randrange(9999), face=q.choice((wall, wall, "StreetRoom", "StreetPaperGreen")), cell=max(.045, d * (.45 if d < .25 else .24))), xf((x, y, max(0, hz(x, y)) + d * .10), (q.gauss(0, 24), q.gauss(0, 24), q.uniform(0, 360))))
    for x, y, yaw, tl, w, d, up in slabs: M = xf((x, y, max(0, hz(x, y)) + up), (0, tl, yaw)); k.slab(w, d, .20, q.randrange(999), m=q.choice((wall, "StreetRoom")), a=a, at=(x, y, max(0, hz(x, y)) + up), rot=(q.gauss(0, 5), tl, yaw))
    for i in range(int(n * .10)): t, r = q.uniform(0, 6.283), q.uniform(.1, .9); x, y = rx * r * math.cos(t), ry * r * math.sin(t); a.rebar((x, y, hz(x, y)), (q.gauss(0, 1), q.gauss(0, 1), q.uniform(.3, 1.3)), q.uniform(.4, 1.5), .0085, .8, .6, i + seed)
    for i in range(2): x, y = q.uniform(-.5, .5) * rx, q.uniform(-.5, .5) * ry; a.sheet(rr(1.5, 1.3, .2, 4), [rr(1.38, 1.18, .16, 4)], .05, "StreetFrame", at=(x, y, hz(x, y) + .12), rot=(q.gauss(0, 16), q.gauss(0, 16), q.uniform(0, 90)), bev=.004)
    for i in range(3): x, y = q.uniform(-.7, .7) * rx, q.uniform(-.7, .7) * ry; A = q.uniform(0, 6.28); a.tube([(x, y, hz(x, y) + .1), (x + math.cos(A), y + math.sin(A), hz(x, y) + .32), (x + 1.6 * math.cos(A), y + 1.6 * math.sin(A) + .4, hz(x, y) + q.uniform(.3, .9))], .032, q.choice(("StreetRust", "StreetRail")), seg=8, bend=.2)
    for i in range(5): t = q.uniform(0, 6.28); r = q.uniform(.6, 1.02); x, y = rx * r * math.cos(t), ry * r * math.sin(t); k.tuft(a, (x, y, hz(x, y)), q.uniform(.2, .45), 12, q.random()); q.random() < .5 and k.weed(a, (x + .1, y, hz(x, y)), q.uniform(.4, .8), q.random())
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(R + np.clip(noise(P, .4, 3, 4), 0, .6), 0, 1), np.clip(G * .9 + np.clip(noise(P, .8, 4, 7), 0, .6), 0, 1)), ao=.5)
def heap_a(): heap("SM_StreetHeapA", 4.2, 2.6, 1.7, 3, 250, [(-1.2, .3, 20, 24, 2.4, 1.7, .25), (1.4, -.6, 160, 30, 2.0, 1.5, .25), (.2, 1.3, 80, 48, 1.8, 1.2, .3), (2.9, .6, -20, 12, 1.5, 1.2, .1)])
def heap_b(): heap("SM_StreetHeapB", 2.2, 1.5, .75, 8, 130, [(.3, .1, 40, 28, 1.5, 1.1, .15), (-.9, -.3, 200, 18, 1.1, .9, .1)], (.10, .5))
def heap_c(): heap("SM_StreetHeapC", 6.5, 3.4, 3.1, 14, 330, [(-2.6, .2, 10, 32, 3.2, 2.2, .4), (1.2, .9, 100, 26, 2.8, 2.2, .4), (3.4, -.8, 170, 38, 2.6, 1.9, .3), (-.3, -1.6, 250, 34, 2.4, 1.8, .3), (4.6, 1.0, 30, 15, 2.2, 1.6, .2)], (.2, 1.2))
def slab_one(name, w, d, t, seed, clean=(), m="StreetWall"):
    def f(): a = Set(name); k.slab(w, d, t, seed, m=m, a=a, out=(.2, .95), clean=clean, cell=.14); a.finish("mesh", lambda P, N, m, R, G: (np.clip(R + noise(P, .5, 3, 4), 0, 1), np.clip(G * .8 + np.clip(noise(P, .7, 4, 7) + .1, 0, .7), 0, 1)), ao=.3)
    return f
def slab_c():
    """A whole wall panel with its window, snapped in two."""
    a = Set("SM_StreetSlabC"); o = houses.wall(holes=[houses.hole(), prism([(.2, -1), (.5, .5), (.3, 1.0), (.75, 1.9), (.45, 2.5), (.7, 4), (.55, 4), (.30, 2.5), (.6, 1.9), (.15, 1.0), (.35, .5), (.05, -1)], -.6, .4, "y", "StreetBreak", wob=.03, seed=3), prism([(-3, 2.4), (-2.2, 2.6), (-1.6, 3.3), (-3, 3.3)], -.6, .4, "y", "StreetBreak", wob=.05, seed=4)]); V = k.verts(o); r = V[:, 0] > .4; V[r, 1] += (V[r, 0] - .4) * -.28; k.setverts(o, V); a.ob(o, xf((0, 0, .24), (90, 0, 0)) @ Matrix.Translation((0, 0, -1.475))); q = random.Random(2)
    for i in range(12): z = -1.4 + i * .25; a.tube([(.15, z, .12), (.40, z + .02, .17), (.62, z, .06)], .008, "StreetRust", seg=5, bend=.05) if abs(z) > .7 else None
    for i in range(10): a.rebar((q.choice((-2.5, 2.5)), q.uniform(-1.3, 1.3), .12), (q.choice((-1, 1)), 0, .3), q.uniform(.2, .9), .008, .6, .5, i)
    a.sheet(houses.WIN(0, z=0), [houses.WIN(-.062, z=0)], .06, "StreetFrame", at=(0, 0, .08), bev=.006) if False else None; a.finish("mesh", lambda P, N, m, R, G: (np.clip(R + noise(P, .5, 3, 4), 0, 1), np.clip(G * .8 + np.clip(noise(P, .7, 4, 7) + .1, 0, .7), 0, 1)), ao=.3)

def lamp(name, bent=0.0):
    """Street lamp, 8.4 m: one pressed mast and a flat rounded head."""
    a = Set(name); Z = np.linspace(0, 8.0, 41); th = bent * math.radians(58) * step(2.3, 4.4, Z) + bent * .25 * np.clip(Z - 4, 0, 9) / 4; mx, mz = np.concatenate([[0], np.cumsum(np.sin(th[:-1]) * .2)]), np.concatenate([[0], np.cumsum(np.cos(th[:-1]) * .2)]); M = lambda z: Vector((float(np.interp(z, Z, mx)), 0, float(np.interp(z, Z, mz)))); a.lathe([(.16, 0), (.16, .03), (.115, .05), (.11, 1.15), (.095, 1.2)], "StreetRail", seg=20); a.box((.10, .012, .52), (0, .112, .72), "StreetRail", bev=.005); L = [[tuple(M(z) + Vector((r * math.cos(t), r * math.sin(t), 0))) for t in np.arange(16) / 16 * 6.2832] for z, r in [(z, .088 - .0045 * z) for z in Z]]; a.loft(L, "StreetRail"); p = M(8.0); d = (M(8.0) - M(7.8)).normalized(); X = Vector((d.z, 0, -d.x)); e = p + d * .55 + X * 1.5; a.tube([p - d * .1, p + d * .5, e], .042, "StreetRail", seg=12, bend=.5); R = Matrix(((X.x, 0, d.x), (0, 1, 0), (X.z, 0, d.z))).to_euler(); dg = tuple(math.degrees(v) for v in R); a.sheet(rr(1.05, .34, .15, 6, .40, 0), [], .085, "StreetRail", at=e, rot=dg, bev=.02); a.sheet(rr(.80, .25, .11, 6, .44, 0), [], .012, "StreetLens", at=e - d * .008, rot=dg, bev=.004)
    for t in (0, 90, 180, 270): a.lathe([(.012, 0), (.012, .05), (0, .055)], "StreetRust", (.135 * math.cos(math.radians(t + 45)), .135 * math.sin(math.radians(t + 45)), .028), seg=6)
    a.hull((.22, .22, 1.2), (0, 0, .6)); [a.hull((.2, .18, 1.0), M(z + .5)) for z in range(1, 8)]; a.finish("boxes", lambda P, N, m, R, G: (np.clip(R * .5 + np.clip(noise(P, .25, 4, 4) * 1.6, 0, 1) + np.clip(.5 - P[:, 2], 0, 1), 0, 1), np.clip(G + noise(P * (1, 1, .1), .05, 2, 3) * .8, 0, 1)), ao=.15)
def traffic():
    """A signal mast with three lamps, as it stood; it is laid down where it is used."""
    a = Set("SM_StreetTraffic"); a.lathe([(.15, 0), (.15, .03), (.075, .05), (.07, 3.6), (0, 3.62)], "StreetRail", seg=18); a.tube([(0, 0, 3.4), (0, 0, 4.9), (-3.6, 0, 5.2)], .055, "StreetRail", seg=12, bend=.6)
    for x, y, z, ro in ((.0, -.20, 2.75, 0), (-3.3, -.16, 4.85, 0)):
        a.sheet(rr(.34, 1.02, .12, 5), [], .16, "StreetTrim", at=(x, y + .10, z), rot=(90, 0, 0), bev=.02); a.sheet(rr(.50, 1.18, .14, 5), [], .010, "StreetTrim", at=(x, y + .09, z), rot=(90, 0, 0), bev=.003); a.tube([(x, y + .1, z + .3), (x, 0, z + .3)], .02, "StreetRail", seg=8); a.tube([(x, y + .1, z - .3), (x, 0, z - .3)], .02, "StreetRail", seg=8)
        for i, c in enumerate(("StreetRedLens", "StreetLens", "StreetSignGreen")): Z = z + .30 - i * .30; a.lathe([(0, .03), (.07, .02), (.105, 0)], c, (x, y - .06, Z), (90, 0, 0), 24); a.loft([[(x + r * math.cos(t), y - .06 - d, Z + r * math.sin(t)) for t in np.linspace(-.3, PI + .3, 14)] + [(x + (r - .006) * math.cos(t), y - .06 - d, Z + (r - .006) * math.sin(t)) for t in np.linspace(PI + .3, -.3, 14)] for d, r in ((0, .122), (.10, .120), (.19, .118))], "StreetTrim")
    a.box((.28, .22, .38), (0, -.18, 1.25), "StreetSignRed", bev=.015); a.tube([(0, 0, .03), (-.05, .03, -.15), (.12, .1, -.3)], .02, "Rubber", seg=6, bend=.1); a.hull((.16, .16, 3.6), (0, 0, 1.8)); a.hull((.45, .4, 1.2), (0, -.15, 2.75)); a.hull((3.6, .14, .5), (-1.8, 0, 5.05)); a.finish("boxes", lambda P, N, m, R, G: (np.clip(R * .5 + np.clip(noise(P, .25, 4, 4) * 1.6, 0, 1), 0, 1), G), ao=.15)
def wires():
    """What was strung across the street: some still up, most hanging down. Modelled in place."""
    a = Set("SM_StreetWires"); q = random.Random(6); r = .013
    def span(A, B, sag, n=22): A, B = Vector(A), Vector(B); return [A + (B - A) * t - Vector((0, 0, sag * 4 * t * (1 - t))) for t in [i / n for i in range(n + 1)]]
    def fall(A, d, L, n=20): return [Vector(A) + Vector((d[0] * t ** .6 * L * .22 + .05 * math.sin(t * 9), d[1] * t ** .6 * L * .22, -L * t + .02 * math.sin(t * 13))) for t in [i / n for i in range(n + 1)]]
    for x, zL, zR, s in ((19.0, 11.6, 11.2, 1.3), (19.4, 11.3, 11.4, 1.6), (36.5, 12.8, 13.1, 1.5), (36.2, 12.2, 12.4, 2.1), (58.0, 11.8, 12.4, 1.8), (30.0, 17.4, 17.0, 1.2)): a.tube(span((x, 12.9, zL), (x + q.uniform(-1, 1), -6.9, zR), s), r, "Rubber", seg=6, cap=False)
    for x, y, z, dx, dy, L in ((24.5, 12.85, 12.0, .3, -1, 8.6), (24.9, 12.85, 11.4, -.4, -1, 7.2), (44.5, -6.85, 12.5, -.3, 1, 8.0), (57.0, -6.85, 9.5, .6, 1, 6.5), (32.5, 12.85, 14.0, .2, -1, 9.0), (63.0, 12.85, 9.2, -.8, -1, 6.4), (70.0, -6.85, 9.6, .3, 1, 6.8), (15.5, -6.85, 12.2, .5, 1, 7.5)): a.tube(fall((x, y, z), (dx, dy), L), r, "Rubber", seg=6)
    for x in (19.2, 36.35): m = [p for p in span((x, 12.9, 11.45 if x < 20 else 12.5), (x, -6.9, 11.3 if x < 20 else 12.7), 1.45)]; c = m[11]; a.box((.7, .5, .12), c - Vector((0, 0, .2)), "StreetRail", bev=.03); a.lathe([(0, 0), (.16, 0), (.2, .05), (.16, .1)], "StreetLens", c - Vector((0, 0, .32)), seg=20)          # dead lamps over the middle
    A, B = (46.5, 12.8, 10.5), (54.0, 12.8, 9.0); a.tube(span(A, B, 2.4), r * 1.6, "Rubber", seg=6); a.finish("none", lambda P, N, m, R, G: (R * 0, G * 0 + .2), ao=0)
def screen():
    """The public screen: 3.2 x 5.0 m on two masts. The last picture was the same everywhere; now it is only glass."""
    a = Set("SM_StreetScreen"); q = random.Random(3); w, h, z = 3.2, 5.0, 5.6
    for s in (-1, 1): o = cube((s * 1.05 - .11, -.32, 0), (s * 1.05 + .11, -.06, 7.6), "StreetRail", .4); a.ob(o); a.box((.5, .5, .035), (s * 1.05, -.19, .02), "StreetRust", bev=.006); [a.lathe([(.02, 0), (.02, .05), (0, .055)], "StreetRust", (s * 1.05 + u * .19, -.19 + v * .19, .035), seg=6) for u in (-1, 1) for v in (-1, 1)]
    a.sheet(rr(w + .22, h + .22, .30, 8, 0, 0), [], .30, "StreetRail", at=(0, .12, z), rot=(90, 0, 0), bev=.03); a.sheet(rr(w + .22, h + .22, .30, 8), [rr(w, h, .22, 8)], .05, "StreetAlu", at=(0, .17, z), rot=(90, 0, 0), bev=.012); nx, nz = 4, 6; pw, ph = w / nx, h / nz
    for i in range(nx):
        for j in range(nz):
            x, Z = -w / 2 + (i + .5) * pw, z - h / 2 + (j + .5) * ph; lost = (i, j) in ((2, 4), (3, 4), (3, 3), (0, 1)); 
            if lost: a.box((pw - .06, .02, ph - .06), (x, .115, Z), "StreetSignGreen", bev=.004); [a.box((pw - .12, .03, .03), (x, .13, Z + d), "StreetAlu", bev=.004) for d in (-.25, 0, .25)]; [a.tube([(x + q.uniform(-.2, .2), .13, Z + .2), (x + q.uniform(-.3, .3), .22, Z - .1), (x + q.uniform(-.3, .3), .20, Z - q.uniform(.4, .9))], .009, "Rubber", seg=5, bend=.15) for _ in range(3)]; continue
            o = cube((x - pw / 2 + .004, .128, Z - ph / 2 + .004), (x + pw / 2 - .004, .146, Z + ph / 2 - .004), "BlackGlass")
            if (i, j) in ((1, 3), (2, 3), (1, 2), (2, 2), (1, 4)):
                for c in wrecks.craze(o, 13, i * 7 + j, (0, .14, 5.45, .16), .5): c.data.materials.clear(); c.data.materials.append(k.mat("BlackGlass")); a.ob(c)
            else: a.ob(o, xf((0, 0, 0), (0, 0, 0)))
    a.box((2.6, .34, .5), (0, -.12, 2.65), "StreetRail", bev=.02); houses.text(a, "HALDEN", .34, (0, .055, 2.55), (90, 0, 180), "StreetSignBone", .015, skip=(4,)); a.box((.5, .3, .9), (-1.05, -.5, .75), "StreetRail", bev=.02); a.tube([(-1.05, -.5, .3), (-1.05, -.4, .05), (-.6, -.3, -.1)], .03, "Rubber", seg=8, bend=.1)
    a.hull((.25, .3, 3), (1.05, -.19, 1.5)); a.hull((.3, .5, 3), (-1.05, -.3, 1.5)); a.hull((3.4, .4, 5.2), (0, -.02, z)); a.finish("boxes", lambda P, N, m, R, G: (np.where(m == "BlackGlass", 0, np.clip(R * .5 + np.clip(noise(P, .35, 4, 4) * 1.7, 0, 1), 0, 1)), np.clip(G * .7 + np.clip(noise(P * (1, 1, .12), .12, 3, 3) * 1.3 + .1, 0, 1) * .7, 0, 1)), ao=.25)

def barrier(a, M, seed, L=2.0):
    """One concrete road barrier with its two lifting eyes."""
    pr = [(-.30, 0), (.30, 0), (.30, .09), (.15, .33), (.10, .80), (-.10, .80), (-.15, .33), (-.30, .09)]; o = prism(pr, -L / 2, L / 2, "x", "StreetKerb"); q = random.Random(seed); boo(o, prism(blob_outline(q.choice((-1, 1)) * L * .47, .82, .30, .18, 20, .5, seed), -.6, .6, "y", "StreetBreak", wob=.03, seed=seed)); bisect(o, .11); k.pit(o, .02, .12, 3, seed); a.ob(o, M); [a.tube([M @ Vector((x - .05, 0, .78)), M @ Vector((x - .04, 0, .87)), M @ Vector((x + .04, 0, .87)), M @ Vector((x + .05, 0, .78))], .008, "StreetRust", seg=6, bend=.03) for x in (-.5, .5)]
    for i in range(3): s = i * .7 - .7; o = None
def barricade_a():
    """Put up in one night, by people who still thought it would hold: road barriers, a steel sheet, tyres, a shelf."""
    a = Set("SM_StreetBarricadeA"); q = random.Random(4)
    for i, (x, y, yaw, t) in enumerate(((-2.1, .05, 4, 0), (.05, -.1, -6, 0), (2.0, .25, 12, 0), (3.4, 1.4, 64, 78))): barrier(a, xf((x, y, .0 if t == 0 else .28), (t, 0, yaw)), i)
    for x, y, z, ro in ((-2.6, .75, .12, (2, 3, 0)), (-2.55, .72, .34, (-4, 2, 0)), (-2.6, .80, .56, (3, -3, 0)), (.9, .85, .12, (0, 4, 0)), (1.0, .9, .33, (8, 0, 0)), (1.75, 1.0, .33, (78, 0, 20))): n = len(a.bm.verts); w, R = .205, .33; a.lathe([(.21, -.08), (.23, -.10), (.29, -.105), (.325, -.085), (.33, 0), (.325, .085), (.29, .105), (.23, .10), (.21, .08)], "Rubber", (x, y, z), ro, 32)
    sh = houses.k.np.linspace; nx, nz = 80, 12; V = [(-1.2 + 2.4 * i / nx, .018 * math.sin(i * .8 * 2 * PI / 4) * 1.0, 1.15 * j / nz) for j in range(nz + 1) for i in range(nx + 1)]; o = obj("c", V, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)], ("StreetShutter",)); V = k.verts(o); V[:, 1] += noise(V, .8, 2, 3) * .12; k.setverts(o, V); a.ob(k.thicken(o, .003), xf((-.7, -.36, .05), (-14, 3, -3))); houses.text(a, "KEEP OUT", .26, (-.7, -.50, .52), (76, 3, -3), "StreetSignRed", .002, font="Federo-Regular.ttf") if False else None
    for i, (p, b) in enumerate((((-2.9, .5, .85), (-.4, .35, 1.2)), ((-.9, .5, 1.35), (1.9, .2, .80)), ((-2.2, .6, .2), (-1.6, -.3, 1.75)), ((1.2, .7, .1), (2.1, -.1, 1.6)))): p, b = Vector(p), Vector(b); d = b - p; L = d.length; o = cube((0, -.07, -.014), (L, .07, .014), "StreetWood", .15); V = k.verts(o); V[:, 2] += noise(V, .5, 1, i) * .02; k.setverts(o, V); a.ob(o, Matrix.Translation(p) @ d.to_track_quat("X", "Z").to_matrix().to_4x4())
    P = [Vector((-3.0 + 6.2 * t + .17 * math.cos(t * 150), -.02 + .15 * math.sin(t * 150), 1.02 + .17 * math.sin(t * 150 + 1) - .5 * (abs(t - .5) < .06) + .1 * math.sin(t * 9))) for t in np.linspace(0, 1, 420)]; a.tube(P, .0032, "StreetRust", seg=4)
    for i in range(0, 420, 4): p = P[i]; d = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized() * .022; a.tube([p - d, p + d], .0022, "StreetRust", seg=3, cap=False)
    for x, yaw, w in ((-2.1, 4, .8), (2.0, 12, .9)): [a.ob(cube((x - .7 + i * .34, -.0, 0), (x - .54 + i * .34, .002, .3), "StreetSignRed"), xf((0, 0, 0))) for i in range(0)]
    a.hull((6.6, .7, 1.1), (0, .2, .5)); a.hull((.5, 2, .6), (3.4, 1.4, .3), (0, 0, -26)); a.finish("boxes", lambda P, N, m, R, G: (np.clip(R * .6 + np.clip(noise(P, .3, 4, 4) * 1.5, 0, 1), 0, 1), np.clip(G * .8 + np.clip(noise(P, .5, 4, 7), 0, .6), 0, 1)), ao=.3)
def barricade_b():
    """The second one is what was in the houses: wardrobe, table, mattress, doors, a fridge."""
    a = Set("SM_StreetBarricadeB"); q = random.Random(9); houses.cabinet(a, (-1.5, 0, .0), 4, 1.3, 2.0, .55); M = xf((-.05, -.05, .42), (0, 90, 6)); houses.cabinet(a, (1.35, .25, .56), 186, 1.0, 1.8, .5, 88); o = cube((-.98, -.10, 0), (.98, .10, 1.35), "StreetSeat", .10); V = k.verts(o); V[:, 1] += .16 * np.sin(V[:, 2] * 2.1) + noise(V, .35, 3, 3) * .05; k.setverts(o, V); a.ob(o, xf((.15, -.55, .02), (-14, 4, -5)))
    a.box((.60, .62, 1.75), (-2.65, .25, .32), "StreetSignBone", bev=.03, rot=(0, 88, 24)); a.box((.58, .03, 1.2), (-2.4, -.35, .68), "StreetSignBone", bev=.02, rot=(8, 12, 14))
    for x, y, z, ro in ((.35, .55, 1.0, (0, 78, 30)), (2.3, -.3, .9, (-22, 3, -8))): a.box((.86, .04, 2.0), (x, y, z), "StreetWood", bev=.004, rot=ro); a.box((.66, .05, .7), (x, y, z), "StreetWood", bev=.006, rot=ro) if False else None
    T = xf((.6, -.2, 1.35), (170, 6, 20)); a.box((1.5, .8, .03), T @ Vector((0, 0, 0)), "StreetWood", bev=.006, rot=(170, 6, 20)); [a.tube([T @ Vector((x, y, 0)), T @ Vector((x * 1.05, y * 1.05, -.72))], .022, "StreetRail", seg=8) for x in (-.66, .66) for y in (-.33, .33)]
    for x, y, yaw, ro in ((-.6, .35, 20, 100), (1.9, -.55, 200, 20)):                                                                       # chairs
        T = xf((x, y, 1.15 if ro > 50 else .35), (ro, 0, yaw)); a.box((.42, .42, .03), T @ Vector((0, 0, .0)), "StreetCase", bev=.008, rot=(ro, 0, yaw)); a.box((.42, .025, .22), T @ Vector((0, .2, .40)), "StreetCase", bev=.008, rot=(ro, 0, yaw)); [a.tube([T @ Vector((sx * .19, sy * .19, -.44)), T @ Vector((sx * .19, sy * .19, .5 if sy > 0 else 0))], .012, "StreetRail", seg=8) for sx in (-1, 1) for sy in (-1, 1)]
    for i in range(22): s = q.uniform(.06, .22); a.ob(k.chunk((s, s, s * .6), q.randrange(999), cell=max(.04, s * .4)), xf((q.uniform(-3.2, 3), q.uniform(-.9, .9), s * .2), (q.uniform(-30, 30), 0, q.uniform(0, 360))))
    a.hull((6.0, .9, 1.4), (-.1, .05, .7)); a.finish("boxes", lambda P, N, m, R, G: (np.clip(R * .6 + np.clip(noise(P, .3, 4, 4) * 1.3, 0, 1), 0, 1), np.clip(G * .8 + np.clip(noise(P, .5, 4, 7) + .15, 0, .7), 0, 1)), ao=.35)

def case_shut():
    a = Set("SM_StreetCaseA"); w, h, d = .62, .42, .20
    for s in (-1, 1): a.sheet(rr(w, h, .05, 5), [], d / 2 - .004, "StreetCase", at=(0, 0, d / 2 + (.004 if s > 0 else 0)) if s > 0 else (0, 0, 0), bev=.016, seg=3)
    a.sheet(rr(w + .006, h + .006, .052, 5), [rr(w - .03, h - .03, .04, 5)], .012, "StreetAlu", at=(0, 0, d / 2 - .006), bev=.002)
    for x in (-.18, .18): a.box((.05, .012, .05), (x, -h / 2 - .004, d / 2), "Steel", bev=.003)
    a.tube([(-.09, -h / 2 - .002, d / 2), (-.08, -h / 2 - .04, d / 2 - .02), (.08, -h / 2 - .04, d / 2 - .02), (.09, -h / 2 - .002, d / 2)], .011, "StreetTrim", seg=8, bend=.02)
    for sx in (-1, 1):
        for sy in (-1, 1): a.lathe([(.028, 0), (.026, .012), (0, .016)], "StreetTrim", (sx * (w / 2 - .035), sy * (h / 2 - .035), d - .006), seg=12)
    a.finish("hull", lambda P, N, m, R, G: (np.clip(R + noise(P, .12, 4, 4), 0, 1), np.clip(G + np.clip(noise(P, .2, 4, 7) + .2, 0, .8), 0, 1)), ao=.06)
def case_open():
    """Fell open. Nobody picked the clothes up."""
    a = Set("SM_StreetCaseB"); w, h, d = .66, .44, .11; q = random.Random(5)
    for M in (xf((0, 0, 0)), xf((0, h / 2 + .01, .01), (-122 + 180, 0, 0)) @ Matrix.Translation((0, h / 2, 0))):
        o = cube((-w / 2, -h / 2, 0), (w / 2, h / 2, d), "StreetCase"); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.bevel(b, geom=b.edges[:], offset=.03, segments=3, profile=.5, affect="EDGES"); b.to_mesh(o.data); b.free(); boo(o, cube((-w / 2 + .014, -h / 2 + .014, .014), (w / 2 - .014, h / 2 - .014, .4), "StreetSeat")); a.ob(o, M)
    for i, (x, y, z, s, c) in enumerate(((-.1, 0, .05, .5, "StreetCurtain"), (.16, -.05, .07, .42, "StreetPlaneBlue"), (.05, -.42, .01, .62, "StreetSignRed"), (-.52, -.2, .01, .5, "StreetSeat"))):
        g = k.grid("cl", s, s * .8, .025); V = k.verts(g); V[:, :2] -= (s / 2, s * .4); r = np.hypot(V[:, 0], V[:, 1]); V[:, 2] = z + np.clip(noise(V, .13, 3, i * 5) * .11 + .03, .002, 1) * (1 - r * .8); V[:, :2] *= (1 - .25 * np.abs(noise(V, .2, 2, i)))[:, None]; V[:, 0] += noise(V, .2, 2, i + 9) * .06; V[:, :2] += (x, y); k.setverts(g, V); g.data.materials.append(k.mat("StreetCurtain" if c == "StreetPlaneBlue" else c if c != "StreetSignRed" else "StreetSignRed")); a.ob(k.thicken(g, .004), uv="kept")
    a.finish("hull", lambda P, N, m, R, G: (np.clip(R + noise(P, .12, 4, 4), 0, 1), np.clip(G + np.clip(noise(P, .2, 4, 7) + .3, 0, .8), 0, 1)), ao=.08)
def shoes():
    """A pair of low shoes, one on its side."""
    a = Set("SM_StreetShoes")
    def shoe(M):
        X = np.linspace(0, 1, 12); L, S = [], []; W = lambda t: .036 + .014 * math.sin(min(1, t * 1.25) * PI * .9) + .006 * (t < .2); H = lambda t: float(np.interp(t, (0, .06, .3, .45, .7, .92, 1), (.055, .080, .078, .066, .045, .036, .018)))
        for t in X: w, h = W(t) * (1 - max(0, t - .86) / .14 * .55) * (1 - max(0, .08 - t) / .08 * .35), H(t); L.append([tuple(M @ Vector((t * .275, y, .016 + z))) for y, z in [(w * math.cos(u) * (1 if math.sin(u) < .1 else .92), max(0, math.sin(u)) ** .8 * h) for u in np.linspace(0, PI, 14)]]); S.append([tuple(M @ Vector((t * .275, y * 1.10, z))) for y, z in ((w, .0), (w, .02), (-w, .02), (-w, .0))])
        a.loft(L, "StreetCase"); a.loft(S, "StreetSignBone"); a.lathe([(.032, .002), (.030, -.02), (0, -.022)], "Dark", M @ Vector((.05, 0, .096)), tuple(math.degrees(v) for v in M.to_euler()), 16, inside=False); [a.tube([M @ Vector((.10 + i * .022, -.022, H((.10 + i * .022) / .275) + .016)), M @ Vector((.105 + i * .022, 0, H((.105 + i * .022) / .275) + .021)), M @ Vector((.10 + i * .022, .022, H((.10 + i * .022) / .275) + .016))], .0022, "StreetPaper", seg=5) for i in range(4)]
    shoe(xf((0, 0, 0), (0, 0, 12))); shoe(xf((.12, .30, .045), (82, 0, -50))); a.finish("hull", lambda P, N, m, R, G: (np.clip(R + noise(P, .05, 3, 4), 0, 1), np.clip(G + .25, 0, 1)), ao=.03)
def manhole():
    a = Set("SM_StreetManhole"); a.lathe([(.36, -.05), (.36, .004), (.315, .004), (.31, -.004), (.31, -.05)], "CastIron", seg=48); a.lathe([(.304, -.05), (.304, .0), (.296, .004), (0, .004)], "CastIron", seg=48); q = random.Random(1)
    for i in range(-5, 6):
        for j in range(-5, 6):
            if math.hypot(i, j) < 5.2 and not (i == 0 and j == 0): a.box((.032, .013, .006), (i * .050, j * .050, .0055), "CastIron", bev=.002, seg=1, rot=(0, 0, 0 if (i + j) % 2 else 90))
    a.finish("none", ao=.03)

def build(asset):
    for f, n in ((heap_a, "HeapA"), (heap_b, "HeapB"), (heap_c, "HeapC"), (slab_one("SM_StreetSlabA", 2.6, 1.9, .22, 5), "SlabA"), (slab_one("SM_StreetSlabB", 1.7, 1.2, .20, 9, ("x",), "StreetRoom"), "SlabB"), (slab_c, "SlabC"), (lambda: lamp("SM_StreetLamp"), "Lamp"), (lambda: lamp("SM_StreetLampBent", 1), "LampBent"), (traffic, "Traffic"), (wires, "Wires"), (screen, "Screen"), (barricade_a, "BarricadeA"), (barricade_b, "BarricadeB"), (case_shut, "CaseA"), (case_open, "CaseB"), (shoes, "Shoes"), (manhole, "Manhole")): asset(f, "SM_Street" + n)

def place():
    def z(x, y): return ground.at(x, y) if ground.KR < y < ground.KL else float(ground.pave_z([[x, y]])[0])
    def p(n, x, y, yaw=0, dz=0.0, rot=None, scale=None): e = {"scale": scale} if scale else {}; put("SM_Street" + n, (x, y, z(x, y) + dz), yaw, rot=rot, **e)
    # at the foot of the broken houses
    p("HeapA", 52.2, 13.4, 5, -.1); p("HeapB", 45.6, 12.1, 60); p("HeapB", 58.8, 11.9, 200); p("HeapA", 59.0, 14.5, 170); p("HeapB", 52.0, -6.6, 20, -.05); p("HeapA", 46.2, -7.4, 185, -.2); p("HeapB", 72.3, -6.3, 130); p("HeapB", 69.5, 12.2, 15); p("HeapB", 15.6, -6.2, 100, -.1, scale=.7); p("HeapB", 25.2, 12.6, 250, -.1, scale=.8)
    for x, y, yaw, s in ((85.0, -4.8, 80, 1.0), (84.6, 2.4, 100, .95), (84.2, 10.0, 75, 1.0), (84.6, 17.5, 95, 1.1), (90.5, 5.0, 20, 1.3), (88.0, 13.5, 200, 1.3), (87.0, -8.5, 10, 1.2)): put("SM_StreetHeapC", (x, y, Z0 - .05), yaw, scale=s)
    p("SlabA", 47.6, -5.4, 30, .25, (14, 18, 30)); p("SlabB", 55.2, -5.2, 100, .15, (0, 12, 100)); p("SlabA", 62.6, 10.9, -40, .15, (-9, 6, -40)); p("SlabC", 76.2, 5.9 + 4.6, 35, .10, (6, -5, 35)); p("SlabC", 78.6, -.9, 115, .25, (0, 14, 115)); p("SlabB", 70.4, 3.0 - 2.6, 15, .05, (4, 5, 15)); p("SlabB", 45.0, 11.0, 150, .12, (6, 10, 150)); p("SlabA", 75.0, -5.2, 70, .3, (5, 20, 70))
    # masts
    p("Lamp", 14.2, 10.7, -90); p("Lamp", 39.4, 10.7, -90); p("LampBent", 29.0, 10.7, 12); p("Lamp", 29.5, -4.7, 90); p("LampBent", 62.6, -4.75, 28); p("Lamp", 74.5, 10.75, -95); p("Lamp", 57.4, -1.2, 0, .12, (0, 90, 168)); p("Traffic", 17.9, -4.6, -90); p("Traffic", 23.2, 9.5, 0, .13, (-90, 0, 94)); p("Screen", 44.4, 11.9, 100)
    put("SM_StreetWires", (0, 0, 0), collision=False); p("BarricadeA", 47.6, -.75, 84); p("BarricadeB", 65.2, 8.6 - 2.1, 100) if False else p("BarricadeB", 63.6, 9.4, 96)
    for x, y in ((21.5, 3.6), (54.6, 1.2), (37.2, 3.2)): p("Manhole", x, y, 20, .003)
    for n, x, y, yaw in (("CaseA", 20.4, 5.9, 35), ("CaseB", 34.2, 4.2, 160), ("CaseA", 57.8, 5.6, 110), ("Shoes", 16.9, 1.65, 20), ("Shoes", 37.9, 4.5, 200)): p(n, x, y, yaw, .004)
