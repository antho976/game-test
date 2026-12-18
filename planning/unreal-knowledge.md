# Everything we learned about Unreal in the test game

Written 15 December 2026 by the session `tidy-llama` for `coral-yak`, at the user's request. Unreal 5.9 on Linux, RTX 4070 with 12 GB, 30 GB of memory, agents build, the user directs.
All paths start at `ROOT = /home/anthony/dev3/game-test/.relay/worktrees/tidy-llama`.

**How sure a line is:** *proven* = seen wrong and seen fixed in the running game. *measured* = a number from the game or a clip. *built* = compiles, nobody has seen it yet. *reported* = another session says so, not checked here. *guess* = nobody checked.

**Private:** the Relay repository is public. The user's rule: nothing of the game goes there (story, names, files, pictures). Carry over the lesson, not the example.

## 1. The short version
1. **Animation is the weakest part, by far.** Places and faces are good. The user calls the environments "incredible". Bodies were called "stiff and awkward" again and again.
2. **Most stiffness was made by us, not by the motion model.** 21 of 26 clips got stiller through our corrections (measured).
3. **Check in the running game, in the real scene, in every frame.** Checks of the clip alone passed things that were wrong on screen.
4. **Stills hide movement faults.** The user found the bounce at cuts, the locked shoulders and the thumb through the book. We had reported that film as good.
5. **Numbers find causes, eyes find that something is wrong.** Both are needed. Neither says "it looks alive".

## 2. Animation
### How it works here
A text-to-motion model (NVIDIA Kimodo, `~/tools/kimodo`) acts a sentence. We keep one try of about ten, correct a little, write the bone tracks straight into an AnimSequence by Python, and a C++ anim instance plays them. No Anim Blueprint graphs.
No motion capture. The user counts filming anybody, by webcam, phone or video-to-motion, as motion capture: do not suggest it. Ready-made recorded clips (Epic, Fab) are an open question to the user; Epic's are already used for rifle, pistol, vault, punch and sneaking.

### What made it better
- **Motion first.** Let the model act the whole move and correct only around a touch. Typed-in arm poses were called "the worse I've ever seen".
- **One long performance per person per scene**, grown part by part: a dozen tries per sentence that go on from where the last one ended, the best few go on. `Art/Animation/dinner.py`.
- **Parts of 4 to 5 s with one small act each.** "Listens calmly" for 8 s froze 43% of the joints. A take the user liked had about 25% still, never more than 1 s at a stretch.
- **Few demands:** fewer than 20 fixed frames of each kind, short sentences.
- **Corrections under 15 cm.** More bends the elbow badly. Move the thing to the hand instead.
- **Resting hands:** the heel carries the weight, wrist joint 3 to 3.5 cm over the wood, fingers together, no two hands alike. Lowering until the first finger touches makes a spider.
- **Leave out what is hard and does not matter.** Nobody is seen eating any more: the user's idea, and better than any cutlery.

### What went wrong, and the cause
| Seen | Cause | State |
|---|---|---|
| One man much stiffer than the others | Two pieces of code turned the same head: one pulled it to the front at speed 6, the other to the speaker at speed 3. It got a third of the way | built |
| Shoulders locked | Only the head followed a look. Now the chest takes about a third of it, later than the head, the collarbones follow the hands, and two-bone IK keeps the hands in place | measured: his shoulders travel about 40% more in 2 s. Not judged by the user |
| A bounce at every cut | The face light changed one frame before the cut, and heads started turning at full speed. Now the light changes on the cut, the look starts 0.7 s earlier and is eased (critically damped) | in the last recording, **bounce not confirmed gone**. There is no measurement from before the easing to compare with, and the new shoulder movement made the hardest head start after a cut somewhat harder for all three |
| Hands hang over the table | Bodies stood 2.6, 1.0 and 0.5 cm higher than the clips were made for | written, not compiled |
| Hands through a book | The book was put between two half-closed hands. Now wrists are fixed to its edges, fingers flat under it, thumb on top, and the game places it by the same numbers | clip made and measured, not imported, game code not compiled |
| Walks on after the key is let go | Root motion in clips fought the movement code. Only the movement code may move a character | proven |
| Guns 90 degrees wrong, rifles backwards | Judged from far away. Photograph held things from the side, close up | proven |
| Things lag a frame behind the hand | Attach after the pose is known | proven |
| Body 24 cm too long after import | `retarget_source_asset` was not set | proven |
| Blows miss | Direction was read at the hit, after he had turned. Store it at the press | proven |

