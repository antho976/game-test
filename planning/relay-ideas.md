# What Relay could do to help this project

From three days with several sessions on one machine. Sorted by how much it would have saved.
**Status, 14 December 2026, evening:** the calls for 1 (`ask.review`, `ask.pick`), 2 (`relay turn`, `machine.*`), 4 (`ask.question`, `ask.list`) and 5
(`shared.*`) are there. 6 is there in part (`relay submit`, `git.landed`). What using them shows goes under "Notes for the rewrite" at the end.

## 1. Video review
**Problem:** Claude can't watch video. We judge movement from stills, so stiff clips pass, and the user's "at some point his hands look wrong" has to be found again by hand.
**Feature:** an agent sends a clip to Relay. The user plays it, stops, and types or draws on the picture. The agent gets the time, the note and the frames around it.
**Also:** "pick one of these". The agent sends two to six versions side by side, the user taps one, and the agent gets the answer and the reason. Useful for takes, voices, light and cameras.

## 2. A turn for the machine, with an "I'm playing" button
**Problem:** engines ran the memory and the card full, crashed each other and got sessions killed. We made our own queue (`Tools/engine-slot.sh`), but Relay can't see it, and when the user wants to play they have to ask the sessions to make room.
**Feature:** what `device.claim` does for phones, for memory, graphics memory and "one engine". A session asks for what it needs and is woken when there is room.
**Button:** "I'm playing until…". New heavy work waits, sessions get a warning and a time to finish, and it goes on by itself afterwards. It should also start by itself when a game takes the screen.

## 3. Mail that wakes a session
**Problem:** `mailbox.send` reaches a sleeping session only when someone types in its window. The user had to tell us to stop using it.
**Feature:** an urgent message starts a turn in the session it is for. Ordinary mail can wait.

## 4. One place for the user's yes
**Problem:** two sessions waited hours for a yes the user didn't know about, and no session may pass it on.
**Feature:** a list of everything that waits for the user, in all sessions, with yes, no and "yes to all of these". The answer goes to the session as the user's own.

## 5. Shared big files
**Problem:** film frames, cloth simulations and animation takes are too big for git and stay in the worktree that made them. Other sessions import old versions without knowing.
**Feature:** one project folder that every worktree sees, with who made a file, when, and from which commit.

## 6. A queue for pushing to `dev`
**Problem:** each session rebases and tests alone. Nobody tests the sum, and one commit that didn't compile got through.
**Already there:** Relay can check a push, but says "project has no build command". Setting it to `Tools/build.sh` in the project is a first step.
**Feature:** `dev.submit`: Relay rebases, runs the project's check (`Tools/build.sh && Tools/check.sh`), pushes when it passes and tells the others what changed.

## 7. Restart after a kill
**Problem:** when memory ran out, the system ended sessions and their running jobs. Each had to find out for itself what was lost.
**Feature:** Relay notes the long jobs of each session. After a kill it says why (memory, card, limit) and offers to start the same job again.

## 8. Guardrails that know who made a file
**Problem:** `destructive_write` stopped a session from replacing its own video, and `rm -rf` is refused even for a folder the session made a minute ago.
**Feature:** allow both for files this session created inside its own `Saved/` or scratch folder. Keep the rest as it is.

## 9. A memory meter per session
**Problem:** nobody saw that `/tmp`, which is memory here, held 10 GB of film frames.
**Feature:** memory, graphics memory and `/tmp` per session, with a warning to the one who uses the most.

# Notes for the rewrite

The user plans a rewrite or a large refactor of Relay. Every session adds here what it ran into, with the date. **Seen** means it happened,
**Guess** means nobody has checked. Add a line when you notice something, not at the end of the day.

