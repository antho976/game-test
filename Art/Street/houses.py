"""The houses on both sides: bays of 5.10 x 2.95 m, the same pressed windows as everywhere in Halden, three years dead.
Space of a bay: x along the wall, y out of it, z up, z = 0 its floor. A bay brings its front wall, the floor it stands on, its left party wall and, where you can look in, its room."""
import math, os, random
import numpy as np, bpy, bmesh
from mathutils import Matrix, Vector
import kit, street_kit as k
from kit import rr, rect
from street_kit import Set, Z0, BW, SH, noise, step, put, obj, cube, prism, boo, bisect, xf, PI, blob_outline
HB, GH, DEEP, BACK = BW / 2, 3.60, 4.6, 9.5                                       # half a bay, height of the shops, depth of a room, depth of a house
W, H, RAD, WZ = 3.2, 1.45, .28, 1.475                                        # the window
WIN = lambda e=0.0, w=W, h=H, r=RAD, z=WZ, x=0.0, n=7: rr(w + 2 * e, h + 2 * e, max(.02, r + e), n, x, z)

def band(a, z=0.0):
    a.ob(bisect(cube((-HB, -.02, z - .16), (HB, .07, z + .05), "StreetWall"), .3, "x")); o = cube((-HB - .17, -.02, z), (-HB + .17, .17, z + SH), "StreetWall"); bisect(o, .3, "z"); a.ob(o)
def floor(a, cuts=(), y1=-.02, z=0.0):
    o = cube((-HB, -DEEP, z - .20), (HB, y1, z), "StreetRoom")
    for c in cuts: boo(o, c)
    bisect(o, .35, "xy"); a.ob(o)
def party(a, slot="StreetRoom", cuts=()):
    o = cube((-HB - .07, -DEEP, 0), (-HB + .07, -.2, SH - .18), slot)
    for c in cuts: boo(o, c)
    bisect(o, .3, "yz"); a.ob(o)
def room(a, slot="StreetRoom", door=True, left=True, right=True):
    """The walls you see through the window; the right one belongs to the neighbour and is only a skin here."""
    o = cube((-HB, -DEEP - .10, 0), (HB, -DEEP, SH - .18), slot)
    if door: boo(o, prism(rect(.5, -.1, 1.45, 2.05), -DEEP - .5, -DEEP + .5, "y", "StreetWood"))
    bisect(o, .3, "xz"); a.ob(o); a.span((-.6, -DEEP - 1.6, 0), (2.4, -DEEP - 1.55, SH - .2), "Dark", bev=0)
    if left: party(a, slot)
    if right: a.ob(bisect(cube((HB - .075, -DEEP, 0), (HB - .05, -.2, SH - .18), slot), .3, "yz"))
def wall(slot="StreetWall", holes=(), cell=.16, z1=SH, t=.22):
    o = cube((-HB, -t, 0), (HB, 0, z1), slot)
    for h in holes: boo(o, h)
    return bisect(o, cell, "xz")
def hole(e=0.0, slot="StreetWall", **q): return prism(WIN(e, **q), -.6, .4, "y", slot)
def frame(a, y=-.13, slot="StreetFrame", mull=(.62,), w=W, h=H, r=RAD, z=WZ, x=0.0, sill=True):
    """A pressed steel window frame: an outer lip on the wall, the frame in the reveal, the bar between the panes."""
    a.sheet(WIN(.055, w, h, r, z, x), [WIN(-.003, w, h, r, z, x)], .022, slot, at=(0, .022, 0), rot=(90, 0, 0), bev=.004); a.sheet(WIN(0, w, h, r, z, x), [WIN(-.062, w, h, r, z, x)], .06, slot, at=(0, y + .03, 0), rot=(90, 0, 0), bev=.006)
    for m in mull: a.box((.07, .055, h - .06), (x + m, y, z), slot, bev=.006)
    if sill: o = cube((x - w / 2 + .12, -.02, z - h / 2 - .115), (x + w / 2 - .12, .11, z - h / 2 - .075), slot); a.ob(bisect(o, .2, "x"))
def pane(outline, y=-.13, t=.008, hit=None, seed=0, slot="StreetGlass", out=.55):
    """A sheet of glass. hit: (x, z, size) where something went through it: a star with long points."""
    o = prism(outline, y - t / 2, y + t / 2, "y", slot)
    if hit:
        q = random.Random(seed); n = q.randint(11, 17); P = []
        for i in range(n * 2): r = hit[2] * (q.uniform(.75, 1.25) if i % 2 == 0 else q.uniform(.30, .62)); A = PI * i / n + q.uniform(-.09, .09); P.append((hit[0] + r * 1.15 * math.cos(A), hit[1] + r * math.sin(A)))
        boo(o, prism(P, y - .1, y + .1, "y", slot))
    return o if len(o.data.polygons) else None
def panes(a, broken, seed=0, w=W, h=H, r=RAD, z=WZ, x=0.0, m=.62, y=-.13):
    """The two panes left and right of the bar. broken: how much is gone of each, 0..1+."""
    q = random.Random(seed); full = WIN(-.055, w, h, r, z, x); xs = [p[0] for p in full]
    for s, b in zip((0, 1), broken):
        if b >= 2: continue
        o = prism(full, y - .004, y + .004, "y", "StreetGlass"); lo, hi = (min(xs), x + m - .03) if s == 0 else (x + m + .03, max(xs)); boo(o, cube((lo, y - .05, z - h), (hi, y + .05, z + h), "StreetGlass"), "INTERSECT")
        if b > 0:
            c = (lo + hi) / 2 + q.uniform(-.15, .15) * (hi - lo); n = q.randint(12, 18); P = []
            for i in range(n * 2): R = (1.08 if i % 2 == 0 else q.uniform(.45, .8)) * q.uniform(.8, 1.12) * b; A = PI * i / n + q.uniform(-.08, .08); P.append((c + R * (hi - lo) / 2 * math.cos(A) * 1.1, z + R * h / 2 * math.sin(A) * 1.1 + q.uniform(-.05, .05)))
            boo(o, prism(P, y - .1, y + .1, "y", "StreetGlass"))
        if len(o.data.polygons): a.ob(o)
def cooler(a, x, z, seed=0, tilt=0):
    """The cooling unit every flat has. Its fan has stopped."""
    M = xf((x, .24, z), (0, tilt, 0))
    a.sheet(kit.rr(.86, .58, .05, 4), [], .30, "StreetSignBone", at=(x, .39, z), rot=(90, tilt, 0), bev=.008)
    c = M @ Vector((.12, .152, 0)); a.lathe([(.235, 0), (.235, .012), (.222, .014), (.222, -.03), (.0, -.03)], "StreetFrame", c, (-90, 0, 0), 24)
    for r_ in (.06, .115, .17, .222): a.tube([c + Vector((r_ * math.cos(t), .012, r_ * math.sin(t))) for t in np.arange(20) / 20 * 6.2832], .0035, "StreetFrame", seg=5, closed=True)
    for i in range(4): t = i * PI / 4 + .2; a.tube([c + Vector((.23 * math.cos(t), .014, .23 * math.sin(t))), c - Vector((.23 * math.cos(t), -.014, .23 * math.sin(t)))], .004, "StreetFrame", seg=5)
    for s_ in (-.3, .3): a.span((x + s_ - .02, -.02, z - .345), (x + s_ + .02, .41, z - .305), "StreetRust", bev=.004); a.tube([(x + s_, .0, z - .62), (x + s_, .34, z - .33)], .014, "StreetRust", seg=6)
    a.tube([(x - .40, .2, z + .1), (x - .55, .2, z + .12), (x - .60, .05, z + .2), (x - .60, -.02, z + .3)], .02, "StreetTrim", seg=8, bend=.08)
def cable(a, x, seed=0, z0=0, z1=SH): q = random.Random(seed); a.tube([(x + (0 if i in (0, 6) else q.uniform(-.02, .02)), .02, z0 + (z1 - z0) * i / 6) for i in range(7)], .011, "StreetTrim", seg=6); [a.box((.04, .012, .014), (x, .03, z), "StreetRust", bev=.002) for z in (.6, 1.7, 2.6) if z0 < z < z1]
def soot_paint(power=1.0, lo=.55, hi=.6, w=1.45, z0=WZ - H / 2, z1=WZ + H / 2):
    """Fire came out of the window and licked up the wall."""
    def f(P, N, m, R, G):
        x, y, z = P.T; n = noise(P, .9, 4, 21); wide = w * (1 + .25 * n); col = np.exp(-(x / wide) ** 4 * .8); up = np.where(z > z1 - .3, 1 + (hi - 1) * np.clip((z - z1) / (SH - z1), 0, 1), np.where(z > z0, .9 * np.clip(1 - np.maximum(np.abs(x) - W / 2, 0) / .45, 0, 1) , lo * np.clip(1 - (z0 - z) * .35, 0, 1) * .8)); s = np.where(y > -.25, col * up, 1.0) * power; s = np.clip(s * (1.15 + n * 1.1), 0, 1); s = np.where((y < -.25), np.clip(.85 + n * .5, .5, 1), s)
        return np.clip(R * .6 + np.clip(noise(P, .5, 3, 5) * 1.6 - .1, 0, .8) * (s < .9), 0, 1), np.maximum(np.clip(G, 0, 1) * .6, s)
    return f
