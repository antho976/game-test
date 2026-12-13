"""Lily's new drawing: her father at the window, seen from the side. Pencil over a picture taken in the game, with the strokes of make_sketch.py.
usage: python3 Art/Home/make_portrait.py    Reads Art/Home/Textures/ref_elias.png (a frame of the game), writes T_Sketch_D.png
The tower she drew before is still in make_sketch.py."""
import math, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import make_sketch as S

HERE = pathlib.Path(__file__).resolve().parent / "Textures"
W, H, A4, X, Y, step, noise, rng = S.W, S.H, S.A4, S.X, S.Y, S.step, S.noise, np.random.default_rng(5)
im = Image.open(HERE / "ref_elias.png").convert("L"); w, h = im.size                    # 1920 x 1080
# The outline of him, clockwise from the back of the collar, in pixels of the picture.
OUTLINE = [(300, 1080), (395, 1010), (520, 950), (580, 905), (553, 850), (553, 790), (620, 735), (690, 712), (700, 700), (668, 655), (655, 560), (643, 470), (640, 380), (660, 300), (715, 220), (800, 165), (900, 140), (1010, 115), (1120, 108), (1180, 130), (1208, 190), (1205, 240), (1190, 262),
           (1222, 345), (1247, 420), (1250, 450), (1243, 475), (1268, 530), (1300, 585), (1298, 610), (1270, 625), (1247, 632), (1246, 650), (1245, 690), (1238, 705), (1240, 740), (1228, 762), (1232, 800), (1220, 830), (1185, 845), (1130, 850), (1075, 845), (1050, 860), (1052, 875), (1140, 905), (1190, 960), (1205, 1080)]
# The window he stands at, in page units, behind him.
SCALE, AT = .00084, (-.265, .205)                                                      # page widths a pixel, and where the picture's corner goes


def put(a):                                                                             # picture -> page
    u = (X - AT[0]) / SCALE; v = (Y - AT[1]) / SCALE; i = np.clip(v, 0, h - 1).astype(int); j = np.clip(u, 0, w - 1).astype(int); return np.where((u >= 0) & (u < w) & (v >= 0) & (v < h), a[i, j], 0)


def main():
    m = Image.new("L", (w, h)); ImageDraw.Draw(m).polygon(OUTLINE, fill=255); mask = put(np.asarray(m.filter(ImageFilter.GaussianBlur(2)), float) / 255)
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(2.5)), float) / 255; fine = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), float) / 255 - np.asarray(im.filter(ImageFilter.GaussianBlur(11)), float) / 255
    inside = np.asarray(m) > 128; lo, hi = np.percentile(g[inside], [3, 99]); tone = np.clip(1 - (g - lo) / (hi - lo), 0, 1) ** .85; tone = np.clip(tone * .86 - fine * 4.2, 0, 1)      # light from the window leaves the paper alone
    fade = step(1.10, .93, Y + .05 * noise(H, W, 2.0, 7, 3)) * step(.04, .22, X + .04 * noise(H, W, 2.0, 8, 3))                                                                              # she stopped at the shoulders
    t = put(tone) * mask * fade; edge = np.zeros((H, W))
    # Behind him the dark of the room, strongest behind the pale face, and loose at the ends.
    back = (1 - mask) * .62 * np.exp(-((X - .74) / .24) ** 2 - ((Y - .62) / .30) ** 2) * step(.985, .955, X) * (1 - .35 * step(-.5, 1.2, noise(H, W, 2.0, 12, 3))); pane = step(.880, .886, X) * step(.97, .964, X) * step(.17, .19, Y) * step(1.16, 1.12, Y); back = np.where(X > .868, .06, back) * step(.14, .20, Y); back = np.where(pane > .5, .62, back)
    S.hatch(back * .85, math.radians(-54), .0062, .075, seed=1); S.hatch(np.clip(back - .25, 0, 1), math.radians(-40), .0070, .060, seed=2)
    S.hatch(t * .80, math.radians(-57), .0042, .030, wide=2, seed=3); S.hatch(np.clip(t - .22, 0, 1) * 1.1, math.radians(-30), .0044, .026, wide=2, seed=4); S.hatch(np.clip(t - .48, 0, 1) * 1.6, math.radians(28), .0044, .022, wide=2, seed=5); S.hatch(np.clip(t - .68, 0, 1) * 2.4, math.radians(-75), .0040, .030, wide=3, seed=6)
    P = [(AT[0] + x * SCALE, AT[1] + y * SCALE) for x, y in OUTLINE]
    def smooth(p):
        o = []
        for a, b, c, d in zip([p[0]] + p[:-2], p[:-1], p[1:], p[2:] + [p[-1]]):
            for k in range(6): s = k / 6; o.append(tuple(.5 * (2 * b[i] + (c[i] - a[i]) * s + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * s * s + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * s ** 3) for i in (0, 1)))
        return o + [p[-1]]
    S.lines([smooth(P[20:44])], .80, 3, 2, .0005, seed=7); S.lines([smooth(P[1:8]), smooth(P[43:46])], .55, 3, 2, .0010, seed=8)
    S.lines([[(.880, .17), (.880, 1.17)], [(.968, .16), (.968, 1.18)]], .55, 3, 2, .0014, seed=9)
    name = [[(.797, 1.286), (.796, 1.318), (.813, 1.316)], [(.822, 1.300), (.822, 1.317)], [(.834, 1.286), (.833, 1.317)], [(.842, 1.301), (.848, 1.317), (.857, 1.300)], [(.857, 1.300), (.848, 1.332), (.838, 1.330)]]; S.lines(name, .60, 3, 1, .0006, seed=41)
    page = S.paper(H, W, 50); lead = (1 - (1 - np.clip(S.graphite + .05 * step(.6, 2.2, noise(H, W, 2.3, 52, 2)) * mask, 0, 1)) ** 1.5)[..., None]; page = page * (1 - lead) + np.array([.070, .070, .076]) * lead
    blank = S.paper(H, 608, 60); ghost = noise(H, 608, 1.0, 61, 12) * .012; blank = blank * (1 - np.clip(ghost, 0, 1)[..., None])
    Image.fromarray((np.clip(np.concatenate([page, blank], 1), 0, 1) * 255 + .5).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(HERE / "T_Sketch_D.png"); print("portrait done")


main()
