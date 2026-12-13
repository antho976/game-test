"""The dugout, and the things men carry. Loose pieces stand on z 0 at the origin unless their comment says otherwise."""
from war_lib import *
O_, S_, B_ = "WarOlive", "Steel", "BlackSteel"
circle = lambda r, n=24, cx=0, cy=0: [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * PI, n + 1)[:-1]]


# ---------------------------------------------------------------- the dugout: middle at (0, 30), 3.0 x 3.6 x 2.1, modelled where it stands

def dugout():
    if not W_("SM_WarDugout"): return
    g = Geo("SM_WarDugout"); x0, x1, y0, y1, h = -1.5, 1.5, 28.2, 31.8, 2.1; DOOR = (-1.02, -.22, 1.86)
    def soil(o, u, v, seed):                                                               # what is behind the boards
        o, u, v = F(o), F(u), F(v); U, V = np.linalg.norm(u), np.linalg.norm(v); s, t = np.meshgrid(np.linspace(0, 1, int(U / .08)), np.linspace(0, 1, int(V / .08))); P = o + s[..., None] * u + t[..., None] * v; n = np.cross(u, v); n /= np.linalg.norm(n); d = .05 * fbm(P, .5, 4, seed) + .02 * ridged(P, .15, 2, seed + 1); g.grid(P + n * d[..., None], "WarEarth", np.stack([s * U, t * V], -1), np.stack([np.clip(.3 + noise(P, .5, seed + 2), 0, 1), np.clip(.45 + .4 * fbm(P, .4, 2, seed + 3), 0, 1), np.clip(.5 + .4 * fbm(P, .9, 2, seed + 4), 0, 1)], -1))
    e = .10; soil((x1 + e, y0 - e, -.1), (0, y1 - y0 + 2 * e, 0), (0, 0, h + .3), 1); soil((x0 - e, y1 + e, -.1), (0, y0 - y1 - 2 * e, 0), (0, 0, h + .3), 2); soil((x0 - e, y0 - e, -.1), (x1 - x0 + 2 * e, 0, 0), (0, 0, h + .3), 3); soil((x1 + e, y1 + e, -.1), (DOOR[1] - x1 - e, 0, 0), (0, 0, h + .3), 4); soil((DOOR[0], y1 + e, -.1), (x0 - e - DOOR[0], 0, 0), (0, 0, h + .3), 5); soil((x0 - e, y0 - e, h + .11), (0, y1 - y0 + 2 * e, 0), (x1 - x0 + 2 * e, 0, 0), 6)
    s, t = np.meshgrid(np.linspace(x0 - e, x1 + e, 50), np.linspace(y0 - e, y1 + e, 60)); P = np.stack([s, t, 0 * s], -1); P[..., 2] = -.028 + .016 * fbm(P, .4, 3, 8) + .03 * step(1.2, 1.55, np.abs(s)); g.grid(P, "WarMud", P[..., :2], np.stack([np.clip(.2 + .5 * fbm(P, .7, 2, 9), 0, 1), np.clip(.3 + .5 * fbm(P, .4, 2, 10), 0, 1), .5 + 0 * s], -1))
    # The way out: steps cut in the earth, going up into the dark.
    for k in range(5): patch(g, (DOOR[0] - .05, y1 + .12 + k * .30, k * .24), (.9, 0, 0), (0, 0, .24), "WarEarth", .06, .02, .3, 20 + k); patch(g, (DOOR[0] - .05, y1 + .12 + k * .30, (k + 1) * .24), (.9, 0, 0), (0, .30, 0), "WarMud", .06, .015, .3, 30 + k, .7)
    soil((DOOR[0] - .03, 33.6, -.1), (0, -1.75, 0), (0, 0, 2.6), 11); soil((DOOR[1] + .03, 31.85, -.1), (0, 1.75, 0), (0, 0, 2.6), 12); soil((DOOR[1] + .1, 33.55, 0), (-1.0, 0, 0), (0, 0, 2.6), 13); soil((DOOR[0] - .05, 31.85, 2.35), (0, 1.75, 0), (.9, 0, 0), 14)
    a = Asset("d"); z = .02
    for k in range(10):                                                                     # boards on three walls and round the door
        w = .205; zz = z + w / 2
        if k not in (4,): plank(a, 3.55, w - .012, .026, (x1 + .016, 30, zz), (90, rnd.uniform(-.5, .5), 90), nails=[(u, v) for u in (-1.7, -.6, .6, 1.7) for v in (-.05, .05)])
        else: plank(a, 1.5, w - .012, .026, (x1 + .016, 29.0, zz), (90, .6, 90), broken=(False, True)); plank(a, 1.75, w - .012, .026, (x1 + .020, 30.92, zz - .004), (90, -.8, 90), broken=(True, False))
        plank(a, 3.55, w - .012, .026, (x0 - .016, 30, zz), (90, rnd.uniform(-.5, .5), -90), nails=[(u, v) for u in (-1.7, -.6, .6, 1.7) for v in (-.05, .05)])
        if k != 7: plank(a, 2.98, w - .012, .026, (0, y0 - .016, zz), (90, rnd.uniform(-.5, .5), 180), nails=[(u, v) for u in (-1.4, 0, 1.4) for v in (-.05, .05)])
        else: plank(a, 1.9, w - .012, .026, (-.52, y0 - .016, zz), (90, 1.0, 180), broken=(True, False))
        plank(a, x1 - DOOR[1], w - .012, .026, ((x1 + DOOR[1]) / 2, y1 + .016, zz), (90, rnd.uniform(-.5, .5), 0), nails=[(u, v) for u in (-.75, .75) for v in (-.05, .05)]); plank(a, DOOR[0] - x0, w - .012, .026, ((x0 + DOOR[0]) / 2, y1 + .016, zz), (90, 0, 0))
        if zz > DOOR[2]: plank(a, .9, w - .012, .026, (sum(DOOR[:2]) / 2, y1 + .018, zz), (90, 0, 0))
        z += w
    for i, x in enumerate(np.arange(x0 + .02, x1, .222)): plank(a, 3.66, .212, .034, (x + .105, 30, h + .022 + (i % 2) * .004), (rnd.uniform(-.7, .7), 0, 90 + rnd.uniform(-.4, .4)), warp=.02)                        # the roof
    for y in (28.36, 29.45, 30.55, 31.64): log(a, (-1.62, y, h - .085), (1.62, y + rnd.uniform(-.03, .03), h - .075), .082, seg=18, rough=.11, taper=.93, mat="WarLog", step_=.12)
    for x, y in ((-1.40, 28.36), (1.40, 28.36), (-1.42, 29.45), (1.42, 29.45), (-1.42, 30.55), (1.42, 30.55), (-1.40, 31.64), (1.40, 31.64)): log(a, (x, y, -.12), (x + rnd.uniform(-.02, .02), y + rnd.uniform(-.015, .015), h - .16), .068, seg=16, rough=.11, taper=.95, step_=.12); a.box((.18, .16, .035), (x, y, h - .165), "WarPlank", bev=.004, rot=(0, 0, rnd.uniform(-9, 9)))
    None
    for x in DOOR[:2]: log(a, (x + (-.03 if x < -.6 else .03), y1 - .02, -.1), (x + (-.03 if x < -.6 else .03), y1 - .02, DOOR[2] + .08), .050, seg=14, rough=.1, step_=.12)
    log(a, (DOOR[0] - .14, y1 - .03, DOOR[2] + .06), (DOOR[1] + .14, y1 - .03, DOOR[2] + .05), .050, seg=14, rough=.1)
    for i, x in enumerate(np.arange(-1.30, 1.4, .26)):                                      # floor boards, laid loose on the mud
        if i in (4,): plank(a, 2.0, .20, .028, (x, 29.35, .000), (0, 0, 90 + rnd.uniform(-1, 1)), broken=(False, True)); continue
        plank(a, 3.42 + rnd.uniform(-.1, .1), .225, .028, (x, 30 + rnd.uniform(-.03, .03), -.002 + rnd.uniform(-.004, .004)), (rnd.uniform(-1, 1), 0, 90 + rnd.uniform(-.7, .7)), warp=.012, nails=((-1.5, -.05), (-1.5, .05), (1.5, -.05), (1.5, .05)))
    plank(a, .95, .17, .026, (-1.34, 29.95, 1.28), (0, 0, 90), nails=((-.4, 0), (.4, 0))); [a.sheet([(0, 0), (.15, 0), (0, -.16)], [], .022, "WarPlank", at=(-1.43, 29.95 + s * .34, 1.265), rot=(90, 0, 0), bev=.002) for s in (-1, 1)]   # a shelf
    for x, y, zz, yaw in ((.52, 28.215, 1.62, 0), (1.485, 30.95, 1.55, 90), (-1.485, 29.1, 1.6, -90)): a.tube([(x, y - .02, zz - .003), (x, y + .075, zz + .012)] if yaw == 0 else [(x + .02 * (1 if x > 0 else -1), y, zz - .003), (x - .075 * (1 if x > 0 else -1), y, zz + .012)], .0032, "WarRust", seg=8)                     # nails to hang things on
    fold(g, a, .16); g.done("mesh")
