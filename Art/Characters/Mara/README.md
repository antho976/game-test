# Mara Kane, Elias's wife

In game: `/Game/Characters/Mara/BP_Mara`. Stage for looking at her: `/Game/Characters/Mara/Lookdev/L_CastLookdev`.

## What it is
- Early forties. Face, body and hair: MetaHuman, blended from four presets by `Tools/Characters/mara_character.py` and `mara_build.py`.
- Wool jumper, cotton trousers, socks, felt house shoes, wedding ring and the white Cradle chip behind her right ear: made here in Blender with cloth simulation.
- Skin under the clothes is removed (`Outfit/SKM_Mara_Hands`), so it cannot show through.
- The clothes are one mesh in a component named `Torso`. Keep that name: MetaHuman uses it to link clothes to the body's pose.
- The soles go about 1 cm below the feet: raise the mesh by that much.
- Clips for the opening are in `Anims/Acts`: CookLoop, CookGlance, PutPanDown, TableTalk, TableFreeze.

## Rebuilding the clothes
Set `ELIAS_WORK` to an empty folder that has `fbx`, `b`, `shots` and `tex` in it. The scripts share their tools with `Art/Characters/Elias`.
1. In the editor: export her body and face to `fbx`, as `Tools/Characters/elias_export_body.py` does for Elias
2. `blender -b --python Art/Characters/Mara/<n>_*.py` for 1 to 3, in order
3. `python Art/Characters/Mara/4_paint.py` (needs numpy, scipy, pillow)
4. In the editor: `groom_textures.py` (once, after `mara_build.py`), `mara_outfit.py` (put the work folder in place of `__WORK__`), then `mara_dress.py`

Bake and paint again after every run of `2_game.py`: the texture layout changes each time.

## Known flaws
- When she sits, small dark marks show just above the jumper hem. They are shadows the folds cast on themselves, not holes: they go away with `ShowFlag.DynamicShadows 0`.

## Licence
MetaHuman content and the fabric textures from the MetaHuman plugin: Epic Games, Unreal Engine EULA. The clips were made with
the same tools as Elias's (see `Art/Animation`). Everything else is original.
