# Builds /Game/Maps/Lvl_War or Lvl_After from the sets' room.json. Run through: Tools/build-map.sh war|after
# These maps are loaded beside the flat by GTScene, see FGTPlaces. Same axes as build_home_map.py.
import unreal, json, math, os
WHICH = globals().get("WHICH", "War")
SETS = {"War": ["War"], "After": ["Hide", "Street"]}[WHICH]; MAP, KIT = f"/Game/Maps/Lvl_{WHICH}", f"/Game/{WHICH}"
for s in SETS:       # before anything is taken out of the map
    if not os.path.exists(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + f"Saved/{s}Fbx/room.json"): raise RuntimeError(f"Saved/{s}Fbx/room.json is missing, and the map would be saved empty. Make it first: Art/{s}")
text = open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Editor/build_home_map.py").read()
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
levels, actors, lib = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
GT = lambda n: unreal.load_class(None, "/Script/GameTest." + n); V = unreal.Vector
exec(text[text.index("# Blender is right-handed"):text.index("if lib.does_asset_exist(MAP):")]); exec(text[text.index("if lib.does_asset_exist(MAP):"):text.index("made, attach = {}, []")])
found, missing = {}, set(); LAMPS = {"War": .8, "After": .30}[WHICH]


def mesh(n):
    if n not in found: found[n] = next((lib.load_asset(f"{k}/Meshes/{n}") for k in (KIT, "/Game/Home") if lib.does_asset_exist(f"{k}/Meshes/{n}")), None)
    if not found[n]: missing.add(n)
    return found[n]


room = [o for s in SETS for o in json.load(open(f"{ROOT}Saved/{s}Fbx/room.json"))]
for o in room:
    kind, name = o["kind"], o.get("id") or o["mesh"] or o["kind"]
    if kind == "Light":
        l = o["light"]; a = spawn(getattr(unreal, l["type"] + "Light"), o["at"], (0, 0, 0), name, "Light"); a.set_actor_rotation(unreal.Rotator(roll=0, pitch=l.get("pitch", 0), yaw=-l.get("yaw", 0)), False); light_up(a.get_component_by_class(unreal.LightComponent), {**l, "power": l["power"] * LAMPS})
    elif kind == "Prop" and o["mesh"]:
        a = spawn(GT("GTProp"), o["at"], o["rot"], o["label"].title(), "Loose"); a.mesh.set_static_mesh(mesh(o["mesh"])); a.set_editor_properties(dict(label=o["label"], surface=getattr(unreal.GTSurface, o["surface"].upper()), mass=o["mass"], variant=float(o.get("variant", 0))))
    elif o["mesh"]:
        a = spawn(unreal.StaticMeshActor, o["at"], o["rot"], name.replace("SM_", ""), "Set"); c = a.static_mesh_component; c.set_static_mesh(mesh(o["mesh"])); c.set_cast_shadow(o.get("shadow", True)); k = o.get("scale", 1)
        a.set_actor_scale3d(V(*(k if isinstance(k, (list, tuple)) else (k, k, k))))
        if o.get("moves"): c.set_mobility(unreal.ComponentMobility.MOVABLE)
        if any(w in o["mesh"] for w in ("Weed", "Leaf", "Paper", "Curtain", "Wire", "Cable", "Puddle", "Chain", "Line", "Crumbs", "Casings", "Rug", "Jacket", "Shirt", "Socks", "Blanket", "Net")): c.set_collision_profile_name("NoCollision")  # set_collision_enabled is lost when the map is saved
    else: continue
    if o.get("id"): a.set_editor_property("tags", [o["id"]])


def spot(name, tag, p, label):
    a = spawn(GT("GTSpot"), p, (0, 0, 0), name, "Scene"); a.set_editor_properties(dict(spot_name=name, label=label, tags=[tag]))


def sound(name, volume): a = spawn(GT("GTAmbience"), (0, 0, 1), (0, 0, 0), "Sound " + name, "Sound"); a.set_editor_properties(dict(sound=name, volume=volume, everywhere=True))


def sky(power, colour, real=False):
    a = spawn(unreal.SkyLight, (0, 0, 8), label="Sky light", folder="Light"); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
    if real: c.set_editor_property("real_time_capture", True)
    else: c.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); c.set_editor_property("cubemap", lib.load_asset("/Engine/EngineResources/GrayTextureCube"))
    c.set_intensity(power); c.set_light_color(unreal.LinearColor(*colour, 1)); c.set_editor_property("lower_hemisphere_is_black", False); return c


def sun(lux, colour, pitch, yaw, size=1.0):
    a = spawn(unreal.DirectionalLight, (0, 0, 20), label="Sun", folder="Light"); a.set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity(lux); c.set_light_color(unreal.LinearColor(*colour, 1)); c.set_editor_property("light_source_angle", size); c.set_editor_property("atmosphere_sun_light", False); return c


def air(**k):
    c = spawn(unreal.ExponentialHeightFog, (0, 0, k.pop("z", 0)), label="Air", folder="Light").component
    for p, v in k.items(): c.set_editor_property(p, unreal.LinearColor(*v, 1) if isinstance(v, tuple) else v)


