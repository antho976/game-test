"""Draws the page in the sketchbook: a tower in the rain, seen from outside, and one window with a lamp in it.
usage: python3 Art/Home/make_sketch.py

Writes Art/Home/Textures/T_Sketch_D.png   1024: the drawn page on the left 720 pixels, the empty page beside it squeezed into the rest
Everything is made of separate strokes. A stroke is as dark as the hand leans on it, and the paper's tooth breaks it up."""
import math, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parent / "Textures"
W, H, PAGE = 1440, 2048, 720                                       # drawn at twice its size; units below are page widths, y down, the page is 1.414 high
rng = np.random.default_rng(12)
A4 = 297 / 210
yy, xx = np.mgrid[0:H, 0:W]; X, Y = xx / W, yy / H * A4


def noise(h, w, beta, seed, lo=1, stretch=(1, 1)):
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((h, w))); fy = np.fft.fftfreq(h)[:, None] * h * stretch[1]; fx = np.fft.rfftfreq(w)[None] * w * stretch[0]
    k = np.hypot(fx, fy); k[0, 0] = 1; a = np.where(k >= lo, k ** (-beta / 2), 0); a[0, 0] = 0; v = np.fft.irfft2(f * a, (h, w)); return (v - v.mean()) / v.std()
step = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def box(cx, cy, w, h, r):
    """Distance to a rounded rectangle, negative inside."""
    qx, qy = np.abs(X - cx) - w / 2 + r, np.abs(Y - cy) - h / 2 + r; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


TOOTH = noise(H, W, .55, 3, 90) * .6 + noise(H, W, 1.2, 4, 30) * .5
graphite = np.zeros((H, W))


def leave(layer, soft=.9):
    """Puts a layer of strokes on the paper: heavy ones fill the tooth, light ones only touch the top of it."""
    global graphite
    a = np.asarray(layer.filter(ImageFilter.GaussianBlur(soft)), float) / 255; graphite = 1 - (1 - graphite) * (1 - np.clip(a * step(-1.5 + .4 * (1 - a), 1.3, TOOTH + 3.0 * a - .50), 0, 1) * .88)


def hatch(tone, angle, gap=.0062, length=.060, dark=1.0, wide=3, bend=.004, seed=0):
    """Covers a tone with rows of short strokes from a moving hand. Each stroke presses as hard as the tone under it asks."""
    r = np.random.default_rng(seed); layer = Image.new("L", (W, H)); d = ImageDraw.Draw(layer); c, s = math.cos(angle), math.sin(angle); R = .95
    for row in np.arange(-R, R, gap):
        at = -R - r.random() * length
        while at < R:
            l = length * r.uniform(.65, 1.3); off = row + r.normal(0, gap * .22); tilt = r.normal(0, .035); p = r.uniform(.72, 1.12); n = max(5, int(l / .006)); b = r.normal(bend, bend * .6); pts = []
            for i in range(n + 1):
                t = i / n; u, v = at + l * t, off + (t - .5) * l * tilt + b * 4 * t * (1 - t); pts.append((.5 + u * c - v * s, A4 / 2 + u * s + v * c, p * (1 - .55 * abs(2 * t - 1) ** 3)))
            for (x0, y0, p0), (x1, y1, _) in zip(pts, pts[1:]):
                i, j = int((y0 + y1) / 2 / A4 * H), int((x0 + x1) / 2 * W)
                if 0 <= i < H and 0 <= j < W and tone[i, j] > .03: d.line([(x0 * W, y0 * W), (x1 * W, y1 * W)], fill=int(np.clip(255 * p0 * tone[i, j] * dark, 0, 255)), width=wide)
            at += l * r.uniform(.86, 1.02)
    leave(layer)


