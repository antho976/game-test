# Cradle: notes for every session

Third-person action horror in Unreal 5.9 on Linux, game code in C++ (Blueprints only put the characters together). The user directs, agents build. It is a learning
project; a real game comes after. Target: the most real picture that holds 30 fps at 1440p on a 12 GB RTX 4070.

Everything below went wrong at least once. **Fixed** means the fix is in the repo, **Rule** means only you can prevent it,
**Open** means nobody has solved it. Add a line when something new costs you more than ten minutes, and change a line when it gets solved.

## Always
- Never open a window on the user's desktop and never play sound on their speakers. Use the off-screen tools below.
- When the user plays, nothing heavy runs: no engine, build, import or packaging.
- Work on `origin/dev`, one commit per one or two features, rebase, then push to `dev`.
- Say what you tested and what you did not. "Compiles" is not "works", and a still picture is not a test of movement.

## Tools
| | |
|---|---|
| `Tools/build.sh` | Compile. Editor and game of this checkout closed. Only `Result: Succeeded` counts |
| `Tools/restart.sh`, `Tools/stop-editor.sh` | Off-screen editor, up and down. `python3 Tools/ue.py file.py` runs a script in it |
| `Tools/check.sh` | Tries in the running game what broke before. Half a minute |
| `Tools/play-test.sh 1 900` | A robot plays the opening with real key presses |
| `Tools/area-test.sh [quiet] 600` | The same robot plays the first area, fighting or sneaking, and says where it died, what stopped a shot and who stood still |
| `Tools/engine-slot.sh command` | Waits for room on the machine. Every engine start goes through it |
| `Tools/play.sh home`, `test` or `area` | For the user: opens a real window. Not for agents |
| `gt.Scene=3`, `gt.Film=1`, `gt.Robot=1` | Start at a scene, film it, play it by robot (with `-dpcvars=`) |
| `Art/Animation/used.py` | Says which acted clips are really typed-in poses |

## Animation: the weakest part
The user's words: "the worse I've ever seen", "his hands form almost a triangle", "still look stiff and awkward". No motion
capture, and filming anyone with a camera counts as motion capture: don't suggest it again.

How it works: a text-to-motion model (Kimodo, `~/tools/kimodo`) acts a sentence. `Art/Animation/takes.py` has the sentences,
`acted.py` the kept tries and their corrections, `acting.py` the tools, `GTAnimInstance.cpp` plays them.