F = lambda *v: np.array(v[0] if len(v) == 1 else v, float)


def blanket():
    """Hangs in the doorway, nailed along its top: x 0 is the middle of the opening, z 0 the nails. The room is at -y."""
    if not W_("SM_WarDoorBlanket"): return
    w, h = 1.22, 1.98; o = kit.grid("c", w, h, .028, lambda u, v: ((u / w - .5) * 1.02, -.02 + .030 * math.sin(u / w * 7 * PI) * (.35 + v / h), -v)); top = [v.index for v in o.data.vertices if abs(v.co.z) < 1e-6]; pins = [i for i in top if min(abs(o.data.vertices[i].co.x - k) for k in (-.50, -.31, -.10, .12, .30, .51)) < .015]; o.vertex_groups.new(name="pin").add(pins, 1.0, "REPLACE"); kit.block((2.4, .16, 2.4), (0, .11, -1.1)); kit.block((3, 3, .1), (0, 0, -1.99)); kit.simulate(o, 60, "pin", stiff=18, bend=.9, mass=.5, selfhit=True, air=2); kit.smooth(o); kit.thicken(o, .004); g = Geo("SM_WarDoorBlanket"); me = o.data; V = np.array([v.co for v in me.vertices]); g.take(o, "WarBlanket", None, np.stack([0 * V[:, 0], np.clip(.15 + .7 * step(-1.2, -1.95, V[:, 2]) + .35 * fbm(V, .4, 3, 2), 0, 1), np.full(len(V), .5)], -1)); a = Asset("n"); [a.lathe([(0, 0), (.008, 0), (.009, .001), (.004, .0025), (0, .003)], "WarRust", (x, -.026, -.012), (90, 0, 0), 10) for x in (-.50, -.31, -.10, .12, .30, .51)]; fold(g, a, 0); g.done("none")


def bed():
    if not W_("SM_WarBed"): return
    # Lies along y, .72 wide, 1.95 long; the canvas is at .46 where one sits. The blanket is thrown back toward -y.
    a = Asset("SM_WarBed"); L, w, h = 1.95, .70, .44
    for s in (-1, 1): a.box((.036, L, .052), (s * w / 2, 0, h), "WarPlank", bev=.006, grain="y")
    for y in (-.86, 0, .86):                                                                # crossed legs on a bolt
        for s in (-1, 1): l = math.hypot(w * .86, h - .02); a.box((.044, .022, l + .03), (0, y + s * .012, h / 2), "WarPlank", bev=.004, grain="z", rot=(0, s * math.degrees(math.atan2(w * .86, h - .02)), 0))
        a.lathe([(0, 0), (.011, 0), (.011, .006), (0, .007)], S_, (0, y - .024, h / 2), (90, 0, 0), 6); a.lathe([(0, 0), (.012, 0), (.012, .003), (0, .003)], S_, (0, y + .024, h / 2), (-90, 0, 0), 16)
    for y in (-L / 2 + .02, L / 2 - .02): a.box((w, .030, .040), (0, y, h), "WarPlank", bev=.005)
    c = kit.grid("c", w + .10, L - .04, .035, lambda u, v: (u - (w + .10) / 2, v - (L - .04) / 2, h + .030)); c.vertex_groups.new(name="pin").add([v.index for v in c.data.vertices if abs(v.co.x) > w / 2 - .005 or abs(v.co.y) > L / 2 - .05], 1.0, "REPLACE"); kit.simulate(c, 40, "pin", stiff=25, bend=1, mass=1.1, shrink=-.035); kit.smooth(c); kit.thicken(c, .0024); a.mesh(c, "WarCanvas")
    for s in (-1, 1):                                                                       # the canvas is nailed round the rails
        a.box((.0035, L - .06, .055), (s * (w / 2 + .0195), 0, h + .002), "WarCanvas", bev=.001, grain="y"); [a.lathe([(0, 0), (.006, 0), (.005, .0018), (0, .0025)], S_, (s * (w / 2 + .0215), y, h + .004), (0, 90 * s, 0), 10) for y in np.arange(-.9, .95, .12)]
    a.hull((w, L, .47), (0, 0, .235)); a.done("boxes", ao=.10)
def bedding():
    if not W_("SM_WarBedding"): return
    h = .44; g = Geo("SM_WarBedding"); bl = [kit.block((.70, 1.95, .05), (0, 0, h + .000), bev=.012)]; bl[0].location.z = 0
    p = kit.pillow("p", .52, .34, .018); p.matrix_world = Matrix.Translation((.02, .74, h + .13)) @ Matrix.Rotation(.1, 4, "Z"); bpy.context.view_layer.update(); kit.simulate(p, 40, pressure=27, shrink=.02, stiff=12, bend=.6, mass=.4); kit.smooth(p); kit.solid(p); g.take(p, "WarMattress", p.matrix_world, (0, .35, .4))
    c = kit.grid("c", 1.35, .95, .026, lambda u, v: (u - .70 + .02 * math.sin(v * 9), v - 1.04, h + .10 + .035 * math.sin(u * 11 + v * 3) + .03 * math.sin(v * 17))); kit.block((5, 5, .1), (0, 0, -.05)); kit.simulate(c, 75, stiff=12, bend=.5, mass=.45, selfhit=True, air=2); kit.smooth(c); kit.thicken(c, .005); V = np.array([v.co for v in c.data.vertices]); g.take(c, "WarBlanket", None, np.stack([0 * V[:, 0], np.clip(.2 + .4 * fbm(V, .3, 3, 2), 0, 1), np.full(len(V), .7)], -1)); g.done("none")