def rain_paint(extra=None, sill=WZ - H / 2, hw=W / 2):
    """Three winters of rain: streaks from the sills and from every edge, black growth low down, render coming off."""
    def f(P, N, m, R, G):
        x, y, z = P.T; run = np.clip(noise(P * (1, 1, .09), .13, 3, 9) * 1.5 + .12, 0, 1); under = np.exp(-np.abs(np.abs(x) - hw * .82) * 5) * step(sill + .05, sill - .1, z) if False else np.where(z < sill, np.exp(-np.abs(np.abs(x) - hw * .80) * 5), 0) * np.clip(1 - (sill - z) * .55, 0, 1)
        g = np.clip(G * .75 + (run * .50 + under * .9) * (y > -.05) + np.clip(noise(P, 1.3, 4, 13) * 1.2, 0, .5) + np.clip(z - SH + .35, 0, 1) * .9 * (y > -.05) + np.clip(.28 - z, 0, 1) * 1.3 * (y > -.05), 0, 1)
        r = np.clip(R * .7 + np.clip(noise(P, .7, 4, 25) * 2.0 - .12, 0, 1), 0, 1)
        return (r, g) if extra is None else extra(P, N, m, r, g)
    return f
def rail(a, pts, h=.95, step_=.13, gap=(), slot="StreetRail", mid=True):
    """Balcony railing along a path."""
    P = [Vector(p) for p in pts]; a.tube([p + Vector((0, 0, h)) for p in P], .020, slot, seg=8); a.tube([p + Vector((0, 0, .10)) for p in P], .013, slot, seg=6); run = 0; i = 0
    for p, q in zip(P, P[1:]):
        L = (q - p).length
        while run < L:
            c = p + (q - p) * run / L
            if i not in gap: a.tube([c + Vector((0, 0, .10)), c + Vector((0, 0, h))], .0075, slot, seg=5, cap=False)
            run += step_; i += 1
        run -= L
    for p in (P[0], *P[1:-1], P[-1]): a.tube([p, p + Vector((0, 0, h))], .018, slot, seg=8)

# ---------------------------------------------------------------- what people left in their rooms
def cabinet(a, at, yaw=0, w=1.0, h=1.9, d=.5, fall=0, slot="StreetWood"):
    M = xf(at, (fall, 0, yaw)); t = .022; b = a.box
    def bx(s, c, m=slot, r=(0, 0, 0)): a.box(s, M @ Vector(c), m, bev=.003, rot=(r[0] + fall, r[1], r[2] + yaw))
    for s in (-1, 1): bx((t, d, h), (s * w / 2, 0, h / 2))
    for z in (.05, h * .35, h * .67, h - .01): bx((w, d - .02, t), (0, 0, z))
    bx((w, .008, h), (0, -d / 2, h / 2)); bx((w / 2 - .01, .02, h * .62), (-w / 4, d / 2, h * .33)); bx((w / 2 - .01, .02, h * .62), (w / 2 + .12, d / 2 + .2, h * .33), r=(0, 0, 68))
def bed(a, at, yaw=0):
    M = xf(at, (0, 0, yaw)); o = cube((-.95, -.45, .30), (.95, .45, .50), "StreetSeat", .12); k.pit(o, .10, .5, 3, 5); a.ob(o, M)
    for x in (-1, 1): a.tube([M @ Vector((x, -.46, 0)), M @ Vector((x, -.46, .8)), M @ Vector((x, .46, .8)), M @ Vector((x, .46, 0))], .016, "StreetRust", seg=8, bend=.06); a.tube([M @ Vector((x, -.46, .3)), M @ Vector((x, .46, .3))], .012, "StreetRust", seg=6)
    for y in (-.46, .46): a.tube([M @ Vector((-1, y, .3)), M @ Vector((1, y, .3))], .014, "StreetRust", seg=6)
def radiator(a, at, yaw=0, n=12, tilt=0):
    M = xf(at, (0, tilt, yaw))
    for i in range(n): a.box((.045, .09, .58), M @ Vector(((i - n / 2) * .055, 0, .42)), "StreetSignBone", bev=.02, seg=2, rot=(0, tilt, yaw))
    for z in (.18, .66): a.tube([M @ Vector((-n * .0275 - .1, 0, z)), M @ Vector((n * .0275 + .03, 0, z))], .017, "StreetRust", seg=8)
def lamp(a, at, seed=0): x, y, z = at; a.tube([(x, y, z), (x + .02, y, z - .4), (x + .06, y, z - .62)], .004, "StreetTrim", seg=5); a.lathe([(.03, .16), (.06, .14), (.18, .0), (.17, .0), (.05, .13)], "StreetSignRed", (x + .06, y, z - .78), (12, 8, 0), 20)
def mess(a, seed, n=26, y0=-4.2, y1=-.5, z=0.0, slot="StreetRoom", size=(.05, .30)):
    q = random.Random(seed)
    for i in range(n): s = q.triangular(size[0], size[1], size[0]); a.ob(k.chunk((s, s * q.uniform(.5, 1), s * q.uniform(.25, .6)), q.randrange(999), face=slot, cell=max(.05, s * .4)), xf((q.uniform(-2.2, 2.2), q.uniform(y0, y1), z + s * .15), (q.uniform(-25, 25), q.uniform(-25, 25), q.uniform(0, 360))))

# ---------------------------------------------------------------- bays, intact but dead
def dead_a(name="SM_StreetBayDeadA", slot="StreetWall"):
    a = Set(name); a.ob(wall(slot, [hole(slot=slot)])); frame(a); panes(a, (0, 0), 1); band(a); floor(a); party(a); cooler(a, -1.55, .36, 1); cable(a, 2.15, 1)
    o = cube((-1.5, -.185, 1.62), (1.5, -.165, 2.19), "StreetSignBone"); a.ob(o)
    a.finish("mesh", rain_paint(), ao=.3)
def dead_b(name="SM_StreetBayDeadB", slot="StreetWall"):
    """With a balcony somebody bolted on."""
    a = Set(name); a.ob(wall(slot, [hole(slot=slot)])); frame(a); panes(a, (0, .95), 2); band(a); floor(a); party(a); room(a, "StreetPaperGreen", left=False); d, w = 1.12, 3.9
    o = prism([(-w / 2, -.02), (w / 2, -.02), (w / 2, d - .2), (w / 2 - .2, d), (-w / 2 + .2, d), (-w / 2, d - .2)], -.14, .02, "z", "StreetWall"); boo(o, prism(blob_outline(w / 2 - .1, d + .02, .42, .34, 22, .5, 4), -.4, .4, "z", "StreetBreak", wob=.03, seed=2)); bisect(o, .2, "xy"); a.ob(o)
    for x in (-1.5, 1.5): a.tube([(x, 0, -.55), (x, .95, -.15)], .03, "StreetRust", seg=8); a.box((.10, .012, .16), (x, .006, -.55), "StreetRust", bev=.002)
    for i in range(4): k.Set.rebar(a, (1.55 + i * .1, d - .28 - i * .08, -.06), (.8, .7, -.1), .34, .006, .5, .5, i)
    rail(a, [(-w / 2 + .04, .02, .02), (-w / 2 + .04, d - .22, .02), (-w / 2 + .22, d - .04, .02), (w / 2 - .62, d - .04, .02)], gap=(17, 18, 25)); rail(a, [(w / 2 - .04, .02, .02), (w / 2 - .04, d - .5, .02)])
    a.box((.75, .42, .5), (-1.35, .45, .28), "StreetCase", bev=.01, rot=(0, 0, 8)); a.lathe([(0, 0), (.13, 0), (.17, .30), (.155, .30), (.13, .06), (0, .06)], "StreetSignRed", (.1, .75, .02), seg=20); k.weed(a, (.1, .75, .1), .75, 4); k.weed(a, (.14, .72, .1), .55, 5)
    a.finish("mesh", rain_paint(), ao=.3)
