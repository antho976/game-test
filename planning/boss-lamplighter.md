# Boss: the Lamplighter

A test of everything at once: a body grown by us, a texture, acted moves, a held thing, fight code, an arena and an intro. Asked for on 19 December 2026. First person, Elias with coral-yak's pistol, rifle and knife (`AGTGunner`).

**What it tests in the player:** you can wait. He punishes the one who shoots through his tells, and opens up to the one who steps out of the blow and then shoots.

## Who he is
In Lily's book a lamplighter climbs ninety steps every night and counts them aloud. Elias counts in the dark too ("One. Two. Three." at the window). The Lamplighter is that figure gone wrong: about 3 m tall, gaunt, long arms, soot-black rags, an old oil lamp on a 2.5 m iron pole. He counts while he fights, and the counting is a sound you learn to fear. Nothing sexual, no gore beyond burns and soot.

## The fight
Round room at the foot of a stairwell, 22 m across, flat, six pillars at 7 m from the middle (cover against the thrown lamp, not against the sweep). The stairs wind up the wall; the light falls from far above and from his lamp.

**His tells are light.** The lamp flares before every blow, and each blow has its own shape:

| Attack | Phase | Tell | Hurts | Get out | Open after | Damage |
|---|---|---|---|---|---|---|
| Sweep: the pole goes round at chest height, 5.5 m reach | 1, 2 | 1.0 s: lamp flares orange, pole drawn far back to his right | 0.12 s | back out of reach, or dodge through | 1.2 s | 30 |
| Slam: the pole comes straight down, a line 1 m wide, 6 m long | 1 | 1.1 s: lamp lifted high over his head, flares white | 0.10 s | a step to the side | 1.6 s, the pole is stuck in the floor | 40 |
| Lamp thrown (only when you are over 8 m away) | 1 | 1.2 s: he draws the lamp back and says "three" | splash 0.10 s, then fire on the floor for 3 s, 3 m round, from 1.9 s | away from the splash | 2.0 s, he has no light | 15, then 15 a second in the fire |
| Two sweeps, the second the other way | 2 | 1.0 s: his burning arm flares | 0.12 s each, 0.8 s apart | back, back | 1.4 s | 30 + 30 |
| Lunge on all fours, 7 m | 2 | 0.9 s: crouches low, the fire on his arm roars | 0.15 s | to the side | 1.5 s | 35 |
| Lights out: every light dies, he circles in the dark counting, then lunges | 2 | 1.3 s: the counting stops and his arm lights again | 0.15 s | to the side | 2.0 s | 35 |

Checked with `dodge_check.py Art/Boss/attacks.json --fps 30`: every hit can be dodged by a new player, with 0.10 s to spare at least.

- He stops turning after you 0.25 s before each hit. He turns with steps, at most 120 degrees a second, never during a hit.
- Chance picks the next attack, never the same one three times running. Between strings he walks at you for 1 to 2.5 s; you can shoot him freely then, but he is not open (half damage).
- **Weak spot:** the lamp. Three hits on it and he staggers for 2.5 s (open, double damage), and the lamp dims for 10 s. In phase 2 his head takes double.
- **Phase 2 at half health:** 3 s of nothing: he smashes the lamp on the floor himself, the oil catches his arm, he drops to all fours and screams. The sweep stays from the first minute to the last.

## The grey fight (20 December 2026)
`Source/GameTest/GTBoss.cpp`: the round room, the Lamplighter as grey tubes with a lamp on a pole, every move above, and robots. Open with `/Engine/Maps/Entry?game=/Script/GameTest.GTBossMode`; `Tools/boss-test.sh <robot> [fights]` plays it off-screen.
- In the stand-in the pole is 4 m and the slam line 5 m, so that the reach on the screen is the reach that hurts. The body that is grown has to match.
- Hits on the lamp count only while he strikes (tell, blow, opening). Counted at any time, the robot staggered him 7 times a fight from the door.

| Robot | Fights | Result |
|---|---|---|
| 3, only shoots | 3 | died every time, after 16 s, all by the sweep |
| 1, dodges with perfect timing | 3 | lived 3 minutes every time, never hit: every blow can be dodged |
| 2, dodges and shoots, perfect timing | 5 | won all, never hit, 110 s a fight |
| 1, dodges like a person (0.15 s before the blow, give or take 0.1 s, one tell in ten missed) | 2 | died after 126 and 107 s, all by the sweep |
| 2, the same timing, shoots in the openings | 6 | won 4, died 2 (sweep), 71 s a fight |

Open: a won fight takes 70 to 80 s, the plan was 2 to 4 minutes. Not changed before the user has played it.

## Elias
- 100 health. Three syringes of 40, 1.2 s to use, not while dodging (key H).
- **Dodge:** Space with a direction, 350 cm in 0.35 s, protected for 0.30 s from the press, 0.6 s in all. Stamina 100, a dodge costs 25, back at 45 a second after 0.6 s. With one point left he may still dodge.
- Pistol 22 a shot, rifle 9 a shot, knife 35. Rounds without end in the test; reloading is the cost.
- **His health:** 2,400. The whole fight should take 2 to 4 minutes when it goes well. The robots will say whether that is right.
- After a death: back at the door in under 10 s, the intro is not shown again.

## The intro, 15 to 20 s, seen once
Black. Counting from far above, slow ("...eighty-seven. Eighty-eight."). The camera looks up the stairwell: one small light comes down the steps, round and round. It shows the slam once on a stone at the foot of the stairs, from a safe distance (the stone breaks). His face for one moment in the lamp's light. "Ninety." The lamp flares, control is Elias's.

## Order of work
1. This page and the table (done).
2. Grey fight: health, dodge, damage, a grey stand-in that runs the table, the arena in grey. Robots: one that only dodges (must live 3 minutes), one that dodges at the tell and shoots in the openings (wins about half), one that only shoots (dies).
3. Body, texture, lamp and pole. 4. Acted moves, each filmed. 5. Arena dressed. 6. Intro. 7. A film of a whole fight, then the user plays: one question after each death, "what was that?"
