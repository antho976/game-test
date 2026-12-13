"""Every sound in the flat, made from scratch. Struck things ring at the modes of their material, contact is filtered
noise, and all of it goes through the same small concrete room. Writes Saved/HomeSounds/S_*.wav (48 kHz mono)."""
import os, wave, numpy as np
R = 48000; OUT = os.path.join(os.path.dirname(__file__), "../../Saved/HomeSounds"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(31)

def t(sec): return np.arange(int(sec * R)) / R
def noise(sec): return rng.standard_normal(int(sec * R))
def band(x, lo, hi, soft=.25):
    """Keeps lo..hi Hz with soft edges."""
    f = np.fft.rfftfreq(len(x), 1 / R) + 1e-6; l = np.log2(f)
    g = 1 / (1 + np.exp(-(l - np.log2(lo)) / soft * 2)) / (1 + np.exp((l - np.log2(hi)) / soft * 2))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))
def env(sec, attack, decay): x = t(sec); return np.minimum(1, x / max(attack, 1e-5)) * np.exp(-np.maximum(0, x - attack) / decay)
def ring(sec, modes, jitter=.02):
    """modes: (Hz, loudness, seconds to die away). Each one is two close tones, so it shimmers like a real object."""
    x = t(sec); y = np.zeros(len(x))
    for f, a, d in modes:
        f *= 1 + rng.uniform(-jitter, jitter); d *= rng.uniform(.85, 1.15); a *= rng.uniform(.7, 1.2)
        y += a * np.exp(-x / d) * (np.sin(2 * np.pi * f * x) + .5 * np.sin(2 * np.pi * f * (1 + rng.uniform(.0015, .005)) * x + rng.uniform(0, 6)))
    return y
def click(sec, lo, hi, decay): return band(noise(sec), lo, hi) * env(sec, .0004, decay)
def at(y, x, when, gain=1.0):
    i = int(when * R); n = min(len(x), len(y) - i)
    if n > 0: y[i:i + n] += x[:n] * gain
    return y
def mix(*xs):
    y = np.zeros(max(map(len, xs)))
    for x in xs: y[:len(x)] += x
    return y
def unit(x): return x / (np.abs(x).max() + 1e-9)

# The room: a handful of early bounces off concrete and glass, then a short dull tail.
_n = int(.55 * R); _tail = band(rng.standard_normal(_n), 180, 4200) * np.exp(-np.arange(_n) / R / .11); _tail[:int(.012 * R)] = 0
ROOM = _tail / np.sqrt((_tail ** 2).sum()) * .55
for ms, g in ((7.3, .34), (11.9, -.26), (15.2, .22), (19.8, .17), (26.5, -.13), (33.1, .1)): ROOM[int(ms / 1000 * R)] += g
def room(x, wet=.5):
    n = len(x) + len(ROOM); m = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ROOM, m), m)[:n]
    y *= wet; y[:len(x)] += x; return y