### Still unsolved
- The model gives **no fingers**. Ours are a few numbers per hand.
- Voice, face and body are made apart, so gestures do not land on words.
- Moves are mixed by a cross-fade of 0.1 to 0.25 s. No carrying on, no shift of weight.
- Clothes change folds with elbows and knees, but do not swing.
- The model loses the floor about 15 m from its start, and knows nothing about things in hands.

## 3. Faces, cameras, light
- **Uncanny faces were brows and lids, not the mouth** (measured). The speech-to-face tool holds the brows up for a whole line (average 0.98 of 1 in one) and tilts the head 5 to 8 degrees until it ends. Take out the line's average, keep the movement, lower wide mouths by up to 30%. A smile needs cheeks and lower lids. `Source/GameTest/GTFace.cpp`.
- **A livelier body makes the same face look worse.** Improve face, eyes and body together.
- **Announce every cut** to the camera manager, or the first frame smears. Start the new clip without a blend, LODSync on hair and body.
- **A light for one shot changes exactly on the cut.** Earlier darkens the last frame, later flashes in the next.
- **Lights without shadows shine through heads.** Skin near a warm lamp runs out of red and looks like wax: 0.5 to 0.7 stops darker.
- **Place things from the top of the table**, never from a person's feet: capsules stand off the floor, and bottles then float.
- **Glass that is held or filmed** needs `output_translucent_velocity`.
- Director in C++ with a shot table: text that an agent can read, compare and repair, timed by the voice files.

## 4. Building, importing, running
- **A build from an agent's shell can hang for ever at linking.** Claude Code's checked `rm` spins inside Unreal's build sandbox. Use `-NoUBA` and a time limit. It cost 16 minutes once and a stuck push of 11 another time.
- Only `Result: Succeeded` counts. Filming after a failed build films the old version.
- Never join build and push with `;`. Use `&&`.
- Meshes came in empty because of faces with many corners: make triangles in the export.
- Grey checkerboard in a package: save the material's usage flags. Maps and folders loaded by name go into `Config/DefaultGame.ini`.
- Sounds loaded by name were collected while playing and crashed the game: keep a hard reference.
- Streamed actors may be used before their `BeginPlay`: remember the call.
- Record with `-usefixedtimestep`, not `-benchmark`, or sound drifts.
- New trigger volumes ignore every channel but `ECC_Pawn`. `OverlapOnlyPawn` still blocked shots and climbing.
- Two engines at once filled the card and crashed. One takes 8 to 10 GB of memory and up to 6.7 GB of the card. `/tmp` is memory.
- `r.AllowOcclusionQueries=0`: the machine ran out of memory both times.

