"""Builds the Home kit and says where everything goes.

  blender -b --factory-startup -P Art/Home/build_home.py -- <output folder> [asset names to rebuild]

Room: x runs from the front door (0) to the window (7.0), y from the kitchen wall (0) to the sofa wall (5.3), z up.
Every asset is modelled at real size. `put` lines at the end are the room.
"""
import bpy, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Asset, rr, rect, put, flat, grid, cushion, pillow, block, simulate, smooth, thicken, seam_loops, shatter, solid
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:]
kit.OUT = OUT = args[0]; ONLY = set(args[1:]); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
SHARDS_FILE = os.path.join(OUT, "shards.json"); SHARDS = json.load(open(SHARDS_FILE)) if os.path.exists(SHARDS_FILE) else {}
rnd = random.Random(5)
L, W, H = 7.0, 5.3, 2.70
WY = W / 2                                                     # the window is in the middle of its wall, and the tower outside is built round it
PI = math.pi


def asset(fn):
    """Builds it now, unless only other assets were asked for."""
    if ONLY and fn.__name__ not in ONLY: return fn
    print(fn.__name__); kit.rnd.seed(fn.__name__); rnd.seed(fn.__name__); fn(); return fn


def arc(cx, cy, r, a0, a1, n=8): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def notched(w, h, x1, x2, top, r, pad=0):
    """A wall outline with a doorway cut up from the floor."""
    return [(-pad, 0), (x1, 0)] + arc(x1 + r, top - r, r, 180, 90) + arc(x2 - r, top - r, r, 90, 0) + [(x2, 0), (w + pad, 0), (w + pad, h), (-pad, h)]


# ================================================================ the shell

@asset
def Shell():
    a = Asset("SM_Shell")
    a.sheet(rect(-.25, 0, W + .25, H), [rr(3.2, 1.45, .28, 12, WY, 1.475)], .35, "Concrete", at=(L, 0, 0), rot=(90, 0, 90), bev=.006, offset=False)
    a.span((-.25, -.25, H), (L + .35, W + .25, H + .25), "Concrete", bev=0, offset=False, grain="y")
    for x in (1.0, 2.6, 4.2, 5.8): a.box((.16, W + .02, .15), (x, W / 2, H - .07), "Concrete", bev=.007, grain="y")
    a.sheet(rect(-.2, 0, L, H), [], .2, "Plaster", at=(0, 0, 0), rot=(90, 0, 0), bev=0, offset=False)
    # Opposite wall, with the bedroom door.
    a.sheet(notched(L, H, 1.05, 1.95, 2.1, .09, .0), [], .2, "Plaster", at=(0, W + .2, 0), rot=(90, 0, 0), bev=.004, offset=False)
    a.sheet(notched(W, H, 3.25, 4.15, 2.1, .09, .2), [], .2, "Plaster", at=(-.2, 0, 0), rot=(90, 0, 90), bev=.004, offset=False)
    a.span((1.0, W + .2, 0), (2.0, W + .25, 2.2), "Dark", bev=0)
    a.done("mesh", ao=0)


@asset
def FloorMain():
    a = Asset("SM_Floor"); a.span((0, 0, -.2), (L, W, 0), "Floor", bev=0, offset=False); a.done("mesh", ao=0)


@asset
def Skirting():
    a = Asset("SM_Skirting"); p = [(0, 0), (.013, 0), (.013, .062), (.010, .070), (.004, .074), (0, .075)]
    def run(x1, y1, x2, y2):
        d = Vector((x2 - x1, y2 - y1, 0)); n = Vector((-d.y, d.x, 0)).normalized()
        a.loft([[tuple(Vector((x, y, 0)) + n * u + Vector((0, 0, v))) for u, v in p] for x, y in ((x1, y1), (x2, y2))], "SkirtPaint", wear=(0,) if False else ())
    run(3.56, 0, L, 0); run(L, 0, L, W); run(L, W, 2.02, W); run(.98, W, 0, W); run(0, W, 0, 4.22); run(0, 3.18, 0, 0); run(0, 0, .42, 0)
    a.done("mesh", ao=0)


def ring(x, top, r, foot=0.0, n=8):
    """The path of a door opening from one foot to the other: half-width x, height top, corner radius r."""
    return [(-x, foot)] + arc(-x + r, top - r, r, 180, 90, n) + arc(x - r, top - r, r, 90, 0, n) + [(x, foot)]
def band(inner, outer): return inner + outer[::-1]


# Door geometry, in the frame's own space: x across the opening, y into the wall (0 is the room face, .20 the landing face).
# The leaf closes into a rebate: its back meets a 25 mm deep stop all the way round, with a rubber seal squeezed between them.
JAMB, JTOP, STOP = .437, 2.087, .025
LEAF_Y0, LEAF_Y1, STOP_Y = -.004, .040, .0435                # leaf faces and where the stop begins
HINGE = (-.439, -.012)                                       # the pin, proud of the wall so that the leaf clears the frame


@asset
def DoorFrame():
    a = Asset("SM_DoorFrame")                      # sits in a .90 x 2.10 opening, centred, thickness along y
    R = (90, 0, 0)                                 # a sheet laid with R at y grows toward the room
    jamb, stop = ring(JAMB, JTOP, .08), ring(JAMB - STOP, JTOP - STOP, .055)
    # Cover plates on both faces run from the clear opening to well past the edge of the wall, so the joint is never in sight.
    for y in (.0, .214): a.sheet(band(jamb, ring(.505, 2.155, .13)), [], .014, "SteelPaint", at=(0, y, 0), rot=R, bev=.002)
    # The box of the frame is let 14 mm into the concrete: no seam for light to follow.
    a.sheet(band(jamb, ring(.464, 2.114, .10, -.01)), [], .204, "SteelPaint", at=(0, .202, 0), rot=R, bev=0)
    a.sheet(band(stop, ring(JAMB + .006, JTOP + .006, .084)), [], .20 - STOP_Y, "SteelPaint", at=(0, .20, 0), rot=R, bev=.003)
    # The seal: a hollow bead standing on the stop, a little squashed by the leaf.
    q = ring(JAMB - STOP + .011, JTOP - STOP + .011, .064, .016)
    a.tube([(x, STOP_Y + .0005, z) for x, z in q], .0046, "Rubber", seg=8)
    a.span((-.455, -.012, -.01), (.455, .214, .012), "Steel", bev=.004)
    # Threshold: a raised bar behind the foot of the leaf, with its own seal.
    a.sheet([(STOP_Y, .008), (.074, .008), (.074, .026), (.064, .034), (STOP_Y + .004, .034), (STOP_Y, .030)], [], 2 * JAMB, "Steel", at=(-JAMB, 0, 0), rot=(90, 0, 90), bev=.0015)
    a.tube([(-JAMB + .01, STOP_Y + .0005, .0245), (JAMB - .01, STOP_Y + .0005, .0245)], .0042, "Rubber", seg=8)
    # Keep plate for the latch, and the screws that hold the frame.
    a.box((.0025, .030, .16), (JAMB, .019, 1.05), "Steel", bev=.0008); a.box((.003, .014, .030), (JAMB - .0002, .019, 1.05), "Dark", bev=.0005); a.box((.003, .014, .034), (JAMB - .0002, .019, 1.20), "Dark", bev=.0005)
    for s in (-1, 1):
        for z in (.18, .78, 1.42, 1.96): a.bolt((s * (JAMB - STOP), .12, z), (0, -90 * s, 0), .0052)
    for z in (.25, 1.05, 1.85): a.box((.030, .004, .090), (-.452, -.0150, z), "Steel", bev=.001)
    a.done("mesh")


@asset
def DoorLeaf():
    """The pin of the hinge at the origin, leaf along +x, the inside face at -y."""
    a = Asset("SM_DoorLeaf"); ox, oy = HINGE; x0 = -JAMB + .004 - ox; w, h, z0 = 2 * (JAMB - .004), JTOP - .004 - .0165, .0165
    cx, cy = x0 + w / 2, (LEAF_Y0 + LEAF_Y1) / 2 - oy; lock = x0 + w - .066
    o = [(0, 0), (w, 0)] + arc(w - .076, h - .076, .076, 0, 90) + arc(.076, h - .076, .076, 90, 180)
    a.sheet(o, [], LEAF_Y1 - LEAF_Y0, "DoorPaint", at=(x0, LEAF_Y1 - oy, z0), rot=(90, 0, 0), bev=.0025, grain="y")
    a.box((w - .03, .020, .010), (cx, cy + .006, z0 - .0005), "Rubber", bev=.002)              # sweep
    for s in (-1, 1):
        f = cy + s * .022                                                                       # this face of the leaf
        for cz, hh in ((1.42, 1.02), (.46, .62)):   # pressed panels: a raised bead, as on ship and train doors
            a.tube([(x, f - s * .0005, z) for x, z in rr(.62, hh, .10, 10, cx, cz)], .0062, "DoorPaint", seg=10, closed=True)
        a.sheet(rr(.052, .20, .026, 8), [], .006, "Steel", at=(lock, f + (.006 if s > 0 else 0), 1.02), rot=(90, 0, 0), bev=.0015)
        a.lathe([(0, 0), (.013, 0), (.013, .030), (.010, .034), (0, .034)], "Steel", at=(lock, f + s * .005, 1.05), rot=(-90 * s, 0, 0), seg=20)
        a.tube([(lock, f + s * .005, 1.05), (lock, f + s * .044, 1.05), (lock - .11, f + s * .048, 1.048)], .0085, "Steel", seg=14, bend=.022)
        a.lathe([(0, 0), (.016, 0), (.016, .010), (.013, .013), (0, .013)], "Steel", at=(lock, f, 1.20), rot=(-90 * s, 0, 0), seg=24)
        a.lathe([(0, 0), (.013, 0), (.013, .004), (.008, .006), (.0065, .003), (0, .003)], "Steel", at=(cx, f, 1.56), rot=(-90 * s, 0, 0), seg=24)
    a.sheet(rr(.10, .10, .02), [], .003, "Print31", at=(cx, cy + .025, 1.72), rot=(90, 0, 180), bev=.0005, offset=False)
    # The edge of the lock, seen when the door stands open.
    a.box((.002, .026, .22), (x0 + w + .0002, cy, 1.10), "Steel", bev=.0006); a.box((.004, .012, .026), (x0 + w + .0008, cy, 1.05), "Steel", bev=.001)
    # Hinges: a knuckle of three on a pin, with a leaf let into the door.
    for z in (.25, 1.05, 1.85):
        for k in (-1, 0, 1): a.lathe([(0, -.0165), (.0072, -.0165), (.0080, -.0157), (.0080, .0157), (.0072, .0165), (0, .0165)], "Steel", at=(0, 0, z + k * .0335), seg=18)
        a.lathe([(0, 0), (.005, 0), (.005, .003), (.003, .005), (0, .005)], "Steel", at=(0, 0, z + .050), seg=14); a.box((.034, .003, .090), (.021, cy - .0225, z), "Steel", bev=.0008)
    a.hull((w, .046, h - .01), (cx, cy, z0 + h / 2)); a.done("boxes")