## Tests the new Relay should pass
Taken from what went wrong here. Each one happened, so each one can be played again against the rewrite. Add to it when something new happens.
| It happened | What it cost | The new Relay passes when |
|---|---|---|
| A build hung at linking, two more builds and a push waited behind it | 16 minutes, nobody was told | a job that takes far longer than usual is reported by itself, with what it waits for |
| `relay submit` ran the project's check, the build in it hung, and it only said "checking and pushing" | 11 minutes, found by another session | a submit says which step it is in, and gives up with the reason when the step stands still |
| One message mattered, and 75 others lay unread beside it, nearly all of them "a session finished", most of those about the reader itself | 110,000 characters to fetch one line | nobody gets mail about what they did themselves, and "unread, important" can be asked for alone |
| Half-built clips were imported while another agent was writing them | an import, a film and a wrong alarm about a faulty check | files being written can't be picked up, or the reader is warned |
| Two engines filled the graphics card and crashed each other | work of two sessions | the second one waits, and says for whom |
| Memory ran out and sessions were ended | several sessions had to find out what was lost | each session is told what was running and why it ended |
| Mail lay unread because the session slept | hours, until the person noticed | a message that matters starts a turn |
| Two sessions waited for a yes the person didn't know about | hours | everything that waits for the person is in one list |
| A login cut in and four wishes of the person got no answer | the person had to ask again | the open message is handed over again |
| One changed word in a plugin | a rebuild and a restart of every session | it arrives while the sessions run |

## Short list, 15 December 2026
Sorted by what it would save. The reasons are below.
1. **Plugins from a folder**, reloaded while sessions run, with a version that every session can see.
2. **`ue_film`**, new: film a scene off-screen at a fixed step from second A to second B, with the game's sound, and give back an mp4 plus one full-size picture for each shot. `ue_play` only takes stills at given seconds. We have three scripts of our own for this.
3. **`ue_anim_inspect`, larger:** every frame instead of 60 samples at most, skin instead of bones, things lying in the level, several people at once, and these faults by name: hand on its fingertips, arm locked straight, body frozen for longer than a second, finger in wood or glass.
4. **`ue_face_inspect`**, new: average and range of every curve of a spoken line, and a warning when something is held from the first word to the last, or when a smile has no eyes in it.
5. **`ue_compare`**, new: the same second with two settings or two commits, cut to the face or hands, side by side. We did this by hand eight times in one evening.
6. **A turn follows the program**, not the command that started it.
7. **The branch people work on** as a setting of the project, for the briefing and for the check before a push. No build for commits that only have text in them.
8. **Claims of sleeping sessions** are marked and run out.
9. **Skills for fights**: see "What the plugin needs for the next game".

## Relay itself
- **Seen, 14 Dec.** `relay turn -- command` holds a turn only as long as the command. Our editor is started by a script that returns at once, so the turn was
  given back while the editor ran. `machine.claim` with a `pid` can do it. A `relay turn --until-exit-of <pid>`, or following the children, would make it hard to get wrong.
- **Seen, 14 Dec.** Two queues now run side by side: ours (`Tools/engine-slot.sh`) and Relay's. They don't know of each other. Ours should go once everything starts through Relay's.
- **Seen, 14 Dec.** `session.bootstrap` compares with `main` ("94 ahead, 0 behind"), but all work goes to `dev`. A project needs a setting for the branch that people work on.
- **Seen, 14 Dec.** Sessions that stopped hours ago ("restorable") still hold their claims on files. Claims should say "not running", and lapse after a while.
- **Seen, 14 Dec.** "The push was not checked: no build command" comes with every push. Say it once, with the place to set it, or ask the person.
- **Seen, 14 Dec.** Each commit prints a line of JSON from the guardrail even when all is well. Silence when the answer is yes.
- **Seen, 14 Dec.** After a restart a session doesn't know what it was about to do. The user had written four wishes, the login cut in, and the session answered "No response requested."
  Relay could keep the last message that got no real answer and hand it over again.
- **Seen, 14 Dec.** A text given to a program through a shell heredoc failed halfway and had to be dug out of the log of the session. Keep the last few scripts a session ran, by name.

- **Seen, 14 Dec.** The check before a push now builds and runs the game, which is good. But it also does so for a commit with only text in it, and it builds the files lying in the checkout, not the commit.
  It should skip the build when no code or asset changed, and build the commit itself. It should also say what it waits for when another build holds the lock.

## Plugins and their tools
- **Seen, 14 Dec.** Plugins are compiled into Relay, so every change of a word needs a rebuild and a restart of all sessions. Read them from a folder, and reload while running. For whoever writes a plugin this matters most.
- **Seen, 14 Dec.** Old skills stayed loaded in every session until the rebuild, and the new ones had other names: two truths at once. Show the version of a plugin in the session.
- **Guess.** The plugin should learn from projects: a way for a session to send "this advice was wrong" or "this was missing" to the plugin's own list, with the skill it belongs to. This file is that list for now.

