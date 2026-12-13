"""What holds the trench up and what lies in it. Pieces for a wall: x along it, y into the earth (0 is their front), z up from the boards."""
from war_lib import *
import war_ground as G


# ---------------------------------------------------------------- walls

def posts():
    for n, L, r in (("A", 2.75, .066), ("B", 2.55, .058), ("C", 2.9, .074)):
        if W_(f"SM_WarPost{n}"):
            a = Asset(f"SM_WarPost{n}"); log(a, (0, 0, -.35), (rnd.uniform(-.03, .03), .04, L - .35), r, seg=26, step_=.05, rough=.13, broken=n == "B")
            for z in (.5, 1.3, 1.9): a.add(_staple(r), "WarWire", Matrix.Translation((.01, -r * .96, z + rnd.uniform(-.1, .1))))
            # A turn of wire that ties it back into the earth.
            for k, z in enumerate((1.62, 1.66, 1.70)): a.tube([(math.cos(t) * r * 1.06, math.sin(t) * r * 1.06, z + .010 * math.sin(t * 2 + k)) for t in np.linspace(0, 2 * PI, 17)[:-1]], .0017, "WarWire", seg=5, closed=True)
            a.tube([(r, 0, 1.66), (r * 1.2, .12, 1.69), (.05, .40, 1.78)], .0017, "WarWire", seg=5)
            a.done("hull", ao=.08)
def _staple(r): b = bmesh.new(); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((.032, .010, .004, 1))); return b


def planks():
    """Boards laid on edge behind the posts: none two alike, gaps where the earth shows."""
    for n, wide, missing in (("A", 2.1, ()), ("B", 2.1, (5,)), ("C", 2.1, (2, 8, 9))):
        if not W_(f"SM_WarPlanks{n}"): continue
        a = Asset(f"SM_WarPlanks{n}"); z, i = -.06, 0
        while z < 2.16:
            w = rnd.choice((.16, .18, .20, .22)) * rnd.uniform(.95, 1.04); t = rnd.uniform(.022, .032)
            if i not in missing:
                cut = rnd.choice((None, None, rnd.uniform(-.5, .5))); parts = [(-wide / 2 + rnd.uniform(-.10, .03), wide / 2 + rnd.uniform(-.03, .10))] if cut is None else [(-wide / 2 + rnd.uniform(-.1, .02), cut - .008), (cut + .008, wide / 2 + rnd.uniform(-.02, .1))]
                for x0, x1 in parts:
                    crack = n == "C" and i in (3, 7); bow = rnd.uniform(-.008, .012); plank(a, x1 - x0, w, t, ((x0 + x1) / 2, t / 2 + bow, z + w / 2), (90, rnd.uniform(-.8, .8) + (3.5 if crack else 0), 0), warp=.018, chip=.008, broken=(crack and rnd.random() < .7, crack), nails=[(sx * ((x1 - x0) / 2 - .05), sy * w * .28) for sx in (-1, 1) for sy in (-1, 1)])
            z += w + rnd.uniform(.004, .020); i += 1
        a.hull((wide, .08, 2.2), (0, .05, 1.08)); a.done("boxes", ao=.12)


def iron_sheet(g, w, h, M, seed, along="z", bulge=.04, torn=None, curl=None, holes=()):
    """A corrugated sheet: 76 mm waves, dents that flatten them, real thickness at the edges. M puts its middle foot (x 0, z 0) in place."""
    nx, nz = round(w / .0095), round(h / (.018 if torn else .055)); X, Z = np.meshgrid(np.linspace(-w / 2, w / 2, nx + 1), np.linspace(0, h, nz + 1)); Q = np.stack([X + seed * 3.3, Z], -1); dent = np.clip(fbm(Q, .42, 2, 3) * 1.4 - .35, 0, .85); amp = .0088 * (1 - dent * .75)
    Y = amp * np.sin(2 * PI * X / .076) + bulge * -fbm(Q, 1.1, 2, 5) + dent * .030 + .004 * noise(Q, .13, 6)
    Z = Z + .012 * noise(Q, .5, 7) * (np.abs(Z / h - .5) > .49); keep = np.ones((nz, nx), bool); Xc, Zc = X[:-1, :-1], Z[:-1, :-1]
    if torn:
        tx, tz, tr = torn; d = np.hypot(X - tx, (Z - tz) * 1.0) / tr * (1 + .42 * noise(Q, .13, 8) + .2 * noise(Q, .05, 9)); keep &= (d[:-1, :-1] > 1) & (d[1:, 1:] > 1); Y = Y - .16 * tr * np.exp(-np.maximum(d - 1, 0) * 3.2)
    if curl:
        cx, cz, cr = curl; s = np.clip(((X * cx) / (w / 2) + (Z * 2 / h - 1) * cz - 2 + cr) / cr, 0, 1); Y = Y - .42 * cr * s ** 2; Z = Z - cz * .16 * cr * s ** 2; X = X - cx * .10 * cr * s ** 2
    P = np.stack([X, Y, Z], -1); edge = np.maximum(step(.06, 0, w / 2 - np.abs(Q[..., 0] - seed * 3.3)), step(.08, 0, np.minimum(Q[..., 1], h - Q[..., 1]))); wear = np.clip(.40 + .75 * fbm(Q, .5, 3, 10) + .5 * edge + .6 * step(.5, 0, Q[..., 1]), 0, 1)
    C = np.stack([wear, np.clip(.35 * (1 - np.sin(2 * PI * X / .076)) * .6 + .5 * step(.8, 0, Q[..., 1]) + .3 * fbm(Q, .35, 2, 11), 0, 1), np.full_like(X, (seed * .377) % 1)], -1)
    R = np.array(M.to_3x3()); t = np.array(M.translation); UV = Q if along == "z" else Q[..., ::-1]
    for off, flip in ((0, False), (.0016, True)): g.grid((P + (0, off, 0)) @ R.T + t, "WarIron", UV, C, flip=flip, mask=keep)
    for sl in ((0, slice(None)), (-1, slice(None)), (slice(None), 0), (slice(None), -1)):
        if sl[1] == slice(None) and (torn or False) and not keep[sl[0] if sl[0] == 0 else -1].all(): continue
        if sl[0] == slice(None) and torn and not keep[:, 0 if sl[1] == 0 else -1].all(): continue
        e = P[sl]; u = UV[sl]; g.grid(np.stack([e, e + (0, .0016, 0)]) @ R.T + t, "WarIron", np.stack([u, u]), np.stack([C[sl], C[sl]]), flip=sl[0] == -1 or sl[1] == 0)
