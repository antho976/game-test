"""Builds the War kit: a trench, a gate, a dugout and the land around them. Says where everything goes.

  blender -b --factory-startup --python-exit-code 1 -P Art/War/build_war.py -- <output folder> [mesh names to rebuild, * allowed; "room" for only the placing]

World: x runs along the trench (0..34) to the gate (40), y is across, z up. Metres. The parts are in war_ground.py, war_trench.py, war_gate.py, war_props.py and
war_locket.py; war_room.py places them.
"""
import bpy, fnmatch, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import war_lib as W, kit
args = sys.argv[sys.argv.index("--") + 1:]
kit.OUT = args[0]; ONLY = args[1:]; os.makedirs(kit.OUT, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)


def want(name):
    """Whether to build it now. Every mesh starts from its own seed, so that rebuilding one changes no other."""
    if ONLY and not any(fnmatch.fnmatch(name, p) for p in ONLY): return False
    for o in [o for o in bpy.data.objects if o.collision]: bpy.data.objects.remove(o)          # what one cloth fell on must not push the next
    kit.rnd.seed(name); W.rnd.seed(name); print(name, flush=True); return True


for part in ("ground", "trench", "gate", "props", "locket"):
    if os.path.exists(os.path.join(HERE, f"war_{part}.py")): __import__(f"war_{part}").build(want)
if os.path.exists(os.path.join(HERE, "war_room.py")) and (not ONLY or "room" in ONLY):
    import war_room; war_room.place(); json.dump(kit.PLACED, open(os.path.join(kit.OUT, "room.json"), "w"), indent=0); print("placed", len(kit.PLACED))