def look(**k):
    pp = spawn(unreal.PostProcessVolume, (0, 0, 0), label="Look", folder="Look"); pp.set_editor_property("unbound", True); pp.set_editor_property("priority", 5.0); s = pp.get_editor_property("settings")
    base = dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, bloom_intensity=.6, bloom_threshold=-1.0, vignette_intensity=.45, film_grain_intensity=.14, scene_fringe_intensity=.15, film_toe=.50, film_shoulder=.28, film_slope=.86, motion_blur_amount=.35, lumen_max_trace_distance=12000.0)
    for p, v in {**base, **k}.items(): s.set_editor_property("override_" + p, True); s.set_editor_property(p, v)
    pp.set_editor_property("settings", s)


W4 = lambda r, g, b, a=1: unreal.Vector4(r, g, b, a)
P = globals().get("TUNE", {})
if WHICH == "War":
    # A night lit by what burns: cold and almost black overhead, orange along the horizon, and everything in the smoke between.
    sky(P.get("sky", .9), (.20, .26, .36)); sun(P.get("moon", .35), (.50, .62, .85), -38, 70, 3.0)
    air(z=-5, fog_density=P.get("fog", .035), fog_height_falloff=.05, start_distance=150.0, fog_max_opacity=.98, fog_inscattering_luminance=P.get("haze", (.020, .0125, .0085)), enable_volumetric_fog=True, volumetric_fog_scattering_distribution=.35, volumetric_fog_extinction_scale=P.get("thick", .8), volumetric_fog_distance=6000.0)
    F = P.get("fires", .12)
    for x, y, z, power, r, k in ((16, -15, 2.6, 300000, 30, 1700), (31, 13, 3.2, 380000, 30, 1750), (6, 14, 3.0, 200000, 26, 1650), (36.5, -9.5, 1.8, 160000, 20, 1800), (-14, -3, 4.0, 420000, 40, 1700), (27, -24, 5, 500000, 45, 1650)):
        light_up(spawn(unreal.PointLight, (x, y, z), label="Fire", folder="Light").get_component_by_class(unreal.LightComponent), dict(type="Point", power=power * F, radius=r, kelvin=k, source=.9, haze=1.0))
        for s in range(2): a = spawn(GT("GTSteam"), (x + s * 1.3, y, z - 2.2), (0, 0, 0), "Smoke", "Life"); a.set_editor_properties(dict(puffs=7, mouth=190.0 + 60 * s, height=1500.0, life=9.0, strength=2.2, look="MI_WarSmoke"))
    for x, y in ((9, 4.5), (19.5, -3.6), (33, 4.2), (37.5, -3), (24, 5.2)): a = spawn(GT("GTSteam"), (x, y, .6), (0, 0, 0), "Haze", "Life"); a.set_editor_properties(dict(puffs=6, mouth=240.0, height=260.0, life=11.0, strength=1.6, look="MI_WarHaze"))
    a = spawn(GT("GTWeather"), (20, 0, 3), label="Weather", folder="Life"); a.set_editor_properties(dict(rain=1.0, embers=160, far_shells=1.5))
    spot("Lever", "LeverSpot", (41.6, -2.05, 1.50), "PULL THE LEVER"); sound("WarFar", .55); sound("RainFar", .10); sound("Fire", .12)
    look(auto_exposure_bias=P.get("bias", -2.2), white_temp=6100.0, color_saturation=W4(.80, .80, .80), color_contrast=W4(1.10, 1.10, 1.10), color_gamma_shadows=W4(.97, 1.0, 1.04), color_gain_highlights=W4(1.05, 1.0, .93), indirect_lighting_intensity=1.5)
else:
    # A grey morning three years later: no sun, only a white sky behind fog.
    sky(P.get("sky", 24.0), (.80, .89, 1.0)); sun(P.get("sun", 34.0), (.90, .95, 1.0), -32, -150, 14.0)
    air(z=0, fog_density=P.get("fog", .018), fog_height_falloff=.02, start_distance=600.0, fog_max_opacity=.97, fog_inscattering_luminance=P.get("haze", (3.3, 3.75, 4.1)), second_fog_data=unreal.ExponentialHeightFogData(fog_density=P.get("low", .05), fog_height_falloff=.6, fog_height_offset=260.0))
    a = spawn(GT("GTWeather"), (20, 0, 5), label="Weather", folder="Life"); a.set_editor_properties(dict(rain=0.0, embers=0, far_shells=0.0))
    for x, y in ((30, 9), (44, -2), (58, 8), (72, 0), (88, 6)): a = spawn(GT("GTSteam"), (x, y, 2.4), (0, 0, 0), "Mist", "Life"); a.set_editor_properties(dict(puffs=6, mouth=420.0, height=220.0, life=16.0, strength=1.3, look="MI_AfterMist"))
    spot("Map", "MapSpot", (6.2, 5.80, 1.45), "TAKE THE MAP"); sound("WindCity", .30); sound("Basement", .12)
    look(auto_exposure_bias=P.get("bias", -2.6), white_temp=6700.0, color_saturation=W4(.78, .78, .78), color_contrast=W4(1.08, 1.08, 1.08), color_gamma_shadows=W4(.98, 1.0, 1.03), color_gain_highlights=W4(.99, 1.0, 1.01), indirect_lighting_intensity=1.3)
for a in actors.get_all_level_actors():
    for c in a.get_components_by_class(unreal.MeshComponent): c.set_lighting_channels(True, False, True)
levels.save_current_level()
f"{len(actors.get_all_level_actors())} actors, missing {sorted(missing)}"