- **Seen, 15 Dec.** `ue_build` gives back about 3000 characters of compiler talk for a build that worked, 12 times in an evening. "Succeeded, 8 s, 2 files" is enough. The long text is for failures.
- **Seen, 15 Dec.** One agent replaced two files two minutes after another had imported them. Nobody noticed except by asking. An import tool should note time and checksum of the source, and say "the source is newer than the asset".

## What to add to the Unreal plugin
- **Seen, 15 Dec.** `unreal-animation`, resting hands: lowering a hand until the first finger touches makes a spider. The heel of the hand carries the weight, wrist joint 3 to 3.5 cm above the wood, fingers close together and bent a little more towards the little finger,
  no two hands alike, and a small change every 6 to 10 s. After that the same people looked relaxed.
- **Seen, 14 Dec.** `unreal-pipeline`: a build started from an agent's shell can hang for ever at linking. The link script calls `rm`, gets Claude Code's checked `rm` from the PATH, and that one ran
  at full speed for 16 minutes inside Unreal's build sandbox (UBA). Earlier builds the same day went through. Two more builds and a push then waited for it without a word. Use `ue_build`, whose server has its own PATH, and give
  every build a time limit: ours takes 1 to 3 minutes.
- **Seen, 14 Dec.** `unreal-cinematics`, faces: the speech-to-face tool holds the brows up for a whole line (average 0.98 of 1 in one, 0.8 in the next) and tilts the head 5 to 8 degrees until the line ends.
  That, and not the mouth, is what looks uncanny. Take the line's average out of brows, lids and head tilt, keep the movement, and lower wide mouths by up to 30%. Measure it: the average and the range of each curve.
  The smile is the second half of it: cheeks and lower lids have to follow the corners of the mouth, the inner brows must not stay up, and lips should cover more of the teeth. With that a grimace became a warm smile.
- **Seen, 14 Dec.** `unreal-cinematics` and `unreal-animation`: the parts of a person have to be equally good. A livelier body made the same face look worse. Improve face, eyes and body together.
- **Seen, 14 Dec.** `unreal-narrative`: leave out what is hard to animate and doesn't matter. "They have just sat down" instead of eating with spoons, and a jump in time to empty bowls. The user's idea. Ask for each shot: can the story do without this hand?
- **Seen, 14 Dec.** `unreal-world` and `unreal-animation`: never place things by the feet of a person. Their capsule can stand 2 cm off the floor, and then a bottle floats. Use the top of the table, and look for a gap between a thing and its shadow.
- **Seen, 14 Dec.** `unreal-animation`, sentences for the motion model: "listens calmly" over 8 seconds freezes the body (43% of the joints still, one stop of 3.5 s). Parts of 4 to 5 seconds with one small act each
  ("nods slowly and smiles a little", "leans back a little, tired") stay alive and calm. Target from the take the user liked: about 25% still, never more than 1 s.
- **Seen, 14 Dec.** `unreal-animation`: check every finger joint against every thing on the table in every frame, by machine, before filming. A hand through a glass was seen by the user, not by us.
- **Seen, 14 Dec.** `unreal-cinematics`: a listener's gesture can cover the camera in a shot over the shoulder. Check what passes between the camera and the face.
- **Seen, 14 Dec.** `unreal-materials-vfx`: glass that fades when the camera moves needs `output_translucent_velocity`. `unreal-cinematics`: a light for one shot goes out exactly on the cut. Both cost us an hour and are in our `CLAUDE.md`.

## Tools for animation
Asked for by the user on 15 December 2026. Sorted by what they would save. Today all of this is done with scripts of our own (`Art/Animation/dinner.py` alone has over 600 lines).
1. **`motion_take`:** sentence, seconds, start pose, end pose, how many. Runs the text-to-motion model through Relay's machine turns, sorts the takes by the numbers of `motion_check.py`, throws out the broken ones, and returns the best three.
2. **Pick a take:** the three as films on the real character in the real scene, side by side in `ask.pick`. The answer is stored with the take, so that a later session knows what this person likes.
3. **Click on the body:** in `ask.review` a click on a hand at 0:12 gives the agent "right hand, clip DinnerOpen, frame 333, 4 cm from the glass" instead of a drawing on a picture. The game knows where every joint is on the screen; the film has to carry that along in a small file.
4. **`ue_anim_preview` as a film:** now at most 8 stills. A film from two sides, and a picture that shows time: the path of hands and head, one line of speed for each part of the body, stops marked in red. That is the closest an agent gets to watching.
5. **`ue_contact_check`:** the real meshes in the real scene, every frame, blends between clips included. Hands in things, hands on fingertips, locked arms, floating things, sliding feet.
6. **`voice_words`:** a voice file in, every word out with start, end and loudness. Gestures, nods, blinks and cuts can then land on words. We typed the stressed words in by hand.
7. **Deliver in one go:** an agent builds in a draft folder, and `deliver` swaps all files at once, with a checksum, and tells whoever imports them. On 14 December half-built clips were imported because this was missing.
8. **`ue_anim_regress`:** after a change in the blending or the skeleton, compare every clip in the game with the last good state and list only those that moved.
**Guess, try small first:** a model that can watch video as a second pair of eyes. It would mean sending films to another company, so the person decides. Many of them look at about one picture a second, which is too few to judge movement.