@asset
def WindowFrame():
    a = Asset("SM_WindowFrame"); R = (90, 0, 90)     # origin: centre of the opening, x outward
    a.sheet(rr(3.2, 1.45, .28, 14), [rr(3.09, 1.34, .225, 14)], .09, "BlackSteel", at=(0, 0, 0), rot=R, bev=.004)
    a.sheet(rr(3.09, 1.34, .225, 14), [rr(3.076, 1.326, .218, 14)], .02, "Rubber", at=(.035, 0, 0), rot=R, bev=.002)
    a.box((.075, .055, 1.36), (.045, -.62, 0), "BlackSteel", bev=.005)
    a.box((.022, .075, 1.36), (-.006, -.62, 0), "BlackSteel", bev=.004)
    # The opening light on the right has its own sash, stay and handle.
    s = rr(.88, 1.30, .20, 12, -1.085, 0); s2 = rr(.80, 1.22, .165, 12, -1.085, 0)
    a.sheet(s, [s2], .045, "BlackSteel", at=(.0, 0, 0), rot=R, bev=.004)
    a.sheet(rr(.030, .12, .015, 8, -.672, -.05), [], .010, "Steel", at=(-.010, 0, 0), rot=R, bev=.002)
    a.tube([(-.008, -.672, -.05), (-.040, -.672, -.05), (-.044, -.672, .07)], .0075, "Steel", bend=.016, seg=14)
    for y in [-1.45 + .2 * i for i in range(15)]:
        for z in (-.6975, .6975): a.bolt((-.0005, y if abs(y) < 1.3 else math.copysign(1.3, y), z), (0, -90, 0), .0052, "BlackSteel")
    a.done("mesh")


@asset
def WindowGlass():
    a = Asset("SM_WindowGlass"); a.sheet(rr(3.08, 1.33, .22, 14), [], .006, "WindowGlass", rot=(90, 0, 90), bev=0, offset=False); a.done("mesh", ao=0)


@asset
def Sill():
    a = Asset("SM_Sill"); a.sheet(rr(.40, 2.70, .035, 6), [], .030, "Walnut", bev=.004, grain="y")
    for y in (-.9, 0, .9): a.sheet([(-.17, -.03), (.0, -.03), (.0, -.17)] if False else [(-.16, 0), (0, -.14), (0, 0)], [], .005, "BlackSteel", at=(.03, y, 0), rot=(90, 0, 0), bev=.001)
    a.done("mesh")


@asset
def Radiator():
    a = Asset("SM_Radiator"); n = 16; p = .058       # cast sections, wall at +x
    for i in range(n):
        y = (i - (n - 1) / 2) * p
        a.sheet(rr(.13, .56, .045, 8), [rr(.026, .40, .013, 6, -.028, 0), rr(.026, .40, .013, 6, .028, 0)], .044, "RadiatorPaint", at=(0, y + .022, .37), rot=(90, 0, 0), bev=.010, seg=3)
        for z in (.135, .605): a.lathe([(0, 0), (.021, 0), (.021, p), (0, p)], "RadiatorPaint", at=(0, y - p / 2, z), rot=(-90, 0, 0), seg=16)
    for s in (-1, 1): a.box((.11, .03, .09), (0, s * .38, .045), "RadiatorPaint", bev=.006)
    e = n / 2 * p
    a.lathe([(0, 0), (.017, 0), (.017, .03), (.022, .032), (.022, .05), (.012, .054), (.012, .08), (0, .08)], "Copper", at=(0, e, .135), rot=(-90, 0, 0), seg=20)
    a.lathe([(0, 0), (.021, 0), (.024, .008), (.024, .045), (.019, .055), (0, .056)], "Plastic", at=(0, e + .065, .15), seg=24, rim=(1, 3))
    a.tube([(0, e + .065, .14), (0, e + .065, -.0)], .008, "Copper", seg=14)
    a.tube([(0, -e, .135), (0, -e - .05, .135), (0, -e - .05, 0)], .008, "Copper", seg=14, bend=.02)
    a.hull((.14, n * p, .60), (0, 0, .33)); a.done("boxes")


@asset
def Services():
    """Everything added to the flat after it was cast: conduit, boxes, the ceiling rose. Room space."""
    a = Asset("SM_Services"); z = H - .155; y0 = W - .035
    def pipe(pts, r=.0105, mat="Conduit"):
        a.tube(pts, r, mat, seg=14, bend=.05)
        for p, q in zip(pts, pts[1:]):
            p, q = Vector(p), Vector(q); n = int((q - p).length / .55)
            for i in range(n):
                c = p.lerp(q, (i + .5) / max(1, n)); d = (q - p).normalized()
                rot = (0, 0, math.degrees(math.atan2(d.y, d.x))) if abs(d.z) < .5 else (0, 90, 0)
                a.box((.018, .052, .026), c, "Steel", bev=.003, rot=rot)
    def jbox(at, s=(.10, .10, .05)):
        a.box(s, at, "BlackSteel", bev=.006); k = list(s); ax = k.index(min(k))
        for u in (-1, 1):
            for v in (-1, 1): q = [0, 0, 0]; o = [i for i in range(3) if i != ax]; q[o[0]] = u * k[o[0]] * .36; q[o[1]] = v * k[o[1]] * .36; a.box((.009,) * 3, [p + c * 1 for p, c in zip([at[i] + (q[i] if i != ax else (-k[ax] / 2 if at[ax] > .5 else k[ax] / 2)) for i in range(3)], (0, 0, 0))], "Steel", bev=.002)
    pipe([(.022, 2.95, 1.75), (.022, 2.95, z), (2.55, 2.95, z), (2.55, 2.42, z)]); jbox((2.55, 2.35, z - .0), (.13, .13, .055))
    pipe([(.022, 2.90, 1.75), (.022, 2.90, z - .0), (.60, 2.90, z), (.60, .022, z), (.60, .022, 2.0)]); jbox((.60, .03, 1.98), (.11, .05, .11))
    pipe([(.60, .022, 1.98), (3.75, .022, 1.98), (3.75, .022, .35)]); jbox((3.75, .03, .32), (.10, .05, .10))
    pipe([(.022, 2.85, 1.75), (.022, 2.85, z + .05), (.022, W - .022, z + .05), (6.96, W - .022, z + .05), (6.96, W - .022, .4)]); jbox((6.96, W - .03, .36), (.08, .05, .10))
    # A heating pipe that was there first, painted over with the wall.
    a.tube([(6.90, .10, 0), (6.90, .10, H)], .021, "RadiatorPaint", seg=20)
    a.tube([(6.90, .165, 0), (6.90, .165, H)], .021, "RadiatorPaint", seg=20)
    for h in (.9, 2.2): a.box((.16, .16, .02), (6.93, .13, h), "Steel", bev=.004)
    a.lathe([(0, 0), (.055, 0), (.055, -.018), (.046, -.030), (0, -.031)], "BlackSteel", at=(2.55, 2.35, H - .18), seg=32)
    a.lathe([(0, 0), (.052, 0), (.052, -.014), (.040, -.034), (.024, -.038), (0, -.038)], "Plastic", at=(3.4, 3.3, H), seg=36, rim=(1,))
    # Supply grille over the bedroom door.
    a.sheet(rr(.46, .18, .03), [rr(.42, .020, .009, 5, 0, -.054 + .027 * i) for i in range(5)], .010, "SteelPaint", at=(1.5, W, 2.36), rot=(90, 0, 0), bev=.0015)
    a.span((1.28, W - .002, 2.28), (1.72, W, 2.44), "Dark", bev=0)
    a.done("mesh", ao=.06)


# ================================================================ kitchen: one pressed-steel galley. x along the wall, y out of it