def lines(paths, dark=.6, wide=3, again=1, shake=.0012, seed=0):
    """Drawn outlines. `again` goes over each one, never quite in the same place."""
    r = np.random.default_rng(seed)
    for k in range(again):
        layer = Image.new("L", (W, H)); d = ImageDraw.Draw(layer)
        for path in paths:
            P = [np.array(p, float) for p in path]; run = []
            for a, b in zip(P, P[1:]): n = max(2, int(np.linalg.norm(b - a) / .012)); run += [a + (b - a) * i / n for i in range(n)]
            run.append(P[-1]); w = np.cumsum(r.normal(0, shake * .35, (len(run), 2)), 0); w -= np.linspace(0, 1, len(run))[:, None] * w[-1]; off = r.normal(0, shake, 2); lean = r.uniform(.7, 1.1)
            q = [p + e + off for p, e in zip(run, w)]
            for i, (a, b) in enumerate(zip(q, q[1:])): d.line([tuple(a * W), tuple(b * W)], fill=int(np.clip(255 * dark * lean * (.75 + .25 * math.sin(i * .35 + k * 2 + lean * 9)), 0, 255)), width=wide)
        leave(layer, .8)


def rounded(cx, cy, w, h, r, n=6):
    p = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1): a = math.pi / 2 * (k + i / n); p.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return p + p[:1]


