"""The plan of the first playable area, in metres: x east, y north, z up, 0 = the road. One source for the grey version, the models and the map.
Way through:  street -> chemist's shop -> back rooms -> yard -> passage -> metro stairs. Besides the shop, the dark alley leads to the same back rooms.

                      north
   rubble |  S T R E E T   (34 x 15)             | bus, rubble
          |  start ->                  lone one  |
   shops  |alley|  S H O P  (15 x 9)      | shops
          |     |  counter                |
          |     |door   C O R R I D O R   |
          |     | store | lockers | lobby |
        --+gate-+-------+---------+-door--+--
        | pillars                     | dock |
        | (dark)      Y A R D         | cage |
        |             (20 x 20)       |      |
        ------------| passage |--------------
                    |  gate   |
                    M E T R O   stairs down, exit
"""
# ---------------------------------------------------------------- the spaces
STREET = (-4.0, 38.5, -7.5, 7.5)                # x0, x1, y0, y1: between the house fronts
KERBS = (-4.5, 4.5); KERB = .14
ALLEY = (10.4, 13.0, -25.3, -7.5)
SHOP = (13.2, 28.1, -16.6, -7.75)
FLOOR = .15                                    # floors of the chemist's
SHOP_H, BACK_H = 3.35, 2.80                    # ceilings
CORRIDOR = (13.2, 28.1, -19.0, -16.8)
STORE = (13.2, 18.5, -25.1, -19.2)
STAFF = (18.7, 24.5, -25.1, -19.2)
LOBBY = (24.7, 28.1, -25.1, -19.0)
YARD = (9.2, 29.6, -45.7, -25.3)
GALLERY = (9.2, 12.6, -45.7, -27.0); GALLERY_H = 2.95
DOCK = (25.6, 29.6, -43.0, -31.0); DOCK_Z = 1.0
PASSAGE = (17.2, 19.8, -57.7, -45.7); PASSAGE_H = 2.95
PLAZA = (11.0, 26.0, -74.0, -57.7)
STAIRS = (16.5, 20.5, -68.6, -61.8); STAIR_N, STAIR_RISE = 22, .165

# ---------------------------------------------------------------- openings: centre, width, height. axis: the way the wall runs
OPEN = dict(
    front=(20.65, -7.6, 1.9, 2.45, "x"), window_w=(15.55, -7.6, 4.1, 2.9, "x"), window_e=(25.75, -7.6, 4.1, 2.9, "x"),
    counter=(16.6, -16.7, 1.25, 2.25, "x"), side=(13.1, -17.9, 1.2, 2.2, "y"), store=(15.2, -19.1, 1.2, 2.2, "x"), staff=(21.6, -19.1, 1.2, 2.2, "x"),
    back=(26.4, -25.2, 1.5, 2.3, "x"), gate=(11.7, -25.0, 2.4, 2.4, "x"), passage=(18.5, -45.8, 2.6, 2.95, "x"), shutter=(18.5, -57.4, 2.4, 2.6, "x"))

# ---------------------------------------------------------------- where play happens. The play script reads these as TargetPoints: (x, y, z of the floor, yaw)
POINTS = dict(
    P_Start=(0.0, -1.0, 0, 0), P_Exit=(18.5, -70.6, -3.63, -90),
    P_Pistol=(3.2, -2.6, 0, 0),
    P_Loot1=(16.0, -15.8, FLOOR, 0), P_Loot2=(14.6, -24.3, FLOOR, 0), P_Loot3=(23.8, -24.4, FLOOR, 0), P_Loot4=(28.6, -42.2, DOCK_Z, 0), P_Loot5=(10.2, -44.6, 0, 0), P_Loot6=(29.0, 5.9, KERB, 0),
    P_Medkit=(13.9, -22.0, FLOOR, 0),
    P_Hide1=(19.2, -24.7, FLOOR, 90), P_Hide2=(9.75, -34.0, 0, 0), P_Hide3=(10.85, -21.6, 0, 0),
    P_Lone=(27.0, -3.0, 0, 0), P_Shop=(21.9, -12.2, FLOOR, 90), P_Corridor=(23.6, -17.9, FLOOR, 180), P_Store=(17.2, -23.6, FLOOR, 45),
    P_Yard1=(17.0, -31.3, 0, 120), P_Yard2=(23.4, -36.6, 0, 60), P_Yard3=(14.4, -43.0, 0, 80), P_Yard4=(27.4, -35.0, DOCK_Z, 180),
    P_Behind1=(11.7, -26.4, 0, -90), P_Behind2=(28.4, -28.2, 0, -90),
    P_Check1=(20.65, -6.0, KERB, -90), P_Check2=(26.4, -23.6, FLOOR, -90), P_Check3=(18.5, -47.6, 0, -90))