def crate():
    """Ammunition: .74 x .44, .40 high, dovetailed boards, rope handles, steel clasps. Two versions: shut, and open with tins inside."""
    for n in ("", "Open"):
        if not W_("SM_WarCrate" + n): continue
        a = Asset("SM_WarCrate" + n); X, Y, H, t = .74, .44, .40, .020; m = "WarOliveWood"
        for s in (-1, 1):
            for k in range(2): hh = (H - .022) / 2; plank(a, X, hh - .003, t, (0, s * (Y / 2 - t / 2), .0 + hh * (k + .5)), (90, 0, 0 if s < 0 else 180), m, warp=.002, chip=.003, nails=[(u, v) for u in (-X / 2 + .012, X / 2 - .012) for v in (-.06, 0, .06)]); plank(a, Y - 2 * t, hh - .003, t, (s * (X / 2 - t / 2), 0, hh * (k + .5)), (90, 0, 90 * s), m, warp=.002, chip=.003)
            for z in (.065, .315): plank(a, Y + .004, .050, .020, (s * (X / 2 + .010), 0, z), (90, 0, 90 * s), m, warp=.001, chip=.003, nails=((-.17, 0), (0, 0), (.17, 0)))
            a.tube([(s * (X / 2 + .012), -.095, .255), (s * (X / 2 + .030), -.085, .235), (s * (X / 2 + .042), -.03, .195), (s * (X / 2 + .042), .03, .193), (s * (X / 2 + .030), .085, .235), (s * (X / 2 + .012), .095, .255)], .0085, "WarRope", seg=10, bend=.03); [a.lathe([(0, 0), (.016, 0), (.017, .010), (.012, .016), (0, .017)], "WarRope", (s * (X / 2 + .004), y, .258), (0, 90 * s, 0), 12) for y in (-.095, .095)]
        for k in range(2): plank(a, X - 2 * t, (Y - 2 * t) / 2 - .002, .016, (0, (k - .5) * (Y - 2 * t) / 2, .012), (0, 0, 0), m, warp=.001)
        def top(M):
            for k in range(3): plank(a, X + .012, Y / 3 - .002, .020, mat=m, m=M @ Matrix.Translation((0, (k - 1) * Y / 3, .010)), warp=.003, chip=.004)
            for x in (-.25, .25): plank(a, Y - .02, .055, .018, mat=m, m=M @ Matrix.Translation((x, 0, .029)) @ Matrix.Rotation(PI / 2, 4, "Z"), warp=.001, chip=.003, nails=((-.17, .01), (-.05, -.01), (.05, .01), (.17, -.01)))
        hinge = Vector((0, Y / 2, H - .020)); top(Matrix.Translation((0, 0, H - .020)) if not n else Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(-104), 4, "X") @ Matrix.Translation((0, -Y / 2, 0)))
        for x in (-.22, .22):
            a.box((.030, .003, .070), (x, -Y / 2 - .0015, H - .075), B_, bev=.0006); a.box((.022, .010, .022), (x, -Y / 2 - .006, H - .055), B_, bev=.002); [a.bolt((x + dx, -Y / 2 - .003, H - .098), (90, 0, 0), .004, S_) for dx in (-.008, .008)]
            if not n: a.box((.024, .004, .050), (x, -Y / 2 - .011, H - .030), B_, bev=.0008); a.box((.026, .040, .003), (x, -Y / 2 + .010, H + .0015), B_, bev=.0006)
            a.box((.032, .003, .060), (x, Y / 2 + .0016, H - .055), B_, bev=.0006); a.tube([(x - .018, Y / 2 + .006, H - .022), (x + .018, Y / 2 + .006, H - .022)], .0052, B_, seg=10)
        for s in (-1, 1):                                                                   # straps round the corners
            for y in (-Y / 2, Y / 2): a.box((.034, .0016, .034), (s * (X / 2 - .016), y + (.0006 if y > 0 else -.0006), .018), B_, bev=.0005)
        if n:
            for i in range(4):
                for j in range(2): a.box((.145, .175, .20), (-.262 + i * .172 + rnd.uniform(-.003, .003), -.092 + j * .186, .124 + (0 if (i, j) != (2, 0) else .05)), O_, bev=.006, seg=3, rot=(0, rnd.uniform(-1, 1), rnd.uniform(-2, 2))); a.tube([(-.262 + i * .172 - .03, -.092 + j * .186, .226 + (0 if (i, j) != (2, 0) else .05)), (-.262 + i * .172 - .03, -.092 + j * .186, .238 + (0 if (i, j) != (2, 0) else .05)), (-.262 + i * .172 + .03, -.092 + j * .186, .238 + (0 if (i, j) != (2, 0) else .05)), (-.262 + i * .172 + .03, -.092 + j * .186, .226 + (0 if (i, j) != (2, 0) else .05))], .0026, "WarWire", seg=7, bend=.006)
        a.hull((X + .03, Y, H), (0, 0, H / 2)); a.done("boxes", ao=.06)


def lamp():
    """A storm lantern, .33 high without its bail. The flame is at (0, 0, .135)."""
    if not W_("SM_WarLamp"): return
    a = Asset("SM_WarLamp"); m = "WarRustPaint"
    a.lathe([(0, .004), (.066, .004), (.072, 0), (.075, .004), (.075, .012), (.073, .016), (.074, .044), (.071, .052), (.055, .060), (.034, .066), (.030, .070), (0, .070)], m, seg=48, rim=(2, 3, 4, 6)); a.lathe([(0, 0), (.011, 0), (.012, .003), (.012, .009), (.009, .011), (0, .011)], m, (.048, .0, .058), (0, 14, 0), 20, rim=(2, 3))
    a.lathe([(.030, .068), (.034, .072), (.034, .082), (.041, .086), (.043, .090), (.040, .094), (.018, .096), (.013, .104), (.007, .107)], m, seg=40, rim=(3, 4)); a.box((.010, .002, .010), (0, 0, .108), "WarCanvas", bev=0)
    for t in np.linspace(0, 2 * PI, 17)[:-1]: a.box((.0035, .0035, .004), (.0345 * math.cos(t), .0345 * math.sin(t), .077), "Dark", bev=0)
    gl = [(.0335, .094), (.043, .106), (.052, .124), (.0555, .145), (.052, .168), (.042, .192), (.0335, .212)]; a.lathe(gl + [(r - .0018, z) for r, z in gl[::-1]], "Glass", seg=48)
    fl = [(0, .108), (.0042, .112), (.0068, .120), (.0072, .127), (.0056, .137), (.0030, .149), (.0010, .159), (0, .163)]; a.lathe(fl, "WarFlame", (.001, 0, 0), (0, 2, 0), 18)
    a.lathe([(.034, .208), (.040, .210), (.041, .216), (.034, .220), (.030, .236), (.036, .240), (.048, .243), (.050, .248), (.044, .256), (.030, .266), (.026, .284), (.020, .290), (0, .292)], m, seg=40, rim=(1, 2, 6, 7)); [a.box((.006, .003, .012), (.0308 * math.cos(t), .0308 * math.sin(t), .228), "Dark", bev=0, rot=(0, 0, math.degrees(t) + 90)) for t in np.linspace(0, 2 * PI, 13)[:-1]]
    for s in (-1, 1):                                                                       # the two pipes that carry air down and the frame up
        a.tube([(s * .062, 0, .050), (s * .078, 0, .062), (s * .083, 0, .10), (s * .081, 0, .19), (s * .070, 0, .245), (s * .046, 0, .258)], .0072, m, seg=14, bend=.03, wear_all=.25); a.tube([(s * .0555, 0, .247), (s * .089, 0, .243)], .0030, S_, seg=8); a.tube([(s * .0815, .010, .17), (s * .060, .030, .168), (s * .050, .035, .150)], .0016, "WarWire", seg=6, bend=.01)
    for z, r in ((.128, .0575), (.172, .0545)): a.tube([(r * math.cos(t), r * math.sin(t), z) for t in np.linspace(0, 2 * PI, 41)[:-1]], .0015, "WarWire", seg=6, closed=True)
    for t in (PI / 2, PI * 1.5): a.tube([(.036 * math.cos(t), .036 * math.sin(t), .092), (.0585 * math.cos(t), .0585 * math.sin(t), .128), (.0555 * math.cos(t), .0555 * math.sin(t), .172), (.036 * math.cos(t), .036 * math.sin(t), .210)], .0015, "WarWire", seg=6)
    a.tube([(.088, 0, .243), (.094, .020, .238), (.080, .078, .228), (.0, .112, .222), (-.080, .078, .228), (-.094, .020, .238), (-.088, 0, .243)], .0020, "WarWire", seg=8, bend=.03); a.lathe([(0, -.002), (.006, -.002), (.0075, .0), (.006, .002), (0, .002)], "CastIron", (.046, -.018, .088), (90, 0, 0), 16); a.tube([(.034, -.012, .088), (.046, -.018, .088)], .0018, "WarWire", seg=6); a.done("none", ao=.04)