def bolts(g, places):
    for x, y, z in places:
        a = np.linspace(0, 2 * PI, 10, endpoint=False); R = [(.016, 0), (.015, -.003), (.0075, -.0035), (.0070, -.009), (.0001, -.010)]; g.grid([[(x + r * math.cos(t), y + d, z + r * math.sin(t)) for t in a] for r, d in R], "WarRust", None, (.5, .4, rnd.random()), wrap=True, flip=True)


def iron():
    if W_("SM_WarIronA"):
        g = Geo("SM_WarIronA")
        for i, (x, h, r) in enumerate(((-.70, 2.22, .7), (.02, 2.10, -1.2), (.72, 2.30, .5))): iron_sheet(g, .82, h, xf((x, .020 + (i % 2) * .016, -.08), (0, r, 0)), i + 1, bulge=.05)
        bolts(g, [(x, .008, z) for x in (-1.0, -.36, .36, 1.0) for z in (.35, 1.1, 1.85)]); g.hull((2.1, .08, 2.2), (0, .05, 1.05)); g.done("boxes")
    if W_("SM_WarIronB"):                                                                # laid on their side, the top one bent over
        g = Geo("SM_WarIronB")
        for i, (z, w) in enumerate(((.32, 2.16), (1.04, 2.30), (1.74, 2.10))): iron_sheet(g, .80, w, xf((w / 2 + (i - 1) * .03, .022 + (i % 2) * .016, z), (0, -90 + (.8, -1.1, 1.6)[i], 0)), i + 5, "x", bulge=.06, curl=(1, 1, .5) if i == 2 else None)
        bolts(g, [(x, .006, z) for x in (-.9, 0, .9) for z in (.30, .72, 1.40)]); g.hull((2.1, .08, 2.15), (0, .05, 1.05)); g.done("boxes")
    if W_("SM_WarIronC"):                                                                # a splinter went through it
        g = Geo("SM_WarIronC"); iron_sheet(g, .82, 2.25, xf((-.68, .020, -.08), (0, 1.5, 0)), 9, bulge=.05, curl=(-1, 1, .45)); iron_sheet(g, .82, 2.05, xf((.04, .038, -.08), (0, -.8, 0)), 10, torn=(.08, 1.28, .24), bulge=.06); iron_sheet(g, .82, 2.30, xf((.74, .018, -.10), (0, 2.4, 0)), 12, bulge=.06)
        bolts(g, [(x, .006, z) for x in (-.98, -.34, .40, 1.02) for z in (.35, 1.75)]); g.hull((2.1, .08, 2.2), (0, .05, 1.05)); g.done("boxes")


