"""The chemist's: front, shop, back rooms; the alley's walls; the houses, wrecks and rubble of the street."""
from area1_kit import *
import bpy, bmesh
import houses as h0
from kit import rr, rect
F, SX0, SX1 = plan.FLOOR, 13.2, 28.1
CEIL, BACKC = 3.10, 2.95                               # underside of the hung ceiling, of the slab behind (world heights)
GREEN, BONE, TILE, BRICK, DARK = "Area1ConcretePeelGreen", "Area1ConcretePeelBone", "Area1ConcreteWallTile", "Area1ConcreteBrick", "StreetRoom"

def slots(o, fn):
    """Gives faces their slot by place and direction: fn(centre, normal) -> name or None."""
    me = o.data; names = [m.name for m in me.materials]
    for p in me.polygons:
        s = fn(p.center, p.normal)
        if s and names[p.material_index] not in ("StreetBreak", BRICK):
            if s not in names: names.append(s); me.materials.append(k.mat(s))
            p.material_index = names.index(s)
    return o
def cutz(o, *zs):
    b = bmesh.new(); b.from_mesh(o.data)
    for z in zs: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-5)
    b.to_mesh(o.data); b.free(); return o
def gap(name): x, y, w, h, ax = plan.OPEN[name]; c = x if ax == "x" else y; return rect(c - w / 2, F - .02, c + w / 2, F + h)
def upright(axis, at, t, a, b, z0, z1, holes=(), fn=None, cell=.22, scars=(), zs=()):
    """A wall along an axis through `at`, t thick. scars: (along, z, rx, rz, side, seed): the plaster is off there, brick behind."""
    c = cube((a, at - t / 2, z0), (b, at + t / 2, z1), DARK) if axis == "x" else cube((at - t / 2, a, z0), (at + t / 2, b, z1), DARK); ax = "y" if axis == "x" else "x"
    for q in holes: boo(c, prism(q, at - t, at + t, ax, "StreetKerb"))
    for u, z, rx, rz, s, sd in scars: boo(c, prism(blob_outline(u, z, rx, rz, 60, .20, sd), at + s * (t / 2 - .028), at + s * (t / 2 + .1), ax, BRICK, wob=.012, seed=sd, fine=.04))
    if zs: cutz(c, *zs)
    bisect(c, cell, "xz" if axis == "x" else "yz"); return slots(c, fn) if fn else c
def frame(a, name, t=.2, m="StreetFrame", deep=.05):
    """A pressed steel door frame round an opening."""
    x, y, w, h, ax = plan.OPEN[name]; j = .075; U = [(-w / 2 - j, 0), (-w / 2, 0), (-w / 2, h), (w / 2, h), (w / 2, 0), (w / 2 + j, 0), (w / 2 + j, h + j), (-w / 2 - j, h + j)]
    for s in (-1, 1):
        d = s * (t / 2 + .004); at = (x, y + d + .011, F) if ax == "x" else (x + d - .011, y, F); a.sheet(U, [], .022, m, at=at, rot=(90, 0, 0) if ax == "x" else (90, 0, 90), bev=.004)
    for u, v, su, sv in ((-w / 2 - .006, h / 2, .02, h), (w / 2 + .006, h / 2, .02, h), (0, h + .006, w + .04, .02)): a.box((su, t + .02, sv) if ax == "x" else (t + .02, su, sv), (x + u, y, F + v) if ax == "x" else (x, y + u, F + v), m, bev=.003)
def aged(P, N, m, R, G, dark=.5, seed=1):
    up = np.abs(N[:, 2]) > .7; low = np.clip(1 - (P[:, 2] - F) / .45, 0, 1); run = np.clip(noise(P * (1, 1, .09), .15, 3, seed) * 1.5 - .05, 0, 1) * np.clip((P[:, 2] - .6) / 1.6, 0, 1); damp = np.clip(noise(P, 1.5, 4, seed + 4) * 1.7 - .25, 0, 1)
    return np.clip(R + np.clip(noise(P, .55, 4, seed + 2) * 2.0 - .35, 0, .95), 0, 1), np.clip(G * .6 + np.where(up, damp * .9, low * .75 * (1 + noise(P, .4, 2, seed)) + run * .6 + damp * dark), 0, 1)

