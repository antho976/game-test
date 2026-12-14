"""Records the spoken lines in Art/Voice/lines.json with Eleven v4, using the voices in Art/Voice/cast.json.
Only lines whose text or voice changed are recorded again. Give line ids to force them: record.py M01 L03. --finish cuts and levels the takes already there
The takes that were picked are in Art/Voice/takes and are copied to Saved when they are missing there. If one is in neither, this stops, unless told --all: record everything again.
Writes Saved/Voice/lines/<id>.wav and Source/GameTest/GTLines.inl (text, length and loudness of each line, for subtitles and mouths).
Speech goes through the official CLI: npm install --prefix Saved/Tools/elevenlabs @elevenlabs/cli
Run:  set -a; . ./.env; set +a; python3 Tools/Voice/record.py"""
import array, concurrent.futures, hashlib, json, math, os, pathlib, re, shutil, subprocess, sys, urllib.request, wave

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "Saved/Voice/lines"; OUT.mkdir(parents=True, exist_ok=True)
KEPT = ROOT / "Art/Voice/takes"; KEPT.mkdir(exist_ok=True)
LINES = json.load(open(ROOT / "Art/Voice/lines.json"))["lines"]
CAST = json.load(open(ROOT / "Art/Voice/cast.json"))
API, KEY = "https://api.elevenlabs.io", os.environ.get("ELEVENLABS_API_KEY", "")
FPS = 30
RADIO = {"W05", "A05"}        # heard over a field radio
# The director doesn't want voices that sink in volume: high stability, several takes, and the steadiest one is kept.
STEADY, TAKES = .65, 3


def call(path, body=None):
    q = urllib.request.Request(API + path, json.dumps(body).encode() if body else None, {"xi-api-key": KEY, "Content-Type": "application/json"})
    return urllib.request.urlopen(q, timeout=180).read()


def speak(voice, text):
    """One take, through ElevenLabs' own command line tool. It reads the key from the environment."""
    cli = ROOT / "Saved/Tools/elevenlabs/node_modules/.bin/elevenlabs"
    got = subprocess.run([str(cli), "text-to-speech", "convert", "--voice-id", voice, "--text", text, "--model-id", "eleven_v4", "--output-format", "mp3_44100_192",
                          "--voice-settings", json.dumps(settings(voice)), "--format", "raw"], capture_output=True, timeout=180)
    if got.returncode or len(got.stdout) < 2000: raise RuntimeError(got.stderr.decode(errors="replace")[-400:])
    return got.stdout


def settings(voice, seen={}):
    if voice not in seen:
        v = json.loads(call("/v1/voices/" + voice))
        if ((v.get("fine_tuning") or {}).get("state") or {}).get("eleven_v4") != "fine_tuned": print("warning: no v4 version of", v["name"])
        s = v.get("settings") or {}
        seen[voice] = dict(stability=STEADY, similarity_boost=max(.6, s.get("similarity_boost", .75)))
    return seen[voice]


def loudness(f): return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
def peak(f): return float(re.findall(r"max_volume: (-?[\d.]+)", subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])


def sink(f):
    """How far the quietest spoken part falls below the loud parts, dB, over 0.4 s at a time."""
    pcm = array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout)
    r = [20 * math.log10(max(1, math.sqrt(sum(v * v for v in pcm[i:i + 6400]) / 6400))) for i in range(0, max(1, len(pcm) - 6400), 1600)]
    top = sorted(r)[int(len(r) * .9)]
    # Anything 30 dB down is a pause, not speech.
    spoken = sorted(v for v in r if v > top - 30)
    return top - spoken[int(len(spoken) * .15)]


