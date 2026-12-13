# Elias Kane, the player character

In game: `/Game/Characters/Elias/BP_Elias`. Stage for looking at him: `/Game/Characters/Elias/Lookdev/L_EliasLookdev`.

## What it is
- Face, body, hair: MetaHuman, blended from three presets. Built by `Tools/Characters/elias_character.py` and `elias_build.py`.
- Clothes, boots, chip, ring: made here in Blender with cloth simulation. No packs, nothing bought.
- Body skin under the clothes is removed (`Outfit/SKM_Elias_Hands`), so it cannot show through.
- The clothes are one mesh in a component named `Torso`. Keep that name: MetaHuman uses it to link clothes to the body's pose.
- `Wetness` (0 to 1) on the `MI_Elias_*` materials darkens the cloth and makes it shine, for rain.
- The boot soles go 2.6 cm below the feet: raise the mesh by that much in the pawn.

## Rebuilding the clothes
Set `ELIAS_WORK` to an empty folder that has `fbx`, `b`, `shots` and `tex` in it.
1. In the editor: `Tools/Characters/elias_export_body.py`
2. `blender -b --python Art/Characters/Elias/<n>_*.py` for 0 to 6, in order
3. `python Art/Characters/Elias/7_paint.py` (needs numpy, scipy, pillow)
4. In the editor: `elias_outfit.py`, `elias_dress.py`, then `elias_retarget.py` for animations

`elias_retarget.py` needs the mannequin animations and the MoverExamples plugin (crouch and vault).

## Project settings he needs
Plugins: MetaHumanCharacter, MetaHumanSDK, HairStrands.
`r.SkinCache.CompileShaders=True`, `r.GPUSkin.Support16BitBoneIndex=True`, `r.GPUSkin.UnlimitedBoneInfluences=True`,
`SkeletalMesh.UseExperimentalChunking=1`, `r.VirtualTextures=True`.

## Licence
MetaHuman content and the three fabric textures from the MetaHuman plugin: Epic Games, Unreal Engine EULA. Everything else is original.
