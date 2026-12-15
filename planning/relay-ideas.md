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

## What to add to the Unreal plugin
- **Seen, 14 Dec.** `unreal-pipeline`: a build started from an agent's shell can hang for ever at linking. The link script calls `rm`, gets Claude Code's checked `rm` from the PATH, and that one ran
  at full speed for 16 minutes inside Unreal's build sandbox (UBA). Earlier builds the same day went through. Two more builds and a push then waited for it without a word. Use `ue_build`, whose server has its own PATH, and give
  every build a time limit: ours takes 1 to 3 minutes.
- **Seen, 14 Dec.** `unreal-cinematics`, faces: the speech-to-face tool holds the brows up for a whole line (average 0.98 of 1 in one, 0.8 in the next) and tilts the head 5 to 8 degrees until the line ends.
  That, and not the mouth, is what looks uncanny. Take the line's average out of brows, lids and head tilt, keep the movement, and lower wide mouths by up to 30%. Measure it: the average and the range of each curve.
  The smile is the second half of it: cheeks and lower lids have to follow the corners of the mouth, the inner brows must not stay up, and lips should cover more of the teeth. With that a grimace became a warm smile.
- **Seen, 14 Dec.** `unreal-cinematics` and `unreal-animation`: the parts of a person have to be equally good. A livelier body made the same face look worse. Improve face, eyes and body together.
- **Seen, 14 Dec.** `unreal-narrative`: leave out what is hard to animate and doesn't matter. "They have just sat down" instead of eating with spoons, and a jump in time to empty bowls. The user's idea. Ask for each shot: can the story do without this hand?
- **Seen, 14 Dec.** `unreal-world` and `unreal-animation`: never place things by the feet of a person. Their capsule can stand 2 cm off the floor, and then a bottle floats. Use the top of the table, and look for a gap between a thing and its shadow.
- **Seen, 14 Dec.** `unreal-animation`: check every finger joint against every thing on the table in every frame, by machine, before filming. A hand through a glass was seen by the user, not by us.
- **Seen, 14 Dec.** `unreal-cinematics`: a listener's gesture can cover the camera in a shot over the shoulder. Check what passes between the camera and the face.
- **Seen, 14 Dec.** `unreal-materials-vfx`: glass that fades when the camera moves needs `output_translucent_velocity`. `unreal-cinematics`: a light for one shot goes out exactly on the cut. Both cost us an hour and are in our `CLAUDE.md`.
