"""Builds the basement ("Hide") and says where everything goes.

  blender -b --factory-startup --python-exit-code 1 -P Art/Hide/build_hide.py -- Saved/HideFbx [asset names to rebuild]

Room: x 0..8, y 0..6, 2.7 m high. Door in the wall x = 8, high window in the wall y = 0. Placement is in room.py.
"""
import bpy, bmesh, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from hidekit import *
import hidekit as hk, kit

args = sys.argv[sys.argv.index("--") + 1:]
kit.OUT = OUT = os.path.abspath(args[0]); ONLY = set(args[1:]); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rnd = random.Random(5)
L, W, H = 8.0, 6.0, 2.70
DOOR, WIN = (2.5, 0, 3.5, 2.05), (2.6, 1.95, 4.2, 2.5)         # along the wall from, floor from, along to, up to


JOBS = []
def asset(fn): JOBS.append(fn); return fn                       # built at the end of this file, unless only others were asked for


# ---- printed things share one sheet, Textures/T_HideLabel_D.png, see make_labels.py: x, y, w, h in its 2048 pixels
from labels import REG
def ruv(reg, u, v): x, y, w, h = REG[reg]; e = .002; return ((x + w * mix(e, 1 - e, u)) / 2048, 1 - (y + h * mix(e, 1 - e, 1 - v)) / 2048)
def flatlabel(a, reg, w, h, at=(0, 0, 0), rot=(0, 0, 0), m=None, n=(6, 6), bend=None, t=0, back=None, mat="HideLabel"):
    """A printed piece in XY, facing +z. bend(x, y) -> z. t: a back side that far below, in slot `back`."""
    M = (m or Matrix()) @ xf(at, rot); fn = bend or (lambda x, y: 0)
    for s, sl in ((1, mat), (-1, back or mat)):
        if s < 0 and not t: continue
        b = bmesh.new(); luv = b.loops.layers.uv.new("UV")
        P = [[b.verts.new((w * (i / n[0] - .5), h * (j / n[1] - .5), fn(w * (i / n[0] - .5), h * (j / n[1] - .5)) - (t if s < 0 else 0))) for i in range(n[0] + 1)] for j in range(n[1] + 1)]
        for j in range(n[1]):
            for i in range(n[0]):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q if s > 0 else q[::-1]; f = b.faces.new([P[y][x] for x, y in q])
                for l, (x, y) in zip(f.loops, q): l[luv].uv = ruv(reg, x / n[0], y / n[1]) if sl == mat else (w * x / n[0], h * y / n[1])
        a.add(b, sl, M, uv="kept", offset=False)
def rndlabel(a, reg, r, z0, z1, at=(0, 0, 0), rot=(0, 0, 0), seg=48, turn=0.0, span=1.0, warp=None, rows=6, mat="HideLabel"):
    """A label round a can: reads left to right from outside."""
    b = bmesh.new(); luv = b.loops.layers.uv.new("UV")
    P = [[b.verts.new((r * math.cos(turn + 2 * PI * span * i / seg), r * math.sin(turn + 2 * PI * span * i / seg), mix(z0, z1, j / rows))) for i in range(seg + 1)] for j in range(rows + 1)]
    for j in range(rows):
        for i in range(seg):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; f = b.faces.new([P[y][x] for x, y in q])
            for l, (x, y) in zip(f.loops, q): l[luv].uv = ruv(reg, x / seg, y / rows)
    a.add(b, mat, xf(at, rot), uv="kept", offset=False, warp=warp)


# ================================================================ the shell

def streak(p, u, seed=0):      # water that has run down from the top
    return max(0, ns((u * 5, seed, p.z * .35), 1, 3)) * ss(.6, 2.6, p.z)
def wallpaint(along, seed, extra=None):
    def f(p, n, r, g, slot):
        u = p[along]; r0 = r
        damp = ss(.75, 0, p.z + .35 * ns((u * 1.7, seed, 0), 1, 3)); g = max(g, .55 * damp + 1.3 * streak(p, u, seed) + .5 * ss(2.45, 2.7, p.z))
        if slot == "HidePaint": r = max(r0 * .4, ss(.05, .55, ns((u * 1.3, p.z * 1.6, seed), 1, 4)) * .85, .8 * damp * ss(0, .4, ns((u * 3, p.z * 3, seed + 4), 1, 3)))
        if extra: r, g = extra(p, r, g)
        return r, g
    return f
def wallslot(u, v, d): return "HideRubble" if d < -.0075 else "HidePaint" if v < 1.2 else "SkirtPaint" if v < 1.228 else "HideStain"
def relief(seed, holes=(), hollows=()):
    def f(u, v):
        e = min([1.0] + [max(abs(u - (h[0] + h[2]) / 2) - (h[2] - h[0]) / 2, abs(v - (h[1] + h[3]) / 2) - (h[3] - h[1]) / 2) for h in holes]) if holes else 1
        d = (.006 * ns((u * .8, v * .8, seed), 1, 2) + .0022 * ns((u * 5, v * 5, seed), 1, 2)) * ss(.0, .25, e)
        return d + sum(h(u, v) for h in hollows)
    return f
def rebars(a, o, U, Z, N, u0, v0, r, d, seed, n=(2, 2)):
    """Two layers of rusty bar showing in a hollow, with ties where they cross."""
    o, U, Z, N = V(o), V(U), V(Z), V(N); q = random.Random(seed); P = lambda u, v, w: o + U * u + Z * v + N * w
    us = [u0 + (i - (n[0] - 1) / 2) * .15 + q.uniform(-.02, .02) for i in range(n[0])]; vs = [v0 + (i - (n[1] - 1) / 2) * .15 + q.uniform(-.02, .02) for i in range(n[1])]
    rib = lambda t: .0058 + .0007 * (math.sin(t * 190) > .3)
    for u in us: a.tube([P(u + .004 * ns((u, i * .7, seed), 1, 2), v0 - r * 1.3 + r * 2.6 * i / 90, -d * .55) for i in range(91)], rib, "HideRust", seg=8)
    for v in vs: a.tube([P(u0 - r * 1.3 + r * 2.6 * i / 90, v + .004 * ns((v, i * .7, seed), 1, 2), -d * .55 + .0115) for i in range(91)], rib, "HideRust", seg=8)
    for u in us:
        for v in vs: a.tube([P(u + .011 * math.cos(t), v + .011 * math.sin(t), -d * .55 + .006 + .006 * math.sin(2 * t)) for t in [i * PI / 5 for i in range(10)]], .0011, "HideRust", seg=5, closed=True)
def ties(a, o, U, Z, N, LL, HH, holes, seed):
    """Plugged holes of the form ties."""
    o, U, Z, N = V(o), V(U), V(Z), V(N); q = random.Random(seed)
    R = Matrix((U, Z, N)).transposed().to_4x4()
    for i in range(int(LL / 1.2) + 1):
        for v in (.42, 1.42, 2.36):
            u = .5 + i * 1.2
            if u > LL - .1 or any(h[0] - .1 < u < h[2] + .1 and h[1] - .1 < v < h[3] + .1 for h in holes) or q.random() < .45: continue
            a.add(_lathe([(0, .001), (.011, .0015), (.0155, .0035), (.0185, .003), (.022, -.004)], 14), "HideRubble", Matrix.Translation(o + U * u + Z * v + N * .002) @ R)
def _lathe(prof, seg):
    b = bmesh.new(); R = [[b.verts.new((r * math.cos(2 * PI * i / seg), r * math.sin(2 * PI * i / seg), z)) for i in range(seg)] if r > 0 else [b.verts.new((0, 0, z))] for r, z in prof]
    for A_, B_ in zip(R, R[1:]):
        for i in range(seg): q = [A_[0], B_[i], B_[(i + 1) % seg]] if len(A_) == 1 else [A_[i], B_[i], B_[(i + 1) % seg], A_[(i + 1) % seg]]; b.faces.new(q)
    b.normal_update()
    if sum(f.normal.z for f in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    return b
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
fz = lambda c, r, s=.011: (c - r * 1.5, c + r * 1.5, s)


@asset
def WallSouth():                                                # the window wall, y = 0
    a = A("SM_HideWallS"); s = [(5.95, 1.62, .20, .034, 3)]
    wall(a, (0, 0, 0), X, L, H, Y, relief(1, [WIN], [spall(*q) for q in s]), wallslot, [WIN], fine_u=[fz(q[0], q[2]) for q in s], fine_v=[fz(q[1], q[2]) for q in s], rows=(1.2, 1.228), ou=.3)
    for u, v, r, d, k in s: rebars(a, (0, 0, 0), X, Z, Y, u, v, r, d, k)
    ties(a, (0, 0, 0), X, Z, Y, L, H, [WIN, (5.6, 1.2, 6.3, 2)], 1)
    a.sheet(rect(-.3, -.2, L + .15, H + .2), [rect(*WIN)], .25, "HideStain", at=(0, -.05, 0), rot=(90, 0, 0), bev=0, offset=False)
    x1, z1, x2, z2 = WIN; a.sheet(rect(x1 - .12, z1 - .12, x2 + .12, z2 + .12), [rect(*WIN)], .06, "HideStain", at=(0, -.0015, 0), rot=(90, 0, 0), bev=0, offset=False)
    # The sill is cement laid by hand, sloping into the room; years of rain have come in over it.
    a.add(_slab(1.62, .30, .03, 40, 10), "Fracture", xf((3.4, -.145, 1.948), (-7, 0, 0)), warp=wobble(.004, 8))
    def under(p, r, g):
        q = ss(.95, .55, abs(p.x - 3.4)) * ss(1.97, 1.9, p.z); return r, max(g, q * (.45 + .9 * max(0, ns((p.x * 9, 2, p.z * .5), 1, 3))))
    a.done("mesh", ao=0, paint=wallpaint(0, 1, under))
def _slab(w, d, t, nx, ny):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((w, d, t, 1)))
    for ax, n, s in ((0, nx, w), (1, ny, d)):
        for i in range(1, n):
            p = [0, 0, 0]; q = [0, 0, 0]; p[ax] = -s / 2 + s * i / n; q[ax] = 1; bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=q, dist=1e-6)
    return b


@asset
def WallNorth():                                                # shelf, table and map, y = 6
    a = A("SM_HideWallN"); s = [(7.45, 2.18, .17, .034, 5), (.75, 1.85, .23, .036, 6)]
    wall(a, (0, W, 0), X, L, H, (0, -1, 0), relief(2, (), [spall(*q) for q in s]), wallslot, fine_u=[fz(q[0], q[2]) for q in s], fine_v=[fz(q[1], q[2]) for q in s], rows=(1.2, 1.228), ou=1.7)
    for u, v, r, d, k in s: rebars(a, (0, W, 0), X, Z, (0, -1, 0), u, v, r, d, k)
    ties(a, (0, W, 0), X, Z, (0, -1, 0), L, H, [(5.3, .9, 7.1, 2.2), (.4, 1.5, 1.1, 2.2), (7.1, 1.9, 7.8, 2.5)], 2)
    a.span((-.3, W + .05, -.2), (L + .15, W + .30, H + .2), "HideStain", bev=0, offset=False)
    a.done("mesh", ao=0, paint=wallpaint(0, 2))


@asset
def WallWest():                                                 # behind the beds, x = 0
    a = A("SM_HideWallW"); s = [(2.72, .62, .21, .034, 7)]
    wall(a, (0, 0, 0), Y, W, H, X, relief(3, (), [spall(*q) for q in s]), wallslot, fine_u=[fz(q[0], q[2]) for q in s], fine_v=[fz(q[1], q[2]) for q in s], rows=(1.2, 1.228), ou=2.6)
    for u, v, r, d, k in s: rebars(a, (0, 0, 0), Y, Z, X, u, v, r, d, k)
    ties(a, (0, 0, 0), Y, Z, X, W, H, [(2.4, .2, 3.05, 1)], 3)
    a.span((-.30, -.3, -.2), (-.05, W + .3, H + .2), "HideStain", bev=0, offset=False, grain="y"); a.done("mesh", ao=0, paint=wallpaint(1, 3))


@asset
def WallEast():                                                 # the door wall, x = 8. Only 15 cm thick: the stairwell begins behind it
    a = A("SM_HideWallE"); s = [(1.15, 1.75, .16, .034, 9)]
    wall(a, (L, 0, 0), Y, W, H, (-1, 0, 0), relief(4, [DOOR], [spall(*q) for q in s]), wallslot, [DOOR], fine_u=[fz(q[0], q[2]) for q in s], fine_v=[fz(q[1], q[2]) for q in s], rows=(1.2, 1.228), ou=.9)
    for u, v, r, d, k in s: rebars(a, (L, 0, 0), Y, Z, (-1, 0, 0), u, v, r, d, k)
    ties(a, (L, 0, 0), Y, Z, (-1, 0, 0), W, H, [DOOR, (.8, 1.4, 1.5, 2.1)], 4)
    R = (90, 0, 90); y1, z1, y2, z2 = DOOR; n = lambda p: [(-p, -.2), (y1, -.2), (y1, z2), (y2, z2), (y2, -.2), (W + p, -.2), (W + p, H + .2), (-p, H + .2)]
    a.sheet(n(.3), [], .10, "HideStain", at=(L + .05, 0, 0), rot=R, bev=0, offset=False)
    a.sheet([(y1 - .12, 0), (y1, 0), (y1, z2), (y2, z2), (y2, 0), (y2 + .12, 0), (y2 + .12, z2 + .12), (y1 - .12, z2 + .12)], [], .06, "HideStain", at=(L + .0015, 0, 0), rot=R, bev=0, offset=False)
    def hands(p, r, g): return max(r, .75 * ss(.3, .05, abs(p.y - 3.62)) * ss(.45, .1, abs(p.z - 1.05))), max(g, .5 * ss(.4, .05, abs(p.y - 3.65)) * ss(.5, .1, abs(p.z - 1.1)))
    a.done("mesh", ao=0, paint=wallpaint(1, 4, hands))


@asset
def Ceiling():
    a = A("SM_HideCeiling"); s = [(5.75, 1.5, .28, .034, 11), (2.05, 4.45, .20, .034, 12)]
    wall(a, (0, 0, H), X, L, W, (0, 0, -1), relief(5, (), [spall(*q) for q in s]), lambda u, v, d: "HideRubble" if d < -.0075 else "Concrete", step=.06, fine_u=[fz(q[0], q[2]) for q in s], fine_v=[fz(q[1], q[2]) for q in s])
    for u, v, r, d, k in s: rebars(a, (0, 0, H), X, Y, (0, 0, -1), u, v, r, d, k, (3, 3))
    a.span((-.3, -.3, H + .05), (L + .15, W + .3, H + .3), "Concrete", bev=0)
    def leak(p, n, r, g, slot):
        return r, max(g, ss(1.0, .2, math.hypot(p.x - 5.75, p.y - 1.5) + .4 * ns(p, 2, 3)) * .9, ss(.8, .1, math.hypot(p.x - 2.05, p.y - 4.45) + .4 * ns(p, 2, 3)) * .9, .5 * max(0, ns(p, .9, 3)))
    a.done("mesh", ao=0, paint=leak)


def chipped(c, hw, amp, seed, axes=(0, 1)):
    """Knocks the corners off a square section: hw half widths round c."""
    i, j = axes
    def f(p):
        p = V(p); x, y = p[i] - c[0], p[j] - c[1]; ex, ey = hw[0] - abs(x), hw[1] - abs(y); k = 3 - i - j
        t = ss(.055, 0, ex + ey) * max(0, ns((p[k] * 4.2, (x > 0) * 3 + (y > 0) * 7, seed), 1, 3) - .05); b = ss(.02, 0, max(ex, ey)) * max(0, ns((p[k] * 22, x * 9, y * 9 + seed), 1, 2)) * .12
        p[i] -= math.copysign(amp * (t + b), x); p[j] -= math.copysign(amp * (t + b), y)
        return p + V((ns(p, 2, 2, seed), ns(p, 2, 2, seed + 3), ns(p, 2, 2, seed + 5))) * .0018
    return f
LINE_END = (4.74, .045, 2.30)                               # where the clothes line meets the window wall
GEN = ((5.85, .48, 0), 0)                                    # the generator
LEVELS = (.12, .55, .98, 1.40, 1.80)                        # tops of the shelf boards
PX, PY, PW, BEAM = 4.2, 3.4, .32, 2.43
@asset
def Pillar():
    a = A("SM_HidePillar"); h = PW / 2; kw = dict(bev=.010, seg=2, sub=(.016, .016, .022), grain="x", warp=chipped((0, 0), (h, h), .050, 4))
    a.box((PW, PW, 1.2), (0, 0, .6), "HidePaint", **kw); a.box((PW, PW, BEAM - 1.2 + .02), (0, 0, 1.2 + (BEAM - 1.18) / 2), "HideStain", **kw)
    a.box((PW + .002, PW + .002, .028), (0, 0, 1.214), "SkirtPaint", bev=.008, seg=1, sub=(.016, .016, None), warp=chipped((0, 0), (h, h), .052, 4))
    for s in (-1, 1): a.tube([(s * .125, -.137 + .003 * ns((i, s, 0)), i * .06) for i in range(13)], .0065, "HideRust", seg=8)
    # A hook somebody drove in, and the eye for the clothes line.
    for x, y, z, yaw in ((-.161, .02, 1.72, 180), (0.02, -.161, 2.12, -90)):
        a.tube([(-.02, 0, 0), (.035, 0, 0), (.050, 0, .012), (.048, 0, .030)], .0038, "HideRust", at=(x, y, z), rot=(0, 0, yaw), bend=.012, seg=10)
    a.hull((PW, PW, BEAM), (0, 0, BEAM / 2))
    def f(p, n, r, g, slot):
        raw = ss(.0, .006, max(abs(p.x), abs(p.y)) * 0 + (h * 2 - .012 - abs(p.x) - abs(p.y)) * 0) ; corner = ss(.05, .0, (h - abs(p.x)) + (h - abs(p.y)))
        r = max(corner * (.75 + .5 * ns(p, 6, 2)), .75 * ss(.1, .6, ns(p, 2.4, 3)) if slot == "HidePaint" else 0); return r, max(g, .6 * ss(.35, 0, p.z), .4 * ss(.3, 0, abs(p.z - 1.45)) * ss(-.1, .3, ns(p, 4, 2)))
    a.done("boxes", ao=0, paint=f)


@asset
def Beam():
    a = A("SM_HideBeam"); a.box((L + .1, .30, H - BEAM + .04), (L / 2, PY, BEAM + (H - BEAM + .04) / 2), "Concrete", bev=.012, sub=(.04, .03, .03), warp=chipped((PY, BEAM + .155), (.15, .155), .05, 8, (1, 2)))
    a.done("mesh", ao=0, paint=lambda p, n, r, g, s: (.9 * ss(.05, 0, p.z - BEAM) * ss(.1, .15, abs(p.y - PY)), max(g, .7 * max(0, ns(p, 1.2, 3)))))


DRAIN = (3.05, 3.0)
@asset
def Floor():
    a = A("SM_HideFloor"); dx, dy = DRAIN; hole = (dx - .13, dy - .13, dx + .13, dy + .13)
    def d(u, v): q = math.hypot(u - dx, v - dy); return -.004 * ss(.9, .2, q) + (.0015 * ns((u * 2, v * 2, 0), 1, 3) - .0015) * ss(.1, .4, q)
    wall(a, (0, 0, 0), X, L + .0, W, Z, d, lambda u, v, d_: "HideFloor", [hole], step=.05, flip=True)
    a.span((-.2, -.2, -.3), (L, W + .2, -.16), "HideFloor", bev=0)
    a.sheet(rect(dx - .22, dy - .22, dx + .22, dy + .22), [rect(*hole)], .16, "HideFloor", at=(0, 0, -.1655), bev=0)
    def wet(p, n, r, g, slot):
        q = math.hypot((p.x - dx) * .8, p.y - dy); tail = ss(.5, .0, abs(p.y - dy - .25 * ns((p.x * .8, 1, 0), 1, 2) * 2)) * ss(5.6, 5.0, p.x) * ss(dx - .2, dx + .6, p.x)
        pool = max(ss(.85, .15, q + .45 * ns(p, 2.2, 3)), .8 * tail * ss(-.1, .4, ns(p, 1.6, 3)), .9 * ss(1.0, .3, math.hypot(p.x - 5.75, p.y - 1.5) + .5 * ns(p, 1.9, 3)))
        e = min(p.x, p.y, L - p.x, W - p.y, max(abs(p.x - PX), abs(p.y - PY)) - .16); edge = ss(.32, 0, e + .12 * ns(p, 4, 2))
        return pool, max(edge * .85, .55 * max(0, ns(p, .9, 4)), .5 * pool)
    a.done("mesh", ao=0, paint=wet)


@asset
def Drain():
    a = A("SM_HideDrain"); s = .256                               # origin at the floor, let in
    a.sheet(rr(s, s, .006, 3), [rr(s - .034, s - .034, .004, 3)], .012, "HideRust", at=(0, 0, -.016), bev=.002, sub=(.03, .03, None), warp=wobble(.0007, 30))
    for i in range(9): a.box((.0095, s - .03, .009), (-.092 + i * .023, 0, -.0085), "HideRust", bev=.002, sub=(None, .03, None), warp=wobble(.0007, 30, i))
    a.box((s - .03, .011, .007), (0, 0, -.0105), "HideRust", bev=.0015)
    a.lathe([(.10, -.02), (.085, -.10), (.055, -.15), (.055, -.165)], "CastIron", seg=32, inside=True); a.lathe([(0, -.142), (.07, -.142)], "HideScum", seg=24)
    for x, y, t in ((.04, .07, 30), (-.07, -.03, 100), (.0, -.09, 170)): a.tube(catmull([(x + .05 * i * math.cos(t), y + .05 * i * math.sin(t), -.0045 + .002 * (i % 2)) for i in range(3)], 4), .0011, "Dark", seg=5)
    a.done("mesh", ao=.04)


