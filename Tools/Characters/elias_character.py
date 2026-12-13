"""Creates /Game/Characters/Elias/MHC_Elias, the editable MetaHuman for Elias Kane: a face blended from three of
Epic's presets, a lean ex-army body, weathered skin, eyes and hair. Run in the editor; safe to run again."""
import unreal

DST = "/Game/Characters/Elias/MHC_Elias"
PRESETS = "/MetaHumanCharacter/Optional/Presets/"
GROOMS = "/MetaHumanCharacter/Optional/Grooms/Bindings/"
FACE = {"Bruce": 0.44, "Victor": 0.46, "Lorenzo": 0.10}
BODY = {"Height": 185.0, "Fat": -0.75, "Muscularity": 0.45, "Masculine/Feminine": -1.4, "Waist": 86.0, "Chest": 108.0}
HAIR = {"Hair": "Hair/WI_Hair_S_Messy", "Eyebrows": "Eyebrows/WI_Eyebrows_M_Thick", "Eyelashes": "Eyelashes/WI_Eyelashes_S_Sparse",
        "Beard": "Beards/WI_Beard_M_Stubble", "Mustache": "Mustaches/WI_Mustache_M_Stubble", "Peachfuzz": "Peachfuzz/WI_Peachfuzz_M_Thin"}
HAIR_COLOUR = {"Melanin": 0.78, "Redness": 0.22, "Roughness": 0.34, "Whiteness": 0.14}

mh = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
lib = unreal.EditorAssetLibrary
log = []


def blended_face():
    total = None
    for name, weight in FACE.items():
        tmp = "/Game/Temp/Blend_" + name
        if not lib.does_asset_exist(tmp): lib.duplicate_asset(PRESETS + name, tmp)
        c = unreal.load_asset(tmp)
        mh.try_add_object_to_edit(c)
        k = list(mh.get_face_model_coefficients(c))
        mh.remove_object_to_edit(c)
        total = [w * weight for w in k] if total is None else [a + b * weight for a, b in zip(total, k)]
    return total


face = blended_face()
if not lib.does_asset_exist(DST): lib.duplicate_asset(PRESETS + "Bruce", DST)
c = unreal.load_asset(DST)
if not mh.is_object_added_for_editing(c): mh.try_add_object_to_edit(c)
mh.remove_face_rig(c)

mh.set_face_model_coefficients(c, face); mh.commit_face_state(c)
cons = list(mh.get_body_constraints(c))
for k in cons:
    k.is_active = str(k.name) in BODY
    if k.is_active: k.target_measurement = BODY[str(k.name)]
mh.set_body_constraints(c, cons); mh.commit_body_state(c)

skin = c.skin_settings
skin.skin.u, skin.skin.v = 0.36, 0.60
skin.skin.face_texture_index, skin.skin.body_texture_index = 13, 6
skin.skin.roughness = 1.0
skin.skin.show_top_underwear = False
skin.freckles.mask = unreal.MetaHumanCharacterFrecklesMask.TYPE1
skin.freckles.density, skin.freckles.strength = 0.25, 0.15
for region, red, light in (("under_eye", 0.62, 0.40), ("nose", 0.60, 0.48), ("cheeks", 0.56, 0.48), ("ears", 0.58, 0.48), ("lips", 0.42, 0.46)):
    r = skin.accents.get_editor_property(region); r.redness, r.lightness = red, light
    skin.accents.set_editor_property(region, r)
c.preview_material_type = unreal.MetaHumanCharacterSkinPreviewMaterial.EDITABLE
mh.commit_skin_settings(c, skin)

eyes = c.eyes_settings
for side in ("eye_left", "eye_right"):
    e = eyes.get_editor_property(side)
    e.iris.pattern = unreal.MetaHumanCharacterEyesIrisPattern.IRIS008
    e.iris.primary_color_u, e.iris.primary_color_v = 0.30, 0.52      # grey-blue, warmer round the pupil
    e.iris.secondary_color_u, e.iris.secondary_color_v = 0.55, 0.42
    e.iris.color_blend = 0.45; e.iris.global_saturation = 0.8
    e.sclera.use_custom_tint = True; e.sclera.tint = unreal.LinearColor(0.78, 0.71, 0.67, 1)
    eyes.set_editor_property(side, e)
mh.commit_eyes_settings(c, eyes)

col = mh.get_preview_collection(c)
keys = {}
for slot, path in HAIR.items():
    item = unreal.load_asset(GROOMS + path)
    key = col.try_add_item_from_wardrobe_item(slot_name=slot, wardrobe_item=item)
    col.default_instance.set_single_slot_selection(slot_name=slot, item_key=key); keys[slot] = key
col.default_instance.set_single_slot_selection(slot_name="Outfits", item_key=unreal.MetaHumanPaletteItemKey())
mh.on_edit_preview_collection(c); mh.assemble_for_preview(c)
for slot, key in keys.items():
    params = col.default_instance.get_instance_parameters(item_path=unreal.MetaHumanPaletteItemPath(item_key=key))
    if slot == "Hair": log.append([str(p.name) for p in params])
    for p in params:
        if str(p.name) in HAIR_COLOUR: p.set_float(HAIR_COLOUR[str(p.name)])
mh.on_edit_preview_collection(c); mh.assemble_for_preview(c)
lib.save_loaded_asset(c)
log.append([(str(b.name), round(b.target_measurement, 1)) for b in mh.get_body_constraints(c)])
"\n".join(map(str, log))
