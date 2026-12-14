# Code review, 14 December 2026

Everything on `dev` that is not on `main`: the game code, the settings, and the build and import scripts. The scripts that make the characters (`Tools/Characters`) were only looked at for what they delete.

How sure each point is:
- **proven**: seen going wrong in the running game, and seen fixed
- **read**: follows from the code, not seen in the game

## Fixed

**The player**
- The chip's sweep (X) worked during the opening. Every press costs strain, and enough of it costs health, so you could die at dinner and be sent back to a checkpoint in another place. *Proven.*
- A scene that began while he was taking something or climbing was fought over his place: he was pulled 43 cm away from where the scene put him. *Proven.*
- He stayed crouched when a scene began. *Proven.*
- Closing the pause screen with E also took whatever was in front of him. The same goes for the climb button on a gamepad. *Proven for E.*
- A checkpoint reached while crouching put his feet 34 cm into the floor if he was standing when he went back to it. *Read.*
- Restarting in the middle of a takedown let him walk through that enemy from then on. *Read.*
- Dying did not stop him from finishing what he was taking, or let go of a door. *Read.*
- How dark a map is shown while he reads or a shot plays was only right in the opening. Every map now says it for itself, which the first playable area needs. *Read.*
- Skipping a scene worked with the space bar only. Now also with A on a gamepad. *Read.*

**Speed**
- Every device asked every other device for the mains switch, every frame. The answer is now remembered.
- The 17 clouds of smoke and haze of the war kept turning towards the camera while he was at home.
- The light of a shell stayed on, with its shadows, for four seconds after it had gone dark. Several overlap in the trench.
- Faces built some 200 names out of text, per face, every frame. Now once.
- The soldiers' movements, their coats, the dinner things and the weapons were read from the disk in the middle of a scene. They are loaded at the start.

**Scripts that could destroy work**
- `Tools/build-map.sh war` or `after` saved an empty map when the set had not been built in that checkout.
- `Tools/Voice/record.py` recorded all 47 lines again in any checkout but the one that made them: that costs money and replaces the voices that were picked by ear. It now stops and says so. `effects.py` had the same problem.
- Two sessions waiting to start an editor could pick the same port, and one would then import and save into the other's files. Each checkout has its own ports now, and the tools refuse an editor that belongs to another checkout.
- `Tools/play-test.sh` left the game running when it was stopped half-way, and a finished test kept its turn until the time limit.
- A second editor could start when the graphics card was already full, and then crashed at once. *Proven*: 3 GB were free next to another session's editor. It now waits for 4.5 GB.

**A build to hand out**
- The game finds most of its things by name, and a packaged build was not told to bring them: voices, sounds, the war, the years after, clothes and people would have been missing. The maps and folders are now listed in `Config/DefaultGame.ini`. A new map or a new folder that code loads from has to be added there.
  A package was made on the 14th without errors, 3.2 GB, and all 1,783 files the game loads by name are in it.
- The frost on the hideout's windows was drawn in plain grey outside the editor. *Read from the game's own log.*

`Tools/check.sh` is new. It tries the player's fixes in the running game, off-screen, in about half a minute.

## Open

- The chosen voice recordings exist in one place only, the `Saved` folder of the `tidy-llama` checkout, which git does not keep. tidy-llama is adding them to the repository.
- The buckles and other metal on Elias's outfit are drawn in plain grey outside the editor (`M_EliasSolid` lacks "used with morph targets"). Passed on to rusty-crane.
- The line and the dot of a shot would not show in a finished build. clever-lemur has already replaced them, to come with the next push.
- Maps and meshes are rebuilt from files in `Saved`. If those are older than what is on `dev`, running the import puts the old version back without a word. Run the set's own build in Blender first.
- Places that are not shown are hidden, but their doors, lamps and loose things are still updated every frame. Cheap one by one. Worth switching off when there are more places.
- Nobody measured what the speed fixes gain: the card was shared all day. The trench is the place to look.
- How far a bath or sink has filled is not put back by a checkpoint.