def radio():
    """A field set, .36 x .17 x .27; its face is at -y. The handset lies on top."""
    if not W_("SM_WarRadio"): return
    a = Asset("SM_WarRadio"); X, Y, Z = .36, .17, .25; a.box((X, Y - .02, Z), (0, .01, Z / 2 + .008), O_, bev=.010, seg=3, grain="x"); a.box((X + .008, .012, Z + .008), (0, -Y / 2 + .016, Z / 2 + .008), O_, bev=.004); a.box((X - .024, .006, Z - .024), (0, -Y / 2 + .007, Z / 2 + .008), B_, bev=.0015, grain="x"); f = -Y / 2 + .004
    def knob(x, z, r, skirt=True): a.lathe(([(0, 0), (r * 1.5, 0), (r * 1.45, .003)] if skirt else [(0, 0)]) + [(r, .004), (r * .97, .015), (r * .86, .018), (0, .018)], "Rubber", (x, f, z), (90, 0, 0), 28, rim=(3, 4) if skirt else (2, 3)); t = rnd.uniform(0, 6); a.box((.0016, .001, r * .8), (x + r * .5 * math.sin(t), f - .0185, z + r * .5 * math.cos(t)), "WarFace", bev=0, rot=(0, math.degrees(t), 0))
    a.lathe([(.046, 0), (.052, 0), (.054, .003), (.053, .008), (.047, .010), (.045, .006)], B_, (-.095, f, .172), (90, 0, 0), 44, rim=(2, 3)); a.lathe([(0, .0015), (.0465, .0015)], "WarDial", (-.095, f, .172), (90, 0, 0), 44); a.lathe([(0, .0066), (.046, .0066)], "Glass", (-.095, f, .172), (90, 0, 0), 44)
    for k in range(21): t = math.radians(-120 + k * 12); l = .009 if k % 5 == 0 else .005; a.box((.0011, .0004, l), (-.095 + (.040 - l / 2) * math.sin(t), f - .0017, .172 + (.040 - l / 2) * math.cos(t)), "Dark", bev=0, rot=(0, math.degrees(t), 0))
    a.box((.0012, .0006, .034), (-.095 + .012, f - .0030, .172 + .010), "Dark", bev=0, rot=(0, 50, 0)); a.lathe([(0, 0), (.004, 0), (.004, .004), (0, .005)], B_, (-.095, f, .172), (90, 0, 0), 14)
    a.box((.094, .004, .050), (.055, f - .001, .200), B_, bev=.0015); a.box((.084, .002, .036), (.055, f - .0032, .200), "WarFace", bev=.0004); [a.box((.0008, .0005, .007 if k % 4 else .013), (.055 - .038 + k * .0047, f - .0045, .203), "Dark", bev=0) for k in range(17)]; a.box((.0012, .0006, .030), (.071, f - .0047, .199), "WarDial", bev=0)
    for x, z, r in ((.030, .120, .013), (.085, .120, .013), (.140, .120, .011), (-.130, .070, .011), (-.060, .070, .011)): knob(x, z, r)
    for x in (.020, .048, .076): a.lathe([(0, 0), (.0062, 0), (.0062, .003), (.0035, .004), (.0035, .006)], S_, (x, f, .062), (90, 0, 0), 6); a.tube([(x, f - .004, .062), (x, f - .018, .068)], .0021, S_, seg=8)
    for x, z in ((.118, .060), (.150, .060)): a.lathe([(.0045, .004), (.0065, .004), (.0085, .0), (.0085, .007), (.0065, .009), (.0045, .009), (.004, .002), (0, .002)], S_, (x, f, z), (90, 0, 0), 20, rim=(3,))
    a.lathe([(0, 0), (.0055, 0), (.0055, .002), (.004, .0045), (0, .0055)], "WarDial", (.150, f, .215), (90, 0, 0), 16); a.sheet(kit.rr(.07, .014, .002), [], .0008, "WarFace", at=(-.095, f - .0002, .106), rot=(90, 0, 0), bev=0)
    for x in (-X / 2 + .018, X / 2 - .018):
        for z in (.028, .25 - .014): a.bolt((x, f, z), (90, 0, 0), .0045, S_)
    for x in np.linspace(-.10, .10, 9): a.box((.010, .0016, .070), (x, Y / 2 + .0002, .13), "Dark", bev=0)
    for s in (-1, 1): a.box((.004, .05, .05), (s * (X / 2 + .001), .01, .18), O_, bev=.001); a.tube([(s * (X / 2 + .002), -.02, .19), (s * (X / 2 + .018), -.018, .192), (s * (X / 2 + .018), .038, .192), (s * (X / 2 + .002), .04, .19)], .004, B_, seg=10, bend=.008)
    top = Z + .008; a.lathe([(0, 0), (.014, 0), (.014, .014), (.010, .018), (.010, .030), (.006, .034), (0, .034)], B_, (.140, .035, top), seg=20); a.tube([(.140, .035, top + .03), (.146, .038, top + .22), (.165, .046, top + .47)], lambda t: .0032 - .0018 * t, S_, seg=8)
    M = kit.xf((-.04, .0, top + .026), (0, 0, 7)); P = lambda x, r, k: [(x, r * math.cos(t) * k, r * math.sin(t)) for t in np.linspace(0, 2 * PI, 21)[:-1]]           # the handset
    a.loft([P(x, r, 1) for x, r in ((-.080, .010), (-.076, .0135), (-.05, .0145), (0, .0155), (.05, .0145), (.076, .0135), (.080, .010))], "Rubber", m=M); [a.lathe([(0, -.022), (.020, -.022), (.026, -.018), (.026, -.006), (.020, .004), (.013, .012), (0, .014)], "Rubber", M @ Vector((s * .092, 0, .004)), (0, s * 12, 7), 28, rim=(2, 3)) for s in (-1, 1)]; a.box((.05, .007, .010), M @ Vector((.0, -.0155, .003)), B_, bev=.002, rot=(0, 0, 7))
    t = np.linspace(0, 1, 420); base = np.stack([-.135 - .085 * np.sin(t * PI) * .9 - .02 * t, -.005 - .10 * t - .03 * np.sin(t * PI), np.maximum(top + .010 - .30 * t ** .75 + .30 * .62 * t ** 3, .012) ], -1); base[:, 0] = np.interp(t, [0, .25, .6, 1], [-.14, -.225, -.215, -.150]); base[:, 1] = np.interp(t, [0, .25, .6, 1], [.0, -.03, -.10, -.094]); base[:, 2] = np.interp(t, [0, .25, .6, 1], [top + .02, top - .06, .035, .062]); ph = t * 2 * PI * 34; k = np.minimum(1, np.minimum(t, 1 - t) * 14); base += np.stack([np.cos(ph), np.sin(ph) * .75, np.sin(ph) * .65], -1) * (.0075 * k)[:, None]; a.tube([tuple(p) for p in base], .0021, "Rubber", seg=6)
    a.hull((X, Y, Z + .06), (0, 0, (Z + .06) / 2)); a.done("boxes", ao=.04)