# ---------------------------------------------------------------- the front. Its own axes: x = 0 the middle of the door, y = 0 the face, z = 0 the road
def front():
    a = Set("SM_Area1ShopFront"); win = lambda x, e=0.0: rr(4.1 + 2 * e, 2.3 + 2 * e, .26 + e, 6, x, 1.80); dr = [(x, z) for x, z in rr(1.9, 2.45, .16, 5, 0, F + 1.225) if z > 1.3] + [(-.95, -.3), (.95, -.3)]
    o = cube((-7.65, -.25, -.2), (7.65, 0, 3.6), "StreetWallC")
    for c in (win(-5.1), win(5.1), dr): boo(o, prism(c, -.6, .4, "y", "StreetWall"))
    bisect(o, .17, "xz"); a.ob(o); a.ob(bisect(cube((-7.65, -.02, 3.44), (7.65, .10, 3.65), "StreetWall"), .3, "x"))
    for x in (-7.48, -2.55, 2.55, 7.48): a.ob(bisect(cube((x - .17, -.02, -.2), (x + .17, .17, 3.6), "StreetWall"), .3, "z"))
    for x in (-5.1, 5.1):
        a.sheet(win(x), [win(x, -.07)], .07, "StreetFrame", at=(0, -.09, 0), rot=(90, 0, 0), bev=.006); [a.box((.065, .06, 2.2), (x + d, -.125, 1.8), "StreetFrame", bev=.005) for d in (-.7, .7)]; a.ob(bisect(cube((x - 2.0, -.28, .56), (x + 2.0, .10, .65), "StreetKerb"), .2, "x"))
    for i, (x0, x1, b, z) in enumerate(((-7.1, -5.83, 1.08, 1.9), (-5.77, -4.43, .98, 1.95), (-4.37, -3.1, 1.15, 1.8), (3.1, 4.37, .55, 2.0), (4.43, 5.77, 0, 0), (5.83, 7.1, .42, 1.4))):                # the panes: west gone but for the rim, east still there
        x = -5.1 if x1 < 0 else 5.1; g = prism(win(x, -.06), -.129, -.121, "y", "StreetGlass"); boo(g, cube((x0, -.3, 0), (x1, .3, 3.2), "StreetGlass"), "INTERSECT"); q = random.Random(i + 4)
        if b:
            c, n, P = (x0 + x1) / 2 + q.uniform(-.1, .1), 15, []
            for j in range(n * 2): R = (1.1 if j % 2 == 0 else q.uniform(.5, .8)) * q.uniform(.82, 1.1) * b; A = PI * j / n; P.append((c + R * (x1 - x0) / 2 * math.cos(A) * 1.1, z + R * 1.12 * math.sin(A)))
            boo(g, prism(P, -.3, .3, "y", "StreetGlass"))
        if len(g.data.polygons): a.ob(g)
    q = random.Random(9)
    for i, (z, t, l) in enumerate(((.95, 2, 4.0), (1.28, -3, 3.9), (1.62, 1, 4.1), (2.02, 6, 3.6), (2.42, -2, 4.0))): o = cube((-l / 2, -.014, -.10), (l / 2, .014, .10), "StreetWood", .25); V = verts(o); V[:, 1] += noise(V, 1.1, 2, i) * .03; setverts(o, V); a.ob(o, xf((5.1 + q.uniform(-.1, .1), -.21, z), (0, t, 0)))          # boarded from inside
    for s in (-1, 1): a.box((.06, .16, 2.5), (s * .93, -.12, F + 1.22), "StreetFrame", bev=.006)
    a.box((1.9, .16, .07), (0, -.12, F + 2.415), "StreetFrame", bev=.006); a.box((1.86, .30, .03), (0, -.13, F + .004), "StreetAlu", bev=.004)
    M = xf((-.90, -.16, F + .02), (0, 0, -104)); D = [rr(.90, 2.34, .03, 2, .45, 1.17), [rr(.76, 2.10, .03, 2, .45, 1.22)]]; a.sheet(*D, .045, "StreetFrame", at=M.to_translation(), rot=(90, 0, -104), bev=.004); a.tube([(.80, .05, .85), (.80, .09, .85), (.80, .09, 1.35), (.80, .05, 1.35)], .012, "StreetAlu", seg=10, bend=.02) if False else None      # one wing stands open, the other lies inside: see DoorFallen
    h0.fascia(a, "APOTEKA  NORVA", "StreetSignGreen", "StreetSignBone", z=2.97, h=.48, w=9.6, size=.46, skip=(5,), tilt={11: 12}); h0.shutter(a, 2.52, 2.92, dents=((-.8, 2.6, .5, .08),), lean=.035, seed=3, M=xf((-5.1, .02, 0)))
    for x, c in ((-6.6, .5), (3.2, .4), (6.9, .6)): k.tuft(a, (x, .18, .12), c * .7, 10, x)
    a.tube([(7.2, .06, 3.5), (7.2, .06, 2.2), (7.2, .06, .15)], .045, "StreetRail", seg=12); [a.box((.16, .05, .05), (7.2, .04, z), "StreetRust", bev=.004) for z in (.9, 2.1, 3.1)]
    a.finish("mesh", h0.rain_paint(sill=.6, hw=6.8), ao=.4)
