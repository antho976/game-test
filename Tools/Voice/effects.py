"""Makes the sounds of the war, the street and the hideout with ElevenLabs sound effects, then cuts and levels them.
Only what is missing is made. Give names to make those again: effects.py ShellNear. --finish only cuts and levels the takes already there
What is in the game but was made in another checkout is left alone. --all makes it again
Writes Saved/HomeSounds/S_<name>.wav (48 kHz mono). Import:  Tools/import-home.sh sounds
Run:  set -a; . ./.env; set +a; python3 Tools/Voice/effects.py"""
import concurrent.futures, json, os, pathlib, subprocess, sys, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "Saved/Voice/effects"; RAW.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "Saved/HomeSounds"; OUT.mkdir(parents=True, exist_ok=True)
KEY = os.environ.get("ELEVENLABS_API_KEY", "")
# name: (takes, seconds, loop, peak, what it is)
SOUNDS = {
    "ShellNear": (3, 4.0, 0, .9, "A single artillery shell explodes close by in a muddy trench, deep punchy blast, then dirt and stones raining down. No music, no voices."),
    "ShellFar": (3, 5.0, 0, .7, "A single distant artillery explosion across open fields at night, low rolling boom with long echo. No music, no voices."),
    "ShellFall": (2, 2.5, 0, .7, "An incoming artillery shell whistling down fast, cut off just before it hits. No music."),
    "WarFar": (1, 14.0, 1, .6, "Distant battle at night heard from a trench: rolling artillery rumble and far off bursts of machine gun fire. No music, no voices, steady background."),
    "Burst": (3, 2.0, 0, .75, "A short burst from a heavy machine gun about a hundred metres away outdoors, with echo. No music, no voices."),
    "Whizz": (3, 1.0, 0, .6, "A single supersonic bullet cracks past very close and thuds into mud."),
    "Fire": (1, 10.0, 1, .6, "A big building fire burning outdoors, deep roar and crackle, steady. No voices, no music."),
    "StepMud": (6, .8, 0, .5, "One single heavy boot step in wet sticky mud, close up, dry recording."),
    "LeverBig": (1, 2.0, 0, .85, "A heavy rusty iron lever is pulled down hard and locks with a loud metal clunk, concrete bunker."),
    "GateRun": (1, 8.0, 0, .8, "A massive steel blast door slides shut on rails: electric motor whine, chain rattle, heavy grinding metal. No voices, no music."),
    "GateShut": (1, 4.0, 0, .95, "A massive steel blast door slams shut with a huge low metal boom that echoes down a concrete tunnel. No music."),
    "Fist": (4, 1.6, 0, .9, "A single desperate hit of a fist on the other side of a thick steel door, dull heavy metal bang with concrete echo. One hit only."),
    "MenBehind": (3, 5.5, 0, .7, "Four desperate soldiers outdoors in the rain shout over each other in panic, hoarse and out of breath, words not understandable, boots in mud. No music, no gunshots."),
    "SpoonPot": (3, 1.0, 0, .75, "A single tap of a wooden spoon on the rim of an enamel cooking pot full of stew, kitchen, close up. One tap only."),
    "Cutlery": (4, .8, 0, .4, "One soft clink of a steel spoon against a ceramic bowl of stew, close up, quiet kitchen. One clink."),
    "KnifeFall": (1, 2.0, 0, .75, "A kitchen knife drops on a wooden dining table, clatters and then falls on a concrete floor. No music."),
    "KnifeGrab": (1, 1.0, 0, .6, "A kitchen knife is snatched quickly off a wooden table, short metal scrape."),
    "ChainClick": (2, .8, 0, .4, "A small metal locket clicks shut, thin chain rattles softly, very close up."),
    "RadioNoise": (1, 8.0, 1, .4, "Steady radio static from a small military walkie talkie speaker, weak signal drifting. No voices."),
    "RadioOn": (2, 1.0, 0, .5, "A military walkie talkie crackles on: squelch burst and click. No voices."),
    "WindCity": (1, 14.0, 1, .5, "Cold morning wind through an empty ruined city street, low howl between tall broken buildings, far away loose metal sheet creaks. No birds, no voices, no music."),
    "MetalFar": (3, 4.0, 0, .5, "Far away a large piece of metal groans and creaks high up in a ruined skyscraper, echoing over an empty city. No music."),
    "Crows": (2, 4.0, 0, .45, "Two crows call in the distance over an empty city at dawn. No music."),
    "Basement": (1, 10.0, 1, .4, "Quiet concrete basement room tone with a faint electric hum, a slow water drip far away. No voices, no music."),
    "BagZip": (2, 1.6, 0, .5, "A heavy canvas military backpack is closed, buckle and strap, close up."),
    "PackItem": (4, 1.0, 0, .5, "A tin can and some gear are pushed into a canvas backpack, close up, short."),
    "DoorSteel": (1, 3.0, 0, .7, "A heavy steel basement door bolt slides back and the door creaks open, concrete echo."),
    "CrowdRun": (1, 6.0, 0, .6, "Several soldiers with heavy gear run past through deep mud in a trench, boots, rattling equipment, hard breathing. No words, no music."),
    "Strain": (1, 5.0, 0, .6, "A low unsettling digital tone that builds under a high thin tinnitus ringing, electric interference pulses. No melody."),
    "Thunder": (2, 6.0, 0, .75, "A single crack of thunder over a city at night in the rain, heard from inside an apartment behind glass, long low roll."),
}


