"""python3 Art/Weapons/rifle_sounds.py      the rifle's sounds, out of the pistol's (Saved/AnimFbx/rifle/wav): deeper and longer in the punch, dry enough to be fired ten times a second.
Bolt back and bolt home are the two halves of the slide. Into Saved/AnimFbx/rifle/sounds."""
import numpy as np, wave, os, glob
R = 48000; D = "Saved/AnimFbx/rifle/"; os.makedirs(D + "sounds", exist_ok=True)
def read(n): w = wave.open(f"{D}wav/{n}.wav"); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
def write(n, x, peak): x = x / np.abs(x).max() * peak; w = wave.open(f"{D}sounds/S_{n}.wav", "wb"); w.setparams((1, 2, R, 0, "NONE", "not compressed")); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close(); print(n, f"{len(x) / R:.2f} s  rms {20 * np.log10(np.sqrt((x ** 2).mean())):.1f} dB  first 60 ms {20 * np.log10(np.sqrt((x[:2880] ** 2).mean())):.1f} dB")
def slower(x, k): return np.interp(np.arange(0, len(x) - 1, k), np.arange(len(x)), x)
def low(x, hz): f = np.fft.rfft(x); h = np.fft.rfftfreq(len(x), 1 / R); return np.fft.irfft(f / (1 + (h / hz) ** 4), len(x))
def onset(x): e = np.abs(x); return max(0, int(np.argmax(e > e.max() * .25)) - 60)
def fade(x, at, over): t = np.arange(len(x)) / R; return x * np.clip(1 - (t - at) / over, 0, 1) ** 2
rng = np.random.default_rng(4)
for k in range(4):
    x = read(f"GunShot_{k}"); x = x[onset(x):]; n = int(.62 * R); t = np.arange(n) / R; pad = lambda y: np.pad(y, (0, max(0, n - len(y))))[:n]
    body = pad(slower(x, .80 + .015 * k)); crack = pad(slower(x, 1.12)); crack = crack - low(crack, 1800); f = 46 + 95 * np.exp(-t * 26); thump = np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t * 15) * (1 - np.exp(-t * 900))
    burst = low(rng.normal(size=n), 900) * np.exp(-t * 30); y = body / np.abs(body).max() + .55 * crack / np.abs(crack).max() + .62 * thump + .35 * burst / np.abs(burst).max()
    write(f"RifleShot_{k}", fade(np.tanh(1.2 * y), .13, .40), .60)
for k in range(2):
    x = read(f"GunSlide_{k}"); e = low(np.abs(x), 60); a = int(np.argmax(e[:len(e) // 2])); m = a + int(np.argmin(e[a:a + int(.16 * R)])); print("cut at", m / R, "of", len(x) / R)
    write(f"RifleBack_{k}", fade(slower(x[:m], .84), .16, .06), .5); y = slower(x[m:], .80); y = y[onset(y):]; write(f"RifleHome_{k}", fade(y + .3 * low(y, 400) / max(np.abs(low(y, 400)).max(), 1e-6) * np.abs(y).max(), .22, .16), .72)
