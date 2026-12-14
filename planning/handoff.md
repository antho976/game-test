# Handoff, 14 December 2026

For whoever works on `dev` next. The session that wrote this stopped pushing at 2:30.

## How it stands
- The whole opening plays from start to end: war, dinner, nine o'clock, three years later, the street, the trench, the dugout, the gate. A robot play-through finishes it without errors.
- 1440p holds about 35 to 50 frames a second on the 12 GB card, using up to 6.7 GB of it. Resolution moves between 60 and 100 % to keep 30 (`r.DynamicRes.*` in `Config/DefaultEngine.ini`).
- Esc, P or Start pauses, with look speed and quit. P and the menu keys were tested in the editor; Esc was not, because the editor takes it.
- Clothes are simulated once and baked (`Tools/Clothes`). Sounds and movements load at the start and stay loaded (`GTKeep`).

## Testing safely
- Never open a window on the desktop and never play sound. `Tools/editor-headless.sh` runs the editor off-screen, `Tools/stop-editor.sh` stops it, `Tools/play.py` presses keys and takes pictures.
- Run one game or editor at a time. The machine has 30 GB of memory and a game takes 8 to 10. `/tmp` is memory too, so keep big files in `Saved/`.
- `Tools/build.sh` only with the editor stopped. Read its output: it must say `Result: Succeeded`.
- Useful switches: `-dpcvars=gt.Scene=3` starts at a scene (the list is in `GTScene.cpp`), `gt.Film=1` plays by itself, `gt.Robot=1` plays with key presses, `-nolimit` lifts the 60 frames limit for measuring.
- Do not set `r.AllowOcclusionQueries=0`. The machine ran out of memory both times it was on.

## Tried, did not help
- MegaLights: the lamps lose their light. Hardware ray tracing: the picture is nearly the same.
- For the trench stalls: more buffered occlusion queries, HZB occlusion, cheaper skin, a bigger texture pool.

## Open
- The trench shows a few stalls of 0.2 to 0.4 s on the white flash, but only measured off-screen. There the card needs 27 ms a frame while the processor hands over one every 17 ms, with no window to hold it back, so a queue fills and empties at once. A real window should prevent that: check it there first.
- Hair lighting costs up to 16 ms when a head fills the picture. Dynamic resolution hides most of it.
- The dugout's locket is black on its first frame.
- Maria's hair has white glints along the parting when light comes from behind. Hair bias, step size, sky light and shadow samples do not change it; it is in the hair itself.
- Nothing is saved between sessions yet, and quitting says so.
- The test room has nearly no bounced light, so folds look black there. The real rooms are fine.

## Leave alone
- Character models and `Tools/Characters` belong to another session (`rusty-crane`).
- Maria's voice, the v4 voice settings and the script in `opening-script-2.md` were picked by the director.
