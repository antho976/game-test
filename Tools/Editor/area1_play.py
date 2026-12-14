# What there is to do in /Game/Maps/Lvl_Area1: the possessed, the loot, checkpoints and the way out. Places come from Art/Area1/layout.py.
# Run with Tools/build-map.sh area1-play, after area1: that also makes the walkable ground anew. Everything made here carries the tag "Play", so the map script leaves it alone, and this makes it anew.
import unreal, runpy
MAP = "/Game/Maps/Lvl_Area1"
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
L = runpy.run_path(ROOT + "Art/Area1/layout.py"); PT = L["POINTS"]
levels, actors, lib = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
GT, V = lambda n: unreal.load_class(None, "/Script/GameTest." + n), unreal.Vector
world = lambda x, y, z=0: V(x * 100, -y * 100, z * 100)
levels.load_level(MAP)
for a in actors.get_all_level_actors():
    if "Play" in [str(t) for t in a.tags]: actors.destroy_actor(a)


def make(cls, at, yaw=0, label="", folder="Play", roll=0, pitch=0, **props):
    a = actors.spawn_actor_from_class(GT(cls), at, unreal.Rotator(roll=roll, pitch=pitch, yaw=-yaw)); a.set_actor_label(label); a.set_folder_path(folder)
    a.set_editor_properties(dict(tags=["Play"], **props)); return a


def point(name, up=0, dx=0, dy=0): x, y, z, yaw = PT[name]; return world(x + dx, y + dy, z) + V(0, 0, up), yaw
KIND, TYPE = unreal.GTPickupKind, unreal.GTEnemyType


def enemy(name, kind, look, rounds=(), **props):
    at, yaw = point(name, 94); make("GTEnemy", at, yaw, name[2:], "Play/Possessed", type=getattr(TYPE, kind), look=look, round=[world(*p) for p in rounds], **props)


def loot(name, kind, amount, label, up=0, dx=0, dy=0, yaw=None, roll=0, pitch=0):
    at, turn = point(name, up, dx, dy); a = make("GTPickup", at, turn if yaw is None else yaw, label, "Play/Loot", roll=roll, pitch=pitch, kind=getattr(KIND, kind), amount=amount)


def trigger(at, half, label, **props):
    a = make("GTTrigger", at, 0, label, "Play/Triggers", **props); a.get_component_by_class(unreal.BoxComponent).set_box_extent(V(*half))


# ---- the possessed. Those that only listen stand where it is dark and narrow; those in the open see.
enemy("P_Lone", "CROWD", 0)
enemy("P_Shop", "LISTENER", 1)
enemy("P_Corridor", "CROWD", 2, rounds=((14.6, -17.9, .15), (26.6, -17.9, .15)))
enemy("P_Store", "LISTENER", 3)
enemy("P_Yard1", "CROWD", 4)
enemy("P_Yard2", "CROWD", 6, rounds=((23.9, -36.2), (24.6, -31.4), (19.6, -30.8)))
enemy("P_Yard3", "CROWD", 8)
for n, k in (("P_Behind1", 5), ("P_Behind2", 7)): enemy(n, "CROWD", k, dormant_tag="Shutter")

# ---- the loot: 19 rounds with the first six, against nine of them that take three each, or one in the head
loot("P_Pistol", "AMMO", 2, "Rounds by the car", .2, yaw=35)
loot("P_Loot6", "PIPE", 8, "Pipe", 3, yaw=60, pitch=-90)
loot("P_Loot1", "AMMO", 3, "Rounds behind the counter", .2, yaw=-20)
loot("P_Loot3", "KNIFE", 3, "Knife", 1.2, yaw=40, pitch=-90)
loot("P_Medkit", "MEDKIT", 60, "Medkit, store", .2, yaw=80)
loot("P_Loot5", "AMMO", 3, "Rounds in the gallery", .2, yaw=110)
loot("P_Loot4", "AMMO", 5, "Rounds in the cage", .2, yaw=15); loot("P_Loot4", "MEDKIT", 60, "Medkit, cage", .2, dx=-.7, dy=.5, yaw=-70)

# ---- lockers
locker = lib.load_asset("/Game/Area1/Meshes/SM_Area1Locker")
for n in ("P_Hide1", "P_Hide2", "P_Hide3"):
    at, yaw = point(n); a = make("GTHideSpot", at, yaw, "Locker " + n[-1], "Play/Lockers")
    if locker: a.mesh.set_static_mesh(locker)
    else: a.mesh.set_material(0, lib.load_asset("/Game/Weapons/Models/MI_GT_Locker")); a.set_actor_scale3d(V(.55, .8, 2)); a.set_actor_location(at + V(0, 0, 100), False, False)

# ---- checkpoints, what to do, and the end
at, _ = point("P_Start", 100); trigger(at, (200, 200, 120), "Start", pistol_rounds=6, objective="GET TO THE METRO")
for n, half, text in (("P_Check1", (160, 110, 120), "THROUGH THE CHEMIST'S"), ("P_Check2", (140, 60, 120), "CROSS THE YARD"), ("P_Check3", (130, 60, 120), "LIFT THE SHUTTER")):
    at, _ = point(n, 100); trigger(at, half, "Checkpoint " + n[-1], checkpoint=True, objective=text)
at, _ = point("P_Exit", 100); trigger(at, (200, 130, 130), "Exit", finish=True, objective="")
for a in actors.get_all_level_actors():
    if "Door_shutter" in [str(t) for t in a.tags]: a.set_editor_property("wake_tag", "Shutter")
    if "Door_gate" in [str(t) for t in a.tags]: a.set_editor_property("one_side", True)
levels.save_current_level()
f"{sum('Play' in [str(t) for t in a.tags] for a in actors.get_all_level_actors())} things to play with"