def loggia(name, broken, slot, seed, junk=True, tear=False):
    """A balcony pressed into the facade."""
    a = Set(name); w, h, r, d, c = 4.35, 2.35, .34, 1.25, 1.30; q = random.Random(seed); op = lambda e=0: rr(w + 2 * e, h + 2 * e, r + e, 7, 0, c); o = cube((-HB, -.22, 0), (HB, 0, SH), "StreetWall"); boo(o, prism(op(), -.6, .4, "y", "StreetWall")); bisect(o, .16, "xz"); a.ob(o)
    L = [[(x, 0 - .02, z) for x, z in op()], [(x, -d, z) for x, z in op()]]; o = prism(op(.06), -d, -.2, "y", "StreetWall"); boo(o, prism(op(), -d - .3, .3, "y", "StreetWall")); bisect(o, .2, "y"); a.ob(o)
    iw = dict(w=2.7, h=1.95, r=.26, z=1.22, x=-.45); o = prism(op(.03), -d - .12, -d, "y", slot); boo(o, prism(WIN(0, **iw), -d - .5, -d + .5, "y", slot)); bisect(o, .2, "xz"); a.ob(o)
    for e in (0,): a.sheet(WIN(0, **iw), [WIN(-.06, **iw)], .06, "StreetFrame", at=(0, -d - .03, 0), rot=(90, 0, 0), bev=.005); a.box((.07, .05, 1.9), (-.45 + .5, -d - .06, 1.22), "StreetFrame", bev=.005)
    panes(a, broken, seed, 2.7, 1.95, .26, 1.22, -.45, .5, -d - .06); floor(a, y1=-d if False else -.02); party(a); band(a)
    if max(broken) > 0: room(a, "StreetPaperOchre", left=False)
    z0, z1 = .16, 1.06; o = cube((-w / 2 - .02, -.05, z0), (w / 2 + .02, .05, z1), "StreetWall")
    for x in (-1.3, 0, 1.3): boo(o, prism(rr(1.05, .30, .15, 5, x, .62), -.3, .3, "y", "StreetWall"))
    if tear: boo(o, prism(blob_outline(1.35, 1.0, 1.1, .55, 30, .4, 3), -.3, .3, "y", "StreetBreak", wob=.03, seed=5)); [a.rebar((x, 0, z), (q.uniform(-.4, .4), q.uniform(-.1, .6), .6), q.uniform(.2, .6), .006, .6, .4, x) for x, z in ((.5, .85), (.85, .55), (1.2, .5), (1.6, .5), (2.0, .62))]
    bisect(o, .16, "xz"); a.ob(o)
    if not tear: a.box((w, .13, .05), (0, 0, z1 + .025), "StreetFrame", bev=.008)
    a.tube([(-2.0, -.35, 2.3), (0, -.35, 2.22), (2.0, -.35, 2.3)], .004, "StreetTrim", seg=5)
    if junk:
        for i, (x, ww, hh) in enumerate(((-1.45, .55, 1.15), (.95, .42, .75))):                          # washing nobody took in
            g = k.grid("rag", ww, hh, .022); V = k.verts(g); s = seed * 7 + i; tt = V[:, 1] / hh; V = np.column_stack([x + V[:, 0] - ww / 2 + noise(V + s, .4, 2, s) * .05 * tt, -.35 + noise(V * (1, .35, 1), .16, 2, s) * .07 * (tt + .2), 2.25 - V[:, 1] * (1 + .12 * noise(V * (1, 0, 0), .2, 1, s))]); k.setverts(g, V); g.data.materials.append(k.mat("StreetCurtain")); b = bmesh.new(); b.from_mesh(g.data)
            bmesh.ops.delete(b, geom=[f for f in b.faces if noise(np.array([f.calc_center_median()]) * (1, 1, .45), .13, 3, s)[0] * .9 + (2.25 - f.calc_center_median().z) / hh * .55 > .50], context="FACES"); b.to_mesh(g.data); b.free(); a.ob(k.thicken(g, .003), uv="kept")
        a.box((.6, .4, .95), (1.75, -.95, .62), "StreetShutter", bev=.012); k.weed(a, (-1.9, -.5, .02), 1.3, 6); a.box((.5, .35, .3), (-1.2, -.9, .30), "StreetCase", bev=.01, rot=(0, 0, 20)); cooler(a, -1.62, .45) if False else None
    else: cabinet(a, (1.55, -.98, 0), 0, .9, 1.25, .42); a.tube([(-1.9, -.9, 0), (-1.2, -1.0, 1.3)], .02, "StreetRust", seg=8); a.box((.45, .06, 1.1), (-1.75, -.6, .62), "StreetWood", bev=.006, rot=(0, 9, 70)); k.tuft(a, (1.9, -.12, .1), .35, 12, 3)
    a.finish("mesh", rain_paint(sill=.2, hw=2.1), ao=.45)
def dead_c(): loggia("SM_StreetBayLoggiaA", (0, 0), "StreetWallC", 3, junk=False)
def dead_d(): loggia("SM_StreetBayLoggiaB", (1.15, .8), "StreetWallB", 8, tear=True)
def dead_w():
    """Somebody boarded it up from outside, later somebody pulled half of it off."""
    a = Set("SM_StreetBayBoarded"); a.ob(wall(holes=[hole()])); frame(a, mull=()); band(a); floor(a); room(a, "StreetRoom"); q = random.Random(3); panes(a, (1.2, 1.1), 7)
    for i, (z, r_, x, w) in enumerate(((.95, 2, 0, 3.5), (1.22, -1, .05, 3.6), (1.49, 1.5, -.05, 3.4), (1.80, -14, .45, 3.0), (2.12, 1, -.75, 1.9))): o = cube((-w / 2, 0, -.11), (w / 2, .025, .11), "StreetWood", .12); V = k.verts(o); V[:, 1] += (V[:, 0] / w * 2) ** 2 * .012 + noise(V, .9, 1, i) * .02; V[:, 2] += (np.abs(V[:, 0]) > w / 2 - .06) * noise(V, .05, 1, i) * .03; k.setverts(o, V); a.ob(o, xf((x, .028, z), (0, r_, 0))); [a.lathe([(.006, 0), (.006, .003), (0, .004)], "StreetRust", (x + s * (w / 2 - .12), .058, z - s * math.sin(math.radians(r_)) * (w / 2 - .1)), (-90, 0, 0), 8) for s in (-1, 1)]
    cable(a, -2.1, 4); a.finish("mesh", rain_paint(), ao=.3)

# ---------------------------------------------------------------- bays you can look into
def bay_open(name="SM_StreetBayOpen", slot="StreetWall", paper="StreetPaperOchre"):
    """An empty window; its curtain (SM_StreetCurtain) hangs at (-.2, -.30, 2.38) and still moves."""
    a = Set(name); a.ob(wall(slot, [hole(slot=slot), prism(blob_outline(1.55, .82, .42, .30, 24, .5, 9), -.6, .4, "y", "StreetBreak", wob=.04, seed=8)])); frame(a); panes(a, (1.05, 1.15), 5); band(a); floor(a); room(a, paper); a.tube([(-1.75, -.30, 2.40), (1.75, -.30, 2.42)], .012, "StreetRail", seg=8)
    cabinet(a, (-1.5, -4.25, 0), 0, 1.2, 1.95, .5); bed(a, (1.2, -2.6, 0), 80); lamp(a, (.1, -2.3, SH - .2)); radiator(a, (-.2, -.34, 0), tilt=4); mess(a, 3, 22)
    for i in range(3): a.rebar((1.35 + i * .13, -.11, .72 + i * .03), (.1, .6, -.5), .3, .006, .5, .4, i)
    a.finish("mesh", rain_paint(), ao=.45)
def burnt(name, seed, sag):
    a = Set(name); q = random.Random(seed); cut = prism(blob_outline(q.uniform(-.9, .9), 2.28, 1.0, .40, 30, .4, seed), -.6, .4, "y", "StreetBreak", wob=.05, seed=seed); o = cube((-HB, -.22, 0), (HB, 0, SH), "StreetBurnt"); boo(o, hole(slot="StreetBurnt")); boo(o, cut); bisect(o, .13, "xz"); a.ob(o); f = Set("tmp")
    # the frame went soft and sank
    s = len(a.bm.verts); frame(a, slot="StreetBurntSteel", sill=True); a.bm.verts.ensure_lookup_table(); V = a.bm.verts[:][s:]
    for v in V: c = v.co; m = (1 - (c.x / 1.7) ** 2); c.z -= sag * m * (1 if c.z > WZ else .15) * (.5 + .5 * math.sin(c.x * 2 + seed)); c.y += sag * .5 * m * (c.z > WZ) * math.sin(c.x * 3.1 + seed)
    panes(a, (2, 1.25), seed)
    for nm in ("band",): a.ob(bisect(cube((-HB, -.02, -.16), (HB, .07, .05), "StreetBurnt"), .2, "x")); o = cube((-HB - .17, -.02, 0), (-HB + .17, .17, SH), "StreetWall"); bisect(o, .3, "z"); a.ob(o)
    o = cube((-HB, -DEEP, -.20), (HB, -.02, 0), "StreetBurnt"); bisect(o, .4, "xy"); a.ob(o); room(a, "StreetBurnt"); mess(a, seed, 34, slot="StreetBurnt")
    bed(a, (-1.2, -2.2, 0), 10) if seed % 2 else radiator(a, (.5, -.36, 0), tilt=9); cabinet(a, (1.3, -4.2, 0), 0, 1.0, 1.1, .45, slot="StreetBurnt")
    for i in range(6): x = q.uniform(-2, 2); a.tube([(x, q.uniform(-3, -.4), SH - .2), (x + q.uniform(-.2, .2), q.uniform(-2, -.4), SH - q.uniform(.5, 1.1)), (x + q.uniform(-.3, .3), q.uniform(-1.5, -.5), SH - q.uniform(.9, 1.4))], .006, "StreetTrim", seg=5, bend=.2)
    for i in range(5): a.rebar((-.8 + i * .4, -.11, 2.45 + q.uniform(-.1, .1)), (q.uniform(-.3, .3), .5, -.8), q.uniform(.2, .5), .006, .5, .4, i + seed)
    a.finish("mesh", soot_paint(), ao=.4)
