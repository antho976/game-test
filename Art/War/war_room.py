"""Where everything goes. Metres; the trench runs along x, see war_ground.py. `side` gives a place on one of its walls and the yaw that turns a wall piece into it."""
from war_lib import *
from kit import put
import war_ground as G
q = random.Random(12); j = lambda a: q.uniform(-a, a)
NORTH, SOUTH = 1, -1


def wall(mesh, x, s, out=1.0, z=0.0, tilt=0.0, yaw=0.0, scale=None, flip=False, **k):
    at, y = G.side(x, s, out, z); put(mesh, at, rot=(tilt, 0, y + yaw), **({"scale": scale} if scale else {}), **k)
def floor(mesh, x, y, yaw=0.0, z=0.0, rot=None, **k): put(mesh, (x, float(G.mid(x)) + y, z), rot=rot or (0, 0, yaw), **k)
def land(x, y): return float(G.ground(np.array([float(x)]), np.array([float(y)]))[0])
def out(mesh, x, y, yaw=0.0, sink=0.0, rx=0.0, ry=0.0, **k): put(mesh, (x, y, land(x, y) - sink), rot=(rx, ry, yaw), **k)
def fit(x, y, r=1.0): return math.degrees(math.atan2(land(x, y + r) - land(x, y - r), 2 * r)), -math.degrees(math.atan2(land(x + r, y) - land(x - r, y), 2 * r))      # how the land tilts there, about x and y


def place():
    for n in G.NAMES: put(n, (0, 0, 0))
    trench(); mouth(); gate(); dugout(); outside(); lights()


