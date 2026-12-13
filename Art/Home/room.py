# The room. Run by build_home.py. Metres, x from the door to the window, y from the kitchen wall to the sofa wall.
# kind says what it does in the game: Static, Prop, Hinge, Device, Switch, Pendant, Water, Train, Light, Empty.
import random as _r
_q = _r.Random(21)
j = lambda a: _q.uniform(-a, a)

# ---- shell. W and WY (middle of the window) come from build_home.py; LY is the middle of the low table
LY = 3.05
for m, at, yaw in (("SM_Shell", (0, 0, 0), 0), ("SM_Floor", (0, 0, 0), 0), ("SM_Skirting", (0, 0, 0), 0), ("SM_Services", (0, 0, 0), 0), ("SM_Landing", (0, 0, 0), 0),
                   ("SM_DoorFrame", (0, 3.70, 0), 90), ("SM_DoorFrame", (1.5, W, 0), 0), ("SM_WindowFrame", (7.20, WY, 1.475), 0), ("SM_Sill", (6.99, WY, .752), 0), ("SM_Radiator", (6.895, WY, 0), 0),
                   ("SM_CurtainRail", (6.915, WY, 2.44), 0), ("SM_Curtain", (6.915, WY - 1.74, 2.44), 0), ("SM_Curtain", (6.915, WY + 1.76, 2.44), 180),
                   ("SM_Kitchen", (1.12, 0, 0), 0), ("SM_Splashback", (1.10, 0, .955), 0), ("SM_KShelf", (2.35, 0, 1.57), 0), ("SM_Tap", (2.02, .072, .915), 0),
                   ("SM_Table", (2.55, 2.35, 0), 0), ("SM_Sofa", (5.05, W - .48, 0), 0), ("SM_Throw", (5.05, W - .48, 0), 0), ("SM_LowTable", (4.95, LY, .012), 0), ("SM_Plant", (6.44, .40, 0), 115), ("SM_Console", (5.05, .0, 0), 0),
                   ("SM_BookShelf", (5.05, W, 1.36), 180), ("SM_Poster", (2.75, W, 1.52), 0), ("SM_HookRail", (.50, W, 1.66), 0), ("SM_Scarf", (.50, W, 1.66), 0), ("SM_BreakerBox", (0, 2.90, 1.55), 0),
                   ("SM_Socket", (0, 2.55, .28), 0), ("SM_Socket", (3.98, 0, .28), 90), ("SM_Socket", (2.78, .009, 1.16), 90), ("SM_Socket", (3.70, W, .28), -90), ("SM_Switch", (0, 3.11, 1.10), 0), ("SM_Switch", (3.68, 0, 1.16), 90)):
    put(m, at, yaw)
put("SM_Rug", (5.0, LY + .02, .001), 1.5, tag="Soft")
put("SM_WindowGlass", (7.245, WY, 1.475), shadow=False)
put("SM_Fridge", (.76, .02, 0))

# The clock. The game turns the hands, so they are not fixed to the room; all three sit on the spindle and lie one over the other by themselves.
CLOCK = (3.62, W, 1.88); put("SM_WallClock", CLOCK, 180)
put(None, (CLOCK[0], CLOCK[1] - .0288, CLOCK[2]), 180, "Clock")

