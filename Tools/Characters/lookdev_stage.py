"""Builds the character lookdev map: dark backdrop, three-point lighting, portrait cameras. Run in the editor."""
import unreal

MAP = "/Game/Characters/Elias/Lookdev/L_EliasLookdev"
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.EditorAssetLibrary.does_asset_exist(MAP):
    les.load_level(MAP)
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith("LD_"): eas.destroy_actor(a)
else:
    les.new_level(MAP)


def spawn(cls, label, loc, rot=(0, 0, 0)):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    a.set_actor_label("LD_" + label)
    return a


def rect(label, loc, target, power, kelvin, w, h):
    a = spawn(unreal.RectLight, label, loc)
    a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*loc), unreal.Vector(*target)), False)
    c = a.rect_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
    c.set_intensity(power)
    c.set_editor_property("use_temperature", True); c.set_temperature(kelvin)
    c.set_source_width(w); c.set_source_height(h)
    c.set_attenuation_radius(1500)
    c.set_editor_property("barn_door_angle", 88)
    return a


# The subject stands at the origin and faces +Y, as the engine's characters do.
rect("Key", (150, 190, 235), (0, 0, 150), 900, 4600, 90, 120)
rect("Fill", (-230, 170, 150), (0, 0, 125), 170, 7200, 160, 200)
rect("RimL", (-150, -190, 230), (0, 0, 140), 800, 8200, 40, 150)
rect("RimR", (190, -150, 190), (0, 0, 130), 380, 3400, 40, 150)
cube = unreal.load_asset("/Engine/BasicShapes/Cube")
mat = unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
mi_path = "/Game/Characters/Elias/Lookdev"
if not unreal.EditorAssetLibrary.does_asset_exist(mi_path + "/MI_Backdrop"):
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_Backdrop", mi_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", mat)
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(0.055, 0.06, 0.066))
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
mi = unreal.load_asset(mi_path + "/MI_Backdrop")
for label, loc, scale in (("Floor", (0, 0, -5), (14, 14, .1)), ("Wall", (0, -380, 300), (14, .1, 6.2))):
    a = spawn(unreal.StaticMeshActor, label, loc)
    a.static_mesh_component.set_static_mesh(cube); a.static_mesh_component.set_material(0, mi)
    a.set_actor_scale3d(unreal.Vector(*scale))
pp = spawn(unreal.PostProcessVolume, "Post", (0, 0, 0)); pp.set_editor_property("unbound", True)
s = pp.get_editor_property("settings")
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False,
                 auto_exposure_bias=-5.2, vignette_intensity=0.25, bloom_intensity=0.25, motion_blur_amount=0.0,
                 lumen_scene_lighting_quality=2.0, lumen_final_gather_quality=2.0).items():
    s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.set_editor_property("settings", s)

# name: camera position, look-at, focal length
for name, (loc, at, focal) in {
    "Face": ((34, 150, 173), (0, 4, 170), 115), "FaceSide": ((146, 56, 172), (0, 4, 170), 115),
    "Bust": ((75, 235, 160), (0, 0, 148), 85), "Full": ((110, 480, 115), (0, 0, 93), 60),
    "Back": ((-130, -330, 130), (0, 0, 95), 35), "Game": ((62, -190, 168), (40, 60, 138), 28),
}.items():
    c = spawn(unreal.CineCameraActor, "Cam" + name, loc)
    c.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*loc), unreal.Vector(*at)), False)
    k = c.get_cine_camera_component(); k.set_current_focal_length(focal) if hasattr(k, "set_current_focal_length") else k.set_editor_property("current_focal_length", focal)
    f = k.get_editor_property("focus_settings"); f.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE); k.set_editor_property("focus_settings", f)
les.save_current_level()
str([a.get_actor_label() for a in eas.get_all_level_actors()])