def make(job):
    name, i, secs, loop, text = job; f = RAW / f"{name}_{i}.mp3"
    body = dict(text=text, duration_seconds=max(.5, secs), prompt_influence=.45, loop=bool(loop), model_id="eleven_text_to_sound_v2")
    q = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_192", json.dumps(body).encode(), {"xi-api-key": KEY, "Content-Type": "application/json"})
    try: f.write_bytes(urllib.request.urlopen(q, timeout=180).read()); return ""
    except urllib.error.HTTPError as e: return f"{name}_{i}: {e.code} {e.read()[:200]!r}"


def finish(name, i, takes, loop, peak):
    import numpy as np, wave
    f = RAW / f"{name}_{i}.mp3"
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout, "f4").astype(float)
    x -= x.mean(); top = np.abs(x).max()
    if not loop:       # starts on the hit, ends when it has died away, never with a click
        loud = np.nonzero(np.abs(x) > top * .02)[0]; a = max(0, loud[0] - 240); b = min(len(x), loud[-1] + 2400); x = x[a:b].copy(); n = min(len(x) // 3, 4800); x[-n:] *= np.linspace(1, 0, n) ** 2; m = min(len(x), 96); x[:m] *= np.linspace(0, 1, m)
    x = x / (top + 1e-9) * peak
    with wave.open(str(OUT / (f"S_{name}.wav" if takes == 1 and loop else f"S_{name}_{i}.wav")), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((x * 32767).astype("<i2").tobytes())
    return f"{name}_{i} {len(x) / 48000:.2f}s hit at {np.argmax(np.abs(x)) / 48000:.2f}"


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a[0] != "-"]
    jobs = [(n, i, s, l, t) for n, (k, s, l, p, t) in SOUNDS.items() for i in range(k) if (n in want) or (not want and not (RAW / f"{n}_{i}.mp3").exists())]
    made = lambda n, i, k, loop: (ROOT / "Content/Home/Sounds" / (f"S_{n}.uasset" if k == 1 and loop else f"S_{n}_{i}.uasset")).exists()
    if not want and "--all" not in sys.argv: jobs = [j for j in jobs if not made(j[0], j[1], SOUNDS[j[0]][0], j[3])]
    if "--finish" not in sys.argv:
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            for r in pool.map(make, jobs):
                if r: print(r)
    for n, (k, s, l, p, t) in SOUNDS.items():
        for i in range(k):
            if (RAW / f"{n}_{i}.mp3").exists(): print(finish(n, i, k, l, p))
