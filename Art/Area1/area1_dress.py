"""What stands and lies about: a delivery van of its own, and the place of every loose thing. Sizes and places keep to the cover in layout.py."""
from area1_kit import *
import wrecks as w0
from wrecks import Body, soften, above, car
F, KB = plan.FLOOR, plan.KERB

def van():
    """The chemist's delivery van, left where it was being unloaded."""
    b = Body(4.72, 2.00, [(-2.36, 2.16), (-2.28, 2.27), (-1.5, 2.33), (.55, 2.31), (1.02, 2.20), (1.82, 1.34), (2.16, 1.20), (2.36, .96)], [(-2.36, 1.26), (0, 1.24), (1.2, 1.20), (1.85, 1.10), (2.36, .80)], [(-2.36, .97), (-2.0, 1.0), (1.4, 1.0), (2.36, .88)], [(-2.36, .92), (.6, .91), (1.4, .84), (2.36, .80)], low=.30, r=.22)
    D = [("F", soften([(.42, .42), (1.22, .42), (1.50, .74), (1.56, 1.12), (1.04, 1.96), (.86, 2.08), (.42, 2.10)], .05), soften(above(b, .50, 1.46, .05, .22), .05)), ("S", soften([(-.98, .42), (.36, .42), (.36, 2.10), (-.98, 2.10)], .06), None)]
    c = dict(doors=D, axles=(-1.36, 1.50), r=.35, screen=soften([(1.80, -.70), (1.80, .70), (1.10, .68), (1.10, -.68)], .07), hood=soften([(1.90, -.74), (1.90, .74), (2.14, .70), (2.20, 0), (2.14, -.70)], .05), hz=.95, lamps={"l": soften([(.56, .74), (.88, .78), (.86, .94), (.56, .90)], .04), "r": soften([(-.88, .78), (-.56, .74), (-.56, .90), (-.86, .94)], .04)}, boot=soften([(-.84, .50), (.84, .50), (.80, 2.08), (-.80, 2.08)], .06), boot_top=False, tails={"l": soften([(.87, .90), (.96, .90), (.95, 1.26), (.87, 1.26)], .02), "r": soften([(-.96, .90), (-.87, .90), (-.87, 1.26), (-.95, 1.26)], .02)}, grille=[soften([(-.46, .66), (.46, .66), (.46, .80), (-.46, .80)], .03), soften([(-.70, .36), (.70, .36), (.64, .54), (-.64, .54)], .04)],
             seats=[(.72, .46), (.72, -.46)], dash=1.02, plate=.62, spokes=4, rim="StreetRust", cab=(-2.2, 1.0), open={"FR": 34}, glass={"screen": (1, 40, (1.5, .3, 1.7, .10)), "FL": "gone"}, flat=(.10, .05, .12, .02), leaves=170, rust=.40, hits=[((-.9, 1.1, 1.5), (0, -1, 0), .08, .7), ((1.9, -1.0, .7), (-.4, 1, 0), .14, .6)], clad=.44)
    car("SM_Area1Van", b, "Area1CarWhite", c)
def build(asset): asset(van, "Van")

def many(names, spots, **e):
    for n, (x, y, z, yaw) in zip(names * 99, spots): put1(n, (x, y, z), yaw, **e)