def helmet():
    """Steel, .28 long along x (the brim at +x), standing on its rim at z 0."""
    if not W_("SM_WarHelmet"): return
    g = Geo("SM_WarHelmet"); th = 120; a = np.linspace(0, 2 * PI, th + 1); q = np.linspace(0, 1, 46); ca, sa = np.cos(a), np.sin(a); ph = q * PI / 2; drop = .020 * np.clip(-ca, 0, 1) ** 1.5 + .010 * np.abs(sa) ** 3; front = .5 + .5 * ca
    def shell(off):
        L, B, H = .132 - off, .113 - off, .158 - off; r = np.sin(ph)[:, None] ** .86; x, y = L * r * ca, B * r * sa; z = .018 + (H - .018) * np.cos(ph)[:, None] ** .92; z = z - (drop * np.clip((q - .55) / .45, 0, 1)[:, None] ** 2); fl = np.clip((q - .80) / .20, 0, 1)[:, None] ** 1.6 * (.016 + .010 * front); x, y = x + fl * ca, y + fl * sa; P = np.stack([x, y, z], -1); n = P / np.linalg.norm(P, axis=-1, keepdims=True); d = .0016 * fbm(P, .08, 2, 3) - .011 * np.exp(-(((P[..., 0] + .02) / .030) ** 2 + ((P[..., 1] - .085) / .030) ** 2 + ((P[..., 2] - .095) / .028) ** 2)) - .005 * np.exp(-(((P[..., 0] - .09) / .016) ** 2 + ((P[..., 1] + .05) / .016) ** 2 + ((P[..., 2] - .09) / .016) ** 2)); return P + n * d[..., None]
    O, I = shell(0), shell(.0016); O[..., 2] += .012; I[..., 2] += .012; low = min(O[..., 2].min(), 0); rimw = np.clip((q - .9) * 10, 0, 1)[:, None]; C = np.stack([np.clip(.25 + .75 * rimw + .7 * fbm(O, .07, 3, 5), 0, 1), np.clip(.35 + .4 * fbm(O, .05, 3, 6) + .25 * rimw, 0, 1), .5 + 0 * O[..., 0]], -1); U = np.stack([np.broadcast_to(a * .12, O.shape[:2]), np.broadcast_to(q[:, None] * .22, O.shape[:2])], -1); O[..., 2] -= low; I[..., 2] -= low
    g.grid(O, O_, U, C, flip=False); g.grid(I, O_, U, np.stack([C[..., 0] * .5, np.clip(C[..., 1] + .2, 0, 1), C[..., 2]], -1), flip=True); e = O[-1]; m = (e + I[-1]) / 2; t = np.linspace(0, 2 * PI, 9)[:-1]; outw = np.stack([ca, sa, 0 * ca], -1); g.grid(np.stack([m + outw * .0019 * math.cos(k) + F(0, 0, 1) * .0019 * math.sin(k) for k in t] + [m + outw * .0019]), O_, None, (1, .1, .5))
    b = Asset("h")
    for k in range(3): t = k * PI / 3 + PI / 2; None
    band = lambda z, s, n=49: [(float(np.interp(v, a, O[int(45 * z), :, 0])) * s, float(np.interp(v, a, O[int(45 * z), :, 1])) * s, float(np.interp(v, a, O[int(45 * z), :, 2])) - .002) for v in np.linspace(0, 2 * PI, n)[:-1]]
    for z, s, w in ((.80, .86, .030),): ring = band(z, s); b.loft([[(x * k, y * k, zz + dz) for x, y, zz in ring] for k, dz in ((1, 0), (1, w), (.985, w), (.985, 0), (1, 0))], "WarWeb", cap=(False, False))
    for k in range(6):                                                                     # the web inside, drawn together at the crown
        t = k * PI / 3; p = F(band(.80, .86)[int(k * 8)]); w = F(-math.sin(t), math.cos(t), 0) * .011; mid_ = F(p[0] * .55, p[1] * .55, .118); top = F(p[0] * .13, p[1] * .13, .128); n_ = F(0, 0, .0016); b.loft([[tuple(c - w * f), tuple(c + w * f), tuple(c + w * f + n_), tuple(c - w * f + n_)] for c, f in ((p + F(0, 0, .028), 1), (p * .86 + F(0, 0, .058), 1), (mid_, .85), (top, .35))], "WarWeb")
    for s in (-1, 1): [b.lathe([(0, 0), (.0055, 0), (.005, .002), (.0025, .0032), (0, .0035)], O_, (x, s * y, z), (-90 * s, 0, 0), 14) for x, y, z in ((.012, .1115, .058),)]
    strap = [(.012, .098, .050), (.030, .100, .012), (.062, .088, .0035), (.105, .055, .003), (.128, .010, .0032), (.118, -.040, .003), (.080, -.082, .003), (.034, -.100, .012), (.012, -.098, .050)]; Q = F(strap); s_ = np.linspace(0, 8, 60); Q = np.stack([np.interp(s_, range(9), Q[:, k]) for k in range(3)], -1)
    for _ in range(8): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); V = np.stack([T[:, 1], -T[:, 0], 0 * T[:, 0]], -1) * .4 + F(0, 0, 1) * 1.0; V = np.where((Q[:, 2:] < .006), np.stack([T[:, 1], -T[:, 0], 0 * T[:, 0]], -1), V); V /= np.linalg.norm(V, axis=1, keepdims=True); N_ = np.cross(T, V); b.loft([[tuple(q_ + v * sx + n * sn) for sx, sn in ((-.0085, -.0009), (.0085, -.0009), (.0085, .0009), (-.0085, .0009))] for q_, v, n in zip(Q, V, N_)], "WarWeb"); b.box((.020, .024, .004), (.126, .014, .0045), B_, bev=.001, rot=(0, 0, 80))
    fold(g, b, .05); g.done("hull")


