# Builds /Game/Maps/Lvl_Area1, the first playable area, from its plan Art/Area1/layout.py. Run through: Tools/build-map.sh area1
# Everything is made anew except actors tagged "Play" (enemies, loot, checkpoints): those belong to area1_play.py.
import unreal, math, runpy
MAP = "/Game/Maps/Lvl_Area1"
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
L = runpy.run_path(ROOT + "Art/Area1/layout.py")
levels, actors, lib = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
GT = lambda n: unreal.load_class(None, "/Script/GameTest." + n); V = unreal.Vector
text = open(ROOT + "Tools/Editor/build_home_map.py").read()
exec(text[text.index("# Blender is right-handed"):text.index("if lib.does_asset_exist(MAP):")])            # at, turn: metres with y north to the engine's axes
exec(text[text.index("def spawn("):text.index("made, attach = {}, []")])                                   # spawn, light_up
CUBE = lib.load_asset("/Engine/BasicShapes/Cube")
LOOK = {k: lib.load_asset("/Game/Weapons/Models/MI_GT_" + v) for k, v in dict(Floor="GreyFloor", Wall="GreyWall", Cover="Cover", Door="Door").items()}

if lib.does_asset_exist(MAP):
    levels.load_level(MAP)
    for a in actors.get_all_level_actors():
        if "Play" in [str(t) for t in a.tags]: continue
        if not isinstance(a, (unreal.WorldSettings, unreal.Brush)) or isinstance(a, unreal.Volume): actors.destroy_actor(a)
else: levels.new_level(MAP)


def box(name, x0, x1, y0, y1, z0, z1, look):
    a = spawn(unreal.StaticMeshActor, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), label=name, folder="Grey"); c = a.static_mesh_component
    c.set_static_mesh(CUBE); c.set_material(0, LOOK[look]); a.set_actor_scale3d(V(x1 - x0, y1 - y0, z1 - z0))


def lamp(p, power, radius, kelvin, name="Lamp"):
    light_up(spawn(unreal.PointLight, p, label=name, folder="Light").get_component_by_class(unreal.LightComponent), dict(type="Point", power=power, radius=radius, kelvin=kelvin, source=.08))


for b in L["grey"](): box(*b)
for name, hold in L["DOORS"].items():
    x, y, w, h, axis = L["OPEN"][name]; foot = 0 if name in ("gate", "shutter") else L["FLOOR"]
    # Its +X looks the way he is meant to go: the gate opens only from that side.
    d = spawn(GT("GTDoor"), (x, y, foot + h / 2), (0, 0, -90 if axis == "x" else 0), "Door " + name, "Doors"); d.set_editor_properties(dict(hold_seconds=hold, tags=["Door_" + name])); d.mesh.set_material(0, LOOK["Door"]); d.set_actor_scale3d(V(.08, w - .02, h - .02))
    try: d.set_editor_property("one_side", name == "gate")
    except Exception: pass                                     # a build from before doors had sides
for name, (x, y, z, yaw) in L["POINTS"].items(): spawn(unreal.TargetPoint, (x, y, z), (0, 0, yaw), name, "Points").set_editor_property("tags", [name])
x, y, z, yaw = L["POINTS"]["P_Start"]; spawn(unreal.PlayerStart, (x, y, z + .95), (0, 0, yaw), "Start", "Points")
for x0, x1, y0, y1 in L["DARK"]:
    a = spawn(GT("GTShadow"), ((x0 + x1) / 2, (y0 + y1) / 2, 1.2), label="Shadow", folder="Volumes"); a.get_component_by_class(unreal.BoxComponent).set_box_extent(V((x1 - x0) * 50, (y1 - y0) * 50, 120))

for p, w, r, k in (((20.6, -6.2, 3.6), 900, 14, 5600), ((4, 2, 5), 500, 16, 7500), ((30, -2, 5), 500, 14, 7500), ((20.6, -11.5, 3.1), 420, 9, 4600), ((26.4, -12, 3.0), 160, 7, 4600), ((25.6, -17.9, 2.7), 260, 8, 4200), ((15.3, -17.9, 2.7), 70, 6, 6500), ((21.6, -22, 2.7), 160, 7, 4200), ((15.8, -22.2, 2.7), 40, 6, 6500), ((20.6, -35.8, 5.0), 2400, 17, 3000), ((27.6, -36, 3.8), 420, 8, 3000), ((18.5, -49, 2.7), 130, 7, 4200), ((18.5, -55.4, 2.7), 160, 7, 2600), ((18.5, -65, 4.5), 1200, 15, 7500), ((18.5, -70.5, -1.4), 200, 8, 2200)): lamp(p, w, r, k)
a = spawn(unreal.SkyLight, (0, 0, 8), label="Sky light", folder="Light"); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); c.set_editor_property("cubemap", lib.load_asset("/Engine/EngineResources/GrayTextureCube")); c.set_intensity(.5)
pp = spawn(unreal.PostProcessVolume, (0, 0, 0), label="Look", folder="Look"); pp.set_editor_property("unbound", True); s = pp.get_editor_property("settings")
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=1.4, auto_exposure_apply_physical_camera_exposure=False, vignette_intensity=.45, motion_blur_amount=.15, film_grain_intensity=.12).items(): s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.set_editor_property("settings", s)
nav = spawn(unreal.NavMeshBoundsVolume, (17, -33, 0), label="Nav", folder="Volumes"); nav.set_actor_scale3d(V(23, 42.5, 5.5))
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings().set_editor_property("default_game_mode", GT("GTGameMode"))
levels.save_current_level()
f"{len(actors.get_all_level_actors())} actors"