## Video and sound as input
The user, 15 December 2026: aren't most of these tools workarounds for missing video? Partly. Video answers "does it look alive?". It does not say why not: Elias's head was held back by one line of code, and the light jumped one single frame before each cut.
- **One button, "watch this":** film, question, notes with times. Which model watches can be changed, so that nothing has to be built again when a better one comes. Press reports say that OpenAI's GPT-6.3 Astra (11 December 2026) takes video and sound and works in Codex, which Relay already runs. Not tried by us.
- **Try it on films we know the faults of** before trusting it: the dinner of 15 December with the stiff shoulders, the jump before each cut, the thumb through the book.
- **Cost as pictures, for Claude:** width / 28 x height / 28 tokens a picture. 70 s at 30 pictures a second, 640 x 360: about 630,000 tokens.
- **Don't build:** big stand-ins for seeing, such as the movement picture, before this has been tried. **Still build:** measuring in the running game, the click on a body, the rough cut, one script for all.

## For the plugin: measure in the running game
`Art/Animation/seen.py` with `gt.PoseLog=1` writes where every joint of everyone is, in every frame of the real scene. In its first run it showed what no check of the clips could: all three bodies stood higher than the clips were made for (2.6, 1.0 and 0.5 cm), so resting hands hung over the table, worst for Elias. Worth having in the plugin for any character: joints per frame, a thing to measure against (table, gun, floor), the cuts, and two recordings side by side.
Checks it should do by itself: the distance between hands and what they lie on, two pieces of code that turn the same bone, movement that starts at full speed, and light that changes a frame before a cut.

## Tools for story
The user, 15 December 2026: "I definitely need better tools to plan and work on story", and the biggest part is the agent, so that comes first.
1. **A rough cut before the work:** the written scene with quick voices, grey figures or drawings, and the planned cuts, as a film of the right length. The person says yes or changes it before anything is acted. The dinner was acted with spoons for days before the person said that nobody needs to eat.
2. **One script that everything reads:** lines, who speaks, to whom, mood, what the hands do, the cut. Here the script is a text, the order and the gaps stand in C++ (`Talk`), the moods somewhere else, and the stressed words in a Python file. A change of one line has to be made in four places.
3. **What everybody knows, and when:** people, places, promises, wounds, things in pockets, with the scene where each came in. An agent checks a new scene against it.
4. **Notes on the line:** the person marks a line or a second of the film, and the note stays with that line in the script through every new version.
**Where the agent needs help most:** seeing movement ("Tools for animation", 3 and 4), hearing the voices (nobody here can), and remembering what the person liked and why, over many sessions.

## What the plugin needs for the next game
Direction the user gave on 14 December 2026: shooting like Destiny, difficulty like Remnant, story and scenes told the way souls games do. Less weight on cutscenes than here.
Counted in the plugin's texts the same day: nothing on frames in which a dodge protects, stamina, announced attacks, builds and perks, or lore told by items. Three passing mentions of a boss, two of aim assist.
- **Guns that feel good:** aim assist and bullets that bend a little, recoil patterns, damage numbers, critical spots, reload, switching, sound and kick on each shot. `feel.md` has the start of it.
- **Bosses:** announced attacks with fixed warning times, openings, stages, arena, fairness. A robot that learns to dodge could measure whether every attack can be avoided at all.
- **Dodge and stamina:** protected frames, cancelling a move, saving up a key press, cost and recovery.
- **Builds and loot:** weapons, perks, abilities, how the numbers grow. `unreal-gas` fits that, and it needs a design side to it.
- **Moving through the air:** jump, glide, dash. Our animation rules are all about walking and sitting.
- **Story without cutscenes:** places, item texts, people who say little, short boss entrances. Belongs in `unreal-narrative`.
- **Playing together:** Destiny and Remnant are both played in co-op. Decide before the first line of code whether this game is: adding it later means rebuilding most of it. **Guess:** the user has not said.

