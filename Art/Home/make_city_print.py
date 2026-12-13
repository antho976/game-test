"""Draws the one sheet that dresses the city: light-box signs, washing, fan guards, shop fronts, a floor number.
usage: python3 Art/Home/make_city_print.py      writes Art/Home/Textures/T_CityPrint_D.png (alpha cuts the washing out)
city.py knows the places on the sheet as CELLS. All names are invented. Type: Roboto, as on the other labels."""
import math, os, pathlib, random
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
OUT = pathlib.Path(__file__).resolve().parent / "Textures"; S = 2048
FONT = os.environ.get("UE_ROOT", os.path.expanduser("~/Applications/UE_5.9.0")) + "/Engine/Content/Slate/Fonts/Roboto-"
font = lambda sz, w="Bold": ImageFont.truetype(FONT + w + ".ttf", sz)
r, rng = random.Random(31), np.random.default_rng(31)
sheet = Image.new("RGBA", (S, S), (0, 0, 0, 0))


def grain(w, h, lo, hi, scale):
    a = Image.fromarray((rng.random((max(2, h // scale), max(2, w // scale))) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC); return lo + (hi - lo) * np.asarray(a, np.float32)[..., None] / 255
def lightbox(im, tubes, upright):
    """Lit from behind by tubes, some of them tired, behind a sheet of old acrylic."""
    w, h = im.size; a = np.asarray(im, np.float32) / 255; x = np.linspace(0, 1, w)[None]; y = np.linspace(0, 1, h)[:, None]; g = np.full((h, w), .50, np.float32); along, across = (y, x) if upright else (x, y)
    for k in range(tubes): c = (k + .5) / tubes; g += r.choice((.5, .5, .55, .42, .18)) * np.exp(-((along - c) * tubes * 1.35) ** 2) * (.75 + .25 * np.sin(across * math.pi))
    edge = np.minimum(np.minimum(x * w, (1 - x) * w), np.minimum(y * h, (1 - y) * h)); g *= np.clip(edge / 7, .25, 1)
    return np.clip(a * g[..., None] * grain(w, h, .80, 1.06, 37) * grain(w, h, .9, 1.05, 5), 0, 1)
def lay(a, x, y, alpha=None):
    h, w = a.shape[:2]; al = np.ones((h, w, 1)) if alpha is None else alpha; sheet.paste(Image.fromarray((np.concatenate([a[..., :3], al], -1) * 255 + .5).astype(np.uint8), "RGBA"), (x, y))


# ---- eight upright signs, 160 x 960
UP = [("HOTEL MERE", (150, 24, 16), (255, 214, 150)), ("NOODLES", (236, 196, 120), (150, 22, 12)), ("BATHS", (12, 74, 84), (190, 250, 244)), ("CHIP REPAIR", (14, 20, 22), (90, 240, 214)), ("PHARMACY", (206, 226, 214), (10, 104, 62)), ("ROOK LOANS", (214, 148, 34), (36, 18, 6)), ("NIGHT MARKET", (16, 12, 14), (255, 112, 44)), ("TEA 24 H", (34, 74, 48), (244, 226, 170))]
for i, (t, bg, fg) in enumerate(UP):
    im = Image.new("RGB", (160, 960), bg); d = ImageDraw.Draw(im); d.rounded_rectangle([10, 10, 149, 949], 26, outline=fg, width=5); ch = [c for c in t]; top, room = 44, 872; n = sum(.5 if c == " " else 1 for c in ch); step = min(132, room / n); y = top + (room - step * n) / 2
    for c in ch:
        if c != " ": d.text((80, y + step / 2), c, font=font(int(min(126, step * .98))), fill=fg, anchor="mm")
        y += step * (.5 if c == " " else 1)
    lay(lightbox(im, 5, True), i * 160, 0)
# ---- six long signs, 768 x 160
for i, (t, bg, fg, small) in enumerate([("NORTH QUAY LINE", (18, 22, 24), (255, 176, 84), "TRAINS ALL NIGHT"), ("BLACK TIDE", (120, 26, 16), (250, 226, 180), "DARK MALT"), ("VASK COFFEE", (206, 150, 60), (40, 24, 14), "COARSE. STRONG. CHEAP."), ("SAFETY OFFICE", (196, 222, 224), (16, 52, 60), "WE ARE LISTENING"), ("CRADLE SERVICE", (10, 60, 70), (170, 250, 240), "ALL MODELS FROM M4"), ("HIGH WATER", (24, 38, 72), (226, 232, 220), "ROOMS BY THE WEEK")]):
    im = Image.new("RGB", (768, 160), bg); d = ImageDraw.Draw(im); d.text((384, 66), t, font=font(96 if len(t) < 12 else 80), fill=fg, anchor="mm"); d.text((384, 134), small, font=font(24, "Medium"), fill=fg, anchor="mm"); lay(lightbox(im, 5, False), 1280, i * 160)

# ---- washing: eight cells 256 x 512, hanging from the top edge
def cloth(cx, shape, col, stripes=None, w=256, h=512):
    m = Image.new("L", (w * 2, h * 2)); ImageDraw.Draw(m).polygon([(x * w * 2, y * h * 2) for x, y in shape], fill=255); m = m.filter(ImageFilter.GaussianBlur(5)).point(lambda v: 255 if v > 127 else 0).resize((w, h), Image.LANCZOS)
    x = np.linspace(0, 1, w)[None]; y = np.linspace(0, 1, h)[:, None]; ph = r.uniform(0, 6); fold = .78 + .22 * np.sin(x * 23 + ph + 1.4 * np.sin(y * 3 + ph) + 2.0 * np.sin(x * 7)) * (.35 + .65 * y) - .20 * y ** 2
    a = np.ones((h, w, 3)) * np.array(col)[None, None] / 255
    if stripes: a = np.where((np.sin((y if stripes[1] else x) * stripes[2] * 6.283) > .25)[..., None] if stripes[1] else (np.sin(x * stripes[2] * 6.283) > .25)[..., None] * np.ones((h, 1, 1), bool), np.array(stripes[0])[None, None] / 255, a)
    al = np.asarray(m, np.float32)[..., None] / 255; lay(np.clip(a * fold[..., None] * grain(w, h, .9, 1.06, 6), 0, 1), cx * 256, 960, al)
shirt = [(.22, .0), (.40, .0), (.50, .035), (.60, .0), (.78, .0), (.99, .34), (.86, .40), (.76, .24), (.78, .74), (.22, .74), (.24, .24), (.14, .40), (.01, .34)]
cloth(0, shirt, (196, 188, 166)); cloth(1, [(.20, 0), (.80, 0), (.90, .95), (.60, .95), (.50, .24), (.40, .95), (.10, .95)], (46, 56, 70)); cloth(2, [(.30, 0), (.42, .0), (.5, .05), (.58, 0), (.70, 0), (.74, .30), (.96, .90), (.04, .90), (.26, .30)], (150, 46, 28))
cloth(3, [(.06, 0), (.94, 0), (.95, .66), (.05, .68)], (190, 150, 74), ((150, 98, 34), True, 9)); cloth(4, [(0, 0), (1, 0), (1, .97), (0, .94)], (184, 186, 178)); cloth(5, shirt, (60, 94, 92), ((176, 170, 150), True, 12)); cloth(6, [(.02, 0), (.98, 0), (.97, .60), (.03, .62)], (120, 60, 46), ((170, 130, 90), False, 7)); cloth(7, [(.26, 0), (.74, 0), (.80, .42), (.70, .86), (.54, .86), (.50, .52), (.46, .86), (.30, .86), (.20, .42)], (206, 170, 84))

# ---- bottom band, y 1472 to 2048
g = Image.new("L", (576, 576)); d = ImageDraw.Draw(g)                        # fan guard behind a ring
for k in range(14): q = 20 + k * 18.6; d.ellipse([288 - q, 288 - q, 288 + q, 288 + q], outline=255, width=5)
for k in range(8): a = k * math.pi / 4; d.line([288, 288, 288 + 262 * math.cos(a), 288 + 262 * math.sin(a)], fill=255, width=8)
d.ellipse([246, 246, 330, 330], fill=255); d.ellipse([10, 10, 566, 566], outline=255, width=16); blades = Image.new("L", (576, 576)); d = ImageDraw.Draw(blades)
for k in range(5): d.pieslice([40, 40, 536, 536], k * 72, k * 72 + 42, fill=255)
G, B = [np.asarray(i.resize((288, 288), Image.LANCZOS), np.float32)[..., None] / 255 for i in (g, blades)]; disc = np.hypot(*np.mgrid[-1:1:288j, -1:1:288j])[..., None] < .99
lay((np.array([.012, .013, .014]) * (1 - B) + np.array([.07, .07, .068]) * B) * (1 - G) + np.array([.30, .30, .28]) * G, 0, 1472, disc.astype(np.float32))
st = Image.new("L", (288, 288)); d = ImageDraw.Draw(st); d.text((144, 150), "31", font=font(250), fill=255, anchor="mm"); [d.rectangle([x, 0, x + 9, 288], fill=0) for x in (74, 208)]; a = np.asarray(st, np.float32)[..., None] / 255 * np.clip(grain(288, 288, -.6, 2.4, 9), 0, 1) * np.clip(grain(288, 288, .1, 1.7, 40), .35, 1)
lay(np.ones((288, 288, 3)) * .74, 0, 1760, np.clip(a, 0, 1))
for k, (big, sm, bg, fg) in enumerate([("UPDATE\n9.0", "21:00 TONIGHT\nSTAY CONNECTED", (14, 66, 74), (214, 246, 240)), ("EAT\nWELL", "MERE SALT", (172, 60, 24), (250, 226, 170))]):      # two hoardings, 288 x 576
    im = Image.new("RGB", (288, 576), bg); d = ImageDraw.Draw(im); d.multiline_text((144, 210), big, font=font(70), fill=fg, anchor="mm", align="center", spacing=4); d.multiline_text((144, 470), sm, font=font(26, "Medium"), fill=fg, anchor="mm", align="center"); d.ellipse([104, 330, 184, 410], outline=fg, width=8); lay(lightbox(im, 4, True), 288 + k * 288, 1472)
for k in range(2):                                                           # shop fronts along the street, 1184 x 288, seen from above and far away
    w, h = 1184, 288; im = Image.new("RGB", (w, h), (7, 7, 8)); d = ImageDraw.Draw(im); x = 6
    while x < w - 60:
        q = min(r.randint(110, 230), w - x - 6); col = r.choice([(255, 178, 96), (255, 206, 150), (190, 235, 240), (255, 140, 70), (210, 250, 225)]); sg = r.choice([(190, 40, 24), (20, 120, 126), (230, 160, 50), (200, 210, 200), (120, 30, 20), (30, 70, 110)])
        if r.random() < .16: [d.rectangle([x, 92 + j * 8, x + q - 8, 97 + j * 8], fill=(30, 31, 31)) for j in range(22)]; x += q; continue
        d.rounded_rectangle([x, 92, x + q - 8, 270], 12, fill=tuple(int(c * .55) for c in col)); d.rectangle([x + 4, 98, x + q - 12, 112], fill=col); d.rounded_rectangle([x, 30, x + q - 8, 80], 8, fill=sg); t = r.choice("TEA|BREAD|KEYS|RADIO|SOUP|LOANS|TOOLS|FISH|WASH|RICE|CHIPS|BAR|SHOES|GLASS".split("|")); d.text((x + q / 2 - 4, 56), t, font=font(34), fill=(255, 244, 214), anchor="mm")
        for _ in range(9): a = r.randint(x + 6, x + q - 24); d.rectangle([a, 270 - r.randint(20, 90), a + r.randint(5, 16), 268], fill=tuple(int(c * r.uniform(.08, .3)) for c in col))
        x += q
    lay(np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255, 864, 1472 + k * 288)
# Colour runs a little way under the cut edge, so no dark line shows round the washing at a distance.
a = np.asarray(sheet, np.float32) / 255; rgb, al = a[..., :3] * a[..., 3:], a[..., 3:]; acc, wt = rgb.copy(), al.copy()
for q in (2, 4, 8, 16):
    f = lambda v: np.stack([np.asarray(Image.fromarray((v[..., c] * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(q)), np.float32) / 255 for c in range(v.shape[-1])], -1); b, w = f(acc), f(wt); hole = wt[..., 0] < .01; acc[hole], wt[hole] = b[hole], w[hole]
rgb = np.where(al > .99, a[..., :3], acc / np.maximum(wt, 1e-4)); Image.fromarray((np.clip(np.concatenate([rgb, al], -1), 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(OUT / "T_CityPrint_D.png", optimize=True); print("city print done")