@asset
def Window():
    a = A("SM_HideWindow"); x1, z1, x2, z2 = WIN; cx, cz, y = (x1 + x2) / 2, (z1 + z2) / 2, -.20; w, h = x2 - x1, z2 - z1; R = (90, 0, 0)
    pane = [rr(.488, h - .088, .004, 2, (i - 1) * .512, 0) for i in range(3)]
    a.sheet(rr(w + .02, h + .02, .002, 2), pane, .035, "HideRustPaint", at=(cx, y + .018, cz), rot=R, bev=.002, sub=(.05, None, None), warp=wobble(.0008, 20))
    for i in range(3):
        px = cx + (i - 1) * .512
        if i == 1:                                              # cracked across, held by tape
            q = rr(.492, h - .08, .003, 2); cut = [(-.10, -h / 2 + .04), (-.02, -.03), (.06, .05), (.17, h / 2 - .04)]
            a.sheet([(-.246, -h / 2 + .04)] + cut + [(-.246, h / 2 - .04)], [], .005, "HideFrost", at=(px, y, cz), rot=(91, 0, 0), bev=0, offset=False)
            a.sheet([(x + .003, z) for x, z in cut] + [(.246, h / 2 - .04), (.246, -h / 2 + .04)], [], .005, "HideFrost", at=(px, y + .002, cz), rot=(89, .4, 0), bev=0, offset=False)
            strap(a, [(px - .09, y + .006, cz - .12), (px + .02, y + .007, cz), (px + .15, y + .006, cz + .13)], .045, .0006, "HideTape", side=(.7, 0, -.7), n=6, wave=.0015)
        else: a.sheet(rr(.492, h - .08, .003, 2), [], .005, "HideFrost", at=(px, y, cz), rot=R, bev=0, offset=False)
    a.tube([(cx + .512 + .02, y + .02, cz - h / 2 + .05), (cx + .512 + .02, y + .05, cz - h / 2 + .055), (cx + .512 + .09, y + .055, cz - h / 2 + .055)], .006, "HideRustPaint", bend=.012)
    # Grime lies along the bottom of the panes and in the reveal.
    for k in range(60):
        x = rnd.uniform(x1 + .02, x2 - .02); r = rnd.uniform(.003, .012); a.lathe([(0, r * .5), (r * .7, r * .35), (r, 0)], "Fracture", (x, rnd.uniform(-.17, -.03), z1 + .016 + .02 * ss(0, -.2, -.1)), (rnd.uniform(-20, 20), rnd.uniform(-20, 20), 0), 6, warp=wobble(r * .4, 120, k))
    a.done("mesh", ao=.03, paint=lambda p, n, r, g, s: (r, max(g, ss(z1 + .22, z1 + .04, p.z) * .9, .6 * max(0, ns(p, 9, 3)))))


@asset
def Boards():
    """Nailed over the middle of the window from inside, whatever wood there was."""
    a = A("SM_HideBoards")
    for i, (x, w, l, t, z, mat, rx) in enumerate(((3.31, .175, .78, .022, 2.205, "HideBoard", 1.5), (3.51, .190, .70, .020, 2.23, "HideBoardPale", -2.2), (3.705, .168, .82, .024, 2.19, "HideBoard", .8))):
        board(a, (l, w, t), (x, .011 + .002 * i, z), (90, 0, 0), mat, m=None, warp=None) if False else board(a, (l, w, t), m=Matrix.Translation((x, t / 2 + .003, z)) @ Matrix.Rotation(math.radians(rx), 4, "Y") @ Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))), mat=mat)
        for s in (-1, 1):
            for k in (-.045, .04): nail(a, (x + k + .01 * i * .3, t + .004, z + s * (l / 2 - .045)), (-90, 0, 0))
    M = Matrix.Translation((3.06, .052, 2.43)) @ Matrix.Rotation(math.radians(7), 4, "Y") @ xf((0, 0, 0), (90, 0, 0)); board(a, (1.28, .14, .022), m=M)
    for s in (-1, 1): p = M @ V((s * .585, .02, 0)); nail(a, (p.x, .0645, p.z), (-90, 0, 0)); p = M @ V((s * .57, -.03, 0)); nail(a, (p.x, .0645, p.z), (-90, 0, 0))
    a.done("mesh", ao=.06)


HX, HY = 7.985, 2.5 + .032                                      # the hinge pin, in the room
@asset
def DoorFrame():
    """Steel angle set in the opening. Room space."""
    a = A("SM_HideDoorFrame"); y1, _, y2, z2 = DOOR; R = (90, 0, 90); ring = lambda g, f=0: [(y1 + g, f), (y1 + g, z2 - g), (y2 - g, z2 - g), (y2 - g, f)]
    band = lambda o, i: o + i[::-1]
    a.sheet(band(ring(-.055), ring(.018)), [], .006, "HideRustPaint", at=(L - .010, 0, 0), rot=R, bev=.0015, sub=(.08, .08, None), warp=wobble(.0012, 5))
    a.sheet(band(ring(-.002), ring(.004)), [], .150, "HideRustPaint", at=(L - .006, 0, 0), rot=R, bev=0)
    a.sheet(band(ring(.002), ring(.034)), [], .028, "HideRustPaint", at=(L + .045, 0, 0), rot=R, bev=.002)
    a.span((L - .03, y1 + .002, -.004), (L + .15, y2 - .002, .010), "Steel", bev=.003, sub=(None, .06, None), warp=wobble(.0012, 8))
    for z in (.28, 1.02, 1.76): a.lathe([(0, 0), (.0095, 0), (.0095, .052), (0, .052)], "HideRust", at=(HX, HY, z - .054), seg=14); a.box((.020, .030, .050), (HX + .002, HY - .020, z - .028), "HideRust", bev=.003)
    # Keeps for the three bolts, welded on by hand.
    for z in (.48, 1.12, 1.72): a.box((.030, .060, .060), (L - .022, y2 + .012, z), "HideRust", bev=.003); a.lathe([(0, 0), (.011, 0)], "Dark", at=(L - .022, y2 - .0185, z), rot=(90, 0, 0), seg=14)
    for z in (.2, .8, 1.4, 1.95):
        for y in (y1 - .035, y2 + .035): a.bolt((L - .0105, y, z), (0, -90, 0), .007, "HideRust")
    a.done("mesh", ao=.05)


@asset
def Door():
    """The hinge pin is the origin, the leaf lies along +x, the room is at +y. Placed with yaw 90; +100 more opens it into the room."""
    a = A("SM_HideDoor"); w, h, t, z0 = .925, 2.005, .042, .014; x0 = .008; cx = x0 + w / 2; y0 = -.024; face = y0 + t / 2    # leaf from y0 - t/2 to face
    dn = dents(((.45, face, .42), .22, (0, -.010, 0)), ((.68, face, .30), .10, (0, -.008, 0)), ((.25, face, 1.5), .16, (0, -.004, 0)))
    a.box((w, t, h), (cx, y0, z0 + h / 2), "HideDoorPaint", bev=.004, seg=2, sub=(.03, None, .03), grain="z", warp=dn)
    for s in (-1, 1):                                           # a welded frame of angle iron and one cross rail, on both faces
        f = y0 + s * (t / 2 + .0025); k = dict(bev=.0015, sub=(.06, None, .06), warp=wobble(.0007, 12, s))
        for x in (x0 + .025, x0 + w - .025): a.box((.05, .006, h - .004), (x, f, z0 + h / 2), "HideDoorPaint", grain="z", **k)
        for z in (z0 + .03, 1.0, z0 + h - .03): a.box((w - .1, .0055, .055), (cx, f, z), "HideDoorPaint", **k)
        for x in (x0 + .025, x0 + w - .025):
            for i in range(10): a.lathe([(0, .0035), (.004, .0032), (.0068, .0016), (.0075, 0)], "HideDoorPaint", at=(x, f + s * .0028, .12 + i * .2), rot=(-90 * s, 0, 0), seg=12, rim=(0, 1))
    f = face + .0055
    # Three bolts from a farm gate: two were never enough.
    for z, mat in ((.48, "HideRust"), (1.12, "Steel"), (1.72, "HideRust")):
        a.box((.20, .005, .062), (w - .135, f + .0025, z), mat, bev=.0012)
        for x in (w - .20, w - .07): a.sheet([(-.030, 0), (-.030, .003), (-.014, .003), (-.0135, .019), (-.006, .026), (.006, .026), (.0135, .019), (.014, .003), (.030, .003), (.030, 0), (.0115, 0), (.0115, .016), (.005, .0225), (-.005, .0225), (-.0115, .016), (-.0115, 0)], [], .026, mat, at=(x - .013, f + .005, z), rot=(90, 0, 90), bev=.0008)
        a.tube([(w - .27, f + .015, z), (w + .022, f + .015, z)], .0092, "Steel", seg=16)
        a.tube([(w - .145, f + .015, z), (w - .145, f + .052, z - .008), (w - .145, f + .058, z - .030)], .0055, "Steel", seg=12, bend=.012)
        for x in (w - .222, w - .048):
            for s in (-1, 1): a.bolt((x, f + .005, z + s * .022), (-90, 0, 0), .0045, mat)
    # Lever and lock plate.
    lx = w - .062; a.sheet(rr(.046, .21, .008, 4), [], .004, "Steel", at=(lx, f + .004, .90), rot=(90, 0, 0), bev=.001)
    a.lathe([(0, 0), (.011, 0), (.011, .028), (0, .028)], "Steel", at=(lx, f + .003, .95), rot=(-90, 0, 0), seg=18); a.tube([(lx, f + .004, .95), (lx, f + .050, .95), (lx - .115, f + .052, .942)], .0082, "Steel", seg=14, bend=.018)
    a.sheet(rr(.007, .02, .0034, 4), [], .0006, "Dark", at=(lx, f + .0047, .855), rot=(90, 0, 0), bev=0)
    # A spy hole with its own lid, at eye height.
    a.lathe([(0, 0), (.023, 0), (.023, .004), (.015, .006), (.012, .004), (0, .0038)], "Steel", at=(cx, face, 1.56), rot=(-90, 0, 0), seg=26); a.sheet(rr(.030, .042, .013, 6), [], .002, "HideRust", at=(cx + .016, face + .009, 1.553), rot=(90, 24, 0), bev=.0006)
    # An old blanket strip nailed along the foot, against light and cold.
    strap(a, [(x0 + .02 + i * .11, face + .010 + .003 * math.sin(i * 2.1), .040) for i in range(9)], .072, .006, "HideWool", side=(0, .25, 1), n=5, wave=.006)
    for i in range(6): nail(a, (x0 + .06 + i * .16, face + .016, .066), (-90, 0, 0), .0045)
    for z in (.28, 1.02, 1.76):
        a.lathe([(0, 0), (.0095, 0), (.0095, .052), (.006, .055), (0, .055)], "HideRust", at=(0, 0, z), seg=14); a.box((.055, .005, .050), (.030, face + .0035, z + .026), "HideRust", bev=.0012); a.box((.012, .022, .046), (.005, -.004, z + .026), "HideRust", bev=.002)
    flatlabel(a, "rota", .150, .205, (cx - .20, face + .0012, 1.46), (90, 0, 178), n=(8, 10), bend=lambda x, y: .001 + .010 * max(0, -y / .1 - .45) ** 2 + .0006 * ns((x * 30, y * 30, 2)), t=.0004, back="HidePaper")
    strap(a, [(cx - .235, face + .003, 1.562), (cx - .165, face + .003, 1.560)], .020, .0005, "HideTape", side=(0, 0, 1), n=4)
    a.hull((w, t + .02, h), (cx, y0, z0 + h / 2)); a.done("boxes", ao=.05, paint=lambda p, n, r, g, s: (max(r, .8 * ss(.32, .05, math.hypot(p.x - .86, (p.z - 1.0) * .55)) * ss(-.3, .3, ns(p, 14, 2)) if s == "HideDoorPaint" else 0), max(g, .7 * ss(.4, 0, p.z))))


@asset
def Pipes():
    """Everything under the ceiling. Room space. The run over the window side passes below the beam."""
    a = A("SM_HidePipes")
    def collar(p, d, r, mat="CastIron"):
        rot = (0, 90, 0) if abs(d[0]) > .5 else (-90, 0, 0) if abs(d[1]) > .5 else (0, 0, 0)
        a.lathe([(r, -.035), (r + .012, -.033), (r + .015, -.020), (r + .015, .022), (r + .006, .030), (r, .032)], mat, p, rot, 28, rim=(1, 3))
    def clamp(p, d, r, up):
        rot = 0 if abs(d[0]) > .5 else 90
        M = xf(p, (0, 0, rot)); a.add(_band(r + .0015, .026, .0022), "HideRust", M @ xf((0, 0, 0), (0, 90, 0))); a.tube([M @ V((0, 0, r)), M @ V((0, 0, up))], .0045, "HideRust", seg=8)
        a.box((.030, .05, .004), M @ V((0, 0, up)), "HideRust", bev=.001)
    # Soil pipe: cast iron, cracked paint, falls a little toward the corner.
    y, z = W - .19, 2.52
    a.tube([(L + .02, y, z + .05), (.30, y, z), (.30, y, -.02)], .052, "HidePipePaint", seg=28, bend=.13, sub=None, warp=wobble(.0012, 6))
    for x in (7.3, 5.2, 3.1, 1.1): collar((x, y, z + .05 * x / 8), X, .052)
    for q in (1.75, .25): collar((.30, y, q), Z, .052)
    for x in (6.6, 4.4, 2.0): clamp((x, y, z + .05 * x / 8), X, .053, H - z - .05 * x / 8)
    # Heating pair: one still has its lagging, the other lost it.
    for k, (py, pz) in enumerate(((W - .42, 2.585), (W - .54, 2.585))):
        a.tube([(L, py, pz), (.04, py, pz)], .021, "HidePipePaint", seg=18)
        for x in (7.0, 5.6, 4.2, 2.8, 1.4): clamp((x, py, pz), X, .0215, H - pz)
    def lag(x0, x1, py, pz, seed):
        n = int((x1 - x0) / .012); P = [(x0 + (x1 - x0) * i / n, py, pz - .004) for i in range(n + 1)]
        a.tube(P, lambda t: .040 + .005 * ns((t * (x1 - x0) * 9, seed, 0), 1, 3) - .012 * ss(.035, 0, min(t, 1 - t) * (x1 - x0)) - .004 * (abs(((t * (x1 - x0) + seed * .07) % .42) - .21) < .014), "HideLagging", seg=26, warp=wobble(.004, 11, seed))
    lag(4.55, 7.9, W - .42, 2.585, 1); lag(2.1, 4.30, W - .42, 2.585, 2); lag(.4, 1.55, W - .54, 2.585, 3)
    # A torn strip of lagging hangs where somebody cut into it.
    strap(a, [(4.30, W - .42, 2.548), (4.315, W - .425, 2.49), (4.30, W - .44, 2.42), (4.325, W - .45, 2.36)], .05, .003, "HideLagging", side=((1, .3, 0), (1, 0, 0), (.8, .6, 0), (.4, .9, 0)), wave=.004)
    # Cold water: crosses to a tap on the window wall, where the cans are filled when there is any.
    cx, cz = 6.72, 2.375
    a.tube([(cx, W - .02, cz), (cx, .075, cz), (cx, .075, 1.02)], .0135, "HidePipePaint", seg=16, bend=.05)
    for q in (4.9, 3.0, 1.2): clamp((cx, q, cz), Y, .014, (BEAM if abs(q - PY) < .2 else H) - cz)
    for q in (1.9, 1.25): a.box((.045, .075, .022), (cx, .04, q), "HideRust", bev=.003)
    a.lathe([(.0135, 0), (.019, .002), (.019, .03), (.0135, .032)], "HideBrass", at=(cx, .075, 1.02), seg=8); a.lathe([(0, -.03), (.016, -.028), (.021, -.01), (.021, .012), (.013, .02), (0, .02)], "HideBrass", at=(cx, .078, 1.0), seg=24)
    a.tube([(cx, .08, 1.0), (cx, .145, 1.0), (cx, .150, .955)], .0095, "HideBrass", seg=14, bend=.022); a.tube([(cx, .105, 1.0), (cx, .105, 1.045)], .005, "HideBrass", seg=10); a.box((.062, .011, .008), (cx, .105, 1.047), "HideBrass", bev=.003)
    # A stop valve with a red wheel on the heating pair.
    vx, vy, vz = 6.05, W - .54, 2.585; a.lathe([(.021, -.05), (.031, -.048), (.031, -.03), (.026, -.026), (.034, 0), (.026, .026), (.031, .03), (.031, .048), (.021, .05)], "HideBrass", at=(vx, vy, vz), rot=(0, 90, 0), seg=24); a.tube([(vx, vy, vz - .02), (vx, vy, vz - .095)], .006, "Steel", seg=10)
    wheel = [(vx + .040 * math.cos(t), vy + .040 * math.sin(t), vz - .088 + .002 * math.sin(6 * t)) for t in [2 * PI * i / 40 for i in range(40)]]; a.tube(wheel, .0058, "HideValve", seg=10, closed=True)
    for k in range(3): t = k * PI / 3; a.box((.078, .007, .005), (vx, vy, vz - .088), "HideValve", rot=(0, 0, math.degrees(t)), bev=.001)
    # Conduit: from the door to two dead lamps, and down to a switch that does nothing.
    a.tube([(L - .018, 3.78, 1.25), (L - .018, 3.78, H - .03), (5.2, 3.78, H - .03), (5.2, 4.55, H - .03)], .0105, "Conduit", seg=12, bend=.04); a.tube([(5.2, 3.78, H - .03), (2.0, 3.78, H - .03), (2.0, 2.2, 2.665)], .0105, "Conduit", seg=12, bend=.04)
    a.box((.045, .075, .115), (L - .024, 3.78, 1.20), "Plastic", bev=.006); a.box((.010, .022, .040), (L - .050, 3.78, 1.20), "Plastic", bev=.003, rot=(0, 9, 0)); a.box((.04, .09, .09), (L - .02, 3.78, 2.2), "BlackSteel", bev=.004); a.box((.10, .10, .045), (5.2, 3.78, H - .022), "BlackSteel", bev=.005)
    for x in (7.2, 6.2, 4.6, 3.6, 2.6): a.box((.022, .034, .016), (x, 3.78, H - .02), "Steel", bev=.002)
    a.done("mesh", ao=.06, paint=lambda p, n, r, g, s: (max(r, .8 * ss(.1, .6, ns(p, 3.1, 4))) if s == "HidePipePaint" else r, max(g, .6 * max(0, ns(p, 2, 3)))))