KW = .60
HOB = [(-.14, .18, .075), (.13, .18, .09), (-.14, .42, .09), (.13, .42, .075)]       # x from the unit centre, y, radius
@asset
def Kitchen():
    a = Asset("SM_Kitchen"); n = 4; w = KW * n
    a.span((0, .0, 0), (w, .53, .10), "BlackSteel", bev=.002)
    for i in range(n + 1): x = min(max(i * KW, .009), w - .009); a.span((x - .009, .004, .10), (x + .009, .575, .885), "SteelPaint", bev=.001)
    a.span((0, .004, .10), (w, .57, .118), "SteelPaint", bev=.001); a.span((0, .0, .10), (w, .006, .885), "SteelPaint", bev=0)
    a.span((.0, .55, .868), (w, .572, .885), "SteelPaint", bev=.001)
    a.span((2 * KW + .01, .01, .47), (3 * KW - .01, .52, .486), "Walnut", bev=.001)
    # Trap and waste under the sink.
    sx = 1.5 * KW
    a.tube([(sx, .30, .72), (sx, .30, .52), (sx + .07, .30, .50), (sx + .07, .30, .62), (sx + .07, .02, .62)], .020, "Plastic", bend=.035, seg=16)
    a.lathe([(0, 0), (.030, 0), (.030, .03), (0, .03)], "Plastic", at=(sx, .30, .62), seg=20)
    for dx in (-.06, -.10): a.tube([(sx + dx, .05, .86), (sx + dx, .08, .5), (sx + dx - .02, .03, .4)], .006, "Conduit", bend=.08)
    # Worktop with a welded-in bowl.
    bowl = lambda g, z: flat(rr(.44 - g, .38 - g, .06, 8, sx, .30), z)
    a.sheet(rr(w + .016, .615, .006, 3, w / 2, .3075), [[(x, y) for x, y, _ in bowl(0, 0)]], .030, "Stainless", at=(0, 0, .885), bev=.003)
    a.loft([bowl(0, .915), bowl(.006, .911), bowl(.016, .90), bowl(.026, .76), bowl(.05, .738), bowl(.10, .730), bowl(.30, .727)], "Stainless", cap=(False, True), wear=(0,))
    a.lathe([(.036, .0), (.036, .0025), (.030, .003), (.026, -.004), (.0, -.005)], "Chrome", at=(sx, .30, .729), seg=32)
    a.span((-.008, 0, .915), (w + .008, .012, .955), "Stainless", bev=.002)
    for i in range(6): a.sheet(rr(.006, .26, .003, 4), [], .0012, "Stainless", at=(sx + .28 + i * .028, .31, .9145), bev=.0005)
    # Oven cavity in the last unit.
    ox = 3.5 * KW
    cav = lambda g: [(x, z) for x, z in rr(.50 - g, .42 - g, .03, 6, ox, .40)]
    a.sheet(rr(.594, .60, .012, 5, ox, .42), [cav(0)], .02, "BlackSteel", at=(0, .575, 0), rot=(90, 0, 0), bev=.0015)
    a.loft([[(x, .57, z) for x, z in cav(0)], [(x, .10, z) for x, z in cav(.02)]], "OvenEnamel", cap=(False, True))
    for z in (.32, .46):
        for k in range(13): a.tube([(ox - .22 + k * .0367, .12, z), (ox - .22 + k * .0367, .54, z)], .0022, "Chrome", seg=8)
        for y in (.12, .54): a.tube([(ox - .235, y, z - .003), (ox + .235, y, z - .003)], .003, "Chrome", seg=8)
    a.sheet(rr(.594, .145, .012, 5, ox, .80), [], .022, "Stainless", at=(0, .597, 0), rot=(90, 0, 0), bev=.0025)
    # Hob.
    a.sheet(rr(.56, .50, .03, 8, ox, .305), [], .006, "BlackGlass", at=(0, 0, .9145), bev=.002, offset=False)
    for x, y, r in HOB: a.lathe([(r + .003, .0063), (r + .006, .0066), (r + .009, .0063)], "Steel", at=(ox + x, y, .9142), seg=48)
    a.hulls = []
    a.hull((w, .57, .10), (w / 2, .285, .05)); a.hull((w + .016, .615, .03), (w / 2, .3075, .9)) if False else None
    a.done("mesh", ao=.08)


def front(a, w, h, at, pull=True):
    """A pressed steel front with a rolled edge and a finger pull along its top."""
    a.sheet(rr(w, h, .018, 6), [], .019, "CabinetPaint", at=at, rot=(90, 0, 0), bev=.0035, seg=3)
    if pull: a.sheet(rr(.16, .022, .011, 6), [], .016, "BlackSteel", at=(at[0], at[1] + .016, at[2] + h / 2 - .045), rot=(90, 0, 0), bev=.003)


@asset
def KDoor():
    """Hinge at the origin, door along +x, its outside at +y."""
    a = Asset("SM_KDoor"); front(a, .594, .765, (.30, .019, .3825)); a.span((.02, -.0005, .02), (.58, 0, .745), "SteelPaint", bev=0)
    for z in (.10, .66): a.box((.05, .012, .045), (.035, -.006, z), "Steel", bev=.003)
    a.hull((.594, .02, .765), (.30, .01, .3825)); a.done("boxes")


@asset
def KDrawer():
    """Closed position: the front's inner face at y = 0, the box behind it."""
    for name, h in (("SM_KDrawerS", .225), ("SM_KDrawerL", .300)):
        a = Asset(name); front(a, .594, h - .006, (0, .019, h / 2)); d, iw, sh = .50, .52, h - .075
        a.span((-iw / 2, -d, .03), (iw / 2, 0, .036), "Walnut", bev=0, grain="y")
        for s in (-1, 1): a.box((.012, d, sh), (s * (iw / 2 - .006), -d / 2, .03 + sh / 2), "SteelPaint", bev=.001); a.box((.006, d, .02), (s * (iw / 2 + .008), -d / 2, .06), "Steel", bev=.001)
        a.box((iw, .012, sh), (0, -d + .006, .03 + sh / 2), "SteelPaint", bev=.001); a.box((iw, .012, sh), (0, -.006, .03 + sh / 2), "SteelPaint", bev=.001)
        a.hull((.594, .02, h - .006), (0, .01, h / 2)); a.hull((iw, d, .02), (0, -d / 2, .026))
        for s in (-1, 1): a.hull((.02, d, sh), (s * (iw / 2 - .006), -d / 2, .03 + sh / 2))
        a.hull((iw, .02, sh), (0, -d + .006, .03 + sh / 2)); a.done("boxes")


@asset
def OvenDoor():
    """Hinge line along the bottom at the origin, door up +z, outside at +y."""
    a = Asset("SM_OvenDoor"); a.sheet(rr(.594, .60, .014, 6, 0, .30), [rr(.44, .30, .035, 8, 0, .29)], .024, "Stainless", at=(0, .024, 0), rot=(90, 0, 0), bev=.003)
    a.sheet(rr(.46, .32, .035, 8, 0, .29), [], .006, "OvenGlass", at=(0, .014, 0), rot=(90, 0, 0), bev=0)
    for s in (-1, 1): a.tube([(s * .22, .02, .535), (s * .22, .058, .535)], .008, "Steel", seg=14)
    a.tube([(-.25, .058, .535), (.25, .058, .535)], .0095, "Steel", seg=18)
    a.hull((.594, .026, .60), (0, .012, .30)); a.hull((.5, .02, .02), (0, .058, .535)); a.done("boxes")


@asset
def Knob():
    a = Asset("SM_Knob"); a.lathe([(0, .024), (.0155, .024), (.0175, .022), (.019, .006), (.022, .004), (.022, 0), (0, 0)], "BlackSteel", seg=36, rim=(1, 3)); a.box((.004, .034, .012), (0, 0, .026), "Steel", bev=.0012); a.done("hull")


@asset
def HobRing():
    a = Asset("SM_HobRing")
    for k in range(7): r = .016 + k * .0105; a.lathe([(r, 0), (r + .0018, .0007), (r + .0052, .0007), (r + .007, 0)], "Coil", seg=56, offset=False)
    a.done("hull", ao=0)


@asset
def Tap():
    a = Asset("SM_Tap")                               # origin on the worktop, spout reaches +y
    a.lathe([(0, 0), (.026, 0), (.026, .004), (.022, .009), (.0185, .012), (.0185, .085), (.016, .092), (0, .092)], "Chrome", seg=36, rim=(1,))
    a.tube([(0, 0, .085), (0, 0, .30), (0, .10, .375), (0, .19, .30), (0, .192, .245)], .0115, "Chrome", seg=22, bend=.10)
    a.lathe([(0, 0), (.0135, 0), (.0135, .026), (.0115, .028), (0, .028)], "Chrome", at=(0, .192, .222), seg=28)
    a.lathe([(0, -.0005), (.0095, -.0005)], "Dark", at=(0, .192, .222), seg=20)
    a.done("hull")
    b = Asset("SM_TapLever")                          # pivot where it leaves the body
    b.lathe([(0, 0), (.0125, 0), (.0125, .022), (.010, .026), (0, .026)], "Chrome", rot=(0, 90, 0), seg=24)
    b.tube([(.016, 0, 0), (.020, 0, .02), (.034, 0, .088)], lambda t: .0055 - .0015 * t, "Chrome", seg=14, bend=.01); b.done("hull")


@asset
def Water():
    a = Asset("SM_Stream"); h = .40                    # falls from the origin
    a.lathe([(.0088, 0), (.0078, -.03), (.0070, -.10), (.0064, -.2), (.0062, -.36), (.0075, -.385), (.018, -.397), (.034, -.400)], "Water", seg=18, uv="wrap"); a.done("hull", ao=0)
    a = Asset("SM_SinkWater"); a.sheet(rr(.415, .355, .055, 8), [], .001, "WaterPool", bev=0, offset=False); a.done("hull", ao=0)


@asset
def Splashback():
    a = Asset("SM_Splashback"); a.span((0, 0, 0), (2.46, .009, .60), "Tile", bev=0, offset=False); a.span((-.004, 0, 0), (0, .012, .60), "Steel", bev=0); a.span((2.46, 0, 0), (2.464, .012, .60), "Steel", bev=0); a.done("mesh", ao=0)


@asset
def KShelf():
    a = Asset("SM_KShelf"); w = 2.40
    a.sheet(rr(w, .235, .012, 5), [], .030, "Walnut", at=(0, .1205, 0), bev=.0035)
    for x in (-1.0, 0, 1.0):
        a.tube([(x, .004, -.12), (x, .004, .004), (x, .215, .004)], .0055, "BlackSteel", bend=.012, at=(0, 0, -.008)); a.tube([(x, .004, -.11), (x, .20, -.004)], .004, "BlackSteel", at=(0, 0, -.008))
    a.box((w - .12, .016, .010), (0, .16, -.005), "Steel", bev=.001); a.box((w - .14, .010, .002), (0, .16, -.0105), "Strip", bev=0)
    a.hull((w, .235, .03), (0, .1205, .015)); a.done("boxes")