def draw():
    # The wall runs away to the left a little: windows get smaller and closer, and the rows sink toward the right.
    frame = step(.0, .012, -box(.5, A4 / 2, .80, 1.13, .004) + .004 * noise(H, W, 1.6, 8, 6)); lit = (.565, .735); ww, wh = .360, .262; others = []
    for j in range(-2, 3):
        for i in range(-2, 2):
            if (i, j) == (0, 0): continue
            others.append((lit[0] + i * .455 + .002 * j, lit[1] + j * .335 + .010 * i, ww * (1 if i else 1), wh))
    glow = np.exp(-(np.hypot((X - lit[0]) / 1.15, Y - lit[1] + .02) / .235) ** 2)
    wall = .62 + .05 * noise(H, W, 2.4, 9, 2) + .16 * (Y / A4) - .66 * glow + .12 * step(.5, 0, X); win = box(*lit, ww, wh, .050); inside = win < 0
    joint = np.zeros((H, W))
    for j in range(-3, 4): joint = np.maximum(joint, np.exp(-((Y - (lit[1] + .168 + j * .335) - .022 * (X - lit[0])) / .0035) ** 2))             # the poured floors
    for i in range(-2, 3): joint = np.maximum(joint, np.exp(-((X - (lit[0] + .228 + i * .455)) / .0030) ** 2) * .8)
    tone = np.clip(wall, .05, .9); dark = np.zeros((H, W)); drips = np.zeros((H, W))
    for k in range(46):                                                                  # water has drawn long stains under the sills
        x, j = rng.random(), rng.integers(-2, 3); top = lit[1] + j * .335 + wh / 2 + .012; l = rng.uniform(.03, .13); drips = np.maximum(drips, np.exp(-((X - x - .002 * np.sin(Y * 60 + k)) / rng.uniform(.002, .006)) ** 2) * step(top - .004, top + .01, Y) * step(top + l, top + l * .3, Y))
    tone = np.clip(tone + .40 * joint + .34 * drips * (1 - .6 * glow), 0, 1)
    for cx, cy, w, h in others:
        b = box(cx, cy, w, h, .050); tone = np.where(b < .016, .34 + .2 * (Y / A4) - .2 * glow, tone); dark = np.where(b < 0, 1.05 - .16 * step(.2, 1.2, noise(H, W, 2, 11, 2)) - .25 * np.exp(-(((X - cx) * .9 + (Y - cy) + .03) / .018) ** 2), dark)
    tone = np.where(win < .017, np.where(Y > lit[1] + wh * .42, .05, .16), tone)                          # the steel round the window catches its light
    # The room: a wall, a window frame, the lamp over a table, a shelf with books, a plant.
    lx, ly = lit[0] + .020, lit[1] - .034; room = .30 - .34 * np.exp(-(np.hypot(X - lx, (Y - ly - .05) * 1.1) / .105) ** 2) + .16 * step(.06, .16, np.abs(X - lx)) + .16 * step(ly - .005, ly - .06, Y)
    beam = np.abs(X - lx) < .030 + (Y - ly) * .85; room = np.where((Y > ly + .012) & beam, room * .28, room)
    table = (np.abs(X - lx) < .105) & (Y > lit[1] + .066) & (Y < lit[1] + .078); room = np.where(table, .70, room); below = (np.abs(X - lx) < .100) & (Y >= lit[1] + .078); room = np.where(below, .62, room)
    curtain = (X < lit[0] - ww * .345) & inside; room = np.where(curtain, .46 + .26 * np.sin(X * 520 + 1.5 * np.sin(Y * 9)), room); shade = (Y < ly + .012) & (Y > ly - .030) & (np.abs(X - lx) < .012 + .034 * np.clip((Y - ly + .030) / .042, 0, 1) ** .7); room = np.where(shade, .90, room)
    shelf = (np.abs(Y - (lit[1] - .035)) < .0035) & (X > lit[0] + .092) & (X < lit[0] + .166); room = np.where(shelf, .8, room)
    room = np.where(inside, np.clip(room, 0, .95), 0)
    rain = np.zeros((H, W))                                                              # pale streaks left out of the hatching, as if taken back with an eraser
    r = np.random.default_rng(15); im = Image.new("L", (W, H)); d = ImageDraw.Draw(im)
    for _ in range(230): x, y, l = r.uniform(-.1, 1.1), r.uniform(0, A4), r.uniform(.04, .13); d.line([(x * W, y * W), ((x - .16 * l) * W, (y + l) * W)], fill=int(r.uniform(130, 255)), width=int(r.integers(4, 8)))
    rain = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), float) / 255
    hold = frame * (1 - .92 * rain)
    hatch(tone * hold * ~inside * .80, math.radians(-52), .0058, .070, seed=1); hatch(np.clip(tone - .20, 0, 1) * hold * ~inside, math.radians(-38), .0064, .055, seed=2); hatch(np.clip(tone - .42, 0, 1) * 1.5 * hold * ~inside, math.radians(24), .0070, .050, seed=3)
    for k, (a, g) in enumerate(((-58, .0046), (-30, .0050), (18, .0056))): hatch(dark * frame * (1 - .70 * rain), math.radians(a), g, .045, .92 - .12 * k, seed=10 + k)
    hatch(room * .9 * frame, math.radians(-60), .0040, .026, wide=2, seed=21); hatch(np.clip(room - .25, 0, 1) * 1.2 * frame, math.radians(-20), .0042, .022, wide=2, seed=22); hatch(np.clip(room - .55, 0, 1) * 2 * frame, math.radians(40), .0040, .018, wide=2, seed=23)
    global graphite
    graphite = graphite * (1 - .82 * rain * (win > .02) * frame)
    # Outlines last.
    edge = lambda p: [q for q in p if .10 < q[0] < .90 and .147 < q[1] < 1.265]
    out = [rounded(cx, cy, w + g, h + g, .050 + g / 2) for cx, cy, w, h in others for g in (0, .030)]; out = [[q for q in p] for p in out]; keep = []
    for p in out:
        run = []
        for q in p + [(9, 9)]:
            if .102 < q[0] < .898 and .145 < q[1] < 1.268: run.append(q)
            else:
                if len(run) > 1: keep.append(run)
                run = []
    lines(keep, .50, 3, 2, seed=31); lines([rounded(*lit, ww, wh, .050), rounded(*lit, ww + .034, wh + .034, .067)], .72, 3, 2, seed=32)
    lines([[(lx, lit[1] - wh / 2), (lx, ly - .030)], [(lx - .047, ly + .013), (lx - .040, ly - .008), (lx - .022, ly - .025), (lx, ly - .031), (lx + .022, ly - .025), (lx + .040, ly - .008), (lx + .047, ly + .013), (lx - .047, ly + .013)], [(lx - .105, lit[1] + .066), (lx + .105, lit[1] + .066)], [(lx - .030, lit[1] + .064), (lx - .030, lit[1] + .046), (lx - .016, lit[1] + .046), (lx - .016, lit[1] + .064)], [(lx + .035, lit[1] + .064), (lx + .035, lit[1] + .034), (lx + .039, lit[1] + .026), (lx + .039, lit[1] + .018), (lx + .044, lit[1] + .018), (lx + .044, lit[1] + .026), (lx + .048, lit[1] + .034), (lx + .048, lit[1] + .064)], [(lit[0] + .079, lit[1] - wh / 2), (lit[0] + .079, lit[1] + wh / 2)]], .80, 3, 2, .0007, seed=33)
    lines([[(lx - .010, ly + .016), (lx - .006, ly + .022), (lx + .006, ly + .022), (lx + .010, ly + .016)]], .5, 2, 1, .0004, seed=34)
    q = np.random.default_rng(35); bx, row = lit[0] + .098, []
    for t, h in ((.008, .036), (.006, .031), (.009, .038), (.007, .033), (.010, .029)): row.append([(bx, lit[1] - .038), (bx, lit[1] - .038 - h), (bx + t, lit[1] - .038 - h), (bx + t, lit[1] - .038)]); bx += t + .0012
    lines(row + [[(b[1][0] + .003, b[1][1] + .004), (b[1][0] + .003, b[0][1])] for b in row[::2]], .75, 3, 2, .0004, seed=45); lines([[(lit[0] - .5 + i * .05, lit[1] + .150 + q.normal(0, .002)), (lit[0] - .46 + i * .05, lit[1] + .152)] for i in range(20) if .11 < lit[0] - .5 + i * .05 < .86], .35, 2, 1, seed=36)
    fall = []
    for _ in range(95):                                                                  # rain in front of everything: quick, almost straight, let go at the end
        x, y, l = q.uniform(.08, .95), q.uniform(.12, 1.20), q.uniform(.03, .09)
        if box(*lit, ww + .02, wh + .02, .05)[int(np.clip(y / A4 * H, 0, H - 1)), int(np.clip(x * W, 0, W - 1))] > 0: fall.append([(x, y), (x - .16 * l, y + l)])
    lines(fall, .62, 3, 1, .0006, seed=37); lines([rounded(.5, A4 / 2, .803, 1.133, .004, 2)], .40, 2, 2, .0020, seed=38)
    s = np.random.default_rng(40); name = [[(.797, 1.286), (.796, 1.318), (.813, 1.316)], [(.822, 1.300), (.822, 1.317)], [(.834, 1.286), (.833, 1.317)], [(.842, 1.301), (.848, 1.317), (.857, 1.300)], [(.857, 1.300), (.848, 1.332), (.838, 1.330)]]; lines(name, .60, 3, 1, .0006, seed=41)      # Lily