def netting():
    """Welded wire mesh that the earth pushes out between the posts."""
    for n, w, h, seed in (("A", 1.55, 2.15, 1), ("B", 1.55, 1.95, 2)):
        if not W_(f"SM_WarNet{n}"): continue
        g = Geo(f"SM_WarNet{n}"); s = .062; f = lambda X, Z: np.stack([X, .03 - .085 * np.cos(X / w * PI) * (.35 + .9 * np.exp(-((Z - .75) / .55) ** 2)) + .035 * fbm(np.stack([X + seed * 9, Z], -1), .5, 2, 3) + .004 * noise(np.stack([X, Z + seed], -1), .07, 4), Z], -1)
        xs, zs = np.arange(-w / 2, w / 2 + .001, s), np.arange(-.10, h, s); t = np.linspace(-.10, h, 48); a = f(np.repeat(xs[:, None], 48, 1) + .006 * noise(np.stack([np.repeat(xs[:, None], 48, 1) * 7, np.broadcast_to(t, (len(xs), 48))], -1), .3, 5), np.broadcast_to(t, (len(xs), 48)) + 0.0)
        u = np.linspace(-w / 2 - .03, w / 2 + .03, 36); b = f(np.broadcast_to(u, (len(zs), 36)) + 0.0, np.repeat(zs[:, None], 36, 1) + .006 * noise(np.stack([np.broadcast_to(u, (len(zs), 36)), np.repeat(zs[:, None], 36, 1) * 7], -1), .3, 6)); b[..., 1] -= .0022
        a[:, -5:, 1] += np.linspace(0, .12, 5) ** 1.5 * 3 * (np.abs(noise(np.c_[xs * 3, xs * 0], .3, 7))[:, None]); wires(g, a, .0013, "WarWire", 4); wires(g, b, .0013, "WarWire", 4); g.hull((w, .06, h), (0, .03, h / 2)); g.done("none")


def wattle():
    """Hurdle: branches woven round stakes."""
    if not W_("SM_WarWattle"): return
    g = Geo("SM_WarWattle"); w, h = 2.3, 1.78; stakes = np.linspace(-w / 2 + .10, w / 2 - .10, 9); pitch = stakes[1] - stakes[0]; L = []; R = []
    for i in range(int(h / .0235)):
        z = i * .0235; u = np.linspace(-w / 2 + rnd.uniform(-.1, .06), w / 2 + rnd.uniform(-.06, .1), 58); sg = -1 if i % 2 else 1; sd = rnd.random() * 99
        y = .030 + sg * .019 * np.cos((u - stakes[0]) / pitch * PI) + .004 * noise(np.c_[u, u * 0 + sd], .2, 1); L.append(np.stack([u, y, z + .010 * noise(np.c_[u, u * 0 + sd], .35, 2) + rnd.uniform(-.004, .004)], -1)); R.append(np.linspace(1.25, .65, 58)[::sg] * rnd.uniform(.0095, .0135) * (1 + .12 * noise(np.c_[u, u * 0 + sd], .06, 3)))
    wires(g, np.array(L), np.array(R), "WarLog", 6, (.35, .45, .5)); S = []
    for x in stakes: t = np.linspace(-.15, h + rnd.uniform(.02, .16), 22); S.append(np.stack([x + .01 * noise(np.c_[t, t * 0 + x * 9], .5, 4), .030 + 0 * t, t], -1))
    wires(g, np.array(S), .021, "WarLog", 8, (.7, .3, .5)); g.hull((w, .08, h), (0, .03, h / 2)); g.done("boxes")


def step_():
    if W_("SM_WarFireStep"):                                                              # x 0..2.3, its riser at y 0, its boards .46 up
        a = Asset("SM_WarFireStep")
        for z, w in ((.085, .19), (.285, .19)): plank(a, 2.34, w, .030, (1.15, .015, z), (90, rnd.uniform(-.5, .5), 0), nails=[(x, y) for x in (-1.0, 0, 1.0) for y in (-.05, .05)])
        for x in (.18, 1.15, 2.12): log(a, (x, -.035, -.30), (x + .01, -.030, .43), .038, seg=12, rough=.12)
        for i, (y, w) in enumerate(((.075, .20), (.285, .19), (.480, .18))): plank(a, 2.32 + rnd.uniform(-.06, .05), w, .032, (1.15 + rnd.uniform(-.02, .02), y - .02, .452), (rnd.uniform(-1, 1), 0, rnd.uniform(-.5, .5)), warp=.016, nails=[(x, yy) for x in (-1.05, 0, 1.05) for yy in (-.04, .04)], broken=(False, i == 1))
        a.hull((2.3, .58, .47), (1.15, .25, .235)); a.done("boxes", ao=.12)
    if W_("SM_WarNiche"):                                                                 # a shelf cut into the wall, lined with boards: 1.3 wide, .62 high, .44 deep; origin at its front sill
        a = Asset("SM_WarNiche"); w, h, d = 1.28, .62, .44
        for y in (.11, .33): plank(a, w, .21, .026, (0, y, .013)); plank(a, w + .1, .21, .026, (0, y, h))
        for s in (-1, 1): [plank(a, h, .21, .024, (s * w / 2, y, h / 2), (0, 90, 0)) for y in (.11, .33)]
        for z in (.12, .32, .52): plank(a, w, .19, .022, (0, d, z), (90, 0, 0))
        for s in (-1, 1): plank(a, h + .20, .09, .035, (s * (w / 2 + .02), -.02, h / 2), (90, 90, 0), nails=((-.3, 0), (.3, 0)))
        plank(a, w + .30, .10, .04, (0, -.022, h + .05), (90, 0, 0), nails=((-.6, 0), (.6, 0))); plank(a, w + .22, .08, .04, (0, -.022, -.03), (90, 0, 0)); a.done("mesh", ao=.2)


