"""Draws models of the first area without the engine, with the sums of the game's own material: Art/Street/look.py pointed at this set.
  Art/Area1/look.sh SM_Area1Shelf:-35:18:1 [w=960] [h=540] [samples=32] [floor=1]     one piece: yaw, pitch, zoom     -> Saved/Area1Shots/
  Art/Area1/look.sh cam=x,y,z,tx,ty,tz,lens name=yard [only=x0,x1,y0,y1]              the place, from room.json. Daylight, to judge shapes and surfaces: the real light is the engine's"""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + "/../..")
src = open(ROOT + "/Art/Street/look.py").read()
def swap(a, b, n=1):
    global src
    assert a in src, a; src = src.replace(a, b)
swap('HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + "/../.."); LIB = ROOT + "/Saved/StreetShots/lib/"; OUT = ROOT + "/Saved/StreetShots/"',
     f'HERE = {HERE!r}; ROOT = {ROOT!r}; LIB = ROOT + "/Saved/Area1Shots/lib/"; OUT = ROOT + "/Saved/Area1Shots/"')
swap('MINE = json.load(open(HERE + "/materials.json"))', 'MINE = {k: v for s in ("Hide", "Street", "Area1") for k, v in json.load(open(f"{ROOT}/Art/{s}/materials.json")).items()}')
swap('(HERE + "/Textures/", ROOT + "/Art/Home/Textures/")', '(HERE + "/Textures/", ROOT + "/Art/Street/Textures/", ROOT + "/Art/Hide/Textures/", ROOT + "/Art/Home/Textures/")')
swap('ROOT + "/Saved/StreetFbx/room.json"', 'HERE + "/room.json"')
swap('f = LIB + n + ".blend"', 'f = next((d + n + ".blend" for d in (LIB, ROOT + "/../tidy-llama/Saved/StreetShots/lib/", ROOT + "/../tidy-llama/Saved/HideShots/lib/") if os.path.exists(d + n + ".blend")), LIB + n + ".blend")')
swap('if p.get("mesh"):', 'if p.get("mesh") and inside(p):')
swap('rooms = [s for s in shots if s in CAMS]', 'ONLY = [float(v) for v in opt["only"].split(",")] if opt.get("only") else None\nHIDE = opt["hide"].split(",") if opt.get("hide") else []\ndef inside(p): return not any(h in p["mesh"] for h in HIDE) and (not ONLY or ONLY[0] <= p["at"][0] <= ONLY[1] and ONLY[2] <= p["at"][1] <= ONLY[3] or p["at"][:2] == [0, 0])\nrooms = [s for s in shots if s in CAMS]')
swap('if p.get("mesh") and inside(p):\n            r = p["rot"]; s = p.get("scale", 1);', 'if p.get("mesh") and inside(p):\n            r = p["rot"]; s = p.get("scale", 1); s = s if not isinstance(s, list) else s[0];')
exec(compile(src, "look", "exec"))