def place():
    q = random.Random(17)
    # ------------------------------------------------ the shop
    for n, x, yaw in (("ShelfA", 15.6, 0), ("ShelfC", 18.1, 180), ("ShelfB", 23.2, 0), ("ShelfA", 25.7, 180)): put1("Area1" + n, (x, -11.4, F), yaw)
    for n, x in (("CounterC", 16.1), ("CounterB", 19.1), ("CounterA", 22.1)): put1("Area1" + n, (x, -14.7, F), 90)
    for n, x, y in (("Drawers", 18.72, -16.40), ("WallShelfB", 20.93, -16.395), ("Drawers", 23.14, -16.40), ("WallShelfA", 25.35, -16.395)): put1("Area1" + n, (x, y, F), 90)
    for n, x, y, yaw in (("WallShelfA", 13.41, -9.65, 0), ("WallShelfB", 13.41, -12.08, 0), ("WallShelfB", 27.89, -9.62, 180), ("WallShelfA", 27.89, -12.04, 180), ("WallShelfB", 27.89, -14.46, 180)): put1("Area1" + n, (x, y, F), yaw)
    put1("Area1Scales", (22.35, -8.12, F), -95); put1("Area1Stool", (20.3, -15.5, F), 40); put1("Area1Basket", (19.6, -9.3, F), 75); put1("Area1Basket", (24.6, -8.6, F), 210)
    many(["Area1LitterA", "Area1LitterB", "Area1LitterC"], [(16.9, -10.6, F, 20), (19.2, -12.4, F, 100), (21.9, -10.9, F, 200), (24.4, -11.7, F, 80), (26.7, -10.2, F, 265), (21.0, -15.6, F, 5), (17.9, -15.7, F, 170), (25.6, -15.6, F, 30), (14.5, -10.9, F, 280), (22.5, -8.9, F, 140), (16.9, -13.7, F, 60), (25.0, -14.0, F, 310)], collision=False)
    many(["Area1GlassLitter"], [(14.9, -8.4, F, 0), (16.6, -8.3, F, 130), (20.9, -8.3, F, 60), (15.4, -6.9, KB, 200), (24.2, -8.3, F, 250)], collision=False)
    many(["Area1CeilingTile"], [(16.9, -9.2, F, 30), (21.4, -12.8, F, 75), (24.6, -13.3, F, 190), (19.9, -10.4, F, 250)])
    # ------------------------------------------------ the back rooms
    put1("Area1Gurney", (18.9, -17.17, F), 2); put1("Area1WheelChair", (25.5, -19.9, F), 35); put1("Area1StoreRack", (13.47, -23.9, F), 0); put1("Area1StoreRack", (17.35, -21.65, F), 90); put1("Area1Fridge", (18.08, -24.66, F), 180); put1("Area1Sink", (13.2, -20.4, F), 0)
    put1("Area1Bench", (24.22, -21.8, F), 180); put1("HideTable", (21.5, -22.45, F), 4); put1("Area1LockerOpen", (20.20, -24.80, F), 90); put1("Area1Stool", (22.5, -21.5, F), 110); put1("HideCup", (21.2, -22.3, F + .75), 0); put1("HideRadio", (21.85, -22.55, F + .75), -100)
    put1("HideCarton", (14.4, -19.7, F), 15); put1("HideCarton", (16.0, -21.75, F), 78); put1("HideBucket", (27.5, -20.9, F), 0); put1("HideCabinet", (27.75, -22.7, F), 180)
    many(["Area1LitterB", "Area1LitterC", "Area1LitterA"], [(15.4, -18.2, F, 40), (20.9, -18.0, F, 200), (26.6, -18.2, F, 120), (15.5, -20.6, F, 300), (16.6, -23.7, F, 80), (22.9, -23.9, F, 10), (20.0, -20.6, F, 150), (26.2, -22.0, F, 250)], collision=False)
    # ------------------------------------------------ the street
    put1("Area1Barrier", (17.4, -3.15, 0), 92, wet=True); put1("Area1Barrier", (23.6, -.15, 0), 86, wet=True); put1("StreetBarricadeA", (30.2, 1.4, 0), 70, wet=True); put1("Area1BinA", (22.9, -6.9, KB), 100, wet=True); put1("Area1BinA", (2.6, 6.7, KB), -80, wet=True); put1("Area1CrateStack", (28.9, -6.7, KB), 12, wet=True)
    # ------------------------------------------------ the alley
    put1("Area1Dumpster", (11.02, -12.4, .01), 2, wet=True); put1("Area1Crates", (11.7, -15.75, 0), 90, wet=True); put1("Area1Pallets", (12.46, -22.45, 0), 4, wet=True); put1("Area1BinA", (10.86, -10.3, 0), 12, wet=True); put1("Area1AirUnit", (12.80, -13.0, 2.3), 180, wet=True); put1("Area1MeterBox", (13.0, -20.4, .75), 180, wet=True)
    put1("StreetPapers", (11.8, -14.2, .012), 60, wet=True, collision=False); put1("StreetLeavesA", (11.9, -19.6, .012), 10, wet=True, collision=False); put1("StreetLeavesB", (11.2, -23.9, .012), 110, wet=True, collision=False)
    # ------------------------------------------------ the yard
    put1("Area1Van", (18.55, -33.5, .0), 180 + 1.5, wet=True); put1("StreetCarD", (22.15, -40.1, 0), 93, wet=True); put1("StreetCarA", (16.1, -39.4, 0), 176, wet=True)
    put1("Area1PlanterA", (16.1, -29.45, 0), 90, wet=True); put1("Area1PlanterB", (22.1, -29.35, 0), 90, wet=True); put1("Area1PlanterA", (22.1, -44.75, 0), -90, wet=True); put1("Area1Barrier", (22.6, -33.95, 0), 88, wet=True); put1("Area1Barrier", (19.25, -37.4, 0), 1, wet=True)
    put1("Area1BinA", (9.72, -38.0, 0), 3); put1("Area1BinA", (9.74, -38.68, 0), -5); put1("Area1CrateStack", (26.5, -36.9, plan.DOCK_Z), 8); put1("Area1StoreRack", (29.2, -41.2, plan.DOCK_Z), 180); put1("Area1GasBottles", (26.1, -42.5, plan.DOCK_Z), 90); put1("HideCarton", (28.3, -39.5, plan.DOCK_Z), 30); put1("HidePallet", (27.6, -33.2, plan.DOCK_Z), 12)
    many(["StreetLeavesA", "StreetLeavesB"], [(14.4, -28.6, .012, 0), (20.0, -31.4, .012, 80), (24.8, -44.8, .012, 190), (17.0, -44.2, .012, 250), (24.6, -30.6, .012, 300), (14.2, -36.2, .012, 120)], collision=False, wet=True)
    # ------------------------------------------------ the passage
    put1("Area1BinA", (17.6, -49.72, 0), 4); put1("Area1BinA", (17.6, -50.32, 0), -3); put1("Area1CrateStack", (19.34, -53.5, 0), 5); put1("StreetPapers", (18.6, -51.8, .012), 20, collision=False); put1("Area1LitterC", (18.2, -55.4, .01), 70, collision=False)
    try: import area1_lights; area1_lights.place()
    except ModuleNotFoundError: pass