# ---------------------------------------------------------------- sandbags

def bags():
    if W_("SM_WarSandbag"):
        b, g = Bags(.030), Geo("SM_WarSandbag"); b.wall((4, 4, .2), (0, 0, -.1)); b.drop(0, 0, 0, z=0); b.into(g); g.done("hull")
    if W_("SM_WarSandbagB"):                                                              # half empty, split open
        b, g = Bags(.030), Geo("SM_WarSandbagB"); b.wall((4, 4, .2), (0, 0, -.1)); b.drop(0, 0, 8, z=0, fill=.72); b.into(g); g.done("hull")
    for n, seed in (("A", 0), ("B", 1), ("C", 2)):                                        # the parapet, 2.4 m of it: y 0 is its front, over the walkway
        if not W_(f"SM_WarBags{n}"): continue
        b, g = Bags(), Geo(f"SM_WarBags{n}"); b.wall((5, 3, .2), (0, 0, -.1)); q = rnd
        for i in range(4): b.drop(-.93 + i * .62, .21 + q.uniform(-.03, .03), q.uniform(-5, 5), z=0)
        for i in range(3 if n != "C" else 4): b.drop(-.80 + i * .58, .62 + q.uniform(-.04, .04), q.uniform(-14, 14), z=0)
        for i in range(6): (None if n == "B" and i == 3 else b.drop(-1.02 + i * .40, .30 + q.uniform(-.03, .03), 90 + q.uniform(-7, 7)))
        for i in range(3 if n != "C" else 2): b.drop(-.80 + i * .68 + q.uniform(-.05, .05), .24 + q.uniform(-.03, .04), q.uniform(-9, 9))
        if n == "A": b.drop(.5, .36, 22)
        b.into(g); g.hull((2.45, .80, .28), (0, .40, .14)); g.hull((2.2, .5, .14), (0, .30, .34)); g.done("boxes")
    for n in "AB":                                                                        # a wall of them, 1.25 wide and 2.2 high, leaning into the earth
        if not W_(f"SM_WarBagWall{n}"): continue
        b, g = Bags(.044), Geo(f"SM_WarBagWall{n}"); b.wall((5, 5, .2), (0, 0, -.1)); b.wall((3, .2, 5), (0, -.10, 2)); b.wall((3, .2, 5), (0, .56, 2)); b.wall((.2, 3, 5), (-.76, 0, 2)); b.wall((.2, 3, 5), (.76, 0, 2))
        for i in range(22):
            if i % 3 == 2: [b.drop(x, .23, 90 + rnd.uniform(-4, 4), size=(.44, .42), fill=.95, frames=34) for x in (-.43, 0, .43)]
            elif i % 3 == 1: [b.drop(x, .22 + rnd.uniform(-.01, .01), rnd.uniform(-3, 3), size=(L, .40), fill=1.05, frames=34) for x, L in ((-.46, .38), (.0, .62), (.46, .38))]
            else: [b.drop(x, .22 + rnd.uniform(-.01, .01), rnd.uniform(-3, 3), size=(.65, .40), fill=1.05, frames=34) for x in (-.32, .32)]
            if max(v[2] for v in b.drawn[-1].bound_box) > 2.12: break
        b.into(g); g.hull((1.3, .34, 2.2), (0, .22, 1.1)); g.done("boxes")
    if W_("SM_WarBagNest"):                                                               # a half ring, outside: somebody lay behind it
        b, g = Bags(.040), Geo("SM_WarBagNest"); b.wall((8, 8, .2), (0, 0, -.1))
        for lay in range(4):
            for k in range(9 - lay % 2):
                t = math.radians(-12 + (k + .5 * (lay % 2)) * 25.5); r = 1.45 + rnd.uniform(-.04, .04)
                if lay == 3 and k in (1, 2, 5): continue
                b.drop(math.cos(t) * r, math.sin(t) * r, math.degrees(t) + 90 + rnd.uniform(-8, 8), frames=34)
        b.drop(.5, -.3, 40); b.drop(1.9, -.55, 110); b.into(g)
        for k in range(6): t = math.radians(k * 36); g.hull((.9, .40, .55), (math.cos(t) * 1.45, math.sin(t) * 1.45, .27), (0, 0, math.degrees(t) + 90))
        g.done("boxes")


# ---------------------------------------------------------------- underfoot and overhead