def door_fallen():
    a = Set("SM_Area1DoorFallen"); a.sheet(rr(2.34, .90, .03, 2), [rr(2.10, .76, .03, 2)], .045, "StreetFrame", bev=.004); q = random.Random(4); g = prism(rr(2.1, .76, .02, 2), .018, .026, "z", "StreetGlass"); boo(g, prism(blob_outline(.2, .05, .75, .33, 22, .7, 3), -.1, .1, "z", "StreetGlass")); a.ob(g); a.tube([(-.2, -.36, .05), (-.2, -.36, .10), (.3, -.36, .10), (.3, -.36, .05)], .012, "StreetAlu", seg=10, bend=.02); a.finish("mesh", grime(0, 0, .4), ao=.2)

# ---------------------------------------------------------------- the shop
def shop_floor():
    a = Set("SM_Area1ShopFloor"); o = cube((SX0 - .1, -16.8, -.1), (SX1 + .1, -7.72, F), "Area1ConcreteTile")
    for i, (x, y, rx, ry) in enumerate(((22.6, -9.0, .8, .5), (17.0, -14.0, .7, .35), (26.8, -13.4, .6, .9), (14.5, -8.6, .7, .5), (20.2, -11.6, .5, .7))): boo(o, prism([(round((u - 13) / .25) * .25 + 13 + .003 * j, round(v / .25) * .25) for j, (u, v) in enumerate(blob_outline(x, y, rx, ry, 26, .5, i))], F - .016, F + .1, "z", "Area1ConcreteFloor", seed=i)) if False else boo(o, prism(blob_outline(x, y, rx, ry, 60, .28, i), F - .014, F + .1, "z", "Area1ConcreteFloor", wob=.03, seed=i))
    bisect(o, .3, "xy"); V = verts(o); V[:, 2] += (V[:, 2] > .1) * noise(V, 2.2, 3, 5) * .006; setverts(o, V); a.ob(o, offset=False)
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(noise(P, 1.2, 4, 3) * 1.6, 0, .9), np.clip(G * .5 + .22 + np.clip(noise(P, 1.7, 4, 6) * 1.8, 0, .8) + np.clip(1 - np.minimum.reduce([P[:, 0] - SX0, SX1 - P[:, 0], P[:, 1] + 16.6]) / .5, 0, 1) * .5 + np.clip(1 - np.hypot((P[:, 0] - 15.5) / 3, (P[:, 1] + 7.8) / 2), 0, 1) * .8, 0, 1)), ao=.1)
def shop_walls():
    a = Set("SM_Area1ShopWalls"); zs = (F + 1.10, F + 2.25)
    a.ob(upright("x", -16.7, .2, SX0 - .05, SX1 + .05, 0, 3.6, [gap("counter")], lambda c, n: (TILE if c.z < zs[1] else BONE) if n.y > .5 else (GREEN if c.z < F + 1.25 else BONE) if n.y < -.5 else None, scars=((22.4, 1.4, .8, .55, -1, 4), (26.2, 2.6, .9, .4, 1, 7)), zs=(*zs, F + 1.25)), offset=False)
    a.ob(upright("y", 28.2, .2, -16.75, -7.72, 0, 3.6, (), lambda c, n: (GREEN if c.z < zs[0] else BONE) if n.x < -.5 else None, scars=((-9.2, 2.4, .6, .5, -1, 3),), zs=zs), offset=False)
    a.ob(upright("x", -7.76, .03, SX0, SX1, 0, 3.6, [[(p[0], p[1]) for p in rr(4.1, 2.3, .26, 6, 15.55, 1.80)], rr(4.1, 2.3, .26, 6, 25.75, 1.80), rect(19.7, -.1, 21.6, F + 2.45)], lambda c, n: (GREEN if c.z < zs[0] else BONE) if n.y < -.5 else None, zs=zs), offset=False)
    for x0, x1 in ((SX0, 15.9), (17.3, SX1)): a.box((x1 - x0, .018, .10), ((x0 + x1) / 2, -16.592, F + .05), "StreetTrim", bev=.004)
    a.box((.018, 8.8, .10), (28.092, -12.1, F + .05), "StreetTrim", bev=.004); a.box((.018, 8.8, .10), (13.208, -12.1, F + .05), "StreetTrim", bev=.004); frame(a, "counter"); a.box((.085, .012, .085), (17.6, -16.594, F + 1.2), "Area1MetalWhite", bev=.006)
    a.finish("mesh", aged, ao=.3)