def ride(wav):
    """Evens out phrases the way a dialogue editor does: one fixed gain per phrase, changed only in the gaps between them."""
    with wave.open(str(wav)) as w: rate, pcm = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    step = rate // 50; rms = [math.sqrt(sum(v * v for v in pcm[i:i + step]) / step) for i in range(0, len(pcm) - step + 1, step)]
    floor = max(rms) * 10 ** (-32 / 20); parts, start, gap = [], None, 0
    for i, v in enumerate(rms + [0] * 8):
        if v > floor: start = i if start is None else start; gap = 0
        elif start is not None and (gap := gap + 1) >= 5: parts.append((start, i - gap + 1)); start = None; gap = 0
    if not parts: return 0, 0
    db = lambda a, b: 20 * math.log10(max(1, math.sqrt(sum(v * v for v in rms[a:b]) / (b - a))))
    level = [db(a, b) for a, b in parts]; aim = max(level) - 2
    gain = [min(3.5, max(0, aim - v)) for v in level]      # more than this is heard, and sounds squeezed
    # Gain moves in a straight line from the end of one phrase to the start of the next.
    marks = [(0, gain[0])] + [m for (a, b), g in zip(parts, gain) for m in ((a * step, g), (b * step, g))] + [(len(pcm), gain[-1])]
    out, k = array.array("h"), 0
    for i, v in enumerate(pcm):
        while k < len(marks) - 2 and i >= marks[k + 1][0]: k += 1
        (x, g), (y, h) = marks[k], marks[k + 1]; now = g + (h - g) * min(1, (i - x) / max(1, y - x))
        out.append(max(-32000, min(32000, round(v * 10 ** (now / 20)))))
    with wave.open(str(wav), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(out.tobytes())
    spread = [db(a, b) for a, b in parts]; return max(level) - min(level), max(v + g for v, g in zip(level, gain)) - min(v + g for v, g in zip(level, gain))


def record(line):
    name, who, text = line
    if not CAST[who]: return None
    voice, raw, wav, mark = CAST[who][1], OUT / f"{name}.mp3", OUT / f"{name}.wav", OUT / f"{name}.key"
    key = hashlib.sha1(f"{voice}|{text}|{STEADY}".encode()).hexdigest()
    # A take that came with git has no note of what it was made from: it is the picked one.
    if wav.exists() and not mark.exists(): mark.write_text(key)
    if wav.exists() and mark.exists() and mark.read_text() == key and name not in sys.argv[1:] and "--finish" not in sys.argv: return None
    takes, fresh = [], "--finish" not in sys.argv
    for k in range(TAKES):
        f = OUT / f"{name}_take{k}.mp3"; fresh and f.write_bytes(speak(voice, text)); takes.append((sink(f), f))
    takes.sort(key=lambda t: t[0]); raw.write_bytes(takes[0][1].read_bytes())
    # Plain gain, nothing squeezed. Silence at both ends is cut so the timing is ours.
    g = min(-20 - loudness(str(raw)), -1.5 - peak(str(raw)))
    trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.12,areverse"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"{trim},volume={g:.2f}dB", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(wav)], check=True)
    before, after = ride(wav)
    if name in RADIO:
        # Through a small speaker, with the air it travelled through.
        f = str(wav); t = f + ".tmp.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=.05:r=44100", "-filter_complex",
            "[0]apad=pad_dur=0.25,highpass=f=420:p=2,lowpass=f=2900:p=2,acompressor=threshold=-24dB:ratio=3:attack=4:release=80,acrusher=bits=9:mix=.35,volume=5dB[v];[1]highpass=f=900,lowpass=f=4200,tremolo=f=7:d=.5,volume=-9dB[n];[v][n]amix=inputs=2:duration=first:normalize=0,alimiter=limit=.8:level=false", "-ac", "1", "-c:a", "pcm_s16le", t], check=True)
        os.replace(t, f)
    mark.write_text(key); return f"{name} {CAST[who][0]}: sinks {takes[0][0]:.0f} dB, other takes " + ", ".join(f"{t[0]:.0f}" for t in takes[1:]) + f"; phrases {before:.0f} dB apart, now {after:.0f}"


def curve(name):
    """Loudness 30 times a second, one character each from 'a' (silent) to 'z'."""
    with wave.open(str(OUT / f"{name}.wav")) as w: rate, data = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    step = rate // FPS; r = [math.sqrt(sum(v * v for v in data[i:i + step]) / max(1, len(data[i:i + step]))) for i in range(0, len(data), step)]
    top = max(r) or 1
    return len(data) / rate, "".join(chr(97 + round(25 * min(1, (v / top) ** .7))) for v in r)


def share(a, b, always):
    """The picked take of every line."""
    for n, *_ in LINES:
        f = f"{n}.wav"
        if (a / f).exists() and (always or not (b / f).exists()) and not ((b / f).exists() and (a / f).read_bytes() == (b / f).read_bytes()): shutil.copyfile(a / f, b / f)


if __name__ == "__main__":
    share(KEPT, OUT, False)
    away = [n for n, who, _ in LINES if CAST[who] and n not in sys.argv[1:] and not (OUT / f"{n}.wav").exists() and (ROOT / f"Content/Voice/V_{n}.uasset").exists()]
    if away and "--all" not in sys.argv: sys.exit(f"{len(away)} lines are in the game, but their recordings are not in this checkout: {' '.join(away)}\nGet them with git lfs pull. "
                                                  "--all records them again: that costs money and replaces takes that were picked by ear.")
    with concurrent.futures.ThreadPoolExecutor(3) as x:
        for done in x.map(record, LINES):
            if done: print(done, flush=True)
    share(OUT, KEPT, True)
    names = dict(elias="ELIAS", maria="MARIA", lily="LILY", official="SAFETY OFFICE", briggs="BRIGGS", soldier="SOLDIER", second="RADIO")
    rows = []
    for name, who, text in LINES:
        clean = re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", " ", text)).strip().replace('"', '\\"')
        # Not recorded yet: the time it would take to say it, with a mouth that opens on every syllable.
        if CAST[who]: seconds, c = curve(name)
        else: seconds = .5 + len(clean) * .058; c = "".join(chr(97 + round(13 + 10 * math.sin(i * 1.35))) for i in range(int(seconds * FPS) - 6)) + "aaaaaa"
        shown = "RADIO" if name == "A05" else names[who]
        rows.append(f'\t{{ TEXT("{name}"), TEXT("{who}"), TEXT("{shown}"), TEXT("{clean}"), {seconds:.2f}f, "{c}" }},')
    (ROOT / "Source/GameTest/GTLines.inl").write_text("// Made by Tools/Voice/record.py from Art/Voice/lines.json. Don't edit.\n" + "\n".join(rows) + "\n")
    print(len(rows), "lines")