def boards():
    for n, gone, snapped in (("A", (), ()), ("B", (6,), (10,)), ("C", (3, 4, 11), (8,))):
        if not W_(f"SM_WarDuckboard{n}"): continue
        a = Asset(f"SM_WarDuckboard{n}")                                                   # 1.9 long, .74 wide, its top at z 0
        for y in (-.24, .24): plank(a, 1.94, .075, .050, (0, y, -.048), (0, 0, rnd.uniform(-.4, .4)), chip=.004)
        for i in range(15):
            if i in gone: continue
            x = -.89 + i * .127; w = rnd.uniform(.085, .100)
            if i in snapped: plank(a, .40, w, .022, (x, -.18, -.014), (0, 2, 90 + rnd.uniform(-4, 4)), broken=(False, True)); plank(a, .24, w, .022, (x + .02, .27, -.034), (0, -13, 90 + rnd.uniform(-14, 4)), broken=(True, False)); continue
            plank(a, .74 + rnd.uniform(-.03, .03), w, .022, (x + rnd.uniform(-.006, .006), rnd.uniform(-.012, .012), -.013 + rnd.uniform(-.002, .002)), (rnd.uniform(-1.4, 1.4), 0, 90 + rnd.uniform(-2, 2)), warp=.006, chip=.006, step_=.085, nails=((-.24, -.018), (-.24, .020), (.24, -.018), (.24, .020)))
        a.hull((1.9, .74, .08), (0, 0, -.041)); a.done("boxes", ao=.08)
    if W_("SM_WarStrut"):                                                                  # between the walls, over the heads: 2.3 m along y
        a = Asset("SM_WarStrut"); log(a, (0, -1.15, 0), (.02, 1.15, .02), .062, taper=.94, seg=16)
        for s in (-1, 1): plank(a, .46, .17, .045, (0, s * 1.02, -.03), (90, 90, 0)); a.box((.05, .09, .030), (.02, s * .965, .045), "WarPlank", rot=(0, 0, 12), bev=.004)
        a.done("hull", ao=.08)
    if W_("SM_WarLadder"):                                                                 # stands at y 0 and leans to y .55 at its top, 2.85 up
        a = Asset("SM_WarLadder"); t = math.atan2(.55, 2.85); M = Matrix.Rotation(-t, 4, "X")
        for s in (-1, 1): log(a, M @ Vector((s * .21, 0, -.12)), M @ Vector((s * .185, 0, 2.9)), .031, seg=12, rough=.10, taper=.82)
        for i in range(9):
            z = .22 + i * .30; e = .235 - i * .002; p = M @ Vector((0, -.030, z)); roll = rnd.uniform(-1.5, 1.5)
            if i == 6: plank(a, .28, .055, .030, M @ Vector((-.12, -.030, z - .01)), (72, 5, 0), broken=(False, True), chip=.004); continue
            plank(a, e * 2, .058, .030, p, (90 - math.degrees(t), roll, 0), chip=.005, nails=((-.2, .01), (-.19, -.012), (.2, .01), (.19, -.012)))
        a.hull((.46, .10, 2.95), (0, .27, 1.42), (-math.degrees(t), 0, 0)); a.done("boxes", ao=.08)
    if W_("SM_WarBridge"):                                                                 # boards and bags across the trench: x -1..1, rests on both edges at z 0
        a = Asset("SM_WarBridge")
        for x in (-.78, .02, .80): log(a, (x, -1.75, -.02), (x + .03, 1.75, .0), .085, taper=.93, seg=16, rough=.12)
        x = -1.02
        while x < 1.0: w = rnd.uniform(.17, .23); plank(a, 2.1 + rnd.uniform(-.2, .15), w, .034, (rnd.uniform(-.05, .05), x * 1.45 + w / 2, .100 + rnd.uniform(0, .008)), (0, 0, rnd.uniform(-1.4, 1.4)), step_=.10, warp=.02, broken=(rnd.random() < .25, rnd.random() < .25)); x += w / 1.45 + .006
        a.hull((2.1, 3.4, .22), (0, 0, .02)); a.done("boxes", ao=.15)


def lines():
    """Field telephone wires along the north wall, hung from post to post, and a thicker one along the south. Where they are in the world."""
    if not W_("SM_WarCables"): return
    g = Geo("SM_WarCables"); r = random.Random(4)
    for s, zz, rad, n in ((1, 1.78, .0040, 0), (1, 1.72, .0030, 1), (1, 1.83, .0030, 2), (-1, 1.90, .0085, 3)):
        knots = [-.6]
        while knots[-1] < 33.6: knots.append(knots[-1] + r.uniform(1.1, 1.9))
        P = []
        for a, b in zip(knots, knots[1:]):
            sag = r.uniform(.04, .16) * (1.6 if r.random() < .15 else 1)
            for t in np.linspace(0, 1, 13)[:-1]:
                x = a + (b - a) * t; o = float(lerp(.865, 1.42, G.zone(np.array([x]), s, "step")[0])); z = zz - sag * 4 * t * (1 - t) + .012 * math.sin(a * 9) + (.16 if o > 1 else 0); p, _ = G.side(x, s, o + .02 * math.sin(x * 3 + n), z); P.append(p)
        wires(g, [P], rad, "Rubber", 6, (.2, .5, .5))
    g.done("none")