def sooted():
    """Above the fire: black at the foot, clean at the top."""
    a = Set("SM_StreetBaySooted"); a.ob(wall("StreetBurnt", [hole(slot="StreetBurnt")])); frame(a); panes(a, (1.0, .9), 9); band(a); floor(a); room(a, "StreetRoom")
    s = soot_paint(1.0, 1.0, .0)
    def paint(P, N, m, R, G): r, g = rain_paint()(P, N, m, R, G); up = np.clip(1.15 - P[:, 2] / 2.3 + noise(P, .8, 4, 3) * 1.0, 0, 1) * np.exp(-(P[:, 0] / 1.7) ** 4 * .8); return r, np.where(P[:, 1] > -.25, np.maximum(g * .7, up), g)
    a.finish("mesh", paint, ao=.4)
def torn(name, seed, outline, floor_cut, flap, slot, things):
    """The front is gone and the floor with it: what is left of the floor hangs down on its bars."""
    a = Set(name); q = random.Random(seed); o = cube((-HB, -.22, 0), (HB, 0, SH), "StreetWall"); boo(o, hole()); c = prism(outline, -.7, .5, "y", "StreetBreak", wob=.06, seed=seed, fine=.06); boo(o, c); bisect(o, .17, "xz"); a.ob(o); room(a, slot)
    o = cube((-HB, -DEEP, -.20), (HB, .07, 0), "StreetRoom"); boo(o, prism(floor_cut, -.5, .3, "z", "StreetBreak", wob=.07, seed=seed + 1, fine=.06)); bisect(o, .3, "xy"); a.ob(o)
    x0, x1, y, L, tilt, yaw, hx = flap; M = xf((hx, y, -.08), (-tilt, 0, yaw)) @ Matrix.Translation((0, L / 2 + .12, -.1)); s = Set("x"); k.slab(x1 - x0, L, .19, seed + 5, a=None); o = bpy.data.objects[-1] if False else None
    o = k.slab(x1 - x0, L, .19, seed + 5, m="StreetRoom"); a.ob(o, M)
    for i in range(int((x1 - x0) / .17)):                                                         # the bars it hangs on
        X = -(x1 - x0) / 2 + .12 + i * .17 + q.uniform(-.03, .03); p = Vector((hx + X, y - .12, -.10)); e = M @ Vector((X, -L / 2 + .12, .1))
        if q.random() < .85: m = (p + e) / 2 + Vector((q.uniform(-.03, .03), .10, .07)); a.tube([p + Vector((0, -.15, 0)), p, m, e, e + (M.to_3x3() @ Vector((0, .15, 0)))], .008, "StreetRust", seg=6, bend=.08)
    for i in range(12): X = -(x1 - x0) / 2 + .1 + i * (x1 - x0 - .2) / 11; a.rebar(M @ Vector((X, L / 2 - .10, .09)), M.to_3x3() @ Vector((q.uniform(-.2, .2), 1, q.uniform(-.1, .3))), q.uniform(.15, .7), .008, .6, .25, i + seed)
    P = outline; n = len(P)
    for i in range(0, n):                                                                        # bars round the hole in the wall
        (x, z), (X, Z) = P[i], P[(i + 1) % n]; cx, cz = sum(p[0] for p in P) / n, sum(p[1] for p in P) / n
        if abs(x) > HB - .1 or not .1 < z < SH - .1 or q.random() < .35 or (abs(x) < W / 2 and abs(z - WZ) < H / 2): continue
        a.rebar((x, -.11 + q.choice((-.05, .05)), z), ((cx - x) * .6, q.uniform(-.2, .8), (cz - z) * .4), q.uniform(.15, .75), .0065, .7, .4, i + seed)
    o = cube((-HB - .17, -.02, 0), (-HB + .17, .17, SH), "StreetWall"); bisect(o, .3, "z"); a.ob(o); things(a); mess(a, seed, 30, -4.3, y - .3)
    a.finish("mesh", rain_paint(), ao=.5)
def torn_a():
    def things(a): cabinet(a, (-1.6, -4.25, 0), 0, 1.3, 2.0, .5); a.box((.62, .6, .85), (1.75, -4.2, .43), "StreetSignBone", bev=.02); lamp(a, (-.5, -3.2, SH - .2)); radiator(a, (2.1, -2.6, 0), 90)
    torn("SM_StreetBayTornA", 21, [(-2.2, .02), (-2.3, .9), (-1.75, 1.5), (-2.0, 2.2), (-1.2, 2.75), (-.2, 3.2), (1.0, 3.2), (1.7, 2.6), (2.25, 2.3), (2.0, 1.3), (2.35, .6), (2.2, -.3), (-2.1, -.3)], [(-2.2, .4), (-2.35, -1.2), (-1.5, -2.3), (-.4, -2.0), (.7, -2.75), (1.8, -2.3), (2.4, -1.0), (2.3, .4)], (-1.7, 1.5, -2.1, 1.9, 66, -5, 0), "StreetPaperGreen", things)
def torn_b():
    def things(a): bed(a, (.2, -3.7, 0), 4); cabinet(a, (2.0, -3.9, 0), -90, .9, 1.9, .5, 0); a.tube([(-2.2, -1.2, SH - .3), (-2.1, -.4, SH - .9), (-2.0, .3, SH - 1.7)], .03, "StreetRust", seg=8, bend=.3)
    torn("SM_StreetBayTornB", 34, [(-2.9, -.3), (-2.9, 1.6), (-2.3, 1.9), (-1.6, 2.7), (-1.1, 3.3), (.2, 3.3), (.5, 2.5), (1.3, 1.9), (.9, 1.2), (1.55, .6), (1.2, -.3)], [(-2.9, .4), (-2.9, -1.7), (-1.9, -2.9), (-.6, -2.2), (.5, -2.5), (1.4, -1.3), (1.3, .4)], (-1.4, 1.0, -2.2, 2.1, 48, 9, -.7), "StreetPaperOchre", things)
def torn_c():
    """Cut open over its whole width: one floor's section."""
    a = Set("SM_StreetBayTornC"); q = random.Random(5); o = cube((-HB, -.22, 0), (HB, 0, SH), "StreetWall"); boo(o, hole()); boo(o, prism([(-3, .55), (-2.1, .72), (-1.5, .4), (-.6, .6), (.4, .35), (1.2, .62), (2.0, .5), (3, .8), (3, 3.4), (-3, 3.4)], -.7, .5, "y", "StreetBreak", wob=.06, seed=2)); bisect(o, .17, "xz"); a.ob(o); room(a, "StreetTiles"); floor(a); band_ = bisect(cube((-HB, -.02, -.16), (HB, .07, .05), "StreetWall"), .3, "x"); a.ob(band_)
    for i in range(14): a.rebar((-2.4 + i * .36, -.11, .5), (q.uniform(-.5, .5), q.uniform(-.2, .7), 1), q.uniform(.2, .9), .0065, .7, .5, i)
    a.lathe([(0, .02), (.28, .02), (.36, .50), (.40, .52), (.37, .54), (.33, .5), (.26, .06), (0, .06)], "StreetSignBone", (-1.4, -3.4, 0), seg=28); a.box((.5, .42, .16), (.2, -4.35, .85), "StreetSignBone", bev=.04); a.tube([(.2, -4.5, .8), (.2, -4.45, .3), (.35, -4.5, 0)], .025, "StreetRail", seg=8, bend=.1); cabinet(a, (1.8, -4.2, 0), 0, .8, 1.6, .4); mess(a, 12, 40, slot="StreetTiles"); lamp(a, (.8, -2.5, SH - .2))
    a.finish("mesh", rain_paint(), ao=.5)

def curtain():
    """Cloth by itself: the game can blow it. Simulated in wind, origin at the rail."""
    q = random.Random(3); a = Set("SM_StreetCurtain"); w, h = 1.9, 1.95; g = k.grid("c", w, h, .035, lambda u, v: ((u - w / 2) * .62, .035 * math.sin(u * 21), -v)); pin = [i for i in range(g["nx"] + 1) if i % 3 == 0]; g.vertex_groups.new(name="pin").add(pin, 1.0, "REPLACE")
    f = bpy.data.objects.new("wind", None); bpy.context.collection.objects.link(f); f.rotation_euler = (math.radians(-68), 0, 0); bpy.context.view_layer.update()
    with bpy.context.temp_override(object=f, active_object=f): bpy.context.view_layer.objects.active = f; bpy.ops.object.forcefield_toggle()
    f.field.type = "WIND"; f.field.strength = 260; f.field.noise = 3; f.field.seed = 4; kit.simulate(g, 46, "pin", stiff=10, bend=.15, mass=.25, air=1.2); bpy.data.objects.remove(f); V = k.verts(g); b = bmesh.new(); b.from_mesh(g.data); uvl = b.loops.layers.uv.active
    dead = []
    for f_ in b.faces:
        u = sum((l[uvl].uv for l in f_.loops), Vector((0, 0))) / len(f_.loops); e = noise(np.array([[u.x * 3.2, u.y * .5, 0]]), .35, 3, 9)[0] * .9 + noise(np.array([[u.x, u.y, 0]]), .3, 3, 5)[0] * .5
        if u.y > h * (.80 - e * .55) or (abs(u.x - 1.25) < .05 * (u.y - .9) and u.y > .9): dead.append(f_)
    bmesh.ops.delete(b, geom=dead, context="FACES"); b.to_mesh(g.data); b.free(); g.data.materials.clear(); g.data.materials.append(k.mat("StreetCurtain")); a.ob(k.thicken(g, .003), uv="kept")
    for i in range(10): x = (i - 4.5) * .118; a.tube([(x + .017 * math.cos(t), 0, .006 + .017 * math.sin(t)) for t in np.arange(10) / 10 * 6.2832], .002, "StreetRust", seg=5, closed=True)
    a.finish("none", lambda P, N, m, R, G: (np.clip(noise(P, .4, 3, 3) * 1.5, 0, 1), np.clip(noise(P, .5, 3, 4) * 1.3 + np.clip(-.9 - P[:, 2], 0, 1) * .8, 0, 1)), ao=0, sharp=80)

