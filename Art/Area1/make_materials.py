"""Writes materials.json: what every slot of the first area looks like. Parameters as in Art/Street/make_materials.py, for M_Area1 (Tools/Editor/import_area1.py).
Own slots carry the word that footsteps and bullets listen to: Concrete, Metal, Wood, Glass, Earth, Water, Cloth. Slots from the Street, Hide and Home sets can be used as they are.
mats_<module>.py beside this file may add more, in the same words: S("Area1MetalShelf", "Plaster", 1.0, Tint=(...), ...)."""
import glob, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); D = {}
def S(slot, tex, size, parent=None, **k): D[slot] = {"set": tex, **({"parent": parent} if parent else {}), "params": {"Tiles": round(1 / size, 4), **k}}
rust, damp, moss = (.092, .040, .020), (.30, .29, .25), (.30, .33, .20)
C = dict(Vary=.12, Blotch=.45, Dirt=1.0, DirtTint=damp, Dust=.15, Smear=.3)
# ---- floors and ground
S("Area1ConcreteCobble", "Area1Cobble", 2.0, Tint=(.46, .47, .48), **{**C, "Vary": 0, "Smear": .4}, Wear=.15, WearTint=(.20, .195, .18), WearRough=.7, RMin=.12, RMax=.8, BumpAmount=1.3, WearTiles=.2)
S("Area1ConcreteTile", "Area1FloorTile", 2.0, Tint=(.50, .52, .47), Recolor=.55, Lum=.16, Contrast=.9, **C, Wear=.35, WearTint=(.22, .21, .19), WearRough=.9, RMin=.12, RMax=.75, BumpAmount=1.1, WearTiles=.25)
S("Area1ConcreteFloor", "Concrete", 2.2, Tint=(.30, .30, .285), Recolor=.6, Lum=.3, **C, Wear=.3, WearTint=(.22, .21, .19), WearRough=.9, RMin=.18, RMax=.85, BumpAmount=1.1, WearTiles=.22)
# ---- walls
S("Area1ConcreteWallTile", "Area1WallTile", 1.27, Tint=(.80, .83, .78), **{**C, "Vary": .04}, Wear=.25, WearTint=(.26, .25, .22), WearRough=.95, RMin=.08, RMax=.6, BumpAmount=1.2, WearTiles=.3)
S("Area1ConcretePeelGreen", "Area1Peel", 1.8, Tint=(.205, .275, .215), Recolor=.78, Lum=.17, Contrast=1.0, **C, Wear=.45, WearTint=(.31, .30, .265), WearRough=.95, RMin=.28, RMax=.85, BumpAmount=1.6, WearTiles=.3)
S("Area1ConcretePeelBone", "Area1Peel", 1.8, Tint=(.44, .425, .36), Recolor=.85, Lum=.17, Contrast=.9, **C, Wear=.45, WearTint=(.27, .26, .23), WearRough=.95, RMin=.35, RMax=.9, BumpAmount=1.6, WearTiles=.3)
S("Area1ConcreteBrick", "Area1BrickWorn", 2.0, Tint=(.62, .60, .60), **{**C, "Vary": 0}, Wear=.2, WearTint=(.30, .28, .25), WearRough=.95, RMin=.3, RMax=1.0, BumpAmount=1.5, WearTiles=.2)
S("Area1ConcreteBrickPaint", "Area1BrickPaint", 1.8, Tint=(.30, .33, .31), Recolor=.8, Lum=.33, Contrast=1.2, **{**C, "Vary": 0}, Wear=.5, WearTint=(.25, .16, .11), WearRough=.95, RMin=.3, RMax=.95, BumpAmount=1.5, WearTiles=.25)
S("Area1ConcreteMossy", "Area1Mossy", 1.8, Tint=(.78, .80, .78), **{**C, "Vary": .05}, Wear=.3, WearTint=(.31, .30, .27), WearRough=.95, RMin=.3, RMax=1.0, BumpAmount=1.3, WearTiles=.2)
# ---- metal, plastic, the rest
S("Area1MetalCorrugated", "Area1Corrugated", 2.2, Tint=(.11, .15, .15), Recolor=.8, Lum=.12, Contrast=1.0, Metal=.15, **C, Wear=.6, WearTint=rust, WearRough=.85, RMin=.3, RMax=.9, BumpAmount=1.4, WearTiles=.5)
S("Area1MetalWhite", "Plaster", 1.0, Tint=(.46, .47, .44), Recolor=1, Lum=.42, Contrast=.5, Metal=.05, Vary=.10, Blotch=.35, Dirt=1.0, DirtTint=(.38, .33, .26), Dust=.4, Wear=.5, WearTint=rust, WearRough=.85, RMin=.22, RMax=.55, BumpAmount=.4, Smear=.35, WearTiles=.7)
S("Area1MetalGreen", "Plaster", 1.0, Tint=(.10, .18, .15), Recolor=1, Lum=.42, Contrast=.6, Metal=.08, Vary=.12, Blotch=.45, Dirt=1.0, DirtTint=(.38, .33, .26), Dust=.4, Wear=.6, WearTint=rust, WearRough=.85, RMin=.25, RMax=.6, BumpAmount=.6, Smear=.35, WearTiles=.6)
S("Area1MetalGalvanised", "Concrete", 1.2, Tint=(.33, .34, .34), Recolor=1, Lum=.3, Contrast=.5, Metal=.85, Vary=.15, Blotch=.4, Dirt=1.0, DirtTint=(.3, .26, .2), Dust=.3, Wear=.5, WearTint=rust, WearRough=.85, RMin=.35, RMax=.75, BumpAmount=.4, Smear=.3, WearTiles=.6)
S("Area1LabelPaper", "Area1Label", 1.0, Tint=(.72, .72, .70), Vary=.12, Blotch=.3, Dirt=.9, DirtTint=(.42, .36, .27), Wear=.2, WearTint=(.42, .38, .30), WearRough=.9, RMin=.35, RMax=.8, Smear=.25, BumpAmount=0)
D["Area1LabelPaper"]["params"]["Tiles"] = 1.0
for f in sorted(glob.glob(HERE + "/mats_*.py")): exec(open(f).read())
if __name__ == "__main__": json.dump(D, open(HERE + "/materials.json", "w"), indent=1); print(len(D), "slots")