def save(name, x, peak=.7, loop=False):
    x = np.asarray(x, float); x -= x.mean()
    if not loop:                                   # trim the silence, never leave a click at the end
        loud = np.nonzero(np.abs(x) > np.abs(x).max() * .0012)[0]; x = x[:min(len(x), loud[-1] + 400)]; n = min(len(x), 900); x[-n:] *= np.linspace(1, 0, n)
    x = x / np.abs(x).max() * peak
    with wave.open(f"{OUT}/S_{name}.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((x * 32767).astype("<i2").tobytes())
def many(name, make, n=4, peak=.7, wet=.5):
    for i in range(n): save(f"{name}_{i}", room(unit(make(i)), wet), peak)
def looped(x, fade=.6):
    """Folds the end over the start so the loop has no seam."""
    n = int(fade * R); k = np.linspace(0, 1, n); y = x[:-n].copy(); y[:n] = x[:n] * np.sqrt(k) + x[-n:] * np.sqrt(1 - k); return y

# ---------------------------------------------------------------- things meeting things
def thud(sec, f, decay, body=1.0): x = t(sec); return body * np.sin(2 * np.pi * (f * x + f * .35 * .02 * (1 - np.exp(-x / .02)))) * env(sec, .001, decay)
many("Ceramic", lambda i: ring(.5, [(1480 + 130 * i, 1, .035), (2960, .7, .028), (4420, .55, .020), (6900, .3, .012)]) + click(.5, 900, 9000, .003) * .9 + thud(.5, 210, .018, .7))
many("Glass", lambda i: ring(.9, [(2350 + 180 * i, 1, .11), (4120, .6, .08), (6480, .45, .05), (9300, .25, .03)]) + click(.9, 2500, 14000, .002) * .8)
many("Metal", lambda i: ring(1.1, [(640 + 45 * i, .8, .13), (1490, 1, .11), (2710, .7, .08), (4380, .5, .05), (6950, .25, .03)]) + click(1.1, 700, 8000, .004) + thud(1.1, 140, .02, .6))
many("Wood", lambda i: ring(.4, [(215 + 22 * i, 1, .028), (470, .8, .020), (910, .5, .013), (1700, .25, .008)]) + click(.4, 250, 3500, .005) * .9 + thud(.4, 95, .028, .9))
many("Plastic", lambda i: ring(.3, [(690 + 60 * i, 1, .012), (1520, .7, .009), (2900, .4, .006)]) + click(.3, 600, 6000, .004))
many("Stone", lambda i: click(.4, 180, 2600, .012) * 1.4 + thud(.4, 120, .02, .9) + ring(.4, [(1900, .25, .008)]))
def cloth(i): x = band(noise(.35), 250, 2600 + 300 * i); return x * env(.35, .03, .06) + thud(.35, 80, .03, .25)
many("Cloth", cloth, peak=.45, wet=.25)
def paper(i):
    y = band(noise(.4), 1500, 9000) * env(.4, .008, .05)
    for _ in range(14): at(y, click(.02, 2500, 12000, .0015), rng.uniform(0, .18), rng.uniform(.4, 1.5))
    return y + thud(.4, 160, .015, .4)
many("Paper", paper, peak=.5, wet=.3)
def shatter(parts, lo, hi, life, first):
    y = np.zeros(int(1.7 * R)); at(y, first, 0, 2.2)
    for _ in range(parts):                         # shards land later, lighter and higher
        w = rng.exponential(.16); f = rng.uniform(lo, hi)
        at(y, ring(.3, [(f, 1, life), (f * 2.31, .6, life * .7), (f * 3.9, .35, life * .4)]) + click(.3, lo, 14000, .0015) * .6, .012 + w, rng.uniform(.15, 1) * np.exp(-w * 2.2))
    return y
many("GlassBreak", lambda i: shatter(46, 2600, 7600, .035, click(.3, 1200, 15000, .014) + ring(.3, [(3100, .5, .03)])), 3, .85)
many("CeramicBreak", lambda i: shatter(26, 1200, 3900, .014, click(.3, 500, 9000, .012) + thud(.3, 170, .02)), 3, .85)
many("BulbPop", lambda i: at(click(.5, 1500, 14000, .006) * 2 + thud(.5, 320, .01), ring(.4, [(5200, .5, .05), (7900, .3, .03)]), .004), 2, .8)
many("Whoosh", lambda i: band(noise(.4), 220, 1500) * np.exp(-((t(.4) - .12) / .055) ** 2), 3, .4, .15)

# ---------------------------------------------------------------- switches and moving parts
def snap(i, big=1.0):
    y = click(.25, 900, 9000, .0025) + ring(.25, [(1750, .5, .007), (3300, .4, .005)])
    return at(y * .5, click(.2, 600, 7000, .003) + thud(.2, 260 / big, .009 * big, .8) + ring(.2, [(1300 / big, .6, .009), (2600, .4, .006)]), .011 + .002 * i)
many("Switch", snap, 3, .55, .35)
many("Breaker", lambda i: at(np.pad(snap(i, 2.2) * 1.6, (0, R // 3)), ring(.5, [(410, .7, .05), (980, .5, .04)]), .012), 2, .85)
def knob(i):
    y = np.zeros(int(.4 * R))
    for k in range(3): at(y, snap(i) * .6, k * .055 + rng.uniform(0, .006))
    return y
many("Knob", knob, 3, .4, .3)
many("Tap", lambda i: at(band(noise(.4), 300, 1800) * env(.4, .03, .05) * .3, snap(i), .09), 2, .4, .4)
def slide(sec, lo, hi, rattle=0.0):
    x = t(sec) / sec; y = band(noise(sec), lo, hi) * np.sin(np.pi * np.minimum(1, x * 1.1)) ** .7 * (1 + .35 * np.sin(2 * np.pi * 23 * t(sec)))
    for _ in range(int(rattle * 14)): at(y, click(.04, 900, 6000, .003), rng.uniform(.02, sec * .9), rng.uniform(.4, 1.4))
    return y
def creak(sec, f):                                  # stick and slip: a quick train of tiny taps through a wooden box
    n = int(sec * R); y = np.zeros(n); w = 0.0
    while w < sec * .9: y[int(w * R)] = rng.uniform(.5, 1); w += 1 / (f * (1 + .6 * np.sin(w * 7)) * rng.uniform(.9, 1.1))
    b = ring(.05, [(520, 1, .008), (1150, .7, .006), (2100, .4, .004)]); return np.convolve(y, b)[:n] * np.sin(np.pi * np.linspace(0, 1, n)) ** .6
def latch(heavy=1.0): return at(np.pad(click(.3, 500, 6000, .004), (0, R // 8)), thud(.3, 150 / heavy, .02 * heavy, 1.2) + ring(.3, [(720 / heavy, .6, .02 * heavy), (1660, .4, .015)]), .022)
def shut(f, heavy, metal=0.0):
    y = np.pad(thud(.6, f, .045 * heavy, 1.4) + click(.6, 150, 2200, .012 * heavy), (0, R // 8))
    at(y, latch(heavy), .014, .55)
    return at(y, ring(.4, [(430, metal, .10), (1120, metal * .7, .08)]), .014) if metal else y
many("DoorOpen", lambda i: at(np.pad(latch(1.5), (0, R)), creak(.8, 46), .12, .22), 2, .6)
many("DoorClose", lambda i: shut(62, 1.8, .35), 3, .9, .7)
many("DoorLocked", lambda i: at(at(np.pad(latch(1.2), (0, R // 2)), latch(1.3), .13, .9), latch(1.1), .24, .6), 2, .65)
many("CupboardOpen", lambda i: at(np.pad(click(.25, 400, 3500, .006), (0, R // 2)), creak(.4, 62), .04, .18), 2, .4)
many("CupboardClose", lambda i: shut(125, .8), 3, .7)
many("DrawerOpen", lambda i: slide(.42, 260, 2600, .6), 2, .4)
many("DrawerClose", lambda i: at(np.pad(slide(.16, 260, 2600, .3) * .4, (0, R // 2)), shut(110, .9), .13), 3, .7)
many("FridgeOpen", lambda i: at(band(noise(.6), 350, 2400) * env(.6, .02, .05), thud(.4, 95, .05) + ring(.4, [(310, .3, .04)]), .03), 2, .5)
many("FridgeClose", lambda i: mix(shut(74, 1.4), band(noise(.2), 250, 1200) * env(.2, .01, .03) * .6), 2, .75)
many("OvenOpen", lambda i: mix(at(np.pad(latch(1.1), (0, R // 2)), creak(.5, 90), .03, .2), ring(.5, [(380, .3, .12), (910, .2, .09)])), 2, .5)
many("OvenClose", lambda i: shut(98, 1.2, .9), 2, .8)
many("HatchOpen", lambda i: at(np.pad(snap(i, 1.4), (0, R // 2)), creak(.35, 120), .03, .25), 2, .4)
many("HatchClose", lambda i: shut(170, .7, 1.0), 2, .65)

# ---------------------------------------------------------------- steps
def step(lo, hi, f, decay, scuff, knock):
    def make(i):
        y = thud(.45, f * rng.uniform(.92, 1.08), decay, 1) + click(.45, lo, hi, .009) * .7
        at(y, thud(.3, f * 1.25, decay * .7, .5) + click(.3, lo, hi * 1.3, .007) * .5, rng.uniform(.065, .095))     # heel, then toe
        at(y, band(noise(.12), 900, 5000) * np.sin(np.linspace(0, np.pi, int(.12 * R))), .1, scuff)
        return y + (ring(.45, [(190 + 14 * i, knock, .03), (430, knock * .6, .018)]) if knock else 0)
    return make
many("StepWood", step(180, 1900, 78, .030, .05, .55), 6, .5)
many("StepStone", step(350, 4200, 92, .014, .10, 0), 6, .45, .9)
many("StepRug", step(90, 700, 64, .026, .03, 0), 6, .35, .25)

# ---------------------------------------------------------------- loops
def hum(sec, base, parts, hiss=0.0, lo=2000, hi=9000):
    x = t(sec); return sum(a * np.sin(2 * np.pi * base * k * x + rng.uniform(0, 6)) for k, a in parts) + hiss * band(noise(sec), lo, hi)
save("BulbHum", looped(hum(6.6, 100, ((1, .5), (2, 1), (3, .25), (5, .12)), .05)), .25, True)
save("TubeHum", looped(hum(6.6, 100, ((1, 1), (2, .7), (3, .6), (6, .4), (11, .16)), .12, 3000, 11000)), .35, True)
save("ScreenHum", looped(hum(6.6, 100, ((1, .6), (2, .3)), .10, 500, 4000)), .2, True)
save("HobHum", looped(hum(6.6, 50, ((1, .5), (2, 1), (4, .4), (6, .25)), .10, 1500, 6000) * (1 + .12 * np.sin(2 * np.pi * t(6.6) / 1.5))), .3, True)
save("Fridge", looped(hum(8.6, 50, ((1, 1), (2, .8), (3, .35), (4, .3), (7, .1)), .22, 120, 900) * (1 + .05 * np.sin(2 * np.pi * .5 * t(8.6)))), .4, True)
def drops(sec, per, lo, hi, dec):
    y = np.zeros(int(sec * R))
    for _ in range(int(sec * per)):
        f = np.exp(rng.uniform(np.log(lo), np.log(hi))); at(y, np.sin(2 * np.pi * f * (1 + t(.03) * 4) * t(.03)) * np.exp(-t(.03) / dec), rng.uniform(0, sec - .03), rng.exponential(.5))
    return y
save("TapRun", looped(band(noise(6.6), 500, 7000) * .5 + drops(6.6, 260, 450, 2400, .006) * .5 + band(noise(6.6), 120, 420) * .4), .5, True)
w = 14.6; gust = 1 + .35 * np.interp(t(w), np.linspace(0, w, 9), rng.uniform(-1, 1, 9))
save("RainGlass", looped((band(noise(w), 700, 6500) * .22 + drops(w, 190, 900, 5200, .0022) * 1.1 + drops(w, 22, 260, 700, .006) * 1.2) * gust, 1.2), .5, True)
save("RainFar", looped((band(noise(w), 160, 2400) * .6 + band(noise(w), 40, 160) * .8) * (2 - gust), 1.2), .4, True)
save("City", looped(band(noise(w), 35, 190, .5) * (1 + .5 * np.interp(t(w), np.linspace(0, w, 12), rng.uniform(-1, 1, 12))) + hum(w, 58, ((1, .05), (1.5, .03))), 1.5), .4, True)
save("Vent", looped(band(noise(8.6), 90, 800, .4) + hum(8.6, 41, ((1, .25), (2, .12)))), .3, True)

# The train: rumble that swells and falls, with paired wheel knocks, heard through glass. 11 s, same as it takes to pass.
x = t(11.5); swell = np.exp(-((x - 5.5) / 2.6) ** 2)
y = band(noise(11.5), 30, 260, .5) * 1.6 + band(noise(11.5), 400, 1900) * .25 + hum(11.5, 74, ((1, .25), (2, .12)))
for k in np.arange(.3, 11, .62):
    for d in (0, .14): at(y, thud(.3, 58, .05, 3) + click(.3, 200, 1300, .02) * 1.2, k + d)
save("Train_0", band(y * swell, 30, 1500, .5), .8)
print("sounds", len(os.listdir(OUT)), round(sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT)) / 1e6, 1), "MB")