# ---- doors and drawers. open: degrees or metres, axis in the mesh's own space
Z, X, Y = (0, 0, 1), (1, 0, 0), (0, 1, 0)
# The leaf's origin is the hinge pin (HINGE in build_home.py), in the space of its frame.
put("SM_DoorLeaf", (-HINGE[1], 3.70 + HINGE[0], 0), 90, "Hinge", label="FRONT DOOR", axis=Z, open=-98, handle=(.742, -.042, 1.05), weight=2.2, sound="Door", noise=260)
put("SM_DoorLeaf", (1.5 + HINGE[0], W + HINGE[1], 0), 0, "Hinge", label="BEDROOM DOOR", axis=Z, open=-95, handle=(.742, -.042, 1.05), weight=2.2, sound="Door", locked=True)
put("SM_FridgeDoor", (.46, .58, 0), 0, "Hinge", label="FRIDGE", axis=Z, open=112, handle=(.50, .10, 1.12), weight=1.7, sound="Fridge", device="FridgeLight")
kx = lambda i: 1.12 + i * .6
put("SM_KDrawerL", (kx(.5), .576, .105), 0, "Hinge", label="DRAWER", slides=True, axis=Y, open=.40, handle=(0, .035, .25), weight=1.1, sound="Drawer", id="DrawerL")
put("SM_KDrawerS", (kx(.5), .576, .408), 0, "Hinge", label="DRAWER", slides=True, axis=Y, open=.40, handle=(0, .035, .175), weight=1.0, sound="Drawer", id="DrawerM")
put("SM_KDrawerS", (kx(.5), .576, .636), 0, "Hinge", label="DRAWER", slides=True, axis=Y, open=.40, handle=(0, .035, .175), weight=1.0, sound="Drawer", id="DrawerT")
for i in (1, 2): put("SM_KDoor", (kx(i) + .002, .576, .105), 0, "Hinge", label="CUPBOARD", axis=Z, open=105, handle=(.38, .035, .72), weight=.8, sound="Cupboard")
put("SM_OvenDoor", (kx(3.5), .577, .118), 0, "Hinge", label="OVEN", axis=X, open=-86, handle=(0, .06, .535), weight=1.4, sound="Oven", id="Oven")
put("SM_Towel", (kx(3.5), .577, .118), 0, "Static", parent="Oven")
put("SM_ConsoleDoor", (5.05 - .838, .421, .184), 0, "Hinge", label="CABINET", axis=Z, open=100, handle=(.505, .03, .176), weight=.7, sound="Cupboard")
put("SM_ConsoleDoor", (5.05 + .292, .421, .184), 0, "Hinge", label="CABINET", axis=Z, open=100, handle=(.505, .03, .176), weight=.7, sound="Cupboard")
put("SM_ConsoleDrawer", (5.05, .421, .184), 0, "Hinge", label="DRAWER", slides=True, axis=Y, open=.28, handle=(0, .03, .125), weight=.8, sound="Drawer")
put("SM_ConsoleDrawer", (5.05, .421, .362), 0, "Hinge", label="DRAWER", slides=True, axis=Y, open=.28, handle=(0, .03, .125), weight=.8, sound="Drawer")
put("SM_BreakerHatch", (.086, 2.765, 1.55), 0, "Hinge", label="BREAKER BOX", axis=Z, open=-108, handle=(.01, .245, 0), weight=.6, sound="Hatch", id="Hatch")

# ---- power
put("SM_BreakerLever", (.044, 2.90, 1.475), 0, "Switch", device="MAIN", label="MAIN BREAKER", turn=(0, 34, 0), sound="Breaker", behind="Hatch")
put("SM_Rocker", (.003, 3.11, 1.10), 0, "Switch", device="Pendant", label="LIGHT", turn=(0, 9, 0))
put("SM_Rocker", (3.68, .003, 1.16), 90, "Switch", device="KitchenStrip", label="COUNTER LIGHT", turn=(0, 9, 0))
put("SM_TapLever", (2.0385, .072, .985), 0, "Switch", device="Tap", label="TAP", turn=(-32, 0, 0), sound="Tap")
for i, (x, y, r) in enumerate(HOB):
    put("SM_Knob", (kx(3.5) - .195 + i * .13, .5975, .80), 0, "Switch", rot=(-90, 0, 0), device=f"Hob{i}", label="HOB", turn=(0, 0, 130), sound="Knob")
    put("SM_HobRing", (kx(3.5) + x, y, .9208), 0, "Device", device=f"Hob{i}", on=False, glow="COIL", hum="HobHum", scale=r / .09, light=dict(type="Point", at=(0, 0, .05), power=22, radius=1.1, kelvin=1500, shadows=False) if i != 3 else dict(type="Point", at=(0, .22, .03), power=9, radius=.8, kelvin=1500, shadows=True))      # the pot stands on this one, so only what gets out in front of it
put(None, (0, 0, 2.0), kind="Device", device="MAIN", on=True)
put("SM_Pendant", (2.55, 2.35, 2.505), 0, "Pendant", device="Pendant", on=True, extra="SM_Bulb", extra_at=(0, 0, -.90), length=.98, hum="BulbHum", hum_volume=.10,
    light=dict(type="Spot", at=(0, 0, -.965), power=430, radius=6.5, kelvin=2550, cone=(66, 82), source=.022))
