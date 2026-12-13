# Builds /Game/Maps/Lvl_Home from Saved/HomeFbx/room.json. Run through: Tools/build-map.sh home
import unreal, json, math

MAP, KIT = "/Game/Maps/Lvl_Home", "/Game/Home"
PAGE_TOP = (0, -1, 0)                                 # which way the top of the open book's page lies, on its own mesh
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
room, shards = json.load(open(ROOT + "Saved/HomeFbx/room.json")), json.load(open(ROOT + "Saved/HomeFbx/shards.json"))
WY = next(o["at"][1] for o in room if o["mesh"] == "SM_WindowFrame"); W = 2 * WY      # middle of the window, and the width of the flat: see build_home.py
levels, actors, lib = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
assets, mel = unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
GT = lambda n: unreal.load_class(None, "/Script/GameTest." + n)
V, mesh = unreal.Vector, lambda n: lib.load_asset(f"{KIT}/Meshes/{n}")

# Blender is right-handed and in metres; the engine is left-handed and in centimetres. Mirroring y converts.
at = lambda p: V(p[0] * 100, -p[1] * 100, p[2] * 100)
axis = lambda a: V(-a[0], a[1], -a[2])
def turn(r):
    (a, b, c) = [math.radians(v) / 2 for v in r]; sx, cx, sy, cy, sz, cz = math.sin(a), math.cos(a), math.sin(b), math.cos(b), math.sin(c), math.cos(c)
    w, x, y, z = cx * cy * cz + sx * sy * sz, sx * cy * cz - cx * sy * sz, cx * sy * cz + sx * cy * sz, cx * cy * sz - sx * sy * cz
    q = unreal.Quat(); q.x, q.y, q.z, q.w = -x, y, -z, w
    return q.rotator()

if lib.does_asset_exist(MAP):
    levels.load_level(MAP)
    for a in actors.get_all_level_actors():
        if not isinstance(a, (unreal.WorldSettings, unreal.Brush)) or isinstance(a, unreal.Volume): actors.destroy_actor(a)
else: levels.new_level(MAP)


def spawn(cls, p, r=(0, 0, 0), label=None, folder=None):
    a = actors.spawn_actor_from_class(cls, at(p), turn(r)); label and a.set_actor_label(label); folder and a.set_folder_path(folder); return a


def light_up(c, l, owner=None):
    """One light component from its description."""
    c.set_mobility(unreal.ComponentMobility.MOVABLE); s = lambda k, v: c.set_editor_property(k, v)
    s("intensity_units", unreal.LightUnits.LUMENS); s("attenuation_radius", l["radius"] * 100)
    if "kelvin" in l: s("use_temperature", True); s("temperature", float(l["kelvin"])); c.set_light_color(unreal.LinearColor(1, 1, 1, 1), False)
    else: s("use_temperature", False); c.set_light_color(unreal.LinearColor(*l["rgb"], 1), False)
    c.set_cast_shadows(l.get("shadows", True)); s("volumetric_scattering_intensity", l.get("haze", 1.0))
    if l["type"] == "Rect": s("source_width", l["size"][0] * 100); s("source_height", l["size"][1] * 100); s("barn_door_angle", 88.0); s("barn_door_length", 5.0)
    else: s("source_radius", l.get("source", .01) * 100)
    if l["type"] == "Spot": s("inner_cone_angle", float(l["cone"][0])); s("outer_cone_angle", float(l["cone"][1]))
    if "only" in l: c.set_lighting_channels(False, l["only"] == "him", l["only"] == "room")
    if owner is None: c.set_intensity(l["power"])
    else: owner.set_editor_property(l["type"].lower() + "_power", float(l["power"]))