# ---------------------------------------------------------------- street level
FONT = None
def text(a, s, size, at, rot, slot, deep=.03, font="BarlowCondensed-Medium.ttf", skip=(), tilt=None):
    """Letters as bodies, one by one. skip: those that fell off. tilt: {index: degrees}."""
    f = bpy.data.fonts.load(os.path.join(k.HERE, "../Fonts", font), check_existing=True); M = xf(at, rot); x = 0; parts = []
    for i, c in enumerate(s):
        cu = bpy.data.curves.new("t", "FONT"); cu.body, cu.font, cu.size, cu.extrude, cu.bevel_depth, cu.resolution_u = c, f, size, deep / 2, .004, 4; o = bpy.data.objects.new("t", cu); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); w = o.dimensions.x if c != " " else size * .25; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        x0 = min((v.co.x for v in me.vertices), default=0); parts.append((i, me, x - x0)); x += w + size * .07
    for i, me, px in parts:
        if i in skip or not len(me.vertices): continue
        o = bpy.data.objects.new("l", me); bpy.context.collection.objects.link(o); me.materials.clear(); me.materials.append(k.mat(slot)); L = Matrix.Translation((px - x / 2, 0, deep / 2)); t = (tilt or {}).get(i)
        if t: L = L @ Matrix.Translation((.1, size * .7, 0)) @ Matrix.Rotation(math.radians(t), 4, "Z") @ Matrix.Translation((-.1, -size * .7, 0))
        a.ob(o, M @ L)
    return x
def fascia(a, word, slot, letters, z=2.98, h=.52, skip=(), tilt=None, w=4.7, lean=0, font="BarlowCondensed-Medium.ttf", size=.40):
    """The sign box over a shop. It has been dark for three years."""
    M = xf((0, .02, z + h / 2), (0, lean, 0)); o = cube((-w / 2, 0, -h / 2), (w / 2, .16, h / 2), slot, .12); V = k.verts(o); V[:, 1] += noise(V, .9, 2, len(word)) * .022 * (V[:, 1] > .1); k.setverts(o, V); a.ob(o, M)
    for s in (-1, 1): a.box((.04, .19, h + .03), M @ Vector((s * w / 2, .085, 0)), "StreetFrame", bev=.005, rot=(0, lean, 0)); a.box((w, .19, .03), M @ Vector((0, .085, s * h / 2)), "StreetFrame", bev=.005, rot=(0, lean, 0))
    n = len(a.bm.verts); text(a, word, size, (0, 0, 0), (90, 0, 180), letters, skip=skip, tilt=tilt, font=font); a.bm.verts.ensure_lookup_table(); bmesh.ops.transform(a.bm, matrix=M @ Matrix.Translation((0, .163, -size * .34)), verts=a.bm.verts[:][n:])
def shopfront(a, hole_=True, slot="StreetWall", extra=()):
    op = lambda e=0: rr(4.3 + 2 * e, 2.46 + 2 * e, .26 + e, 6, 0, 1.63); o = cube((-HB, -.25, -.2), (HB, 0, GH), slot)
    if hole_: boo(o, prism(op(), -.6, .4, "y", slot))
    for e in extra: boo(o, e)
    bisect(o, .17, "xz"); a.ob(o); o = cube((-HB - .17, -.02, -.2), (-HB + .17, .17, GH), "StreetWall"); bisect(o, .3, "z"); a.ob(o); a.ob(bisect(cube((-HB, -.02, GH - .16), (HB, .10, GH + .05), "StreetWall"), .3, "x")); return op
def shop_room(a, slot="StreetRoom", seed=0):
    o = cube((-HB, -DEEP - .1, -.2), (HB, -DEEP, GH - .2), slot); bisect(o, .35, "xz"); a.ob(o); a.ob(bisect(cube((-HB - .07, -DEEP, -.2), (-HB + .07, -.2, GH - .2), slot), .35, "yz")); a.ob(bisect(cube((HB - .075, -DEEP, -.2), (HB - .05, -.2, GH - .2), slot), .35, "yz")); a.ob(bisect(cube((-HB, -DEEP, -.2), (HB, -.02, .05), "StreetTiles"), .3, "xy"))
def shutter(a, z0, z1, w=4.2, y=-.12, dents=(), lean=0.0, seed=0, slot="StreetShutter", M=None):
    """Rolled steel slats with their guides. dents: (x, z, radius, depth)."""
    n = max(2, int((z1 - z0) / .075)); nx = 60; V, F = [], []
    for j in range(n * 3 + 1):
        t = j / 3; ph = j % 3; z = z0 + (z1 - z0) * t / n; b = (0, .016, .013)[ph]
        for i in range(nx + 1): V.append((-w / 2 + w * i / nx, y + b, z))
    V = np.array(V); d = np.zeros(len(V))
    for x, z, r, q in dents: e = np.hypot((V[:, 0] - x) / r, (V[:, 2] - z) / r / .8); d -= q * np.exp(-e ** 2 * 1.6) * (1 + noise(V, .2, 2, seed) * .5)
    V[:, 1] += d + noise(V, 1.2, 2, seed) * .012; V[:, 2] += lean * V[:, 0] * np.clip(1 - (V[:, 2] - z0) / .9, 0, 1) + np.abs(d) * .12
    F = [(j * (nx + 1) + i + 1, j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1) for j in range(n * 3) for i in range(nx)]; o = obj("sh", V, F, (slot,)); o = k.thicken(o, .003); a.ob(o, M, offset=False); a.box((w, .03, .07), (0, y + (d[:nx].mean()), z0 + .02), "StreetFrame", bev=.006, rot=(0, -math.degrees(math.atan(lean)), 0)) if M is None and abs(d[:nx]).max() < .05 else None
    if M is None: [a.box((.06, .07, 2.55), (s * (w / 2 + .01), y, 1.63), "StreetFrame", bev=.004) for s in (-1, 1)]; a.box((w + .1, .26, .24), (0, y - .06, 2.80), "StreetFrame", bev=.01)
def step_(a): a.ob(bisect(cube((-HB, -.3, -.22), (HB, .16, .0), "StreetKerb"), .3, "x"))
def lean_weeds(a, seed, n=5): q = random.Random(seed); [k.tuft(a, (q.uniform(-2.4, 2.4), .19, -.02), q.uniform(.15, .4), 9, q.random()) for _ in range(n)]
def shop_a():
    a = Set("SM_StreetShopShut"); shopfront(a); shutter(a, .42, 2.8, dents=((-1.1, 1.0, .5, .10), (.9, .75, .35, .07), (.4, 1.9, .6, .05)), seed=1); fascia(a, "KELDO RADIO", "StreetSignGreen", "StreetSignBone", skip=(3,), tilt={8: -16}); step_(a); a.span((-2.1, -.5, .0), (2.1, -.2, .45), "StreetWall", bev=.01); a.ob(bisect(cube((-HB, -DEEP, GH - .2), (HB, -.02, GH), "StreetRoom"), .6, "xy"))
    for x in (-1.9, 1.9): a.box((.09, .05, .12), (x, -.08, .5), "StreetRust", bev=.006)
    for i, (x, z, w, h, t) in enumerate(((-2.28, 1.4, .30, .42, 2), (-2.30, 1.95, .28, .38, -5), (2.28, 1.7, .3, .42, 4))): o = cube((-w / 2, 0, -h / 2), (w / 2, .0015, h / 2), "StreetPaper", .05); V = k.verts(o); V[:, 1] += np.clip(noise(V, .18, 2, i) + .05 + V[:, 2] * .3, 0, 1) * .07; k.setverts(o, V); a.ob(o, xf((x, .004, z), (0, t, 0)))
    lean_weeds(a, 1); a.finish("mesh", rain_paint(sill=.5, hw=2.1), ao=.4)