DARK = [(10.4, 13.0, -25.0, -9.5), (9.2, 12.4, -45.7, -27.0), (13.2, 18.5, -25.1, -19.2), (13.2, 17.4, -12.8, -7.9)]     # he is hard to see here: x0, x1, y0, y1

# ---------------------------------------------------------------- the grey version
GREY = []                                                                                  # (name, x0, x1, y0, y1, z0, z1, look)
def box(n, x0, x1, y0, y1, z0, z1, look="Wall"): GREY.append((n, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, look))
def wall(n, axis, at, a, b, z0, z1, gaps=(), t=.2, sill=None):
    """A wall along an axis, with openings (centre, width, height above z0 of the opening's foot)."""
    put = lambda s, e, lo, hi: e - s > .01 and hi - lo > .01 and (box(n, s, e, at - t / 2, at + t / 2, lo, hi) if axis == "x" else box(n, at - t / 2, at + t / 2, s, e, lo, hi))
    s = a
    for c, w, h, foot in sorted(gaps): put(s, c - w / 2, z0, z1); put(c - w / 2, c + w / 2, foot + h, z1); put(c - w / 2, c + w / 2, z0, foot); s = c + w / 2
    put(s, b, z0, z1)
def grey():
    GREY.clear(); S, A, Y = STREET, ALLEY, YARD
    # ground
    box("Road", -14, 60, -4.5, 4.5, -.3, 0, "Floor"); box("Pavement", -14, 60, -7.6, -4.5, -.3, KERB, "Floor"); box("Pavement", -14, 60, 4.5, 7.6, -.3, KERB, "Floor")
    box("Alley floor", A[0] - .2, A[1], Y[3], -7.6, -.3, 0, "Floor"); box("Shop floor", 13.0, 28.3, Y[3], -7.5, -.3, FLOOR, "Floor"); box("Yard floor", Y[0] - .2, Y[1] + .2, Y[2], Y[3], -.3, 0, "Floor"); box("Passage floor", 17, 20, -57.7, Y[2], -.3, 0, "Floor")
    P = PLAZA; T = STAIRS; box("Plaza", P[0], T[0], P[2], P[3], -.3, 0, "Floor"); box("Plaza", T[1], P[1], P[2], P[3], -.3, 0, "Floor"); box("Plaza", T[0], T[1], T[3], P[3], -.3, 0, "Floor")
    d = (T[3] - T[2]) / STAIR_N
    for i in range(STAIR_N): box("Step", T[0], T[1], T[3] - (i + 1) * d, T[3] - i * d, -4.2, -(i + 1) * STAIR_RISE, "Cover")
    low = -STAIR_N * STAIR_RISE; box("Metro floor", T[0], T[1], P[2], T[2], -4.2, low, "Floor"); wall("Stair wall", "y", T[0] - .1, P[2], T[3], -4.2, 1.0); wall("Stair wall", "y", T[1] + .1, P[2], T[3], -4.2, 1.0); wall("Metro shutter", "x", P[2] + .1, T[0], T[1], -4.2, 1.0); box("Metro roof", T[0] - .2, T[1] + .2, P[2], -68.0, -.9, -.6)
    # street
    wall("North houses", "x", 7.6, -14, 60, 0, 14); wall("South houses", "x", -7.6, -14, A[0], 0, 14); wall("South houses", "x", -7.6, 28.3, 60, 0, 14)
    box("Rubble west", -8, -3.0, -7.5, 7.5, 0, 3.2, "Cover"); box("Bus", 32.2, 34.8, -7.4, 4.0, 0, 3.2, "Cover"); box("Rubble east", 33.5, 38.5, 1.0, 7.5, 0, 3.5, "Cover")
    box("Car", 4.9, 8.9, -3.9, -2.1, 0, 1.4, "Cover"); box("Car", 11.2, 15.5, 1.5, 3.3, 0, 1.4, "Cover"); box("Truck", 18.6, 27.8, 4.2, 6.6, 0, 3.3, "Cover"); box("Barrier", 16.4, 18.4, -3.4, -2.9, 0, 1.0, "Cover"); box("Barrier", 22.6, 24.6, -.4, .1, 0, 1.0, "Cover")
    # alley: a side door half way, a gate at the end that opens from the yard
    wall("Alley west", "y", A[0] - .1, Y[3], A[3], 0, 12); box("Dumpster", 10.5, 11.55, -13.4, -11.4, 0, 1.35, "Cover"); box("Crates", 10.4, 13.0, -16.1, -15.4, 0, .95, "Cover"); box("Pallets", 12.0, 13.0, -23.0, -21.9, 0, 1.0, "Cover")
    # the chemist's
    g = lambda k: (OPEN[k][0] if OPEN[k][4] == "x" else OPEN[k][1], OPEN[k][2], OPEN[k][3], FLOOR)
    wall("Shop front", "x", -7.62, 13.0, 28.3, 0, 3.6, [(*g("front")[:3], FLOOR), (15.55, 4.1, 2.3, .65), (25.75, 4.1, 2.3, .65)], .25); box("Window boards", 23.7, 27.8, -7.7, -7.6, .65, 2.95, "Door"); box("House above", 13.0, 28.3, -7.75, -7.5, 3.6, 14)
    wall("Shop west", "y", 13.1, Y[3], -7.5, 0, 3.6, [g("side")]); wall("Shop east", "y", 28.2, Y[3], -7.5, 0, 3.6); wall("Shop back", "x", -16.7, 13.2, 28.1, 0, 3.6, [g("counter")])
    wall("Corridor wall", "x", -19.1, 13.2, 24.5, 0, 3.6, [g("store"), g("staff")]); wall("Store wall", "y", 18.6, -25.1, -19.2, 0, 3.6); wall("Staff wall", "y", 24.6, -25.1, -19.0, 0, 3.6); wall("Back wall", "x", -25.2, 13.2, 28.1, 0, 3.6, [g("back")])
    box("Shop ceiling", 13.0, 28.3, -16.7, -7.5, SHOP_H, 3.6); box("Back ceiling", 13.0, 28.3, Y[3], -16.7, BACK_H + FLOOR, 3.6); box("House above", 13.0, 28.3, Y[3], Y[3] + .2, 3.6, 14)
    for x in (15.6, 18.1, 23.2, 25.7): box("Shelves", x - .45, x + .45, -13.2, -9.6, FLOOR, FLOOR + 1.45, "Cover")
    box("Counter", 14.6, 23.6, -15.0, -14.4, FLOOR, FLOOR + 1.02, "Cover"); box("Drawers", 17.6, 27.9, -16.6, -16.2, FLOOR, FLOOR + 2.2, "Cover"); box("Wall shelf", 13.2, 13.6, -13.6, -8.4, FLOOR, FLOOR + 2.0, "Cover"); box("Wall shelf", 27.7, 28.1, -15.6, -8.4, FLOOR, FLOOR + 2.0, "Cover")
    box("Trolley", 18.4, 19.3, -17.3, -16.85, FLOOR, FLOOR + 1.0, "Cover"); box("Fallen cabinet", 25.4, 26.4, -19.6, -19.1, FLOOR, FLOOR + .95, "Cover") if False else None
    box("Store shelf", 13.2, 13.7, -24.9, -22.9, FLOOR, FLOOR + 2.0, "Cover"); box("Store shelf", 15.6, 18.4, -21.9, -21.4, FLOOR, FLOOR + 2.0, "Cover"); box("Fridge", 17.7, 18.5, -25.1, -24.3, FLOOR, FLOOR + 1.9, "Cover"); box("Table", 20.6, 22.4, -22.9, -22.0, FLOOR, FLOOR + .75, "Cover"); box("Bench", 23.9, 24.4, -23.0, -20.6, FLOOR, FLOOR + .45, "Cover")
    # the yard: pillars and shadow on the left, the lit middle, the dock with its cage on the right
    wall("Yard west", "y", Y[0] - .1, Y[2], Y[3], 0, 14); wall("Yard east", "y", Y[1] + .1, Y[2], Y[3], 0, 14); wall("Yard south", "x", Y[2] - .1, Y[0], Y[1], 0, 14, [(18.5, 2.6, PASSAGE_H, 0)]); wall("Yard north", "x", Y[3] + .1, Y[0] - .2, 10.4, 0, 14); wall("Yard north", "x", Y[3] + .1, 28.3, Y[1], 0, 14); wall("Gate lintel", "x", -25.2, 10.4, 13.0, 2.5, 12)
    box("Gallery roof", Y[0], 12.6, Y[2], -27.0, GALLERY_H, GALLERY_H + .3)
    for y in (-27.4, -31.4, -35.4, -39.4, -43.4): box("Pillar", 12.1, 12.6, y - .25, y + .25, 0, GALLERY_H)
    box("Parapet", 12.2, 12.5, -35.15, -31.65, 0, .95, "Cover"); box("Parapet", 12.2, 12.5, -43.15, -39.65, 0, .95, "Cover"); box("Bins", 9.2, 10.3, -39.0, -37.6, 0, 1.2, "Cover")
    box("Van", 16.2, 20.9, -34.6, -32.4, 0, 2.6, "Cover"); box("Car", 21.2, 23.1, -42.2, -38.0, 0, 1.4, "Cover"); box("Car", 14.0, 18.2, -40.3, -38.5, 0, 1.4, "Cover")
    box("Planter", 14.6, 17.6, -30.0, -28.9, 0, 1.0, "Cover"); box("Planter", 20.6, 23.6, -29.9, -28.8, 0, 1.0, "Cover"); box("Barrier", 21.6, 23.6, -34.2, -33.7, 0, 1.0, "Cover"); box("Barrier", 19.0, 19.5, -38.4, -36.4, 0, 1.0, "Cover"); box("Planter", 20.8, 23.4, -45.2, -44.3, 0, 1.0, "Cover")
    D = DOCK; box("Dock", *D, 0, DOCK_Z, "Floor")
    for i in range(5): box("Dock step", 27.2, 29.6, -31.0 + (4 - i) * .32, -31.0 + (5 - i) * .32, 0, .2 * (i + 1) if i < 5 else 1, "Cover")
    box("Cage", D[0], D[0] + .06, -43, -39, DOCK_Z, DOCK_Z + 2.2, "Door"); box("Cage", D[0], 26.5, -39.03, -38.97, DOCK_Z, DOCK_Z + 2.2, "Door"); box("Cage", 27.7, 29.6, -39.03, -38.97, DOCK_Z, DOCK_Z + 2.2, "Door"); box("Cage", D[0], D[1], -43.03, -42.97, DOCK_Z, DOCK_Z + 2.2, "Door"); box("Dock crates", 26.0, 27.0, -37.4, -36.4, DOCK_Z, DOCK_Z + 1.0, "Cover"); box("Dock roof", D[0] - .6, D[1], D[2], D[3], 4.0, 4.2)
    # the passage and its shutter
    wall("Passage", "y", 17.1, P[3], Y[2], 0, 3.4); wall("Passage", "y", 19.9, P[3], Y[2], 0, 3.4); box("Passage roof", 17.0, 20.0, P[3], Y[2] - .2, PASSAGE_H, 3.4); wall("Shutter wall", "x", -57.5, 17.2, 19.8, 0, PASSAGE_H, [(18.5, 2.4, 2.6, 0)]); box("Bins", 17.2, 18.0, -50.6, -49.4, 0, 1.1, "Cover"); box("Crates", 18.9, 19.8, -54.0, -53.0, 0, 1.0, "Cover")
    # outside again
    wall("Plaza north", "x", -57.6, P[0], 17.0, 0, 14); wall("Plaza north", "x", -57.6, 20.0, P[1], 0, 14); wall("Plaza west", "y", P[0], P[2], P[3], 0, 5); wall("Plaza east", "y", P[1], P[2], P[3], 0, 5); wall("Plaza south", "x", P[2], P[0], P[1], 0, 1.1)
    return GREY
# the doors: opening, seconds to hold
DOORS = dict(side=0, counter=0, store=0, staff=0, back=0, gate=0, shutter=2.5)