def fallen():
    """The blocked end behind the first yards: beams and boards sticking out of the slide. World space."""
    if not W_("SM_WarFallen"): return
    a = Asset("SM_WarFallen"); log(a, (-2.6, -.9, .55), (-.35, .55, 1.25), .085, broken=True); log(a, (-2.2, 1.0, 1.5), (-.7, -.35, .25), .07, broken=True); log(a, (-1.7, .7, -.2), (-1.25, .62, 1.9), .07, broken=True); log(a, (-2.9, .2, 1.4), (-1.5, -.95, 2.35), .06, broken=True)
    for at, rot, L in (((-1.1, .35, .42), (12, -28, 24), 1.6), ((-1.35, -.45, .70), (-20, -22, -38), 1.5), ((-1.8, .1, 1.15), (38, -30, 8), 1.7), ((-.75, -.5, .18), (6, -12, 70), 1.1), ((-2.1, .6, 1.62), (70, -14, -12), 1.4)): plank(a, L, rnd.uniform(.16, .21), .028, at, rot, broken=(False, True), warp=.03)
    a.done("mesh", ao=.15)


def litter():
    if W_("SM_WarCasings"):                                                               # spent brass, some of it trodden in
        g = Geo("SM_WarCasings"); t = np.linspace(0, 2 * PI, 9)[:-1]; prof = [(.0001, 0), (.0056, 0), (.0058, .001), (.0048, .002), (.0056, .0034), (.0054, .038), (.0036, .043), (.0036, .051), (.0030, .0512), (.0030, .040)]
        for i in range(70):
            d = abs(rnd.gauss(0, .17)); a = rnd.uniform(0, 2 * PI); M = Matrix.Translation((d * math.cos(a) * 1.7, d * math.sin(a), .0055 + (.010 if rnd.random() < .25 else 0))) @ Matrix.Rotation(rnd.uniform(0, 2 * PI), 4, "Z") @ Matrix.Rotation(math.radians(90 + rnd.uniform(-9, 9)), 4, "Y"); P = np.array([[(r * math.cos(k), r * math.sin(k), z - .025) for k in t] for r, z in prof]); g.grid(P @ np.array(M.to_3x3()).T + np.array(M.translation), "Copper", None, (.4, .6, rnd.random()), wrap=True, flip=True)
        g.done("none")
    if W_("SM_WarTin"):                                                                   # an opened ration tin
        a = Asset("SM_WarTin"); r, h = .042, .058; ribs = [(r + (.0008 if k % 2 else 0), .014 + k * .004) for k in range(8)]; a.lathe([(0, .002), (r - .002, .002), (r, .0), (r + .0015, .002), (r, .004)] + ribs + [(r, h - .004), (r + .0015, h - .002), (r, h), (r - .0012, h - .001), (r - .0012, .004), (0, .004)], "Steel", seg=28, rim=(2, 3, 13, 14))
        a.sheet([(math.cos(t) * r * .95, math.sin(t) * r * .95) for t in np.linspace(0, 2 * PI, 24)[:-1]], [], .0004, "Steel", at=(-r * .45, 0, h + r * .78), rot=(0, 62, 0), bev=0); a.done("hull", ao=.03)
    if W_("SM_WarBucket"):
        a = Asset("SM_WarBucket"); a.lathe([(0, .012), (.095, .012), (.098, 0), (.102, .012), (.128, .24), (.134, .246), (.138, .252), (.134, .257), (.129, .252), (.0995, .016), (0, .016)], "WarIron", seg=40, rim=(5, 6, 7)); a.tube([(.14 * math.cos(t), .06 * math.sin(t) + .02, .245 - .13 * math.sin(t) * .2) for t in np.linspace(0, PI, 15)], .0032, "WarWire", seg=8)
        for s in (-1, 1): a.box((.006, .035, .04), (s * .134, .01, .235), "WarIron", bev=.001)
        a.done("hull", ao=.08)


# ---------------------------------------------------------------- outside