def trench():
    put("SM_WarCables", (0, 0, 0)); put("SM_WarFallen", (0, 0, 0))
    use = {"planks": ["A", "B", "C"], "iron": ["A", "C", "B"], "mesh": ["A", "B"], "bags": ["A", "B"]}; turn = dict.fromkeys(use, 0)
    for s, Z in ((NORTH, G.NORTH), (SOUTH, G.SOUTH)):
        for a, b, k in Z:
            if k in use:
                wide = {"planks": 2.1, "iron": 2.1, "mesh": 1.5, "bags": 1.24}[k]; n = max(1, round((b - a) / wide)); w = (b - a) / n
                for i in range(n):
                    v = use[k][turn[k] % len(use[k])]; turn[k] += 1; x = a + w * (i + .5); name = {"planks": "SM_WarPlanks", "iron": "SM_WarIron", "mesh": "SM_WarNet", "bags": "SM_WarBagWall"}[k] + v
                    wall(name, x, s, {"mesh": 1.0, "bags": .90}.get(k, 1.0) + j(.015), j(.04), tilt=-2.2 + j(.8), yaw=j(1.2), scale=[round(w / wide * 1.02, 3), 1, 1] if k != "bags" else None)
                for i in range(n + 1):                                                       # posts where the panels meet
                    x = a + w * i
                    if k != "bags" and not any(abs(x - u) < .3 and t == s for u, t in POSTS): POSTS.append((x, s)); wall("SM_WarPost" + q.choice("ABC"), x, s, .925 + j(.015), j(.10), tilt=-2 + j(1.2), yaw=j(40))
    for x in (4.2, 6.5): put("SM_WarFireStep", (x, .93, 0), 0); put("SM_WarWattle", (x + 1.15, 1.46, .44), rot=(-3, 0, j(1)))
    for x in (4.25, 6.45, 8.8): put("SM_WarPost" + q.choice("ABC"), (x, 1.40, .12), rot=(-3, 0, j(60)))
    wall("SM_WarNiche", 18.5, SOUTH, .985, .92)
    for x, s in ((17.5, SOUTH), (19.5, SOUTH)): wall("SM_WarPostA", x, s, .92, 0, tilt=-2)
    # Underfoot. The boards follow the bends; here and there one has sunk or slipped.
    x, i = -.35, 0
    while x < 33.6:
        c = x + .96; p0, p1 = float(G.mid(x)), float(G.mid(x + 1.92)); yaw = math.degrees(math.atan2(p1 - p0, 1.92)); put("SM_WarDuckboard" + "AABACBA"[i % 7], (c, (p0 + p1) / 2 + j(.05), -.004 + j(.006)), rot=(j(1.3), j(.6), yaw + j(1.6) + (180 if i % 3 == 1 else 0))); x += 1.955 * math.cos(math.radians(yaw)); i += 1
    for x, y, yaw in ((8.6, .52, 4), (14.2, -.50, -3), (20.4, .48, 5), (28.2, -.52, 2)): floor("SM_WarDuckboardC", x, y, yaw, -.035, rot=(j(3), j(2), yaw))
    # Overhead.
    for x, z in ((10.15, 2.16), (12.95, 2.22), (22.1, 2.18), (25.0, 2.20), (31.5, 2.2)): (p, yaw) = G.side(x, 1, 0, z); put("SM_WarStrut", p, rot=(j(2), 0, yaw + j(3)))
    p, yaw = G.side(17.95, 1, 0, 2.36); put("SM_WarBridge", p, yaw + 1.5); put("SM_WarBagsB", (p[0] + .1, p[1] - 1.45, p[2] + .12), yaw - 88); put("SM_WarBagsC", (p[0] - .5, p[1] + 1.1, p[2] + .12), yaw + 93)
    # The parapet: never in one line.
    for s in (NORTH, SOUTH):
        x, i = .9, 0
        while x < 33.4:
            if not (16.3 < x < 19.5) and not (s == SOUTH and (14.2 < x < 16.4 or 26.2 < x < 28.6)) and not (s == NORTH and 12.7 < x < 14.9):
                o = 1.17 if not (s > 0 and 3.9 < x < 9.1) else 1.66; at, yaw = G.side(x, s, o + j(.05), 0); z = max(2.24, land(at[0], at[1]) - .0); put("SM_WarBags" + "ABCACBBA"[i % 8], (at[0], at[1], round(z - .015 + j(.02), 3)), rot=(j(2.0), j(1.2), yaw + j(5) + (0)))
            x += 2.30 + j(.10); i += 1
    for x, s, o, z, r in ((13.5, NORTH, 1.22, 2.10, (14, 0, 30)), (14.2, NORTH, .80, .10, (0, 8, 70)), (13.1, NORTH, .88, .07, (4, -6, -20)), (15.0, SOUTH, 1.30, 2.16, (10, 5, 12)), (27.9, SOUTH, .86, .07, (3, 5, 40)), (27.0, SOUTH, 1.30, 2.18, (12, 0, -30))): at, yaw = G.side(x, s, o, z); put("SM_WarSandbag" + ("B" if z > 1 and x < 20 else ""), at, rot=(r[0], r[1], yaw + r[2]))
    wall("SM_WarLadder", 15.4, SOUTH, .62, -.02, yaw=3); wall("SM_WarLadder", 27.5, SOUTH, .62, -.02, yaw=-4)
    # What was put down.
    wall("SM_WarCrate", 18.22, SOUTH, 1.20, .945, yaw=2, scale=[.9, .78, .9]); wall("SM_WarTin", 18.85, SOUTH, 1.12, .945); wall("SM_WarTin", 18.93, SOUTH, 1.22, .945, yaw=70); wall("SM_WarCasings", 18.95, SOUTH, 1.12, .945, scale=[.35, .35, 1])
    put("SM_WarCrateOpen", (7.95, 1.18, .478), rot=(0, 0, 184)); put("SM_WarCasings", (5.9, 1.20, .476), 12); put("SM_WarCasings", (5.2, 1.12, .476), 80); put("SM_WarHelmet", (6.72, 1.24, .478), 130); put("SM_WarTin", (7.28, 1.32, .478)); put("SM_WarRifle", (4.95, 1.30, .98), rot=(8, -74, 92))
    floor("SM_WarCrate", 11.05, -.62, 34, -.03); floor("SM_WarCrate", 21.2, .60, 4, -.03); floor("SM_WarCrateOpen", 21.15, .62, 0, .375, rot=(0, 0, 8)); floor("SM_WarBucket", 16.5, -.66, 40, -.05, rot=(6, 4, 40)); floor("SM_WarHelmet", 13.9, -.55, 0, -.03, rot=(176, 8, 50)); floor("SM_WarRifle", 14.6, .62, 0, .0, rot=(82, 0, 21)); floor("SM_WarStretcher", 30.4, .56, 2, .0, rot=(-64, 0, 1)); floor("SM_WarBucket", 23.3, .66, 0, .05, rot=(92, 0, 30)); floor("SM_WarTin", 9.3, -.66, 0, -.04, rot=(80, 20, 0)); floor("SM_WarCasings", 25.9, .45, 20, -.06)
    for x, s in ((4.4, SOUTH), (12.4, SOUTH), (19.6, SOUTH), (25.6, SOUTH), (31.4, NORTH)): x = min((u for u, t in POSTS if t == s), key=lambda u: abs(u - x)); at, yaw = G.side(x, s, .925 - .075, 1.92); put("SM_WarPostLamp", at, rot=(0, 0, yaw)); LAMPS.append((G.side(x, s, .925 - .245, 1.92)[0], s))