## 5. Picture and speed
- 1440p at about 35 to 50 fps, up to 6.7 GB on the card, resolution moving between 60 and 100% (measured 14 December; the editor's `-game` mode is not a final number).
- Hair costs up to 16 ms when a head fills the picture.
- **Tried, did not help here:** MegaLights (the lamps lost their light), hardware ray tracing (nearly the same picture).
- Not tried: DLSS (the Unreal plugin is Windows only), neural textures, path tracing. Details: `planning/graphics-tech.md`.
- Places are modelled in Blender by script, and the user wants to keep it that way. Small, very polished, everything can be touched.
- Clothes are simulated in the game's own poses, then baked. Judge neck, cuffs and zip at full size.

## 6. Tools
### Ours, worth copying as ideas
| File | Does |
|---|---|
| `Art/Animation/dinner.py` | Long performances, hands on table, hands on a book, checks every finger against every thing |
| `Art/Animation/seen.py` with `gt.PoseLog=1` | Every joint of everybody in every frame of the running game. Found more than any check of a clip |
| `Art/Animation/used.py` | How much of a clip is really acted |
| `Art/Animation/rig.py`, `acting.py`, `soma.py` | Body as numbers, moving a wrist without breaking the elbow, bridge to the model |
| `Tools/check.sh`, `play-test.sh`, `area-test.sh` | Tries old faults again, robot players with real key presses |
| `Saved/Scratch/op/film.sh`, `voice_film.py` | Films a scene off-screen, puts the voices on it. Not in git |

### In the plugin (`.claude/skills/unreal-*`, 16 skills, about 127,000 words)
Best for this: `unreal-animation` (`judging-motion.md`, `acting-with-models.md`, `holding-and-contacts.md`, `scripts/motion_check.py`), `unreal-cinematics` (`scripts/cutcheck.py`), `unreal-pipeline` (`film-and-test.md`, `engine-tools.md`), `unreal-gameplay` (`scripts/fight_sim.py`).

### New, from `jade-urchin` (*reported*, on RelayV4 `origin/dev` 8b1439102, needs a rebuild and restart of Relay)
- `ue_film`: films the running game off-screen with sound, a still per shot, every joint per frame, and lists freezes, jumps, and hands or feet passing through things.
- `film_look.py` reads the spot a person marked. `face_check.py` reads a face and has never met a real one.
- `ue_editor_launch {"offscreen":true}`, `ue_build` with -NoUBA and a working time limit, `ue_asset_audit` for assets older than their source.
- Live tools failed on 5.9 because the engine takes Python with ".py" in a comment for a file name. Fixed there.
- Left out with the user's agreement: motion_take, a deliver tool, before/after for all clips, a model that watches video.

### What would make the biggest difference
1. **Seeing movement.** A film tool that measures the real scene, plus the user's click on a body giving joint, clip and frame.
2. **Takes as one call:** sentence in, three good tries out, shown side by side on the real character, the user's choice and reason kept.
3. **Words with times** from a voice file, so that gestures, nods and cuts land on them.
4. **Fingers**, from anywhere.
5. **A rough cut first:** quick voices and grey figures before anything is acted.
6. **One script** that lines, moods, hands and cuts are all read from.
7. **A model that takes video and sound** as a second pair of eyes. Try it on films whose faults we know. Sending a film to another company is the user's decision, and it is still open.

**A ready test:** the dinner film of 15 December, `Saved/Film/dinner.mp4` (70 s, the version the user watched). Known faults: stiff shoulders, worst on the man; a bounce at cuts; hands over the table; a thumb through the book. A tool that finds these by itself can be trusted.

All wishes with reasons, and the tests taken from what went wrong: `planning/relay-ideas.md`.

## 7. What the user wants
- Movement judged by feel: key release, frames in between, hands close up, before anybody says done.
- Plain talk between people. Let actions speak.
- Never a window on their desktop, never sound on their speakers, nothing heavy while they play.
- **The real game:** first person, shooting like Destiny, as hard as Remnant, story told like a souls game, fewer cutscenes. Hands, arms and gun at 40 cm from the camera, and bosses seen from the front, matter most there. The player's own full body matters less. Open: alone or co-op.
- A practice fight comes first (`planning/combat-practice.md`): first person, one gun, one dodge, one boss. The boss is the animation test. The plugin has almost nothing yet on protected dodge frames, stamina, announced attacks and first-person arms.

## 8. Read next
1. `CLAUDE.md`: every trap, marked Fixed, Rule or Open
2. `planning/relay-ideas.md`
3. `planning/combat-practice.md`, `planning/graphics-tech.md`, `planning/code-review-2026-12-14.md`
4. `Source/GameTest/GTAnimInstance.cpp` (blending, looks, shoulders), `GTScene.cpp` (shots, scene), `GTFace.cpp`

Eight commits and the changes of today are only in this worktree, not on `origin/dev` yet. Read them here, not from GitHub.