def wire():
    def strand(P, every, g, r=.0016):
        """Barbs: two short crossed pieces tied round the strand."""
        P = np.asarray(P); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; B = []
        for d in np.arange(every * .5, cum[-1], every):
            p = np.array([np.interp(d, cum, P[:, k]) for k in range(3)]); q = np.array([np.interp(d + .01, cum, P[:, k]) for k in range(3)]); t = (q - p) / max(np.linalg.norm(q - p), 1e-9)
            for sg in (-1, 1): v = np.array([rnd.gauss(0, 1) for _ in range(3)]); v -= t * v.dot(t); v /= np.linalg.norm(v); B.append([p - v * .017 + t * sg * .004, p + v * .017 + t * sg * .004])
        wires(g, B, .0012, "WarWire", 3, (.8, .1, .5))
    if W_("SM_WarCoil"):                                                                  # concertina wire, 3 m, lying on the ground
        g = Geo("SM_WarCoil")
        for k, (R, turns) in enumerate(((.44, 13), (.40, 11))):
            t = np.linspace(0, turns * 2 * PI, turns * 26); n = noise(np.c_[t * .14, t * 0 + k], 1, 3); x = -1.5 + t / t[-1] * 3.0 + .10 * n + .05 * np.sin(t * 2); rr = R * (1 + .16 * n); P = np.stack([x, rr * np.cos(t + k) * 1.12, np.maximum(R * .90 + rr * np.sin(t + k) * .9, .004 + .02 * np.abs(n))], -1); wires(g, [P], .0019, "WarWire", 5, (.6, .3, .5)); strand(P, .14, g)
        g.done("none")
    for n, seed in (("A", 1), ("B", 2)):                                                  # stakes with strands between them, 4 m, some of them down
        if not W_(f"SM_WarFence{n}"): continue
        a = Asset(f"SM_WarFence{n}"); tops = []
        for i, x in enumerate((-2, -.6, .75, 2)): lean = Vector((rnd.uniform(-.12, .12), rnd.uniform(-.22, .22), 0)) * (3 if n == "B" and i == 2 else 1); foot = Vector((x, rnd.uniform(-.12, .12), -.35)); tops.append((foot, foot + lean + Vector((0, 0, 1.45 + rnd.uniform(-.1, .12))))); log(a, *tops[-1], .036, seg=10, rough=.14, broken=i % 2 == 0)
        g = fold(Geo(f"SM_WarFence{n}"), a, 0)
        for h in (.42, .62, .80, .95):
            for (f0, t0), (f1, t1) in zip(tops, tops[1:]):
                if n == "B" and rnd.random() < .3: continue
                p, q = np.array(f0.lerp(t0, h)), np.array(f1.lerp(t1, h + rnd.uniform(-.05, .05))); s = np.linspace(0, 1, 22)[:, None]; P = p + (q - p) * s; P[:, 2] -= 4 * s[:, 0] * (1 - s[:, 0]) * rnd.uniform(.02, .14); P += .012 * np.stack([noise(np.c_[s[:, 0] * 6 + h * 9, s[:, 0] * 0 + k], 1, 2) for k in range(3)], -1); wires(g, [P], .0016, "WarWire", 4, (.6, .3, .5)); strand(P, .12, g)
        for x, z in ((-1.4, .25), (.2, .1)): t = np.linspace(0, 5 * PI, 60); P = np.stack([x + t * .05, .22 * np.cos(t) + .1, np.maximum(z + .2 * np.sin(t), .0)], -1); wires(g, [P], .0016, "WarWire", 4); strand(P, .13, g)
        g.done("none")