LAMPS, POSTS = [], []


def gate():
    for n in ("Front", "Portal", "GateRail", "Tunnel", "TunnelEnd", "TunnelPipes"): put("SM_War" + n, (0, 0, 0))
    put("SM_WarGate", (40.75, 3.55, 1.6), id="WarGate", moves=True, shut=(40.75, 0, 1.6)); put("SM_WarLeverBase", (41.6, -2.42, 1.15)); put("SM_WarLever", (41.6, -2.42, 1.15), id="WarLever", moves=True, pull=(-95, 0, 0))
    for x in (43.1, 45.3, 47.5, 49.7, 51.6): put("SM_WarTunnelRib", (x, 0, 0))
    for x in (42.2, 46.4, 50.6): put("SM_WarCageLamp", (x, .0, 3.395), 90)
    put("SM_WarBench", (48.6, 2.10, 0), 1); put("SM_WarStretcher", (48.7, -2.12, .0), rot=(0, 0, 1)); put("SM_WarCrate", (44.2, 2.08, 0), 92); put("SM_WarCrate", (44.75, 2.06, 0), 88); put("SM_WarCrateOpen", (44.5, 2.08, .40), 85); put("SM_WarCrate", (50.8, 2.1, 0), 3); put("SM_WarHelmet", (48.3, 2.1, .458), 20); put("SM_WarRadio", (49.0, 2.14, .458), 190); put("SM_WarBucket", (45.75, 2.15, 0), 30); put("SM_WarRifle", (50.2, -2.28, .50), rot=(4, -76, 88)); put("SM_WarRifle", (50.42, -2.30, .50), rot=(-5, -78, 93)); put("SM_WarTin", (48.05, 2.05, .458))
    for x, y, yaw, n in ((42.9, 1.95, 20, "C"), (40.3, -1.35, 60, "C")): put("SM_WarChunk" + n, (x, y, .07), rot=(8, 14, yaw), scale=.55)
    # In front: what has been shot off the wall.
    for n, x, y, z, r, s in (("D", 38.7, 4.9, .18, (14, -10, 35), 1.0), ("A", 37.9, -4.9, .20, (-12, 16, 110), 1.0), ("B", 39.0, -3.4, .12, (20, 8, 200), 1.0), ("B", 39.1, 3.3, .13, (-16, 12, 20), .95), ("A", 39.2, 6.0, .42, (30, 22, 80), .9), ("C", 38.2, 2.4, .06, (10, 30, 70), 1), ("C", 38.5, -2.2, .05, (40, 10, 10), .8), ("C", 36.1, -5.6, .12, (15, 0, 130), 1.1), ("B", 35.9, 5.3, .12, (-20, 8, 300), 1.0), ("D", 37.0, -6.4, .35, (24, 12, 160), .85), ("C", 37.2, 4.1, .04, (0, 25, 45), .7), ("C", 35.2, -2.9, .04, (12, 8, 250), .8)): put("SM_WarChunk" + n, (x, y, z), rot=r, scale=s)
    for x, y, yaw, s in ((39.2, 4.4, 40, 1.0), (39.3, -4.1, 190, 1.1), (39.45, 2.4, 300, .7), (38.9, -5.9, 100, 1.0), (39.4, 6.2, 12, 1.1), (36.6, 5.8, 70, .8)): put("SM_WarScree", (x, y, land(x, y) - .02), yaw, scale=s)
    put("SM_WarBagNest", (36.4, 4.9, land(36.4, 4.9) - .03), 150); put("SM_WarBagsA", (35.3, -2.1, .02), 96); put("SM_WarBagsB", (35.25, -4.5, .06), 88); put("SM_WarBagsC", (35.35, -3.2, .33), 93); put("SM_WarCrate", (36.4, -3.1, -.02), 20); put("SM_WarHelmet", (37.3, .95, .0), rot=(12, -8, 70)); put("SM_WarRifle", (37.8, -1.9, .03), rot=(84, 0, 130)); put("SM_WarCoil", (36.6, 6.6, land(36.6, 6.6) - .02), 4); put("SM_WarCoil", (36.3, -6.9, land(36.3, -6.9) - .05), -8)