**Why it still looks stiff (measured 14 December 2026)**
- **The raw takes are livelier than our finished clips.** 21 of 26 got stiller by our corrections: `DinnerListen` went from 34% of its joints at rest to 91%.
  Compare every clip with its raw take (`motion_check.py` in the Unreal plugin's `unreal-animation` skill) before keeping a correction.
- **Open.** 23 of 40 clips are stiff by `used.py`. `DinnerListen` is 6 s made from 0.2 s of acting, played forwards and then
  backwards, with head, back and hands typed in on top. The whole dinner, the knife, the cooking and the pounding are like that.
  It was reported as "motion first" and it was not.
- **Open.** The same clip is used again and again: one talking gesture plays on all 18 longer lines of the dinner, whatever is said.
- **Open.** Body, voice and face are made apart, so a gesture does not land on a word.
- **Open.** The model gives no fingers. Ours open and close by three numbers per hand.
- **Open.** Moves are mixed by a plain cross-fade of 0.1 to 0.25 s. Nothing carries on swinging, and no weight shifts in between.
- **Open.** Heads turn towards a speaker by a formula, and the shoulders don't follow.
- **Open.** The clothes only change folds with the bend of elbows and knees. They don't swing.
- **Open.** We judge movement from still pictures, because Claude can't watch video. That is why stiff clips pass.

**Rules**
- Use the take as it was acted. No playing backwards, no stretching beyond about a fifth, no typed-in head, back or hands over a whole clip.
  If a take is wrong, change the sentence and make more takes. `used.py` has to say `ok`.
- A correction lasts only around a touch, and moves the hand less than 15 cm. More bends the elbow badly. Put the thing where the hand goes instead.
- One long performance per person per scene, not small clips put together. The model does 10 s per sentence and can go on from one to the next.
- Calm is not still. "Listens calmly" for 8 s freezes the model. Write parts of 4 to 5 s with one small act each ("nods slowly and smiles a little").
- Give the model few demands: fewer than 20 fixed frames of each kind, and short sentences. Too many, and it ignores them or twists.
- Film every clip in its own scene, with the real camera, before calling it done. Look at the frames in between, at key release, and at hands close up.
- It loses the floor about 15 m from its start: short clips for runs. "Walk" over 200 cm/s turns into a half jog.
- It knows nothing about things in hands. Rifle, pistol, vault, punch and sneaking use Epic's recorded clips.
- Don't straighten his back with a fixed amount everywhere: it gave him a hunch at the window, which the user dislikes.

**Fixed, don't undo**
- Root motion in clips fought the controls: he kept walking after the key was let go. Only the movement code moves a character (`GTAnimInstance`).
- Guns pointed 90° left, rifles backwards. Photograph held things from the side.
- Things floated in front of the hand or lagged a frame. `TakeInHand` ties them to the hand after the pose is known.
- The 1.2 motion model reports three contacts per foot, the code read two, so the right foot could be planted at the left one's steps (fixed: `words.feet`). Clips made before 15 December 2026 keep it until made again. Measured slide of the right foot per step: `WalkSteady_0` 47 cm, `Brisk_0` 23, `CrewWalk_3` 9; `CrewWalk_4`, `CrewWalk_7`, `Stroll_0`, `TrenchRun_0` are fine (under 4). Others not measured.
- Clips imported 24 cm too long in the body: set `retarget_source_asset`.
- A new import rewrites clips nobody changed: `git checkout` those before committing.

## Filming and scenes
- **Rule.** Film only after a build that succeeded. A failed build films the old version and looks like your fix did nothing.
- **Rule.** Look at full-size pictures of faces, hands, necks and cuffs. On small contact sheets a bottle with a floating cap passed as fine.
- **Rule.** Lights without shadows shine through heads and turn hair white. `Fill()` reaches 1.5 m, so put it within a metre of the face.
- **Fixed.** Hair and pose flickered on the first frame after a cut: the cut is announced to the camera, and hair has a LODSync.
- **Fixed.** Streamed places were silent and dead because their actors never got `BeginPlay`. Scenes that call `Act` before it are remembered.
- **Fixed.** Sounds loaded by name were thrown away while playing and crashed the game. `GTKeep` holds them.
- **Fixed.** Sound drifted from the picture. Record with `-usefixedtimestep`, not `-benchmark`.
- **Fixed.** The locket's light went out before the cut. A light made for one shot goes out exactly on the cut: earlier gives dark frames, one frame later flashes in the next shot. Look at the two frames on each side of every cut (`LocketCut`).
- **Fixed.** Glass faded as soon as the camera moved, and a bottle was only a cap over a label. See-through materials on things that are held or filmed need `output_translucent_velocity`.
- **Rule.** Skin close to a warm lamp runs out of red and looks like wax. Close-ups at dinner are 0.5 to 0.7 stops darker than the room (`FShot::Stops`).
- **Open.** White specks on the crew's coats, and white glints in Maria's parting. Twelve settings tried, none of them is the cause.

- **Fixed, don't undo.** Faces looked uncanny: the speech tool holds brows and lids up for a whole line, tilts the head until it ends, bares both rows of teeth and smiles without the eyes. `GTFace.cpp` corrects all four (`gt.Face=0` shows the old way).
- **Fixed.** Things on the table floated 2 cm: they were placed from Elias's feet, and he sits 2 cm off the floor. Place things on the table top (`OnTop`).
- **Rule.** Nobody is seen eating: cutlery in hands is hard and adds nothing. The user's idea: food just served, dark for a moment, empty bowls.

## Building, importing, packaging
- **Rule.** New C++ names clash with members or with other files (`Turn`, `Now`, `Shoulder`, `Speed`). It broke the build again and again. Pick longer names.
- **Rule.** Never join build and push with `;`. A commit that did not compile went out that way. Use `&&`.
- **Rule.** Big sources are not in git: `Saved/Clothes`, `Saved/AnimFbx`, `Saved/HomeFbx`. Importing from an old `Saved` puts old versions back without a word.
- **Fixed.** Meshes came in empty because of faces with many corners: the export makes triangles first.
- **Fixed.** Grey checkerboard in a package: a material needs its usage flags saved. New maps and folders loaded by name go into `Config/DefaultGame.ini`.
- **Fixed.** Empty navmesh, or maps saved empty: use `Tools/build-map.sh`, which stops play and waits.
- `Tools/ue.py` shows only the last expression: end scripts with one, not with `print`.
- Push refused with GH008: `git lfs push origin <branch>` first.

## Fights and the first area
- **Fixed, don't undo.** The invisible boxes for checkpoints and darkness stopped bullets and climbing: shots at someone in plain view did nothing. A new volume has to ignore every channel but `ECC_Pawn`; Unreal's `OverlapOnlyPawn` does not.
- **Fixed, don't undo.** Blows missed whoever he backed away from, because he turned to where he walked before they landed. He faces what he strikes at (`SwingWay`).
- **Fixed, don't undo.** Closed doors cut the walkable ground and open ones caught people against the wall. Doors don't count for it, and an open one gives way to whoever walks into it.
- **Rule.** After `Tools/build-map.sh area1` run `Tools/build-map.sh area1-play`: enemies, loot, checkpoints and the gate's bar are put in by the second one.
- **Rule.** When the robot dies a lot, read what it says before changing numbers. Three of four causes were faults, not balance.

## One machine, many sessions
30 GB of memory and 12 GB on the card for everyone. An engine takes 8 to 10 GB and up to 6.7 GB of the card.
- **Fixed.** Two engines ran the card full and crashed each other: `engine-slot.sh` lets two run only when both fit.
- **Rule.** `/tmp` is memory. 10 GB of film frames there got sessions killed. Big files go in `Saved/`.
- **Rule.** Never set `r.AllowOcclusionQueries=0`. Both times the machine ran out of memory.
- **Rule.** Stop only what you started, by its id. No `pkill -f`, and no `pgrep -f` in a waiting loop: it finds itself and waits forever.
- **Rule.** Relay mail does not wake a sleeping session. Use SendMessage. A session can't pass on the user's yes to another.
- **Rule.** Character models and `Tools/Characters` belong to whoever claimed them. Ask first.
- **Rule.** Don't go around a guardrail. Change the plan or use `guardrail.request`.
- The shell is zsh: quote globs, and it doesn't split words in a variable. Python starts Blender without scipy.

## Notes for Relay and the plugin
- **Rule.** The user plans a rewrite of Relay. Whatever gets in your way in Relay, its tools or the Unreal plugin goes into `planning/relay-ideas.md` ("Notes for the rewrite") right when you notice it.

## Writing, voices, look
- Plain talk between people. No lines written to sound good, no jokes of today. Let actions speak.
- Voices: ElevenLabs v4, only voices tuned for v4, one mood per take, plain gain. Picked by ear by the user: never record over them. Nobody here can hear, so write down words and loudness and let the user judge.
- The key is in `.env`. Never open, print or commit it.
- Clothes have to be as good as the faces, without clipping. No red cross, no real company names.

## The fights are a test
- **Rule.** The user will replace the whole gameplay layer (14 December 2026, after playing the first area). Don't balance or polish it; fix only what blocks testing.

## Don't report as done
- A movement seen only in stills, a fix seen only in the code, or speed measured only in the editor's `-game` mode. Say which of these it is.
