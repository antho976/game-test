"""Creates /Game/Characters/Lily/MHC_Lily, the editable MetaHuman for Lily Kane, 27, Elias and Mara's grown daughter: her mother's
face with some of her father in it, an ordinary adult body, a messy bob. Run in the editor; safe to run again."""
import unreal

DST = "/Game/Characters/Lily/MHC_Lily"
PRESETS = "/MetaHumanCharacter/Optional/Presets/"; GROOMS = "/MetaHumanCharacter/Optional/Grooms/Bindings/"
FACE = {"Jelena": 0.34, "Vivian": 0.22, "Celeste": 0.20, "Grace": 0.12, "Victor": 0.12}
BODY = {"Height": 172.0, "Fat": -0.2, "Muscularity": -0.25, "Masculine/Feminine": 0.7, "Waist": 74.0, "Chest": 91.0, "Hip": 98.0}
HAIR = {"Hair": "Hair/WI_Hair_M_BobMessy", "Eyebrows": "Eyebrows/WI_Eyebrows_M_Natural", "Eyelashes": "Eyelashes/WI_Eyelashes_S_Fine", "Peachfuzz": "Peachfuzz/WI_Peachfuzz_M_Thin"}
HAIR_COLOUR = {"Melanin": 0.72, "Redness": 0.34, "Roughness": 0.36, "Whiteness": 0.0}
SKIN = dict(u=0.24, v=0.54, face=58, body=3)

mh = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); lib = unreal.EditorAssetLibrary; log = []


def blended_face():
    total = None
    for name, weight in FACE.items():
        tmp = "/Game/Temp/Blend_" + name
        if not lib.does_asset_exist(tmp): lib.duplicate_asset(PRESETS + name, tmp)
        c = unreal.load_asset(tmp); mine = not mh.is_object_added_for_editing(c)
        if mine: mh.try_add_object_to_edit(c)
        k = list(mh.get_face_model_coefficients(c))
        if mine: mh.remove_object_to_edit(c)
        total = [w * weight for w in k] if total is None else [a + b * weight for a, b in zip(total, k)]
    return total


face = blended_face()
if not lib.does_asset_exist(DST): lib.duplicate_asset(PRESETS + "Jelena", DST)
c = unreal.load_asset(DST)
if not mh.is_object_added_for_editing(c): mh.try_add_object_to_edit(c)
mh.remove_face_rig(c); mh.set_face_model_coefficients(c, face); mh.commit_face_state(c)
cons = list(mh.get_body_constraints(c))
for k in cons:
    k.is_active = str(k.name) in BODY
    if k.is_active: k.target_measurement = BODY[str(k.name)]
mh.set_body_constraints(c, cons); mh.commit_body_state(c)

skin = c.skin_settings
skin.skin.u, skin.skin.v = SKIN["u"], SKIN["v"]; skin.skin.face_texture_index, skin.skin.body_texture_index = SKIN["face"], SKIN["body"]; skin.skin.roughness = 1.0
skin.freckles.mask = unreal.MetaHumanCharacterFrecklesMask.TYPE2; skin.freckles.density, skin.freckles.strength = 0.30, 0.16
for region, red, light in (("under_eye", 0.60, 0.43), ("nose", 0.58, 0.50), ("cheeks", 0.60, 0.50), ("ears", 0.58, 0.49), ("lips", 0.50, 0.49)):
    r = skin.accents.get_editor_property(region); r.redness, r.lightness = red, light; skin.accents.set_editor_property(region, r)
c.preview_material_type = unreal.MetaHumanCharacterSkinPreviewMaterial.EDITABLE; mh.commit_skin_settings(c, skin)

eyes = c.eyes_settings
for side in ("eye_left", "eye_right"):                      # hazel, her mother's
    e = eyes.get_editor_property(side); e.iris.pattern = unreal.MetaHumanCharacterEyesIrisPattern.IRIS005
    e.iris.primary_color_u, e.iris.primary_color_v = 0.72, 0.44; e.iris.secondary_color_u, e.iris.secondary_color_v = 0.50, 0.36; e.iris.color_blend = 0.5; e.iris.global_saturation = 0.9
    e.sclera.use_custom_tint = True; e.sclera.tint = unreal.LinearColor(0.80, 0.74, 0.70, 1); eyes.set_editor_property(side, e)
mh.commit_eyes_settings(c, eyes); mh.commit_makeup_settings(c, unreal.MetaHumanCharacterMakeupSettings())      # none

col = mh.get_preview_collection(c); keys = {}
for slot, path in HAIR.items():
    key = col.try_add_item_from_wardrobe_item(slot_name=slot, wardrobe_item=unreal.load_asset(GROOMS + path)); col.default_instance.set_single_slot_selection(slot_name=slot, item_key=key); keys[slot] = key
col.default_instance.set_single_slot_selection(slot_name="Outfits", item_key=unreal.MetaHumanPaletteItemKey())
mh.on_edit_preview_collection(c); mh.assemble_for_preview(c)
for slot, key in keys.items():
    for p in col.default_instance.get_instance_parameters(item_path=unreal.MetaHumanPaletteItemPath(item_key=key)):
        if str(p.name) in HAIR_COLOUR: p.set_float(HAIR_COLOUR[str(p.name)])
mh.on_edit_preview_collection(c); mh.assemble_for_preview(c); lib.save_loaded_asset(c)
log.append([(str(b.name), round(b.target_measurement, 1)) for b in mh.get_body_constraints(c)]); "\n".join(map(str, log))