put(None, (2.35, .17, 1.553), kind="Device", device="KitchenStrip", on=True, glow="LED", strip="SM_KShelf", light=dict(type="Rect", at=(0, 0, 0), power=80, radius=3.2, kelvin=3500, size=(2.2, .02), pitch=-90, yaw=90))
put("SM_Lamp", (5.74, .215, .562), 24, "Prop", label="HOLD TO PICK UP", surface="Metal", mass=1.1, fragile="SmallLamp", id="Lamp")
put(None, (5.74, .215, .562 + .245), 0, "Device", device="SmallLamp", on=True, glow="FILAMENT", parent="Lamp", light=dict(type="Point", at=(0, 0, 0), power=330, radius=5.0, kelvin=2350, source=.03))
put(None, (.76, .16, 1.60), 0, "Device", device="FridgeLight", on=False, glow="LED", strip="SM_Fridge", hum="Fridge", light=dict(type="Point", at=(0, .12, -.10), power=170, radius=2.6, kelvin=5200, source=.03))
put("SM_Screen", (5.05, 0, 1.36), 0, "Device", device="Screen", on=True, glow="SCREEN", label="SCREEN", hum="Tele", hum_volume=.30, light=dict(type="Rect", at=(0, .08, 0), power=240, radius=5.0, kelvin=7800, size=(1.3, .72), yaw=90, shadows=False))
put(None, (-1.2, 3.7, 2.40), kind="Device", device="Landing", on=True, own=True, glow="TUBE", strip="SM_Landing", hum="TubeHum", light=dict(type="Rect", at=(0, 0, 0), power=900, radius=5.5, kelvin=4600, size=(1.15, .03), pitch=-90))
put("SM_Stream", (2.02, .264, 1.136), 0, "Water", device="Tap", pool="SM_SinkWater", pool_at=(2.02, .30, .732), rise=.115, hum="TapRun", hum_volume=.7)

