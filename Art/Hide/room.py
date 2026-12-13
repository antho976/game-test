# The basement. Run by build_hide.py. Metres: x from the beds (0) to the door (8), y from the window wall (0) to the shelf, table and map wall (6).
# Prop: can be picked up. Static with moves=True: the game moves or removes it and knows it by its id. tag="Soft": nothing bumps into it.
import random as _r
_q = _r.Random(4); j = lambda a: _q.uniform(-a, a)
prop = lambda mesh, x, y, z, yaw=0, **k: put(mesh, (x, y, z), yaw, "Prop", **k)

# ---- shell
for m in ("WallS", "WallN", "WallW", "WallE", "Ceiling", "Beam", "Floor", "Pipes", "Window", "Boards", "DoorFrame", "Crumbs", "Cable", "Exhaust"): put("SM_Hide" + m, (0, 0, 0))
put("SM_HideLine", (0, 0, 0), tag="Soft")
put("SM_HidePillar", (PX, PY, 0)); put("SM_HideDrain", (*DRAIN, 0), 2)
put("SM_HideFixture", (5.2, 4.55, H)); put("SM_HideFixture", (2.0, 2.15, H), 180)
put("SM_HideDoor", (HX, HY, 0), 90, id="HideDoor", moves=True, label="DOOR", axis=(0, 0, 1), open=95, handle=(.80, .05, .95), sound="Door")

# ---- Elias's corner. The cot's canvas is 45 cm up; he sits on the room side, at about (1.40, 1.5)
put("SM_HideBed", (1.1, 1.475, 0)); put("SM_HideSleepingBag", (1.1, 1.475, 0), tag="Soft"); put("SM_HidePillow", (1.09, .70, .462), 7, tag="Soft")
put("SM_HideBoots", (1.66, 1.62, 0), -8, id="HideBoots", moves=True)
put("SM_HideCrate", (1.74, .66, 0), 4); put("SM_HideCup", (1.70, .60, .346), 200); put("SM_HideBookOpen", (1.86, .72, .346), 64)

# ---- the second cot, the third place on pallets, the fourth already rolled up
put("SM_HideBed", (.43, 3.98, 0), 180); put("SM_HideBlanket", (.43, 3.98, 0), 180, tag="Soft"); put("SM_HidePillow", (.44, 4.73, .462), 176, tag="Soft"); put("SM_HideBooks", (.98, 4.62, 0), 24)
put("SM_HidePallet", (3.27, .47, 0), .6); put("SM_HidePallet", (4.49, .465, 0), 179.2); put("SM_HideMattress", (3.66, .47, .145), 1); put("SM_HideBagRust", (3.66, .47, .270), 1, tag="Soft"); put("SM_HidePillow", (2.92, .46, .282), 96, tag="Soft")
put("SM_HideCardboard", (7.44, 1.18, 0), 1); put("SM_HideBedroll", (7.36, .44, .018), 8); put("SM_HideCarton", (6.62, .38, 0), 84)

# ---- cards on a crate, two seats
put("SM_HideRug", (2.56, 1.92, 0), 91, tag="Soft")
put("SM_HideCrate", (2.62, 1.48, .008), 93); put("SM_HideCards", (2.62, 1.48, .354), 8); put("SM_HideCrate", (2.74, 2.28, .008), -14)

# ---- the table, and what he packs. Loose: origin at the base
put("SM_HideTable", (4.6, 5.2, 0), 0); T = .7606
BOT, MET = dict(label="WATER", mass=2.0, surface="Plastic"), dict(label="FOOD", mass=.45, surface="Metal")
prop("SM_HideWater", 4.00, 5.36, T, 200, **BOT); prop("SM_HideWater", 4.125, 5.29, T, 75, **BOT)
prop("SM_HideTin", 4.33, 5.33, T, 250, **MET); prop("SM_HideTin", 4.418, 5.385, T, 120, **MET); prop("SM_HideTin", 4.405, 5.275, T, 268, **MET); prop("SM_HideTin", 4.375, 5.325, T + .1103, 285, **MET)
prop("SM_HideBattery", 4.61, 5.40, T, 9, label="BATTERY", mass=1.6, surface="Metal")
prop("SM_HideTorch", 4.60, 5.03, T, 158, label="TORCH", mass=.35, surface="Metal")
prop("SM_HideAmmo", 4.88, 5.30, T, 10, label="AMMO", mass=.65, surface="Wood"); prop("SM_HideAmmo", 5.02, 5.10, T, -24, label="AMMO", mass=.65, surface="Wood")
prop("SM_HideBandage", 5.24, 5.33, T, -12, label="BANDAGE", mass=.1, surface="Cloth")
put("SM_HideKnifeRoll", (5.20, 4.97, T), 17)
for x, y, a in ((4.87, 5.10, 30), (4.845, 5.135, 110), (4.80, 5.045, 200), (4.90, 5.045, 75)): put("SM_HideRound", (x, y, T), a)
put("SM_HideCup", (3.90, 5.02, T), 330)
put("SM_HideBackpack", (3.5, 5.15, 0), 0, id="HideBackpack", moves=True)

# ---- by the door: two who are ready. The radio hangs on the strap of the pack
PK = ((7.79, 4.02, 0), -84)
put("SM_HidePackFull", *PK); _m = xf(PK[0], (0, 0, PK[1])) @ V((-.102, -.176, .470)); put("SM_HideRadio", tuple(_m), PK[1] + 4, id="HideRadio", moves=True)
put("SM_HideDuffel", (7.16, 4.30, 0), 66)