def rifle():
    """A self-loading rifle, 1.08 m, lying along x with its muzzle at +x and its top at +z; the origin is above the trigger. Nobody's in particular."""
    if not W_("SM_WarRifle"): return
    a = Asset("SM_WarRifle"); W = "WarStock"; sec = lambda x, zt, zb, w, k=.42, n=20: [(x, w / 2 * math.copysign(abs(math.cos(t)) ** k, math.cos(t)), (zt + zb) / 2 + (zt - zb) / 2 * math.copysign(abs(math.sin(t)) ** k, math.sin(t))) for t in np.linspace(0, 2 * PI, n + 1)[:-1]]
    a.loft([sec(*s) for s in ((-.460, .000, -.118, .040), (-.452, .003, -.124, .043), (-.36, .004, -.112, .043), (-.25, .003, -.088, .042), (-.16, -.004, -.066, .040), (-.115, -.010, -.060, .038), (-.085, -.010, -.062, .038))], W, wear=(0, 5), grain="x"); a.loft([sec(*s, .42, 20) for s in ((-.472, .001, -.120, .038), (-.460, .001, -.119, .041))], "Rubber")
    a.loft([[(x + .030 * math.cos(t) * k, .0165 * k * math.sin(t), z + .006 * math.cos(t)) for t in np.linspace(0, 2 * PI, 19)[:-1]] for x, z, k in ((-.082, -.040, 1.0), (-.092, -.070, .92), (-.103, -.105, .96), (-.112, -.135, 1.06), (-.114, -.144, .9))], W, grain="z")
    a.box((.265, .038, .062), (.035, 0, -.012), B_, bev=.006, seg=3); a.box((.262, .034, .022), (.032, 0, .026), B_, bev=.008, seg=4); a.box((.085, .003, .016), (.055, -.0186, .014), "Dark", bev=0); a.box((.082, .004, .014), (.055, -.0176, .014), S_, bev=.001); a.tube([(.098, -.017, .014), (.098, -.040, .012)], .0042, S_, seg=12); a.lathe([(0, 0), (.0062, 0), (.0070, .003), (.0062, .011), (0, .012)], B_, (.098, -.038, .012), (90, 0, 0), 16)
    for x, z in ((-.07, -.02), (-.02, -.03), (.12, -.03), (.145, .010)): a.lathe([(0, 0), (.0042, 0), (.0038, .0012), (0, .0014)], S_, (x, -.0188, z), (90, 0, 0), 14); a.lathe([(0, 0), (.0042, 0), (.0038, .0012), (0, .0014)], S_, (x, .0188, z), (-90, 0, 0), 14)
    a.loft([[(x + dx, sy * .0115, z) for dx, sy in ((-.036, -1), (.034, -1), (.036, -.6), (.036, .6), (.034, 1), (-.036, 1))] for x, z in ((.052, -.035), (.055, -.075), (.063, -.115), (.076, -.155), (.083, -.172))], B_, wear=(0, 3)); [a.tube([(.052 + (.003 + k * .010), -.0122, -.05 - k * .0), (.060 + k * .010, -.0122, -.115), (.072 + k * .010, -.0122, -.158)], .0012, B_, seg=5) for k in (-1, 0, 1)]
    a.tube([(-.052, 0, -.040), (-.048, 0, -.078), (-.010, 0, -.082), (.010, 0, -.072), (.013, 0, -.040)], .0028, B_, seg=8, bend=.014); a.tube([(-.018, 0, -.040), (-.014, 0, -.058), (-.022, 0, -.070)], .0030, S_, seg=8, bend=.008)
    a.loft([sec(*s) for s in ((.168, .030, -.036, .040), (.175, .032, -.038, .043), (.30, .030, -.034, .042), (.385, .026, -.026, .037), (.392, .024, -.023, .034))], W, wear=(0, 3), grain="x"); [a.box((.034, .0445, .006), (.215 + k * .050, 0, .010), "Dark", bev=.002) for k in range(3)]; a.box((.012, .042, .060), (.396, 0, .0), B_, bev=.004)
    a.tube([(.14, 0, .004), (.600, 0, .004)], .0088, B_, seg=18, wear_all=.35); a.tube([(.39, 0, .026), (.470, 0, .026)], .0062, B_, seg=14); a.box((.030, .020, .040), (.470, 0, .014), B_, bev=.004); a.lathe([(.0088, 0), (.0115, .002), (.0118, .050), (.0105, .056), (.0052, .056), (.0045, .030), (0, .030)], B_, (.585, 0, .004), (0, 90, 0), 24, rim=(1, 2, 3)); [a.box((.006, .026, .0045), (.600 + k * .011, 0, .004), "Dark", bev=0) for k in range(3)]
    a.box((.014, .008, .030), (.555, 0, .026), B_, bev=.002); a.tube([(.555, 0, .038), (.555, 0, .054)], .0016, S_, seg=8); [a.box((.012, .0022, .022), (.555, s * .007, .046), B_, bev=.0006) for s in (-1, 1)]; a.box((.030, .020, .012), (-.055, 0, .040), B_, bev=.002); a.box((.006, .016, .016), (-.062, 0, .050), B_, bev=.001)
    for x, z in ((-.40, -.124), (.40, -.034)): a.tube([(x - .014, 0, z + .006), (x - .012, 0, z - .012), (x + .012, 0, z - .012), (x + .014, 0, z + .006)], .0020, S_, seg=7, bend=.006)
    t = np.linspace(0, 1, 60); X = -.40 + .80 * t; Z = lerp(-.138, -.050, t) - .16 * np.sin(t * PI) ** .8; Yw = .016 * np.sin(t * 7) + .02 * np.sin(t * PI); P = np.stack([X, Yw, Z], -1); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S2 = F(0, 1, 0) + .5 * np.stack([0 * t, 0 * t, np.sin(t * 5)], -1); S2 -= T * (S2 * T).sum(1, keepdims=True); S2 /= np.linalg.norm(S2, axis=1, keepdims=True); N = np.cross(T, S2); a.loft([[tuple(p + s * u + n * v) for u, v in ((-.013, -.0008), (.013, -.0008), (.013, .0008), (-.013, .0008))] for p, s, n in zip(P, S2, N)], "WarWeb")
    a.hull((1.09, .05, .12), (.085, 0, -.03)); a.done("boxes", ao=.03)


def stretcher():
    """2.25 long along x, .56 wide, its poles .16 up on four feet; used, with a folded blanket at its head."""
    if not W_("SM_WarStretcher"): return
    a = Asset("SM_WarStretcher"); L, w, h = 1.86, .50, .165
    for s in (-1, 1):
        log(a, (-1.12, s * w / 2, h), (1.12, s * w / 2, h), .021, seg=14, rough=.03, taper=1, step_=.12, mat="WarPlank"); [a.lathe([(.0215, 0), (.0235, .003), (.0235, .12), (.0215, .124)], "Rubber", (x, s * w / 2, h), (0, 90, 0), 18) for x in (-1.12, .996)]
        for x in (-.80, .80): a.tube([(x - .05, s * w / 2, h - .020), (x - .045, s * w / 2, .008), (x + .045, s * w / 2, .008), (x + .05, s * w / 2, h - .020)], .0065, O_, seg=10, bend=.03); a.box((.12, .046, .006), (x, s * w / 2, h - .024), O_, bev=.001)
    for x in (-.86, .86): a.tube([(x, -w / 2, h - .028), (x, 0, h - .034), (x, w / 2, h - .028)], .0075, O_, seg=10); a.lathe([(0, -.012), (.013, -.012), (.013, .012), (0, .012)], O_, (x, 0, h - .034), seg=14)
    c = kit.grid("c", L, w + .03, .032, lambda u, v: (u - L / 2, v - (w + .03) / 2, h + .024)); c.vertex_groups.new(name="pin").add([v.index for v in c.data.vertices if abs(v.co.y) > w / 2 - .006], 1.0, "REPLACE"); kit.simulate(c, 45, "pin", stiff=14, bend=.8, mass=1.4, shrink=-.07); kit.smooth(c); kit.thicken(c, .0025); a.mesh(c, "WarCanvas")
    for s in (-1, 1): a.tube([(-L / 2, s * w / 2, h), (L / 2, s * w / 2, h)], .0245, "WarCanvas", seg=14, cap=False)
    o = None; g = Geo("SM_WarStretcher"); a.hull((2.24, .55, .20), (0, 0, .10)); fold(g, a, .08); cl, up = g.col[-1], g.V[-1][g.loops[-1]]; stain = step(.36, .05, np.hypot(up[:, 0] + .15, (up[:, 1] - .06) * 1.3) * (1 + .6 * noise(up, .16, 3))) + step(.2, .04, np.hypot(up[:, 0] - .42, up[:, 1] + .08)) * .8; cl[:, 1] = np.clip(cl[:, 1] + stain * .9, 0, 1)
    k = kit.grid("k", .50, .42, .02, lambda u, v: (u - .25, v - .21, h + .10 + .012 * math.sin(u * 30) + .01 * math.sin(v * 22))); kit.block((L, w + .06, .02), (0, 0, h - .030), bev=0); 
    for n in range(3): k2 = kit.grid("k", .46 - n * .02, .40, .022, lambda u, v: (u - .99 + .02 * n, v - .20 + .01 * n, h + .05 + n * .03 + .006 * math.sin(u * 28 + n) + .006 * math.sin(v * 25))); kit.simulate(k2, 34, stiff=20, bend=2, mass=.5, gap=.006); kit.smooth(k2); kit.thicken(k2, .009); kit.solid(k2); g.take(k2, "WarBlanket", None, (0, .3, .3 + n * .2))
    g.done("boxes")