def west_wall():
    """Between the shop and the alley: brick outside, plaster inside."""
    a = Set("SM_Area1WestWall"); z1, z2 = F + 1.10, F + 1.25
    def skin(c, n):
        if n.x < -.5: return BRICK if c.z > 1.1 else "Area1ConcreteBrickPaint"
        if n.x > .5: return (GREEN if c.z < (z1 if c.y > -16.7 else z2) else BONE)
    a.ob(upright("y", 13.1, .2, -25.1, -7.5, -.1, 3.6, [gap("side")], skin, scars=((-21.8, 1.9, .7, .6, 1, 11), (-10.4, 1.5, .6, .8, 1, 12)), zs=(1.1, z1, z2)), offset=False); frame(a, "side", m="StreetRail")
    a.box((.36, 1.5, .03), (12.82, -17.9, F + 2.52), "StreetRail", bev=.004, rot=(0, -9, 0)); [a.tube([(13.0, -17.9 + s * .6, F + 2.2), (12.7, -17.9 + s * .6, F + 2.50)], .011, "StreetRust", seg=8) for s in (-1, 1)]; a.ob(cube((12.55, -18.7, -.1), (13.0, -17.1, .13), "StreetKerb", .2), offset=False)
    for y, r in ((-9.2, .055), (-14.6, .04), (-14.75, .04), (-21.2, .06)): a.tube([(12.93, y, 3.6), (12.93, y, .5), (12.80, y, .12)], r, "StreetRail", seg=12, bend=.1); [a.box((.07, r * 3, .03), (12.965, y, z), "StreetRust", bev=.003) for z in (.8, 1.9, 3.0)]
    a.tube([(12.95, -8, 2.95), (12.95, -24.6, 2.8)], .022, "StreetTrim", seg=8); a.tube([(12.94, -8, 3.05), (12.94, -13, 2.98), (12.93, -24.6, 3.02)], .013, "Rubber", seg=6)
    for y, z in ((-12.0, 2.5), (-23.4, 2.4)): a.box((.03, .5, .35), (12.99, y, z), "StreetFrame", bev=.004); [a.box((.03, .44, .012), (12.975, y, z - .13 + i * .052), "StreetRust", bev=.002, rot=(0, 30, 0)) for i in range(6)]
    a.finish("mesh", lambda P, N, m, R, G: np.where((P[:, 0] < 13.1)[None], np.array(h0.rain_paint(sill=-1)(P, N, m, R, G)), np.array(aged(P, N, m, R, G))), ao=.3)
def shop_ceiling():
    """A hung ceiling that has had three years of rain from above: a grid, half its panels, what lies over it."""
    a = Set("SM_Area1ShopCeiling"); a.ob(bisect(cube((SX0 - .1, -16.8, 3.50), (SX1 + .1, -7.7, 3.60), DARK), .5, "xy"), offset=False); q = random.Random(7); p = .6; nx, ny = 24, 14; x0, y0 = SX0 + (SX1 - SX0 - nx * p) / 2, -16.6 + (8.82 - ny * p) / 2
    lost = lambda x, y: float(noise([[x, y]], 2.4, 2, 5)[0]) * 1.4 + .5 * math.exp(-((x - 16.5) ** 2 + (y + 9.5) ** 2) / 5) + .5 * math.exp(-((x - 24.5) ** 2 + (y + 13) ** 2) / 4)
    for i in range(nx + 1): x = x0 + i * p; a.box((.024, SX1 * 0 + 8.82, .004), (x, -12.18, CEIL), "Area1MetalWhite", bev=.0008, seg=1); a.box((.003, 8.82, .035), (x, -12.18, CEIL + .018), "Area1MetalWhite", bev=0)
    for j in range(ny + 1): y = y0 + j * p; a.box((14.9, .024, .004), (20.65, y, CEIL - .0005), "Area1MetalWhite", bev=.0008, seg=1)
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + .5) * p, y0 + (j + .5) * p; l = lost(x, y) + q.gauss(0, .10)
            if l > .40: continue
            sag = max(0, l) * .11; o = cube((-.292, -.292, 0), (.292, .292, .014), "Area1PanelCeiling", .15); V = verts(o); V[:, 2] -= sag * (1 - (V[:, 0] / .3) ** 2) * (1 - (V[:, 1] / .3) ** 2); setverts(o, V)
            hang = .30 < l and q.random() < .55; a.ob(o, (xf((x, y + .29, CEIL + .01), (q.uniform(48, 82), 0, 0)) @ Matrix.Translation((0, -.292, 0))) if hang else xf((x, y, CEIL + .004), (0, 0, q.choice((0, 90)))))
    for x in (16.2, 21.2, 25.4): a.box((.5, 8.7, .26), (x, -12.2, 3.34), "Area1MetalGalvanised", bev=.006) if x == 21.2 else a.tube([(x, -7.9, 3.36), (x, -16.5, 3.36)], .045, "StreetRail", seg=10)
    for i in range(9): x, y = q.uniform(14, 27), q.uniform(-16, -8.5); n = q.uniform(.4, 1.0); a.tube([(x, y, 3.48), (x + .05, y + .08, 3.2), (x + q.uniform(-.1, .1), y + .1, 3.5 - n)], .006, "Rubber", seg=6, bend=.1)
    a.finish("none", lambda P, N, m, R, G: (np.clip(noise(P, .7, 3, 3) * 1.2, 0, .6), np.clip(.12 + np.clip(noise(P, 1.1, 4, 8) * 2.4, 0, 1) ** 1.3 + G * .4, 0, 1)), ao=.0)

