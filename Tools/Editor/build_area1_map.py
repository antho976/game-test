# Builds /Game/Maps/Lvl_Area1, the first playable area, from its plan Art/Area1/layout.py. Run through: Tools/build-map.sh area1
# Everything is made anew except actors tagged "Play" (enemies, loot, checkpoints): those belong to area1_play.py.
import unreal, math, runpy, json, os, re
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
    light_up(spawn(unreal.PointLight, p, label=name, folder="Light").get_component_by_class(unreal.LightComponent), dict(type="Point", power=power * K, radius=radius, kelvin=kelvin, source=.08))


# ---------------------------------------------------------------- what stands there: Art/Area1/room.json
GREY_ONLY = bool(globals().get("GREY")); found, missing, dry = {}, set(), {}
def mesh(n):
    if n not in found: found[n] = next((lib.load_asset(f"{k}/Meshes/{n}") for k in ("/Game/Area1", "/Game/After", "/Game/Home", "/Game/War") if lib.does_asset_exist(f"{k}/Meshes/{n}")), None)
    if not found[n]: missing.add(n)
    return found[n]
def wet(slot):
    if slot not in dry: p = f"/Game/Area1/Materials/MI_Wet_{slot}"; dry[slot] = lib.load_asset(p) if lib.does_asset_exist(p) else None
    return dry[slot]
def rain_on(c):
    """What stands outside gets the wet look of each of its materials."""
    for i, m in enumerate(c.static_mesh.static_materials):
        if w := wet(str(m.material_slot_name)): c.set_material(i, w)
NO_BODY = ("Weed", "Leaves", "Papers", "Litter", "Wire", "Ivy", "Poster", "Puddle", "Cable", "Curtain", "Sign")
room = [] if GREY_ONLY else [o for o in json.load(open(ROOT + "Art/Area1/room.json")) if o.get("mesh")]
for o in room:
    m = mesh(o["mesh"])
    if not m: continue
    n = o["mesh"].replace("SM_", ""); a = spawn(unreal.StaticMeshActor, o["at"], o["rot"], n, "Place"); c = a.static_mesh_component; c.set_static_mesh(m); z = o.get("scale", 1); a.set_actor_scale3d(V(*(z if isinstance(z, (list, tuple)) else (z, z, z))))
    if o.get("wet"): rain_on(c)
    if o.get("collision") is False or any(w in n for w in NO_BODY): c.set_collision_profile_name("NoCollision")         # set_collision_enabled is lost when the map is saved
    if "Weed" in n or "Far" in n: c.set_editor_property("affect_distance_field_lighting", False)
    if o.get("id"): a.set_editor_property("tags", [o["id"]])
if not room:
    for b in L["grey"](): box(*b)
else:
    # Where rubble, a railing or the metro grille ends the area, but a nimble man could climb on: nothing to see, nobody gets past.
    for b in (("Edge west", -5.6, -5.3, -7.6, 7.6, 0, 9), ("Edge east", 36.4, 36.7, -7.6, 7.6, 0, 9), ("Edge south", 10.8, 26.2, -74.3, -74.05, 0, 6), ("Edge metro", 16.3, 20.7, -72.8, -72.6, -4, 0)):
        box(*b, "Wall"); a = [a for a in actors.get_all_level_actors() if a.get_actor_label() == b[0]][0]; a.set_actor_hidden_in_game(True); a.static_mesh_component.set_visibility(False); a.static_mesh_component.set_cast_shadow(False); a.static_mesh_component.set_editor_property("affect_distance_field_lighting", False)

LEAF = dict(side="DoorSide", counter="DoorWood", store="DoorWood", staff="DoorWood", back="DoorMetal", gate="YardGate", shutter="RollShutter")
for name, hold in L["DOORS"].items():
    x, y, w, h, axis = L["OPEN"][name]; foot = 0 if name in ("gate", "shutter") else L["FLOOR"]; leaf = None if GREY_ONLY else mesh("SM_Area1" + LEAF[name])
    # Its +X looks the way he is meant to go: the gate opens only from that side. The origin is the middle of the leaf.
    d = spawn(GT("GTDoor"), (x, y, foot + h / 2), (0, 0, -90 if axis == "x" else 0), "Door " + name, "Doors"); d.set_editor_properties(dict(hold_seconds=hold, tags=["Door_" + name]))
    if leaf:
        d.mesh.set_static_mesh(leaf)
        if name in ("side", "back", "gate", "shutter"): rain_on(d.mesh)
    else: d.mesh.set_material(0, LOOK["Door"]); d.set_actor_scale3d(V(.08, w - .02, h - .02))
    try: d.set_editor_property("one_side", name == "gate")
    except Exception: pass                                     # a build from before doors had sides
for name, (x, y, z, yaw) in L["POINTS"].items(): spawn(unreal.TargetPoint, (x, y, z), (0, 0, yaw), name, "Points").set_editor_property("tags", [name])
x, y, z, yaw = L["POINTS"]["P_Start"]; spawn(unreal.PlayerStart, (x, y, z + .95), (0, 0, yaw), "Start", "Points")
for x0, x1, y0, y1 in L["DARK"]:
    a = spawn(GT("GTShadow"), ((x0 + x1) / 2, (y0 + y1) / 2, 1.2), label="Shadow", folder="Volumes"); a.get_component_by_class(unreal.BoxComponent).set_box_extent(V((x1 - x0) * 50, (y1 - y0) * 50, 120))