def _band(r, w, t, seg=24):
    b = bmesh.new(); R = [[b.verts.new((q * math.cos(2 * PI * i / seg), q * math.sin(2 * PI * i / seg), z)) for i in range(seg)] for q, z in ((r, -w / 2), (r + t, -w / 2), (r + t, w / 2), (r, w / 2))]
    for j in range(4):
        for i in range(seg): b.faces.new((R[j][i], R[j][(i + 1) % seg], R[(j + 1) % 4][(i + 1) % seg], R[(j + 1) % 4][i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces); return b


@asset
def Fixture():
    """A dead ceiling lamp, one tube gone. Origin on the ceiling, along x."""
    a = A("SM_HideFixture"); a.sheet([(-.075, 0), (-.052, -.052), (.052, -.052), (.075, 0)], [], 1.26, "HideRustPaint", at=(-.63, 0, 0), rot=(90, 0, 90), bev=.002)
    for s in (-1, 1):
        for y in (-.036, .036): a.box((.018, .022, .036), (s * .612, y, -.068), "Plastic", bev=.003)
    a.lathe([(0, 0), (.0125, 0), (.013, .004), (.013, 1.185), (.0125, 1.19), (0, 1.19)], "HideDeadTube", at=(-.595, .036, -.078), rot=(0, 90, 0), seg=20)
    for s in (0, 1): a.lathe([(.0132, 0), (.0135, .001), (.0135, .02), (.0132, .021)], "Steel", at=(-.595 + s * 1.17, .036, -.078), rot=(0, 90, 0), seg=20)
    a.tube(catmull([(-.60, -.036, -.07), (-.57, -.04, -.11), (-.53, -.03, -.145)], 6), .0016, "HideValve", seg=6); a.done("hull", ao=.04, paint=lambda p, n, r, g, s: (r, max(g, .7 * max(0, ns(p, 5, 3)))))


# ================================================================ sleeping

@asset
def Bed():
    """Army cot. Long side along y, head at -y, the canvas 45 cm up at the rails. Origin on the floor under its middle."""
    a = A("SM_HideBed"); hw, hl, top = .315, .965, .437
    for s in (-1, 1):
        a.tube([(s * hw, -hl - .012, top), (s * hw, 0, top - .003), (s * hw, hl + .012, top)], .0125, "HideTubePaint", seg=18, bend=.3)
        for e in (-1, 1): a.lathe([(0, 0), (.012, 0), (.0145, .004), (.0145, .022), (.013, .024)], "Rubber", at=(s * hw, e * (hl + .016), top), rot=(90 * e, 0, 0), seg=16)
    for y in (-.80, 0, .80):                                     # crossed legs, riveted where they meet
        for s in (-1, 1):
            q = y + s * .013; a.tube([(s * (hw - .006), q, top - .012), (-s * (hw - .02), q, .012)], .0105, "HideTubePaint", seg=14)
            a.lathe([(0, 0), (.0115, 0), (.0135, .005), (.0135, .024), (0, .024)], "Rubber", at=(-s * (hw - .018), q, .0), seg=14); a.box((.030, .030, .036), (s * hw, q, top - .006), "Steel", bev=.004)
        a.tube([(0, y - .032, top / 2 - .002), (0, y + .032, top / 2 - .002)], .005, "Steel", seg=10)
    for s in (-1, 1): a.tube([(s * (hw - .035), -.80, .045), (s * (hw - .035), .80, .045)], .0075, "HideTubePaint", seg=12)
    # The canvas: pulled over the rails, sagging where people sit and sleep.
    nx, ny = 44, 110; V_, F = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            t = -1 + 2 * i / nx; y = -hl + .02 + (2 * hl - .04) * j / ny; arc_ = abs(t) * (hw + .05)
            if arc_ <= hw: x = math.copysign(arc_, t); q = x / hw; z = top + .0135 - (.030 + .014 * math.sin(y * 2.2 + .6)) * (1 - q * q) * (1 - .55 * ss(.75, 1, abs(y) / hl)) + .0022 * math.sin(y * 46 + 3 * q) * q * q * q * q + .0025 * ns((x * 7, y * 9, 0), 1, 3)
            else: w_ = (arc_ - hw) / .0137; x = math.copysign(hw + .0137 * math.sin(min(w_, PI)), t); z = top + .0137 * math.cos(min(w_, PI)) - max(0, w_ - PI) * .002
            V_.append((x, y, z)); 
    for j in range(ny):
        for i in range(nx): q = j * (nx + 1) + i; F.append((q, q + 1, q + nx + 2, q + nx + 1))
    uv = {k: ((hw + .05) * 2 * (k % (nx + 1)) / nx, 2 * hl * (k // (nx + 1)) / ny) for k in range(len(V_))}; o = obj("c", V_, F, uv); thicken(o, .0018); a.mesh(o, "HideCanvas"); drop(o)
    for s in (-1, 1): strap(a, [(s * (hw - .045), -hl + .03 + k * .19, top + .0105 - .002 * (k % 2)) for k in range(11)], .004, .0012, "HideThread", n=4)
    for y in (-.5, .5): strap(a, [(-hw + .02, y, top - .02), (-.1, y + .02, top - .040), (.12, y - .01, top - .042), (hw - .02, y, top - .02)], .03, .0018, "HideWebbing", side=(0, 1, 0))
    for y in (-.8, 0, .8): a.hull((.66, .05, .42), (0, y, .21))
    a.hull((.68, 1.95, .05), (0, 0, .425)); a.done("boxes", ao=.06)


def cotblock(z=.45, floor=True):
    q = [block((.66, 1.93, .12), (0, 0, z - .06), bev=.02)]
    if floor: q.append(block((5, 5, .1), (0, 0, -.05), bev=0))
    return q


@asset
def SleepingBag():
    """Thrown open: he has just got up. Same space as the cot (SM_HideBed). The head half of the cot stays flat enough to sit on."""
    a = A("SM_HideSleepingBag"); bl = cotblock(.443)
    o = grid("under", .72, 1.84, .0135, lambda u, v: (u - .36 + .014 * math.sin(v * 5), v - .90, .462 + .008 * ns((u * 4, v * 4, 2), 1, 2) - .05 * max(0, abs(u - .36) - .30) / .06 * .5))
    simulate(o, 26, stiff=20, bend=2, mass=.4, quality=6, gap=.003); under = quilt(o, .135, .030, .004); a.mesh(under, "HideNylon"); solid(under, .005, 20)
    for q in (under, *bl): q.collision.cloth_friction = 80
    # The upper half, unzipped on the side of the room, thrown back toward the foot and hanging over the edge.
    def f(u, v):
        p = lay(u, v, 0, ((.36, .86), (.38, 1)), .05)             # v from the foot up; beyond the line it folds back over itself
        return V((p.x - .33 + .13 * ss(.2, .9, v), .92 - p.y, .512 + p.z + .012 * math.sin(u * 17 + v * 5) + .008 * math.sin(v * 23 + u * 3)))
    o = grid("over", .84, 1.62, .0245, f); simulate(o, 60, stiff=24, bend=5.5, mass=.45, selfhit=True, quality=8, gap=.014, air=4); relax(o); kit.smooth(o, 1)
    q = quilt(o, .135, .026, .004); a.mesh(q, "HideNylon"); drop(under, q, *bl)
    a.done("hull", ao=.07, sharp=70)


@asset
def Pillow():
    a = A("SM_HidePillow"); o = pillow("p", .44, .30); simulate(o, 34, pressure=2.6, shrink=-.02, seam_shrink=.05, stiff=14, bend=.5, gravity=0, quality=6)
    for v in o.data.vertices: c = v.co; v.co = c * 1 + V((0, 0, -.030 * math.exp(-((c.x / .12) ** 2 + (c.y / .09) ** 2)) * (1 if c.z > 0 else -.2)))
    a.mesh(o, "HideCotton", xf((0, 0, .062))); drop(o); a.done("hull", ao=.05, paint=lambda p, n, r, g, s: (0, max(g, .8 * ss(.15, .04, math.hypot(p.x, p.y)) * ss(-.3, .5, ns(p, 9, 3)))))


@asset
def Blanket():
    """A wool blanket kicked to the foot of the second cot, one corner on the floor. Same space as the cot."""
    a = A("SM_HideBlanket"); bl = cotblock(.458)
    for q in bl: q.collision.cloth_friction = 70
    def f(u, v):
        p = lay(u, v, 0, ((.42, .80), (-.30, 1)), .05); return V((p.x - .36, .92 - p.y, .51 + p.z + .014 * math.sin(u * 15 + v * 4) + .012 * math.sin(v * 17 + u * 3)))
    o = grid("wool", .86, 1.36, .022, f); simulate(o, 60, stiff=22, bend=4, mass=.45, selfhit=True, quality=8, gap=.011, air=4); relax(o, .4, 1); kit.smooth(o, 1); thicken(o, .0052); a.mesh(o, "HideWool"); drop(o, *bl); a.done("hull", ao=.06, sharp=80)


@asset
def Pallet():
    """A goods pallet, 1.2 x .8 x .144. Origin on the floor."""
    a = A("SM_HidePallet")
    for y, w in ((-.35, .10), (0, .145), (.35, .10)):
        board(a, (1.2, w, .022), (0, y, .011), rough=.0015)
        for x in (-.527, 0, .527): board(a, (.145 if x else .145, w, .078), (x, y, .061), rough=.0015)
    for x in (-.5275, 0, .5275): board(a, (.80, .145, .022), (x, 0, .111), (0, 0, 90), rough=.0015)
    for i, (y, w) in enumerate(((-.3275, .145), (-.168, .10), (0, .145), (.168, .10), (.3275, .145))):
        if i == 3: board(a, (.83, w, .022), (-.185, y, .133), (0, 0, .6), rough=.0018); continue
        board(a, (1.2, w, .022), (0, y, .133), (0, 0, rnd.uniform(-.4, .4)), rough=.0015)
        for x in (-.527, 0, .527):
            for k in (-.03, .03): nail(a, (x + k, y + rnd.uniform(-.02, .02), .1445))
    a.hull((1.2, .8, .144), (0, 0, .072)); a.done("boxes", ao=.06, paint=lambda p, n, r, g, s: (r, max(g, .4 * ss(.08, 0, p.z))))


@asset
def Mattress():
    """Foam in a ticking cover, sagged and stained. Along x, 1.9 x .78 x .11, origin under it."""
    a = A("SM_HideMattress"); o = cushion("m", 1.90, .78, .10, .022, .05); simulate(o, 14, pressure=.22, shrink=-.008, seam_shrink=.012, stiff=30, bend=6, gravity=0, quality=6)
    for v in o.data.vertices: c = v.co; v.co = V((c.x, c.y, c.z + .055 - .022 * math.exp(-((c.x - .25) / .34) ** 2 - (c.y / .25) ** 2) * ss(-.02, .04, c.z) - .012 * math.exp(-((c.x + .65) / .2) ** 2 - (c.y / .2) ** 2) * ss(-.02, .04, c.z) + .006 * ns((c.x * 2, c.y * 2, 1), 1, 2))); v.co.z = max(.002, v.co.z)
    for l in seam_loops(o): a.tube(l, .0042, "HideTicking", seg=7, closed=True)
    a.mesh(o, "HideTicking"); drop(o); a.hull((1.88, .76, .10), (0, 0, .055)); a.done("boxes", ao=.06, paint=lambda p, n, r, g, s: (0, max(g, .9 * ss(.1, .5, ns(p, 2.6, 4)) * ss(.05, .1, p.z))))


@asset
def BagOnMattress():
    """The third bag, still lying as its owner left it: half rolled. On the mattress' top, along x."""
    a = A("SM_HideBagRust"); bl = [block((1.88, .76, .10), (0, 0, -.05), bev=.03), block((4, 4, .1), (0, 0, -.31), bev=0)]
    o = grid("u", 1.72, .70, .015, lambda u, v: (u - .80, v - .35 + .02 * math.sin(u * 4), .010 + .003 * ns((u * 6, v * 6, 8), 1, 2))); q = quilt(o, .145, .028, .004, along=0); a.mesh(q, "HideNylonRust"); solid(q, .004, 20)
    def f(u, v):
        p = lay(v, u, 0, ((.35, 1.12), (.16, 1)), .05); return V((.94 - p.y, p.x - .40, .062 + p.z + .012 * math.sin(v * 19 + u * 5) + .008 * math.sin(u * 21)))
    o = grid("o", 1.66, .84, .028, f); simulate(o, 55, stiff=26, bend=9, mass=.4, selfhit=True, quality=8, gap=.014, air=4); relax(o); kit.smooth(o, 1); q2 = quilt(o, .145, .026, .004, along=0); a.mesh(q2, "HideNylonRust"); drop(q, q2, *bl); a.done("hull", ao=.07, sharp=70)


@asset
def Bedroll():
    """The fourth place: rolled up and tied, ready to go. Along x, .62 long, origin on the floor under it."""
    a = A("SM_HideBedroll"); turns, th, n = 4.6, .0245, 300; hl = .31; S = (-.17, .17); wr = []
    for i in range(n + 1): t = i / n; q = turns * 2 * PI * t; wr.append((q, .016 + th * q / (2 * PI)))
    R0 = wr[-1][1]; nx = 64; cut = [(q, r, +.46) for q, r in wr] + [(q, r, -.46) for q, r in wr[::-1]]; loops = []
    for i in range(nx + 1):
        x = -hl + 2 * hl * i / nx; sq = 1 - .16 * sum(math.exp(-((x - s) / .020) ** 2) for s in S); lp = []
        for q, r, o_ in cut:
            rr_ = (r + o_ * th * (.86 + .14 * abs(math.cos(x * 18)))) ; k = ss(.35, 1, r / R0); rr_ *= mix(1, sq, k); rr_ += (.0045 * ns((x * 12, q * 1.2, 4), 1, 3) + .0032 * abs(ns((x * 9, q * 3.2, 8), 1, 2)) * (1 + 2.5 * sum(math.exp(-((x - s) / .05) ** 2) for s in S))) * k * (1 if o_ > 0 else .6)
            y, z = rr_ * math.cos(q + 2.2), rr_ * math.sin(q + 2.2) * .95; lp.append((x + .006 * ns((q * .8, 3, i > nx / 2), 1, 2) * ss(.8, 1, abs(x) / hl), y, max(z, -R0 * .885)))
        loops.append(lp)
    a.loft(loops, "HideNylonBlue", at=(0, 0, R0 * .885)); zc = R0 * .885
    for s in S:
        P = [(s + .002 * math.sin(5 * t), (R0 * .862 + .0125) * math.cos(t), zc + max((R0 * .862 + .0125) * .95 * math.sin(t), -zc + .002)) for t in [2 * PI * i / 24 for i in range(24)]]
        strap(a, P, .026, .0022, "HideWebbing", side=(1, 0, 0), n=3, closed=True); buckle(a, (s, -.035, zc + R0 * .862 * .95 + .012), (12, 0, 0), .036)
        strap(a, [(s, -.02, zc + R0 * .84 + .014), (s + .004, .05, zc + R0 * .80 + .016), (s + .012, R0 + .008, zc + .03), (s + .02, R0 + .03, zc - .07)], .025, .002, "HideWebbing", side=(1, 0, 0), wave=.002)
    a.hull((.62, .24, .23), (0, 0, .115)); a.done("boxes", ao=.05)


@asset
def Boots():
    """His boots, pair, toes toward +x, origin on the floor between them. Laces loose, shafts slumped."""
    a = A("SM_HideBoots")
    def boot(M, side, seed, slump):
        n = 56
        def outline(z):      # half length forward, back, half width, centre, how the toe pulls back
            t = z / .30; toe = .172 - .0 * z; f = 1
            fore = mix(.178, .056, ss(.034, .122, z) ** 1.15); back = mix(-.112, -.074, ss(.0, .10, z)) + .008 * ss(.12, .26, z); wid = mix(.051, .041, ss(.03, .12, z)) + .006 * ss(.14, .27, z)
            return fore, back, wid
        def ring_(z, g=0.0, shift=(0, 0)):
            fore, back, wid = outline(z); fore -= g; back += g; wid -= g; P = []
            for i in range(n):
                t = 2 * PI * i / n; c, s = math.cos(t), math.sin(t); x = (fore if c > 0 else -back) * math.copysign(abs(c) ** .86, c); low = ss(.13, .03, z)
                ball = 1 + .16 * math.exp(-((x - .085) / .06) ** 2) * low - .13 * math.exp(-((x + .0) / .045) ** 2) * low; y = wid * math.copysign(abs(s) ** .84, s) * ball + side * .010 * low * ss(-.05, .17, x) * 1
                P.append(V((x + shift[0] + .0, y + shift[1], 0)))
            return P
        sh = lambda z: (slump[0] * ss(.12, .28, z) ** 1.4, slump[1] * ss(.12, .28, z) ** 1.4)
        zs = [.030 + .0065 * i for i in range(39)]; loops = []
        for z in zs:
            lp = []
            for p in ring_(z, 0, sh(z)):
                d = p.length or 1; cr = .0030 * math.sin(p.x * 190 + 4 * ns((p.y * 20, seed, 0), 1, 1)) * math.exp(-((p.x - .075) / .022) ** 2) + .0042 * math.sin(z * 150 + 3 * ns((p.x * 9, p.y * 9, seed), 1, 2)) * math.exp(-((z - .135) / .035) ** 2) + .0018 * ns((p.x * 22, p.y * 22, z * 22 + seed), 1, 3)
                q = V((p.x, p.y, 0)) * (1 + cr / d); lp.append(V((q.x, q.y, z + .012 * ss(.15, .30, z) * (p.x / .06) * -.5 + .0018 * math.sin(z * 90) * ss(.1, .2, z))))
            loops.append(lp)
        # The instep slopes: what is in front of the ankle is pressed down so that the rings make one skin.
        a.loft(loops, "HideLeather", cap=(False, False), m=M)
        top = loops[-1]; tops = [V(p) for p in top]; c = sum(tops, V()) / n
        roll = [[c + (p - c) * k + V((0, 0, dz)) for p in tops] for k, dz in ((1, 0), (1.022, .003), (1.022, .007), (1.0, .010), (.95, .009), (.91, .004), (.90, -.03), (.87, -.10), (.80, -.17))]
        a.loft(roll, "HideBootPad", cap=(False, False), m=M); a.add(_cap(roll[-1]), "Dark", M)
        # Sole: welt, midsole, heel block and lugs.
        w = [V((p.x, p.y, 0)) for p in ring_(.030)]; w0 = [p * (1 + .0055 / p.length) for p in w]
        a.loft([[V((p.x, p.y, z)) for p in q] for q, z in ((w0, .026), (w0, .0335), ([p * .99 for p in w0], .0345), (w, .0345))], "HideBootSole", cap=(True, False), m=M, wear=(1,)); a.loft([[V((p.x * k, p.y * k, z)) for p in w0] for k, z in ((.985, .012), (.99, .026))], "HideBootSole", m=M)
        for x in [-.095 + .0172 * i for i in range(16)]:
            hw = max(.012, .9 * max(abs(p.y) for p in w0 if abs(p.x - x) < .014)) if any(abs(p.x - x) < .014 for p in w0) else .02; cy = side * .010 * ss(-.05, .17, x)
            heel = x < -.030; a.box((.0105 if not heel else .0150, 2 * hw, .0135), (x, cy, .0068), "HideBootSole", bev=.0018, seg=1, m=None) if False else a.add(_bx((.0105 if not heel else .0155, 2 * hw, .014)), "HideBootSole", M @ xf((x, cy, .0072)))
        seam = [p * (1 + .0035 / p.length) + V((0, 0, .0352)) for p in w]; 
        for i in range(0, n): p, q = seam[i], seam[(i + 1) % n]; a.tube([p.lerp(q, .15), p.lerp(q, .5) + V((0, 0, .0006)), p.lerp(q, .85)], .0007, "HideThread", seg=4) if False else None
        # Toe cap, heel stay and the two seams of the shaft: sewn on, so they stand proud.
        S_ = lambda i, z: _on(loops, zs, i, z)
        cap_ = []
        for k in range(21): s_ = -1 + k / 10; i = s_ * 15; cap_.append(S_(i, .038 + .052 * (1 - abs(s_) ** 1.5)))
        for off in (0, .004): a.tube([p * 1.0 + V((-off, 0, 0)) + _n(p) * .0005 for p in catmull(cap_, 2)], .00095, "HideThread", seg=5, m=M) if False else a.tube([M @ (p + V((-off, 0, 0)) + _n(p) * .0005) for p in catmull(cap_, 2)], .00095, "HideThread", seg=5)
        # Tongue and facing, eyelets, and laces pulled loose.
        E = []
        for k in range(7):
            z = .098 + .026 * k; pr = [S_(s * 3.4, z) + _n(S_(s * 3.4, z)) * .0012 for s in (-1, 1)]; E.append(pr)
            for p, s in zip(pr, (-1, 1)): a.add(_lathe([(.0022, .0006), (.0030, .0016), (.0042, .0012), (.0048, -.0006)], 12), "HideBrass", M @ Matrix.Translation(p) @ V((0, 0, 1)).rotation_difference(_n(p)).to_matrix().to_4x4())
        for s in (0, 1): a.tube([M @ (e[s] + V((-.002, (1 if s else -1) * .011, 0))) for e in E], .0009, "HideThread", seg=5, bend=.004)
        r_ = random.Random(seed)
        for k in range(6):
            for s in (0, 1):
                p, q = E[k][s], E[k + 1][1 - s] if k < 6 else E[k][1 - s]; mid = p.lerp(q, .5) + V((.006 + .006 * ss(3, 6, k) + r_.uniform(0, .004), 0, r_.uniform(-.003, .003))); a.tube([M @ c_ for c_ in catmull([p, mid, q], 6)], .0019, "HideLace", seg=6)
        for s in (0, 1):
            p = E[6][s]; sg = 1 if s else -1; out = [p, p + V((.016, sg * .010, .006)), p + V((.030, sg * .030, -.03)), p + V((.024, sg * .042, -.12)), V((p.x + .05, p.y + sg * .05, .05)), V((p.x + .085, p.y + sg * .06, .0026)), V((p.x + .12, p.y + sg * .045, .0026)), V((p.x + .15, p.y + sg * .07, .0026))]
            out = [V((q.x, q.y * (1 if abs(q.y) > 0 else 1), q.z)) for q in out]; a.tube([M @ c_ for c_ in catmull(out, 7)], .0019, "HideLace", seg=6)
        # The pull loop at the back.
        b0 = S_(n / 2, .262); strap(a, [M @ V(q) for q in ((b0.x - .004, 0 + b0.y, .235), (b0.x - .013, b0.y, .262), (b0.x - .012, b0.y, .290), (b0.x + .004, b0.y, .292), (b0.x + .010, b0.y, .268))], .018, .0018, "HideWebbing", side=tuple(M.to_3x3() @ V((0, 1, 0))), n=5)
    boot(xf((0, .075, 0), (0, 0, 7)), 1, 3, (-.004, .016)); boot(xf((-.035, -.085, 0), (0, 0, -16)), -1, 8, (.030, -.030))
    a.hull((.32, .30, .10), (.02, 0, .05)); a.hull((.15, .30, .2), (-.03, 0, .2)); a.done("boxes", ao=.05, paint=lambda p, n, r, g, s: (r, max(g, .75 * ss(.07, .02, p.z) * ss(-.4, .4, ns(p, 25, 2)) + .0)))
def _cap(P): b = bmesh.new(); b.faces.new([b.verts.new(p) for p in P]); b.normal_update(); return b
def _bx(s, bev=.0018): b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((*s, 1))); bmesh.ops.bevel(b, geom=b.edges[:], offset=bev, segments=1, profile=.5, affect="EDGES"); return b
def _n(p): return V((p.x, p.y, .0)).normalized()
def _on(loops, zs, i, z):
    k = min(len(zs) - 2, max(0, next((q for q in range(len(zs) - 1) if zs[q + 1] >= z), len(zs) - 2))); t = (z - zs[k]) / (zs[k + 1] - zs[k]); n = len(loops[0]); j = math.floor(i); f = i - j
    g = lambda q: V(loops[q][j % n]).lerp(V(loops[q][(j + 1) % n]), f); return g(k).lerp(g(k + 1), t)


@asset
def Crate():
    """A fruit crate used as a bedside table. .52 x .36 x .34, on its side-boards, origin on the floor."""
    a = A("SM_HideCrate"); w, d, h = .52, .36, .34
    for s in (-1, 1):
        for k in range(3): board(a, (w, .098, .011), (0, s * (d / 2 - .006), .056 + k * .112), (90, 0, rnd.uniform(-.3, .3)), "HideBoardPale")
        for k in range(3): board(a, (d - .024, .098, .014), (s * (w / 2 - .025), 0, .056 + k * .112), (90, 0, 90), "HideBoardPale")
        for t in (-1, 1): board(a, (h - .01, .034, .020), (s * (w / 2 - .042), t * (d / 2 - .028), h / 2), (0, 90, 0), "HideBoardPale")
    for k in range(4): board(a, (w, .084, .011), (0, -.135 + k * .090, h - .002), (0, 0, rnd.uniform(-.5, .5)), "HideBoardPale")
    for s in (-1, 1):
        for k in range(4):
            for q in (-.02, .02): nail(a, (s * (w / 2 - .03), -.135 + k * .09 + q, h + .0040), r=.0026)
    a.hull((w, d, h), (0, 0, h / 2)); a.done("boxes", ao=.08)


@asset
def Cup():
    """Tin cup, dented. Origin at its base."""
    a = A("SM_HideCup"); dn = dents(((.040, .012, .045), .022, (-.004, 0, 0)), ((-.02, -.036, .02), .02, (.001, .003, 0))); r, h = .040, .082
    a.lathe([(0, .003), (r - .006, .003), (r - .003, .001), (r, .004), (r, h - .004), (r + .0022, h - .002), (r + .0018, h), (r - .0004, h - .001), (r - .0012, h - .006), (r - .0012, .006), (r - .006, .0045), (0, .0045)], "HideTinMetal", seg=44, rim=(4, 5), sub=(None, None, .008), warp=dn)
    strap(a, [(r - .001, 0, h - .012), (r + .012, 0, h - .009), (r + .030, 0, h - .020), (r + .031, 0, h - .046), (r + .016, 0, .022), (r - .001, 0, .018)], .013, .0016, "HideTinMetal", side=(0, 1, 0), n=6)
    for z in (h - .014, .020): a.bolt((r + .0012, 0, z), (0, 90, 0), .0026, "HideTinMetal")
    a.lathe([(0, .052), (r - .0013, .052)], "HideTea", seg=40, offset=False); a.done("hull", ao=.04, paint=lambda p, n, r_, g, s: (r_, max(g, .8 * (math.hypot(p.x, p.y) < r - .0008) * ss(-.2, .4, ns(p, 40, 2)))))


# ================================================================ the table and what he packs

@asset
def Table():
    """A door on two trestles. 1.6 x .7, top at .76. Origin on the floor under its middle."""
    a = A("SM_HideTable"); w, d, t, top = 1.6, .70, .038, .76
    a.sheet(rect(-w / 2, -d / 2, w / 2, d / 2), [rr(.034, .034, .0168, 5, -.715, .02)], t, "HideTablePaint", at=(0, 0, top - t), bev=.003, sub=(.04, .04, None), warp=lambda p: p + V((0, 0, -.0016 * (1 - (2 * p.x / w) ** 2))) )
    a.sheet(rr(.046, .19, .006, 4, -.715, -.02), [rr(.034, .034, .0168, 5, -.715, .02), rr(.008, .024, .0035, 4, -.715, -.055)], .0016, "HideRust", at=(0, 0, top - .0014), bev=.0005)
    a.lathe([(.017, 0), (.017, -.03)], "Dark", at=(-.715, .02, top), seg=20, inside=True)
    for y in (-.25, .26): a.sheet(rr(.10, .030, .004, 4), [], .0014, "HideRust", at=(.748 - .0, y, top - .0012), bev=.0004); [a.bolt((.748 + s * .034, y, top + .0002), r=.0042, mat="HideRust") for s in (-1, 1)]
    for s in (-1, 1):
        x = s * .52; board(a, (.72, .075, .045), (x, 0, top - t - .0245 - .002), (0, 0, 90), "HideBoardPale")
        for q in (-1, 1):
            for e in (-1, 1):
                p0, p1 = V((x + q * .012, e * .30, top - t - .03)), V((x + q * .17, e * .325, .0)); dv = p1 - p0; M = Matrix.Translation((p0 + p1) / 2) @ dv.to_track_quat("X", "Y").to_matrix().to_4x4()
                board(a, (dv.length, .055, .024), m=M, mat="HideBoardPale")
                a.bolt((p0.x + q * .016, p0.y, p0.z - .03), (0, 90 * q, 0), .006, "HideRust")
        for q in (-1, 1): board(a, (.66, .048, .018), (x + q * .128, 0, .20), (90 - q * 13, 0, 90), "HideBoardPale")
        a.tube(catmull([(x - .12, .05, .205), (x - .03, .06, .16), (x + .05, .05, .165), (x + .12, .05, .205)], 6), .003, "HideLace", seg=7)
    a.hull((w, d, t), (0, 0, top - t / 2)); [a.hull((.30, .70, .70), (s * .52, 0, .36)) for s in (-1, 1)]
    a.done("boxes", ao=.08, paint=lambda p, n, r, g, s: (max(r, (.95 * ss(-.05, .45, ns(p, 2.6, 4)) + .6 * ss(.14, .02, abs(abs(p.y) - .35))) * (p.z > top - .004)) if s == "HideTablePaint" else r, max(g, .4 * ss(.05, 0, p.z))))


@asset
def Water():
    a = A("SM_HideWater"); r = .0505                              # two litres, drunk from already
    prof = [(0, .010), (.016, .009), (.034, .001), (.044, .002), (.0495, .012), (r, .024)]
    for i in range(5): z = .030 + i * .016; prof += [(r, z), (r - .0022, z + .004), (r - .0022, z + .007), (r, z + .011)]
    prof += [(r, .114), (r - .0012, .117), (r - .0012, .200), (r, .203), (r, .212), (.0475, .232), (.039, .256), (.026, .276), (.0165, .288), (.0140, .293), (.0140, .298), (.0165, .299), (.0165, .301), (.0135, .302), (.0135, .312)]
    foot = lambda p: p + V((0, 0, 0)) if p.z > .03 else V((p.x, p.y, p.z + .010 * (math.hypot(p.x, p.y) > .02) * max(0, math.cos(5 * math.atan2(p.y, p.x))) ** 2 * ss(.03, 0, p.z)))
    sq = dents(((r, .01, .23), .035, (-.004, 0, 0)), ((-.02, r, .10), .03, (0, -.0035, 0)))
    a.lathe(prof, "HidePet", seg=60, warp=chain(foot, sq), rim=(0, 1, 2))
    a.lathe([(0, .012), (.044, .012), (r - .0028, .03), (r - .0028, .20), (r - .0030, .2148), (0, .2150)], "HidePet", seg=40, warp=sq)
    a.lathe([(0, .318), (.0130, .318), (.0150, .316), (.0156, .303), (.0156, .3005), (0, .3005)], "HideCap", seg=40, rim=(1, 2)); [a.box((.0012, .0016, .013), (.0157 * math.cos(t), .0157 * math.sin(t), .3095), "HideCap", rot=(0, 0, math.degrees(t)), bev=.0003, seg=1) for t in [2 * PI * i / 30 for i in range(30)]]
    rndlabel(a, "water", r - .0006, .119, .198, span=.93, turn=.3, seg=60, warp=chain(sq, wobble(.0004, 40))); a.done("hull", ao=0)


def tin(name, reg, seed, h=.110, r=.0375, open_=False):
    a = A(name); q = random.Random(seed); ds = [((r * math.cos(t), r * math.sin(t), z), q.uniform(.014, .024), (-math.cos(t) * k, -math.sin(t) * k, 0)) for t, z, k in ((q.uniform(0, 6), .03, .004), (q.uniform(0, 6), .085, .0045), (q.uniform(0, 6), .06, .003))]; dn = dents(*ds)
    ribs = []
    for i in range(int((h - .022) / .004)): z = .011 + i * .004; ribs.append((r - .0006 + .0006 * math.cos(i * PI * .5 * 2), z))
    a.lathe([(0, .0025), (r - .007, .0025), (r - .005, .0005), (r - .0012, .0), (r + .0012, .0012), (r + .0012, .0030), (r - .0004, .0045)] + [(r - .0004 - .0007 * (i % 2), .0105 + i * .0035) for i in range(int((h - .021) / .0035))] + [(r - .0004, h - .0045), (r + .0012, h - .003), (r + .0012, h - .0012), (r, h), (r - .0018, h - .001), (r - .0028, h - .0045), (r - .010, h - .0040), (r - .012, h - .0030), (r - .022, h - .0030), (r - .0235, h - .0038), (0, h - .0038)], "HideTinMetal", seg=56, rim=(3, 4, 5), sub=(None, None, None), warp=dn)
    rndlabel(a, reg, r + .0004, .0075, h - .0075, seg=56, rows=14, warp=chain(dn, wobble(.0003, 60, seed)), span=.985); t = 2 * PI * .985
    a.sheet(rr(.021, .012, .005, 4), [rr(.012, .006, .0028, 4, -.002, 0)], .0011, "Steel", at=(.006, 0, h - .0025), rot=(0, -5, 20), bev=.0003); a.lathe([(0, .0010), (.0028, .0008), (.0032, 0)], "Steel", at=(.0165, .004, h - .0032), seg=12)
    a.done("hull", ao=.03)
@asset
def Tin(): tin("SM_HideTin", "tinA", 2)
@asset
def TinB(): tin("SM_HideTinB", "tinB", 7)
@asset
def TinC(): tin("SM_HideTinC", "tinC", 9, .060, .0425)


@asset
def Ammo():
    """A box of fifty, opened: the flap stands up and some are gone. .125 x .088 x .048 closed, origin at its base."""
    a = A("SM_HideAmmo"); w, d, h, t = .125, .088, .048, .0009
    for s in (-1, 1): a.span((-w / 2, s * d / 2 - t / 2, 0), (w / 2, s * d / 2 + t / 2, h), "HideCard", bev=.0003, seg=1); a.span((s * w / 2 - t / 2, -d / 2, 0), (s * w / 2 + t / 2, d / 2, h), "HideCard", bev=.0003, seg=1)
    a.span((-w / 2, -d / 2, 0), (w / 2, d / 2, t), "HideCard", bev=0)
    flatlabel(a, "ammoside", w - .001, h - .001, (0, -d / 2 - .0007, h / 2), (90, 0, 0)); flatlabel(a, "ammoside", w - .001, h - .001, (0, d / 2 + .0007, h / 2), (90, 0, 180)); flatlabel(a, "plate", d - .002, h - .004, (w / 2 + .0007, 0, h / 2), (90, 0, 90)); flatlabel(a, "plate", d - .002, h - .004, (-w / 2 - .0007, 0, h / 2), (90, 0, -90))
    B = lambda x, y: .0025 * math.sin((y / d + .5) * PI) + .0012 * ns((x * 25, y * 25, 0))           # the lid, bent open on its long edge
    flatlabel(a, "ammo", w, d, m=Matrix.Translation((0, d / 2, h)) @ Matrix.Rotation(math.radians(-112), 4, "X") @ xf((0, -d / 2, 0)), bend=B, t=.0008, back="HideCard", n=(10, 10))
    a.add(_bx((w, .0008, .016), .0002), "HideCard", Matrix.Translation((0, d / 2, h)) @ Matrix.Rotation(math.radians(-112), 4, "X") @ xf((0, -d, -.005), (58, 0, 0)))
    for s in (-1, 1): a.add(_bx((.026, d * .86, .0008), .0002), "HideCard", Matrix.Translation((s * w / 2, 0, h)) @ Matrix.Rotation(math.radians(s * 38), 4, "Y") @ xf((s * .013, 0, 0)))
    a.span((-w / 2 + .002, -d / 2 + .002, .030), (w / 2 - .002, d / 2 - .002, .0345), "Plastic", bev=.0005)             # the tray
    gone = {(0, 8), (0, 9), (1, 9), (2, 8), (1, 8), (3, 9), (0, 7)}
    for j in range(5):
        for i in range(10):
            x, y = (i - 4.5) * .0119, (j - 2) * .0163
            if (j, i) in gone: a.lathe([(0, .0349), (.0049, .0349)], "Dark", (x, y, 0), seg=12); continue
            a.lathe([(.0050, .030), (.0050, .0412), (.0044, .0420), (.0044, .0428), (.0050, .0434), (.0050, .0446), (.0047, .0449), (.0025, .0449), (.0023, .0446), (.0, .0446)], "HideBrass", (x, y, rnd.uniform(0, .0006)), (rnd.uniform(-2, 2), rnd.uniform(-2, 2), 0), 16, rim=(6,))
    a.hull((w, d, h), (0, 0, h / 2)); a.hull((w, .02, .07), (0, d / 2 + .016, h + .03)); a.done("boxes", ao=.02)


@asset
def Round():
    """One cartridge, lying. Along x."""
    a = A("SM_HideRound"); r = .0050; a.lathe([(0, 0), (.0047, 0), (r, .0005), (r, .0014), (.0044, .0020), (.0044, .0028), (r, .0034), (.00485, .019), (.0046, .0195)], "HideBrass", (-.0146, 0, r), (0, 90, 0), 18, rim=(1, 2)); a.lathe([(.0045, .0192), (.0045, .0225), (.0038, .0262), (.0022, .0288), (0, .0294)], "Copper", (-.0146, 0, r), (0, 90, 0), 18); a.done("hull", ao=0)


@asset
def Torch():
    """Lies along x, lens toward +x, origin at its base under the middle."""
    a = A("SM_HideTorch"); hr = .0255; R = (0, 90, 0); at = (-.098, 0, hr + .0006)
    prof = [(0, 0), (.014, 0), (.0165, .003), (.0165, .016), (.0158, .0175), (.0158, .019), (.0165, .0205)]
    prof += [(.0165, .030)] + [p for i in range(14) for p in ((.0165, .0315 + i * .0055), (.0157, .0325 + i * .0055), (.0157, .0345 + i * .0055), (.0165, .0355 + i * .0055))] + [(.0165, .113), (.0178, .115), (.0178, .121), (.0168, .123), (.0168, .132), (.0205, .146), (.0248, .156), (hr, .159), (hr, .166), (.0245, .1675), (.0245, .1695), (hr, .171), (hr, .192), (.0238, .1955), (.0218, .1955), (.0215, .190)]
    a.lathe(prof, "HideTorchBody", at=at, rot=R, seg=48, rim=(2, 3, len(prof) - 4, len(prof) - 5)); a.lathe([(.0216, .1905), (.018, .180), (.010, .170), (.0045, .166)], "Chrome", at=at, rot=R, seg=36, inside=True); a.lathe([(0, .1915), (.0216, .1915)], "HideLens", at=at, rot=R, seg=36); a.lathe([(0, .172), (.003, .171), (.0045, .166)], "Plastic", at=at, rot=R, seg=14)
    a.box((.024, .012, .004), (.018, 0, hr + .0185), "HideTorchBody", bev=.0015); a.lathe([(0, .006), (.0042, .0055), (.0052, .004), (.0055, 0)], "Rubber", (.018, 0, hr + .0185), seg=18)
    a.tube([(-.098, .0, hr + .010), (-.110, 0, hr + .006), (-.110, 0, hr - .006), (-.098, 0, hr - .010)], .0012, "Steel", bend=.005, seg=8)
    c = catmull([(-.110, 0, hr), (-.122, .012, .014), (-.135, .034, .003), (-.128, .058, .0022), (-.100, .062, .0022), (-.092, .040, .0026), (-.112, .022, .010), (-.110, 0.002, hr - .002)], 8); a.tube(c, .0017, "HideLace", seg=6); a.hull((.135, .034, .034), (-.04, 0, .026)); a.hull((.06, .051, .051), (.066, 0, .026)); a.done("boxes", ao=.02)


@asset
def Bandage():
    """A field dressing in its waxed paper, and the roll that came out of another one."""
    a = A("SM_HideBandage"); turns, th, n = 9, .0017, 300; w = .075; pts = []
    for i in range(n + 1): q = turns * 2 * PI * i / n; pts.append((q, .005 + th * q / (2 * PI) * 1.02))
    Rr = pts[-1][1]; out = [(r * math.cos(q - .5 * PI - turns * 2 * PI), r * math.sin(q - .5 * PI - turns * 2 * PI)) for q, r in pts]; out += [(out[-1][0] + .004 * k, -Rr + .0006 * math.sin(k * 1.1) + .0004 * (k % 3)) for k in range(1, 15)]
    strap(a, [(x, 0, z + Rr + .0012) for x, z in out[::2]], w, .0010, "HideGauze", side=(0, 1, 0), n=2, wave=.0006)
    o = cushion("pk", .098, .070, .024, .005, .010); simulate(o, 16, pressure=1.2, shrink=-.03, stiff=24, bend=1.5, gravity=0, quality=5); b = A.mesh
    for v in o.data.vertices: v.co += V((0, 0, .013)); v.co.z = max(0, v.co.z)
    M = xf((-.074, .006, 0), (0, 0, 14)); T_ = bvhtree.BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]); hit = lambda x, y: (T_.ray_cast(V((x, y, 1)), V((0, 0, -1)))[0] or V((0, 0, .02))).z + .0005; a.mesh(o, "HidePaper", M)
    flatlabel(a, "bandage", .082, .054, m=M, n=(16, 12), bend=hit); drop(o)
    a.done("hull", ao=.02, paint=lambda p, n, r, g, s: (r, max(g * .6, .4 * max(0, ns(p, 30, 2)))))


@asset
def Battery():
    """A pack for the lamp and the radio: painted steel, a carrying strap, two spring posts. .13 x .075 x .105."""
    a = A("SM_HideBattery"); w, d, h = .13, .075, .100
    a.box((w, d, h), (0, 0, h / 2), "HideOlive", bev=.005, seg=3, sub=(.02, None, .02), warp=dents(((.065, -.0375, .085), .03, (-.004, .003, -.002)), ((-.03, -.0375, .03), .03, (0, .002, 0))))
    a.box((w + .0016, d + .0016, .007), (0, 0, h - .016), "HideOlive", bev=.0015); a.box((w + .0016, d + .0016, .007), (0, 0, .012), "HideOlive", bev=.0015)
    flatlabel(a, "battery", .112, .060, (0, -d / 2 - .0012, .050), (90, 0, 0), t=0, bend=lambda x, y: -.0012 * 0)
    for s in (-1, 1):
        a.lathe([(0, 0), (.010, 0), (.010, .004), (.007, .005), (0, .005)], "Rubber", (s * .035, .008, h), seg=20); a.tube([(s * .035 + .0052 * math.cos(t) * (1 - t / 60), .008 + .0052 * math.sin(t) * (1 - t / 60), h + .005 + .00062 * t) for t in [i * PI / 8 for i in range(56)]], .0008, "Steel", seg=6)
    a.box((.030, .014, .006), (0, .018, h + .002), "Rubber", bev=.001); a.box((.012, .004, .004), (0, .010, h + .003), "Steel", bev=.0006)
    strap(a, [(-w / 2 - .0012, 0, .070), (-w / 2 - .002, 0, .094), (-.050, -.016, h + .016), (0, -.022, h + .024), (.050, -.014, h + .015), (w / 2 + .002, 0, .094), (w / 2 + .0012, 0, .070)], .018, .0022, "HideWebbing", side=(0, 1, 0), n=7); [a.bolt((s * (w / 2 + .0022), 0, .078), (0, 90 * s, 0), .004) for s in (-1, 1)]
    a.hull((w, d, h), (0, 0, h / 2)); a.done("boxes", ao=.03)


@asset
def KnifeRoll():
    """Canvas, rolled and tied round four handles. Along x, origin at its base."""
    a = A("SM_HideKnifeRoll"); turns, th, n = 2.6, .0058, 150; wr = [(turns * 2 * PI * i / n, .017 + th * turns * i / n) for i in range(n + 1)]; R0 = wr[-1][1]; cut = [(q, r, .40) for q, r in wr] + [(q, r, -.40) for q, r in wr[::-1]]; loops = []
    for i in range(27):
        x = -.125 + .25 * i / 26; lp = []; pin = 1 - .13 * math.exp(-((x + .015) / .014) ** 2)
        for q, r, o_ in cut: k = r / R0; rr_ = (r + o_ * th) * mix(1, pin, k) + .0016 * ns((x * 22, q, 6), 1, 2) * k; lp.append((x + .003 * ns((q, 2, 0)) * (abs(x) > .12), rr_ * math.cos(q) * 1.16, max(-R0 * .80, rr_ * math.sin(q) * .86)))
        loops.append(lp)
    zc = R0 * .80; a.loft(loops, "HideCanvas", at=(0, 0, zc))
    P = [(-.015 + .001 * math.sin(3 * t), R0 * .87 * 1.17 * math.cos(t), zc + max(-zc + .0012, (R0 * .87 * .87 + .0012) * math.sin(t))) for t in [2 * PI * i / 20 for i in range(20)]]; strap(a, P, .012, .0016, "HideWebbing", n=3, closed=True)
    for s in (-1, 1): strap(a, [(-.015, -.006 * s, zc + R0 * .77), (-.015 + .018 * s, .004, zc + R0 * .80 + .008), (-.015 + .040 * s, -.010, zc + R0 * .72 + .002), (-.015 + .052 * s, -.034, zc + R0 * .30)], .011, .0014, "HideWebbing", side=(.3, 1, 0), n=6)
    for k, (y, z, l, mat) in enumerate(((-.012, .004, .062, "HideHandle"), (.010, .009, .052, "Rubber"), (.003, -.008, .070, "HideHandle"), (-.004, .014, .045, "Rubber"))):
        M = xf((.118 + l / 2, y, zc + z), (rnd.uniform(0, 90), rnd.uniform(-3, 3), rnd.uniform(-4, 4))); a.add(_bx((l, .0125, .019), .004), mat, M); [a.add(_lathe([(0, .0004), (.0024, .0002), (.0026, -.0004)], 10), "HideBrass", M @ xf((x, s * .0063, 0), (-90 * s, 0, 0))) for x in (-l * .3, 0, l * .3) for s in (-1, 1)]
    a.hull((.30, .066, .05), (.01, 0, .025)); a.done("boxes", ao=.02)


# ================================================================ bags

def packshape(w, d, h, seed, lean=0.0, n=96, rows=46, bot=.035, full=1.0, z0=.0):
    """Rings of a stuffed rucksack, from the base up."""
    out = []
    for j in range(rows + 1):
        t = j / rows; z = z0 + h * t; k = mix(.90, 1, ss(0, .12, t)) * mix(1, full, ss(.45, 1, t)); belly = 1 + .07 * math.sin(PI * min(1, t * 1.15)); lp = []
        for (x, y) in _even(rr(w * k, d * k * belly, .085), n): lp.append(V((x, y + lean * t * t, z)) + V((ns((x * 6, y * 6, z * 6 + seed), 1, 2), ns((x * 6, y * 6, z * 6 + seed + 4), 1, 2), 0)) * .008)
        out.append(lp)
    return out
def _even(poly, n):
    P = [V(p) for p in poly]; P.append(P[0]); D = [0]
    for a_, b_ in zip(P, P[1:]): D.append(D[-1] + (b_ - a_).length)
    out, k = [], 0
    for i in range(n):
        s = D[-1] * i / n
        while D[k + 1] < s: k += 1
        out.append(P[k].lerp(P[k + 1], (s - D[k]) / max(1e-9, D[k + 1] - D[k])))
    return out
def shrinkwrap(loops, seed, inset=.013, lump=.020, grow=-.05, frames=34, pin=(0, 1), stiff=14, bend=.35, gravity=1.0, ls=8, bottom=True):
    """Cloth a size too big over a lumpy load: that is where the wrinkles come from."""
    def ins(l, k): c = sum(l, V()) / len(l); return [c + (p - c) * (1 - k / max(.02, (p - c).length)) for p in l]
    load = body("load", [ins([V(p) for p in l], inset) for l in loops], seed, lump, ls); o = skin("sack", loops, False); zs = (loops[0][0].z, loops[-1][0].z)
    n, m = len(loops[0]), len(loops); g = o.vertex_groups.new(name="pin")
    for j in pin: g.add([(0 if j == 0 else (m - 1) * n) + i for i in range(n)], 1, "REPLACE")
    simulate(o, frames, pin="pin", shrink=grow, stiff=stiff, bend=bend, mass=.3, gravity=gravity, quality=7, gap=.002, air=2); drop(load); return o


def harness(a, w, d, h, back=1):
    """Shoulder straps, hip belt and grab loop, on the side y = back * d/2."""
    y = back * (d / 2 + .010)
    for s in (-1, 1):
        x = s * .075; P = [(x * .7, y - back * .004, h * .90), (x * .9, y + back * .040, h * .86), (x * 1.15, y + back * .062, h * .66), (x * 1.35, y + back * .050, h * .42), (x * 1.5, y + back * .018, h * .24)]
        strap(a, P, .062, .014, "HideCanvas", side=((1, 0, 0), (1, 0, 0), (1, .1 * s, 0), (1, .2 * s, 0), (1, .3 * s, 0)), n=9); strap(a, [V(p) + V((0, back * .0085, 0)) for p in P], .026, .002, "HideWebbing", side=((1, 0, 0),) * 5, n=9)
        strap(a, [(x * 1.5, y + back * .020, h * .24), (x * 1.75, y + back * .012, h * .15), (s * (w / 2 - .02), y - back * .005, h * .08)], .025, .002, "HideWebbing", n=6, wave=.002); buckle(a, (x * 1.5, y + back * .030, h * .235), (80, 0, 0), .036)
    strap(a, [(-.05, y - back * .006, h * .95), (-.03, y + back * .022, h * 1.0), (.03, y + back * .022, h * 1.0), (.05, y - back * .006, h * .95)], .022, .003, "HideWebbing", side=(0, .3, 1), n=7)


def pocket(a, w, h, d, M, mat="HideCanvas", flap=True, pressure=1.4):
    o = cushion("pk", w, h, d, .010, .022); simulate(o, 18, pressure=pressure, shrink=-.035, seam_shrink=.02, stiff=16, bend=.7, gravity=0, quality=5)
    a.mesh(o, mat, M); [a.tube([M @ p for p in l], .0022, "HideWebbing", seg=6, closed=True) for l in seam_loops(o)[:1]]; drop(o)
    if flap:
        o = grid("fl", w + .012, h * .42, .009, lambda u, v: (u - w / 2 - .006, h / 2 + .004 - v, d / 2 + .011 - .020 * ss(.03, -.012, v) + .0030 * ns((u * 22, v * 22, w), 1, 3) - .012 * ss(w / 2 - .02, w / 2 + .006, abs(u - w / 2 - .006)))); thicken(o, .0032); a.mesh(o, mat, M); drop(o)
        strap(a, [M @ V(p) for p in ((0, h * .30, d / 2 + .016), (0, h * .05, d / 2 + .0165), (.003, -h * .12, d / 2 + .013), (.006, -h * .30, d / 2 + .016))], .020, .0018, "HideWebbing", side=tuple(M.to_3x3() @ V((1, 0, 0))), n=6, wave=.001); a.add(_bx((.030, .024, .006), .0015), "Rubber", M @ xf((0, h * .05, d / 2 + .019)))


def rolled(a, mat, R, L, M, seed=0, turns=3.2, n=72, nx=18):
    """A shirt rolled tight to go into a bag. Along x."""
    th = R / (turns + .4); S = [(turns * 2 * PI * i / n) for i in range(n + 1)]; loops = []
    for i in range(nx + 1):
        x = -L / 2 + L * i / nx; lp = []
        for side in (1, -1):
            for q in (S if side > 0 else S[::-1]):
                rr_ = th * (.35 + q / (2 * PI)) + side * th * .42; rr_ += (.10 * R * ns((x * 14, q * .7, seed), 1, 3) + .05 * R * ns((x * 45, q * 2, seed), 1, 2)) * ss(.3, 1, q / S[-1]); lp.append((x + .012 * ns((q * .6, seed, i > nx / 2), 1, 2) * ss(.75, 1, abs(x) * 2 / L), rr_ * math.cos(q + seed), rr_ * math.sin(q + seed)))
        loops.append(lp)
    a.loft([[M @ V(p) for p in l] for l in loops], mat)


@asset
def Lantern():
    """A camping lantern with a battery in its foot. Origin under it; the light is .115 up."""
    a = A("SM_HideLantern")
    a.lathe([(0, 0), (.050, 0), (.054, .004), (.054, .046), (.049, .052), (.044, .054), (.044, .060), (0, .060)], "HideYellow", seg=56)
    for k in range(24): a.box((.0045, .0035, .034), tuple(xf((0, 0, 0), (0, 0, 15 * k)) @ V((.0545, 0, .025))), "Rubber", .0012, rot=(0, 0, 15 * k))
    a.lathe([(.0385, .060), (.0400, .064), (.0400, .158), (.0385, .162)], "Glass", seg=48, inside=True); a.lathe([(0, .060), (.011, .061), (.011, .150), (.008, .155), (0, .156)], "HideLanternGlow", seg=24)
    for k in range(4): x, y = .0445 * math.cos(PI / 4 + k * PI / 2), .0445 * math.sin(PI / 4 + k * PI / 2); a.tube([(x, y, .054), (x, y, .168)], .0024, "HideSteelWorn", seg=8)
    for z in (.094, .130): a.tube([(.0445 * math.cos(2 * PI * i / 40), .0445 * math.sin(2 * PI * i / 40), z) for i in range(40)], .0015, "HideSteelWorn", seg=6, closed=True)
    a.lathe([(0, .160), (.046, .160), (.052, .164), (.052, .169), (.044, .178), (.026, .189), (.022, .199), (.012, .203), (0, .203)], "HideYellow", seg=56)
    P = [(.0525 * math.cos(t), -.030 * math.sin(t) * 1.2, .166 + .088 * math.sin(t) * .55) for t in [PI * i / 24 for i in range(25)]]; a.tube(P, .0017, "Steel", seg=8)
    a.lathe([(0, -.010), (.0075, -.010), (.0085, -.002), (.0075, 0), (0, 0)], "Rubber", (.0, -.0535, .030), (90, 0, 0), 20); a.hull((.11, .11, .20), (0, 0, .10)); a.done("boxes", ao=.04, sharp=35)


@asset
def Backpack():
    """His, open and waiting. Front pocket at -y, shoulder straps at +y. Origin on the floor under it; the mouth is .50 up."""
    a = A("SM_HideBackpack"); w, d, h = .33, .215, .415
    lp = packshape(w, d, h, 3, .006, full=.97); o = shrinkwrap(lp, 3, inset=.014, lump=.024, grow=-.055, frames=36); top = [o.data.vertices[(len(lp) - 1) * 96 + i].co.copy() for i in range(96)]
    thicken(o, .0024); a.mesh(o, "HideCanvas"); drop(o); b0 = [V((p.x, p.y, .0)) for p in lp[0]]
    a.loft([[V((p.x * .96, p.y * .96, .001)) for p in b0], [V((p.x * 1.005, p.y * 1.005, .004)) for p in b0], [V((p.x * 1.012, p.y * 1.012, .045 + .004 * math.sin(i * .5))) for i, p in enumerate(b0)], [V((p.x * .99, p.y * .99, .046)) for p in b0]], "HideLeather", cap=(True, False), wear=(1,))
    # The throat: thin cloth with a cord in its hem, pushed open and fallen outward on one side.
    c = sum(top, V()) / 96; n = 96; L_ = []
    for j in range(15):
        t = j / 14; row = []
        for i, p in enumerate(top): q = p - c; ang = math.atan2(q.y, q.x); out = 1 + .10 * t + .045 * math.sin(ang * 9 + 1) * t + .02 * math.sin(ang * 23) * t; row.append(c + V((q.x * out, q.y * out, .115 * t + .004 * math.sin(ang * 5) * t)))
        L_.append(row)
    o = skin("throat", L_); group(o, "pin", lambda co: 1 if co.z < c.z + .004 else 0); inner = body("in", [[c + (p - c) * .965 + V((0, 0, dz)) for p in top] for dz in (-.12, -.002)], 1, 0); simulate(o, 26, pin="pin", shrink=-.03, stiff=10, bend=.35, mass=.25, gravity=.55, quality=6, gap=.002, air=2); drop(inner)
    hem = [o.data.vertices[14 * 96 + i].co.copy() for i in range(96)]; thicken(o, .0012); a.mesh(o, "HideNylonGrey"); drop(o); a.tube([p + V((0, 0, .001)) for p in hem], .0036, "HideNylonGrey", seg=8, closed=True)
    for s in (0, 1): p = hem[70 + s * 2]; a.tube(catmull([p, p + V((.004 + s * .010, -.016, -.004)), p + V((.012 + s * .016, -.026, -.05)), p + V((.006 + s * .03, -.030, -.10 - .02 * s))], 7), .0017, "HideLace", seg=6)
    p = hem[71]; a.lathe([(0, -.009), (.006, -.008), (.0075, 0), (.006, .010), (0, .011)], "Rubber", tuple(p + V((.010, -.024, -.028))), (10, 0, 0), 16)
    # Inside: dark, deep, something soft already at the bottom.
    ins = [[c + (p - c) * k + V((0, 0, z - c.z)) for p in top] for z, k in ((c.z + .012 - .0215 * j, .972 - .0065 * j) for j in range(15))]; ins = [[p + V((p.x - c.x, p.y - c.y, 0)).normalized() * -abs(ns((p.x * 26 + p.y * 9, p.y * 26, p.z * 11), 1, 3)) * .016 * min(1, j / 3) for p in l] for j, l in enumerate(ins)]; b = bmesh.new(); R = [[b.verts.new(p) for p in l] for l in ins]
    for A_, B_ in zip(R, R[1:]):
        for i in range(n): b.faces.new((A_[i], B_[i], B_[(i + 1) % n], A_[(i + 1) % n]))
    b.normal_update(); a.add(b, "HideLining")
    f = grid("sweater", .29, .18, .011, lambda u, v: (u - .145, v - .090, .262 + .020 * ns((u * 11, v * 11, 3), 1, 3) + .008 * math.sin(u * 30 + v * 12))); thicken(f, .006); a.mesh(f, "HideWool"); drop(f)
    for (x, y, z), R_, L_2, yaw, mt in (((-.055, .030, .312), .046, .17, 12, "HideCotton"), ((-.050, -.052, .316), .040, .15, -8, "HideWool"), ((.085, -.005, .326), .042, .16, 84, "HideCoat"), ((.030, .062, .350), .030, .12, 25, "HideBandage" if False else "HideTicking")): rolled(a, mt, R_, L_2, xf((x, y, z), (0, 0, yaw)), seed=R_ * 900)
    # Lid, thrown back over the straps.
    f = grid("lid", .31, .34, .010, lambda u, v: ((u - .155) * (1 + .05 * math.sin(v * 9)), d / 2 + .004 + (.055 * math.sin(min(1, v / .12) * PI / 2)) + .010 * ns((u * 8, v * 8, 1), 1, 3), h - .005 + .046 * math.sin(min(PI, v / .12 * 1.5)) * (v < .14) - max(0, v - .10) * .93 + .004 * ns((u * 14, v * 14, 5), 1, 2) - .02 * ss(.12, .155, abs(u - .155)) * (v < .12))); smooth(f, 0); thicken(f, .007); a.mesh(f, "HideCanvas"); drop(f)
    harness(a, w, d, h)
    M = xf((0, -d / 2 - .030, .155), (90, 0, 0)); pocket(a, .235, .215, .055, M)
    for s in (-1, 1): pocket(a, .115, .20, .040, xf((s * (w / 2 + .026), .004, .150), (90, 0, 90 * s)), pressure=1.2)
    # Two straps that should hold the lid, hanging loose down the front.
    for s in (-1, 1):
        x = s * .098; strap(a, [(x, -d / 2 - .010, .40), (x + s * .002, -d / 2 - .020, .33), (x + s * .004, -d / 2 - .044, .275), (x + s * .010, -d / 2 - .078, .20), (x + s * .004, -d / 2 - .080, .11)], .024, .002, "HideWebbing", n=8, wave=.003); buckle(a, (x + s * .002, -d / 2 - .0235, .325), (82, 0, 0))
        strap(a, [(x, -d / 2 - .012, .392), (x, -d / 2 - .017, .402), (x, -d / 2 - .010, .408)], .026, .003, "HideWebbing", n=4)
    for s in (-1, 1): strap(a, [(s * .06, -d / 2 + .004, .37), (s * (w / 2 - .02), -d / 2 + .010, .368), (s * (w / 2 + .010), -.03, .365), (s * (w / 2 + .006), .07, .362), (s * (w / 2 - .03), d / 2 + .006, .36)], .022, .002, "HideWebbing", side=(0, 0, 1), n=8)
    w2, d2 = w / 2, d / 2; [a.hull(s, p) for s, p in (((w, d, .04), (0, 0, .03)), ((.03, d, .44), (w2, 0, .22)), ((.03, d, .44), (-w2, 0, .22)), ((w, .03, .44), (0, d2, .22)), ((w, .07, .30), (0, -d2 - .03, .15)), ((w, .03, .44), (0, -d2, .22)))]
    a.done("boxes", ao=.08, sharp=70, paint=lambda p, n, r, g, s: (r, max(g, .7 * ss(.12, 0, p.z))))


@asset
def PackFull():
    """Another one, packed and shut: somebody is ahead of him. A mat is tied under its lid."""
    a = A("SM_HidePackFull"); w, d, h = .36, .25, .50; lp = packshape(w, d, h, 11, .02, full=.90); o = shrinkwrap(lp, 11, inset=.014, lump=.030, grow=-.05, frames=36, ls=7); top = [V(p) for p in lp[-1]]; thicken(o, .0024); a.mesh(o, "HideCanvasDark"); drop(o)
    b0 = lp[0]; a.loft([[V((p.x * .96, p.y * .96, .001)) for p in b0], [V((p.x * 1.005, p.y * 1.005, .004)) for p in b0], [V((p.x * 1.014, p.y * 1.014, .06)) for p in b0]], "HideCanvasDark", cap=(True, False))
    c = sum(top, V()) / 96
    o = cushion("lid", .35, .27, .085, .012, .05); simulate(o, 24, pressure=1.5, shrink=-.045, seam_shrink=.02, stiff=16, bend=.6, gravity=0, quality=6)
    for v in o.data.vertices: v.co.z -= .30 * (v.co.x ** 2 + v.co.y ** 2) ** 1.0 * 1.6
    M = xf((0, c.y - .008, h + .032), (6, 1, 0)); a.mesh(o, "HideCanvasDark", M); [a.tube([M @ p for p in l], .0024, "HideWebbing", seg=6, closed=True) for l in seam_loops(o)]; drop(o)
    harness(a, w, d, h); pocket(a, .25, .24, .075, xf((0, -d / 2 - .040, .17), (90, 0, 0)), "HideCanvasDark")
    for s in (-1, 1): pocket(a, .12, .23, .055, xf((s * (w / 2 + .034), .004, .17), (90, 0, 90 * s)), "HideCanvasDark")
    for s in (-1, 1):
        x = s * .10; strap(a, [(x, -d / 2 + .02, h + .062), (x, -d / 2 - .032, h + .040), (x, -d / 2 - .040, h - .04), (x, -d / 2 - .030, h - .13), (x, -d / 2 - .064, .33)], .024, .002, "HideWebbing", n=8); buckle(a, (x, -d / 2 - .041, h - .075), (88, 0, 0)); strap(a, [(x, -d / 2 - .042, h - .09), (x + s * .01, -d / 2 - .058, h - .15), (x + s * .006, -d / 2 - .092, h - .25)], .022, .0018, "HideWebbing", n=6, wave=.003)
    # The foam mat across the top.
    q = [(.0065 + .0085 * t / (2 * PI) , t) for t in [8 * 2 * PI * i / 220 for i in range(221)]]; sp = [(r * math.cos(t), r * math.sin(t)) for r, t in q]; spo = [((r + .0068) * math.cos(t), (r + .0068) * math.sin(t)) for r, t in q[::-1]]; cut = sp + spo
    a.loft([[(x, y + c.y + .006, z + h + .150) for y, z in cut] for x in [-.275 + .55 * i / 12 for i in range(13)]], "HideFoam", warp=wobble(.0018, 9))
    for s in (-1, 1): t_ = [2 * PI * i / 18 for i in range(18)]; strap(a, [(s * .13, c.y + .006 + .0795 * math.cos(t), h + .150 + .0795 * math.sin(t)) for t in t_], .022, .002, "HideWebbing", n=3, closed=True)
    a.hull((.40, .34, .52), (0, -.02, .26)); a.hull((.55, .16, .16), (0, c.y, h + .15)); a.done("boxes", ao=.08, sharp=70, paint=lambda p, n, r, g, s: (r, max(g, .7 * ss(.12, 0, p.z))))


@asset
def Duffel():
    """Along x, .74 long, origin on the floor under it."""
    a = A("SM_HideDuffel"); l, r = .74, .155; loops, n = [], 84
    for j in range(57):
        t = j / 56; x = -l / 2 + l * t; e = min(t, 1 - t) * l; k = math.sqrt(max(0, 1 - ((max(0, .045 - e)) / .045) ** 2)) * .22 + .78; lp = []
        for i in range(n):
            q = 2 * PI * i / n; y, z = r * 1.10 * k * math.cos(q), r * .94 * k * math.sin(q); z = max(z, -r * .72) ; lp.append(V((x, y, z + r * .73 + .010 * ns((x * 5, 1, 2), 1, 2) * ss(-.02, .1, z))))
        loops.append(lp)
    floor = block((3, 3, .1), (0, 0, -.051), bev=0); o = shrinkwrap(loops, 21, inset=.012, lump=.034, grow=-.055, frames=36, ls=9); drop(floor); thicken(o, .0026); a.mesh(o, "HideNylonBlack"); drop(o)
    for j, s in ((0, -1), (56, 1)): a.add(_dome(loops[j], s * .020), "HideNylonBlack")
    yz = lambda t, k=1.02: (r * 1.10 * k * math.cos(t), r * .94 * k * math.sin(t) + r * .73)
    P = [(x, .012 * math.sin(x * 9), yz(PI / 2, 1.0)[1] + .005 + .008 * ns((x * 7, 0, 1))) for x in [-.30 + .06 * i for i in range(11)]]; strap(a, P, .034, .0020, "HideWebbing", side=(0, 1, 0), n=6); a.tube(catmull([V(p) + V((0, 0, .0016)) for p in P], 6), .0026, "Steel", seg=6); p = V(P[2]); a.box((.016, .007, .003), p + V((0, 0, .006)), "Steel", bev=.001); strap(a, [p + V((.008, 0, .007)), p + V((.03, .014, .006)), p + V((.045, .030, -.002))], .008, .0014, "HideWebbing", side=(0, 1, 0))
    for x in (-.17, .17):
        strap(a, [(x, *yz(t, 1.035)) for t in [math.radians(q) for q in range(-35, 216, 12)]], .036, .0026, "HideWebbing", side=(1, 0, 0), n=3)
    for s in (-1, 1): y, z = yz(PI / 2 - s * .62, 1.04); strap(a, [(-.17, y, z), (-.15, y + s * -.0 + (-s) * -.018, z + .050), (-.05, y * .75, z + .105 - .04 * (s > 0)), (.05, y * .72, z + .108 - .04 * (s > 0)), (.15, y * .95, z + .052), (.17, y, z)], .034, .0032, "HideWebbing", side=((0, s, .8), (0, s, .5), (0, 1, .3), (0, 1, .3), (0, s, .5), (0, s, .8)), n=8)
    strap(a, [(-.375, .0, .14), (-.385, -.10, .10), (-.30, -.215, .006), (-.10, -.265, .004), (.08, -.235, .004), (.25, -.255, .005), (.375, -.12, .08), (.378, 0, .14)], .040, .0026, "HideWebbing", side=((0, 1, 0), (.3, .6, .6), (.4, .9, .1), (0, 1, 0), (.1, 1, 0), (-.2, 1, .1), (-.3, .6, .6), (0, 1, 0)), n=9, wave=.001)
    a.hull((l, .31, .26), (0, 0, .13)); a.done("boxes", ao=.07, sharp=70, paint=lambda p, n, r_, g, s: (r_, max(g, .6 * ss(.10, 0, p.z))))
def _dome(loop, out, k=6):
    c = sum((V(p) for p in loop), V()) / len(loop); b = bmesh.new(); R = []
    for i in range(k): t = i / k; R.append([b.verts.new(c + (V(p) - c) * math.cos(t * PI / 2) ** .7 + V((out * math.sin(t * PI / 2), 0, 0)) + V((.003 * ns(V(p) * 14 + V((t * 3, 0, 0))), 0, 0))) for p in loop])
    e = b.verts.new(c + V((out, 0, 0)))
    for A_, B_ in zip(R, R[1:]): [b.faces.new((A_[i], A_[(i + 1) % len(loop)], B_[(i + 1) % len(loop)], B_[i])) for i in range(len(loop))]
    [b.faces.new((R[-1][i], R[-1][(i + 1) % len(loop)], e)) for i in range(len(loop))]; b.normal_update()
    if sum(f.normal.x for f in b.faces) * out < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    return b


@asset
def Radio():
    """Military handset, body 22 cm with the long aerial above it. Back at +y (hangs against a strap), origin at the belt clip, .15 up its back."""
    a = A("SM_HideRadio"); w, d, h = .076, .044, .178; z0 = -.15; cy = -d / 2 - .006
    a.box((w, d, h - .07), (0, cy, z0 + .07 + (h - .07) / 2), "HideOlive", bev=.005, seg=3); a.box((w - .002, d - .002, .069), (0, cy, z0 + .0345), "HideOlive", bev=.005, seg=3); a.box((w + .003, d + .003, .006), (0, cy, z0 + .0715), "Rubber", bev=.0015)
    a.box((w + .0035, d + .0035, .010), (0, cy, z0 + h - .007), "Rubber", bev=.002); a.box((w - .006, d - .006, .008), (0, cy, z0 + h + .002), "HideOlive", bev=.002)
    f = cy - d / 2
    for k in range(7): a.box((.044, .0030, .0032), (0, f - .0002, z0 + .128 + k * .0056), "Dark", bev=.0004, seg=1)
    a.sheet(rr(.050, .020, .003, 4), [], .0022, "Rubber", at=(0, f + .0006, z0 + .111), rot=(90, 0, 0), bev=.0006); a.sheet(rr(.042, .0135, .0015, 3), [], .0004, "HideLcd", at=(0, f - .0016, z0 + .111), rot=(90, 0, 0), bev=0)
    for r_ in range(3):
        for c in range(4): a.box((.0105, .003, .0072), (-.0215 + c * .0143, f - .0010, z0 + .089 - r_ * .0105 - (.006 if r_ == 2 else 0) * 0), "Rubber", bev=.0012)
    flatlabel(a, "plate", .046, .0290, (0, f - .0006, z0 + .034), (90, 0, 0))
    for x in (-1, 1):
        for z in (.008, .058): a.bolt((x * .031, f - .0004, z0 + z), (90, 0, 0), .0028, "BlackSteel")
    # Talk button, side rail, knobs, sockets.
    a.box((.005, .019, .050), (-w / 2 - .0020, cy + .002, z0 + .122), "Rubber", bev=.0022, seg=3); a.box((.004, .014, .014), (-w / 2 - .0015, cy + .002, z0 + .082), "HideValve", bev=.0015)
    top = z0 + h + .006
    for x, r_, hh in ((.006, .0088, .016), (.0265, .0078, .013)):
        a.lathe([(0, hh), (r_ - .0015, hh), (r_, hh - .0015), (r_, .003), (r_ + .0012, .002), (r_ + .0012, 0)], "Rubber", (x, cy, top), seg=24, rim=(1,)); [a.box((.0012, .0016, hh - .004), (x + r_ * math.cos(t), cy + r_ * math.sin(t), top + hh / 2), "Rubber", rot=(0, 0, math.degrees(t)), bev=.0003, seg=1) for t in [2 * PI * i / 14 for i in range(14)]]
        a.box((.0012, r_ * .8, .0012), (x, cy - r_ * .45, top + hh), "HideCotton", bev=0)
    a.lathe([(0, 0), (.0062, 0), (.0062, .008), (.0045, .0095), (0, .0095)], "BlackSteel", (w / 2 - .0, cy - .008, z0 + .150), (0, 90, 0), 18); a.lathe([(0, 0), (.0046, 0), (.0046, .012), (0, .012)], "Rubber", (-.018, cy + .012, top), seg=14)
    # Aerial: rubber boot, then a long steel tape that never stands quite straight.
    ax = -.024; a.lathe([(0, 0), (.0085, 0), (.0085, .010), (.0070, .013), (.0062, .045), (.0048, .060), (0, .060)], "Rubber", (ax, cy - .004, top), seg=20)
    P = catmull([(ax, cy - .004, top + .05), (ax - .004, cy - .004, top + .16), (ax - .014, cy + .002, top + .30), (ax - .038, cy + .012, top + .45), (ax - .080, cy + .022, top + .585)], 9); strap(a, P, .0092, .0016, "HideOliveDark", side=(0, 1, .0), n=2); a.lathe([(0, -.006), (.005, -.005), (.0058, 0), (.004, .005), (0, .006)], "Rubber", tuple(P[-1]), (0, -30, 0), 14)
    a.sheet(rr(.026, .070, .006, 4), [], .0024, "Steel", at=(0, -.0005, -.022), rot=(90, 0, 0), bev=.0006); strap(a, [(0, -.004, .012), (0, .002, .020), (0, .0075, .012), (0, .0070, -.02), (0, .0045, -.052), (0, .0080, -.062)], .022, .0016, "Steel", n=6)
    # Curly lead to an earpiece, tucked through the clip.
    c0 = [V(p) for p in ((w / 2 + .010, cy - .008, z0 + .150), (w / 2 + .030, cy - .010, z0 + .140), (w / 2 + .036, cy - .012, z0 + .09), (w / 2 + .026, cy - .014, z0 + .03), (w / 2 + .010, cy - .018, z0 + .005), (w / 2 - .002, f - .010, z0 + .03))]; ctr = catmull(c0, 60); pts = []
    for i, p in enumerate(ctr): t = i / len(ctr); e = ss(.05, .12, t) * ss(.95, .88, t); pts.append(p + (V((math.cos(i * .95), 0, 0)) + V((0, math.sin(i * .95), 0))) * .0046 * e)
    a.tube(pts, .0013, "Rubber", seg=6); a.lathe([(0, 0), (.005, 0), (.005, .012), (.003, .016), (0, .016)], "Rubber", (w / 2 + .008, cy - .008, z0 + .150), (0, 90, 0), 14); a.lathe([(0, -.003), (.010, -.002), (.011, .002), (.007, .006), (0, .007)], "Rubber", tuple(c0[-1]), (80, 0, 20), 18)
    a.hull((.085, .055, .20), (0, cy, z0 + .10)); a.hull((.02, .02, .56), (ax - .02, cy + .006, top + .30)); a.done("boxes", ao=.02)


@asset
def Map():
    """1.5 x 1.05 on the wall; front at -y, picture 0..1 over it. Origin in the middle."""
    a = A("SM_HideMap"); w, h, nx, ny = 1.5, 1.05, 120, 84; fx, fy = 6, 4
    def z(x, y):
        u, v = (x / w + .5) * fx, (y / h + .5) * fy; cu, cv = abs(u - round(u)), abs(v - round(v)); up = lambda k: 1 if k % 2 else -1
        q = .0042 * up(round(u)) * max(0, 1 - cu / .30) + .0034 * up(round(v)) * max(0, 1 - cv / .30) + .0030 * ns((x * 3, y * 3, 0), 1, 3)
        br = max(0, (x / (w / 2)) + (-y / (h / 2)) * .9 - 1.50); tl = max(0, -x / (w / 2) + y / (h / 2) - 1.74); tr = max(0, x / (w / 2) + y / (h / 2) - 1.80); bot = ss(.80, 1, -y / (h / 2)) * .012 * math.sin(x * 5 + 1)
        return q + br ** 1.5 * .34 + tl ** 1.5 * .17 + tr ** 1.4 * .10 + bot
    def pull(x, y): br = max(0, (x / (w / 2)) + (-y / (h / 2)) * .9 - 1.50); return -.075 * br ** 1.8, .07 * br ** 1.8
    for s in (1, -1):
        b = bmesh.new(); luv = b.loops.layers.uv.new("UV"); P = []
        for j in range(ny + 1):
            for i in range(nx + 1): x, y = w * (i / nx - .5), h * (j / ny - .5); dx, dy = pull(x, y); e = .0010 * ns((x * 20, y * 20, 3)) if i in (0, nx) or j in (0, ny) else 0; P.append(b.verts.new((x + dx + e, y + dy + e, z(x, y) - (.0004 if s < 0 else 0))))
        for j in range(ny):
            for i in range(nx):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q if s > 0 else q[::-1]; f = b.faces.new([P[y * (nx + 1) + x] for x, y in q])
                for l, (x, y) in zip(f.loops, q): l[luv].uv = (x / nx, y / ny)
        a.add(b, "HideMap" if s > 0 else "HidePaper", xf((0, 0, 0), (90, 0, 0)), uv="kept", offset=False)
    tp = lambda p, q, n=5: strap(a, [(x, -z(x, y) - .0012 if abs(x) < w / 2 and abs(y) < h / 2 else .008, y) for x, y in [(mix(p[0], q[0], i / n), mix(p[1], q[1], i / n)) for i in range(n + 1)]], .038, .0005, "HideTape", side=V((q[1] - p[1], 0, p[0] - q[0])).normalized(), n=3, wave=.0006)
    tp((-.79, .46), (-.69, .54)); tp((.69, .545), (.79, .45)); tp((-.79, -.45), (-.685, -.535)); tp((-.05, .555), (.03, .485)); tp((.12, -.10), (.12, .13)); tp((-.255, .02), (-.02, .012))
    def pin(x, y, mat): M = xf((x, -z(x, y) - .0005, y), (90 + rnd.uniform(-14, 14), rnd.uniform(-14, 14), 0)); a.lathe([(0, .0165), (.0042, .0165), (.0048, .0145), (.0040, .013), (.0030, .0115), (.0030, .006), (.0046, .0035), (.0050, .0020), (.0050, .001), (0, .001)], mat, m=None, at=(x, -z(x, y) - .0005, y), rot=(90 + rnd.uniform(-14, 14), rnd.uniform(-14, 14), 0), seg=18) if False else a.lathe([(0, .0165), (.0042, .0165), (.0048, .0145), (.0040, .013), (.0030, .0115), (.0030, .006), (.0046, .0035), (.0050, .0020), (.0050, .001), (0, .001)], mat, at=(x, -z(x, y) - .0005, y), rot=(90 + rnd.uniform(-14, 14), rnd.uniform(-14, 14), 0), seg=18)
    for x, y, m_ in ((-.735, .515, "HidePin"), (.735, .512, "Steel"), (-.73, -.508, "Steel"), (0, .512, "HidePin"), (.35, .515, "Steel"), (-.40, .513, "HidePin"), (-.10, -.515, "Steel"), (.30, -.50, "HidePin"), (-.31, .18, "HidePin"), (.02, -.21, "HidePin")): pin(x, y, m_)
    a.done("hull", ao=0)


# ================================================================ light, heat, power

LAMP_HEAD, LAMP_TILT = (.075, 0, 1.56), -17
@asset
def Lamp():
    """Battery work light on a stand. Shines along +x, a little down. Origin on the floor."""
    a = A("SM_HideLamp"); M = xf((.0, 0, LAMP_HEAD[2]), (0, -LAMP_TILT, 0))
    for k in range(3):
        t = math.radians(60 + 120 * k); c, s = math.cos(t), math.sin(t); a.tube([(c * .022, s * .022, .62), (c * .40, s * .40, .012)], .0085, "BlackSteel", seg=12); a.tube([(c * .012, s * .012, .20), (c * .235, s * .235, .272)], .0045, "Steel", seg=10); a.lathe([(0, 0), (.011, 0), (.013, .006), (.013, .022), (.010, .030), (0, .030)], "Rubber", (c * .402, s * .402, .0), seg=14)
        a.box((.030, .016, .036), (c * .026, s * .026, .62), "HideYellow", rot=(0, 0, math.degrees(t)), bev=.004)
    a.lathe([(0, .15), (.0145, .15), (.0145, .82), (0, .82)], "BlackSteel", seg=20); a.lathe([(0, .80), (.011, .80), (.011, 1.46), (0, 1.46)], "Steel", seg=18); a.lathe([(.0146, .60), (.026, .602), (.028, .61), (.028, .645), (.0146, .65)], "HideYellow", seg=24); a.lathe([(.0146, .18), (.022, .182), (.022, .215), (.0146, .217)], "HideYellow", seg=24)
    a.lathe([(.0115, .79), (.021, .792), (.022, .80), (.022, .83), (.0115, .835)], "HideYellow", seg=24); a.tube([(.0, .020, .812), (0, .046, .812)], .0055, "Steel", seg=10); a.box((.010, .012, .034), (0, .050, .812), "Rubber", bev=.003)
    # Head: finned body behind, frame with a bent handle round it.
    B = lambda s, at, mat, **k: a.add(_bx(s, k.pop("bev", .003)), mat, M @ xf(at, k.pop("rot", (0, 0, 0))), **k)
    B((.030, .262, .196), (.035, 0, 0), "HideYellow", bev=.010); [B((.030, .004, .168), (.008, -.10 + i * .0143, 0), "BlackSteel", bev=.001) for i in range(15)]
    b = A("tmp"); a.sheet(rr(.244, .178, .012, 6), [rr(.216, .150, .006, 5)], .010, "Rubber", at=tuple(M @ V((.048, 0, 0))), rot=(90, -LAMP_TILT * 0, 90), bev=.002) if False else None; b.bm.free()
    fr = rr(.246, .180, .012, 6); inn = rr(.214, .148, .006, 6); a.loft([[M @ V((.050, y, z)) for y, z in fr], [M @ V((.058, y, z)) for y, z in fr], [M @ V((.058, y, z)) for y, z in inn], [M @ V((.0515, y, z)) for y, z in inn]], "Rubber", cap=(False, False), wear=(0,))
    a.add(_plane(.216, .150), "HideLedLens", M @ xf((.0530, 0, 0), (90, 0, 90)), offset=False)
    for k in range(4): a.tube([M @ V((.060, -.112, -.056 + k * .0375)), M @ V((.067, -.10, -.056 + k * .0375)), M @ V((.067, .10, -.056 + k * .0375)), M @ V((.060, .112, -.056 + k * .0375))], .0022, "BlackSteel", seg=8, bend=.006)
    hd = [(-.010, -.148, .0), (-.010, -.150, .118), (-.010, .150, .118), (-.010, .148, .0)]; a.tube([M @ V(p) for p in hd], .0085, "BlackSteel", seg=14, bend=.035); a.tube([M @ V((-.010, -.07, .118)), M @ V((-.010, .07, .118))], .0125, "Rubber", seg=16)
    for s in (-1, 1): a.lathe([(0, 0), (.016, 0), (.019, .004), (.019, .012), (.015, .017), (0, .017)], "Rubber", tuple(M @ V((-.010, s * .142, 0))), (-90 * s, 0, 0), 12)
    yoke = [(0, -.138, 0), (0, -.138, -.135), (0, .138, -.135), (0, .138, 0)]; strap(a, [M @ V((-.012, -.139, .012))] + [V((0, y, 1.56 + z)) for _, y, z in ((0, -.139, -.04), (0, -.134, -.108), (0, -.10, -.124), (0, 0, -.125), (0, .10, -.124), (0, .134, -.108), (0, .139, -.04))] + [M @ V((-.012, .139, .012))], .024, .004, "BlackSteel", side=(1, 0, 0), n=6)
    a.lathe([(0, 1.43), (.017, 1.43), (.017, 1.445), (.012, 1.450), (0, 1.450)], "BlackSteel", seg=18)
    # The battery hangs on the mast, lead up the back.
    B2 = lambda s, at, mat, bev=.004: a.add(_bx(s, bev), mat, xf(at)); B2((.060, .105, .085), (-.048, 0, .97), "BlackSteel", .007); B2((.062, .107, .016), (-.048, 0, .955), "HideYellow"); B2((.040, .070, .030), (-.048, 0, 1.026), "BlackSteel"); strap(a, [(-.02, -.05, 1.00), (.022, -.02, 1.00), (.022, .02, 1.00), (-.02, .05, 1.00)], .03, .003, "HideWebbing", side=(0, 0, 1), n=6)
    a.tube(catmull([(-.05, .01, 1.04), (-.075, .03, 1.12), (-.055, .02, 1.26), (-.09, -.01, 1.38), (-.06, .0, 1.50), tuple(M @ V((-.008, 0, -.02)))], 10), .0036, "Rubber", seg=10); a.box((.004, .010, .010), (-.080, .03, .985), "Led" if False else "HideValve", bev=.001)
    a.hull((.10, .30, .26), (.02, 0, 1.56)); a.hull((.10, .10, 1.4), (0, 0, .70)); a.hull((.6, .6, .05), (0, 0, .03)); a.done("boxes", ao=.05)
def _plane(w, h): b = bmesh.new(); b.faces.new([b.verts.new(p) for p in ((-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0))]); return b


@asset
def Stove():
    """One-burner camp stove on its cartridge. Origin under it; the pot stands at .118."""
    a = A("SM_HideStove"); a.box((.30, .27, .010), (0, 0, .012), "HideOlive", bev=.004); a.sheet(rr(.30, .27, .016, 6), [rr(.17, .17, .085, 12, -.045, 0)], .062, "HideOlive", at=(0, 0, .012), bev=.004, sub=(.03, .03, None), warp=dents(((.15, -.135, .06), .05, (-.006, .006, -.003))))
    a.lathe([(.086, .0735), (.080, .0725), (.052, .060), (.020, .056), (0, .056)], "Steel", (-.045, 0, 0), seg=40, rim=(0,)); a.lathe([(0, .056), (.018, .056), (.018, .070), (.026, .074), (.029, .079), (.029, .086), (.024, .090), (0, .091)], "HideBrass", (-.045, 0, 0), seg=36, rim=(4, 5))
    for i in range(28): t = 2 * PI * i / 28; a.lathe([(0, .0004), (.0013, .0003)], "Dark", (-.045 + .0292 * math.cos(t), .0292 * math.sin(t), .0825), (0, 90, math.degrees(t)), 6)
    for k in range(4): t = k * PI / 2 + PI / 4; c, s = math.cos(t), math.sin(t); a.tube([(-.045 + c * .092, s * .092, .070), (-.045 + c * .088, s * .088, .112), (-.045 + c * .030, s * .030, .112), (-.045 + c * .026, s * .026, .104)], .0032, "HideBlackened", seg=10, bend=.010)
    a.lathe([(0, 0), (.050, 0), (.054, .004), (.054, .16), (.046, .176), (.020, .184), (0, .184)], "HideGasBlue", (.098, -.092, .055), (-90, 0, 0), 40, rim=(1, 3), sub=None); a.box((.10, .20, .058), (.098, 0, .045), "HideOlive", bev=.006)
    a.lathe([(0, 0), (.017, 0), (.019, .003), (.019, .016), (.016, .019), (0, .019)], "Rubber", (.05, -.135, .042), (90, 0, 0), 12); a.hull((.30, .27, .075), (0, 0, .0375)); a.hull((.2, .2, .04), (-.045, 0, .095)); a.done("boxes", ao=.04)


@asset
def Pot():
    """Enamel pot, chipped, burnt below, what is left of a soup in it and a ladle."""
    a = A("SM_HidePot"); r, h = .098, .125; dn = dents(((.08, -.06, .06), .05, (-.006, .005, 0)))
    a.lathe([(0, 0), (r - .012, 0), (r - .003, .004), (r, .014), (r, h - .004)], "HideEnamel", seg=64, sub=(None, None, .012), warp=dn); a.lathe([(r, h - .005), (r + .0035, h - .003), (r + .004, h), (r + .001, h + .002), (r - .0015, h), (r - .0015, h - .004)], "HideEnamelRim", seg=64, rim=(1, 2), warp=dn); a.lathe([(r - .0015, h - .003), (r - .0015, .016), (r - .012, .003), (0, .003)], "HideEnamelIn", seg=64, inside=True, sub=(None, None, .012), warp=dn)
    a.lathe([(0, .048), (.04, .049), (.08, .0485), (r - .002, .050)], "HideSoup", seg=48, warp=wobble(.003, 30))
    for s in (-1, 1): strap(a, [(s * (r - .002), -.036, h - .030), (s * (r + .016), -.034, h - .024), (s * (r + .030), -.014, h - .020), (s * (r + .030), .014, h - .020), (s * (r + .016), .034, h - .024), (s * (r - .002), .036, h - .030)], .014, .004, "HideEnamelRim", side=(0, 0, 1), n=7)
    P = [(.030, .020, .052), (.050, .032, .10), (.078, .050, h + .020), (.118, .076, h + .085), (.142, .092, h + .115), (.152, .099, h + .112), (.153, .0995, h + .100)]; strap(a, P, .011, .0022, "Steel", side=(-.55, .85, 0), n=8); b = [(0, .0), (.02, .004), (.031, .016), (.034, .030), (.0325, .030), (.0295, .0165), (.019, .0055), (0, .0015)]; a.lathe(b, "Steel", (.016, .010, .038), (14, -12, 0), 30, rim=(2, 3))
    a.hull((.20, .20, h), (0, 0, h / 2)); a.done("boxes", ao=.05, paint=lambda p, n, r_, g, s: (r_, max(g, 1.0 * ss(.055, .0, p.z) * (s == "HideEnamel"), .8 * ss(.085, .05, p.z) * (s == "HideEnamelIn") * ss(-.3, .3, ns((p.x * 20, p.y * 20, p.z * 5))))))


@asset
def Generator():
    """A small petrol generator in a tube frame, .60 x .43 x .46. Panel at +y, exhaust at -x. Origin on the floor."""
    a = A("SM_HideGenerator"); R_ = .0135
    for s in (-1, 1): y = s * .20; a.tube([(-.28, y, .05), (-.28, y, .44), (.28, y, .44), (.28, y, .05)], R_, "HideGenFrame", seg=16, bend=.07, closed=False); a.tube([(-.28, y, .06), (-.26, y, .032), (.26, y, .032), (.28, y, .06)], R_, "HideGenFrame", seg=16, bend=.03)
    for x in (-.28, .28): a.tube([(x, -.20, .30), (x, .20, .30)], .011, "HideGenFrame", seg=14)
    for x in (-.17, .17): a.box((.035, .41, .022), (x, 0, .045), "HideGenFrame", bev=.003); [a.lathe([(0, 0), (.020, 0), (.022, .004), (.018, .024), (0, .024)], "Rubber", (x, s * .19, 0), seg=18) for s in (-1, 1)]
    # Tank with a filler cap, seam and gauge.
    a.box((.47, .34, .075), (0, 0, .395), "HideGenPaint", bev=.030, seg=5, sub=(.03, .03, None), warp=dents(((.1, .1, .433), .08, (0, 0, -.006)))); a.box((.49, .36, .006), (0, 0, .385), "HideGenPaint", bev=.002)
    a.lathe([(0, .030), (.027, .030), (.032, .026), (.033, .006), (.030, 0)], "Rubber", (-.10, -.04, .430), seg=24, rim=(1, 2)); [a.box((.004, .004, .020), (-.10 + .0325 * math.cos(t), -.04 + .0325 * math.sin(t), .444), "Rubber", rot=(0, 0, math.degrees(t)), bev=.001, seg=1) for t in [2 * PI * i / 16 for i in range(16)]]; a.lathe([(0, .006), (.016, .006), (.018, 0)], "Plastic", (.08, -.03, .4325), seg=20)
    # Engine: cowl with the pull starter, finned cylinder, crankcase.
    a.box((.20, .24, .20), (-.12, 0, .175), "CastIron", bev=.016, seg=3); [a.box((.135 - .02 * (i > 7), .20, .0035), (-.12, -.05, .235 + i * .0105), "HideAlloy", bev=.0008, seg=1) for i in range(10)]; a.box((.10, .13, .11), (-.12, -.05, .285), "HideAlloy", bev=.006)
    a.lathe([(0, .050), (.030, .050), (.050, .046), (.088, .034), (.098, .022), (.100, 0)], "HideGenPaint", (-.12, .120, .185), (-90, 0, 0), 44, rim=(3, 4)); [a.box((.0055, .004, .036), (-.12 + .066 * math.cos(t), .1605 , .185 + .066 * math.sin(t)), "Dark", rot=(0, math.degrees(-t) + 90, 0), bev=.0005, seg=1) for t in [2 * PI * i / 18 for i in range(18)]]
    a.box((.030, .014, .020), (-.06, .168, .232), "BlackSteel", bev=.004); a.tube([(-.052, .165, .232), (-.030, .186, .240)], .0022, "HideLace", seg=6); a.box((.052, .013, .013), (-.026, .190, .241), "Rubber", rot=(0, 20, 10), bev=.005, seg=3)
    # Alternator, silencer, air box, spark lead.
    a.lathe([(0, 0), (.070, 0), (.088, .012), (.092, .020), (.092, .155), (.084, .172), (.055, .180), (0, .180)], "HideAlloy", (.005, -.02, .175), (0, 90, 0), 44, rim=(1, 5)); [a.box((.11, .0035, .010), (.095, -.02 + .0935 * math.cos(t), .175 + .0935 * math.sin(t)), "HideAlloy", rot=(math.degrees(t) - 90, 0, 0), bev=.0008, seg=1) for t in [2 * PI * i / 30 for i in range(30)]]
    a.lathe([(0, 0), (.044, 0), (.050, .006), (.050, .17), (.044, .176), (0, .176)], "HideRust", (-.215, -.135, .215), (0, 90, 0), 32, rim=(1, 3)); a.tube([(-.215, -.135, .215), (-.262, -.135, .215), (-.300, -.135, .235)], .014, "HideRust", seg=14, bend=.02); [a.box((.14, .002, .010), (-.125, -.1865, .215 + k * .020), "Dark", bev=0) for k in (-1, 0, 1)]
    a.box((.12, .055, .11), (.12, -.155, .275), "Rubber", bev=.012, seg=3); a.tube(catmull([(-.10, -.10, .335), (-.06, -.15, .35), (-.02, -.16, .31), (.0, -.12, .25)], 8), .0036, "Rubber", seg=8); a.lathe([(0, 0), (.008, 0), (.008, .030), (0, .030)], "Rubber", (-.10, -.085, .320), (40, 0, 0), 12)
    # Panel.
    a.box((.235, .030, .200), (.145, .168, .225), "BlackSteel", bev=.005); f = .1835
    for k in range(2):
        x = .100 + k * .082; a.sheet(rr(.060, .060, .006, 4), [], .005, "Rubber", at=(x, f + .004, .190), rot=(90, 0, 180), bev=.001); a.lathe([(.0215, .0056), (.0215, -.010), (0, -.010)], "Dark", (x, f + .0005, .190), (-90, 0, 0), 28, inside=True); a.lathe([(.0215, .005), (.0235, .0062), (.0255, .005)], "Rubber", (x, f + .0005, .190), (-90, 0, 0), 28)
    a.lathe([(0, .0035), (.0195, .0035), (.0225, .006), (.0245, .0045), (.0245, 0)], "BlackSteel", (.092, f, .283), (-90, 0, 0), 30); flatlabel(a, "dial", .034, .0213, (.092, f + .0038, .283), (90, 0, 180)); a.box((.020, .012, .030), (.150, f + .003, .283), "HideValve", bev=.003, rot=(14, 0, 0)); a.lathe([(0, .004), (.005, .003), (.006, 0)], "HideValve", (.190, f, .290), (-90, 0, 0), 12); flatlabel(a, "genplate", .095, .050, (.0, .1205 + .0845, .395 - .010), (90, 0, 180)) if False else flatlabel(a, "genplate", .11, .058, (.10, .1708, .398), (90, 0, 180))
    a.lathe([(0, 0), (.017, 0), (.020, .004), (.020, .030), (.012, .042), (0, .042)], "Rubber", (.100, f + .003, .190), (-90, 0, 0), 22)        # a plug is in
    a.hull((.60, .43, .46), (0, 0, .23)); a.done("boxes", ao=.06, paint=lambda p, n, r, g, s: (r, max(g, .55 * ss(.12, 0, p.z), .5 * max(0, ns(p, 9, 3)))))


def cable(name, pts, r, mat, n=12, seg=10, ends=None, collide="hull", **k):
    a = A(name); a.tube(catmull(pts, n), r, mat, seg=seg, **k)
    if ends: ends(a)
    a.done(collide, ao=0); return a


@asset
def FuelCan():
    """Ten litres, red paint gone dull. Origin on the floor, broad side to y."""
    a = A("SM_HideFuelCan"); w, d, h = .30, .135, .34; a.box((w, d, h - .03), (0, 0, (h - .03) / 2), "HideRedPaint", bev=.022, seg=4, sub=(.02, None, .02), warp=dents(((.05, -.0675, .12), .10, (0, .010, 0)), ((-.1, .0675, .2), .08, (0, -.007, 0))))
    for s in (-1, 1):
        for t in (-1, 1): q = [(-.095, .045), (.095, .235)] if t > 0 else [(-.095, .235), (.095, .045)]; a.tube([(q[0][0], s * (d / 2 - .0010), q[0][1]), (0, s * (d / 2 - .0010), .14), (q[1][0], s * (d / 2 - .0010), q[1][1])], .0055, "HideRedPaint", seg=10)
    a.tube([(0, -d / 2 - .0015 + .0675 + .0675 * 0, .006)] * 1 + [(0.0, 0, .006)], .001, "HideRedPaint") if False else None
    for y in (-.036, 0, .036): a.tube([(-.085, y, h - .035), (-.070, y, h + .002), (.030, y, h + .002), (.045, y, h - .035)], .0070, "HideRedPaint", seg=12, bend=.016)
    a.lathe([(0, 0), (.021, 0), (.021, .022), (.025, .024), (.025, .036), (.022, .039), (0, .039)], "HideSteelWorn", (.105, 0, h - .036), (0, 24, 0), 24, rim=(3, 4)); a.hull((w, d, h), (0, 0, h / 2)); a.done("boxes", ao=.05)


@asset
def WaterCan():
    """Twenty litres, plastic gone yellow. .345 x .165 x .46, origin on the floor."""
    a = A("SM_HideWaterCan"); w, d, h = .345, .165, .40
    def sh(p):
        p = V(p); q = ss(.14, .05, abs(p.x)) * ss(.03, .10, p.z) * ss(.37, .30, p.z); p.y *= 1 - .0 * q; s = 1 if p.y > 0 else -1; e = abs(abs(p.x) - abs((p.z - .20) * .78)); x_ = ss(.036, .006, e) * ss(.145, .125, abs(p.x)) * ss(.038, .055, p.z) * ss(.365, .345, p.z); pan = ss(.150, .140, abs(p.x)) * ss(.030, .042, p.z) * ss(.378, .366, p.z)
        if abs(p.y) > d / 2 - .012: p.y -= s * (.0075 * pan - .0065 * x_ - .006 * pan * ns(p, 5, 2))
        return p
    a.box((w, d, h), (0, 0, h / 2), "HideCan", bev=.026, seg=5, sub=(.0065, None, .0065), warp=sh)
    for y, z, t in ((0, h, 1),): a.tube([(-.115, 0, h - .015), (-.095, 0, h + .050), (.045, 0, h + .050), (.070, 0, h - .015)], .0135, "HideCan", seg=18, bend=.035); a.box((.10, .012, .03), (-.02, 0, h + .004), "HideCan", bev=.004) if False else None
    a.lathe([(0, 0), (.026, 0), (.026, .012), (.033, .013), (.034, .016), (.034, .038), (.031, .042), (0, .042)], "HideCap", (.122, 0, h - .010), (0, 12, 0), 36, rim=(4, 5)); [a.box((.003, .004, .020), tuple(xf((.122, 0, h - .010), (0, 12, 0)) @ V((.0342 * math.cos(t), .0342 * math.sin(t), .027))), "HideCap", rot=(0, 12, math.degrees(t)), bev=.0008, seg=1) for t in [2 * PI * i / 20 for i in range(20)]]
    a.lathe([(0, 0), (.010, 0), (.010, .012), (0, .012)], "HideCap", (-.145, .0, h - .006), seg=16); a.hull((w, d, h + .03), (0, 0, h / 2 + .015)); a.done("boxes", ao=.05, paint=lambda p, n, r, g, s: (r, max(g, .75 * ss(.16, 0, p.z) * (.6 + .6 * ns(p, 12, 2)))))


# ================================================================ shelf, kitchen, things

@asset
def Shelf():
    """Slotted angle and tin shelves, 1.2 x .40 x 1.86, back at y = 0, front at -y. Boards at LEVELS."""
    a = A("SM_HideShelf"); w, d, h = 1.2, .40, 1.86
    for sx in (-1, 1):
        for y, sy in ((-.003, -1), (-d + .003, 1)):
            x = sx * w / 2; k = dict(bev=.0006, seg=1, grain="z"); a.box((.038, .0022, h), (x - sx * .019, y - sy * .000, h / 2), "HideShelfPaint", **k); a.box((.0022, .038, h), (x, y + sy * .019, h / 2), "HideShelfPaint", **k)
            for i in range(37):
                z = .035 + i * .05
                for o_ in (-1, 1): a.add(_plane(.0065, .020 if i % 2 else .0095), "Dark", xf((x - sx * .0245, y + o_ * .00118, z), (90 * (1 if o_ < 0 else -1), 0, 0)), offset=False); a.add(_plane(.0095 if i % 2 else .020, .0065), "Dark", xf((x + o_ * .00118, y + sy * .0245, z), (0, 90 * o_, 0)), offset=False)
            a.box((.040, .040, .012), (x - sx * .014, y + sy * .014, .006), "Rubber", bev=.002)
    for li, z in enumerate(LEVELS):
        sag = lambda p, li=li: V(p) + V((0, 0, (-.006 - .004 * (li == 1)) * (1 - min(1, abs(p[0]) / .6) ** 2) * ss(.02, .10, min(p[1] + d, -p[1] + .0))))
        a.box((w - .004, d - .008, .0012), (0, -d / 2, z), "HideShelfPaint", bev=0, sub=(.05, .05, None), warp=sag)
        for y in (-.0055, -d + .0055): a.box((w - .004, .0012, .032), (0, y, z - .0155), "HideShelfPaint", bev=.0003, seg=1, sub=(.05, None, None)); a.box((w - .006, .010, .0012), (0, y + (.005 if y < -.1 else -.005), z - .031), "HideShelfPaint", bev=0)
        for sx in (-1, 1):
            for y in (-.012, -d + .012):
                for q in (-.006, -.024): a.lathe([(0, .0045), (.0042, .0045), (.0055, .0030), (.0055, 0)], "Steel", (sx * (w / 2 + .0008), y - (.0 if y > -.1 else 0), z + q), (0, 90 * sx, 0), 6)
    for s in (-1, 1): a.box((1.30 * 1.0, .018, .0022), (0, -.0015, 1.0), "HideShelfPaint", rot=(0, s * 38, 0), bev=.0005, seg=1) if False else None
    a.tube([(-w / 2 + .01, -.002, .25), (w / 2 - .01, -.002, 1.55)], .003, "HideShelfPaint", seg=8); a.tube([(w / 2 - .01, -.002, .25), (-w / 2 + .01, -.002, 1.55)], .003, "HideShelfPaint", seg=8)
    [a.hull((w, d, .035), (0, -d / 2, z - .0155)) for z in LEVELS]; [a.hull((.04, d, h), (s * w / 2, -d / 2, h / 2)) for s in (-1, 1)]; a.done("boxes", ao=.06)


def jar(name, fill, lid="HideTinMetal"):
    a = A(name); r, h = .042, .125; prof = [(0, .003), (.030, .003), (.037, .0), (r, .006), (r, .088), (.039, .098), (.033, .106), (.033, .118)]; a.lathe(prof, "Glass", seg=44, rim=(1, 2))
    a.lathe([(.0345, .108), (.0365, .109), (.0365, .123), (.0340, .1255), (.029, .1250), (0, .1245)], lid, seg=44, rim=(1, 2, 3)); fill(a, .039); a.done("hull", ao=.02)
@asset
def JarNails():
    def fill(a, r):
        a.lathe([(0, .0048), (r - .004, .005), (r - .003, .055), (.02, .062), (0, .060)], "HideRust", seg=24, warp=wobble(.003, 60))
        for i in range(210):
            t, z, l = rnd.uniform(0, 2 * PI), rnd.uniform(.010, .066), rnd.uniform(.018, .030); q = r - .0025 if i < 170 else rnd.uniform(0, r * .7); z = z if i < 170 else rnd.uniform(.058, .068); a.box((l, .0017, .0017), (q * math.cos(t) * .94, q * math.sin(t) * .94, z), rnd.choice(("Steel", "HideRust", "Steel")), rot=(0, rnd.uniform(-75, 75), math.degrees(t) + 90 + rnd.uniform(-12, 12)), bev=0)
    jar("SM_HideJarNails", fill)
@asset
def JarFood():
    def fill(a, r):
        a.lathe([(0, .005), (r - .001, .005), (r - .0005, .010), (r - .0005, .0795), (0, .080)], "HideBrine", seg=32)
        for i in range(46): t, z = rnd.uniform(0, 2 * PI), rnd.uniform(.016, .078); s = rnd.uniform(.007, .011); a.lathe([(0, -s), (s * .7, -s * .7), (s, 0), (s * .7, s * .7), (0, s)], "HidePickle", ((r - s * .78) * math.cos(t), (r - s * .78) * math.sin(t), z), (rnd.uniform(0, 90), rnd.uniform(0, 90), 0), 9, warp=wobble(.0016, 130, i))
    jar("SM_HideJarFood", fill, "HideCap")


@asset
def Tools():
    """Hammer, spanner, pliers and a roll of tape: each on its own, lying, origin under it."""
    a = A("SM_HideHammer"); pts = [(-.16 + .03 * i, 0, .0135) for i in range(10)]; a.tube(pts, lambda t: .0125 + .0026 * math.sin(t * 7 - .4) - .002 * t, "HideHandle", seg=16, warp=lambda p: V((p.x, p.y * .78, p.z))); M = (.128, 0, .0155)
    a.box((.024, .052, .025), (.128, .004, .0155), "HideSteelWorn", bev=.004); a.lathe([(0, 0), (.0135, 0), (.0150, .002), (.0150, .016), (.0115, .022), (.0115, .030)], "HideSteelWorn", (.128, -.052, .0155), (-90, 0, 0), 22, rim=(1, 2)); a.loft([[(.128 + sx * .012, .028, .0155 + sz * .0125) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(.128 + sx * .012, .060, .0155 + sz * .007) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(.128 + sx * .012, .080, .0155 + sz * .0016) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], "HideSteelWorn", wear=(1,)); a.done("hull", ao=.02)
    a = A("SM_HideSpanner"); o = []; L_ = .105
    def jaw(cx, s, r, g): return [(cx + s * r * math.cos(t), r * math.sin(t)) for t in [math.radians(q) for q in (200, 235, 270, 300, 325)]] + [(cx + s * r * .95, -g), (cx - s * .002, -g), (cx - s * .002, g), (cx + s * r * .95, g)] + [(cx + s * r * math.cos(t), r * math.sin(t)) for t in [math.radians(q) for q in (35, 60, 90, 125, 160)]]
    p1 = jaw(L_, 1, .019, .0085); p2 = jaw(-L_, -1, .016, .0070); a.sheet(p1 + p2, [], .0065, "HideSteelWorn", bev=.0012, rot=(0, 0, 0)); a.done("hull", ao=.01)
    a = A("SM_HidePliers")
    for s in (-1, 1): a.tube(catmull([(.005, s * .004, .007), (-.030, s * .014, .007), (-.075, s * .024, .007), (-.125, s * .022, .007)], 8), lambda t: .0062, "HideValve", seg=12); a.loft([[(.0, s * .012 - .002 * s, z) for z in (.001, .014)] + [(.0, -s * .002, z) for z in (.014, .001)], [(.030, s * .010, z) for z in (.002, .013)] + [(.030, s * .0006, z) for z in (.013, .002)], [(.062, s * .0055, z) for z in (.004, .011)] + [(.062, s * .0006, z) for z in (.011, .004)]], "HideSteelWorn")
    a.lathe([(0, .0172), (.006, .0168), (.0092, .0148), (.0095, .0), (0, 0)], "HideSteelWorn", seg=24, rim=(1,)); a.done("hull", ao=.01)
    a = A("SM_HideTapeRoll"); a.lathe([(.038, 0), (.052, 0), (.0525, .002), (.0525, .046), (.052, .048), (.038, .048)], "HideTape", seg=48, rim=(1, 3)); a.lathe([(.038, .048), (.0365, .048), (.0365, 0), (.038, 0)], "HideCard", seg=40, inside=False); a.done("hull", ao=.03)


@asset
def Saw():
    """A bow saw, to hang on a nail: grip up, origin at the nail."""
    a = A("SM_HideSaw"); a.tube(catmull([(-.30, -.016, -.10), (-.29, -.016, -.02), (-.16, -.016, .012), (.06, -.016, .004), (.24, -.016, -.05), (.30, -.016, -.135)], 10), .0095, "HideRedPaint", seg=14); n = 120; b = [(-.30, -.122), (.30, -.122)] ; teeth = [(.30 - .60 * i / n, -.140 - (.0048 if i % 2 else 0)) for i in range(n + 1)]
    a.sheet([(-.30, -.118), (.30, -.131)][::1] + [(x, z - .006) for x, z in teeth], [], .0010, "HideSteelWorn", at=(0, -.0155, 0), rot=(90, 0, 0), bev=0); [a.bolt((s * .292, -.026, -.125), (90, 0, 0), .006) for s in (-1, 1)]; a.done("hull", ao=.02)


@asset
def Rope():
    """A coil, tied. Origin under it."""
    a = A("SM_HideRope"); P = []; n = 7
    for i in range(n * 72 + 1): t = 2 * PI * i / 72; k = i / 72; P.append((( .105 + .012 * math.sin(k * 2.4) + .010 * ns((k * 1.3, math.cos(t), math.sin(t)))) * math.cos(t), (.085 + .010 * math.cos(k * 1.9)) * math.sin(t), .0075 + .0058 * k + .010 * abs(ns((math.cos(t), math.sin(t), k * .7)))))
    for s in (0, PI): Q = []; [Q.append(V(p) + V((math.cos(i * .55 + s) * .0032 * math.cos(2 * PI * i / 72), math.cos(i * .55 + s) * .0032 * math.sin(2 * PI * i / 72), math.sin(i * .55 + s) * .0032))) for i, p in enumerate(P)]; a.tube(Q, .0040, "HideLace", seg=6)
    for q in (.4, 3.4): c = V((.103 * math.cos(q), .085 * math.sin(q), .030)); d_ = V((math.cos(q), math.sin(q), 0)); a.tube([c + d_ * .022 * math.cos(t) + V((0, 0, .030 * math.sin(t))) for t in [2 * PI * i / 14 for i in range(14)]], .0036, "HideLace", seg=6, closed=True)
    a.done("hull", ao=.04)


@asset
def Toolbox():
    """A cantilever box, shut, .42 x .20 x .22. Origin under it."""
    a = A("SM_HideToolbox"); w, d, h = .42, .20, .17; a.box((w, d, h * .55), (0, 0, h * .275), "HideRedPaint", bev=.004, sub=(.03, None, .03), warp=dents(((.12, -d / 2, .05), .06, (0, .006, 0))))
    for s in (-1, 1):
        a.box((w, d / 2 - .002, .034), (0, s * d / 4, h * .55 + .0175), "HideRedPaint", bev=.003); a.box((w - .004, d / 2 - .002, .034), (0, s * d / 4, h * .55 + .053), "HideRedPaint", bev=.003)
        a.add(_bx((w, d / 2 + .004, .002), .0006), "HideRedPaint", xf((0, s * (d / 4 + .001), h * .55 + .0775), (-s * 7, 0, 0)))
        for e in (-1, 1): a.box((.0025, .016, .075), (e * (w / 2 + .0015), s * d * .30, h * .55 + .030), "Steel", rot=(s * 18, 0, 0), bev=.0005); [a.bolt((e * (w / 2 + .003), s * (d * .30 + q), h * .55 + .030 + r_), (0, 90 * e, 0), .004) for q, r_ in ((-.010, .03), (.010, -.03))]
        a.tube([(-.13, s * .012, h * .55 + .078), (-.13, s * .012, h * .55 + .108), (.13, s * .012, h * .55 + .108), (.13, s * .012, h * .55 + .078)], .0055, "Steel", seg=10, bend=.014)
    a.hull((w, d, .18), (0, 0, .09)); a.done("boxes", ao=.04)


@asset
def Cabinet():
    """A workshop cupboard, its doors dented, now the kitchen. Back at +x... front at -x, .92 along y, .44 deep, .84 high."""
    a = A("SM_HideCabinet"); w, d, h = .92, .44, .84; dn = dents(((-d, -.2, .3), .18, (.010, 0, 0)), ((-d, .28, .55), .12, (.007, 0, 0)))
    a.box((d - .022, w, h - .06), (-d / 2 + .011, 0, .05 + (h - .06) / 2), "HideCabPaint", bev=.003); a.box((d + .006, w + .012, .022), (-d / 2, 0, h - .011), "HideCabPaint", bev=.004, sub=(.04, .04, None), warp=dents(((-.3, .2, h), .10, (0, 0, -.003)))); a.box((d - .05, w - .02, .055), (-d / 2 + .02, 0, .0275), "BlackSteel", bev=.002)
    for s in (-1, 1):
        a.sheet(rr(w / 2 - .010, h - .10, .004, 3, s * w / 4, .065 + (h - .10) / 2), [], .018, "HideCabPaint", at=(-d + .020, 0, 0), rot=(90, 0, -90), bev=.003, sub=(.03, .03, None), warp=lambda p, s=s: dn(p)) if False else a.box((.018, w / 2 - .008, h - .10), (-d + .010, s * w / 4, .065 + (h - .10) / 2), "HideCabPaint", bev=.003, sub=(None, .025, .025), warp=dn)
        [a.box((.002, .10, .0035), (-d + .0005, s * w / 4, .68 + k * .012), "Dark", bev=0) for k in range(5)]; a.box((.014, .012, .090), (-d - .009, s * .034, .50), "Steel", bev=.003); [a.lathe([(0, -.018), (.005, -.018), (.005, .018), (0, .018)], "Steel", (-d + .003, s * (w / 2 - .001), z), seg=10) for z in (.16, .70)]
    a.lathe([(0, 0), (.008, 0), (.008, .006), (0, .006)], "Steel", (-d, .034, .60), (0, -90, 0), 16); flatlabel(a, "photo", .150, .115, (-d - .0012, -.22, .50), (90, 2, -90), n=(8, 8), bend=lambda x, y: .0016 * ns((x * 18, y * 18, 2)) + .016 * max(0, x / .075 * .6 - y / .057 * .6 - .55) ** 2)
    strap(a, [(-d - .0012, -.25, .562), (-d - .0014, -.19, .560)], .018, .0005, "HideTape", side=(0, 0, 1), n=3); a.hull((d, w, h), (-d / 2, 0, h / 2)); a.done("boxes", ao=.07, paint=lambda p, n, r, g, s: (r, max(g, .55 * ss(.15, 0, p.z), .5 * ss(h - .03, h, p.z) * max(0, ns(p, 5, 3)))))


@asset
def Line():
    """The clothes line: from the pillar's hook to a nail beside the window. Room space."""
    a = A("SM_HideLine"); P0, P1 = V((PX + .02, PY - .21, 2.15)), V(LINE_END); n = 40; a.tube([P0.lerp(P1, i / n) - V((0, 0, .075 * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], .0024, "HideLace", seg=7); a.tube(catmull([P1, P1 + V((.012, .01, -.03)), P1 + V((.02, .0, -.16)), P1 + V((.005, .01, -.21))], 6), .0024, "HideLace", seg=7); a.lathe([(0, 0), (.0022, 0), (.0022, .06), (.0055, .061), (.0055, .063), (0, .064)], "HideRust", (LINE_END[0], -.005, LINE_END[2] - .004), (-82, 0, 0), 10); a.done("hull", ao=0)

def on_line(t): P0, P1 = V((PX + .02, PY - .21, 2.15)), V(LINE_END); return P0.lerp(P1, t) - V((0, 0, .075 * 4 * t * (1 - t)))
def peg(a, at, yaw=0): M = xf(at, (0, 0, yaw)); [a.add(_bx((.0095, .0045, .070), .0012), "HideBoardPale", M @ xf((0, s * .0045, .006), (s * 4, 0, 0))) for s in (-1, 1)]; a.tube([M @ V((.0058, -.006, .012)), M @ V((.0058, .006, .012))], .0016, "Steel", seg=6); a.tube([M @ V((-.0058, -.006, .012)), M @ V((-.0058, .006, .012))], .0016, "Steel", seg=6)


@asset
def Shirt():
    """Hung by its hem to dry, sleeves down. The line runs along x through the origin."""
    a = A("SM_HideShirt"); half = [(.25, 0, 1), (.245, .40, 1), (.40, .20, 1), (.60, .07, 0), (.675, .165, 1), (.46, .40, 1), (.30, .615, 1), (.215, .655, 1), (.095, .68, 0), (.055, .645, 0)]
    O = half + [(0, .63, 0)] + [(-x, y, 0) for x, y, _ in half[::-1]]; w = [q[2] for q in half] + [0]; m = [w[i] for i in range(len(half) - 2, -1, -1)]; O = [(*q[:2], w[i] if i < len(half) else 0) for i, q in enumerate(O)]
    for i in range(len(half)): O[len(half) + 1 + i] = (*O[len(half) + 1 + i][:2], half[len(half) - 2 - i][2] if i < len(half) - 1 else 0)
    o = garment("shirt", O, .015)
    for v in o.data.vertices: v.co = V((v.co.x * .95, v.co.y + .004 * math.sin(v.co.x * 21 + v.co.z * 6), .004 - v.co.z))
    hooks = (-.222, .0, .212); group(o, "pin", lambda c: 1 if c.z > -.012 and min(abs(c.x - h) for h in hooks) < .012 else 0)
    simulate(o, 80, pin="pin", stiff=10, bend=.12, mass=.25, quality=7, gap=.003, air=2, selfhit=False)
    pl = patch(o, lambda u, v: abs(u - 2) < .020 and v > .02, .0016, .0014); pk = patch(o, lambda u, v: .06 < u - 2 < .17 and .37 < v < .50, .0016, .0014); a.mesh(pl, "HideCotton"); a.mesh(pk, "HideCotton"); thicken(o, .0015); a.mesh(o, "HideCotton"); drop(pl, pk, o)
    [peg(a, (h, 0, -.004)) for h in hooks]; a.done("hull", ao=.07, sharp=80)


@asset
def Socks():
    """Two pairs of wool socks and a cloth. The line runs along x through the origin."""
    a = A("SM_HideSocks")
    for k, x in enumerate((-.22, -.12, .01, .115)):
        prof = [(.0, .042, 0), (-.06, .040, 0), (-.14, .039, .002), (-.20, .041, .006), (-.235, .046, .020), (-.262, .044, .050), (-.275, .036, .085), (-.285, .034, .125), (-.290, .030, .160), (-.289, .016, .182)]; m_ = "HideWool" if k < 2 else "HideWoolGrey"; loops = []; fl = 1 if k % 2 else -1
        for i in range(37):
            t = i / 36 * (len(prof) - 1); j = min(len(prof) - 2, int(t)); z, r, y = (mix(prof[j][q], prof[j + 1][q], ss(0, 1, t - j) * .5 + (t - j) * .5) for q in range(3)); tilt = ss(4, 6, t) * 1.2
            loops.append([(x + r * math.cos(q) * 1.0 + .003 * ns((z * 20, q, k)), y * fl * 1.0 + (.0075 + .002 * math.sin(z * 60)) * math.sin(q) * math.cos(tilt) + .010 * ns((z * 5, k, 0)), z + (.0075) * math.sin(q) * -math.sin(tilt) * fl * 1.0 + .012) for q in [2 * PI * n / 20 for n in range(20)]])
        a.loft(loops, m_, cap=(True, True)); peg(a, (x, 0, 0))
    o = grid("cl", .34, .62, .012, lambda u, v: (.22 + u, (.006 if v > .30 else -.006) + .004 * math.sin(u * 30), -abs(v - .30) + .004)); group(o, "pin", lambda c: 1 if c.z > -.006 else 0); simulate(o, 60, pin="pin", stiff=12, bend=.2, mass=.3, quality=7, gap=.003, air=2); thicken(o, .0024); a.mesh(o, "HideTowel"); drop(o); [peg(a, (x, 0, 0)) for x in (.25, .52)]; a.done("hull", ao=.06, sharp=80)


@asset
def Cards():
    """A game nobody will finish: the deck, two hands put down, what was played. Origin on the crate top."""
    a = A("SM_HideCards"); cw, ch, t = .0585, .0885, .00032
    def card(x, y, z, yaw, face, tilt=0, curl=.001): flatlabel(a, f"card{face}", cw, ch, m=xf((x, y, z + t), (tilt, 0, yaw)), n=(4, 6), bend=lambda u, v: curl * ((u / .029) ** 2 + (v / .044) ** 2), t=t, back="HidePaper")
    for i in range(22): a.add(_bx((cw - .0002, ch - .0002, t * .9), .00008), "HidePaper", xf((.02 + rnd.uniform(-.0009, .0009), .01 + rnd.uniform(-.0009, .0009), t * (i + .5)), (0, 0, 6 + rnd.uniform(-1.6, 1.6)))) if i else None
    card(.02, .01, t * 22, 7.5, 0, curl=.0007)
    for i, f in enumerate((3, 6, 2)): card(-.058 + i * .009, .006 + i * .006, t * i * 1.6, -14 + i * 19, f)
    for i, f in enumerate((1, 4, 7, 5, 2)): card(-.12 + i * .021, -.112 + .006 * abs(i - 2), .0004 + t * i * 1.4, 22 - i * 10, f, curl=.0014)
    for i in range(5): card(.055 + i * .004, .112 - i * .002, t * i * 1.3, 178 + i * 3.5, 0)
    for k, (x, y) in enumerate(((.145, -.06), (.150, -.035), (.128, -.045), (.16, .06), (.142, .075), (-.15, .04), (-.165, .06))): a.add(_lathe([(0, .0018), (.0085, .0018), (.0095, .0012), (.0095, 0)], 8), "HideCard" if k % 2 else "HideBrass", xf((x, y, 0), (0, 0, k * 20)))
    a.done("hull", ao=0)


@asset
def Books():
    """Four paperbacks, read many times, swollen with damp. A stack; and one laid open on its face."""
    def book(a, M, i, w=.112, h=.178, t=.022, seed=0):
        sw = lambda x, y: 1 + .22 * ss(-.2, .5, x / w) + .05 * ns((x * 20, y * 20, seed)); n, m_ = 10, 12; b = bmesh.new(); P = {}
        for s in (-1, 1):
            for j in range(m_ + 1):
                for q in range(n + 1): x, y = w * (q / n - .5), h * (j / m_ - .5); P[s, q, j] = b.verts.new((x * .985 + .001, y * .985, s * (t / 2 - .0006) * sw(x, y) + .0012 * ns((x * 12, y * 12, seed), 1, 2)))
        for j in range(m_):
            for q in range(n): b.faces.new([P[1, q, j], P[1, q + 1, j], P[1, q + 1, j + 1], P[1, q, j + 1]]); b.faces.new([P[-1, q, j + 1], P[-1, q + 1, j + 1], P[-1, q + 1, j], P[-1, q, j]])
        for q in range(n): b.faces.new([P[-1, q, 0], P[-1, q + 1, 0], P[1, q + 1, 0], P[1, q, 0]]); b.faces.new([P[1, q, m_], P[1, q + 1, m_], P[-1, q + 1, m_], P[-1, q, m_]])
        for j in range(m_): b.faces.new([P[-1, n, j], P[-1, n, j + 1], P[1, n, j + 1], P[1, n, j]]); b.faces.new([P[1, 0, j], P[1, 0, j + 1], P[-1, 0, j + 1], P[-1, 0, j]])
        a.add(b, "PageEdge", M, grain="y"); top = lambda x, y: t / 2 * sw(x, y) + .0012 * ns((x * 12, y * 12, seed), 1, 2) + .010 * max(0, x / w + y / h * .7 - .66) ** 1.5
        flatlabel(a, f"cover{i}", w, h, m=M, n=(10, 12), bend=top, t=.0005, back="HidePaper"); flatlabel(a, f"cover{(i + 2) % 4}", w, h, m=M @ xf((0, 0, 0), (0, 180, 0)), n=(8, 8), bend=lambda x, y: t / 2 * sw(-x, y) - .0012 * ns((-x * 12, y * 12, seed), 1, 2) + .0004); flatlabel(a, f"spine{i}", h, t * 1.0, m=M @ xf((-w / 2 - .0004, 0, 0), (90, 0, -90)), n=(6, 2))
    # The spine strip is printed along the book, so its picture is turned a quarter.
    a = A("SM_HideBooks"); z = 0
    for k, (i, t, yaw) in enumerate(((1, .026, 4), (3, .018, -9), (0, .030, 12), (2, .016, -22))): z += t / 2 * 1.12; book(a, xf((.004 * k, -.003 * k, z + .0008), (0, 0, yaw)), i, t=t, seed=k * 3, w=.112 if k % 2 else .118, h=.178 if k % 2 else .19); z += t / 2 * 1.12
    a.done("hull", ao=.02)
    a = A("SM_HideBookOpen")
    for s in (-1, 1): book(a, xf((s * .0555, 0, .0345), (0, s * 24 if s > 0 else -24, 0)) @ (Matrix.Identity(4) if s > 0 else Matrix.Scale(-1, 4, (1, 0, 0)) if False else xf((0, 0, 0), (0, 0, 180))), 3 if s > 0 else 4, t=.010 + .004 * (s > 0), seed=5 + s)
    strap(a, [(0, -.0865, .0585), (0, 0, .0590), (0, .0865, .0585)], .020, .0012, "HidePaper", side=(1, 0, 0), n=6)
    a.done("hull", ao=.02)


@asset
def Cardboard():
    """Flattened boxes on the floor: somebody slept here until this morning. 1.95 x .85, along y."""
    a = A("SM_HideCardboard")
    def piece(w, h, at, yaw, seed, folds=()):
        nx, ny = int(w / .03), int(h / .03); f = lambda u, v: .006 + .010 * max(0, ns((u * 1.6, v * 1.6, seed), 1, 2)) + .022 * ss(.14, 0, min(u, w - u) + min(v, h - v)) * (seed % 2) + sum(.006 * max(0, 1 - abs(v - q) / .035) for q in folds) - .0035 * ss(.16, .0, math.hypot(u - w * .5, v - h * .45) * .5)
        o = grid("cb", w, h, .024, lambda u, v: (u - w / 2, v - h / 2, f(u, v))); thicken(o, .0042); a.mesh(o, "HideCard", xf(at, (0, 0, yaw))); drop(o)
    piece(.80, 1.12, (.0, -.42, 0), 2, 1, (.28, .84)); piece(.74, 1.00, (.03, .46, .0045), -4, 2, (.5,)); piece(.36, .60, (-.16, .02, .0095), 9, 4)
    strap(a, [(-.36, .0, .016), (-.1, .03, .022), (.14, .02, .022), (.37, .045, .016)], .048, .0005, "HideTape", side=(0, 1, 0), n=6, wave=.001); a.done("mesh", ao=.04, sharp=70, paint=lambda p, n, r, g, s: (r, max(g, .9 * max(0, ns((p.x * 2.2, p.y * 2.2, 3), 1, 4)))))


@asset
def Carton():
    """A cardboard box, open, half packed, .42 x .32 x .30. Origin on the floor."""
    a = A("SM_HideCarton"); w, d, h, t = .42, .32, .30, .0042; wb = wobble(.004, 5, 2); k = dict(bev=.0008, seg=1, sub=(.03, .03, .03), warp=wb)
    for s in (-1, 1): a.box((w, t, h), (0, s * d / 2, h / 2), "HideCard", **k); a.box((t, d, h), (s * w / 2, 0, h / 2), "HideCard", **k)
    a.box((w, d, t), (0, 0, t / 2), "HideCard", bev=0); flatlabel(a, "carton", .30, .14, (0, -d / 2 - t / 2 - .0012, .15), (90, 0, 0), n=(10, 6)); flatlabel(a, "carton", .30, .14, (0, d / 2 + t / 2 + .0012, .15), (90, 0, 180), n=(10, 6))
    for s, ang in ((-1, 128), (1, 152)): a.box((w - .004, d / 2, t), (0, 0, 0), "HideCard", bev=.0008, seg=1, sub=(.03, .03, None), m=None) if False else a.add(_slab(w - .004, d / 2, t, 10, 5), "HideCard", Matrix.Translation((0, s * d / 2, h)) @ Matrix.Rotation(math.radians(-s * (180 - ang) if False else s * (ang - 180)), 4, "X") @ xf((0, s * d / 4, 0)), warp=wobble(.006, 6, s))
    for s, ang in ((-1, 100), (1, 140)): a.add(_slab(w / 2 - .05, d - .006, t, 5, 8), "HideCard", Matrix.Translation((s * w / 2, 0, h)) @ Matrix.Rotation(math.radians(-s * (ang - 180)), 4, "Y") @ xf((s * (w / 4 - .025), 0, 0)), warp=wobble(.006, 6, s + 4))
    f = grid("cloth", w - .02, d - .02, .012, lambda u, v: (u - w / 2 + .01, v - d / 2 + .01, .215 + .035 * ns((u * 6, v * 6, 4), 1, 3) + .012 * math.sin(u * 26 + v * 14))); thicken(f, .006); a.mesh(f, "HideWoolGrey"); drop(f)
    a.box((.13, .19, .035), (.09, .02, .262), "HideRedPaint", rot=(12, 14, 20), bev=.003); a.hull((w, d, h), (0, 0, h / 2)); a.done("boxes", ao=.08)


@asset
def Jacket():
    """A work coat on the pillar's hook. Origin at the hook; the pillar is at +x."""
    a = A("SM_HideJacket"); half = [(.30, 0, 1), (.285, .42, 1), (.385, .12, 1), (.415, -.005, 0), (.545, .03, 1), (.50, .20, 1), (.385, .60, 1), (.30, .735, 1), (.205, .775, 1), (.085, .815, 0), (.045, .785, 0)]
    O = [*half, (0, .775, 0)] + [(-x, y, half[len(half) - 2 - i][2] if i < len(half) - 1 else 0) for i, (x, y, _) in enumerate(half[::-1])]
    o = garment("coat", O, .0165, .016, slit=(0, .775))
    for v in o.data.vertices: u, s, z = v.co; v.co = V((-.045 + s * 1.2, u, z - .790))
    for v in o.data.vertices: v.co.x -= .10 * ss(.05, .5, abs(v.co.y)) * 0
    hook = block((.07, .016, .012), (-.035, 0, -.028), bev=.005); wall_ = block((.2, 1.6, 3), (.1035, 0, -.8), bev=0)
    group(o, "pin", lambda c: 1 if c.z > -.040 and abs(c.y) < .035 and c.x > -.045 else 0); simulate(o, 95, pin="pin", stiff=16, bend=.9, mass=.5, selfhit=True, quality=6, gap=.006, air=2)
    parts = [patch(o, w, .0035, .003) for w in (lambda u, v: .07 < u - 2 < .23 and .10 < v < .28, lambda u, v: -.23 < u - 2 < -.07 and .10 < v < .28, lambda u, v: .07 < u - 2 < .20 and .45 < v < .58, lambda u, v: 0 < u - 2 < .045 and .02 < v < .72, lambda u, v: v < .035, lambda u, v: v > .735 and abs((u + 1) % 2 - 1) < .12)]
    thicken(o, .0045); [a.mesh(q, "HideCoat") for q in (o, *parts)]; drop(o, *parts, hook, wall_)
    strap(a, [(-.028, -.030, -.034), (-.040, -.014, .010), (-.042, .014, .010), (-.028, .030, -.034)], .009, .002, "HideWebbing", side=(1, 0, 0), n=6); a.done("hull", ao=.08, sharp=75)


@asset
def Bucket():
    """Catches what the ceiling lets through. Galvanised, origin on the floor."""
    a = A("SM_HideBucket"); r0, r1, h = .105, .142, .255; dn = dents(((.12, .05, .12), .07, (-.012, -.005, 0)), ((-.10, -.09, .2), .05, (.006, .006, 0)))
    a.lathe([(0, .012), (r0 - .004, .012), (r0 - .002, 0), (r0 + .001, 0), (r0 + .002, .012)] + [(mix(r0, r1, z / h) + (.003 if abs(z - .17) < .008 else 0), z) for z in [.02 + .0115 * i for i in range(21)]] + [(r1 + .003, h), (r1 + .003, h + .006), (r1 - .002, h + .006), (r1 - .0025, h)] + [(mix(r0, r1, z / h) - .0018, z) for z in [.24 - .02 * i for i in range(12)]] + [(0, .014)], "HideZinc", seg=60, rim=(26, 27), warp=dn)
    a.lathe([(0, .115), (mix(r0, r1, .115 / h) - .002, .115)], "HideWaterDark", seg=48, warp=dn, offset=False)
    for s in (-1, 1): a.box((.006, .036, .040), (s * (r1 - .003), 0, h - .026), "HideZinc", bev=.002); a.lathe([(0, 0), (.006, 0), (.006, .004), (0, .005)], "HideZinc", (s * r1, 0, h - .022), (0, 90 * s, 0), 12)
    a.tube([(-r1 - .004, 0, h - .022)] + [(-(r1 + .010) * math.cos(t), -.128 * math.sin(t) * 1.15, h - .022 + .045 * math.sin(t)) for t in [PI * i / 24 for i in range(1, 24)]] + [(r1 + .004, 0, h - .022)], .0028, "HideZinc", seg=8); a.hull((.27, .27, h), (0, 0, h / 2)); a.done("boxes", ao=.06)


@asset
def Rug():
    """What is left of somebody's carpet, 1.7 x 1.15, one corner kicked up."""
    a = A("SM_HideRug"); o = grid("r", 1.70, 1.15, .0135, lambda u, v: (u - .85 + .010 * ns((v * 4, 0, 2)), v - .575 + .010 * ns((u * 4, 3, 0)), .0045 + .007 * max(0, ns((u * 2.4, v * 2.4, 7), 1, 3)) + .060 * ss(.30, 0, (1.70 - u) + v) ** 1.6 + .016 * math.exp(-((u * .8 + v * .5 - .62) / .030) ** 2) * ss(1.0, .6, v))); thicken(o, .006); me = o.data; uv_ = me.uv_layers[0].data; band = lambda u: any(abs(min(u, 1.70 - u) - c) < w_ for c, w_ in ((.16, .035), (.27, .012), (.33, .012)))
    for dark in (0, 1):
        q = obj("half", [v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons if band(sum(uv_[l].uv[0] for l in p.loop_indices) / len(p.loop_indices)) == bool(dark)]); qu = q.data.uv_layers.new(name="UV"); n_ = 0
        for p in me.polygons:
            if band(sum(uv_[l].uv[0] for l in p.loop_indices) / len(p.loop_indices)) == bool(dark):
                for l in p.loop_indices: qu.data[n_].uv = uv_[l].uv; n_ += 1
        a.mesh(q, "HideRugBand" if dark else "HideRug"); drop(q)
    drop(o)
    for s in (-1, 1):
        for i in range(86): y = -.565 + 1.13 * i / 85; l = rnd.uniform(.022, .050); z = .006 + (.030 * ss(.30, 0, y + .575) ** 1.6 if s > 0 else 0); a.tube([(s * .848, y, z), (s * (.848 + l * .5), y + rnd.uniform(-.006, .006), z * .6 + .002), (s * (.848 + l), y + rnd.uniform(-.012, .012), .0022 + z * .3 * (s > 0))], .0014, "HideLace", seg=4)
    a.done("mesh", ao=.04, sharp=80, paint=lambda p, n, r, g, s: (r, max(g * .6, .9 * max(0, ns((p.x * 2, p.y * 2, 5), 1, 4)))))


@asset
def Crumbs():
    """Plaster and paint that has come off the walls, along their feet and under the broken places. Room space."""
    a = A("SM_HideCrumbs"); b = bmesh.new(); spots = [((x, y), n, r) for (x, y), n, r in (((5.95, .12), 150, .26), ((7.45, 5.86), 70, .22), ((.75, 5.86), 80, .24), ((.14, 2.72), 170, .28), ((7.86, 1.15), 90, .24), ((5.75, 1.5), 190, .45), ((2.05, 4.45), 90, .35), ((4.2, 3.4), 130, .34))]; P = []
    for (x, y), n, r in spots:
        for _ in range(n): t, q = rnd.uniform(0, 2 * PI), abs(rnd.gauss(0, r)); P.append((x + q * math.cos(t), y + q * math.sin(t), min(.026, rnd.expovariate(1 / .0048) + .0016)))
    for _ in range(620): e = abs(rnd.gauss(0, .05)) + .008; s = rnd.randrange(4); u = rnd.uniform(.05, .95); P.append(((u * L, e), (u * L, W - e), (e, u * W), (L - e, u * W))[s] + (rnd.expovariate(1 / .0030) + .0012,))
    for x, y, s in P:
        if not (.004 < x < L - .004 and .004 < y < W - .004) or (abs(x - PX) < .17 and abs(y - PY) < .17) or (x > 7.75 and 2.5 < y < 3.5) or math.hypot(x - DRAIN[0], y - DRAIN[1]) < .2: continue
        c = bmesh.new(); bmesh.ops.create_icosphere(c, subdivisions=2 if s > .007 else 1, radius=s); fl = rnd.uniform(.35, .9); sd = rnd.random() * 99
        for v in c.verts: v.co = V((v.co.x * rnd.uniform(.9, 1.1), v.co.y * .8, v.co.z * fl)) * (1 + .45 * ns(v.co * (1 / s) * .9 + V((sd, 0, 0)), 1, 2))
        lo = min(v.co.z for v in c.verts); c.transform(xf((x, y, -lo - s * .06 - .001), (0, 0, rnd.uniform(0, 360)))); me = bpy.data.meshes.new("x"); c.to_mesh(me); c.free(); b.from_mesh(me); bpy.data.meshes.remove(me)
    a.add(b, "HideRubble"); a.done("mesh", ao=0, sharp=30, paint=lambda p, n, r, g, s: (0, max(g, .5 + .5 * ns(p, 7, 2))))


@asset
def Cables():
    """The generator's lead along the floor to a strip under the table, and its exhaust going out through the window. Room space."""
    g = GEN; M = xf(g[0], (0, 0, g[1])); p0 = M @ V((.100, .232, .190))
    a = A("SM_HideCable"); z = .0065; P = [M @ V((.100, .205, .190)), p0, M @ V((.104, .285, .150)), M @ V((.12, .34, .05)), M @ V((.16, .42, z)), (5.25, 1.35, z), (4.86, 1.72, z), (5.02, 2.30, z), (5.28, 2.85, z), (5.18, 3.50, z), (5.36, 4.10, z), (5.22, 4.62, z), (4.98, 5.02, z), (4.80, 5.30, z), (4.62, 5.42, z + .012)]
    a.tube(catmull(P, 12), .0052, "HideCableOrange", seg=10); lp = [(5.02 + .10 * math.cos(t) * (1 + .04 * t), 2.30 + .085 * math.sin(t) * (1 + .03 * t), z + .0014 * t) for t in [i * .35 for i in range(40)]]
    a.box((.30, .062, .040), (4.46, 5.43, .0215), "Plastic", bev=.006, rot=(0, 0, -4)); [a.lathe([(.017, .0005), (.017, -.008), (0, -.008)], "Dark", (4.36 + k * .055, 5.437 - k * .004, .0418), seg=20, inside=True) for k in range(4)]; [a.lathe([(.017, .0), (.019, .0012), (.021, .0)], "Plastic", (4.36 + k * .055, 5.437 - k * .004, .0416), seg=20) for k in range(4)]
    a.box((.045, .045, .050), (4.415, 5.433, .066), "Rubber", bev=.005); a.tube(catmull([(4.415, 5.433, .09), (4.40, 5.47, .16), (4.36, 5.52, .30), (4.33, 5.56, .52), (4.34, 5.565, .70), (4.37, 5.545, .775), (4.46, 5.50, .7665), (4.53, 5.46, .7655)], 8), .0028, "Rubber", seg=8); a.done("hull", ao=0)
    a = A("SM_HideExhaust"); e = M @ V((-.295, -.135, .232)); Q = catmull([e, M @ V((-.37, -.135, .27)), M @ V((-.50, -.22, .46)), (5.16, .14, .95), (4.86, .11, 1.50), (4.52, .11, 1.96), (4.30, .13, 2.16), (4.06, .06, 2.215), (4.00, -.08, 2.22), (4.00, -.24, 2.22)], 60); run = 0; R = []
    for i in range(len(Q)): run += (Q[i] - Q[i - 1]).length if i else 0; R.append(.0235 + .0024 * math.sin(run * 2 * PI / .0085))
    N = len(Q) - 1; a.tube(Q, lambda t: R[min(N, int(round(t * N)))], "HideFlex", seg=18); a.add(_band(.0265, .012, .002), "Steel", M @ xf((-.305, -.135, .238), (0, 90, 0))); strap(a, [(4.79, .07, 1.66), (4.74, .140, 1.69), (4.69, .142, 1.72), (4.63, .10, 1.75), (4.62, .006, 1.75)], .03, .001, "HideTape", side=(0, 0, 1), n=5)
    # The pane it leaves through is a piece of cardboard.
    a.box((.44, .006, .40), (3.96, -.176, 2.225), "HideCard", bev=.001, rot=(0, 1.2, 0), sub=(.04, None, .04), warp=wobble(.003, 8)); [strap(a, [(3.96 + s * .21, -.171, 2.06), (3.96 + s * .215, -.170, 2.38)], .045, .0006, "HideTape", side=(1, 0, 0), n=8, wave=.001) for s in (-1, 1)]; a.done("hull", ao=.03)



# ================================================================ the room
for fn in JOBS:
    if not ONLY or fn.__name__ in ONLY: print(fn.__name__, flush=True); kit.rnd.seed(fn.__name__); rnd.seed(fn.__name__); fn()
ns_room = dict(globals()); exec(compile(open(os.path.join(HERE, "room.py")).read(), "room.py", "exec"), ns_room)
have = {f[:-4] for f in os.listdir(OUT) if f.endswith(".fbx")}
miss = sorted({p["mesh"] for p in kit.PLACED if p["mesh"]} - have)
json.dump(kit.PLACED, open(os.path.join(OUT, "room.json"), "w"), indent=1)
print(f"room.json: {len(kit.PLACED)} entries; missing meshes: {miss}; never placed: {sorted(have - {p['mesh'] for p in kit.PLACED})}")
