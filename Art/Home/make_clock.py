"""Prints the dial of the wall clock the tower's builders hung in every flat. No hands: they are meshes.
usage: python3 Art/Home/make_clock.py        writes Art/Home/Textures/T_Dial_D.png, 512, the whole dial 250 x 250 mm"""
import math, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
S = 2048; MM = S / 250
font = lambda mm: ImageFont.truetype(str(HERE.parent / "Fonts/BarlowCondensed-Medium.ttf"), round(mm * MM))


def noise(beta, seed, lo=1):
    r = np.random.default_rng(seed); n = 512; f = np.fft.rfft2(r.standard_normal((n, n))); k = np.hypot(np.fft.fftfreq(n)[:, None] * n, np.fft.rfftfreq(n)[None] * n); k[0, 0] = 1
    a = np.where(k >= lo, k ** (-beta / 2), 0); a[0, 0] = 0; v = np.fft.irfft2(f * a, (n, n)); return (v - v.mean()) / v.std()
step = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


def edge(angle, half, r):
    """Where a line from the middle meets a rounded square, so that the minutes follow the shape of the case."""
    c, s = math.sin(angle), -math.cos(angle); lo, hi = 0, half * 1.5
    for _ in range(40):
        m = (lo + hi) / 2; qx, qy = abs(c * m) - half + r, abs(s * m) - half + r; out = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r; lo, hi = (lo, m) if out > 0 else (m, hi)
    return lo, c, s


im = Image.new("L", (S, S), 0); d = ImageDraw.Draw(im); mid = S / 2; red = Image.new("L", (S, S), 0); e = ImageDraw.Draw(red)
at = lambda q, c, s: (mid + q * c * MM, mid + q * s * MM)
for i in range(60):
    q, c, s = edge(math.tau * i / 60, 112, 46); big = i % 5 == 0; l, w = (11, 3.4) if big else (5.5, 1.0)
    d.line([at(q - l, c, s), at(q, c, s)], fill=255, width=round(w * MM))
for h in range(1, 13):
    q, c, s = edge(math.tau * h / 12, 83, 40); x, y = at(q, c, s); d.text((x, y), str(h), font=font(31), fill=255, anchor="mm")
d.text((mid, mid + 36 * MM), "HALDEN HOUSING", font=font(6.2), fill=215, anchor="mm"); d.text((mid, mid + 43.5 * MM), "CIRCUIT 31", font=font(5.0), fill=190, anchor="mm")
d.line([(mid - 9 * MM, mid + 49 * MM), (mid + 9 * MM, mid + 49 * MM)], fill=170, width=round(.5 * MM))
ink = np.asarray(im.filter(ImageFilter.GaussianBlur(1.5)).resize((512, 512), Image.LANCZOS), float) / 255
yy, xx = np.mgrid[0:512, 0:512] / 511.0; r = np.hypot(xx - .5, yy - .5); n1, n2 = noise(2.4, 1), noise(.9, 2, 30)
c = np.array([216, 205, 178.]) / 255 * (1 + .012 * n1 + .008 * n2)[..., None]
# The lacquer has gone yellow, most at the rim where the dust gets in, and there is a tide mark from the year the ceiling leaked.
old = np.clip(step(.34, .62, r) * .6 + .08 * n1 + .25 * step(.75, 1, yy), 0, 1); c = c * (1 - old[..., None] * np.array([.10, .18, .36]))
tide = yy + .030 * np.sin(xx * 7 + .6) + .010 * noise(3.2, 4); c = c * (1 - (.12 * np.exp(-((tide - .845) / .006) ** 2) + .05 * step(.845, .86, tide))[..., None] * np.array([.7, 1, 1.5]))
fleck = step(3.0, 3.8, noise(1.3, 5, 12)); ink = ink * (1 - .55 * step(1.4, 2.6, noise(1.4, 6, 10))) ; c = c * (1 - .35 * fleck[..., None])
c = c * (1 - ink[..., None]) + np.array([34, 38, 35.]) / 255 * ink[..., None]
Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)).save(HERE / "Textures/T_Dial_D.png"); print("dial done")
