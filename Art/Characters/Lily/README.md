# Lily Kane, Elias and Mara's grown daughter

In game: `/Game/Characters/Lily/BP_Lily`. She is 27, draws for a living, and has no chip.

## What it is
- Face, body and hair: MetaHuman, an adult blended from five presets. One is shared with Elias and three with Mara, so she looks related to both. Built by `Tools/Characters/lily_character.py` and `lily_build.py`.
- A loose sweatshirt with paint and graphite on it, faded jeans and thick wool socks: made here in Blender with cloth simulation.
- Skin under the clothes is removed (`Outfit/SKM_Lily_Hands`), so it cannot show through.
- The clothes are one mesh in a component named `Torso`. Keep that name: MetaHuman uses it to link clothes to the body's pose.

## Rebuilding
1. In the editor: `lily_character.py`, `lily_build.py` (needs an Epic sign-in), `groom_textures.py`
2. Set `ELIAS_WORK` to an empty folder that has `fbx`, `b`, `shots` and `tex` in it, and export her body and face to `fbx` as `elias_export_body.py` does for Elias
3. `blender -b --python Art/Characters/Lily/<n>_*.py` for 1 to 3, in order, then `python Art/Characters/Lily/4_paint.py`
4. In the editor: `lily_outfit.py` (put the work folder in place of `__WORK__`), then `lily_dress.py`

The scripts share their tools with `Art/Characters/Mara` and `Art/Characters/Elias`. Bake and paint again after every run of `2_game.py`.

## Known flaws
- When she sits, small dark marks show just above the sweatshirt hem. They are shadows the folds cast on themselves, not holes.

## Licence
MetaHuman content and the fabric textures from the MetaHuman plugin: Epic Games, Unreal Engine EULA. Everything else is original.
