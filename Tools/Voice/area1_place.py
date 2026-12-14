"""The sounds of the first area itself: rain, drips, wind from below, a sign that buzzes. Loops, placed by Tools/Editor/area1_light.py.
Works like effects.py, with its own list:  python3 Tools/Voice/area1_place.py [names | --finish]   Import:  Tools/import-home.sh sounds"""
import concurrent.futures, sys
from effects import RAW, finish, make

# name: (takes, seconds, loop, peak, what it is)
SOUNDS = {
    "RainStreet": (1, 16.0, 1, .5, "Light steady drizzle on wet asphalt and puddles in an empty city street at dawn, soft and close, individual drops. No wind, no thunder, no cars, no voices, no music."),
    "RainTin": (1, 14.0, 1, .5, "Light rain drops tapping on a rusty corrugated metal roof heard from below, hollow, irregular, outdoors. No wind, no voices, no music."),
    "Gutter": (1, 12.0, 1, .5, "A thin stream of rain water runs out of a broken drain pipe onto cobblestones in a narrow brick alley, quiet trickle. No voices, no music."),
    "DripRoom": (1, 14.0, 1, .5, "Slow water drops fall one by one from a leaking ceiling into a shallow puddle on a tiled floor in an abandoned shop, long pauses, small room echo. No voices, no music."),
    "SignBuzz": (1, 10.0, 1, .5, "A broken neon sign buzzes and crackles unsteadily, electric flicker, close up, outdoors. No voices, no music."),
    "MetroAir": (1, 16.0, 1, .5, "Deep slow air moves up from an abandoned underground metro station through a stairway, low hollow breathing drone, very far metal creak. No trains, no voices, no music."),
    "HouseCreak": (1, 16.0, 1, .5, "Inside an abandoned concrete building: near silence, now and then a faint creak of metal pipes and settling plaster, long pauses. No voices, no music."),
}

if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a[0] != "-"]
    jobs = [(n, i, s, l, t) for n, (k, s, l, p, t) in SOUNDS.items() for i in range(k) if (n in want) or (not want and not (RAW / f"{n}_{i}.mp3").exists())]
    if "--finish" not in sys.argv:
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            for r in pool.map(make, jobs):
                if r: print(r)
    for n, (k, s, l, p, t) in SOUNDS.items():
        for i in range(k):
            if (RAW / f"{n}_{i}.mp3").exists(): print(finish(n, i, k, l, p))
    # Rain and water come out very quiet with a few loud drops: bring the body up and hold the drops down.
    import numpy as np, wave
    from effects import OUT
    for n, body in dict(RainStreet=.055, RainTin=.05, Gutter=.055, DripRoom=.016, HouseCreak=.04).items():
        f = OUT / f"S_{n}.wav"
        if not f.exists(): continue
        with wave.open(str(f)) as w: x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768.0
        for _ in range(6): x = np.tanh(x * body / np.sqrt((x ** 2).mean()) / .5) * .5
        with wave.open(str(f), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((x * 32767).astype("<i2").tobytes())
        print(n, "body", round(float(np.sqrt((x ** 2).mean())), 3), "peak", round(float(np.abs(x).max()), 2))
