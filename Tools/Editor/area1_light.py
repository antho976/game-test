# The lamps, the air and the sounds of the first area. Run by build_area1_map.py, which brings point(), spot_(), spawn() and GT().
GREEN = (.10, 1.0, .42)
# The chemist's cross still has power, and shows the door from anywhere in the street.
CROSS = point((18.10, -6.05, 4.23), P("cross", 150), 12, 5600, "Cross", GREEN, source=.3, haze=2.0)
# Shop: the day comes in through the broken front; one ceiling light behind the counter hangs on.
spot_((15.55, -7.95, 2.95), -54, -90, P("window", 420), 11, 8200, 58, "Window west", 2.2, (.50, .68, 1.0)); spot_((20.65, -7.95, 2.6), -50, -90, P("window", 420) * .8, 12, 8200, 40, "Shop door", 2.2, (.50, .68, 1.0))
TUBE = (.80, 1.0, .90)
point((20.6, -15.6, 2.44), P("tube", 160) * .22, 7, 5000, "Counter tube", TUBE, haze=1.2, source=.02, length=1.1, yaw=0)
# Back rooms: a tube that fails over the lockers, the medicine fridge, the sign at the way out.
FAILING = point((22.4, -17.9, 2.29), P("tube", 160) * .7, 7.5, 5200, "Corridor tube", TUBE, haze=1.4, source=.02, length=1.1)
point((17.5, -24.6, 1.3), P("fridge", 40), 4.5, 7200, "Fridge", (.55, .80, 1.0), source=.1, length=.9)
point((26.4, -24.75, 2.55), P("exit", 13), 6, 5600, "Exit sign", (.30, 1.0, .55), source=.12)
# The yard: one warm lamp on its mast, one over the dock.
spot_((20.65, -35.9, 4.86), -90, 0, P("mast", 3600), 17, 2150, 72, "Yard mast", 1.1); point((20.65, -35.9, 4.6), P("mast", 3600) * .12, 13, 2150, "Yard mast glow", haze=.7)
spot_((29.12, -34.4, 3.08), -84, 180, P("dock", 420), 9, 2400, 66, "Dock lamp", 1.8)
spot_((24.95, -25.80, 2.88), -84, -90, P("dock", 420) * .5, 7, 2400, 64, "Back door lamp", 1.4)
point((17.70, -51.6, 2.38), P("passage", 70), 7, 2600, "Passage lamp", haze=1.6)
# What little of the morning gets in where no lamp is: dim, no shadows, so that a man and the cover he needs can still be made out.
for x, y, z, w, r in ((10.8, -31.0, 1.9, 10, 7), (10.8, -38.0, 1.9, 10, 7), (14.6, -17.9, 2.0, 14, 6), (15.8, -22.0, 1.9, 12, 5), (21.6, -22.2, 1.9, 16, 6), (11.6, -11.5, 2.6, 26, 7), (11.6, -19.0, 2.6, 26, 7), (26.4, -18.6, 1.9, 11, 5), (18.5, -55.4, 1.9, 5, 5), (15.2, -11.6, 2.2, 14, 6), (26.0, -11.6, 2.2, 14, 6), (11.4, -24.6, 2.4, 18, 6)):
    point((x, y, z), P("fill", 1.9) * w, r, 5600, "Fill", (.46, .62, .95), shadow=False, haze=0.0, source=.5)
# The metro: the sign over the stairs.
point((18.5, -61.0, 3.4), P("metro", 420), 12, 3000, "Metro sign", (1.0, .42, .10), source=.4, haze=1.6)
point((18.5, -69.6, -1.3), P("metro", 420) * .25, 8, 2700, "Metro below", haze=1.4)
a = spawn(GT("GTDrizzle"), (20, -10, 5), label="Weather", folder="Life"); a.set_editor_properties(dict(rain=P("rain", .5), embers=0, far_shells=0.0))
for x, y, w, h in ((6, 2, 420, 170), (17, -1, 420, 150), (29, 1, 420, 190), (11.7, -18, 130, 150), (13, -31, 300, 150), (24, -41, 340, 150), (19, -60, 360, 160), (18.5, -71, 170, 230)):
    a = spawn(GT("GTSteam"), (x, y, .9), (0, 0, 0), "Mist", "Life"); a.set_editor_properties(dict(puffs=6, mouth=float(w), height=float(h), life=17.0, strength=P("mist", 1.0), look="MI_AfterMist"))
def loop(name, p, volume): a = spawn(GT("GTAmbience"), p, (0, 0, 0), "Sound " + name, "Sound"); a.set_editor_properties(dict(sound=name, volume=volume))
def bed(name, volume): a = spawn(GT("GTAmbience"), (0, 0, 1), (0, 0, 0), "Sound " + name, "Sound"); a.set_editor_properties(dict(sound=name, volume=volume, everywhere=True))
bed("WindCity", .16)
for x, y in ((2, 0), (12, 0), (22, -1), (31, 0)): loop("RainStreet", (x, y, .3), .40)
for x, y in ((14.5, -31), (21, -39), (25, -29), (18.5, -62), (18.5, -70)): loop("RainStreet", (x, y, .3), .34)
for x, y, z in ((10.9, -33, 3.0), (10.9, -41, 3.0), (27.6, -35, 3.8), (27.6, -40, 3.8)): loop("RainTin", (x, y, z), .38)
loop("Gutter", (12.8, -14.7, .3), .45); loop("Gutter", (10.5, -19.4, .3), .40); loop("SignBuzz", (18.1, -6.9, 4.2), .40); loop("DripRoom", (16.9, -9.4, .3), .45); loop("DripRoom", (27.0, -20.6, .3), .45)
loop("HouseCreak", (21, -18, 2.4), .35); loop("TubeHum", (20.6, -15.6, 2.4), .30); loop("TubeHum", (22.4, -17.9, 2.3), .38); loop("Fridge", (18.0, -24.6, 1.0), .40); loop("BulbHum", (20.65, -35.9, 4.8), .5); loop("MetroAir", (18.5, -69.5, -2.5), .7)
def failing(light, mesh_name, p, **k):
    """The light and the model of its lamp fail together."""
    q = V(p[0] * 100, -p[1] * 100, p[2] * 100); body = min((a for a in actors.get_all_level_actors() if a.get_actor_label().startswith(mesh_name)), key=lambda a: (a.get_actor_location() - q).length())
    a = spawn(GT("GTFlicker"), p, (0, 0, 0), "Failing " + mesh_name, "Light"); a.set_editor_properties(dict(lamps=[light, body], **k))
if GT("GTFlicker"):
    failing(FAILING, "Area1TubeLamp", (22.4, -17.9, 2.35), every=5.0, low=.04, dark=.35)
    failing(CROSS, "Area1CrossSign", (18.1, -7.3, 3.8), every=9.0, low=.45, dark=.10)
