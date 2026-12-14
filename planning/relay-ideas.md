# What Relay could do to help this project

From three days with several sessions on one machine. Sorted by how much it would have saved.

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