# ---- loose things. mass kg, brk: speed into something hard that breaks it, cm/s
def prop(mesh, x, y, z, yaw=0, rot=None, **k): put(mesh, (x, y, z), yaw, "Prop", rot=rot, **k)
CER, GLS = dict(surface="Ceramic"), dict(surface="Glass")
mug = lambda x, y, z, yaw=0, dark=False, **k: prop("SM_MugDark" if dark else "SM_MugBone", x, y, z, yaw, label="MUG", mass=.32, brk=330, **CER, **k)
tumbler = lambda x, y, z: prop("SM_Tumbler", x, y, z, j(180), label="GLASS", mass=.2, brk=270, **GLS)
plate = lambda x, y, z: prop("SM_Plate", x, y, z, j(180), label="PLATE", mass=.5, brk=280, **CER)
bowl = lambda x, y, z: prop("SM_Bowl", x, y, z, j(180), label="BOWL", mass=.35, brk=310, **CER)
bottle = lambda x, y, z: prop("SM_Bottle", x, y, z, j(180), label="BOTTLE", mass=.55, brk=360, **GLS)
chair = lambda x, y, yaw: prop("SM_Chair", x, y, .001, yaw, label="CHAIR", mass=4.6, surface="Wood")
S1 = 1.601                                            # open shelf
mug(1.33, .115, S1, 60); mug(1.455, .125, S1, 100, True); mug(1.575, .11, S1, 35); mug(1.70, .13, S1, 75, True)
for k in range(3): plate(1.98, .125, S1 + k * .0118)
for k in range(2): bowl(2.26, .122, S1 + k * .022)
for k in range(4): tumbler(2.47 + k * .088, .10 + (k % 2) * .05, S1)
prop("SM_CoffeeTin", 2.92, .115, S1, 200, label="COFFEE", mass=.6, surface="Metal"); prop("SM_SaltJar", 3.07, .12, S1, -60, label="SALT", mass=.5, surface="Ceramic")
bottle(3.29, .105, S1); bottle(3.385, .125, S1)
C = .9165                                             # worktop
prop("SM_Board", 1.46, .30, C, 4, label="BOARD", mass=.9, surface="Wood", id="Board"); mug(1.725, .15, C, 150, True)
# Half way through the carrots. x and y on the board itself; the slices are one piece and go where the board goes.
def on_board(x, y): c, s_ = math.cos(math.radians(4)), math.sin(math.radians(4)); return 1.46 + x * c - y * s_, .30 + x * s_ + y * c, C + .0205
prop("SM_Knife", *on_board(-.006, .086), 11, label="KNIFE", mass=.18, surface="Metal"); prop("SM_Carrot", *on_board(-.062, -.086), 178, label="CARROT", mass=.09, surface="Wood"); prop("SM_OnionHalf", *on_board(.096, -.058), 70, label="ONION", mass=.08, surface="Plastic")
put("SM_CarrotCut", on_board(-.044, -.012), 9, parent="Board"); prop("SM_BreadLoaf", 2.665, .37, C, 172, label="BREAD", mass=.5, surface="Cloth")
prop("SM_Soap", 2.36, .085, C, 70, label="SOAP", mass=.35, surface="Plastic"); bottle(2.60, .12, C)
prop("SM_Kettle", kx(3.5) + .155, .155, .9225, 205, label="KETTLE", mass=1.3, surface="Metal"); prop("SM_Pan", kx(3.5) - .14, .18, .9225, 78, label="PAN", mass=1.9, surface="Metal")
# Dinner, on the front ring, which the opening switches on (Hob3): Mara stirs there, and the camera sees it. One thing that nobody can knock apart. The lid is pushed back until it dips in on the
# near side and lies still there; the spoon stands on the floor of the pot and leans on the rim in the gap. OPEN is the way the gap looks.
OPEN = 40; pot = lambda along, z: (kx(3.5) + HOB[3][0] + along * math.cos(math.radians(OPEN)), HOB[3][1] + along * math.sin(math.radians(OPEN)), .9225 + z)
put("SM_Pot", pot(0, 0), OPEN); put("SM_Stew", pot(0, STEW), OPEN); put("SM_PotLid", pot(-.045, .1571), rot=(0, 5.7, OPEN), id="PotLid"); put("SM_WoodSpoon", pot(.0950, .1131), rot=(0, -50, OPEN))
put(None, pot(.045, .130), kind="Steam", id="PotSteam", needs="Hob3", lamp="KitchenStrip", catches=3, mouth=.15, height=.70, strength=2.0, sound="Simmer", volume=.35, lid="PotLid")
T = .7505                                             # table
plate(2.28, 2.10, T); prop("SM_BookOpen", 2.90, 2.17, T, -78, label="BOOK", mass=.35, surface="Paper", variant=3); mug(2.66, 2.02, T, -40, id="TeaMug"); put("SM_TeaSurface", (2.66, 2.02, T + .080), parent="TeaMug"); put(None, (2.66, 2.02, T + .088), kind="Steam", id="TeaSteam", parent="TeaMug", lamp="Pendant", catches=2.2, mouth=.05, height=.17, life=2.8, puffs=6, strength=.6); tumbler(2.47, 2.24, T); bottle(2.385, 2.30, T); tumbler(2.48, 2.13, T); bowl(2.09, 2.62, T)
# Lily's end. Her pencil comes down on the right-hand page (TableDraw). Two places stay free for the plates: (3.10, 2.35) and (2.02, 2.35).
prop("SM_Sketchbook", 2.53, 2.563, T, 184, label="SKETCHBOOK", mass=.5, surface="Paper"); prop("SM_PencilCup", 2.83, 2.60, T, 30, label="PENCILS", mass=.12, surface="Metal")
chair(2.22, 1.66, 84); chair(3.02, 1.60, 112); chair(2.47, 3.12, -98)
Q = .386                                              # low table
for k, (m, h, v) in enumerate((("SM_Book1", .031, 9), ("SM_Book0", .022, 4), ("SM_Book2", .016, 15))):
    prop(m, 4.64 - .012 * k, LY - .04 + .01 * k, Q + sum(x[1] for x in (("SM_Book1", .031), ("SM_Book0", .022), ("SM_Book2", .016))[:k]) + h / 2 + .0015 * (k + 1), rot=(0, 90, 12 + 17 * k), label="BOOK", mass=.5, surface="Paper", variant=v, lie=True)