# ---------------------------------------------------------------- the wrecked car: x is forward, it stands at z 0

def car():
    if not W_("SM_WarCar"): return
    g = Geo("SM_WarCar"); M = "WarScorched"; a = Asset("car"); lo, mid_, hi = .62, 1.12, 1.78
    def plate(p, hits=(), open_=None, seed=1, t=.014):
        """A welded plate from four corners (seen from outside, anti-clockwise), dented."""
        p = F(p); U, V = max(np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[2] - p[3])), max(np.linalg.norm(p[3] - p[0]), np.linalg.norm(p[2] - p[1])); s, v = np.meshgrid(np.linspace(0, 1, max(4, int(U / .045))), np.linspace(0, 1, max(4, int(V / .045)))); P = (p[0] * ((1 - s) * (1 - v))[..., None] + p[1] * (s * (1 - v))[..., None] + p[2] * (s * v)[..., None] + p[3] * ((1 - s) * v)[..., None]); n = np.cross(p[1] - p[0], p[3] - p[0]); n /= np.linalg.norm(n); e = np.minimum.reduce([s * U, (1 - s) * U, v * V, (1 - v) * V]); hold = step(0, .08, e); d = hold * .016 * fbm(P, .6, 2, seed); lip = 0 * s; keep = np.ones(s.shape, bool)
        for c, r, h in hits: q = np.linalg.norm(P - F(c), axis=-1) / r; d -= h * np.exp(-q * q * 2) * hold; lip += np.exp(-((q - .6) / .3) ** 2)
        if open_: c, r = open_; q = np.linalg.norm(P - F(c), axis=-1) / r * (1 + .5 * noise(P, r * .7, seed + 4) + .2 * noise(P, r * .25, seed + 5)); keep = q > 1; d -= .55 * r * np.exp(-np.maximum(0, q - 1) * 2.6) * hold; lip += np.exp(-((q - 1.1) / .25) ** 2)
        Q = P + n * d[..., None]; C = np.stack([np.clip(.25 + .6 * lip + .4 * np.exp(-e / .03) + .7 * fbm(P, .45, 3, seed + 2), 0, 1), np.clip(.35 + .6 * step(1.0, .5, P[..., 2]) + .4 * fbm(P, .4, 3, seed + 3), 0, 1), np.clip(.5 + .5 * fbm(P, 1.1, 2, seed + 6), 0, 1)], -1); UV = np.stack([s * U, v * V], -1); m = keep[:-1, :-1] & keep[1:, 1:] & keep[1:, :-1] & keep[:-1, 1:]; g.grid(Q, M, UV, C, mask=m); g.grid(Q - n * t, "WarBurnt", UV, C, flip=True, mask=m)
        for i in range(4): A, B = Vector(p[i]), Vector(p[(i + 1) % 4]); a.tube([A.lerp(B, k / 10) + Vector([rnd.gauss(0, .0015) for _ in range(3)]) for k in range(11)], .010, M, seg=6, wear_all=.5)
    # Sections of the hull: x, half width low, half width at the belt, half width on top, z low, belt, top
    S = [(-2.35, .60, .78, .60, .86, 1.15, 1.40), (-1.95, .66, .96, .70, .62, 1.14, 1.50), (-.55, .66, .98, .72, .58, 1.14, 1.80), (.95, .66, .98, .70, .58, 1.14, 1.82), (1.60, .66, .95, .62, .62, 1.12, 1.46), (2.45, .50, .70, .56, .80, 1.02, 1.16)]
    for i, (A, B) in enumerate(zip(S, S[1:])):
        xa, la, ba, ta, z0a, z1a, z2a = A; xb, lb, bb, tb, z0b, z1b, z2b = B
        plate([(xa, -la, z0a), (xb, -lb, z0b), (xb, -bb, z1b), (xa, -ba, z1a)], seed=i * 7 + 1, hits=(((xa + xb) / 2, -.85, .95),) and [((xa + .4, -.8, .9), .22, .05)]); plate([(xb, lb, z0b), (xa, la, z0a), (xa, ba, z1a), (xb, bb, z1b)], seed=i * 7 + 2)
        plate([(xa, -ba, z1a), (xb, -bb, z1b), (xb, -tb, z2b), (xa, -ta, z2a)], seed=i * 7 + 3, open_=((.22, -.86, 1.42), .34) if i == 2 else None, hits=[((xa + .5, -.9, 1.3), .18, .05)]); plate([(xb, bb, z1b), (xa, ba, z1a), (xa, ta, z2a), (xb, tb, z2b)], seed=i * 7 + 4, hits=[((xa + .6, .85, 1.45), .25, .06)])
        plate([(xa, -ta, z2a), (xb, -tb, z2b), (xb, tb, z2b), (xa, ta, z2a)], seed=i * 7 + 5); plate([(xa, la, z0a), (xb, lb, z0b), (xb, -lb, z0b), (xa, -la, z0a)], seed=i * 7 + 6)
    for (x, l, b, t, z0, z1, z2), s in ((S[0], -1), (S[-1], 1)): plate([(x, -s * l * -1 * -1, z0), (x, s * l, z0), (x, s * b, z1), (x, -s * b, z1)], seed=90 + s); plate([(x, -s * b, z1), (x, s * b, z1), (x, s * t, z2), (x, -s * t, z2)], seed=93 + s)
    # Turret, knocked round and off its ring on one side.
    T = Matrix.Translation((-.05, .03, 1.86)) @ Matrix.Rotation(math.radians(-38), 4, "Z") @ Matrix.Rotation(math.radians(7), 4, "X"); n = 8; ring = lambda r, z, sx=1.0: [T @ Vector((sx * r * math.cos(2 * PI * (k + .5) / n), r * math.sin(2 * PI * (k + .5) / n), z)) for k in range(n)]; R0, R1 = ring(.66, 0, 1.12), ring(.44, .40, 1.2)
    for k in range(n): plate([R0[k], R0[(k + 1) % n], R1[(k + 1) % n], R1[k]], seed=50 + k)
    for k in (0, 1, 2): i = [(k + 0) % 8, (k + 1) % 8, (6 - k) % 8, (7 - k) % 8]; plate([R1[7 - k], R1[k], R1[(k + 1) % 8], R1[(6 - k) % 8]], seed=60 + k)
    tp = lambda p: T @ Vector(p); a.tube([tp((.55, 0, .20)), tp((.86, 0, .19))], .10, M, seg=20); a.tube([tp((.80, 0, .19)), tp((1.35, .01, .16)), tp((1.92, .05, .10))], .034, M, seg=16, wear_all=.3); a.lathe([(.034, 0), (.052, .01), (.052, .17), (.030, .18), (.022, .10)], M, tp((1.86, .045, .105)), tuple(math.degrees(v) for v in (T.to_3x3() @ Matrix.Rotation(math.radians(93), 3, "Y")).to_euler()), 18)
    up = tuple(math.degrees(v) for v in (T.to_3x3() @ Matrix.Rotation(math.radians(-112), 3, "Y")).to_euler()); lid = T @ Matrix.Translation((-.435, .02, .625)) @ Matrix.Rotation(math.radians(-112), 4, "Y")       # the hatch, thrown open on its hinge
    a.lathe([(.195, 0), (.222, .0), (.222, .035), (.195, .035)], M, tp((-.14, .02, .395)), (7, 0, -38), 32, rim=(1, 2)); a.lathe([(0, 0), (.196, 0)], "Dark", tp((-.14, .02, .405)), (7, 0, -38), 24); a.lathe([(0, .004), (.175, .004), (.178, -.016), (.188, -.016), (.192, 0), (.212, 0), (.214, .010), (.206, .016), (0, .020)], M, lid.translation, up, 40, rim=(3, 5, 6))
    for y in (-.07, .07): a.tube([tp((-.355, .02 + y, .41)), tp((-.375, .02 + y, .44))], .016, M, seg=10)
    a.tube([lid @ Vector(v) for v in ((-.05, .05, .0), (-.05, .05, -.035), (-.05, -.05, -.035), (-.05, -.05, .0))], .006, M, seg=8, bend=.01); a.box((.26, .022, .010), lid @ Vector((.02, .09, -.002)), M, bev=.003, rot=up)
    # Running gear. Fire has had most of the rubber; what is left hangs on the rims.
    for x in (-1.45, -.10, 1.50):
        for s in (-1, 1):
            if (x, s) == (1.50, -1): a.tube([(x, 0, .46), (x, s * .93, .40)], .06, M, seg=14); a.lathe([(0, 0), (.17, 0), (.17, .03), (.08, .05), (0, .05)], M, (x, s * .93, .40), (90, 0, 0), 20); continue
            z = .40; y = s * .90; lean = (rnd.uniform(-4, 4), 0, rnd.uniform(-7, 7) if x > 1 else 0); w_ = Matrix.Translation((x, y, z)) @ kit.xf((0, 0, 0), lean) @ Matrix.Rotation(PI / 2 * -s, 4, "X"); q = lambda prof, mat, seg=44, **k: a.lathe(prof, mat, w_.translation, tuple(math.degrees(v) for v in w_.to_euler()), seg, **k)
            q([(0, .02), (.10, .02), (.115, .0), (.20, -.01), (.235, .03), (.265, .09), (.285, .095), (.29, .085), (.272, .07), (.268, -.09), (.29, -.105), (.285, -.115), (.255, -.11), (.12, -.04), (0, -.04)], M, rim=(6, 7)); [a.bolt(w_ @ Vector((.16 * math.cos(t), .16 * math.sin(t), .002)), tuple(math.degrees(v) for v in w_.to_euler()), .016, M) for t in np.linspace(0, 2 * PI, 9)[:-1]]
            if rnd.random() < .7:
                P, seg = [], 60; t = np.linspace(0, 2 * PI, seg + 1); pr = F([(.27, .09), (.33, .115), (.385, .105), (.40, .07), (.402, 0), (.40, -.07), (.385, -.105), (.33, -.115), (.27, -.09)]); flat = 1 - .30 * np.exp(-((t - (PI / 2 * (1 if s > 0 else 1) + 0)) / .55) ** 2); Pt = np.stack([np.stack([(r_ * (1 if k in (0, 8) else 1) * (1 + .06 * noise(np.stack([np.cos(t) * 2, np.sin(t) * 2, t * 0 + k * .3 + x], -1), .7, 3))) * np.cos(t), r_ * (1 + .06 * noise(np.stack([np.cos(t) * 2, np.sin(t) * 2, t * 0 + k * .3 + x], -1), .7, 3)) * np.sin(t), z_ + 0 * t], -1) for k, (r_, z_) in enumerate(pr)]); R3 = np.array(w_.to_3x3()); g.grid(Pt @ R3.T + np.array(w_.translation), "WarBurnt", np.stack([np.broadcast_to(t * .38, Pt.shape[:2]), np.broadcast_to(np.arange(9)[:, None] * .05, Pt.shape[:2])], -1), (.3, .6, .4), flip=True)
        a.tube([(x, -.88, .42), (x, .88, .42)], .05, M, seg=12)
    for s in (-1, 1):                                                                       # mudguards, torn and bent; lockers; rails
        for x0, x1_, up in ((-2.15, -.72, 0), (-.60, .62, .0)):
            nx = 30; X = np.linspace(x0, x1_, nx); W3 = np.linspace(0, 1, 8)[:, None]; b_ = .10 * noise(np.c_[X * 1.5 + s * 9 + x0, X * 0], .7, 5); P = np.stack([np.broadcast_to(X, (8, nx)), s * (.93 + .30 * W3 + 0 * X), 1.00 - .05 * W3 ** 2 + W3 * b_ - .10 * step(x0 + .2, x0, X) * 1 - .10 * step(x1_ - .2, x1_, X)], -1); C = (.6, .5, .4); g.grid(P, M, P[..., :2], C, flip=s > 0); g.grid(P - F(0, 0, .004), M, P[..., :2], C, flip=s < 0)
        a.box((.62, .17, .26), (-1.35, s * 1.06, 1.17), M, bev=.012, seg=2, rot=(0, rnd.uniform(-2, 2), rnd.uniform(-3, 3))); a.tube([(1.05, s * .73, 1.80), (1.05, s * .76, 1.90), (-.35, s * .77, 1.90), (-.35, s * .74, 1.80)], .012, M, seg=8, bend=.04); a.lathe([(0, 0), (.05, .0), (.085, .05), (.09, .09), (.082, .095), (.07, .05), (0, .02)], M, (2.40, s * .58, 1.20), (0, 80, s * 6), 24, rim=(3,))
    a.box((.030, .62, .20), (1.62, .28, 1.60), M, bev=.006, rot=(0, -38, 0)); a.box((.06, 1.5, .10), (2.50, 0, .86), M, bev=.01); [a.tube([(2.50, s * .42, .84), (2.60, s * .42, .82), (2.60, s * .30, .82), (2.50, s * .30, .84)], .016, M, seg=10, bend=.03) for s in (-1, 1)]
    for k in range(9): a.box((.018, .80, .030), (-1.86 + k * .13, 0, 1.535 + k * .028), M, bev=.003, rot=(0, -50, 0))
    a.hull((4.8, 1.9, 1.3), (0, 0, 1.15)); a.hull((1.6, 1.3, .5), (0, 0, 2.05)); fold(g, a, .12); g.done("boxes")


W_ = None
def build(want):
    global W_; W_ = want
    for f in (dugout, blanket, bed, bedding, crate, lamp, radio, helmet, rifle, stretcher, car): f()