# ---------------------------------------------------------------- the back rooms
def back_floor():
    a = Set("SM_Area1BackFloor"); o = cube((SX0 - .1, -25.2, -.1), (SX1 + .1, -16.6, F), "Area1ConcreteFloor"); bisect(o, .3, "xy"); slots(o, lambda c, n: "Area1ConcreteTile" if n.z > .5 and c.y < -19.1 and c.x < 18.6 else None); V = verts(o); V[:, 2] += (V[:, 2] > .1) * noise(V, 2.0, 3, 9) * .006; setverts(o, V); a.ob(o, offset=False)
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(noise(P, 1.0, 4, 13) * 1.6, 0, .9), np.clip(.2 + np.clip(noise(P, 1.5, 4, 16) * 1.9, 0, .8) + G * .4, 0, 1)), ao=.1)
def back_walls():
    a = Set("SM_Area1BackWalls"); z2 = F + 1.25; up = lambda lo: (lambda c, n: lo if c.z < z2 else BONE)
    sk = lambda c, n: GREEN if c.z < z2 else BONE
    a.ob(upright("x", -19.1, .2, SX0, 24.7, 0, 3.0, [gap("store"), gap("staff")], lambda c, n: TILE if n.y < -.5 and c.x < 18.6 and c.z < F + 1.9 else sk(c, n) if abs(n.y) > .5 or n.x > .5 else None, scars=((18.3, 2.0, .9, .5, 1, 21), (23.2, .9, .5, .45, 1, 22)), zs=(z2, F + 1.9)), offset=False)
    a.ob(upright("y", 18.6, .2, -25.12, -19.15, 0, 3.0, (), lambda c, n: TILE if n.x < -.5 and c.z < F + 1.9 else sk(c, n), scars=((-21.5, 1.3, .6, .7, 1, 23),), zs=(z2, F + 1.9)), offset=False)
    a.ob(upright("y", 24.6, .2, -25.12, -19.0, 0, 3.0, (), sk, scars=((-22.0, 1.6, .7, .9, 1, 24),), zs=(z2,)), offset=False)
    a.ob(upright("y", 28.2, .2, -25.12, -16.75, 0, 3.0, (), lambda c, n: sk(c, n) if n.x < -.5 else None, zs=(z2,)), offset=False)
    w = rr(1.5, .8, .1, 4, 15.9, 2.25); x, y, ww, h, _ = plan.OPEN["back"]
    a.ob(upright("x", -25.13, .06, SX0 - .02, SX1 + .02, 0, 3.0, [gap("back")], lambda c, n: (TILE if c.x < 18.6 and c.z < F + 1.9 else sk(c, n)) if n.y > .5 else None, zs=(z2, F + 1.9), scars=((21.6, 2.2, 1.0, .35, 1, 25),)), offset=False)
    for n in ("store", "staff"): frame(a, n)
    j = .08; a.sheet([(-ww / 2 - j, 0), (-ww / 2, 0), (-ww / 2, h), (ww / 2, h), (ww / 2, 0), (ww / 2 + j, 0), (ww / 2 + j, h + j), (-ww / 2 - j, h + j)], [], .03, "StreetFrame", at=(x, -25.07, F), rot=(90, 0, 0), bev=.004)
    for x0, x1, y, s in ((17.35, 28.0, -16.81, -1), (SX0 + .1, 14.5, -18.99, 1), (15.9, 20.9, -18.99, 1), (22.3, 24.6, -18.99, 1)): a.box((x1 - x0, .03, .17), ((x0 + x1) / 2, y + s * .02, F + .95), "StreetWood", bev=.006, grain="x"); a.box((x1 - x0, .016, .10), ((x0 + x1) / 2, y + s * .006, F + .05), "StreetTrim", bev=.003)          # the rail that beds and trolleys ran along
    for x, y, rz in ((17.65, -16.812, 0), (20.6, -18.988, 0), (14.1, -18.988, 0)): a.box((.085, .014, .085), (x, y, F + 1.25), "Area1MetalWhite", bev=.006)
    a.finish("mesh", aged, ao=.35)
