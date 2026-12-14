S("Area1PanelCeiling", "Plaster", .6, Tint=(.43, .42, .38), Recolor=1, Lum=.42, Contrast=.5, Vary=.16, Blotch=.35, Dirt=1.15, DirtTint=(.36, .27, .17), Wear=.2, WearTint=(.30, .27, .22), WearRough=.95, RMin=.7, RMax=1.0, BumpAmount=.9, WearTiles=.5)
import json as _j, os as _o
_w = _j.load(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "../Street/materials.json")))["StreetCarSand"]
S("Area1CarWhite", _w["set"], _w["params"].get("Tiles", 1), **{**{k_: v for k_, v in _w["params"].items() if k_ != "Tiles"}, "Tint": (.46, .47, .45)})
