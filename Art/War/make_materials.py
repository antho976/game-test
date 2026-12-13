"""Writes Art/War/materials.json: what each slot of the War kit looks like. Same numbers as SLOTS in Tools/Editor/import_home.py (linear colour, Tiles = 1 / width of the scan in metres).
usage: python3 Art/War/make_materials.py"""
import json, os
S = lambda t, size=1.0, **k: dict(set=t, params=dict(Tiles=round(1 / size, 4), **k))
F = lambda t, size, **k: dict(set=t, parent="Cloth", params=dict(Tiles=round(1 / size, 4), Wear=0, **k))
G = lambda **k: dict(set=None, parent="Glow", params=k)
REUSE = ("Concrete", "FloorConcrete", "SteelPaint", "BlackSteel", "Steel", "CastIron", "Rubber", "WoodOiled", "Glass", "Plastic", "Conduit", "Fracture", "Dark", "Copper")
M = {
    # Mud and earth. "Wear" is the film of water: vertex colour R says where it lies.
    "WarMud": S("WarMud", 1.7, Tint=(.56, .49, .41), Recolor=.15, Lum=.077, Contrast=1, Vary=.75, Blotch=.45, Dirt=.55, DirtTint=(.45, .42, .40), Dust=0, Wear=.46, WearTint=(.020, .017, .013), WearRough=.12, RMin=.30, RMax=1.15, Smear=.25, BumpAmount=1.05, WearTiles=.37, Specular=.5),
    "WarEarth": S("WarEarth", 2.0, Tint=(.085, .066, .048), Recolor=.80, Lum=.093, Contrast=1, Vary=.65, Blotch=.5, Dirt=.75, DirtTint=(.42, .40, .38), Dust=0, Wear=.36, WearTint=(.030, .024, .018), WearRough=.22, RMin=.1, RMax=.82, Smear=.30, BumpAmount=1.7, WearTiles=.43),
    "WarWater": S("WarMud", 2.6, Tint=(.012, .010, .007), Recolor=1, Lum=.077, Contrast=.3, Vary=0, Blotch=.3, Dirt=0, Dust=0, Wear=0, RMin=.03, RMax=.05, Smear=.03, BumpAmount=.05, WearTiles=.3, Specular=.55),
    # Wood that has stood in the rain for a year.
    "WarPlank": S("WarPlank", 2.0, Tint=(1.05, 1.0, .95), Recolor=.15, Lum=.064, Contrast=1, Vary=.8, Blotch=.45, Dirt=.8, DirtTint=(.36, .32, .27), Dust=0, Wear=.34, WearTint=(.115, .088, .062), WearRough=.80, RMin=.12, RMax=.95, Smear=.4, BumpAmount=1.5, WearTiles=1.3),
    "WarLog": S("WarPlank", 1.2, Tint=(.105, .086, .066), Recolor=.8, Lum=.064, Contrast=.8, Vary=.6, Blotch=.5, Dirt=.8, DirtTint=(.36, .32, .27), Dust=0, Wear=.32, WearTint=(.14, .11, .075), WearRough=.85, RMin=.2, RMax=1.0, Smear=.4, BumpAmount=1.9, WearTiles=1.1),
    "WarBurnt": S("WarPlank", 1.2, Tint=(.013, .012, .012), Recolor=1, Lum=.064, Contrast=1, Vary=.5, Blotch=.6, Dirt=.5, DirtTint=(.5, .5, .5), Dust=.2, Wear=.25, WearTint=(.085, .060, .040), WearRough=.9, RMin=.35, RMax=1.0, Smear=.3, BumpAmount=2.2, WearTiles=.9),
    "WarIron": S("WarRust", 2.2, Tint=(.175, .170, .160), Recolor=.78, Lum=.066, Contrast=.75, Vary=.35, Blotch=.5, Dirt=.9, DirtTint=(.42, .28, .19), Dust=0, Wear=.42, WearTint=(.085, .032, .012), WearRough=.85, WearMetal=.1, Metal=.45, RMin=.16, RMax=.80, Smear=.35, BumpAmount=.9, WearTiles=.8),
    "WarRust": S("WarRust", 1.1, Tint=(.62, .60, .60), Recolor=.15, Lum=.066, Contrast=1, Vary=.5, Blotch=.5, Dirt=.8, DirtTint=(.40, .34, .30), Dust=0, Wear=.28, WearTint=(.20, .18, .16), WearRough=.40, WearMetal=.9, Metal=.2, RMin=.2, RMax=.95, Smear=.3, BumpAmount=1.2, WearTiles=1.4),
    "WarWire": S("WarRust", .5, Tint=(.085, .060, .045), Recolor=.8, Lum=.066, Contrast=.8, Vary=.5, Blotch=.5, Dirt=.5, Dust=0, Wear=.3, WearTint=(.30, .28, .26), WearRough=.35, WearMetal=1, Metal=.6, RMin=.25, RMax=.7, BumpAmount=.5),
    "WarHessian": S("WarHessian", .268, Tint=(.195, .160, .112), Recolor=.80, Lum=.212, Contrast=.9, Vary=.6, Blotch=.75, Dirt=.95, DirtTint=(.30, .25, .20), Dust=0, Wear=.20, WearTint=(.030, .024, .018), WearRough=.30, RMin=.42, RMax=1.0, Smear=.4, BumpAmount=1.6, WearTiles=.75),
    "WarOliveWood": S("WarPlank", 2.0, Tint=(.070, .070, .042), Recolor=.85, Lum=.064, Contrast=.7, Vary=.35, Blotch=.5, Dirt=.9, DirtTint=(.36, .30, .24), Dust=0, Wear=.46, WearTint=(.17, .125, .080), WearRough=.85, RMin=.15, RMax=.95, Smear=.35, Scratch=.35, BumpAmount=1.3, WearTiles=1.5),
    "WarRope": S("WarHessian", .10, Tint=(.20, .155, .100), Recolor=.8, Lum=.212, Contrast=1, Vary=.2, Dirt=.9, DirtTint=(.35, .28, .22), Wear=0, RMin=.5, RMax=1.0, BumpAmount=1.5),
    # Concrete: cast, and broken.
    "WarBunker": S("WarBunker", 2.0, Tint=(.66, .66, .64), Recolor=.2, Lum=.198, Contrast=1.1, Vary=.25, Blotch=.50, Dirt=1.0, DirtTint=(.17, .16, .15), Dust=0, Wear=.07, WearTint=(.085, .082, .075), WearRough=.25, RMin=.0, RMax=.95, Smear=.55, BumpAmount=1.6, WearTiles=.24),
    "WarAggregate": S("WarAggregate", 1.0, Tint=(.46, .43, .39), Recolor=.35, Lum=.286, Contrast=1.3, Vary=.4, Blotch=.4, Dirt=.9, DirtTint=(.35, .32, .28), Dust=0, Wear=0, RMin=.3, RMax=1.2, Smear=.3, BumpAmount=2.2, WearTiles=.6),
    "WarFloor": S("WarBunker", 2.0, Tint=(.40, .39, .37), Recolor=.2, Lum=.198, Contrast=1.1, Vary=.3, Blotch=.8, Dirt=1.0, DirtTint=(.16, .14, .12), Dust=0, Wear=.56, WearTint=(.040, .037, .032), WearRough=.07, RMin=.0, RMax=.85, Smear=.5, BumpAmount=1.2, WearTiles=.30),
    # Paint and steel.
    "WarRustPaint": S("WarRust", 1.3, Tint=(.095, .080, .068), Recolor=.65, Lum=.066, Contrast=1.0, Vary=.2, Blotch=.6, Dirt=.8, DirtTint=(.35, .28, .22), Dust=.1, Wear=.45, WearTint=(.13, .055, .026), WearRough=.8, WearMetal=.15, Metal=.15, RMin=.2, RMax=.85, Smear=.35, BumpAmount=.9, WearTiles=.9),
    "WarGatePaint": S("PaintedMetal", 1.0, Tint=(.060, .066, .058), Recolor=.92, Lum=.06, Contrast=1.0, Vary=.12, Blotch=.6, Dirt=1.0, DirtTint=(.34, .22, .14), Dust=.1, Wear=.60, WearTint=(.15, .085, .050), WearRough=.55, WearMetal=.5, RMin=.18, RMax=.75, Smear=.4, Scratch=.35, BumpAmount=1.0, WearTiles=.55, Grime=.8),
    "WarRedPaint": S("PaintedMetal", .6, Tint=(.23, .022, .012), Recolor=.97, Lum=.06, Contrast=.5, Vary=.1, Blotch=.4, Dirt=1.0, DirtTint=(.30, .22, .18), Dust=.2, Wear=.55, WearTint=(.22, .20, .18), WearRough=.38, WearMetal=.9, RMin=.22, RMax=.7, Smear=.3, Scratch=.35, BumpAmount=.5, WearTiles=2.4),
    "WarOlive": S("PaintedMetal", .8, Tint=(.052, .056, .034), Recolor=.95, Lum=.06, Contrast=.6, Vary=.2, Blotch=.4, Dirt=.9, DirtTint=(.45, .36, .26), Dust=.2, Wear=.55, WearTint=(.21, .19, .165), WearRough=.40, WearMetal=.85, RMin=.28, RMax=.78, Smear=.35, Scratch=.3, BumpAmount=.5, WearTiles=1.7),
    "WarScorched": S("WarRust", 1.8, Tint=(.060, .045, .036), Recolor=.65, Lum=.066, Contrast=1.0, Vary=.3, Blotch=.8, Dirt=.8, DirtTint=(.25, .24, .24), Dust=.1, Wear=.35, WearTint=(.22, .085, .035), WearRough=.85, WearMetal=.1, Metal=.3, RMin=.3, RMax=.95, Smear=.35, BumpAmount=1.2, WearTiles=.5),
    "WarBrick": S("Plaster", .5, Tint=(.09, .075, .06), Recolor=1, Lum=.42),
    # Cloth.
    "WarCanvas": F("Linen", .22, Tint=(.085, .080, .050), Recolor=1, Lum=.38, Blotch=.7, RMin=.6, RMax=1.0, Fuzz=(.008, .008, .005), BumpAmount=1.2, Dirt=.8, DirtTint=(.35, .28, .22), WearTiles=.9),
    "WarWeb": F("Waffle", .10, Tint=(.105, .092, .055), Recolor=1, Lum=.40, Blotch=.5, RMin=.6, RMax=1.0, Fuzz=(.010, .009, .006), BumpAmount=1.0, Dirt=.9),
    "WarBlanket": F("Wool", .27, Tint=(.082, .070, .055), Recolor=.9, Lum=.16, Blotch=.6, RMin=.7, RMax=1.0, Fuzz=(.018, .016, .013), BumpAmount=1.5, Dirt=.7, WearTiles=.7),
    "WarMattress": F("Linen", .27, Tint=(.26, .22, .16), Recolor=1, Lum=.38, Blotch=.8, RMin=.6, RMax=1.0, Fuzz=(.02, .018, .014), BumpAmount=1.3, Dirt=.8, DirtTint=(.40, .32, .24), WearTiles=.6),
    # Small things.
    "WarStock": S("Walnut", .55, Tint=(.135, .075, .040), Recolor=.75, Lum=.40, Vary=.1, Blotch=.4, Dirt=1.0, DirtTint=(.35, .28, .22), Dust=.1, Wear=.42, WearTint=(.33, .22, .13), WearRough=.7, RMin=.15, RMax=.95, Smear=.35, Scratch=.5, BumpAmount=1.0, WearTiles=2.5),
    "WarFace": S("Plaster", .3, Tint=(.50, .46, .35), Recolor=1, Lum=.42, Contrast=.25, RMin=.45, RMax=.7, Wear=0, Dirt=.8, BumpAmount=.1),
    "WarBrass": S("Plaster", .035, Tint=(.46, .29, .105), Recolor=1, Lum=.42, Contrast=.5, Metal=1, Vary=0, Blotch=.55, Dirt=1.4, DirtTint=(.10, .075, .050), Dust=.5, Wear=.50, WearTint=(.74, .53, .24), WearMetal=1, WearRough=.20, RMin=.22, RMax=.62, Smear=.45, Scratch=.50, BumpAmount=.35, WearTiles=26),
    "WarChain": S("Plaster", .02, Tint=(.46, .31, .13), Recolor=1, Lum=.42, Contrast=.3, Metal=1, Vary=.35, Blotch=.4, Dirt=1.3, DirtTint=(.12, .09, .06), Dust=.3, Wear=.5, WearTint=(.72, .53, .27), WearMetal=1, WearRough=.20, RMin=.22, RMax=.5, Smear=.4, BumpAmount=.2, WearTiles=30),
    "LocketPicture": S("Plaster", .3, Tint=(.35, .32, .27), Recolor=1, Lum=.42, Contrast=.1, RMin=.35, RMax=.5, Wear=0, Dirt=.5, Dust=0, BumpAmount=.05),
    # Things that give light.
    "WarFlame": G(Tint=(.5, .3, .1), GlowTint=(1, .42, .10), GlowPower=90, Rough=.5), "WarBulb": G(Tint=(.5, .5, .45), GlowTint=(1, .72, .42), GlowPower=60, Rough=.2), "WarDial": G(Tint=(.3, .25, .15), GlowTint=(1, .55, .18), GlowPower=1.6, Rough=.4),
}
del M["WarBrick"]
out = {k: {"reuse": True} for k in REUSE} | M
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "materials.json"), "w"), indent=1); print(len(out), "slots")