# ---------------------------------------------------------------- light: just before sunrise. The sky is blue and weak; three lamps still have power and show the way.
T = globals().get("TUNE", {}); P = lambda k, v: T.get(k, v); K = P("all", 14.0)            # all light times 14 and the exposure four stops down, like the opening: the rain and the lamp glass are made for that
def point(p, power, radius, kelvin, name="Lamp", colour=None, shadow=True, haze=1.0, source=.04, length=0.0, yaw=0.0):
    a = spawn(unreal.PointLight, p, (0, 0, yaw), name, "Light"); c = a.get_component_by_class(unreal.PointLightComponent); light_up(c, dict(type="Point", power=power * K, radius=radius, kelvin=kelvin, source=source, haze=haze)); c.set_cast_shadows(shadow)
    if length: c.set_source_length(length * 100)
    if colour: c.set_editor_property("use_temperature", False); c.set_light_color(unreal.LinearColor(*colour, 1))
    return a
def spot_(p, pitch, yaw, power, radius, kelvin, cone, name="Lamp", haze=1.0, colour=None):
    a = spawn(unreal.SpotLight, p, label=name, folder="Light"); a.set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=-yaw), False); c = a.get_component_by_class(unreal.SpotLightComponent); light_up(c, dict(type="Spot", power=power * K, radius=radius, kelvin=kelvin, source=.06, haze=haze, cone=(cone * .45, cone)))
    if colour: c.set_editor_property("use_temperature", False); c.set_light_color(unreal.LinearColor(*colour, 1))
    return a
a = spawn(unreal.SkyLight, (0, 0, 8), label="Sky light", folder="Light"); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); c.set_editor_property("cubemap", lib.load_asset("/Engine/EngineResources/GrayTextureCube")); c.set_intensity(P("sky", 5.4) * K); c.set_light_color(unreal.LinearColor(*P("sky_colour", (.42, .60, .86)), 1)); c.set_editor_property("lower_hemisphere_is_black", False); c.set_volumetric_scattering_intensity(.6)
a = spawn(unreal.DirectionalLight, (0, 0, 20), label="First light", folder="Light"); a.set_actor_rotation(unreal.Rotator(roll=0, pitch=P("sun_pitch", -27), yaw=P("sun_yaw", 168)), False); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_intensity(P("sun", 3.6) * K); c.set_light_color(unreal.LinearColor(.62, .78, 1.0, 1)); c.set_editor_property("light_source_angle", 9.0); c.set_editor_property("atmosphere_sun_light", False); c.set_volumetric_scattering_intensity(.5)
c = spawn(unreal.ExponentialHeightFog, (0, 0, 0), label="Air", folder="Light").component
for k, v in dict(fog_density=P("fog", .016), fog_height_falloff=.03, start_distance=300.0, fog_max_opacity=.98, fog_inscattering_luminance=unreal.LinearColor(*[v * K for v in P("haze", (.115, .165, .225))], 1), second_fog_data=unreal.ExponentialHeightFogData(fog_density=P("low", .045), fog_height_falloff=.5, fog_height_offset=120.0), enable_volumetric_fog=True, volumetric_fog_scattering_distribution=.45, volumetric_fog_extinction_scale=P("thick", 1.0), volumetric_fog_distance=7000.0).items(): c.set_editor_property(k, v)
if not GREY_ONLY: exec(open(ROOT + "Tools/Editor/area1_light.py").read())
else:
    for p, w, r, k in (((20.6, -6.2, 3.6), 900, 14, 5600), ((20.6, -11.5, 3.1), 420, 9, 4600), ((20.6, -35.8, 5.0), 2400, 17, 3000), ((18.5, -51, 2.7), 200, 8, 4200)): point(p, w, r, k)
pp = spawn(unreal.PostProcessVolume, (0, 0, 0), label="Look", folder="Look"); pp.set_editor_property("unbound", True); s = pp.get_editor_property("settings"); W4 = lambda r, g, b, a=1: unreal.Vector4(r, g, b, a)
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=P("bias", -2.8), auto_exposure_apply_physical_camera_exposure=False, bloom_intensity=.7, bloom_threshold=-1.0, vignette_intensity=.45, motion_blur_amount=.15, film_grain_intensity=.14, scene_fringe_intensity=.12, film_toe=.52, film_shoulder=.28, film_slope=.86, white_temp=6600.0, color_saturation=W4(.88, .88, .88), color_contrast=W4(1.08, 1.08, 1.08), color_gamma_shadows=W4(.97, 1.0, 1.04), indirect_lighting_intensity=P("bounce", 1.4), lumen_max_trace_distance=9000.0).items(): s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.set_editor_property("settings", s)
nav = spawn(unreal.NavMeshBoundsVolume, (17, -33, 0), label="Nav", folder="Volumes"); nav.set_actor_scale3d(V(23, 42.5, 5.5))
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings().set_editor_property("default_game_mode", GT("GTGameMode"))
levels.save_current_level()
f"{len(actors.get_all_level_actors())} actors, missing {sorted(missing)}"
