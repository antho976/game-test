"""Sets and prints the open spread of "The Lamplighter of Quay Nine" (an invented book by an invented author, Ines Mere).
usage: python3 Art/Home/make_book.py [folder for a quick look]

Writes Art/Home/Textures/T_BookPage_D.png   the spread squeezed into a 2048 square, for SM_BookOpen
       Art/Home/Reading/LamplighterSpread.png   the same spread in its own proportions (2896 x 2048), for the reading screen
Type: C059, URW's Century Schoolbook (gsfonts, AGPL with the font embedding exception). Only the printed picture ships, not the font."""
import math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = pathlib.Path(__file__).resolve().parent
F = "/usr/share/fonts/gsfonts/C059-"
W, H = 4096, 2896                                  # the spread, 290 x 205 mm
MM = W / 290; PW = W // 2
rng = np.random.default_rng(9)
mm = lambda v: v * MM
font = lambda pt, style="Roman": ImageFont.truetype(F + style + ".otf", round(pt * .3528 * MM))

PASSAGE = ["Every night the lamplighter climbed the ninety steps of Quay Nine, and every night he counted them aloud, so the dark would know somebody was coming.",
           "“Why do you count?” asked the girl. “The steps don’t change.”",
           "“No,” he said. “But one night I might.”",
           "She thought about that for eleven steps.",
           "“If you change,” she said, “I’ll count for you. Then you’ll know which way is home.”"]


def noise(h, w, beta, seed, lo=1, stretch=(1, 1)):
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((h, w))); fy = np.fft.fftfreq(h)[:, None] * h * stretch[1]; fx = np.fft.rfftfreq(w)[None] * w * stretch[0]
    k = np.hypot(fx, fy); k[0, 0] = 1; a = np.where(k >= lo, k ** (-beta / 2), 0); a[0, 0] = 0; v = np.fft.irfft2(f * a, (h, w)); return (v - v.mean()) / v.std()
step = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


# ================================================================ the engraving

