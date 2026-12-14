# The first playable area

A blocked street at first light, three years after the opening. He goes through a looted chemist's and its back rooms, crosses a yard and leaves through a passage to the metro. A dark alley beside the shop is the quiet way to the same rooms.

Three lamps still work and show the way: the green cross over the chemist's, the yellow mast in the yard, the metro sign.

## Where things are
- `layout.py`: the plan in metres. Walls, cover, doors, play points and dark places all come from it. Change it here first.
- `area1_ground.py`, `area1_shell.py`, `area1_yard.py`, `area1_props.py`, `area1_dress.py`, `area1_lights.py`: the models, and where they stand.
- `Tools/Editor/build_area1_map.py` and `area1_light.py`: the map, its light, rain, mist and sounds.

## Making it again
1. `Art/Area1/build.sh` makes the models, `Art/Area1/build.sh room` the list of what stands where.
2. `Tools/import-area1.sh materials changed` brings what is new into the open headless editor. `textures` brings the pictures.
3. `Tools/build-map.sh area1` builds the map. Enemies, loot and checkpoints carry the tag "Play" and stay. A second argument tries things: `"TUNE = {'sun': 5}"`, or `"GREY = 1"` for the plan in plain boxes.

## Checking it
- `Art/Area1/shots.py start shop yard` takes pictures from the running game into `Saved/Area1Shots`.
- `Art/Area1/walk.py` walks the real body along both ways and names places that cannot be reached.
- `Art/Area1/speed.sh start yard` measures frames a second at 1440p, hidden, with both engine turns taken.

## From elsewhere
- Surfaces from Poly Haven (polyhaven.com), all CC0, no credit needed: cobblestone_floor_08, worn_brick_wall, painted_worn_brick, peeling_painted_wall, long_white_tiles, worn_tile_floor, worn_mossy_plasterwall, rusty_painted_metal. `fetch_surfaces.py` gets them again.
- Houses, cars, lamps and rubble are the opening's own (`Art/Street`, `Art/Hide`). All brands and posters are invented (`make_labels.py`).
- Seven sounds of the place were made with ElevenLabs: `Tools/Voice/area1_place.py`.
