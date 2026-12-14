"""Builds the models of the first playable area into Saved/Area1Fbx, and says in Art/Area1/room.json where everything goes.

  blender -b --factory-startup --python-exit-code 1 -P Art/Area1/build_area1.py -- Saved/Area1Fbx [asset names or patterns, without SM_Area1; or "room" for the list alone]

Art/Area1/build.sh runs several side by side. Modules: ground, shell, yard, props (models) and dress (where the loose things stand)."""
import bpy, fnmatch, importlib, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import area1_kit as k1, kit, street_kit as k
args = sys.argv[sys.argv.index("--") + 1:]; kit.OUT = OUT = os.path.abspath(args[0]); ONLY = args[1:]; os.makedirs(OUT, exist_ok=True); k.LIB = os.path.join(OUT, "../Area1Shots/lib"); os.makedirs(k.LIB, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
NAMES = []
def asset(fn, name):
    """fn builds one asset and ends with Set.finish(). name: without SM_Area1."""
    NAMES.append("SM_Area1" + name)
    if ONLY and not any(fnmatch.fnmatch(name, p) for p in ONLY): return
    kit.rnd.seed(name); t = time.time(); fn(); print(f"    {time.time() - t:.0f} s", flush=True)
mods = [importlib.import_module("area1_" + m) for m in ("ground", "shell", "yard", "props", "dress") if os.path.exists(f"{HERE}/area1_{m}.py")]
for m in mods: hasattr(m, "build") and m.build(asset)
if "room" in ONLY:
    for m in mods: hasattr(m, "place") and m.place()
    gone = {p["mesh"] for p in kit.PLACED if p["mesh"] and p["mesh"].startswith("SM_Area1") and p["mesh"] not in NAMES}; gone and print("placed, not made yet:", sorted(gone))
    json.dump(kit.PLACED, open(os.path.join(HERE, "room.json"), "w"), indent=0); print("placed", len(kit.PLACED), "of", len(NAMES), "own meshes")