def engraving(w, h):
    """Ink coverage 0..1. Tone is laid first, then every region is cut into lines that swell where it is dark, as a burin does."""
    S = 2; w, h = w * S, h * S; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X, Y = xx / w, yy / w; A = h / w      # units: picture widths
    def mask(*polys, lines=(), dots=()):
        im = Image.new("L", (w, h)); d = ImageDraw.Draw(im)
        for p in polys: d.polygon([(x * w, y * w) for x, y in p], fill=255)
        for p, t in lines: d.line([(x * w, y * w) for x, y in p], fill=255, width=max(1, round(t * w)), joint="curve"); [d.ellipse([x * w - t * w / 2, y * w - t * w / 2, x * w + t * w / 2, y * w + t * w / 2], fill=255) for x, y in p]
        for x, y, rx, ry in dots: d.ellipse([(x - rx) * w, (y - ry) * w, (x + rx) * w, (y + ry) * w], fill=255)
        return np.asarray(im, np.float32) / 255
    def curve(pts, n=10):                                     # a soft line through points
        P = [pts[0]] + list(pts) + [pts[-1]]; out = []
        for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
            for i in range(n): t = i / n; out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
        return out + [pts[-1]]
    n1, n2 = noise(h, w, 2.4, 1), noise(h, w, 1.6, 2, 8)
    LX, LY = .700, .262                                       # the flame
    r = np.hypot(X - LX, Y - LY); glow = np.exp(-(r / .20) ** 1.3)
    tone, ang, pitch = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32), np.full((h, w), .0062, np.float32)
    phase = None
    def lay(m, t, a, p=.0062):
        nonlocal tone
        on = m > .5; tone[on] = (t if np.ndim(t) else np.full((h, w), t))[on]; ang[on] = a; pitch[on] = p
    sea = .905
    # Sky, sea, the far shore.
    lay(np.ones((h, w)), np.clip(.80 - .34 * (Y / sea) ** 2 + .02 * n1 - 1.02 * glow, .0, .9), 0)
    cloud = step(.2, 1.3, noise(h, w, 2.6, 5, 2, (1.9, .42))); tone = np.clip(tone - .26 * cloud * (Y < sea), 0, 1)
    moon = mask(dots=[(.165, .170, .042, .042)]); halo = np.exp(-(np.hypot(X - .165, Y - .170) / .085) ** 2); tone = np.clip(tone - .45 * halo, 0, 1); tone[moon > .5] = .02
    tone[(moon > .5) & (np.hypot(X - .148, Y - .160) > .048)] = .22
    shore = [(0, sea), (0, .835)]; x = 0.; q = np.random.default_rng(12)
    while x < .62: b = q.uniform(.018, .05); t = sea - q.uniform(.022, .082); shore += [(x, t), (x + b * .5, t - (.012 if q.random() < .5 else 0)), (x + b, t)]; x += b
    shore += [(.62, sea)]; lay(mask(shore), .86, math.pi / 2, .0052)
    lit = mask(*[[(a, b), (a + .005, b), (a + .005, b + .007), (a, b + .007)] for a, b in [(q.uniform(.01, .56), sea - q.uniform(.012, .030)) for _ in range(26)]]); tone[lit > .5] = 0
    water = Y > sea; glitter = np.exp(-((X - .165) / (.035 + .25 * (Y - sea))) ** 2) * (.5 + .5 * np.sign(np.sin(Y * 420 + 5 * n1 + X * 16))) ; lay(water.astype(np.float32), np.clip(.66 + .07 * n1 - .62 * glitter, 0, .9), 0, .0070)
    # Two ships lying at the quay: masts, yards, stays.
    for sx, s in ((.275, 1.0), (.425, .72)):
        base = sea + .020; hull = curve([(sx - .105 * s, base - .032 * s), (sx - .085 * s, base + .004), (sx, base + .012 * s), (sx + .085 * s, base + .004), (sx + .118 * s, base - .040 * s)]); lay(mask(hull + [(sx + .06 * s, base - .022 * s), (sx - .05 * s, base - .020 * s)]), .93, .12, .0052)
        L = []
        for k, hgt in ((-.055, .30), (.002, .36), (.058, .28)):
            m, top = sx + k * s, base - hgt * s; L.append(([(m, base - .02 * s), (m, top)], .0042 * s))
            for j, yw in ((.26, .052), (.50, .043), (.74, .030)): yy_ = base - .02 * s - (hgt - .02) * s * (j + .12); L.append(([(m - yw * s, yy_ + .003), (m + yw * s, yy_ - .003)], .0034 * s)); L.append(([(m - yw * s * .92, yy_ + .006), (m - yw * s * .4, yy_ + .010), (m + yw * s * .3, yy_ + .009), (m + yw * s * .92, yy_)], .0052 * s))
            for e in (-.10, .10): L.append(([(m, top + .02 * s), (m + e * s, base - .022 * s)], .0012))
        lay(mask(lines=L), .97, .3, .0050)
    # The quay: ninety steps going up to the right, a wall of big stones below them, a wall at the back above.
    n = 17; sx0, sy0, sx1, sy1 = -.02, 1.262, 1.02, .645; dx, dy = (sx1 - sx0) / n, (sy1 - sy0) / n; foot = []
    for k in range(n): foot += [(sx0 + k * dx, sy0 + k * dy), (sx0 + k * dx, sy0 + (k + 1) * dy)]
    foot += [(sx1, sy1)]; ox, oy = .034, -.074
    wall = mask(foot + [(1.02, A + .1), (-.02, A + .1)]); fall = np.exp(-(r / .55) ** 2)
    sty = (Y - 1.262 - (X + .02) * (sy1 - sy0) / (sx1 - sx0)); rows = np.floor(Y / .062); offx = np.mod(rows * .5, 1) * .118 + .02 * np.sin(rows * 3.1)
    bx, by = np.mod(X + offx, .118) / .118, np.mod(Y, .062) / .062; cell = np.floor((X + offx) / .118); rnd = np.mod(np.sin(cell * 12.9 + rows * 78.2) * 43758.5, 1)
    lay(wall, np.clip(.62 + .16 * (rnd - .5) + .05 * n2 + .22 * step(.0, .5, sty) - .26 * fall + .10 * by, .1, .93), .55, .0064)
    joint = (wall > .5) & ((by < .055) | (bx < .030)); lip = (wall > .5) & ((by > .055) & (by < .13) | (bx > .030) & (bx < .060))
    tone[lip] -= .26; tone[joint] = .98
    # Parapet wall behind the steps, its coping running up with them.
    top = [(-.02, 1.048), (1.02, .410)]; par = mask([top[0], top[1], (1.02, sy1 + oy), (-.02, sy0 + oy)] ); k2 = (Y - (1.048 + (X + .02) * (.410 - 1.048) / 1.04))
    lay(par, np.clip(.50 + .07 * n1 + .05 * n2 + .9 * k2 - .55 * fall, .06, .9), -.55, .0060); cope = (par > .5) & (k2 < .020); tone[cope] = .10; tone[(par > .5) & (k2 > .020) & (k2 < .0245)] = 1
    for k in range(9): xj = .02 + k * .118; jm = (par > .5) & (np.abs(X - xj) < .0012) & (k2 > .02); tone[jm] = .95
    # Treads and risers, lit from above.
    for k in range(n):
        x0, y0 = sx0 + k * dx, sy0 + (k + 1) * dy; x1 = x0 + dx; near = math.exp(-(math.hypot(x0 - LX, y0 - LY) / .62) ** 2)
        tread = mask([(x0, y0), (x1, y0), (x1 + ox, y0 + oy), (x0 + ox, y0 + oy)]); lay(tread, np.clip(.24 - .30 * near + .03 * n2, .0, .5), 0, .0058)
        riser = mask([(x0, y0 - dy), (x0, y0), (x0 + ox, y0 + oy), (x0 + ox, y0 - dy + oy)]); lay(riser, np.clip(.86 - .16 * near + .04 * n2, .1, .95), math.pi / 2, .0054)
    edges = mask(lines=[(foot, .0026)]); tone[edges > .5] = 1; nose = mask(lines=[([(sx0 + k * dx, sy0 + (k + 1) * dy + .0042), (sx0 + (k + 1) * dx, sy0 + (k + 1) * dy + .0042)], .0034) for k in range(n)]); tone[nose > .5] = .05
    # The lamp on its iron post.
    px = LX; lay(mask(lines=[([(px, .335), (px, .770)], .0125)]), .95, 0, .0050)
    lay(mask([(px - .021, .770), (px + .021, .770), (px + .027, .800), (px - .027, .800)], [(px - .014, .700), (px + .014, .700), (px + .019, .770), (px - .019, .770)], [(px - .013, .345), (px + .013, .345), (px + .008, .372), (px - .008, .372)], lines=[([(px - .048, .392), (px + .048, .392)], .0060)], dots=[(px - .050, .392, .0062, .0062), (px + .050, .392, .0062, .0062), (px, .55, .011, .007), (px, .392, .010, .012)]), .95, 0, .0050)
    light = (X > px - .0045) & (X < px - .0010) & (mask(lines=[([(px, .40), (px, .765)], .0125)]) > .5); tone[light] = .1
    cage = [(px - .034, .200), (px + .034, .200), (px + .022, .335), (px - .022, .335)]; g = mask(cage); tone[g > .5] = 0
    lay(mask([(px - .047, .200), (px + .047, .200), (px + .022, .168), (px - .022, .168)], [(px - .014, .168), (px + .014, .168), (px + .010, .150), (px - .010, .150)], [(px - .026, .335), (px + .026, .335), (px + .015, .350), (px - .015, .350)], lines=[([cage[0], cage[3]], .0042), ([cage[1], cage[2]], .0042), ([(px, .200), (px, .232)], .0030), ([(px - .034, .200), (px + .034, .200)], .005)], dots=[(px, .143, .0055, .0075)]), .97, 0, .0046)
    flame = mask(curve([(px, .232), (px + .010, .262), (px + .007, .284), (px, .292), (px - .008, .284), (px - .009, .264), (px, .232)])); rim = np.asarray(Image.fromarray((flame * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5 if S == 1 else 9)), np.float32) / 255
    tone[(rim > .5) & (flame < .5)] = .85; tone[flame > .5] = 0
    # ---- the two of them. He is a step below the lamp, pole up; she is three steps below him.
    def figure(parts, a=.5, t=.84, p=.0050, rimlight=.0052, soft=None):
        m = mask(*[curve(q, 6) if c else q for q, c in parts]); on = m > .5
        out = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * S + 1)), np.float32) / 255
        cut = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(6 * S + 1)), np.float32) / 255
        tone[(cut > .5) & ~on] = np.minimum(tone[(cut > .5) & ~on], .06)                # a clean edge round them, as engravers leave
        lay(m, t, a, p)
        sh = np.roll(np.roll(m, int(rimlight * w), 0), -int(rimlight * w * .9), 1); tone[on & (sh < .5)] = .04       # lit side
        tone[(out > .5) & ~on] = .97
        return m
    ux, uy = .480, .905                                        # his feet
    P = lambda *q: [(ux + a * 1.16, uy - b * 1.16) for a, b in q]
    figure([(P((.030, .0), (.034, .05), (.030, .115), (.062, .118), (.072, .052), (.066, .006), (.098, .002), (.098, -.008), (.032, -.008)), 0)], .2, .92)           # the leg behind
    figure([(P((-.030, -.052), (-.024, .02), (-.012, .100), (.030, .105), (.016, .030), (.004, -.040), (.034, -.046), (.034, -.056), (-.030, -.056)), 0)], .2, .9)
    coat = P((-.052, .062), (-.040, .140), (-.034, .215), (-.016, .262), (.012, .280), (.040, .268), (.056, .232), (.060, .170), (.074, .100), (.082, .064), (.040, .050), (.0, .054)); figure([(coat, 1)], .75, .80)
    fold = mask(lines=[(P((.008, .255), (.016, .160), (.020, .062)), .0030), (P((-.018, .150), (-.026, .070)), .0022), (P((.046, .160), (.056, .070)), .0022), (P((-.030, .158), (.058, .166)), .0046)]); tone[fold > .5] = 1
    figure([(P((.020, .258), (.052, .250), (.092, .300), (.118, .352), (.104, .364), (.070, .322), (.030, .282)), 0)], 1.2, .74)                                    # the arm that lifts the pole
    crook = mask(lines=[(curve(P((-.020, .236), (-.030, .190), (-.004, .176), (.030, .188))), .0030)]); tone[crook > .5] = .02
    figure([(P((.026, .196), (.040, .202), (.050, .190), (.044, .178), (.028, .180)), 1)], .2, .10, rimlight=.001)
    figure([(P((-.006, .286), (.030, .292), (.036, .276), (-.004, .266)), 0), (P((-.010, .282), (-.052, .262), (-.086, .268), (-.082, .252), (-.048, .246), (-.004, .268)), 1)], 1.4, .45)   # scarf, blown back
    head = P((-.006, .290), (-.010, .318), (.004, .340), (.026, .342), (.038, .326), (.044, .314), (.038, .308), (.036, .294), (.020, .286)); figure([(head, 1)], .1, .34)
    figure([(P((-.020, .322), (-.016, .350), (.010, .366), (.036, .356), (.044, .338), (.064, .328), (.062, .322), (.034, .330), (.004, .326)), 1)], .2, .88)          # cap
    beard = mask(curve(P((.030, .306), (.036, .296), (.026, .280), (.008, .284), (.004, .304), (.016, .306)), 6)); lay(beard, .74, 1.3, .0046); eye = mask(lines=[(P((.026, .3225), (.034, .3215)), .0026), (P((.030, .302), (.037, .3035)), .0022), (P((.008, .318), (.011, .308)), .0022)], dots=[]); tone[eye > .5] = 1
    nose_ = P((.037, .322), (.0475, .3105), (.037, .307)); figure([(nose_, 0)], .1, .12, rimlight=.001); tone[mask([P((.030, .321), (.038, .321), (.041, .309), (.030, .308))][0]) > .5] = .04
    hook = P((.030, .170), (.056, .230), (.112, .356), (.172, .492)); lay(mask(lines=[(hook, .0062)]), .96, .2, .0050); e = hook[-1]; lay(mask(lines=[(curve([e, (e[0] + .004, e[1] - .018), (e[0] + .018, e[1] - .020), (e[0] + .020, e[1] - .008)]), .0040)]), .97, 0, .0050)
    hl = mask(lines=[([(a + .0012, b - .0012) for a, b in hook], .0016)]); tone[hl > .5] = .05
    gx, gy = .2015, 1.040                                       # the girl, looking up at him
    G = lambda *q: [(gx + a * 1.18, gy - b * 1.18) for a, b in q]
    figure([(G((-.018, -.004), (-.016, .050), (.002, .050), (.002, .006), (.016, .004), (.016, -.004)), 0), (G((.010, -.004), (.014, .050), (.032, .050), (.032, .006), (.046, .004), (.046, -.004)), 0)], .1, .86)
    figure([(G((-.044, .042), (-.026, .100), (-.014, .146), (.004, .162), (.024, .152), (.036, .104), (.058, .046), (.010, .036)), 1)], .9, .62)
    figure([(G((.014, .142), (.032, .136), (.058, .104), (.072, .096), (.066, .086), (.048, .090), (.024, .116)), 0)], 1.1, .60)
    figure([(G((-.010, .160), (-.014, .184), (.0, .202), (.020, .204), (.030, .192), (.034, .180), (.026, .170), (.012, .158)), 1)], .1, .16)
    figure([(G((-.014, .158), (-.030, .120), (-.036, .092), (-.026, .090), (-.018, .118), (-.006, .156), (-.004, .176), (.004, .194), (.020, .202), (.014, .214), (-.008, .212), (-.022, .194)), 1)], 1.2, .88)      # her plait
    bow = mask(dots=[(gx - .031 * 1.18, gy - .104, .008, .0055)]); tone[bow > .5] = .95
    face = mask(lines=[(G((.023, .186), (.028, .187)), .0024), (G((.022, .172), (.027, .174)), .0020)]); tone[face > .5] = 1; figure([(G((.029, .188), (.036, .182), (.029, .177)), 0)], .1, .08, rimlight=.001); tone[mask(G((.022, .187), (.030, .187), (.031, .178), (.022, .177))) > .5] = .04
    # ---- cut. Lines follow each region; the darkest parts are crossed a second time. Near the flame the sky's lines bend round it.
    tone = np.clip(tone, 0, 1); wob = .0013 * n1
    sky = (ang == 0) & (Y < sea) & (par < .5) & (wall < .5)
    u = np.where(ang == 0, Y, X * np.sin(ang) + Y * np.cos(ang)) + wob; ringd = r + wob; mixr = step(.36, .10, r)
    def cut(u, t, p): ph = np.abs(np.mod(u / p, 1) - .5) * 2; aa = 2.4 / (p * w); return np.clip((t - ph) / aa + .5, 0, 1)
    first = cut(u, tone * 1.04 - .02, pitch); round_ = cut(ringd, tone * 1.04 - .02, pitch); first = np.where(sky & (r < .36), np.where(noise(h, w, 1.2, 8, 20) * .06 + r < .225, round_, first), first)
    second = cut(X * np.sin(ang + 1.05) + Y * np.cos(ang + 1.05) + wob, (tone - .60) * 1.5, pitch * 1.12)
    ink = np.maximum(first * (tone > .03), second * (tone > .62) * .95); ink = np.where(tone > .955, 1, ink)
    ink *= np.clip(1.04 - .18 * (noise(h, w, .6, 3, 60) > 1.35), 0, 1)                           # where the plate took less ink
    e = np.minimum(np.minimum(X, 1 - X), np.minimum(Y, A - Y)); ink = np.where(e < .0035, (e > .0014) * 1., np.where(e < .0085, 0, ink))
    return np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).resize((w // S, h // S), Image.LANCZOS), np.float32) / 255


# ================================================================ type

def tracked(d, x, y, text, f, gap, anchor="m"):
    ws = [f.getlength(c) for c in text]; total = sum(ws) + gap * (len(text) - 1); x = x - (total / 2 if anchor == "m" else total if anchor == "r" else 0)
    for c, q in zip(text, ws): d.text((x, y), c, font=f, fill=255, anchor="ls"); x += q + gap
    return total


def setting(words, f, widths):
    """Breaks a paragraph so that all its lines come out evenly spaced. widths: line number -> room."""
    sp, n = f.getlength(" "), len(words); L = [f.getlength(q) for q in words]; best = {(0, 0): (0, None)}
    for line in range(40):
        for (i, l), (cost, _) in [x for x in best.items() if x[0][1] == line]:
            for j in range(i + 1, n + 1):
                nat = sum(L[i:j]); gaps = j - i - 1; room = widths(line) - nat
                if room < gaps * sp * .72 and gaps: break
                if room < 0: break
                c = 0 if j == n else ((room / max(gaps, .35) / sp - 1.05) ** 2) * 100 + (400 if gaps == 0 else 0)
                if j == n and j - i == 1: c += 60
                k = (j, line + 1)
                if k not in best or cost + c < best[k][0]: best[k] = (cost + c, (i, line))
    end = min((k for k in best if k[0] == n), key=lambda k: best[k][0]); out = []
    while best[end][1] is not None: prev = best[end][1]; out.append((prev[0], end[0])); end = prev
    return [words[a:b] for a, b in out[::-1]]


def spread():
    """Ink on both pages, 0..1."""
    im = Image.new("L", (W, H)); d = ImageDraw.Draw(im); inner, outer, textw = mm(20), mm(21), mm(104)
    # Left: running head, the plate, its caption.
    lx = outer; rx = lx + textw; head = font(9)
    d.text((lx, mm(19)), "46", font=font(11), fill=255, anchor="ls"); tracked(d, (lx + rx) / 2, mm(19), "THE LAMPLIGHTER OF QUAY NINE", head, mm(.62)); d.line([(lx, mm(21.6)), (rx, mm(21.6))], fill=255, width=round(mm(.16)))
    pw, ph = round(textw), round(mm(141)); plate = engraving(pw, ph); im.paste(Image.fromarray((plate * 255).astype(np.uint8)), (round(lx), round(mm(27))))
    d.text(((lx + rx) / 2, mm(177.5)), "“Why do you count?” asked the girl.", font=font(11.5, "Italic"), fill=255, anchor="ms")
    # Right: the chapter opens.
    textw = mm(106); x0 = PW + inner - mm(.5); x1 = x0 + textw; c = (x0 + x1) / 2
    tracked(d, c, mm(33), "CHAPTER FOUR", font(11.5), mm(1.5)); d.text((c, mm(45.5)), "The Ninety Steps", font=font(23, "Italic"), fill=255, anchor="ms")
    y = mm(52.5)                                                                             # a swelled rule with a lozenge
    for s in (-1, 1): d.polygon([(c + s * mm(3.2), y), (c + s * mm(9), y - mm(.34)), (c + s * mm(21), y), (c + s * mm(9), y + mm(.34))], fill=255)
    d.polygon([(c - mm(1.7), y), (c, y - mm(1.15)), (c + mm(1.7), y), (c, y + mm(1.15))], fill=255)
    body, lead = font(15), mm(8.1); y = mm(71); sp = body.getlength(" ")
    cap = font(47); box = d.textbbox((0, 0), "E", font=cap, anchor="ls"); capw = box[2] - box[0] + mm(.9)
    for pi, text in enumerate(PASSAGE):
        words = text.split(" "); indent = mm(6)
        if pi == 0:
            d.text((x0 - box[0], y + lead), "E", font=cap, fill=255, anchor="ls"); words = text[1:].split(" ")
            off = lambda i: capw if i < 2 else 0
        else: off = lambda i: indent if i == 0 else 0
        lines = setting(words, body, lambda i: textw - off(i))
        for i, ln in enumerate(lines):
            x = x0 + off(i); nat = sum(body.getlength(q) for q in ln); last = i == len(lines) - 1
            gap = sp * 1.05 if last else (textw - off(i) - nat) / max(1, len(ln) - 1)
            if pi == 0 and i == 0:                                                           # the opening words in capitals, as was the custom
                pass
            for q in ln: d.text((x, y), q, font=body, fill=255, anchor="ls"); x += body.getlength(q) + gap
            y += lead
    y += mm(5.5); r = mm(1.0)                                                                # three small lamps close the passage
    for k in (-1, 0, 1): cx = c + k * mm(7); d.ellipse([cx - r, y - r, cx + r, y + r], outline=255, width=round(mm(.22))); d.ellipse([cx - r * .35, y - r * .35, cx + r * .35, y + r * .35], fill=255)
    d.text((c, mm(186)), "47", font=font(11), fill=255, anchor="ms"); d.text((x0, mm(186)), "d 2", font=font(7.5, "Italic"), fill=255, anchor="ls")
    return np.asarray(im, np.float32) / 255


def printed(ink):
    """Presses the ink into old paper."""
    blur = lambda a, r: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    fine, mid, big = noise(H, W, .4, 21, 40), noise(H, W, 1.5, 22, 12), noise(H, W, 2.5, 23, 2); fibre = noise(H, W, 1.0, 24, 30, (.35, 1.6))
    press = np.clip((blur(ink, 1.5) + .055 * fine - .36) / .26, 0, 1) * np.clip(.93 + .035 * mid + .05 * big, .74, 1)
    x = np.linspace(0, 290, W)[None]; y = np.linspace(0, 205, H)[:, None]; pg = np.where(x < 145, x, 290 - x)            # pg: distance from the outer edge, mm
    edge = np.minimum(pg, np.minimum(y, 205 - y)); brown = np.exp(-np.maximum(edge + .9 * big + .25 * mid, 0) / 5.5); gutter = np.exp(-np.abs(x - 145) / 4.2)
    paper = np.array([.865, .815, .700])[None, None] * (1 + .015 * fine + .011 * fibre + .007 * mid + .011 * big)[..., None]
    paper = paper * (1 - brown[..., None] * np.array([.13, .20, .30])) * (1 - gutter[..., None] * np.array([.10, .15, .22]))
    spots = np.clip((noise(H, W, 1.15, 31, 22) - 2.75) / .8, 0, 1) * np.clip(.4 + .5 * big, 0, 1); paper = paper * (1 - blur(spots, 5)[..., None] * np.array([.16, .30, .48]) * 1.1)            # foxing
    def stain(cx, cy, r, w, k): q = np.hypot(x - cx, (y - cy)) + 1.2 * big + .25 * mid; return k * (np.exp(-((q - r) / w) ** 2) * np.clip(.55 + .45 * np.sin(np.arctan2(y - cy, x - cx) * 1.0 + 2.2), 0, 1) + .22 * (q < r))
    paper = paper * (1 - (stain(238, 211, 30, .8, .17))[..., None] * np.array([.45, .75, 1.]))                                                                                # the foot of a cup, once
    for cx, cy, s in ((283, 187, 9), (8, 183, 8), (284, 176, 6)): paper = paper * (1 - (.16 * np.exp(-(((x - cx) / s) ** 2 + ((y - cy) / (s * 1.4)) ** 2)) * np.clip(.8 + .35 * mid, 0, 1.4))[..., None] * np.array([.8, .95, 1.]))         # thumbs
    back = blur(np.concatenate([ink[:, :PW][:, ::-1], ink[:, PW:][:, ::-1]], 1), 7); rows = (np.mod(y + 2.6, 7.55) < 3.1) & (y > 30) & (y < 172); ghost = blur((rows & (pg > 22) & (pg < 124)) * np.clip(.6 + .5 * noise(H, W, .9, 41, 60, (1, .3)), 0, 1), 8)
    paper = paper * (1 - .040 * ghost[..., None])                                                                                                                              # print on the other side
    crease = np.abs((290 - x) * .74 + (y - 0) * 1.0 - 15.5 + .05 * mid); cr = np.exp(-(crease / .16) ** 2) * ((290 - x) < 24) * (y < 18); paper = paper * (1 - .22 * cr[..., None]) + .05 * np.exp(-((crease - .35) / .2) ** 2)[..., None] * ((290 - x) < 24)[..., None] * (y < 18)[..., None]   # a corner once turned down
    inkc = np.array([.085, .072, .062])[None, None]
    halo = np.clip(blur(ink, 5) - ink, 0, 1) * .05                                                                                                                            # oil in the paper round the type
    return np.clip(paper * (1 - halo[..., None]) * (1 - press[..., None]) + inkc * press[..., None], 0, 1)


if __name__ == "__main__":
    page = Image.fromarray((printed(spread()) * 255 + .5).astype(np.uint8))
    full = page.resize((2896, 2048), Image.LANCZOS)
    if len(sys.argv) > 1: full.save(sys.argv[1] + "/spread.png"); sys.exit()
    (HERE / "Reading").mkdir(exist_ok=True); full.save(HERE / "Reading" / "LamplighterSpread.png", optimize=True)
    page.resize((2048, 2048), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 60, 0)).save(HERE / "Textures" / "T_BookPage_D.png", optimize=True)
    print("book done")