FW, FD, FH = .60, .56, 1.66
@asset
def Fridge():
    a = Asset("SM_Fridge"); zc = FH / 2 + .045         # x centred, back at y = 0
    o = lambda y, g, r: [(x, y, z) for x, z in rr(FW - g, FH - g, r, 10, 0, zc)]
    a.loft([o(.012, .05, .06), o(.002, .02, .08), o(.02, 0, .09), o(FD - .012, 0, .09), o(FD - .004, .006, .087), o(FD, .018, .08), o(FD, .075, .055)], "Enamel", cap=(True, False), wear=(4,))
    a.loft([o(FD, .075, .055), o(FD - .012, .085, .05), o(.075, .105, .045), o(.065, .13, .04)], "FridgeLiner", cap=(False, True))
    for z in (.42, .74, 1.06, 1.36):
        a.sheet(rr(.49, .40, .02, 5), [], .005, "ShelfGlass", at=(0, .30, z), bev=.001); a.box((.49, .010, .014), (0, .50, z + .002), "Steel", bev=.003)
    a.span((-.245, .12, .16), (.245, .50, .168), "ShelfGlass", bev=0)
    a.box((.07, .03, .05), (0, .10, 1.60), "FridgeBulb", bev=.008)
    for x in (-.24, .24):
        for y in (.06, .50): a.lathe([(0, 0), (.018, 0), (.018, .05), (0, .05)], "Rubber", at=(x, y, 0), seg=16)
    a.box((.52, .02, .04), (0, .04, .5), "Dark", bev=.002)
    iw = .505
    a.hull((.05, FD, FH), (-FW / 2 + .025, FD / 2, zc)); a.hull((.05, FD, FH), (FW / 2 - .025, FD / 2, zc)); a.hull((FW, .07, FH), (0, .035, zc)); a.hull((FW, FD, .06), (0, FD / 2, FH + .015)); a.hull((FW, FD, .09), (0, FD / 2, .09))
    for z in (.42, .74, 1.06, 1.36): a.hull((iw, .42, .012), (0, .30, z + .002))
    a.done("boxes")
    d = Asset("SM_FridgeDoor")                        # hinge at the origin, door along +x, outside at +y
    p = lambda y, g, r: [(x, y, z) for x, z in rr(FW - g, FH - g, r, 10, FW / 2, zc)]
    d.loft([p(.004, .03, .075), p(.004, .008, .088), p(.010, 0, .09), p(.040, 0, .09), p(.052, .010, .085), p(.060, .032, .075), p(.064, .07, .06), p(.066, .14, .04)], "Enamel", cap=(True, True), wear=(1, 4))
    d.tube([(x, 0, z) for x, _, z in p(0, .055, .065)], .007, "Rubber", seg=8, closed=True)
    d.loft([p(.004, .12, .04), p(-.010, .13, .035), p(-.014, .16, .03)], "FridgeLiner", cap=(False, True))
    for z in (.30, .66, 1.04, 1.36):
        d.box((.45, .085, .006), (FW / 2, -.055, z), "FridgeLiner", bev=.002); d.box((.45, .006, .055), (FW / 2, -.096, z + .027), "ShelfGlass", bev=.002)
        for x in (FW / 2 - .225, FW / 2 + .225): d.box((.006, .085, .055), (x, -.055, z + .027), "FridgeLiner", bev=.002)
        d.hull((.45, .085, .012), (FW / 2, -.055, z)); d.hull((.45, .012, .06), (FW / 2, -.096, z + .03))
    d.loft([[(x + .50, y, z + 1.12) for x, z in rr(.030 - g, .30 - g, .015, 8)] for y, g in ((.060, 0), (.066, 0), (.070, .006))], "Chrome", cap=(False, True))
    d.tube([(.50, .066, 1.24), (.50, .098, 1.225), (.50, .098, 1.015), (.50, .066, 1.0)], .0085, "Chrome", seg=18, bend=.03)
    d.box((.10, .0025, .022), (.13, .0662, 1.50), "Chrome", bev=.0008)
    d.hull((FW, .06, FH), (FW / 2, .035, zc)); d.done("boxes")


# ================================================================ furniture

@asset
def Table():
    a = Asset("SM_Table"); w, d = 1.36, .80
    a.sheet(rr(w, d, .10, 12), [], .030, "TableWood", at=(0, 0, .72), bev=.004, seg=3)
    a.sheet(rr(w - .10, d - .10, .07, 8), [rr(w - .16, d - .16, .05, 8)], .035, "BlackSteel", at=(0, 0, .685), bev=.002)
    for sx in (-1, 1):
        a.tube([(sx * .56, -.31, .69), (sx * .60, -.335, .0)], .0145, "BlackSteel", seg=18); a.tube([(sx * .56, .31, .69), (sx * .60, .335, .0)], .0145, "BlackSteel", seg=18)
        a.tube([(sx * .572, -.317, .50), (sx * .572, .317, .50)], .009, "BlackSteel", seg=14)
        for sy in (-1, 1): a.lathe([(0, 0), (.018, 0), (.018, .016), (.0145, .018)], "Rubber", at=(sx * .60, sy * .335, 0), seg=18)
    a.hull((w, d, .03), (0, 0, .735)); [a.hull((.05, .05, .72), (sx * .58, sy * .32, .36)) for sx in (-1, 1) for sy in (-1, 1)]; a.done("boxes")


@asset
def Chair():
    a = Asset("SM_Chair"); t = .011                     # sits facing +x
    for s in (-1, 1):
        y = s * .185
        a.tube([(.215, y * 1.10, .0), (.175, y, .435), (-.165, y, .425), (-.245, y * 1.10, 0)], t, "BlackSteel", seg=16, bend=.045)
        a.tube([(-.10, y * .93, .425), (-.185, y * .93, .44), (-.255, y * .90, .80)], t, "BlackSteel", seg=16, bend=.06)
        for x in (.215, -.245): a.lathe([(0, 0), (.0145, 0), (.0145, .022), (.011, .024)], "Rubber", at=(x, y * 1.10, 0), seg=16)
    for x, z in ((.13, .428), (-.12, .418)): a.tube([(x, -.185, z), (x, .185, z)], .008, "BlackSteel", seg=14)
    seat = lambda x, y: -.016 * max(0, 1 - ((x + .04) / .17) ** 2 - (y / .19) ** 2) - .22 * max(0, x - .12) ** 1.6
    a.ply(.41, .42, .0115, "Walnut", seat, at=(.005, 0, .455), k=.22, n=22)
    back = lambda x, y: .33 * y * y - .012
    a.ply(.19, .41, .0105, "Walnut", back, at=(-.231, 0, .715), rot=(0, 79, 0), k=.22, n=20, grain="y")
    for y in (-.10, .10):
        for x in (.13, -.12): a.bolt((x, y, .4555 if x > 0 else .451), r=.0045)
    for s in (-1, 1):
        for dz in (-.03, .03): a.bolt((-.2245 - dz * .19, s * .166, .715 + dz), (0, 79, 0), .0045)
    a.hull((.41, .42, .03), (.005, 0, .45)); a.hull((.03, .41, .19), (-.235, 0, .715), (0, -11, 0))
    for s in (-1, 1): a.hull((.026, .03, .45), (.195, s * .195, .225), (0, -5, 0)); a.hull((.026, .03, .45), (-.205, s * .195, .225), (0, 10, 0)); a.hull((.024, .024, .34), (-.215, s * .17, .58), (0, -11, 0))
    a.done("boxes")


@asset
def LowTable():
    a = Asset("SM_LowTable"); w, d = 1.04, .56
    a.sheet(rr(w, d, .14, 14), [], .024, "Walnut", at=(0, 0, .348), bev=.004, seg=3)
    a.sheet(rr(w - .18, d - .14, .09, 10), [], .012, "Walnut", at=(0, 0, .12), bev=.003)
    for s in (-1, 1): a.tube([(s * .40, -.20, 0), (s * .40, -.20, .344), (s * .40, .20, .344), (s * .40, .20, 0)], .010, "BlackSteel", seg=16, bend=.05); a.tube([(s * .40, -.20, .115), (s * .40, .20, .115)], .006, "BlackSteel", seg=12)
    a.hull((w - .04, d - .04, .024), (0, 0, .36)); a.hull((w - .18, d - .14, .012), (0, 0, .126)); [a.hull((.025, .025, .35), (sx * .4, sy * .2, .175)) for sx in (-1, 1) for sy in (-1, 1)]; a.done("boxes")


def upholstery(a, w, d, h, at, rot=(0, 0, 0), pressure=2.2, frames=30, step=.018, r=.05, shrink=-.012, seam=.020, pipe=True, sag=0.0):
    o = cushion("c", w, d, h, step, r)
    if sag:                                        # where people sit
        for v in o.data.vertices:
            if v.co.z > 0: v.co.z -= sag * math.exp(-((v.co.x / (w * .3)) ** 2 + ((v.co.y - .04) / (d * .3)) ** 2))
    simulate(o, frames, pressure=pressure, shrink=shrink, seam_shrink=seam, stiff=30, bend=9, gravity=.0, quality=7)
    loops = seam_loops(o); smooth(o, 1 if len(o.data.polygons) < 5200 else 0) if False else None
    m = kit.xf(at, rot); d = o.modifiers.new("D", "DECIMATE"); d.ratio = .5; a.mesh(o, "SofaWool", m)
    if pipe:
        for l in loops:
            if len(l) < 12: continue
            l = [sum((l[(i + k) % len(l)] for k in (-1, 0, 1)), Vector()) / 3 for i in range(len(l))]
            a.tube([m @ p for p in l], .0042, "SofaPiping", seg=7, closed=True)
    bpy.data.objects.remove(o)


@asset
def Sofa():
    a = Asset("SM_Sofa"); w = 2.04                        # back at +y, faces -y, floor at 0
    upholstery(a, 1.66, .80, .17, (0, -.02, .235), pressure=.8)
    for s in (-1, 1):
        upholstery(a, .19, .86, .44, (s * .925, 0, .37), pressure=1.5)
        upholstery(a, .815, .66, .165, (s * .412, -.10, .395), pressure=1.9, sag=.012, step=.016, seam=.026)
        upholstery(a, .80, .19, .45, (s * .408, .245, .665), rot=(-11, 0, s * .8), pressure=1.7, step=.016, seam=.030)
    upholstery(a, 1.68, .14, .58, (0, .365, .43), pressure=1.0)
    for sx in (-1, 1):
        for sy in (-1, 1): a.lathe([(0, 0), (.012, 0), (.019, .15), (0, .15)], "Walnut", at=(sx * .90, sy * .34, 0), seg=20, grain="z")
    a.hull((1.66, .80, .25), (0, -.02, .33)) ; a.hull((1.66, .16, .58), (0, .35, .50)); a.hull((1.64, .18, .40), (0, .235, .66), (-11, 0, 0)); [a.hull((.2, .86, .45), (s * .925, 0, .37)) for s in (-1, 1)]; a.done("boxes", ao=.07)


