"""Writes materials.json: what every slot of the Street set looks like. Numbers are linear colour, the parameters are those of M_Home (Tools/Editor/import_home.py).
Nothing here uses Grime: in M_Home it looks at the height above the floor of the flat."""
import json, os
D = {}
def S(slot, tex, size, **k): D[slot] = {"set": tex, "params": {"Tiles": round(1 / size, 4), **k}}
rust, dust, soot, moss = (.092, .040, .020), (2.6, 2.45, 2.15), (.10, .095, .09), (.40, .46, .22)

# ---- ground. Wet: the low end of the shine is very low, and Smear lets the wear map decide where the water stands.
S("StreetAsphalt", "StreetAsphalt", 4.04, Tint=(.43, .435, .45), Vary=.10, Blotch=.42, Dirt=.85, DirtTint=(.42, .40, .34), Dust=.25, Wear=.18, WearTint=(.115, .112, .105), WearRough=.80, RMin=.08, RMax=.66, Smear=.62, BumpAmount=1.5, WearTiles=.13)
S("StreetMark", "StreetAsphalt", 4.04, Tint=(.44, .43, .39), Recolor=.8, Lum=.226, Contrast=1.6, Vary=.2, Blotch=.4, Dirt=.8, DirtTint=(.35, .33, .29), Wear=.62, WearTint=(.072, .073, .076), WearRough=.55, RMin=.10, RMax=.6, Smear=.5, BumpAmount=1.4, WearTiles=.55)
S("StreetPaving", "Concrete", 2.16, Tint=(.50, .51, .50), Vary=.42, Blotch=.55, Dirt=1, DirtTint=(.28, .29, .20), Wear=.30, WearTint=(.21, .205, .19), WearRough=.9, RMin=.12, RMax=.80, Smear=.5, BumpAmount=1.6, WearTiles=.21)
S("StreetKerb", "StreetBreak", 2.0, Tint=(.62, .64, .65), Vary=.25, Blotch=.5, Dirt=1, DirtTint=(.30, .31, .22), Wear=.35, WearTint=(.28, .27, .25), WearRough=.9, RMin=.14, RMax=.85, Smear=.4, BumpAmount=1.0, WearTiles=.3)
S("StreetMud", "StreetMud", 1.3, Tint=(.62, .62, .62), Vary=0, Blotch=.5, Dirt=.6, Wear=0, RMin=.05, RMax=.80, Smear=.45, BumpAmount=1.5, WearTiles=.3)
S("StreetPuddle", None, 1.0, Tint=(.052, .048, .038), Vary=0, Blotch=.8, Dirt=0, Dust=0, Wear=0, RMin=.035, RMax=.045, Smear=.03, BumpAmount=0, Specular=.5, WearTiles=.2)
S("StreetDebris", "StreetDebris", 2.0, Tint=(.66, .69, .72), Vary=0, Blotch=.45, Dirt=.8, DirtTint=(.45, .42, .36), Wear=0, RMin=.15, RMax=.95, Smear=.3, BumpAmount=1.7, WearTiles=.25)
# ---- concrete
S("StreetWall", "StreetWall", 3.0, Tint=(1.06, 1.09, 1.10), Recolor=.1, Lum=.233, Vary=.14, Blotch=.40, Dirt=1.0, DirtTint=(.27, .26, .235), Dust=.1, Wear=.30, WearTint=(.30, .28, .25), WearRough=.92, RMin=.22, RMax=.98, Smear=.28, BumpAmount=.9, WearTiles=.17)
S("StreetWallB", "StreetWall", 3.0, Tint=(.31, .215, .130), Recolor=.85, Lum=.233, Contrast=1.1, Vary=.10, Blotch=.40, Dirt=1.0, DirtTint=(.30, .29, .26), Dust=.1, Wear=.55, WearTint=(.21, .20, .18), WearRough=.92, RMin=.22, RMax=.98, Smear=.28, BumpAmount=1.5, WearTiles=.15)
S("StreetWallC", "StreetWall", 3.0, Tint=(.135, .205, .190), Recolor=.85, Lum=.233, Contrast=1.1, Vary=.10, Blotch=.40, Dirt=1.0, DirtTint=(.30, .29, .26), Dust=.1, Wear=.55, WearTint=(.21, .20, .18), WearRough=.92, RMin=.22, RMax=.98, Smear=.28, BumpAmount=1.5, WearTiles=.15)
S("StreetBurnt", "StreetWall", 3.0, Tint=(.98, 1.0, 1.0), Recolor=.1, Lum=.233, Vary=.08, Blotch=.40, Dirt=1.15, DirtTint=(.055, .052, .050), Wear=.40, WearTint=(.27, .22, .19), WearRough=.95, RMin=.35, RMax=1.0, Smear=.2, BumpAmount=1.6, WearTiles=.2)
S("StreetBreak", "StreetBreak", 2.2, Tint=(.86, .88, .88), Vary=.12, Blotch=.45, Dirt=1.0, DirtTint=(.30, .28, .24), Wear=.2, WearTint=(.36, .34, .31), WearRough=.95, RMin=.25, RMax=1.05, Smear=.2, BumpAmount=2.2, WearTiles=.35)
S("StreetRoom", "Plaster", 2.0, Tint=(.29, .27, .23), Recolor=.8, Lum=.42, Vary=.35, Blotch=.7, Dirt=1.1, DirtTint=(.16, .14, .11), Wear=.55, WearTint=(.20, .19, .17), WearRough=.95, RMin=.4, RMax=1.0, BumpAmount=1.6, WearTiles=.28)
S("StreetPaperGreen", "Plaster", 2.0, Tint=(.105, .155, .125), Recolor=1, Lum=.42, Contrast=1.2, Vary=.2, Blotch=.7, Dirt=1.1, DirtTint=(.2, .17, .12), Wear=.72, WearTint=(.25, .235, .20), WearRough=.95, RMin=.5, RMax=1.0, BumpAmount=1.4, WearTiles=.24)
S("StreetPaperOchre", "Plaster", 2.0, Tint=(.27, .165, .060), Recolor=1, Lum=.42, Contrast=1.2, Vary=.2, Blotch=.7, Dirt=1.1, DirtTint=(.2, .17, .12), Wear=.72, WearTint=(.25, .235, .20), WearRough=.95, RMin=.5, RMax=1.0, BumpAmount=1.4, WearTiles=.24)
S("StreetTiles", "Plaster", 1.0, Tint=(.33, .37, .36), Recolor=1, Lum=.42, Contrast=.3, Vary=.5, Blotch=.3, Dirt=1.1, DirtTint=(.2, .17, .12), Wear=.35, WearTint=(.2, .19, .17), WearRough=.95, RMin=.12, RMax=.4, BumpAmount=.3)
# ---- metal
S("StreetRust", "StreetRust", 2.2, Tint=(1.0, .98, .95), Vary=.30, Blotch=.55, Dirt=.8, DirtTint=(.30, .27, .25), Dust=.2, Wear=.2, WearTint=(.20, .115, .075), WearRough=.7, RMin=.30, RMax=1.0, Smear=.2, BumpAmount=1.6, WearTiles=.4)
S("StreetBurntSteel", "StreetRust", 1.1, Tint=(.150, .098, .075), Recolor=.72, Lum=.065, Contrast=1.5, Vary=.35, Blotch=1.1, Dirt=1.0, DirtTint=(.14, .13, .13), Dust=.3, Wear=.45, WearTint=(.225, .205, .185), WearRough=.85, RMin=.35, RMax=.95, Smear=.25, BumpAmount=1.3, WearTiles=.55)
S("StreetFrame", "Plaster", .6, Tint=(.052, .056, .056), Recolor=1, Lum=.42, Contrast=.7, Metal=.2, Vary=.3, Dirt=.9, DirtTint=(.5, .42, .33), Wear=.6, WearTint=rust, WearRough=.8, RMin=.3, RMax=.75, BumpAmount=.6, Smear=.3, WearTiles=.9)
S("StreetRail", "StreetPeel", 2.0, Tint=(.060, .078, .072), Recolor=.8, Lum=.08, Contrast=.7, Metal=.2, Dirt=.8, Wear=.75, WearTint=rust, WearRough=.85, RMin=.2, RMax=.9, BumpAmount=.8, Smear=.3, WearTiles=.9)
S("StreetShutter", "StreetPeel", 2.0, Tint=(1.5, 1.55, 1.55), Recolor=.25, Lum=.08, Contrast=.9, Metal=.15, Vary=.12, Blotch=.4, Dirt=1.0, DirtTint=(.32, .26, .2), Wear=.60, WearTint=rust, WearRough=.85, RMin=.2, RMax=1.0, BumpAmount=1.0, Smear=.3, WearTiles=.5)
S("StreetSignRed", "Plaster", 1.0, Tint=(.24, .045, .028), Recolor=1, Lum=.42, Contrast=.8, Vary=.1, Blotch=.45, Dirt=1.0, DirtTint=(.4, .36, .3), Dust=.4, Wear=.55, WearTint=(.20, .13, .09), WearRough=.85, RMin=.25, RMax=.65, BumpAmount=.6, Smear=.35, WearTiles=.5)
S("StreetSignGreen", "Plaster", 1.0, Tint=(.030, .125, .105), Recolor=1, Lum=.42, Contrast=.8, Vary=.1, Blotch=.45, Dirt=1.0, DirtTint=(.4, .36, .3), Dust=.4, Wear=.55, WearTint=(.17, .12, .09), WearRough=.85, RMin=.25, RMax=.65, BumpAmount=.6, Smear=.35, WearTiles=.5)
S("StreetSignBone", "Plaster", 1.0, Tint=(.36, .34, .285), Recolor=1, Lum=.42, Contrast=.6, Vary=.1, Blotch=.45, Dirt=1.0, DirtTint=(.35, .30, .24), Dust=.4, Wear=.5, WearTint=(.16, .10, .07), WearRough=.85, RMin=.25, RMax=.65, BumpAmount=.6, Smear=.35, WearTiles=.5)
S("StreetGlass", None, 1.0, Tint=(.020, .024, .025), Vary=.3, Blotch=.5, Dirt=.9, DirtTint=(4.5, 4.2, 3.6), Dust=.9, Wear=.5, WearTint=(.10, .098, .09), WearRough=.5, Scratch=.2, RMin=.05, RMax=.10, Smear=.42, BumpAmount=0, WearTiles=.45)
# ---- cars. Dust lies on them: Dirt brightens here.
def paint(slot, tint, **k): k.setdefault("DirtTint", tuple(round(d / t, 2) for d, t in zip((.145, .130, .108), tint))); S(slot, "Plaster", 1.4, **{**dict(Tint=tint, Recolor=1, Lum=.42, Contrast=.35, Metal=.1, Vary=.05, Blotch=.30, Dirt=1.0, DirtTint=dust, Dust=.5, Wear=.62, WearTint=rust, WearRough=.88, RMin=.16, RMax=.42, Smear=.36, Scratch=.25, BumpAmount=.22, WearTiles=.8), **k})
paint("StreetCarTeal", (.034, .068, .068)); paint("StreetCarRed", (.098, .022, .017)); paint("StreetCarSand", (.175, .155, .120), DirtTint=(.62, .60, .56)); paint("StreetCarNight", (.018, .021, .028))
paint("StreetBusPaint", (.215, .150, .045), DirtTint=(.75, .70, .62), Wear=.66); paint("StreetTruckPaint", (.185, .195, .190), DirtTint=(.62, .55, .46), Wear=.66)
paint("StreetCarScorched", (.030, .038, .050), Wear=.72, WearTint=(.088, .062, .050), WearRough=.92)
S("StreetTrim", "Plaster", .25, Tint=(.020, .020, .021), Recolor=1, Lum=.42, Contrast=.4, Vary=.4, Blotch=.4, Dirt=1.0, DirtTint=(5, 4.6, 4), Dust=.6, Wear=.3, WearTint=(.075, .073, .07), WearRough=.8, RMin=.4, RMax=.75, Smear=.3, BumpAmount=.6)
S("StreetSeat", "Linen", .5, Tint=(.035, .034, .033), Recolor=1, Lum=.38, Contrast=.9, Vary=.3, Blotch=.6, Dirt=1.0, DirtTint=(3.4, 3.1, 2.6), Wear=.5, WearTint=(.14, .12, .08), WearRough=1, RMin=.7, RMax=1.0, BumpAmount=1.3)
S("StreetRedLens", None, 1.0, Tint=(.085, .008, .006), Vary=.2, Dirt=1.0, DirtTint=(1.6, 2.4, 2.2), Dust=.6, Wear=0, RMin=.10, RMax=.20, Smear=.3, BumpAmount=0)
S("StreetLens", None, 1.0, Tint=(.16, .165, .16), Vary=.2, Dirt=1.0, DirtTint=(.5, .46, .38), Dust=.6, Wear=.3, WearTint=(.25, .23, .18), WearRough=.6, RMin=.08, RMax=.18, Smear=.3, BumpAmount=0)
# ---- aircraft
S("StreetPlane", "Plaster", 4.0, Tint=(.34, .355, .36), Recolor=1, Lum=.42, Contrast=.7, Vary=.06, Blotch=.35, Dirt=1.0, DirtTint=(.12, .11, .105), Dust=.3, Wear=.5, WearTint=(.16, .14, .12), WearRough=.7, RMin=.22, RMax=.55, Smear=.3, BumpAmount=.3, WearTiles=.10)
S("StreetPlaneBlue", "Plaster", 4.0, Tint=(.070, .115, .140), Recolor=1, Lum=.42, Contrast=.7, Vary=.06, Blotch=.40, Dirt=1.0, DirtTint=(.14, .13, .125), Dust=.3, Wear=.6, WearTint=(.24, .24, .23), WearRough=.7, RMin=.22, RMax=.55, Smear=.3, BumpAmount=.3, WearTiles=.12)
S("StreetAlu", "Plaster", .8, Tint=(.30, .30, .295), Recolor=1, Lum=.42, Contrast=.5, Metal=.85, Vary=.25, Blotch=.4, Dirt=1.0, DirtTint=(.22, .20, .18), Dust=.5, Wear=.5, WearTint=(.10, .075, .055), WearRough=.75, RMin=.28, RMax=.6, Smear=.35, Scratch=.4, BumpAmount=.4, WearTiles=.6)
# ---- what grows and what was left
S("StreetWeed", "Linen", .15, Tint=(.052, .078, .022), Recolor=1, Lum=.38, Contrast=.5, Vary=.9, Blotch=.4, Dirt=.5, DirtTint=(.6, .5, .4), Wear=.35, WearTint=(.17, .14, .055), WearRough=.8, RMin=.35, RMax=.65, BumpAmount=.5, WearTiles=3)
S("StreetStraw", "Linen", .15, Tint=(.23, .175, .085), Recolor=1, Lum=.38, Contrast=.5, Vary=.7, Blotch=.4, Dirt=.5, DirtTint=(.5, .42, .34), Wear=.3, WearTint=(.10, .07, .035), WearRough=.9, RMin=.5, RMax=.85, BumpAmount=.5, WearTiles=3)
S("StreetLeaf", "Linen", .12, Tint=(.135, .062, .022), Recolor=1, Lum=.38, Contrast=.6, Vary=1.1, Blotch=.5, Dirt=.6, DirtTint=(.4, .35, .3), Wear=.4, WearTint=(.20, .14, .05), WearRough=.8, RMin=.25, RMax=.65, BumpAmount=.6, WearTiles=3)
S("StreetPaper", "Plaster", .3, Tint=(.48, .46, .40), Recolor=1, Lum=.42, Contrast=.4, Vary=.35, Blotch=.4, Dirt=1.0, DirtTint=(.4, .34, .25), Wear=.35, WearTint=(.22, .18, .12), WearRough=.9, RMin=.4, RMax=.85, Smear=.3, BumpAmount=.3, WearTiles=2)
S("StreetCurtain", "Linen", .27, Tint=(.30, .275, .225), Recolor=1, Lum=.38, Contrast=1.0, Vary=.1, Blotch=.5, Dirt=.9, DirtTint=(.35, .29, .2), Wear=.4, WearTint=(.15, .12, .085), WearRough=1, RMin=.75, RMax=1.0, BumpAmount=1.4, WearTiles=.6)
S("StreetWood", "Walnut", 1.0, Tint=(.145, .130, .112), Recolor=.85, Lum=.12, Contrast=1.0, Vary=.5, Blotch=.4, Dirt=1.0, DirtTint=(.3, .27, .22), Wear=.4, WearTint=(.30, .27, .22), WearRough=.95, RMin=.35, RMax=1.0, Smear=.3, BumpAmount=1.8, WearTiles=.8)
S("StreetCase", "Plaster", .25, Tint=(.120, .058, .030), Recolor=1, Lum=.42, Contrast=.7, Vary=.4, Blotch=.5, Dirt=1.0, DirtTint=(.35, .3, .25), Wear=.6, WearTint=(.22, .15, .09), WearRough=.9, RMin=.3, RMax=.7, Smear=.3, BumpAmount=.9, WearTiles=2)
# ---- far away
S("StreetFar", "StreetWall", 6.0, Tint=(.66, .70, .72), Recolor=.3, Lum=.233, Vary=.14, Blotch=.45, Dirt=1.0, DirtTint=(.20, .19, .18), Wear=0, RMin=.5, RMax=1.0, BumpAmount=1.0, WearTiles=.04)
S("StreetFarDark", "StreetWall", 6.0, Tint=(.085, .085, .085), Recolor=.8, Lum=.233, Vary=.5, Blotch=.5, Dirt=1.0, DirtTint=(.25, .24, .23), Wear=0, RMin=.5, RMax=1.0, BumpAmount=1.0, WearTiles=.06)
for n in ("Strip", "Dark", "Rubber", "Steel", "BlackSteel", "BlackGlass", "Conduit", "CastIron"): D[n] = {"reuse": True}
json.dump(D, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "materials.json"), "w"), indent=1); print(len(D), "slots")
