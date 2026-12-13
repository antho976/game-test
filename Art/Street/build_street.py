"""Builds the Street set: Halden three years after. Says in room.json where everything goes.

  blender -b --factory-startup --python-exit-code 1 -P Art/Street/build_street.py -- <output folder> [asset names to rebuild, or "room" for the list alone]

World: x along the street, z = 2.4 the road. The basement (set "Hide") lies at x 0..8, z 0. Art/Street/build.sh runs several of these side by side."""
import bpy, fnmatch, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import street_kit as k, kit
args = sys.argv[sys.argv.index("--") + 1:]; kit.OUT = OUT = os.path.abspath(args[0]); ONLY = args[1:]; os.makedirs(OUT, exist_ok=True); k.LIB = os.path.join(OUT, "../StreetShots/lib"); os.makedirs(k.LIB, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
import ground, importlib
NAMES, TRIS_FILE = [], None
def asset(fn, name):
    NAMES.append(name)
    if ONLY and not any(fnmatch.fnmatch(name, p) or fnmatch.fnmatch(name, "SM_Street" + p) for p in ONLY): return
    kit.rnd.seed(name); t = time.time(); fn(); print(f"    {time.time() - t:.0f} s", flush=True)
mods = [ground] + [importlib.import_module(m) for m in ("houses", "wrecks", "aircraft", "dressing") if os.path.exists(f"{HERE}/{m}.py")]
for m in mods: m.build(asset)
if not ONLY or "room" in ONLY:
    for m in mods: m.place()
    gone = {p["mesh"] for p in kit.PLACED if p["mesh"] and p["mesh"] not in NAMES}; assert not gone, gone
    json.dump(kit.PLACED, open(os.path.join(OUT, "room.json"), "w"), indent=0); print("placed", len(kit.PLACED), "of", len(NAMES), "meshes")