def mouth():
    """The bank on both sides of the trench's mouth, held like its walls. These pieces look toward the gate (+x)."""
    for y, n in ((2.15, "PlanksC"), (4.25, "IronC"), (6.2, "PlanksB"), (-2.15, "IronA"), (-4.2, "PlanksA"), (-6.2, "IronB")): put("SM_War" + n, (34.42 + j(.03), y, j(.05)), rot=(-9 + j(1.5), 0, 90 + j(2)))
    for y in (1.12, 3.2, 5.25, 7.0, -1.12, -3.2, -5.2, -7.1): put("SM_WarPost" + q.choice("ABC"), (34.50 + j(.03), y, .02 + j(.08)), rot=(-8 + j(2), j(2), 90 + j(30)))
    for y, n in ((2.3, "A"), (4.7, "B"), (-2.4, "C"), (-4.8, "A"), (-6.9, "B"), (6.9, "C")): put("SM_WarBags" + n, (34.06, y, 2.10 + j(.03)), rot=(j(2), j(2), 90 + j(5)))
    at, _ = G.side(34.35, 1, 0, 2.28); put("SM_WarStrut", at, rot=(1.5, 0, 2)); wall("SM_WarPostC", 33.7, NORTH, .93); wall("SM_WarPostA", 33.7, SOUTH, .93)


def dugout():
    put("SM_WarDugout", (0, 0, 0)); put("SM_WarDoorBlanket", (-.62, 31.765, 1.89)); put("SM_WarBed", (1.0, 29.75, .012)); put("SM_WarBedding", (1.0, 29.75, .012)); put("SM_WarCrate", (.10, 30.10, .012), 84)
    put("SM_WarLamp", (.17, 30.33, .444), 25, id="WarLamp"); put("SM_WarRadio", (.06, 29.93, .446), 196); put("SM_WarHelmet", (.52, 28.225, 1.46), rot=(0, 84, 90)); put("SM_WarRifle", (-1.18, 28.36, .52), rot=(2, -80, 60)); put("SM_WarCrate", (-1.12, 29.20, .012), 91); put("SM_WarCrateOpen", (-1.12, 29.20, .412), 88); put("SM_WarTin", (-1.33, 29.75, 1.295)); put("SM_WarTin", (-1.34, 30.02, 1.295), 40); put("SM_WarBucket", (-1.22, 30.62, .012), 15); put("SM_WarSandbag", (1.15, 31.35, .012), 80); put("SM_WarHelmet", (-1.25, 30.15, 1.29), 200)
    # The locket is put in his hand by the game; here it lies on the crate so that it can be looked at.