def back_ceiling():
    a = Set("SM_Area1BackCeiling"); o = cube((SX0 - .1, -25.15, BACKC), (SX1 + .1, -16.75, BACKC + .14), BONE)
    boo(o, prism(blob_outline(27.0, -20.6, .75, 1.0, 60, .2, 2), BACKC - .1, BACKC + .06, "z", "StreetBreak", wob=.03, seed=3)); boo(o, prism(blob_outline(16.2, -22.6, .7, .5, 60, .2, 6), BACKC - .1, BACKC + .05, "z", "StreetBreak", wob=.03, seed=5)); bisect(o, .3, "xy"); a.ob(o, offset=False); q = random.Random(3)
    for i in range(7): a.tube([(26.2 + i * .25, -21.7, BACKC + .03), (26.22 + i * .25, -20.6 + q.uniform(-.2, .2), BACKC + .02 - (.10 if i == 3 else 0)), (26.2 + i * .25, -19.5, BACKC + .03)], .006, "StreetRust", seg=6)
    for x in (18.4, 23.4): a.ob(bisect(cube((x - .12, -19.0, BACKC - .16), (x + .12, -16.8, BACKC + .02), BONE), .3, "y"), offset=False)
    for y, r, s, z in ((-17.02, .055, "StreetRail", 2.70), (-17.17, .035, "HidePipePaint", 2.70), (-18.80, .045, "Area1MetalWhite", 2.68)):
        a.tube([(SX0, y, z), (SX1 - .1 if y > -18 else 24.9, y, z)], r, s, seg=14); [a.box((.03, r * 2 + .05, .02), (x, y, z - r - .006), "StreetRust", bev=.002) or a.tube([(x, y, z + r), (x, y, BACKC)], .005, "StreetRust", seg=6) for x in (14, 16.3, 19.5, 21.9, 24.4)]
        for x in (15.2, 20.4): a.lathe([(r * 1.35, -.03), (r * 1.45, -.02), (r * 1.45, .02), (r * 1.35, .03)], s, (x, y, z), (0, 90, 0), seg=16)
    a.box((10.8, .22, .012), (19.0, -18.35, 2.74), "Area1MetalGalvanised", bev=.002); [a.box((10.8, .012, .06), (19.0, -18.35 + s * .11, 2.77), "Area1MetalGalvanised", bev=.002) for s in (-1, 1)]; [a.tube([(13.7, -18.42 + i * .035, 2.757 + (i % 2) * .012), (19, -18.41 + i * .035, 2.757), (24.3, -18.42 + i * .035, 2.757 + (i % 2) * .01)] + ([(24.5, -18.40, 2.6), (24.55, -18.3 + i * .03, 2.15 - i * .07)] if i % 2 else []), .009, ("Rubber", "StreetTrim")[i % 2], seg=6, bend=.06) for i in range(5)]
    a.finish("mesh", lambda P, N, m, R, G: (np.clip(np.clip(noise(P, .8, 4, 3) * 2.2 - .2, 0, 1) + R, 0, 1), np.clip(G * .6 + np.clip(noise(P, 1.4, 4, 18) * 2.2, 0, 1) + np.clip(1 - np.hypot(P[:, 0] - 27, P[:, 1] + 20.6) / 1.9, 0, 1) * .8, 0, 1)), ao=.25)
def back_rubble():
    """Plaster that came down, swept against the walls by nobody."""
    a = Set("SM_Area1BackLitterRubble"); rubble(a, 27.3, -20.5, F - .01, .75, 1.0, 60, (.02, .16), 3, face=BONE); rubble(a, 16.2, -22.7, F - .01, .55, .45, 34, (.02, .12), 5, face=BONE); q = random.Random(2)
    for x, y, rx, ry, n in ((18.3, -18.85, .9, .10, 26), (23.2, -18.86, .5, .10, 16), (21.6, -24.95, 1.0, .12, 26), (22.4, -16.95, .8, .12, 22), (26.2, -16.42, .5, .1, 12)): rubble(a, x, y, F - .01, rx, ry, n, (.015, .09), n, face=BONE)
    a.finish("mesh", lambda P, N, m, R, G: (R, np.clip(G + .2, 0, 1)), ao=.1)