mug(5.12, LY - .10, Q, 20); tumbler(5.22, LY + .12, Q)
prop("SM_Pillow", 4.48, W - .67, .700, rot=(62, 0, -24), label="CUSHION", mass=.7, surface="Cloth"); prop("SM_Pillow", 5.28, W - .62, .712, rot=(66, 0, 9), label="CUSHION", mass=.7, surface="Cloth")
B = 1.3835                                            # bookshelves: spines out, a few leaning
def row(x, z, n, seed):
    r = _r.Random(seed)
    for i in range(n):
        m, h, t = r.choice((("SM_Book0", .205, .022), ("SM_Book0", .205, .022), ("SM_Book1", .232, .031), ("SM_Book2", .190, .016)))
        x += t / 2; prop(m, x, W - .125 + r.uniform(-.006, .006), z, 180, label="BOOK", mass=.45, surface="Paper", variant=r.randrange(20)); x += t / 2 + .0007
    return x
e = row(4.36, B, 14, 1)
prop("SM_Book1", 5.28, W - .12, B + .0165, rot=(0, 90, 176), label="BOOK", mass=.5, surface="Paper", variant=11); prop("SM_Book0", 5.285, W - .122, B + .031 + .0125, rot=(0, 90, 188), label="BOOK", mass=.45, surface="Paper", variant=18)
row(5.50, B, 8, 4); row(4.40, B + .42, 8, 7); bowl(5.02, W - .12, B + .42); row(5.36, B + .42, 11, 9)
# Inside things, found by opening them.
for k in range(3): bottle(.56 + k * .075, .30 + .03 * (k % 2), .4265)
bowl(.86, .30, .7465); prop("SM_SaltJar", .64, .28, .7465, 20, label="JAR", mass=.5, surface="Ceramic"); bottle(.92, .33, 1.0665); prop("SM_CoffeeTin", .70, .30, 1.0665, 40, label="TIN", mass=.6, surface="Metal")
prop("SM_Soap", kx(1) + .12, .36, .1195, 0, label="SOAP", mass=.35, surface="Plastic"); prop("SM_Pan", kx(2) + .32, .30, .1195, 130, label="PAN", mass=1.9, surface="Metal")
for k in range(2): plate(kx(2) + .20, .28, .4875 + k * .0118)
for x, y in ((-.12, -.14), (.02, -.17), (.13, -.12)): tumbler(kx(.5) + x, .576 + y, .408 + .0375)
mug(kx(.5) - .10, .42, .636 + .0375, 10); prop("SM_Book2", 5.00, .25, .184 + .0185 + .010, rot=(0, 90, 80), label="BOOK", mass=.4, surface="Paper", variant=6)
prop("SM_Book1", 5.50, .20, .1815, 180, label="BOOK", mass=.5, surface="Paper", variant=13); prop("SM_Book0", 5.534, .20, .1815, 180, label="BOOK", mass=.45, surface="Paper", variant=8)

# ---- outside: see city.py. Roof signs and the train are placed here because the game knows them by name
import city as _city
_city.layout(put, WY)
put("SM_SignHalden", (91.2, -2.9, -10.5), 3, shadow=False); put("SM_SignQuay", (52.0, -22.2, -12.8), -5, shadow=False)
put("SM_Train", (37.35, WY - 260, -19.9), 0, "Train", run=(0, 420, 0), sweep=(11.0, WY, -.2))

# ---- light that nobody switches: the city through the window
# The room gets this light at full strength. Standing at the glass it would burn his jacket white, so he gets his own softer copy.
put(None, (7.60, WY, 1.9), kind="Light", light=dict(type="Rect", power=1150, radius=9, rgb=(.46, .63, .70), size=(3.1, 1.4), yaw=180, pitch=-13, only="room"))
put(None, (8.60, WY, 2.1), kind="Light", light=dict(type="Rect", power=420, radius=9, rgb=(.46, .63, .70), size=(3.1, 1.4), yaw=180, pitch=-13, only="him"))
put(None, (12.5, WY + 3.3, -.6), kind="Light", light=dict(type="Spot", power=900, radius=16, rgb=(1.0, .42, .18), yaw=207, pitch=12, cone=(10, 24), source=.25, only="room"))
put(None, (7.1, WY, 1.4), kind="Empty", role="Rain"); put(None, (2.0, WY, 1.5), kind="Empty", role="Room"); put(None, (1.55, 3.55, 0), kind="Empty", role="Start")