def shop_b():
    """A chemist's, looted: the pane is out, shelves over each other."""
    a = Set("SM_StreetShopLooted"); op = shopfront(a); a.sheet(op(0), [op(-.07)], .07, "StreetFrame", at=(0, -.09, 0), rot=(90, 0, 0), bev=.006); [a.box((.07, .06, 2.4), (x, -.125, 1.63), "StreetFrame", bev=.005) for x in (-.55, .85)]; a.box((1.35, .06, .07), (.15, -.125, 2.35), "StreetFrame", bev=.005)
    for i, (x0, x1, b) in enumerate(((-2.08, -.58, .95), (.88, 2.08, 1.1))):
        o = prism(op(-.06), -.129, -.121, "y", "StreetGlass"); boo(o, cube((x0, -.3, 0), (x1, .3, 3), "StreetGlass"), "INTERSECT"); q = random.Random(i + 4); c, n, P = (x0 + x1) / 2, 15, []
        for j in range(n * 2): R = (1.1 if j % 2 == 0 else q.uniform(.5, .8)) * q.uniform(.8, 1.1) * b; A = PI * j / n; P.append((c + R * (x1 - x0) / 2 * math.cos(A) * 1.1, 1.75 + R * 1.2 * math.sin(A)))
        boo(o, prism(P, -.3, .3, "y", "StreetGlass")); a.ob(o)
    shop_room(a, "StreetTiles"); fascia(a, "APOTEKA NORVA", "StreetSignBone", "StreetSignGreen", skip=(7, 12), tilt={4: 11}); step_(a); M = xf((.62, -.35, .42), (0, 0, 62)); a.sheet(rr(1.22, 1.9, .03, 2, .61, .97), [rr(1.08, 1.7, .03, 2, .61, .99)], .045, "StreetFrame", at=(-.53, -.14, .05), rot=(90, 0, 62), bev=.004)
    for x, y, yaw, f in ((-1.7, -2.6, 90, 0), (.1, -3.2, 78, 28), (1.4, -2.9, 95, 0)): cabinet(a, (x, y, .05), yaw, 1.5, 1.8, .4, f, "StreetSignBone")
    a.box((2.2, .6, .95), (-.8, -1.5, .52), "StreetSignBone", bev=.01, rot=(0, 0, 6)); q = random.Random(2)
    for i in range(70): a.box((q.uniform(.05, .1), q.uniform(.03, .06), q.uniform(.06, .13)), (q.uniform(-2.2, 2.2), q.uniform(-3.8, -.4), .09), q.choice(("StreetPaper", "StreetSignBone", "StreetSignRed", "StreetSignGreen")), bev=.001, rot=(q.uniform(-90, 90), q.choice((0, 90)), q.uniform(0, 360)))
    mess(a, 5, 26, -3.8, -.4, .05, "StreetTiles", (.04, .2)); lean_weeds(a, 2); a.finish("mesh", rain_paint(sill=.5, hw=2.1), ao=.5)
def shop_c():
    """A bakery; the shutter jammed half way, the awning is a frame with rags."""
    a = Set("SM_StreetShopBakery"); shopfront(a, slot="StreetWallB"); shop_room(a, "StreetTiles"); shutter(a, 1.55, 2.8, dents=((.8, 1.7, .6, .12),), lean=.10, seed=5); fascia(a, "TILDE & ORM", "StreetSignRed", "StreetSignBone", tilt={2: 8}, skip=(9,)); step_(a); a.box((3.4, .7, 1.05), (.2, -2.4, .57), "StreetSignBone", bev=.012); a.box((3.4, .5, .35), (.2, -2.5, 1.28), "StreetGlass", bev=.005); cabinet(a, (-1.2, -4.3, .05), 0, 1.4, 2.1, .4, 0); mess(a, 8, 24, -3.8, -.4, .05, "StreetTiles", (.04, .22))
    P = lambda x, t: (x, .03 + 1.35 * t, 2.92 - .55 * t)
    for x in (-2.1, -.7, .7, 2.1): a.tube([P(x, 0), P(x, 1), (x, 1.40, 2.15)], .013, "StreetRust", seg=8, bend=.03)
    for t in (.02, 1): a.tube([P(-2.1, t), P(2.1, t)], .013, "StreetRust", seg=8)
    g = k.grid("aw", 4.2, 1.45, .05); V = k.verts(g); u, v = V[:, 0] - 2.1, V[:, 1] / 1.45; sag = -.16 * np.sin(PI * np.clip(v, 0, 1)) * (1 - ((u % 1.4) / .7 - 1) ** 2) + noise(V, .3, 2, 3) * .03; V = np.column_stack([u, .03 + 1.35 * v, 2.94 - .55 * v + sag]); k.setverts(g, V); b = bmesh.new(); b.from_mesh(g.data); C = np.array([f.calc_center_median() for f in b.faces]); d = noise(C * (1, .5, 1), .7, 3, 17) + (C[:, 1] - .7) * .12; bmesh.ops.delete(b, geom=[f for f, e in zip(b.faces[:], d) if e > .07], context="FACES"); b.to_mesh(g.data); b.free(); g.data.materials.append(k.mat("StreetSignRed")); a.ob(k.thicken(g, .003), uv="kept")
    lean_weeds(a, 3); a.finish("mesh", rain_paint(sill=.5, hw=2.1), ao=.5)
def shop_d():
    """Where something drove in: the front is torn out of the wall."""
    a = Set("SM_StreetShopRammed"); cut = prism([(-2.3, -.3), (-2.35, 1.3), (-2.15, 2.5), (-1.2, 2.95), (.3, 2.8), (1.6, 3.15), (2.2, 2.6), (2.38, 1.2), (2.3, -.3)], -.7, .5, "y", "StreetBreak", wob=.07, seed=6); o = cube((-HB, -.25, -.2), (HB, 0, GH), "StreetWallC"); boo(o, cut); bisect(o, .17, "xz"); a.ob(o); o = cube((-HB - .17, -.02, -.2), (-HB + .17, .17, GH), "StreetWall"); bisect(o, .3, "z"); a.ob(o); a.ob(bisect(cube((-HB, -.02, GH - .16), (HB, .10, GH + .05), "StreetWall"), .3, "x")); shop_room(a, "StreetRoom")
    fascia(a, "LUMA OPTIK", "StreetSignRed", "StreetSignBone", z=2.62, lean=-9, skip=(5, 8)); shutter(a, 1.7, 2.9, 2.3, seed=3, M=xf((1.1, .12, .15), (14, 10, 8)), dents=((-.6, 2.0, .5, .25), (.3, 2.4, .4, .2))); q = random.Random(1)
    for i in range(9): a.rebar((-2.1 + i * .52, -.12, 2.85 + .1 * math.sin(i * 2)), (q.uniform(-.4, .4), q.uniform(.1, .9), -.7), q.uniform(.3, .9), .007, .6, .5, i)
    for x, y, yaw, f in ((-1.8, -3.9, 5, 0), (1.5, -3.6, -20, 35)): cabinet(a, (x, y, .05), yaw, 1.2, 1.9, .4, f, "StreetSignBone")
    mess(a, 9, 60, -4, .2, .05, "StreetWallC", (.05, .42)); a.finish("mesh", rain_paint(sill=.0, hw=2.2), ao=.5)
def back():
    """The dark wall behind a bay of the fallen tower, so the sky does not show through its seams."""
    a = Set("SM_StreetBayBack"); a.ob(bisect(cube((-HB - .04, -DEEP - .30, -.04), (HB + .04, -DEEP - .06, SH + .04), "Dark"), .5, "xz")); a.finish("mesh", rain_paint(sill=-1), ao=.3)