def trees():
    """What shelling leaves of a wood: trunks snapped off in long splinters, charred."""
    for n, h, r, limbs in (("A", 5.4, .23, 5), ("B", 3.1, .28, 2), ("C", 7.2, .19, 7)):
        if not W_(f"SM_WarTree{n}"): continue
        g = Geo(f"SM_WarTree{n}"); rr = random.Random(n)
        def limb(P, R, seg, ragged, rows=.10):
            P = np.array(P, float); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m = max(6, int(cum[-1] / rows)); T = np.linspace(0, cum[-1], m + 1); C = np.stack([np.interp(T, cum, P[:, k]) for k in range(3)], -1); C[:, :2] += np.stack([noise(np.c_[T + k * 7, T * 0], .9, 2) for k in (1, 2)], -1) * R[0] * .30 * (T / cum[-1])[:, None]
            t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); ref = np.array((1.0, 0, 0)) if abs(t[0][0]) < .8 else np.array((0, 1.0, 0)); A = np.cross(t, ref); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(t, A); th = np.linspace(0, 2 * PI, seg, endpoint=False)
            rad = np.interp(T, [0, cum[-1]], R)[:, None] * np.ones((1, seg)); Q = np.stack([np.cos(th)[None] * rad, np.sin(th)[None] * rad, np.repeat(T[:, None], seg, 1)], -1) + C[:1, None] * 1.3; wound = step(.22, .42, noise(Q, (.30, .30, .85), 8)) * (R[0] > .12); rad = rad * (1 + .17 * ridged(Q, (.09, .09, .9), 3, 3) * (1 - wound) + .15 * fbm(Q, .5, 3, 4) - .20 * wound + .05 * wound * ridged(Q, (.03, .03, .8), 2, 9))
            if ragged[0]: rad *= 1 + .9 * np.exp(-T / .28)[:, None] * (1 + .55 * np.sin(th * 5 + 1)[None]) * .7           # roots
            V = C[:, None] + (A[:, None] * np.cos(th)[None, :, None] + B[:, None] * np.sin(th)[None, :, None]) * rad[..., None]
            if ragged[1]:
                sp = (np.maximum(0, noise(np.stack([np.cos(th) * 1.3, np.sin(th) * 1.3], -1), .55, rr.randrange(99)) + .25) ** 1.2 * 2.4 + .5 * np.abs(noise(np.stack([np.cos(th) * 4, np.sin(th) * 4], -1), .6, 7))) * R[1] * 2.3
                for k, f in ((1, 1), (2, .62), (3, .33), (4, .14)): V[-k] += t[-1][None] * (sp * f)[:, None]; V[-k] = C[-1] + (V[-k] - C[-1]) * (1 - .10 * (4 - k))
            UV = np.stack([np.broadcast_to(th[None] * R[0] * .9, rad.shape), np.repeat(T[:, None], seg, 1)], -1)[..., :]; col = np.stack([np.clip(.35 + noise(Q, .6, 5) * .6, 0, 1) + .0 * rad, np.clip(.5 - .5 * noise(Q, .25, 6), 0, 1), np.full_like(rad, rr.random())], -1); UV = np.concatenate([UV, UV[:, :1] + (2 * PI * R[0] * .9, 0)], 1)
            V2 = np.concatenate([V, V[:, :1]], 1); c2 = np.concatenate([col, col[:, :1]], 1); g.split(V2, "WarBurnt", "WarPlank", UV, c2, np.concatenate([wound, wound[:, :1]], 1), .5)
            if ragged[1]:                                                                # torn wood inside: pale, steep, uneven
                ins = [V[-1]] + [C[-1] + (V[-1 - k] - C[-1]) * s + t[-1] * dz for k, s, dz in ((1, .70, -.02), (2, .42, .0), (3, .15, -.05))]; ins = np.array([np.concatenate([x, x[:1]]) for x in ins]); g.grid(ins, "WarPlank", np.stack([UV[:4, :, 0] * .9, np.repeat(np.arange(4)[:, None] * .12, seg + 1, 1)], -1), (.75, .25, .6))
            return C, t
        C, t = limb([(0, 0, -.45), (.03, 0, h * .5), (rr.uniform(-.25, .25), rr.uniform(-.25, .25), h)], (r, r * .62), 56, (1, 1), .055)
        for i in range(limbs):
            k = int(len(C) * rr.uniform(.38, .93)); a = i * 2.4 + rr.uniform(-.5, .5); L = rr.uniform(.35, 1.5) * h / 5; rad = r * rr.uniform(.18, .34); d = np.array([math.cos(a), math.sin(a), rr.uniform(.25, .95)]); P0 = C[k] - d * r * .1; kk = np.array([rr.uniform(-.2, .2), rr.uniform(-.2, .2), rr.uniform(-.05, .30)]); pts = [P0, P0 + d * L * .5, P0 + d * L + kk * L]; limb(pts, (rad, rad * .55), 12, (0, 1), .08)
            if L > .9: limb([pts[1], pts[1] + np.array([d[1], -d[0], .7]) * L * .5], (rad * .5, rad * .28), 8, (0, 1), .08)
        g.hull((r * 2, r * 2, h), (0, 0, h / 2)); g.done("boxes")


def rubble():
    for n, size, seed, cuts, bars in (("A", (1.5, 1.1, .50), 3, 9, 4), ("B", (.95, .75, .45), 8, 8, 3), ("C", (.55, .42, .34), 14, 8, 0), ("D", (2.3, 1.3, .42), 21, 8, 6)):
        if not W_(f"SM_WarChunk{n}"): continue
        a = Asset(f"SM_WarChunk{n}"); add_chunk(a, chunk(size, seed, cuts, .022, max(size) * .030)); q = random.Random(seed)
        for k in range(bars):
            y = (k - bars / 2 + .5) * size[1] * .72 / max(1, bars); s = 1 if k % 3 else -1; x = s * size[0] * .30; L = q.uniform(.18, .55) * max(1, size[0] * .7); z = q.uniform(-.1, .12)
            rebar(a, [(x * .4, y, z), (x * 1.05, y, z), (x + s * (size[0] * .12 + L * .5), y + q.uniform(-.06, .06), z + q.uniform(-.05, .12)), (x + s * (size[0] * .12 + L), y + q.uniform(-.2, .2), z + q.uniform(-.28, .30))])
        a.done("hull", ao=.10)
    if W_("SM_WarScree"):                                                                 # a spill of smaller pieces, 2 m across
        a = Asset("SM_WarScree"); stock = [chunk((.30, .24, .17), 40 + k, 8, .012, .034) for k in range(6)]
        for i in range(78):
            d = abs(rnd.gauss(0, .45)); t = rnd.uniform(0, 2 * PI); s = rnd.choice((.16, .22, .3, .45, .62, .9)) * rnd.uniform(.8, 1.2); h = max(0, .22 - d * .28) * rnd.random(); c = stock[i % 6].copy(); add_chunk(a, c, Matrix.Translation((d * math.cos(t) * 1.4, d * math.sin(t), h + .05 * s)) @ Matrix.Rotation(rnd.uniform(0, 6.3), 4, "Z") @ Matrix.Rotation(rnd.uniform(-.5, .5), 4, "X") @ Matrix.Scale(s, 4))
        for c in stock: c.free()
        a.done("none", ao=0)


W_ = None
def build(want):
    global W_; W_ = want
    for f in (posts, planks, iron, netting, wattle, step_, bags, boards, lines, fallen, litter, wire, trees, rubble): f()
