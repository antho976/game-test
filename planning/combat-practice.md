# Practice for the real game: one gun, one dodge, one boss

**Why:** the user will replace the fights of this game anyway, and the next one is meant to shoot like Destiny, be as hard as Remnant and tell its story like a souls game.
Said on 14 December 2026: "maybe we should try to focus more of the gameplay on what it will be like." This page is a proposal. The user decides what feels good.

**Not in here:** loot, levels, menus, more than one boss, anything for the real story. It is a plain room, and it is thrown away or kept by feel alone.

## The five minutes it is about
He walks into a round hall. The door closes. One large enemy. He shoots, dodges, learns three attacks, dies a few times, and wins because **he** got better. No numbers grew.

## Build order. Each step ends with the user playing it and answering one question
| | What | Done when | Question |
|---|---|---|---|
| 1 | **The gun.** A heavy hand cannon in a grey room with standing targets. Shot, kick, sound, hit, critical spot, last round, reload | Every key press gives a shot or a reason in the log. Looking turns as fast at 30 as at 60 fps | "Do you want to fire it again?" |
| 2 | **Moving.** Dodge with protected frames, sprint, jump with a short second push, a stamina bar that only the dodge and the sprint use | A robot dodges a test blow at every moment, and the log shows exactly from when to when it works | "Does he go where you meant, when you meant?" |
| 3 | **The boss, grey.** Three attacks, one opening, two stages | One robot that dodges right wins. One that never dodges dies. Every attack can be avoided from every place in the hall | "When you died, did you know why?" |
| 4 | **The boss for real.** Body, sound, light, an entrance of ten seconds without a word | Filmed and looked at in full size | "Do you want to fight it again?" |

## Numbers to start from
All in one table in the code, so that they can be changed in a minute. They are guesses until the user has played.

| | Start | From |
|---|---|---|
| Frames a second | 60 for this hall, not 30 | At 30 a press shows after 100 to 167 ms, at 60 after about 65 (measured by others in known games) |
| Dodge: whole / protected | 0.60 / 0.05 to 0.35 s | Judgement |
| A press during another move is remembered | 0.25 s | Plugin |
| Warning before a blow, light / heavy | 0.6 to 0.7 / 0.9 to 1.1 s | Plugin. People need that long at 30 fps. At 60 we can try a little less |
| Opening after his big attack | 2.5 s | Judgement: one magazine, not two |
| Health lost to one blow | 35 to 45% | Judgement: three mistakes |
| Length of a won fight | 2 to 3 minutes | Judgement |
| From death back into the hall | under 5 s | Judgement |
| Critical spot | 2 to 2.5 times the damage | Plugin |

## How it fits into what we have
- A new small map and new files. The old fights and the intro stay as they are, and nobody's claimed files are touched.
- Reused: hidden testing, robot players, impacts and sounds, the light and material library, filming.
- Moves: dodge, jump and boss attacks need quick, exact clips. The motion model is made for people who talk and walk. Try it on the dodge first. If it is not sharp enough, Epic's recorded clips, as for punch and vault.

## Open
- **Co-op or alone?** Only for the real game. This hall is for one.
- **View over the shoulder or through the eyes?** Remnant is over the shoulder, Destiny through the eyes. Proposal: over the shoulder, since bodies, dodge and boss read better that way.
- **What does the plugin learn from it?** Every number that the user liked or hated goes into `unreal-gameplay`, marked [tested].