@asset
def Throw():
    """A waffle blanket dropped over the sofa's arm. Same space as the sofa."""
    arm = block((.215, .88, .46), (.925, 0, .372), bev=.035); seat = block((1.66, .80, .20), (0, -.1, .385), bev=.03); back = block((1.7, .22, .5), (0, .28, .66), (-11, 0, 0), .04); floor = block((6, 6, .1), (0, 0, -.05))
    for x in (arm, seat, back): x.collision.cloth_friction = 60
    def lay(u, v):                                   # held flat and a little askew over the arm, then let go
        x, y = v - .74, u - .42; c, t = math.cos(.13), math.sin(.13)
        return (.925 + x * c - y * t, -.02 + x * t + y * c, .645 + .012 * math.sin(u * 13 + 2 * v) + .008 * math.sin(v * 17 + u * 5))
    o = grid("throw", .84, 1.34, .0125, lay)
    simulate(o, 46, stiff=24, bend=1.6, mass=.4, selfhit=True, quality=9, gap=.004, air=4.0)
    thicken(o, .0045); a = Asset("SM_Throw"); a.mesh(o, "Waffle"); [bpy.data.objects.remove(x) for x in (arm, seat, back, floor, o)]; a.done("hull", ao=.05, sharp=80)


@asset
def Pillow():
    a = Asset("SM_Pillow"); o = pillow("p", .46, .46); simulate(o, 34, pressure=3.4, shrink=-.01, seam_shrink=.05, stiff=16, bend=.7, gravity=0, quality=6)
    for l in seam_loops(o): a.tube(l, .0035, "SofaPiping", seg=7, closed=True)
    a.mesh(o, "LinenRust"); a.done("hull", ao=.05)


@asset
def Curtain():
    """Origin at the rail. Hangs down, folds along y."""
    floor = block((4, 4, .1), (0, 0, -2.53)); w, h = 1.55, 2.44; n = 9
    def f(u, v):                                     # no two folds alike, and they open and drift toward the hem
        t = u / w; ph = n * 2 * PI * (t + .030 * math.sin(t * 8.5 + .6) + .014 * math.sin(t * 21)); k = v / h
        amp = .046 + .022 * math.sin(t * 11 + 1) + .012 * math.sin(t * 27)
        return (amp * (math.sin(ph + .55 * k * math.sin(t * 9 + 2)) + .22 * math.sin(2 * ph + 1 + k)) * (.80 + .45 * k * (.5 + .5 * math.sin(t * 13))), (t - .5) * (.60 + .07 * k) + .016 * k * math.sin(t * 17), -v)
    o = grid("curtain", w, h, .019, f); nx = o["nx"]; o.vertex_groups.new(name="pin").add(list(range(nx + 1)), 1, "REPLACE")
    simulate(o, 70, pin="pin", stiff=18, bend=.4, mass=.35, quality=6, air=2.5); thicken(o, .0016)
    a = Asset("SM_Curtain"); a.mesh(o, "Curtain", grain="z")
    for i in range(2 * n + 1): u = w * (i + .5) / (2 * n + 1); x, y, _ = f(u, 0); a.tube([(x, y, .022 + .010), (x + .008, y, .034), (x, y, .046), (x - .008, y, .034)], .0015, "Steel", seg=6, closed=True)
    bpy.data.objects.remove(floor); a.done("hull", ao=.05, sharp=80)
    r = Asset("SM_CurtainRail"); r.tube([(0, -2.1, .044), (0, 2.1, .044)], .009, "BlackSteel", seg=16)
    for y in (-2.0, 0, 2.0): r.tube([(0, y, .044), (.07, y, .044)], .006, "BlackSteel"); r.box((.006, .04, .06), (.072, y, .044), "BlackSteel")
    r.done("mesh")


@asset
def Rug():
    a = Asset("SM_Rug"); w, d = 2.70, 1.86; n = 60
    o = grid("rug", w, d, .03, lambda u, v: (u - w / 2, v - d / 2, .006 + .0022 * math.sin(u * 5.1 + v * 2) * math.sin(v * 7.3) + (.010 * max(0, 1 - math.hypot(w - u, v) / .22) ** 2)))
    thicken(o, .011); a.mesh(o, "Rug")
    for s in (-1, 1):
        for i in range(99):
            y = -d / 2 + d * (i + .5) / 99; q = rnd.gauss(0, .006); l = rnd.uniform(.045, .065)
            a.tube([(s * w / 2, y, .006), (s * (w / 2 + l * .5), y + q * .4, .004), (s * (w / 2 + l), y + q, .0025)], lambda t: .0024 + .0012 * t, "RugFringe", seg=5)
    a.done("mesh", ao=0, sharp=80)


@asset
def Towel():
    """Folded over the oven handle; same space as the oven door."""
    bar = block((.52, .019, .019), (0, .058, .535), bev=.007); door = block((.6, .026, .62), (0, .012, .30), bev=.002)
    o = grid("towel", .30, .60, .010, lambda u, v: (u - .15 + .05, .058 + (.0135 + .002 * math.sin(u * 40)) * (1 if v > .34 else -1) if abs(v - .34) > .02 else .058 + .0135 * math.sin((v - .34) / .02 * PI / 2), .547 - max(0, abs(v - .34) - .02)))
    simulate(o, 60, stiff=14, bend=.3, mass=.3, quality=7, gap=.003, air=2, selfhit=False); thicken(o, .0024)
    a = Asset("SM_Towel"); a.mesh(o, "Towel"); [bpy.data.objects.remove(x) for x in (bar, door, o)]; a.done("hull", ao=.04, sharp=80)


@asset
def Console():
    a = Asset("SM_Console"); w, d, h = 1.72, .42, .40; z = .16      # back at y = 0, faces +y
    for s in (-1, 1): a.box((.020, d, h), (s * (w / 2 - .010), d / 2, z + h / 2), "Walnut", bev=.002, grain="z"); a.box((.018, d - .02, h - .04), (s * .288, d / 2 - .01, z + h / 2), "Walnut", bev=.001, grain="z")
    for q in (z + .010, z + h - .010): a.box((w if q > .3 else w - .04, d, .020), (0, d / 2, q), "Walnut", bev=.002)
    a.box((w - .04, .006, h - .04), (0, .006, z + h / 2), "Walnut", bev=0)
    for s in (-1, 1): a.tube([(s * .72, .05, .165), (s * .72, .05, .008), (s * .72, d - .05, .008), (s * .72, d - .05, .165)], .008, "BlackSteel", seg=14, bend=.03)
    for s in (-1, 1): a.hull((.02, d, h), (s * (w / 2 - .01), d / 2, z + h / 2)); a.hull((.018, d, h), (s * .288, d / 2, z + h / 2)); a.hull((.02, d, .16), (s * .72, d / 2, .08))
    a.hull((w, d, .02), (0, d / 2, z + .01)); a.hull((w, d, .02), (0, d / 2, z + h - .01)); a.hull((w, .012, h), (0, .006, z + h / 2)); a.done("boxes")
    b = Asset("SM_ConsoleDoor"); b.box((.546, .018, .352), (.275, .009, .176), "Walnut", bev=.002)        # hinge at the origin, +x, outside +y
    b.sheet(rr(.026, .10, .013, 8), [rr(.016, .09, .008, 8)], .004, "BlackSteel", at=(.505, .022, .176), rot=(90, 0, 0), bev=.0008); b.sheet(rr(.016, .09, .008, 8), [], .001, "Dark", at=(.505, .0188, .176), rot=(90, 0, 0), bev=0)
    b.hull((.546, .018, .352), (.275, .009, .176)); b.done("boxes")
    c = Asset("SM_ConsoleDrawer"); iw, dd, sh = .53, .34, .11                                                # three-sided box behind a front
    c.box((.550, .018, .173), (0, .009, .0865), "Walnut", bev=.002); c.sheet(rr(.10, .026, .013, 8), [rr(.09, .016, .008, 8)], .004, "BlackSteel", at=(0, .022, .125), rot=(90, 0, 0), bev=.0008); c.sheet(rr(.09, .016, .008, 8), [], .001, "Dark", at=(0, .0188, .125), rot=(90, 0, 0), bev=0)
    c.span((-iw / 2, -dd, .012), (iw / 2, 0, .018), "PlyEdge", bev=0, grain="y")
    for s in (-1, 1): c.box((.010, dd, sh), (s * (iw / 2 - .005), -dd / 2, .012 + sh / 2), "PlyEdge", bev=.001, grain="y")
    c.box((iw, .010, sh), (0, -dd + .005, .012 + sh / 2), "PlyEdge", bev=.001)
    c.hull((.55, .018, .173), (0, .009, .0865)); c.hull((iw, dd, .016), (0, -dd / 2, .010)); [c.hull((.016, dd, sh), (s * (iw / 2 - .005), -dd / 2, .012 + sh / 2)) for s in (-1, 1)]; c.hull((iw, .016, sh), (0, -dd + .005, .012 + sh / 2)); c.done("boxes")


@asset
def WallScreen():
    a = Asset("SM_Screen")                            # on the wall at y = 0, faces +y, centred
    a.box((.5, .022, .3), (0, .011, 0), "BlackSteel", bev=.002)
    a.sheet(rr(1.38, .80, .055, 12), [rr(1.35, .77, .042, 12)], .034, "BlackSteel", at=(0, .054, 0), rot=(90, 0, 0), bev=.003)
    a.sheet(rr(1.37, .79, .05, 12), [], .020, "BlackSteel", at=(0, .042, 0), rot=(90, 0, 0), bev=0)
    a.sheet(rr(1.351, .771, .042, 12), [], .004, "Screen", at=(0, .048, 0), rot=(90, 0, 180), bev=0, offset=False)
    a.box((.018, .004, .004), (.60, .053, -.392), "Led", bev=0)
    a.tube([(.1, .012, -.14), (.1, .012, -.62), (.16, .012, -.72)], .0045, "Rubber", bend=.06); a.hull((1.38, .054, .8), (0, .027, 0)); a.done("boxes")


