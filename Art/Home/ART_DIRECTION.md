# Home: art direction

**A poured-concrete flat on the 31st floor, repaired many times and looked after.** Old, not poor. Nothing is new, nothing is filthy.

- **One shape.** Everything the tower's builders supplied is the same mass-produced rounded rectangle: window, doors, screen, fridge, switches. What he brought himself (table, chairs, bottles, plant) is not.
- **One warm light against a cold city.** The lamp over the table is the only place that feels safe. Cyan and rust come only from outside. Corners are allowed to go black.
- **Colours.** Green-black painted steel, raw concrete, dark oak, walnut, bone enamel. Ochre and rust only in cloth and clay.
- **Not playdough.** No flat colour, no even shine, no even rounding. Real thickness, gaps and screws. Wear on edges, dirt in corners, wiped marks in the shine. Cloth is simulated, not sculpted.
- **If it looks like it moves, it moves.**

## Where things come from
Shapes, wear maps, print, rain, city and sounds are ours (`kit.py`, `build_home.py`, `city.py`, `make_maps.py`, `make_book.py`, `make_city_print.py`, `make_food.py`, `make_sketch.py`, `make_clock.py`, `make_sounds.py`).
Base surface scans (`fetch_surfaces.py`) and the potted plant (`fetch_plant.py`) are from Poly Haven, CC0. Names on labels, books and signs are invented.

## Rebuild
1. `python3 -I Art/Home/fetch_surfaces.py`, `python3 -I Art/Home/fetch_plant.py`, `python3 Art/Home/make_maps.py`, `python3 Art/Home/make_book.py`, `python3 Art/Home/make_city_print.py`, `python3 Art/Home/make_food.py`, `python3 Art/Home/make_sketch.py`, `python3 Art/Home/make_clock.py`, `python3 Art/Home/make_sounds.py`, then `blender -b --factory-startup -P Art/Home/city_rooms.py` and the same for `city_facade.py` (it photographs the near towers for the far ones: run it again when `city.py` changes the bays)
2. `Art/Home/build.sh` (add asset names to rebuild only those)
3. `Tools/restart.sh`, `Tools/import-home.sh`, `Tools/build-map.sh home`