# ---------------------------------------------------------------- the alley's other side
def alley_west():
    a = Set("SM_Area1AlleyWest"); o = cube((10.18, -24.95, -.1), (10.4, -7.5, 6.4), "Area1ConcreteMossy")
    for y, z, w, h in ((-11.6, 1.9, 1.1, 1.3), (-16.9, 1.9, 1.1, 1.3), (-21.6, 1.9, 1.1, 1.3), (-11.6, 4.9, 1.1, 1.4), (-16.9, 4.9, 1.1, 1.4), (-21.6, 4.9, 1.1, 1.4)): boo(o, prism(rect(y - w / 2, z - h / 2, y + w / 2, z + h / 2), 10.30, 10.6, "x", BRICK if z < 3 else "StreetGlass"))
    cutz(o, 1.05); bisect(o, .24, "yz"); slots(o, lambda c, n: "Area1ConcreteBrickPaint" if n.x > .5 and c.z < 1.05 and c.x > 10.35 else None); a.ob(o, offset=False); a.ob(bisect(cube((10.3, -24.95, 3.5), (10.50, -7.5, 3.72), "StreetWall"), .3, "y"), offset=False)
    for y in (-11.6, -16.9, -21.6):
        for z in (1.9, 4.9): a.ob(bisect(cube((10.33, y - .65, z - .78 + .04), (10.52, y + .65, z - .66 + .0), "StreetKerb"), .2, "y"), offset=False)
        a.sheet(rr(1.1, 1.4, .02, 2), [rr(1.0, 1.3, .02, 2)], .05, "StreetFrame", at=(10.32, y, 4.9), rot=(90, 0, 90), bev=.004); a.box((.04, 1.0, .05), (10.34, y, 4.9), "StreetFrame", bev=.004)
    for i, y in enumerate((-9.6, -19.4)): a.tube([(10.48, y, 6.4), (10.48, y, .25), (10.62, y, .10)], .055, "StreetRail", seg=12, bend=.1); [a.box((.10, .17, .035), (10.43, y, z), "StreetRust", bev=.003) for z in (.9, 2.4, 4.1, 5.6)]
    a.tube([(10.43, -8, 3.1), (10.43, -14, 3.0), (10.43, -24.5, 3.12)], .016, "Rubber", seg=6); a.tube([(10.46, -13.2, 3.35), (10.46, -13.2, 1.4)], .018, "StreetTrim", seg=8); a.box((.16, .42, .55), (10.47, -13.2, 1.45), "StreetShutter", bev=.008)
    a.finish("mesh", h0.rain_paint(sill=-1), ao=.35)
def wires():
    a = Set("SM_Area1AlleyWires"); q = random.Random(4)
    def span(A, B, sag, r=.011): A, B = Vector(A), Vector(B); a.tube([A + (B - A) * t - Vector((0, 0, sag * 4 * t * (1 - t))) for t in [i / 16 for i in range(17)]], r, "Rubber", seg=5)
    for y in (-9.4, -9.9, -13.6, -18.2, -20.9): span((10.45, y, q.uniform(4.2, 6.0)), (12.98, y + q.uniform(-1, 1), q.uniform(4.0, 5.8)), q.uniform(.1, .45))
    for x, z in ((2, 8.6), (2.6, 8.4), (17.8, 9.6), (29.5, 7.6)): span((x, -7.4, z), (x + q.uniform(-3, 3), 7.4, z + q.uniform(-.8, .8)), q.uniform(.5, 1.1), .014)
    a.finish("none", ao=0)

def build(asset):
    for f, n in ((front, "ShopFront"), (door_fallen, "DoorFallen"), (shop_floor, "ShopFloor"), (shop_walls, "ShopWalls"), (west_wall, "WestWall"), (shop_ceiling, "ShopCeiling"), (back_floor, "BackFloor"), (back_walls, "BackWalls"), (back_ceiling, "BackCeiling"), (back_rubble, "BackLitterRubble"), (alley_west, "AlleyWest"), (wires, "AlleyWires")): asset(f, n)