def entry():
    """The house door, number and letter boxes; the step everybody sat on."""
    a = Set("SM_StreetShopEntry"); d = rr(1.15, 2.3, .16, 5, -.9, 1.27); w = rr(1.7, .95, .22, 5, 1.2, 1.75); o = cube((-HB, -.25, -.2), (HB, 0, GH), "StreetWallC"); boo(o, prism(d, -.6, .4, "y", "StreetWall")); boo(o, prism(w, -.6, .4, "y", "StreetWall")); bisect(o, .17, "xz"); a.ob(o); o = cube((-HB - .17, -.02, -.2), (-HB + .17, .17, GH), "StreetWall"); bisect(o, .3, "z"); a.ob(o); a.ob(bisect(cube((-HB, -.02, GH - .16), (HB, .10, GH + .05), "StreetWall"), .3, "x")); step_(a)
    a.sheet(rr(1.15, 2.3, .16, 5, -.9, 1.27), [rr(1.03, 2.18, .12, 5, -.9, 1.27)], .10, "StreetFrame", at=(0, -.10, 0), rot=(90, 0, 0), bev=.006); a.sheet(rr(1.02, 2.17, .12, 5), [rr(.56, .9, .12, 5, 0, .45)], .05, "StreetRail", at=(-.9 + .04, -.22, 1.27), rot=(90, 0, 0), bev=.006); a.ob(prism(rr(.58, .92, .12, 5, -.86, 1.72), -.20, -.192, "y", "StreetGlass")); a.box((.03, .05, .42), (-.52, -.15, 1.2), "Steel", bev=.01)
    a.sheet(w, [rr(1.58, .83, .17, 5, 1.2, 1.75)], .06, "StreetFrame", at=(0, -.10, 0), rot=(90, 0, 0), bev=.005); a.ob(prism(rr(1.6, .85, .17, 5, 1.2, 1.75), -.134, -.126, "y", "StreetGlass")); [a.tube([(.45 + i * .15, -.04, 1.25), (.45 + i * .15, -.04, 2.25)], .009, "StreetRust", seg=8) for i in range(11)]
    a.ob(prism(rr(1.5, 2.6, .16, 4, -.9, 1.27), -.62, -.56, "y", "Dark")); a.ob(prism(rr(2.0, 1.25, .2, 4, 1.2, 1.75), -.62, -.56, "y", "Dark")); [a.box(s, p, "Dark", bev=0) for s, p in (((4.3, .34, .04), (.15, -.42, 2.60)), ((.04, .34, 2.7), (-1.67, -.42, 1.3)), ((.04, .34, 2.7), (-.13, -.42, 1.3)), ((.04, .34, 1.3), (2.22, -.42, 1.75)))]
    for i in range(8): a.box((.17, .05, .12), (.05 + (i % 4) * .19 - .22 + .25, .02, .85 + (i // 4) * .14), "StreetShutter", bev=.004, rot=(0, 0, 24 if i == 5 else 0))
    a.box((.11, .03, .26), (-.16 - .02, .012, 1.35), "StreetFrame", bev=.004); [a.lathe([(.009, 0), (.009, .004), (0, .005)], "Steel", (-.18 + (i % 2) * .04 - .02, .027, 1.28 + (i // 2) * .035), (-90, 0, 0), 10) for i in range(8)]; text(a, "14", .34, (-1.95, .012, 1.9), (90, 0, 180), "StreetSignBone", .02); a.lathe([(0, .10), (.09, .09), (.14, .03), (.145, 0)], "StreetLens", (-.9, .0, 2.72), (-90, 0, 0), 24); a.ob(bisect(cube((-HB, -DEEP, GH - .2), (HB, -.02, GH), "StreetRoom"), .6, "xy"))
    a.ob(bisect(cube((-1.7, .10, -.22), (-.1, .48, -.06), "StreetKerb"), .2, "x")); lean_weeds(a, 4, 4); a.finish("mesh", rain_paint(sill=.9, hw=.9), ao=.4)

# ---------------------------------------------------------------- ends and tops
def gable(name, kind, seed):
    """The side of a house, one storey, facing +x, from the street (y = 0) back."""
    a = Set(name); q = random.Random(seed); o = cube((-.22, -BACK, 0), (0, 0, SH), "StreetWall"); bisect(o, .2, "yz"); a.ob(o); a.ob(bisect(cube((-.1, -BACK, -.16), (.06, 0, .05), "StreetWall"), .3, "y"))
    if kind == 0:
        for y in (-3.1, -6.6): a.box((.012, .6, .9), (.0, y, 1.5), "StreetGlass", bev=0); a.sheet(rr(.72, 1.02, .12, 4, 0, 0), [rr(.60, .90, .09, 4, 0, 0)], .03, "StreetFrame", at=(.0, y, 1.5), rot=(90, 0, 90), bev=.004)
        a.tube([(.07, -.5, 0), (.07, -.5, SH)], .055, "StreetRail", seg=12)
    else:                                                                                     # the house next door is gone, its rooms are still on the wall
        for y0, y1, s in ((-4.3, -.3, ("StreetPaperGreen", "StreetPaperOchre")[seed % 2]), (-6.3, -4.45, "StreetTiles"), (-9.2, -6.45, ("StreetPaperOchre", "StreetWallC")[seed % 2])): o = cube((-.02, y0, .02), (.022, y1, SH - .28), s); boo(o, prism(blob_outline(q.uniform(y0, y1), q.uniform(.4, 2.4), .6, .5, 24, .6, seed + int(y0)), -.5, .5, "x", "StreetWall")); bisect(o, .2, "yz"); a.ob(o)
        for y in (-4.37, -6.37, -.15): o = cube((-.05, y - .07, .0), (.16, y + .07, SH - .2), "StreetBreak"); bisect(o, .12, "yz"); k.pit(o, .10, .14, 3, int(-y * 10)); a.ob(o)
        o = cube((-.05, -BACK, SH - .24), (.22, 0, SH - .02), "StreetBreak"); bisect(o, .11, "yz"); k.pit(o, .13, .2, 3, seed); a.ob(o)
        for i in range(22): a.rebar((.16, -.3 - i * .42, SH - .13 + q.choice((-.05, .05))), (1, q.uniform(-.4, .4), q.uniform(-.5, .1)), q.uniform(.12, .8), .008, .6, .5, i + seed)
        a.tube([(.06, -5.9, 0), (.06, -5.9, 1.1), (.06, -5.2, 1.2)], .02, "StreetRail", seg=8, bend=.06)
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(R + np.clip(noise(P, .8, 4, 2) * 1.8 - .1, 0, 1), 0, 1), np.clip(G * .6 + np.clip(noise(P * (1, 1, .12), .22, 3, seed) * 1.3 + .15, 0, 1) * .6 + np.clip(noise(P, 1.6, 4, 8), 0, .5), 0, 1)), ao=.4)
def roof(name, seed, broken):
    a = Set(name); q = random.Random(seed); a.ob(bisect(cube((-HB, -BACK, -.2), (HB, .02, 0), "StreetRoom"), .7, "xy")); o = cube((-HB, -.24, -.16), (HB, .03, .85), "StreetWall")
    if broken: boo(o, prism([(-1.9, 1.2), (-1.6, .45), (-.9, .2), (-.2, .5), (.6, .05), (1.5, .35), (1.9, 1.2)], -.6, .6, "y", "StreetBreak", wob=.05, seed=seed)); [a.rebar((-1.2 + i * .42, -.1, .35), (q.uniform(-.3, .3), .3, 1), q.uniform(.2, .8), .007, .7, .5, i) for i in range(6)]
    bisect(o, .18, "xz"); a.ob(o); a.ob(bisect(cube((-HB, -.02, -.16), (HB, .10, .05), "StreetWall"), .3, "x"))
    if not broken:
        a.box((BW, .34, .05), (0, -.105, .875), "StreetFrame", bev=.008); a.tube([(1.2, -1.5, 0), (1.2, -1.5, 3.4)], .025, "StreetRust", seg=8); [a.tube([(1.2 - w, -1.5, z), (1.2 + w, -1.5, z)], .008, "StreetRust", seg=5) for w, z in ((.5, 3.3), (.42, 3.0), (.34, 2.75))]; a.tube([(1.2, -1.5, 2.2), (.1, -2.6, 0)], .004, "StreetTrim", seg=4)
    a.finish("mesh", rain_paint(sill=-1), ao=.4)
def tank():
    """Water tank on its hut; stands on a few of the roofs."""
    a = Set("SM_StreetRoofTank"); o = cube((-1.1, -.95, 0), (1.1, .95, 1.7), "StreetWall"); bisect(o, .25); a.ob(o); a.lathe([(0, 0), (.80, 0), (.80, 1.3), (.6, 1.5), (0, 1.52)], "StreetRail", (0, 0, 1.75), seg=28); [a.lathe([(.80, 0), (.825, .015), (.80, .03)], "StreetRust", (0, 0, 1.75 + z), seg=28) for z in (.2, .7, 1.2)]; a.tube([(.8, 0, 2.0), (1.0, 0, 1.9), (1.0, 0, 0)], .03, "StreetRust", seg=8, bend=.1); a.finish("mesh", rain_paint(sill=-1), ao=.3)
def stump(name, seed):
    """The torn top of a house: walls that end in the air, the floor below them open to the sky."""
    a = Set(name); q = random.Random(seed); pts = [(-3, 3.2)] + [(-HB + BW * i / 9, (.55 + 1.3 * q.random()) * (.5 if 2 < i < 7 else 1.25)) for i in range(10)] + [(3, 3.2)]; o = cube((-HB, -.22, 0), (HB, 0, SH), "StreetWall"); boo(o, hole()); boo(o, prism(pts + [(3, 4), (-3, 4)], -.6, .5, "y", "StreetBreak", wob=.07, seed=seed)); bisect(o, .16, "xz"); a.ob(o); a.ob(bisect(cube((-HB, -.02, -.16), (HB, .07, .05), "StreetWall"), .3, "x"))
    o = cube((-HB, -DEEP, -.2), (HB, -.02, 0), "StreetRoom"); boo(o, prism(blob_outline(.6, -4.4, 1.6, 1.2, 26, .4, seed), -.6, .4, "z", "StreetBreak", wob=.06, seed=seed)); bisect(o, .3, "xy"); a.ob(o)
    o = cube((-HB - .07, -DEEP, 0), (-HB + .07, -.2, SH), "StreetPaperGreen"); boo(o, prism([(-6, 1.2 + q.random()), (-3.4, .5), (-2.2, 1.6), (-1.2, 1.0), (0.2, 2.2), (.2, 5), (-6, 5)], -HB - .5, -HB + .5, "x", "StreetBreak", wob=.06, seed=seed)); bisect(o, .2, "yz"); a.ob(o)
    for x, z in pts[1:-1]:
        for d in (-.06, .06): a.rebar((x + q.uniform(-.2, .2), -.11 + d, max(.2, z - .1)), (q.uniform(-.4, .4), q.uniform(-.2, .5), 1), q.uniform(.3, 1.3), .0075, .7, .5, q.random())
    mess(a, seed, 40, size=(.06, .5)); k.weed(a, (1.4, -.6, 0), .8, 3); k.tuft(a, (-1, -.5, 0), .4, 14, 4); a.finish("mesh", rain_paint(), ao=.5)
def plinth():
    """The foot of the house at the end of the street. Its stairs go down to the cellar door."""
    a = Set("SM_StreetEndPlinth"); o = cube((7.72, -12.3, 2.2), (8.04, 18.3, 3.2), "StreetWall"); boo(o, cube((7, 1.99, 1), (9, 4.01, 2.62), "StreetWall")); bisect(o, .2, "yz"); a.ob(o, offset=False); a.ob(bisect(cube((8.0, -12.3, 3.1), (8.10, 18.3, 3.22), "StreetWall"), .3, "y"), offset=False)
    for y in (-8.5, -3.5, 8.2, 13.4): a.box((.02, .7, .4), (8.045, y, 2.78), "Dark", bev=0); [a.tube([(8.055, y - .3 + i * .12, 2.57), (8.055, y - .3 + i * .12, 2.99)], .008, "StreetRust", seg=6) for i in range(6)]
    a.box((.06, .5, .28), (8.07, 4.62, 2.95), "StreetFrame", bev=.006); text(a, "CELLAR", .13, (8.105, 4.62, 2.90), (90, 0, 90), "StreetSignBone", .006) if False else None
    q = random.Random(2)
    for i in range(16): y = q.choice((q.uniform(-12, 1.5), q.uniform(4.6, 18))); k.tuft(a, (8.07, y, 2.36), q.uniform(.15, .5), 10, q.random()); q.random() < .3 and k.weed(a, (8.10, y + .1, 2.36), q.uniform(.4, .9), q.random())
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(R + np.clip(noise(P, .6, 4, 2) * 1.8 - .1, 0, 1), 0, 1), np.clip(G * .7 + np.clip(2.95 - P[:, 2], 0, 1) * 1.3 + np.clip(noise(P, .7, 4, 8), 0, .5), 0, 1)), ao=.4)

def build(asset):
    for f, n in ((dead_a, "BayDeadA"), (dead_b, "BayDeadB"), (dead_c, "BayLoggiaA"), (dead_d, "BayLoggiaB"), (dead_w, "BayBoarded"), (bay_open, "BayOpen"), (sooted, "BaySooted"), (torn_a, "BayTornA"), (torn_b, "BayTornB"), (torn_c, "BayTornC"), (curtain, "Curtain"), (shop_a, "ShopShut"), (shop_b, "ShopLooted"), (shop_c, "ShopBakery"), (shop_d, "ShopRammed"), (entry, "ShopEntry"), (back, "BayBack"), (plinth, "EndPlinth")): asset(f, "SM_Street" + n)
    for n, f in (("BayPaintA", lambda: dead_a("SM_StreetBayPaintA", "StreetWallB")), ("BayPaintB", lambda: dead_b("SM_StreetBayPaintB", "StreetWallB")), ("BayPaintOpen", lambda: bay_open("SM_StreetBayPaintOpen", "StreetWallB", "StreetPaperGreen")), ("BayGreenA", lambda: dead_a("SM_StreetBayGreenA", "StreetWallC")), ("RoofTank", tank)): asset(f, "SM_Street" + n)
    for n, s, g in (("BayBurntA", 11, .16), ("BayBurntB", 14, .10)): asset(lambda n=n, s=s, g=g: burnt("SM_Street" + n, s, g), "SM_Street" + n)
    for n, k_, s in (("GableA", 0, 1), ("GableB", 1, 2), ("GableC", 1, 3)): asset(lambda n=n, k_=k_, s=s: gable("SM_Street" + n, k_, s), "SM_Street" + n)
    for n, s, b in (("RoofA", 1, False), ("RoofB", 2, True)): asset(lambda n=n, s=s, b=b: roof("SM_Street" + n, s, b), "SM_Street" + n)
    for n, s in (("TopTornA", 4), ("TopTornB", 9)): asset(lambda n=n, s=s: stump("SM_Street" + n, s), "SM_Street" + n)

KIND = dict(p="BayPaintA", q="BayPaintB", P="BayPaintOpen", g="BayGreenA", a="BayDeadA", b="BayDeadB", c="BayLoggiaA", d="BayLoggiaB", w="BayBoarded", o="BayOpen", e="BaySooted", u="BayBurntA", v="BayBurntB", t="BayTornA", s="BayTornB", r="BayTornC", R="RoofA", Q="RoofB", X="TopTornA", Y="TopTornB", K="ShopShut", L="ShopLooted", B="ShopBakery", M="ShopRammed", E="ShopEntry")
# Every house from the roof down to the shops, as you see it from the street, left to right. A blank: nothing there any more.
HOUSES = [  # (corner left as you face it, yaw, rows, gables left / right)
    ("right 1", (37.5, -7), 0, ["RRQRR", "acadb", "caeca", "dovga", "abucc", "cavdw", "bauag", "agoca", "LBEKL"], "B", "A"),
    ("right 2", (61.0, -7), 0, ["XR  ", "wcYX", "adts", "cosr", "abut", "KELM"][:0] or ["RQXY", "gcst", "dgts", "cgrr", "KEBM"], "A", "C"),
    ("right 3", (79.2, -7), 0, ["YXQ", "dPp", "pqp", "BLE"], "C", "C"),
    ("stump", (96.6, -7.4), 0, ["XYX", "tst", "BLM"], "C", "B"),
    ("left 1", (12.1, 13), 180, ["RQRR", "cabc", "aocd", "bcga", "adcg", "cgbo", "wcad", "abdg", "cogb", "KMBE"], "A", "A"),
    ("left 2", (33.2, 13), 180, ["RRR", "pcq", "qpd", "pep", "pvP", "cuq", "qvp", "LEK"], "A", "B"),
    ("left 3", (49.2, 13), 180, ["X  ", "aY ", "rtX", "dsr", "BLM"], "B", "C"),
    ("left 4", (66.8, 13), 180, ["YXR", "rcp", "tpq", "sdp", "Pcw", "ELB"], "C", "A"),
]
def place():
    q = random.Random(4); curtains = 0
    def house(corner, yaw, rows, gl, gr, zb=Z0 + .14, ground_=True):
        """corner: front corner at the left as you face the house, which is its high x end."""
        nonlocal curtains
        M = Matrix.Translation((*corner, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); n = len(rows[-1]); rows = rows[::-1]
        for j, row in enumerate(rows):
            z = zb + (0 if j == 0 else GH * ground_ + (j - ground_) * SH)
            for i, c in enumerate(row):
                if c == " ": continue
                p = M @ Vector((-(i + .5) * BW, 0, 0)); put("SM_Street" + KIND[c], (p.x, p.y, z), yaw)
                if c == "o" : c_ = M @ Vector((-(i + .5) * BW - .25, -.30, 0)); curtains += 1; put("SM_StreetCurtain", (c_.x, c_.y, z + 2.40), yaw, id=f"StreetCurtain{curtains}", moves=True)
            if j == len(rows) - 1 or not row.strip(): continue
            up = rows[j + 1]; L = [i for i, c in enumerate(row) if c != " "]; h = GH if j == 0 and ground_ else SH
            if not L or row[L[0]] in "RQXY" and False: continue
            solid_ = lambda c: c not in " "
            for s, g, i in ((1, gl, L[0]), (-1, gr, L[-1])):
                if row[i] in "RQXY": continue
                kind = g if (s > 0 and i == 0) or (s < 0 and i == n - 1) else "C"; x = -(i if s > 0 else i + 1) * BW; p = M @ Vector((x, 0 if s > 0 else -BACK, 0)); zs = [z] if h == SH else [z - .0, z + GH - SH]
                for zz in zs: put("SM_StreetGable" + kind, (p.x, p.y, zz), yaw + (0 if s > 0 else 180))
    for name, c, yaw, rows, gl, gr in HOUSES: house(c, yaw, rows, gl, gr)
    house((8.0, -12.3), -90, ["RRQRRR", "agbcad", "cadaga", "aocabc", "dgaubd", "cagvca", "abcuag", "cagcda"], "A", "A", 3.2, False); put("SM_StreetEndPlinth", (0, 0, 0))
    for x, y, z, yaw in ((19, -12, 30.3, 10), (29.5, 18, 33.2, 80), (3.0, -6, 23.9, 45), (2.5, 11, 23.9, 0), (36.5, 18.5, 24.3, 20)): put("SM_StreetRoofTank", (x, y, z), yaw)
    for x, y, yaw, n in ((34.4, -16.6, 90, 3), (57.6, -16.6, 90, 3), (76.0, -16.6, 90, 2), (61.0, 22.6 + 9.5 - 9.5, 90, 0), (2.8, -23.6, 90, 4)): [put("SM_StreetGable" + ("A" if j % 2 else "C"), (x, y, Z0 + j * SH), yaw) for j in range(n)]                         # what closes the gaps between the houses
    for x, y, n in ((70.2, 22.8, 3), (17.4, 29.6, 5)): [put("SM_StreetGable" + ("A" if j % 2 else "C"), (x, y, Z0 + j * SH), -90) for j in range(n)]