@asset
def BookShelf():
    a = Asset("SM_BookShelf"); w = 1.60                  # wall at y = 0, shelves toward +y; placed turned round
    for s in (-1, 1):
        a.box((.025, .012, .86), (s * .60, .006, .33), "BlackSteel", bev=.002)
        for k in range(16): a.box((.004, .002, .016), (s * .60, .0125, -.06 + k * .05), "Dark", bev=0)
        for z in (0, .42): a.sheet([(0, 0), (.19, 0), (.19, .012), (0, .05)], [], .004, "BlackSteel", at=(s * .60 + .002, .012, z - .052), rot=(90, 0, 90), bev=.0006) if False else a.box((.006, .19, .022), (s * .60, .105, z - .012), "BlackSteel", bev=.0015)
    for z in (0, .42): a.sheet(rr(w, .225, .012, 5), [], .022, "Walnut", at=(0, .125, z), bev=.003); a.hull((w, .225, .022), (0, .125, z + .011))
    a.done("boxes")


@asset
def Books():
    for i, (h, d, t) in enumerate([(.205, .135, .022), (.232, .155, .031), (.190, .125, .016)]):
        a = Asset(f"SM_Book{i}"); c = .0026               # stands on its tail: spine toward +y, thickness along x
        for s in (-1, 1): a.box((c, d, h), (s * (t / 2 - c / 2), 0, h / 2), "BookCover", bev=.0007)
        spine = [(-t / 2, d / 2 - .001), (-t / 2 * .86, d / 2 + .0028), (-t / 2 * .4, d / 2 + .0046), (t / 2 * .4, d / 2 + .0046), (t / 2 * .86, d / 2 + .0028), (t / 2, d / 2 - .001)]
        b = kit.bmesh.new(); luv = b.loops.layers.uv.new("UV"); V = [[b.verts.new((x, y, z)) for x, y in spine] for z in (0, h)]; run = [0]
        for p, q in zip(spine, spine[1:]): run.append(run[-1] + math.dist(p, q))
        for k in range(5):
            f = b.faces.new((V[0][k + 1], V[0][k], V[1][k], V[1][k + 1]))
            for l, (u, v) in zip(f.loops, ((k + 1, 0), (k, 0), (k, 1), (k + 1, 1))): l[luv].uv = (1 - run[u] / run[-1], v)
        a.add(b, "BookSpine", uv="kept", wear=())
        a.box((t - 2 * c, d - .008, h - .007), (0, -.001, h / 2), "PageEdge", bev=.0012, grain="z"); a.done("hull", ao=.02)

@asset
def BookOpen():
    """The Lamplighter of Quay Nine, open at chapter four: few pages read, many to come. Head of the page toward +y.
    UV0 of BookPage is the whole printed spread (make_book.py): left page 0 to .5, right page .5 to 1."""
    a = Asset("SM_BookOpen"); w, h, bd = .145, .205, .0026; n, m = 26, 14; bm_ = kit.bmesh; r = random.Random(4)
    ease = lambda t: t * t * (3 - 2 * t)
    def section(T):
        """A page from the gutter to its outer edge: out of the sewing, over a soft shoulder, then down along the block."""
        P = [(0.0, 0.0)]; k = 400; x = z = 0.0
        ang = lambda s: math.radians((52 + 1400 * T) * math.exp(-s / .0095) - T * (700 * math.exp(-((s - .046) / .030) ** 2) + 190 * ease(min(1, s / .05))))
        for i in range(k): s = w * (i + .5) / k; x += math.cos(ang(s)) * w / k; z += math.sin(ang(s)) * w / k; P.append((x, z))
        top = max(q[1] for q in P); return [(x, bd + T + z - top) for x, z in P]
    cut = [(i / n) ** 1.45 for i in range(n + 1)]                                        # closer together where the page bends
    def at(P, t): q = t * (len(P) - 1); i = min(len(P) - 2, int(q)); f = q - i; return P[i][0] * (1 - f) + P[i + 1][0] * f, P[i][1] * (1 - f) + P[i + 1][1] * f
    for s, T in ((-1, .0078), (1, .0150)):
        P = section(T); low = lambda x: bd + .0002
        flip = lambda q: q if s > 0 else q[::-1]
        # The block: what lies under the top leaf, its edges a little fanned and uneven.
        b = bm_.new(); V = {}
        for i, t in enumerate(cut):
            x, z = at(P, t); z = max(z - .0005, bd + .0006)
            for e, y in ((0, -h / 2), (1, h / 2)): V[i, 1, e] = b.verts.new((s * x, y * .9975, z)); V[i, 0, e] = b.verts.new((s * (x + (.0030 * (1 - (z - bd) / T) if i == n else 0)), y, bd))
        for i in range(n):
            b.faces.new(flip([V[i, 1, 0], V[i + 1, 1, 0], V[i + 1, 1, 1], V[i, 1, 1]])); b.faces.new(flip([V[i, 0, 0], V[i + 1, 0, 0], V[i + 1, 1, 0], V[i, 1, 0]])); b.faces.new(flip([V[i, 1, 1], V[i + 1, 1, 1], V[i + 1, 0, 1], V[i, 0, 1]]))
        b.faces.new(flip([V[n, 0, 0], V[n, 0, 1], V[n, 1, 1], V[n, 1, 0]])); bm_.ops.recalc_face_normals(b, faces=b.faces)
        if sum(f.normal.z * f.calc_area() for f in b.faces) < 0: bm_.ops.reverse_faces(b, faces=b.faces)
        a.add(b, "PageEdge", grain="y", offset=False)
        # Leaves that have come a little loose, then the printed one on top. Each has two sides and a thickness.
        leaves = [(.00015, .0016, .4, False), (.0004, .0007, -.3, False), (.0006, .0030 if s > 0 else .0012, .0, True)] if s > 0 else [(.0002, .0011, .5, False), (.0005, .0016, .0, True)]
        for up, curl, skew, top in leaves:
            b = bm_.new(); luv = b.loops.layers.uv.new("UV"); G = {}
            for i, t in enumerate(cut):
                x, z = at(P, t)
                for j in range(m + 1):
                    v = j / m; y = (v - .5) * h; c = ease(max(0, (t - .55) / .45)) * ease(max(0, 1 - v / .75)) if s > 0 else ease(max(0, (t - .6) / .4)) * (.35 + .65 * v)
                    lift = up * ease(min(1, t / .12)) + curl * c + .00025 * math.sin(v * 7 + t * 5) * t; q = (s * (x - .35 * curl * c + skew * .0006 * t), y + skew * .0011 * t, z + lift)
                    for side, d in ((0, .00005), (1, -.00005)): G[side, i, j] = b.verts.new((q[0], q[1], q[2] + d))
            for i in range(n):
                for j in range(m):
                    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    for side in (0, 1):
                        k = flip(q) if side == 0 else flip(q)[::-1]; f = b.faces.new([G[side, a_, c_] for a_, c_ in k])
                        for l, (a_, c_) in zip(f.loops, k): l[luv].uv = (.5 + s * .5 * cut[a_], c_ / m) if top and side == 0 else (.5 + s * (.44 + .04 * cut[a_]), .1 + .04 * c_ / m)       # the plain parts use a clean corner of the margin
            rim = [(i, 0) for i in range(n)] + [(n, j) for j in range(m)] + [(i, m) for i in range(n, 0, -1)]
            for p_, q_ in zip(rim, rim[1:] + [(0, m)]): 
                f = b.faces.new(flip([G[1, *p_], G[1, *q_], G[0, *q_], G[0, *p_]]))
                for l in f.loops: l[luv].uv = (.5 + s * .46, .1)
            a.add(b, "BookPage", uv="kept", offset=False)
        a.box((w + .0035, h + .006, bd), (s * (w / 2 + .0055), 0, bd / 2), "BookCover", bev=.0007)
    a.box((.012, h + .006, .0016), (0, 0, .0008), "BookCover", bev=.0005)
    # A ribbon lying in the gutter and out over the foot of the page.
    b = bm_.new(); luv = b.loops.layers.uv.new("UV"); R = []; path = [(.0018, .100, .0118), (.0022, .02, .0122), (.0030, -.07, .0122), (.0038, -.1010, .0108), (.0052, -.1065, .0050), (.0075, -.112, .0006), (.0115, -.132, .0005), (.0120, -.150, .0006)]
    for k, (x, y, z) in enumerate(path): R.append([b.verts.new((x - .0030, y, z)), b.verts.new((x + .0030, y - (.002 if k == len(path) - 1 else 0), z + .0002))])
    for k in range(len(R) - 1):
        for q in ([R[k][0], R[k + 1][0], R[k + 1][1], R[k][1]],):
            f = b.faces.new(q)
            for l in f.loops: l[luv].uv = (l.vert.co.x * 3, l.vert.co.y)
    a.add(b, "LinenRust", uv="kept")
    a.hull((2 * w + .012, h + .006, .016), (0, 0, .008)); a.done("boxes", ao=.02)


@asset
def Poster():
    a = Asset("SM_Poster"); a.sheet(rr(.535, .735, .010, 4), [rr(.505, .705, .004, 4)], .022, "BlackSteel", at=(0, 0, 0), rot=(90, 0, 0), bev=.0015)
    a.sheet(rect(-.2525, -.3525, .2525, .3525), [], .003, "PrintPoster", at=(0, -.004, 0), rot=(90, 0, 0), bev=0, offset=False); a.sheet(rect(-.2525, -.3525, .2525, .3525), [], .0015, "PictureGlass", at=(0, -.011, 0), rot=(90, 0, 0), bev=0); a.hull((.535, .022, .735), (0, -.011, 0)); a.done("boxes", ao=0)


@asset
def HookRail():
    a = Asset("SM_HookRail"); a.sheet(rr(.72, .085, .042, 10), [], .018, "Walnut", rot=(90, 0, 0), bev=.003)     # wall at y = 0, faces -y
    for x in (-.27, -.09, .09, .27): a.bolt((x, -.018, .022), (90, 0, 0)); a.tube([(x, -.016, -.004), (x, -.052, -.012), (x, -.060, .030)], .0048, "BlackSteel", seg=12, bend=.02); a.lathe([(0, .009), (.006, .0075), (.0085, 0), (.006, -.0075), (0, -.009)], "BlackSteel", at=(x, -.060, .033), seg=16)
    a.done("mesh")