# ---------------------------------------------------------------- what stands round the street
def house(corner, yaw, rows, gl="C", gr="C", z0=plan.KERB, shops=True, lift=0):
    """As in Art/Street/houses.py: corner = front corner at the left as you face the house; rows from the roof down. shops: the lowest row is shops."""
    M = Matrix.Translation((*corner, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); n = len(rows[-1]); rows = rows[::-1]
    for j, row in enumerate(rows):
        z = z0 + (0 if j == 0 else (h0.GH if shops else SH) + (j - 1) * SH)
        for i, c in enumerate(row):
            if c != " ": p = M @ Vector((-(i + .5) * BW, 0, 0)); put1("Street" + h0.KIND[c], (p.x, p.y, z), yaw, wet=True)
        if j == len(rows) - 1 or not row.strip(): continue
        L = [i for i, c in enumerate(row) if c != " "]
        for s, g, i in ((1, gl, L[0]), (-1, gr, L[-1])):
            if not g or row[i] in "RQXY": continue
            x = -(i if s > 0 else i + 1) * BW; p = M @ Vector((x, 0 if s > 0 else -h0.BACK, 0)); [put1("Street" + "Gable" + g, (p.x, p.y, zz), yaw + (0 if s > 0 else 180), wet=True) for zz in ([z, z + h0.GH - SH] if j == 0 and shops else [z])]
def place():
    put1("Area1ShopFront", (20.65, -7.5, 0), wet=True); put1("Area1DoorFallen", (21.3, -9.3, F + .02), rot=(1.5, -2, 152))
    for n in ("ShopFloor", "ShopWalls", "WestWall", "ShopCeiling", "BackFloor", "BackWalls", "BackCeiling", "BackLitterRubble"): put1("Area1" + n, (0, 0, 0))
    put1("Area1AlleyWest", (0, 0, 0), wet=True); put1("Area1AlleyWires", (0, 0, 0), collision=False)
    S, N = -7.5, 7.5
    house((10.4, S), 0, ["RQRR", "acdb", "bgoa", "cabd", "BKEL"], "", "B"); house((28.3, S), 0, ["RQR", "dac", "obg", "cad"], "A", "C", z0=3.60, shops=False); house((43.6, S), 0, ["YXR", "tsb", "cov", "dab", "EKM"], "B", "")
    house((-9.9, N), 180, ["RRXY", "cabs", "aoct", "bcga", "ELKE"], "A", "C"); house((10.5, N), 180, ["RQR", "pcq", "qpd", "pep", "KBE"], "C", "A"); house((25.8, N), 180, ["XRRY", "tabr", "dcos", "gabc", "EKLK"], "B", "C")
    house((-13.2, -12.7), -90, ["RRQRR", "agbca", "cadag", "aocab", "dgaub", "cagvc", "KEBLK"], "A", "A"); house((52.5, 12.7), 90, ["XRRYX", "tbdar", "soacb", "cabdg", "EKMBL"], "B", "B")
    # The ends of the street: what came down.
    for x, y, yaw, s in ((-7.6, -4.6, 80, .95), (-7.0, 2.0, 100, .9), (-7.8, 7.0, 75, .9), (38.0, 5.4, 82, .95), (41.6, -.6, 100, 1.0), (41.0, -6.6, 70, .95)): put1("StreetHeapC", (x, y, -.08), yaw, wet=True, scale=s)
    for n, x, y, z, r, p, yaw in (("StreetSlabC", -4.4, 3.4, .35, 8, 24, 20), ("StreetSlabA", -4.5, -2.2, .4, 6, -28, 75), ("StreetSlabC", -5.4, -5.4, 1.2, 0, 34, 60), ("StreetSlabA", 35.6, 2.6, .45, 10, 30, 120), ("StreetSlabB", 36.2, 6.4, .9, -12, 20, 30)): put1(n, (x, y, z), rot=(r, p, yaw), wet=True)
    put1("StreetHeapB", (35.4, 5.4, .05), 40, wet=True); put1("StreetHeapB", (11.0, 6.7, .1), 12, wet=True, scale=.7); put1("StreetHeapB", (30.6, -6.5, .1), 170, wet=True, scale=.75)
    for n, x, y, z, yaw, r, p in (("StreetCarB", 6.9, -3.0, -.02, 4, 0, 0), ("StreetCarC", 13.35, 2.4, -.02, 177, 0, 0), ("StreetTruck", 24.7, 5.45, .12, 1.5, 0, 0), ("StreetBus", 33.55, -1.65, .05, 91, .4, -.5), ("StreetCarE", -1.4, 4.9, .07, 24, 3, 0), ("StreetCarF", 36.9, -1.8, -.02, 70, 0, 0)): put1(n, (x, y, z), rot=(r, p, yaw), wet=True)
    put1("StreetLamp", (9.6, 4.95, .14), -90, wet=True); put1("StreetLampBent", (29.6, -4.95, .14), 100, wet=True); put1("StreetTraffic", (17.4, 4.95, .14), -90, wet=True)
    for n, x, y, yaw in (("StreetCaseA", 9.8, -5.6, 35), ("StreetCaseB", 25.0, -5.4, 150), ("StreetShoes", 16.4, -2.2, 20), ("StreetPapers", 22.4, -6.2, 30), ("StreetPapers", 4.2, .6, 160), ("StreetManhole", 10.4, .4, 20)): put1(n, (x, y, plan.KERB + .006 if abs(y) > 4.5 else .004), yaw, wet=True, **({"collision": False} if "Papers" in n else {}))