# ---- the map. He takes it down last
put("SM_HideMap", (6.2, 5.985, 1.5), 0, id="HideMap", moves=True)

# ---- shelf, back to the wall; LEVELS are the tops of its boards
SX, SY = 2.30, 5.955; put("SM_HideShelf", (SX, SY, 0), 0); on = lambda m, x, y, lv, yaw=0, z=0.0: put(m, (SX + x, SY - y, LEVELS[lv] + z - .004), yaw)
on("SM_HideToolbox", -.30, .19, 0, 3); on("SM_HideRope", .26, .19, 0, 20); on("SM_HideCarton", -.33, .19, 1, 2); on("SM_HideBooks", .06, .20, 1, 97); on("SM_HideTinB", .24, .14, 1, 40); on("SM_HideTinB", .33, .15, 1, 170); on("SM_HideTinB", .28, .23, 1, 290); on("SM_HideTinB", .40, .24, 1, 15)
for i, (x, y) in enumerate(((-.50, .12), (-.40, .20), (-.49, .26), (-.30, .10), (-.20, .16), (-.29, .25))): on("SM_HideJarFood", x, y, 2, 50 * i)
for i, (x, y, z) in enumerate(((.02, .12, 0), (.115, .15, 0), (.06, .235, 0), (.07, .14, .1103))): on("SM_HideTinB", x, y, 2, 70 * i + 200, z)
for i, (x, y, z) in enumerate(((.30, .13, 0), (.30, .13, .0603), (.40, .20, 0), (.50, .12, 0), (.50, .125, .0603), (.495, .12, .1206))): on("SM_HideTinC", x, y, 2, 47 * i + 190, z)
on("SM_HideJarNails", -.50, .14, 3, 10); on("SM_HideJarNails", -.40, .11, 3, 80); on("SM_HideJarNails", -.42, .24, 3, 200); on("SM_HideHammer", -.06, .25, 3, 168); on("SM_HidePliers", .06, .15, 3, 205); on("SM_HideSpanner", -.14, .12, 3, 12); on("SM_HideTapeRoll", .33, .16, 3); on("SM_HideTapeRoll", .335, .163, 3, 40, .0485); on("SM_HideBooks", .49, .20, 3, 82)
on("SM_HideRope", -.28, .20, 4, 160); on("SM_HideTinC", .10, .18, 4, 30); on("SM_HideStove", .38, .20, 4, 186)
put("SM_HideSaw", (3.30, 5.985, 1.72), 0)
put("SM_HideWaterCan", (1.22, 5.70, 0), 6); put("SM_HideWaterCan", (.84, 5.73, 0), 176); put("SM_HideWaterCan", (1.06, 5.40, 0), 28)

# ---- kitchen: an old workshop cupboard against the door wall
CX, CY, CZ = 7.985, 5.28, .842; put("SM_HideLantern", (CX - .33, CY + .07, CZ - .002), 200); put(None, (CX - .33, CY + .07, CZ + .113), kind="Light", light=dict(type="Point", power=260, radius=4.5, kelvin=2500, source=.02, shadows=True)); put("SM_HideCabinet", (CX, CY, 0), 0); put("SM_HideStove", (CX - .21, CY - .20, CZ - .002), -90); put("SM_HidePot", (CX - .21, CY - .155, CZ + .110), 205)
put("SM_HideTinC", (CX - .10, CY + .16, CZ - .002), 190); put("SM_HideTinB", (CX - .11, CY + .27, CZ - .002), 140); put("SM_HideCup", (CX - .28, CY + .16, CZ - .002), 130); put("SM_HideCup", (CX - .22, CY + .30, CZ - .002), 40); put("SM_HideJarFood", (CX - .33, CY + .33, CZ - .002), 0)

# ---- power and heat
put("SM_HideGenerator", *GEN); put("SM_HideFuelCan", (6.30, .80, 0), 24); put("SM_HideBucket", (5.75, 1.52, 0), 33)

# ---- hung up
put("SM_HideJacket", (PX - PW / 2 - .002, PY + .02, 1.735), 0, tag="Soft")
_a = math.degrees(math.atan2(LINE_END[1] - PY + .21, LINE_END[0] - PX - .02))
put("SM_HideShirt", tuple(on_line(.36)), _a, tag="Soft"); put("SM_HideSocks", tuple(on_line(.69)), _a, tag="Soft")

# ---- light
LX, LY, LYAW = 2.96, 4.36, 27; put("SM_HideLamp", (LX, LY, 0), LYAW, id="HideLamp")
_l = xf((LX, LY, 0), (0, 0, LYAW)) @ V((LAMP_HEAD[0] + .02, 0, LAMP_HEAD[2] - .02))
put(None, tuple(_l), kind="Light", light=dict(type="Spot", power=1500, radius=8, kelvin=4200, yaw=LYAW, pitch=LAMP_TILT, cone=(38, 66), source=.09, shadows=True))
put(None, (2.95, -.12, 2.24), kind="Light", light=dict(type="Rect", power=5200, radius=10, rgb=(.60, .78, .90), size=(.68, .42), yaw=100, pitch=-26, shadows=True))
put(None, (2.6, 2.6, 1.5), kind="Empty", role="Room")
