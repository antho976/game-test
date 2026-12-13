"""Builds the stage for looking at Mara: /Game/Characters/Mara/Lookdev/L_CastLookdev. Two light set-ups that match
the flat at night: 'Warm' (a table lamp) and 'Cold' (the window). Actors tagged with the other set-up are hidden by the
screenshot script. Run in the editor."""
import unreal

DIR = "/Game/Characters/Mara/Lookdev"; MAP = DIR + "/L_CastLookdev"
EAL = unreal.EditorAssetLibrary; les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if EAL.does_asset_exist(MAP):
    les.load_level(MAP); [eas.destroy_actor(a) for a in eas.get_all_level_actors() if a.get_actor_label().startswith("LD_")]
else: les.new_level(MAP)


def spawn(cls, label, loc, rot=(0, 0, 0), tag=None):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1])); a.set_actor_label("LD_" + label)
    if tag: a.set_editor_property("tags", [tag])
    return a


def aim(a, at): a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(a.get_actor_location(), unreal.Vector(*at)), False)


def rect(label, loc, at, lumens, kelvin, w, h, tag, barn=88):
    a = spawn(unreal.RectLight, label, loc, tag=tag); aim(a, at); c = a.rect_light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
    c.set_intensity(lumens); c.set_editor_property("use_temperature", True); c.set_temperature(kelvin); c.set_source_width(w); c.set_source_height(h); c.set_attenuation_radius(900); c.set_editor_property("barn_door_angle", barn); return a


# The subject stands at the origin and faces +Y, as the engine's characters do.
lamp = spawn(unreal.PointLight, "Lamp", (95, 85, 128), tag="Warm"); c = lamp.point_light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
c.set_intensity(420); c.set_editor_property("use_temperature", True); c.set_temperature(3050); c.set_editor_property("source_radius", 11); c.set_attenuation_radius(900)
rect("LampBounce", (-170, 60, 225), (0, 0, 110), 170, 3600, 200, 200, "Warm"); rect("LampRim", (-110, -170, 200), (0, 0, 120), 110, 6800, 60, 120, "Warm")
rect("Window", (-165, 150, 175), (0, 0, 120), 520, 6600, 120, 170, "Cold"); rect("WindowFill", (200, 120, 150), (0, 0, 115), 40, 5600, 160, 200, "Cold"); rect("DoorRim", (130, -170, 185), (0, 0, 120), 120, 3000, 60, 160, "Cold")
cube, mat = unreal.load_asset("/Engine/BasicShapes/Cube"), unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
if not EAL.does_asset_exist(DIR + "/MI_CastBackdrop"):
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_CastBackdrop", DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); mi.set_editor_property("parent", mat)
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(.16, .145, .13)); EAL.save_loaded_asset(mi)
mi = unreal.load_asset(DIR + "/MI_CastBackdrop")
for label, loc, scale in (("Floor", (0, 0, -5), (8, 8, .1)), ("Wall", (0, -260, 140), (8, .1, 3)), ("Side", (300, 0, 140), (.1, 6, 3))):
    a = spawn(unreal.StaticMeshActor, label, loc); a.static_mesh_component.set_static_mesh(cube); a.static_mesh_component.set_material(0, mi); a.set_actor_scale3d(unreal.Vector(*scale))
pp = spawn(unreal.PostProcessVolume, "Post", (0, 0, 0)); pp.set_editor_property("unbound", True); s = pp.get_editor_property("settings")
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=-3.3, vignette_intensity=.2, white_temp=4100.0, bloom_intensity=.25, motion_blur_amount=0.0, lumen_scene_lighting_quality=2.0, lumen_final_gather_quality=2.0).items():
    s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.set_editor_property("settings", s)
cam = spawn(unreal.CineCameraActor, "Cam", (0, 200, 150)); k = cam.get_cine_camera_component(); f = k.get_editor_property("focus_settings"); f.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE); k.set_editor_property("focus_settings", f)
les.save_current_level(); str([a.get_actor_label() for a in eas.get_all_level_actors()])