def paper(h, w, seed):
    c = np.array([142, 137, 125.]) / 255 * (1 + .010 * noise(h, w, 1.0, seed, 40) + .007 * noise(h, w, 2.4, seed + 1))[..., None]
    u = np.linspace(0, 1, w); age = step(.07, 0, np.minimum(u, 1 - u))[None].repeat(h, 0); return c * (1 - .06 * age[..., None] * np.array([.5, .8, 1.3]))                    # old at the edges


if __name__ == "__main__":
    draw(); page = paper(H, W, 50); smear = .10 * step(.4, 2.2, noise(H, W, 2.3, 52, 2, (1, 1.6))) * np.exp(-((X - .80) / .30) ** 2 - ((Y - 1.10) / .38) ** 2)          # where the side of a hand has been
    lead = (1 - (1 - np.clip(graphite + smear, 0, 1)) ** 1.5)[..., None]; page = page * (1 - lead) + np.array([.070, .070, .076]) * lead
    blank = paper(H, 608, 60); ghost = noise(H, 608, 1.0, 61, 12) * .012 + .035 * step(.8, 2.6, noise(H, 608, 2.2, 62, 2)); blank = blank * (1 - np.clip(ghost, 0, 1)[..., None])                              # the back of the sheet before: a little of it has rubbed off
    out = np.concatenate([page, blank], 1); Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(OUT / "T_Sketch_D.png"); print("sketch done")