made, attach = {}, []
for i, o in enumerate(room):
    kind, name, m = o["kind"], o.get("id") or o.get("device") or o["mesh"] or o.get("role") or o["kind"], o["mesh"] and mesh(o["mesh"])
    if kind == "Static":
        a = spawn(unreal.StaticMeshActor, o["at"], o["rot"], name.replace("SM_", ""), "Home"); c = a.static_mesh_component
        c.set_static_mesh(m); c.set_cast_shadow(o.get("shadow", True))
        if o.get("tag"): a.set_editor_property("tags", [o["tag"]])
        if o.get("parent") or o.get("moves"): c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)      # a fixed mesh cannot be attached to one that moves
        if o["mesh"] in ("SM_SignHalden", "SM_SignQuay", "SM_WindowGlass"): c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if "Glass" in o["mesh"] else unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property("affect_distance_field_lighting", False)
        if o["mesh"] in ("SM_Scarf", "SM_Throw", "SM_Curtain", "SM_Towel", "SM_Rug", "SM_CurtainRail", "SM_Socket", "SM_Switch"): c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION if o["mesh"] != "SM_Rug" else unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    elif kind == "City":                                                              # one piece, many places: [x, y, z, turn, scale]. The engine draws equal ones together
        what = mesh(o["what"]); colours = {k: lib.load_asset(f"{KIT}/Materials/MI_{v}") for k, v in o.get("swap", {}).items()}
        for x, y, z, yaw, size in o["many"]:
            a = spawn(unreal.StaticMeshActor, (x, y, z), (0, 0, yaw), o["what"].replace("SM_", ""), "Outside"); c = a.static_mesh_component; c.set_static_mesh(what); a.set_actor_scale3d(V(size, size, size)); c.set_cast_shadow(False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            for k, v in dict(affect_distance_field_lighting=False, affect_dynamic_indirect_lighting=False).items(): c.set_editor_property(k, v)
            if o["what"] == "SM_CitySky": c.set_editor_property("translucency_sort_priority", -100)      # behind the rain and the glass
            for slot, m in colours.items():
                if slot in [str(n) for n in c.get_material_slot_names()]: c.set_material_by_name(slot, m)
        continue
    elif kind == "Prop":
        a = spawn(GT("GTProp"), o["at"], o["rot"], o["label"].title(), "Loose"); a.mesh.set_static_mesh(m)
        a.set_editor_properties(dict(label=o["label"], surface=getattr(unreal.GTSurface, o["surface"].upper()), mass=o["mass"], break_speed=float(o.get("brk", 0)), variant=float(o.get("variant", 0)), fragile_device=o.get("fragile", "None")))
        if o.get("brk"):
            L = []
            for s in shards[o["mesh"]]: x = unreal.GTShard(); x.set_editor_property("mesh", mesh(s["mesh"])); x.set_editor_property("at", at(s["at"])); L.append(x)
            a.set_editor_property("shards", L)
    elif kind == "Hinge":
        a = spawn(GT("GTHinge"), o["at"], o["rot"], name.replace("SM_", ""), "Moving"); a.mesh.set_static_mesh(m); slide = o.get("slides", False)
        a.set_editor_properties(dict(label=o["label"], slides=slide, axis=at([v / 100 for v in o["axis"]]) if slide else axis(o["axis"]), open=o["open"] * (100 if slide else 1), handle=at(o["handle"]), weight=o["weight"], locked=o.get("locked", False), open_device=o.get("device", "None"), sound=o["sound"], noise=float(o.get("noise", 90))))
    elif kind in ("Device", "Pendant", "Water"):
        a = spawn(GT("GT" + kind), o["at"], o["rot"], name, "Power")
        if m: a.mesh.set_static_mesh(m)
        a.set_editor_properties(dict(device_name=o["device"], on=o.get("on", False), own_power=o.get("own", kind == "Water"), hum=o.get("hum", ""), hum_volume=o.get("hum_volume", .3)))
        if kind == "Device": a.set_editor_properties(dict(glow=getattr(unreal.GTGlow, o.get("glow", "LED")), label=o.get("label", "")))
        if "scale" in o: a.set_actor_scale3d(V(o["scale"], o["scale"], 1))
        if "extra" in o: a.extra.set_static_mesh(mesh(o["extra"])); a.extra.set_relative_location(at(o["extra_at"]), False, False)
        if "length" in o: a.set_editor_property("length", o["length"] * 100)
        if "pool" in o: a.pool.set_static_mesh(mesh(o["pool"])); a.pool.set_world_location(at(o["pool_at"]), False, False); a.set_editor_property("rise", o["rise"] * 100)
        if "light" in o:
            l = o["light"]; c = getattr(a, l["type"].lower()); light_up(c, l, a); c.set_relative_location(at(l["at"]), False, False)
            if l["type"] == "Rect": c.set_relative_rotation(unreal.Rotator(roll=0, pitch=l.get("pitch", 0), yaw=-l.get("yaw", 0)), False, False)
        if "strip" in o: attach.append((a, "strip:" + o["strip"]))
    elif kind == "Switch":
        a = spawn(GT("GTSwitch"), o["at"], o["rot"], "Switch " + name, "Power"); a.mesh.set_static_mesh(m); r = turn(o["turn"])
        a.set_editor_properties(dict(device_name=o["device"], label=o["label"], on_turn=r, sound=o.get("sound", "Switch")))
        if "behind" in o: attach.append((a, "behind:" + o["behind"]))
    elif kind == "Steam":
        a = spawn(GT("GTSteam"), o["at"], o["rot"], "Steam " + name, "Life"); a.set_editor_properties(dict(needs=o.get("needs", "None"), puffs=o.get("puffs", 9), mouth=o.get("mouth", .16) * 100, height=o.get("height", .62) * 100, life=o.get("life", 3.4), strength=float(o.get("strength", 1)), sound=o.get("sound", ""), volume=o.get("volume", .3), lamp=o.get("lamp", "None"), catches=float(o.get("catches", 0))))
        if "lid" in o: attach.append((a, "lid:" + o["lid"]))
    elif kind == "Clock":                                                             # the hands; the case is a Static
        a = spawn(GT("GTClock"), o["at"], o["rot"], "Clock hands", "Life"); [getattr(a, k).set_static_mesh(mesh("SM_Clock" + k.title())) for k in ("hour", "minute", "second")]
    elif kind == "Train":
        a = spawn(GT("GTTrain"), o["at"], o["rot"], "Train", "Outside"); a.mesh.set_static_mesh(m); a.set_editor_properties(dict(run=at(o["run"]), sweep_power=7000.0)); a.sweep.set_world_location(at(o["sweep"]), False, False)
        light_up(a.sweep, dict(type="Spot", power=0, radius=15, rgb=(1, .74, .46), cone=(14, 30), source=.12))
    elif kind == "Light":
        l = o["light"]; a = spawn(getattr(unreal, l["type"] + "Light"), o["at"], (0, 0, 0), "City light", "Outside"); a.set_actor_rotation(unreal.Rotator(roll=0, pitch=l.get("pitch", 0), yaw=-l["yaw"]), False); light_up(a.get_component_by_class(unreal.LightComponent), l)
    elif kind == "Empty":
        if o["role"] == "Start": a = spawn(unreal.PlayerStart, (o["at"][0], o["at"][1], .95), (0, 0, 0), "Start")
        elif o["role"] == "Rain":
            for k, (x, w, h, p) in enumerate(((.55, 4.6, 4.6, dict(Dense=42, Long=.75, Power=.5, Fall=1.0)), (2.6, 10, 9, dict(Dense=110, Long=1.5, Power=.45, Fall=.75)), (9, 34, 26, dict(Dense=300, Long=3.2, Power=.4, Fall=.5)))):
                path = f"{KIT}/Materials/MI_Rain{k}"; mi = lib.load_asset(path) if lib.does_asset_exist(path) else assets.create_asset(f"MI_Rain{k}", KIT + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                mel.set_material_instance_parent(mi, lib.load_asset(KIT + "/Materials/M_HomeRainfall")); [mel.set_material_instance_scalar_parameter_value(mi, q, float(v)) for q, v in p.items()]; mel.update_material_instance(mi); lib.save_loaded_asset(mi)
                a = spawn(unreal.StaticMeshActor, (o["at"][0] + x, o["at"][1], o["at"][2]), (0, 0, 0), f"Rain {k}", "Outside"); a.set_actor_rotation(unreal.Rotator(roll=90, pitch=0, yaw=90), False); a.set_actor_scale3d(V(w, h, 1)); c = a.static_mesh_component
                c.set_static_mesh(lib.load_asset("/Engine/BasicShapes/Plane")); c.set_material(0, mi); c.set_cast_shadow(False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property("affect_distance_field_lighting", False); c.set_editor_property("affect_dynamic_indirect_lighting", False)
    made.setdefault(o.get("id") or o["mesh"], a)
    if o.get("parent"): attach.append((a, "parent:" + o["parent"]))

K = unreal.AttachmentRule.KEEP_WORLD
for a, how in attach:
    k, n = how.split(":")
    if k == "behind": a.set_editor_property("behind", made[n])
    elif k == "lid": made[n].static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE); a.set_editor_property("lid", made[n])
    else: a.attach_to_actor(made[n], "", K, K, K, False)

# ---- air, exposure, colour
fog = spawn(unreal.ExponentialHeightFog, (8, WY, -20), label="Night air", folder="Outside").component
for k, v in dict(fog_density=.055, fog_height_falloff=.012, start_distance=700.0, fog_max_opacity=.97, fog_inscattering_luminance=unreal.LinearColor(.36, .48, .53, 1)).items(): fog.set_editor_property(k, v)
pp = spawn(unreal.PostProcessVolume, (0, 0, 0), label="Look", folder="Look"); pp.set_editor_property("unbound", True); s = pp.get_editor_property("settings")
W4 = lambda r, g, b, a=1: unreal.Vector4(r, g, b, a)
LOOK = dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=EXPOSURE if "EXPOSURE" in globals() else -2.6,
            bloom_intensity=.55, bloom_threshold=-1.0, vignette_intensity=.42, film_grain_intensity=.10, scene_fringe_intensity=.12,
            white_temp=6250.0, color_saturation=W4(.94, .94, .94), color_contrast=W4(1.05, 1.05, 1.05), color_gamma_shadows=W4(.985, 1.0, 1.012), color_gain_highlights=W4(1.02, 1.0, .975),
            film_toe=.50, film_shoulder=.28, film_slope=.86, indirect_lighting_intensity=1.7, ambient_occlusion_intensity=.4, motion_blur_amount=.22, lumen_scene_detail=1.0, lumen_final_gather_quality=1.0, lumen_max_trace_distance=3000.0, lumen_reflection_quality=1.0, lumen_front_layer_translucency_reflections=False)
for k, v in LOOK.items():
    try: s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
    except Exception as e: print("look:", k, e)
pp.set_editor_property("settings", s)

for sound, where, volume, everywhere in (("RainGlass", (7.1, WY, 1.5), .55, False), ("RainFar", (7.4, WY, 1.5), .16, True), ("City", (7.4, WY, 1.5), .22, True), ("Vent", (1.1, W - .1, 2.4), .10, False)):
    a = spawn(GT("GTAmbience"), where, (0, 0, 0), "Sound " + sound, "Outside"); a.set_editor_properties(dict(sound=sound, volume=volume, everywhere=everywhere))
spawn(unreal.CameraActor, (3.5, WY, 1.6), label="Photo camera")       # used by the screenshot script only
nav = actors.spawn_actor_from_class(unreal.NavMeshBoundsVolume, at((2.6, WY, 1.0))); nav.set_actor_scale3d(V(5.2, W / 2 + .9, 1.6)); nav.set_actor_label("Nav")

# ---- the opening: who is in the flat, and what they ask him for
director = spawn(GT("GTScene"), (2.55, 2.35, 1.2), label="Opening", folder="Scene")
for who, where, yaw in (("MARA", (3.22, .98, .94), 90), ("LILY", (2.47, 3.04, .94), 90)):
    a = spawn(GT("GTPerson"), where, (0, 0, 0), who.title(), "Scene"); a.set_editor_property("who", getattr(unreal.GTWho, who)); a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), False)
for a in actors.get_all_level_actors():
    if isinstance(a, unreal.GTProp) and a.mesh.static_mesh and a.mesh.static_mesh.get_name() == "SM_BookOpen": a.set_editor_properties(dict(readable=True, page_top=V(*PAGE_TOP)))
    if a.get_actor_label() == "Screen": a.mesh.set_material([str(n) for n in a.mesh.get_material_slot_names()].index("Screen"), lib.load_asset("/Game/Screens/MI_BroadcastFlat"))
if lib.does_asset_exist(KIT + "/Meshes/SM_Pencil"):
    a = spawn(GT("GTProp"), (3.08, 2.46, .006), (0, 0, 37), "Pencil", "Loose"); a.mesh.set_static_mesh(mesh("SM_Pencil"))
    a.set_editor_properties(dict(label="PENCIL", surface=unreal.GTSurface.WOOD, mass=.02))

# Channel 0: every lamp. Channel 1: the player alone. Channel 2: the flat alone, see "only" in room.py.
for a in actors.get_all_level_actors():
    for c in a.get_components_by_class(unreal.MeshComponent): c.set_lighting_channels(True, False, True)
levels.save_current_level()
f"{len(actors.get_all_level_actors())} actors"