@asset
def Scarf():
    """Over one of the hooks. Same space as the rail."""
    peg = block((.010, .05, .010), (.09, -.04, .012), bev=.004); tip = block((.014, .014, .03), (.09, -.060, .030), bev=.005); wall = block((1, .1, 3), (0, .068, -.8), bev=0)
    o = grid("scarf", .30, 1.65, .0125, lambda u, v: (.09 + (u - .15) * (.16 + .84 * min(1, abs(v - .74) / .34)) + .010 * math.sin(u * 60), -.040 + (u - .15) * .10 + (.012 if v > .74 else -.012) * min(1, abs(v - .74) / .03) * -1 + .012 * math.sin(u * 55) * min(1, abs(v - .74) * 3), .030 - abs(v - .74)))
    simulate(o, 70, stiff=12, bend=.3, mass=.3, quality=8, gap=.003, air=2, selfhit=False); thicken(o, .004)
    a = Asset("SM_Scarf"); a.mesh(o, "Scarf"); [bpy.data.objects.remove(x) for x in (peg, tip, wall, o)]; a.done("hull", ao=.05, sharp=80)


@asset
def Pencil():
    """A child's drawing pencil, used and sharpened often. Lies along x, point toward +x, origin at its centre on the table."""
    a = Asset("SM_Pencil"); L_, r = .150, .0039; up = r * math.cos(PI / 6); hx = lambda q: [(q * math.cos(PI / 3 * i), q * math.sin(PI / 3 * i)) for i in range(6)]
    put_ = lambda x, pts: [(x, y, z + up) for y, z in pts]; x0, x1 = -L_ / 2, L_ / 2 - .0225
    # Paint over cedar: a scalloped edge where the sharpener cut each flat a little further than the corners.
    n = 36; rim = [(a_, r * math.cos(PI / 6) / math.cos((a_ + PI / 6) % (PI / 3) - PI / 6)) for a_ in [2 * PI * i / n for i in range(n)]]
    body = [(q * math.cos(t), q * math.sin(t)) for t, q in rim]; cutx = [x1 - .0032 * (1 - (q / r - .866) / .134) + .0002 * math.sin(3 * t) for t, q in rim]
    a.loft([[(x, y, z + up) for y, z in body] for x in (x0 + .0006, x0 + .05)] + [[(x, y, z + up) for x, (y, z) in zip(cutx, body)]], "PencilPaint", cap=(False, False), wear=(0,), grain="x")
    cone = lambda x, q: [(x, q * math.cos(t), q * math.sin(t) + up) for t, _ in rim]
    a.loft([[(x, y, z + up) for x, (y, z) in zip(cutx, body)], cone(x1 + .0165, .00112)], "WoodOiled", cap=(False, False), grain="x")
    a.loft([cone(x1 + .0165, .00112), cone(x1 + .0212, .00042), cone(x1 + .0220, .00020)], "PencilLead", cap=(False, True))
    # The blunt end: cut square, chewed once, the lead showing.
    a.loft([put_(x0, [(y * .93, z * .93) for y, z in body]), put_(x0 + .0006, body)], "WoodOiled", cap=(False, False)); a.loft([cone(x0, .00112), put_(x0, [(y * .93, z * .93) for y, z in body])], "WoodOiled", cap=(False, False)); a.loft([cone(x0 - .0001, .0000001 + .00112), cone(x0 - .0002, .0008)], "PencilLead", cap=(False, True))
    a.hull((L_, .0078, .0070), (0, 0, .0035)); a.done("boxes", ao=.01, sharp=35)


# ================================================================ light and power

@asset
def Pendant():
    z = -.90; a = Asset("SM_Pendant")                    # hangs from the origin
    a.tube([(0, 0, 0), (0, 0, z + .055)], .0034, "Rubber", seg=10)
    a.lathe([(0, .075), (.010, .075), (.014, .068), (.022, .064), (.024, .022), (.020, .018), (0, .018)], "Copper", at=(0, 0, z - .02), seg=32, rim=(2,))
    out = [(.021, .0), (.034, -.004), (.060, -.018), (.095, -.046), (.130, -.082), (.160, -.120), (.182, -.158), (.188, -.172)]
    a.lathe(out + [(.1905, -.1735), (.1905, -.1765), (.187, -.178)], "ShadePaint", at=(0, 0, z), seg=72, rim=(7, 8, 9))
    a.lathe([(.187, -.178)] + [(r - .0022, q - .0006) for r, q in reversed(out)] + [(0, -.002)], "ShadeInside", at=(0, 0, z), seg=72)
    a.lathe([(.019, 0), (.019, -.035), (.015, -.040), (0, -.040)], "Plastic", at=(0, 0, z), seg=28)
    a.tube([(.10, .06, z - .085), (.10, .06, z - .30)], .0011, "Copper", seg=6); a.lathe([(0, .007), (.005, .005), (.0068, 0), (.005, -.007), (0, -.009)], "Walnut", at=(.10, .06, z - .305), seg=16)
    a.hull((.30, .30, .14), (0, 0, z - .10)); a.done("boxes", ao=.05)
    b = Asset("SM_Bulb"); b.lathe([(0, -.112), (.010, -.1105), (.021, -.104), (.0285, -.092), (.030, -.080), (.0275, -.066), (.0205, -.052), (.0145, -.040), (.0135, -.030)], "Bulb", seg=32); b.done("hull", ao=0)


@asset
def Lamp():
    """The small lamp. Stands at the origin and can be knocked over."""
    a = Asset("SM_Lamp"); a.lathe([(0, 0), (.072, 0), (.076, .003), (.076, .012), (.070, .017), (.020, .022), (.0085, .030), (.0075, .20), (.0115, .206), (.0115, .245), (0, .245)], "ShadePaint", seg=48, rim=(1, 3))
    n = 96; R = lambda t: .112 - .030 * t; a.lathe([(R(0), .165), (R(.5), .245), (R(1), .325)], "LampLinen", seg=n, uv="wrap"); a.lathe([(R(1) - .0016, .325), (R(.5) - .0016, .245), (R(0) - .0016, .165)], "LampLinen", seg=n, uv="wrap")
    for t, q in ((0, .165), (1, .325)): a.tube([(R(t) * math.cos(6.283 * i / 48), R(t) * math.sin(6.283 * i / 48), q) for i in range(48)], .0021, "LinenRust", seg=8, closed=True)
    for k in range(3): c, s = math.cos(2.094 * k), math.sin(2.094 * k); a.tube([(.010 * c, .010 * s, .235), (R(.9) * c, R(.9) * s, .312)], .0012, "Steel", seg=6)
    a.hull((.15, .15, .018), (0, 0, .009)); a.hull((.02, .02, .2), (0, 0, .11)); a.hull((.155, .155, .16), (0, 0, .245)); a.done("boxes", ao=.04)


@asset
def Power():
    a = Asset("SM_BreakerBox"); R = (90, 0, 90)              # wall at x = 0, faces +x
    a.sheet(rr(.27, .36, .022, 8), [rr(.245, .335, .014, 8)], .085, "SteelPaint", at=(0, 0, 0), rot=R, bev=.002); a.span((0, -.13, -.17), (.006, .13, .17), "SteelPaint", bev=0)
    a.sheet(rr(.235, .325, .012, 6), [rr(.19, .05, .004, 4, 0, .06), rr(.05, .085, .006, 4, 0, -.075)], .004, "Plastic", at=(.040, 0, 0), rot=R, bev=.001)
    for i in range(9): a.box((.010, .016, .046), (.043, -.076 + i * .019, .060), "BlackSteel", bev=.0015); a.box((.012, .007, .014), (.052, -.076 + i * .019, .066), "Plastic", bev=.0015, rot=(0, -18, 0))
    a.hull((.05, .27, .36), (.025, 0, 0)); a.done("boxes")
    b = Asset("SM_BreakerHatch"); b.sheet(rr(.27, .36, .022, 8, .135, 0), [], .007, "SteelPaint", at=(0, 0, 0), rot=R, bev=.002)   # hinge at the origin, along +y
    b.tube([(.007, x, z) for x, z in rr(.215, .305, .02, 6, .135, 0)], .0022, "SteelPaint", seg=8, closed=True); b.lathe([(0, 0), (.009, 0), (.009, .005), (0, .005)], "Steel", at=(.006, .245, 0), rot=(0, 90, 0), seg=18); b.hull((.008, .27, .36), (.004, .135, 0)); b.done("boxes")
    c = Asset("SM_BreakerLever"); c.box((.022, .036, .020), (.010, 0, 0), "BlackSteel", bev=.003); c.box((.028, .030, .014), (.030, 0, .004), "RedPlastic", bev=.003, rot=(0, -12, 0)); c.done("hull")
    d = Asset("SM_Switch"); d.sheet(rr(.084, .084, .014, 8), [rr(.056, .056, .006, 5)], .009, "Plastic", rot=R, bev=.0018); d.span((0, -.028, -.028), (.003, .028, .028), "Dark", bev=0); d.done("hull")
    e = Asset("SM_Rocker"); e.box((.008, .054, .054), (.004, 0, 0), "Plastic", bev=.0016); e.box((.0006, .006, .006), (.0082, 0, .018), "Led", bev=0); e.done("hull")
    f = Asset("SM_Socket"); f.sheet(rr(.084, .084, .014, 8), [rr(.042, .042, .021, 10)], .009, "Plastic", rot=R, bev=.0018); f.lathe([(.021, .008), (.0195, -.004), (.0, -.004)], "Plastic", rot=(0, 90, 0), seg=32); [f.lathe([(.0026, 0), (0, 0)], "Dark", at=(-.0035, y, 0), rot=(0, 90, 0), seg=12) for y in (-.0095, .0095)]; f.done("hull")


# ================================================================ things to pick up. Origin at the bottom centre