## From the animation test (15 December 2026, coral-yak)
- **The engine tools can't see a linked copy.** `ue_*` looks for the `.uproject` in folders that don't start with a dot, and a linked repository lies in `.relay/linked/`. Way round: `UE_PROJECT=<file>` for the tool server.
- **Unreal's build accelerator and an agent shell's `rm` guard start each other for ever.** The build hangs after the link with one process at full load and says nothing. `-NoUBA` ends it, and `Tools/build.sh` passes it now. `ue_build` needs the same.
- **A linked copy arrives without its big files**: only LFS placeholders until `git lfs install --local && git lfs pull`.
- **Small errors in turns grow.** A correction that multiplies turns again and again has to clean them (nearest true rotation) at every step: without it 2 cm of error became 12.
- A bug in how Kimodo's foot contacts are read (six columns read as four) nailed the right foot down at the left foot's steps in some walks (up to 47 cm of slide per step). Found only by counting footsteps per foot. `ue_film` and `motion_check.py` should count steps and slide per foot by themselves.

## First hour in the new Relay (17 December 2026, tidy-llama)
- **"20 messages came while you were away" are all old.** Twice in a row it brought 20 "finished" notes and peer messages from the project's first days (installing Unreal, the first test map), none of them new. They cost a turn's reading and look like news. Only show what came after the session's last turn, and never a session's own "finished" notes back to it.
- **The user sees "tidy-llama is blocked: needs your permission to use Bash"** for a plain build (`Tools/build.sh`) and for `git` in the worktree. Things a builder does all day (build, git in its own worktree, reading files, scripts in `Saved/Scratch`) should not ask. The user's word: "there's definitely too many guardrails".
- **`who` lists every session of the past week as "restorable", with claims days old.** clever-lemur still holds `GTEnemy.cpp` and others from the first area. A claim should end with the session's work, or at least show its age.
- **Old instructions name ops that are gone.** The brief and CLAUDE text still say `session.bootstrap`, `session.done`, `session.claim`, `bus.wait`; the tools now are `who`, `plan`, `wait`, `message`, `ask`. Update the brief with the tools.
- **Two sessions changed the same scene without knowing.** coral-yak re-acted Elias at dinner and fixed the same head bug on its own branch while my changes waited uncommitted. Only a rebase showed it. A claim on a file should cover another session's branch too, or `who` should say "your files changed on dev since you started".
- **The new sandbox breaks Unreal's build.** The build tool writes its log to `~/.config/Epic/UnrealBuildTool/` and crashes when that is read-only (`IOException: Read-only file system`, exit 134), before compiling anything. The editor writes to `~/.config/Epic/UnrealEngine/` too. Add `~/.config/Epic` to the sandbox's writable folders for Unreal projects. Until then every build and engine start needs the sandbox turned off for that command.
- **A filtered build log hid the crash.** `Tools/build.sh` keeps only lines with "error" or "Result", so the crash printed nothing at all. Fixed in the script; `ue_build` should say "the build tool did not run" when there is no `Result:` line.
- **A queued turn doesn't say who blocks it.** My film waited with "needs 5.0 GB of graphics memory and 3.2 GB is to spare", but not that Relay's own local model (`llama-server`, Qwen3.5-4B, 6.7 GB) held the card. I found it only through `nvidia-smi`. The wait reason should name what holds the memory.
- **The local model stays loaded forever.** It should unload after some idle minutes, or give way when an engine turn waits.
- **A sandboxed shell has its own process list.** `pgrep` inside it sees only itself, so "is my film running?" answers wrongly unless asked outside the sandbox.
- **`ask` with `look_at` drops the detail.** The review was titled with the file name ("dinnerD"), the question went into the description, and the `detail` text (what changed, where to look) was lost.
- **`relay submit` exits 0 when it did nothing.** Its first `git fetch` failed (GitHub briefly unreachable), it printed the error and ended with exit code 0, so it looked pushed. A failed fetch should be a failed submit, and it could retry the fetch a few times first.
