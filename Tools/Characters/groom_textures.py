"""Saves the shared hair textures a newly built MetaHuman needs. The build makes those textures in
/Game/Characters/MetaHumanCommon but leaves them unsaved, and once the editor closes the hair is wrong at a distance. Any that
are already lost are copied from the MetaHuman plugin again. Run in the editor right after a character's *_build.py."""
import unreal

lib = unreal.EditorAssetLibrary; ar = unreal.AssetRegistryHelpers.get_asset_registry(); GAME, PLUGIN = "/Game/Characters/MetaHumanCommon/", "/MetaHumanCharacter/"
hard = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True); missing = set(); copied = []
for a in ar.get_assets_by_path("/Game/Characters", True):
    missing |= {str(d) for d in (ar.get_dependencies(a.package_name, hard) or []) if str(d).startswith(GAME) and not lib.does_asset_exist(str(d))}
lib.save_directory(GAME, only_if_is_dirty=True, recursive=True)
for d in sorted(missing):
    src = d.replace(GAME, PLUGIN)
    if lib.does_asset_exist(src): lib.duplicate_asset(src, d); lib.save_asset(d, only_if_is_dirty=False); copied.append(d)
{"copied": copied, "not found": sorted(missing - set(copied))}