@asset
def Mug():
    for name, mat in (("SM_MugBone", "CeramicBone"), ("SM_MugDark", "CeramicDark")):
        a = Asset(name); R = .041
        a.lathe([(0, .003), (.026, .003), (.0275, 0), (.030, 0), (.0335, .004), (.0385, .014), (R, .030), (R, .088), (R - .0006, .0925), (R - .002, .094), (R - .0038, .0925), (R - .0044, .088), (R - .0044, .030), (R - .009, .012), (.022, .0075), (0, .007)], mat, seg=48, rim=(2, 7, 8, 9))
        a.tube([(R - .003, 0, .076), (R + .016, 0, .078), (R + .030, 0, .060), (R + .026, 0, .036), (R + .010, 0, .023), (R - .003, 0, .024)], lambda t: .0046 + .0012 * abs(2 * t - 1), mat, seg=14, bend=.013)
        o = a.done("hull", ao=.03); SHARDS[name] = shatter(o, 9, seed=3)


@asset
def Tumbler():
    a = Asset("SM_Tumbler"); a.lathe([(0, 0), (.027, 0), (.030, .002), (.0315, .007), (.0365, .092), (.0360, .0935), (.0350, .092), (.0298, .014), (.026, .010), (0, .0095)], "Glass", seg=40, rim=(6,)); o = a.done("hull", ao=0); SHARDS["SM_Tumbler"] = shatter(o, 12, seed=5)


@asset
def Plate():
    a = Asset("SM_Plate"); a.lathe([(0, .0035), (.066, .0035), (.068, 0), (.072, 0), (.074, .004), (.090, .008), (.122, .019), (.1235, .0205), (.1225, .0218), (.090, .0118), (.074, .0078), (0, .0072)], "CeramicBone", seg=64, rim=(6, 7)); o = a.done("hull", ao=.03); SHARDS["SM_Plate"] = shatter(o, 10, seed=8)
    a = Asset("SM_Bowl"); a.lathe([(0, .004), (.032, .004), (.034, 0), (.039, 0), (.042, .006), (.060, .022), (.074, .048), (.0775, .062), (.0768, .0640), (.0748, .0635), (.071, .049), (.057, .0255), (.038, .0105), (0, .0088)], "CeramicDark", seg=56, rim=(7, 8)); o = a.done("hull", ao=.03); SHARDS["SM_Bowl"] = shatter(o, 9, seed=9)


@asset
def Bottle():
    a = Asset("SM_Bottle"); a.lathe([(0, .006), (.020, .004), (.029, 0), (.0325, .002), (.0335, .008), (.0335, .125), (.031, .145), (.020, .172), (.0145, .190), (.0135, .222), (.0150, .224), (.0150, .231), (.0130, .233)], "BottleGlass", seg=40)
    a.lathe([(.0338, .045), (.0338, .110)], "PrintMalt", seg=40, uv="wrap", offset=False); a.lathe([(.0152, .222), (.0160, .224), (.0152, .232), (.012, .2345), (0, .235)], "Copper", seg=21); o = a.done("hull", ao=0); SHARDS["SM_Bottle"] = shatter(o, 12, seed=12)


@asset
def Tins():
    a = Asset("SM_CoffeeTin"); a.lathe([(0, .002), (.045, .002), (.047, 0), (.0485, .001), (.0485, .004), (.047, .006)], "Steel", seg=48); a.lathe([(.047, .006), (.047, .128)], "PrintCoffee", seg=48, uv="wrap", offset=False); a.lathe([(.047, .128), (.0485, .130), (.0490, .131), (.0490, .146), (.0478, .148), (.043, .147), (.042, .1455), (0, .1455)], "Steel", seg=48, rim=(3,)); a.done("hull", ao=.03)
    a = Asset("SM_SaltJar"); a.lathe([(0, .003), (.030, .003), (.032, 0), (.036, 0), (.041, .006), (.043, .020), (.043, .080), (.040, .087), (.037, .089)], "CeramicBone", seg=44, rim=(2,)); a.lathe([(.0435, .028), (.0435, .064)], "PrintSalt", seg=44, uv="wrap", offset=False); a.lathe([(.037, .087), (.039, .089), (.039, .099), (.036, .102), (.012, .103), (.011, .112), (.008, .116), (0, .117)], "Walnut", seg=40, rim=(2,)); o = a.done("hull", ao=.03)


@asset
def Kettle():
    a = Asset("SM_Kettle"); a.lathe([(0, .002), (.078, .002), (.084, 0), (.089, .004), (.091, .012), (.090, .045), (.080, .085), (.058, .116), (.046, .124), (.044, .126)], "Stainless", seg=56, rim=(2,)); a.lathe([(.047, .124), (.047, .128), (.040, .134), (.012, .139), (.006, .141), (.006, .147), (.0115, .150), (.013, .157), (.0095, .164), (0, .166)], "Stainless", seg=40)
    a.tube([(.076, 0, .052), (.108, 0, .078), (.126, 0, .116)], lambda t: .0165 - .0075 * t, "Stainless", seg=20, bend=.02); a.tube([(-.054, 0, .112), (-.060, 0, .185), (.0, 0, .222), (.052, 0, .185), (.048, 0, .118)], .0052, "BlackSteel", seg=14, bend=.045); a.tube([(-.034, 0, .204), (0, 0, .2185), (.030, 0, .203)], .0105, "Walnut", seg=16, bend=.03); a.done("hull", ao=.04)


@asset
def Pan():
    a = Asset("SM_Pan"); a.lathe([(0, 0), (.098, 0), (.104, .003), (.122, .040), (.1228, .0425), (.1205, .0435), (.1180, .041), (.1005, .0065), (0, .0045)], "CastIron", seg=60, rim=(3, 4)); a.tube([(.116, 0, .034), (.150, 0, .044), (.290, 0, .056)], lambda t: .0088 + .0028 * t, "CastIron", seg=12, bend=.02); a.done("hull", ao=.04)


@asset
def Board():
    a = Asset("SM_Board"); a.sheet(rr(.38, .25, .028, 8), [rr(.028, .075, .014, 8, .155, 0)], .020, "WoodOiled", bev=.003, seg=3); a.done("hull")


@asset
def Soap():
    a = Asset("SM_Soap"); a.lathe([(0, 0), (.028, 0), (.031, .003), (.031, .115), (.028, .124), (.014, .130), (.013, .138), (0, .138)], "AmberGlass", seg=36, rim=()); a.lathe([(.0145, .134), (.0145, .150), (.005, .152), (.005, .172), (0, .172)], "BlackSteel", seg=24); a.tube([(-.008, 0, .172), (.034, 0, .172), (.036, 0, .160)], .0045, "BlackSteel", seg=12, bend=.008); a.done("hull", ao=0)


# ================================================================ outside

@asset
def Landing():
    """The stairwell side of the front door. Room space."""
    a = Asset("SM_Landing"); x0, x1, y0, y1, h = -2.2, -.2, 2.0, 5.3, 2.5
    a.span((x0, y0, -.2), (x1, y1, 0), "FloorConcrete", bev=0, offset=False); a.span((x0, y0, h), (x1, y1, h + .2), "Concrete", bev=0, offset=False); a.span((x0 - .2, y0 - .2, 0), (x0, y1 + .2, h), "Concrete", bev=0, offset=False); a.span((x0, y0 - .2, 0), (x1, y0, h), "Concrete", bev=0, offset=False); a.span((x0, y1, 0), (x1, y1 + .2, h), "Concrete", bev=0, offset=False); a.span((x1 - .0, 4.8, 0), (x1 + .02, y1, h), "Concrete", bev=0); a.span((x1 - .004, y0, 0), (x1, 3.15, h), "Concrete", bev=0, offset=False); a.span((x1 - .004, 4.25, 0), (x1, y1, h), "Concrete", bev=0, offset=False); a.span((x1 - .004, 3.15, 2.2), (x1, 4.25, h), "Concrete", bev=0, offset=False)
    a.box((.10, 1.24, .05), (-1.2, 3.7, h - .03), "SteelPaint", bev=.004); a.tube([(-1.2, 3.12, h - .075), (-1.2, 4.28, h - .075)], .013, "Tube", seg=14)
    for z in (.4, .0): pass
    for y in (2.35, 2.45, 2.56): a.tube([(-2.12, y, 0), (-2.12, y, h)], .03 if y < 2.5 else .018, "SteelPaint", seg=18)
    a.done("mesh", ao=0)


@asset
def City():
    """Halden from floor 31: city.py."""
    import city; city.build()


@asset
def Plant():
    """The one thing that is not ours: a CC0 scan (fetch_plant.py)."""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Plant/plant.gltf"); before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=src); new = [o for o in bpy.data.objects if o not in before]; parts = [o for o in new if o.type == "MESH"]
    b = kit.bmesh.new(); mats = []
    for o in parts:
        me = o.data.copy(); me.transform(o.matrix_world)
        for m in me.materials:
            n = "PlantPot" if "pot" in m.name.split("potted_plant_02")[-1] else "PlantLeaf"
            if n not in mats: mats.append(n)
        idx = [mats.index("PlantPot" if "pot" in m.name.split("potted_plant_02")[-1] else "PlantLeaf") for m in me.materials]
        for f in me.polygons: f.material_index = idx[f.material_index] if idx else 0
        b.from_mesh(me)
    for o in new: bpy.data.objects.remove(o)
    col = b.loops.layers.color.new("Col"); low = min(v.co.z for v in b.verts)
    kit.bmesh.ops.scale(b, vec=(.8, .8, .8), verts=b.verts); kit.bmesh.ops.translate(b, vec=(0, 0, -low * .8), verts=b.verts)
    for f in b.faces:
        for l in f.loops: l[col] = (0, 0, .5, 1)
    me = bpy.data.meshes.new("SM_Plant"); b.to_mesh(me); b.free(); [me.materials.append(bpy.data.materials.new(m)) for m in mats]
    o = bpy.data.objects.new("SM_Plant", me); bpy.context.collection.objects.link(o)
    d = o.modifiers.new("D", "DECIMATE"); d.ratio = .42
    kit.export(o, [((.24, .24, .24), kit.xf((0, 0, .12)))], "boxes"); print("  SM_Plant:", mats, [round(v, 2) for v in o.dimensions])


json.dump(SHARDS, open(SHARDS_FILE, "w"))

# ================================================================ the room
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "room.py")).read(), "room.py", "exec"))
json.dump(kit.PLACED, open(os.path.join(OUT, "room.json"), "w"), indent=0)
print("placed", len(kit.PLACED))