def outside():
    (rx, ry) = fit(22, -14, 1.4); put("SM_WarCar", (22, -14, land(22, -14) - .24), rot=(rx + 6, ry + 5, 28))
    W_ = [(13, -6.3, 4), (17, -6.6, -6), (21, -6.9, 3), (25, -6.4, 8), (29, -6.8, -5), (33, -7.6, -14), (8.5, -6.5, 2), (4, -6.6, -5), (6, 7.0, 3), (10.5, 7.3, -4), (15, 8.0, 2), (18.4, 7.4, -8), (26, 7.2, 5), (30.5, 7.7, 9), (1, 7.4, -6)]
    for i, (x, y, yaw) in enumerate(W_):
        rx, ry = fit(x, y, 1.6); put(("SM_WarFenceA", "SM_WarCoil", "SM_WarFenceB", "SM_WarCoil")[i % 4], (x, y, land(x, y) - .06), rot=(rx * .5, ry, yaw))
    for i, (x, y) in enumerate(((36.6, -8.6), (33.2, -20.4), (16.4, -14.2), (12.2, -17.5), (27.6, -19.6), (33.8, -22.5), (6.4, -18.2), (38.4, -24), (19.5, -27.5), (1.5, -14.5), (-5.5, -14), (28.8, 16.4), (17.2, 14.6), (9.5, 14.4), (33, 20.5), (21, 24.5), (-7.5, 12), (14, 31), (6.5, 37.0), (30, 33), (45, -22), (52, -25), (43, 24), (50, 28), (24.6, -31), (9.8, -29))):
        n = "ABCBCA"[i % 6]; out("SM_WarTree" + n, x, y, (i * 77) % 360, .06, j(7), j(7), scale=round(q.uniform(.8, 1.15), 2))
    for i in range(34):                                                                     # a wood that was, further off
        a = q.uniform(0, 2 * PI); r = q.uniform(44, 72); x, y = 20 + r * math.cos(a), r * math.sin(a); out("SM_WarTree" + "ABC"[i % 3], x, y, q.uniform(0, 360), .06, j(9), j(9), scale=round(q.uniform(.8, 1.3), 2))
    for n, x, y, yaw in (("BagNest", 12.4, -12.4, 60), ("BagNest", 34.6, -12.0, 200), ("BagsA", 33.0, -17.4, 24), ("BagsC", 30.7, -18.4, 14), ("BagNest", 25.2, 14.6, 250), ("BagsB", 14.6, 13.8, 170)): out("SM_War" + n, x, y, yaw, .04)
    for n, x, y, yaw, s in (("A", 37.0, -11.8, 20, .8), ("C", 35.3, -12.3, 80, 1), ("C", 38.7, -15.6, 140, 1.1), ("B", 33.9, -9.0, 200, .8), ("B", 39.4, -10.8, 50, 1), ("C", 31.9, -12.2, 0, .8), ("D", 37.6, 10.9, 120, .9), ("B", 36.2, 9.2, 10, .9)): out("SM_WarChunk" + n, x, y, yaw, -.03, j(20), j(20), scale=s)
    out("SM_WarHelmet", 37.6, -14.6, 40, .02, 10, 14); out("SM_WarCrate", 36.2, -15.3, 60, .08, 6, -14); out("SM_WarRifle", 38.4, -13.5, 70, -.03, 84); out("SM_WarBucket", 34.6, -16.9, 0, -.05, 88); out("SM_WarSandbagB", 37.2, -13.4, 120, .02); out("SM_WarSandbag", 35.8, -12.6, 30, .02, 6)


def lights():
    L = lambda at, id=None, **k: put(None, at, kind="Light", light=k, **({"id": id} if id else {}))
    for at, s in LAMPS: L((at[0], at[1], at[2] - .196), type="Point", power=420, radius=7, kelvin=2500, source=.03, shadows=True)
    for x in (42.2, 46.4, 50.6): L((x, 0, 3.17), type="Point", power=900, radius=9, kelvin=5000, source=.04, shadows=True, id=f"WarTunnelLamp{int((x - 42) / 4)}")
    put(None, (.171, 30.33, .444 + .140), kind="Light", id="WarLampLight", light=dict(type="Point", power=620, radius=5.5, kelvin=2600, source=.02, shadows=True))
    L((-.62, 32.35, 1.75), type="Point", power=60, radius=2.5, rgb=(.35, .5, .8), source=.2, shadows=True)                                     # night behind the blanket
    for at, p, r in (((58, 46, 7), 90000, 60), ((-34, 26, 6), 60000, 50), ((14, -66, 6), 70000, 55)): L(at, type="Point", power=p, radius=r, rgb=(1.0, .36, .10), source=3.0, shadows=False, haze=2.0)       # fires far away
