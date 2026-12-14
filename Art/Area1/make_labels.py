"""Draws everything printed in the first area on one sheet. All names are invented. The pens and the ageing are those of Art/Hide/make_labels.py.
usage: python3 Art/Area1/make_labels.py      writes Art/Area1/Textures/T_Area1Label_D.png, places from labels_area1.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "Hide")]
src = (HERE.parent / "Hide/make_labels.py").read_text(); exec(compile(src[:src.index("\ndef tin(")].replace("from labels import REG", "from labels_area1 import REG"), "pens", "exec"))
W, K, RED, GREEN, TEAL = (236, 235, 228), (28, 30, 33), (176, 40, 32), (24, 122, 92), (20, 92, 104)

def small(s, x, y, w, n, c, size=9, lead=11, words="take one with water after meals do not exceed the stated dose keep out of direct light read the leaflet before use ask your chemist if symptoms last batch exp store below 25 degrees not for use with other products contains starch lactose for adults only".split()):
    for i in range(n):
        q = ""
        while s.d.textlength(q + " x", F(size * SS)) < (w - 20) * SS: q += rnd.choice(words) + " "
        s.t(x, y + i * lead, q.strip(), size, c)
P.small = small
def tri(p, x, y, r, c): p.d.polygon([((x + r * math.cos(a)) * SS, (y + r * math.sin(a)) * SS) for a in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6)], fill=c)
def poly(p, pts, c): p.d.polygon([(x * SS, y * SS) for x, y in pts], fill=c)
def capsule(p, x, y, l, r, ang, a, b):
    im = Image.new("RGBA", (int(l * SS * 2), int(l * SS * 2))); d = ImageDraw.Draw(im); c = l * SS; R = r * SS; d.rounded_rectangle([c - l * SS / 2, c - R, c + l * SS / 2, c + R], R, fill=a + (255,)); d.rectangle([c, c - R, c + l * SS / 2 - R, c + R], fill=b + (255,)); d.ellipse([c + l * SS / 2 - 2 * R, c - R, c + l * SS / 2, c + R], fill=b + (255,)); d.line([(c - l * SS / 2 + R, c - R * .45), (c + l * SS / 2 - R, c - R * .45)], (255, 255, 255, 90), int(R * .28)); im = im.rotate(ang, Image.BICUBIC); p.im.paste(im, (int(x * SS - c), int(y * SS - c)), im)
def pill(p, x, y, r, c): p.e(x, y, r, r, tuple(int(v * .8) for v in c)); p.e(x - r * .06, y - r * .08, r * .88, r * .88, c); p.l([(x - r * .6, y), (x + r * .6, y)], tuple(int(v * .72) for v in c), 1.5)
def cross(p, x, y, r, c, w=.36): p.r(x - r, y - r * w, x + r, y + r * w, c); p.r(x - r * w, y - r, x + r * w, y + r, c)

# ---------------------------------------------------------------- medicine: name, what it is, strength, paper, ink, accent, layout, picture
MED = [
    ("DOLORAN", "ibuprane", "400 mg   24 tablets", W, (24, 62, 120), (222, 92, 30), "band", "pill"),
    ("SOMNEX", "for a quiet night", "20 tablets", (34, 44, 84), (232, 232, 240), (150, 160, 220), "moon", "none"),
    ("TUSSAL", "dry cough", "16 capsules", (240, 236, 220), (146, 34, 30), (222, 168, 40), "diag", "cap"),
    ("VITARIN C", "1000 mg", "30 tablets, orange", (236, 138, 34), (252, 246, 230), (250, 204, 60), "sun", "none"),
    ("ALLERIS", "hay fever", "10 mg   14 tablets", W, (30, 116, 78), (138, 190, 72), "wave", "pill"),
    ("CARDIVOR", "bisoprene", "5 mg   56 tablets", W, (128, 24, 44), (196, 46, 62), "band", "heart"),
    ("GASTROL", "acid stomach", "20 sachets", (226, 238, 236), (14, 100, 110), (90, 190, 190), "diag", "none"),
    ("NEUROLIN", "for headache after chip updates", "12 capsules", (235, 235, 238), (70, 44, 110), (140, 104, 190), "rings", "cap"),
    ("PLASTRA", "washable plasters", "40 pieces", (214, 178, 140), (110, 44, 26), (240, 226, 206), "plast", "none"),
    ("OPTIVA", "eye drops", "10 ml", (228, 240, 246), (20, 84, 140), (84, 160, 206), "eye", "none"),
    ("DERMASAN", "skin cream with zinc", "50 g", W, (190, 80, 104), (238, 190, 200), "wave", "none"),
    ("FEBRIX", "paracetine", "500 mg   20 tablets", (248, 240, 222), (190, 40, 28), (190, 40, 28), "band", "pill"),
    ("PORTA", "cleaning wipes for chip sockets", "30 wipes", (226, 230, 232), (36, 44, 52), (60, 170, 150), "rings", "none"),
    ("AMOXIL D", "on prescription only", "875 mg   14 tablets", W, K, (60, 100, 170), "plain", "cap"),
]
def medicine(i):
    name, what, size, bg, ink, acc, lay, pic = MED[i]; p = P(f"box{i}", bg); w, h = p.w, p.h; x = 16; anc = "lm"
    if lay == "band": p.r(0, h - 46, w, h, acc); p.r(0, h - 50, w, h - 48, ink)
    if lay == "diag": poly(p, [(w * .74, 0), (w, 0), (w, h), (w * .52, h)], acc); poly(p, [(w * .70, 0), (w * .73, 0), (w * .51, h), (w * .48, h)], ink)
    if lay == "wave": [p.l([(u, h * .74 + 12 * math.sin(u / 34 + j * .5) + j * 9) for u in range(-6, w + 8, 4)], acc, 8) for j in range(6)]
    if lay == "rings": [p.e(w * .83, h * .60, r, r, None, acc, 3) for r in range(10, 120, 13)]
    if lay == "sun": p.e(w * .82, h * .72, 46, 46, acc); [p.l([(w * .82 + 54 * math.cos(a), h * .72 + 54 * math.sin(a)), (w * .82 + 74 * math.cos(a), h * .72 + 74 * math.sin(a))], acc, 6) for a in np.arange(0, 6.28, .392)]
    if lay == "moon": p.e(w * .82, h * .45, 34, 34, acc); p.e(w * .82 + 14, h * .45 - 8, 30, 30, bg); [p.e(rnd.uniform(w * .55, w), rnd.uniform(8, h - 30), 1.4, 1.4, ink) for _ in range(22)]
    if lay == "plast": [p.r(w * .50 + k * 14, h * .50 + k * 13, w * .50 + 92 + k * 14, h * .50 + 26 + k * 13, acc, 13, ink, 1) or p.r(w * .50 + 32 + k * 14, h * .50 + 4 + k * 13, w * .50 + 60 + k * 14, h * .50 + 22 + k * 13, bg) for k in range(4)]
    if lay == "eye": p.e(w * .80, h * .62, 44, 24, (250, 252, 252), ink, 3); p.e(w * .80, h * .62, 19, 19, acc); p.e(w * .80, h * .62, 8, 8, K)
    if lay == "plain": p.r(0, 0, 10, h, acc); p.r(0, h - 14, w, h, acc)
    if pic == "pill": pill(p, w - 52, h * .40, 20, (246, 240, 226)); pill(p, w - 26, h * .52, 17, (238, 232, 216))
    if pic == "cap": capsule(p, w - 50, h * .46, 56, 11, 32, (240, 240, 232), acc if lay != "diag" else ink); capsule(p, w - 44, h * .70, 50, 10, -14, (240, 240, 232), ink)
    if pic == "heart": p.l([(w - 96, h * .38), (w - 70, h * .38), (w - 62, h * .20), (w - 50, h * .56), (w - 42, h * .38), (w - 12, h * .38)], acc, 3.5)
    p.t(x, 34, name, 40 if len(name) < 8 else 34, ink, "lm"); p.t(x, 64, what, 15 if len(what) < 24 else 12.5, ink, "lm"); low = h - 22 if lay in ("band",) else h - 26; p.t(x, low, size, 15, W if lay == "band" else ink, "lm"); p.t(x, 84, "Orrin Pharma, Halden" if i % 2 else "NORVA LABS", 9, ink, "lm"); p.done(.55)
    q = P(f"side{i}", bg); q.r(0, 0, w, 5, acc); q.t(12, 18, name, 19, ink, "lm"); q.t(12, 36, size, 10, ink, "lm"); q.bars(w - 84, 10, 68, 22); q.small(96, 10, 88, 3, ink, 6, 9); q.done(.5)

# ---------------------------------------------------------------- the rest of the shop
def bits():
    p = P("foil", (176, 180, 182)); [p.t(8 + 84 * (j % 2) + c * 168 - 84, 8 + j * 15, "DOLORAN 400", 11, (70, 88, 130)) for j in range(10) for c in range(3)]; p.done(.4)
    p = P("price", (240, 238, 226)); [(p.r(k * 64 + 1, 1, k * 64 + 62, 49, (246, 244, 230), 2, (150, 146, 130)), p.t(k * 64 + 32, 24, v, 22, K, "mm"), p.t(k * 64 + 32, 41, "per 100 g", 7, K, "mm")) for k, v in enumerate(("4.90", "12.40", "7.25", "3.10"))]; p.done(.7)
    p = P("leaflet", (238, 236, 228)); p.t(12, 10, "READ ALL OF THIS FIRST", 15, K); [p.small(12 + c * 122, 34, 124, 14, (60, 62, 66), 7, 11) for c in range(2)]; p.done(.8, 2)
    for i, (n, w_, bg, ink, acc) in enumerate((("SIRUP TUSSAL", "200 ml   for dry cough", (238, 226, 196), (110, 40, 22), (168, 68, 34)), ("CLEARSAN", "skin disinfectant   250 ml", (232, 240, 242), (16, 82, 130), (70, 150, 200)), ("SALINE 0.9%", "sterile   500 ml", W, (24, 90, 74), (110, 180, 150)), ("IODAN", "for wounds   100 ml", (242, 214, 120), (60, 30, 14), (150, 74, 24)))):
        p = P(f"bottle{i}", bg); w, h = p.w, p.h; p.r(0, 0, w, 16, acc); p.r(0, h - 20, w, h, acc)
        for o in (0, w // 2): p.t(o + w / 4, 56, n, 34, ink, "mm"); p.t(o + w / 4, 86, w_, 14, ink, "mm"); p.small(o + 20, 100, 110, 3, ink, 7, 10); cross(p, o + w / 2 - 26, 114, 9, acc)
        p.done(.9)
    p = P("carton", (186, 150, 104)); p.t(16, 14, "NORVA LABS", 34, K); p.t(16, 52, "PHARMACEUTICALS   KEEP DRY", 15, K); p.small(16, 74, 170, 4, K, 9, 12); p.bars(208, 60, 92, 50); [(p.l([(230 + k * 34, 46), (230 + k * 34, 18)], K, 5), tri(p, 230 + k * 34, 18, 11, K)) for k in (0, 1)]; p.t(16, 138, "24 x DOLORAN 400   LOT 0931", 14, K, "lm"); p.done(.8)
    p = P("sticker", (220, 226, 224)); p.e(96, 79, 70, 70, (20, 24, 28)); p.e(96, 79, 62, 62, (58, 168, 146)); p.t(96, 62, "CRADLE 9", 30, W, "mm"); p.t(96, 92, "READY", 22, W, "mm"); p.done(.7)
    for i, (t, c) in enumerate((("COUGH AND COLD", (30, 92, 140)), ("PAIN", RED), ("STOMACH", (40, 120, 76)), ("SKIN", (186, 92, 110)), ("VITAMINS", (210, 124, 28)), ("SOCKET CARE", (46, 60, 72)), ("BANDAGES", (120, 84, 52)), ("ON PRESCRIPTION", TEAL))): p = P(f"strip{i}", c); p.t(18, 25, t, 34, W, "lm", gap=2); cross(p, p.w - 28, 25, 13, W); p.done(.8)
    for i in range(32): p = P(f"tag{i}", (234, 226, 200)); p.r(2, 2, 124, 44, None, 2, (120, 100, 70)); p.t(63, 23, "Aa-Ac Ad-Al Am-An Ap-As Au-Az Ba-Be Bi-Bo Br-Bu Ca-Ce Ch-Ci Cl-Co Cr-Cy Da-De Di-Do Du-Dy Ec-En Ep-Ex Fa-Fi Fl-Fu Ga-Ge Gl-Gy Ha-He Hi-Hy Ib-Im In-Is Ka-Ke La-Le Li-Lo Ma-Me Mi-Mo Na-Ni No-Ox".split()[i], 30, K, "mm"); p.done(.8)
    p = P("recipe", (242, 240, 230)); p.t(14, 12, "APOTEKA NORVA", 20, GREEN); p.l([(14, 38), (186, 38)], GREEN, 1.5); p.t(14, 44, "PRESCRIPTION", 12, K); [p.l([(14, 76 + 24 * j), (186, 76 + 24 * j)], (170, 176, 176), 1) for j in range(7)]; B = (34, 48, 104)
    for j, q in enumerate(("NEUROLIN", "2 A DAY", "NO MORE", "THAN 5 DAYS")): hand(p.im, 18 * SS, (60 + 24 * j) * SS, q, 13 * SS, B, w=1.5 * SS)
    p.l([(96, 246), (112, 226), (118, 250), (134, 230), (142, 246), (178, 236)], B, 2); p.done(.8, 1)
    p = P("yellow", (216, 190, 84)); p.t(100, 20, "DELIVERY NOTE", 20, K, "ma"); [p.l([(12, 60 + 22 * j), (188, 60 + 22 * j)], (130, 112, 40), 1) for j in range(9)]; p.small(16, 48, 150, 9, K, 11, 22); p.done(.8, 1)

# ---------------------------------------------------------------- posters and signs
def posters():
    # The Safety Office told everybody. It hung in every shop on that last evening.
    p = P("update", (222, 226, 224)); w, h = p.w, p.h; p.r(0, 0, w, 372, (18, 62, 74))
    for r in range(8, 25): p.e(w / 2, 196, r * 7, r * 7, None, (30 + r * 3, 96 + r * 3, 106 + r * 3), 1.4)
    p.r(w / 2 - 50, 146, w / 2 + 50, 246, (226, 232, 228), 18); p.r(w / 2 - 34, 162, w / 2 + 34, 230, (18, 62, 74), 8); p.t(w / 2, 196, "9", 62, (226, 232, 228), "mm")
    for k in range(5): [p.l([(w / 2 + s * 50, 158 + k * 19), (w / 2 + s * 68, 158 + k * 19)], (226, 232, 228), 4) for s in (-1, 1)]; [p.l([(w / 2 - 38 + k * 19, 196 + s * 50), (w / 2 - 38 + k * 19, 196 + s * 68)], (226, 232, 228), 4) for s in (-1, 1)]
    p.t(w / 2, 44, "YOUR CRADLE UPDATES TONIGHT", 33, W, "mm", gap=1); p.t(w / 2, 336, "VERSION NINE", 40, W, "mm", gap=5)
    p.t(28, 396, "TONIGHT AT NINE.", 52, (18, 62, 74)); p.t(28, 456, "You don't need to do anything.", 28, K); p.t(28, 500, "Older model? Visit your district office.", 22, K); p.l([(28, 548), (w - 28, 548)], (18, 62, 74), 2); cross(p, 46, 588, 16, (18, 62, 74)); p.t(74, 576, "SAFETY OFFICE", 24, (18, 62, 74), "lm"); p.t(74, 600, "City of Halden", 18, K, "lm"); p.bars(w - 118, 564, 84, 38); p.done(1.0, 1)
    p = P("clinic", (238, 232, 214)); w, h = p.w, p.h; p.r(0, 0, w, 420, (214, 120, 70)); p.e(w / 2, 420, 190, 190, (238, 196, 130)); p.r(0, 420, w, h, (238, 232, 214))
    poly(p, [(150, 420), (166, 300), (190, 268), (258, 268), (282, 300), (298, 420)], (40, 84, 92)); p.r(206, 226, 242, 276, (196, 140, 106)); p.e(224, 196, 42, 52, (204, 148, 112)); poly(p, [(180, 196), (182, 150), (224, 132), (266, 150), (268, 196), (256, 170), (192, 170)], (52, 36, 30)); p.e(256, 214, 5, 5, (64, 176, 156)); p.e(256, 214, 10, 10, None, (64, 176, 156), 1.5)
    p.t(w / 2, 46, "TEN MINUTES.", 60, (250, 242, 222), "mm"); p.t(w / 2, 94, "NEW CHIP.", 44, (250, 242, 222), "mm"); p.t(28, 444, "Walk in, walk out.", 36, (40, 84, 92)); p.t(28, 490, "Chip fitting and exchange, every day but Sunday.", 20, K); p.t(28, 516, "Please bring your work card.", 20, K); cross(p, 48, 586, 18, GREEN); p.t(80, 574, "NORD CLINIC", 26, K, "lm"); p.t(80, 600, "Level 2, above the metro", 18, K, "lm"); p.done(.9, 1)
    # Somebody looks for somebody: grown up, described, no picture.
    p = P("missing", (236, 234, 224)); w, h = p.w, p.h; B, R_ = (30, 40, 92), (150, 34, 30); hand(p.im, 40 * SS, 34 * SS, "MISSING", 70 * SS, R_, w=8 * SS); p.l([(34, 122), (w - 36, 116)], R_, 4)
    for j, q in enumerate(("MARTEN HOLM", "41 YEARS. TALL. GREY COAT", "SCAR ON LEFT HAND", "LAST SEEN AT THE METRO", "THE NIGHT IT HAPPENED", "", "HE IS NOT ONE OF THEM", "IF YOU SEE HIM TELL HIM", "I AM AT THE SCHOOL", "ROOM 12     ANNE")): hand(p.im, 36 * SS, (146 + j * 39) * SS, q, (27 if j == 0 else 20) * SS, B if j != 6 else R_, w=(3.4 if j == 0 else 2.5) * SS)
    for k in range(9): x = 20 + k * 45; p.l([(x, 552), (x, 620)], (150, 150, 140), 1); t = Image.new("RGB", (64 * SS, 42 * SS), (236, 234, 224)); hand(t, 6 * SS, 12 * SS, "ANNE 12", 8 * SS, B, w=1.3 * SS); t = t.rotate(90, expand=True); (k not in (2, 3, 6)) and p.im.paste(t, (int((x + 2) * SS), 554 * SS)); (k in (2, 3, 6)) and p.r(x + 1, 556, x + 44, 620, (120, 112, 96))
    p.done(.9, 1)
    p = P("lost2", (216, 206, 178)); B = (34, 34, 38); [hand(p.im, 22 * SS, (24 + j * 34) * SS, q, 18 * SS, B, w=2.6 * SS) for j, q in enumerate(("WATER IS BAD", "BOIL IT", "", "DO NOT TALK TO", "THE ONES WHO", "STAND STILL", "", "EVEN IF THEY", "KNOW YOUR NAME"))]; p.l([(20, 226), (170, 222)], B, 3); p.done(1.0, 1)
    p = P("note", (238, 228, 168)); B = (34, 44, 96); [hand(p.im, 22 * SS, (26 + j * 36) * SS, q, 17 * SS, B, w=2.2 * SS) for j, q in enumerate(("ILSE", "I TOOK THE LAST", "INSULIN. SORRY", "BACK DOOR STICKS", "PUSH HARD", "", "THEY HEAR THE", "GATE. DONT USE", "IT AT NIGHT"))]; p.done(.8, 1)
    p = P("metro", (230, 232, 226)); w, h = p.w, p.h; p.r(0, 0, w, 54, (24, 34, 44)); p.t(20, 27, "HALDEN METRO", 34, W, "lm", gap=3); p.t(w - 20, 27, "ALL LINES", 22, W, "rm")
    L = (((200, 46, 36), [(30, 130), (170, 130), (260, 220), (430, 220), (520, 310), (690, 310)]), ((26, 110, 160), [(90, 470), (90, 330), (200, 220), (260, 220), (340, 140), (640, 140)]), ((36, 136, 84), [(40, 400), (300, 400), (430, 270), (430, 90), (560, 90), (680, 200)]), ((222, 160, 34), [(180, 80), (180, 360), (290, 470), (680, 470)]))
    poly(p, [(0, 250), (120, 270), (260, 340), (420, 350), (560, 400), (712, 380), (712, 430), (550, 446), (410, 398), (250, 386), (110, 312), (0, 292)], (188, 208, 214))
    N = "QUAY NORD OPERA MILL ARSENAL ORRIN SCHOOL BRIDGE DEPOT HALL EAST TOWER GARDEN COURT LOCK FERRY WEST PARK".split(); n = 0
    for c, pts in L:
        p.l(pts, c, 9)
        for a, b in zip(pts, pts[1:]):
            x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; p.e(x, y, 7, 7, W, K, 2.5); p.d.text(((x + 11) * SS, (y - 18) * SS), N[n % len(N)], K, F(15 * SS), "lm", stroke_width=4 * SS, stroke_fill=(230, 232, 226)); n += 1
        p.e(*pts[0], 9, 9, c, K, 2); p.e(*pts[-1], 9, 9, c, K, 2)
    p.e(260, 220, 14, 14, W, K, 4); p.t(282, 246, "NORVA SQUARE", 20, K, "lm"); p.r(556, 60 + 180, 700, 270, (200, 46, 36), 4); p.t(628, 255, "YOU ARE HERE", 17, W, "mm"); p.done(.9)
    p = P("hours", (26, 62, 52)); w, h = p.w, p.h; p.r(10, 10, w - 10, h - 10, None, 8, W, 2); cross(p, w / 2, 66, 30, W); p.t(w / 2, 128, "APOTEKA NORVA", 44, W, "mm", gap=2); p.l([(40, 160), (w - 40, 160)], W, 2)
    for j, (a, b) in enumerate((("Monday", "8 - 19"), ("Tuesday", "8 - 19"), ("Wednesday", "8 - 19"), ("Thursday", "8 - 21"), ("Friday", "8 - 19"), ("Saturday", "9 - 14"), ("Sunday", "closed"))): p.t(44, 190 + j * 36, a, 28, W, "lm"); p.t(w - 44, 190 + j * 36, b, 28, W, "rm")
    p.l([(40, 440), (w - 40, 440)], W, 2); p.t(w / 2, 470, "At night please ring the bell", 24, W, "mm"); p.done(.9)
    p = P("noentry", (226, 224, 214)); p.e(157, 130, 112, 112, RED); p.r(72, 108, 242, 152, W, 4); p.t(157, 280, "NO ENTRY", 52, K, "mm", gap=2); p.done(1.0)
    p = P("voltage", (222, 176, 38)); tri(p, 140, 138, 124, K); tri(p, 140, 139, 106, (222, 176, 38)); poly(p, [(150, 66), (112, 146), (138, 146), (122, 196), (170, 124), (142, 124), (164, 66)], K); p.t(140, 244, "HIGH VOLTAGE", 42, K, "mm"); p.done(1.0)
    p = P("gas", (222, 176, 38)); tri(p, 100, 92, 84, K); tri(p, 100, 93, 70, (222, 176, 38)); p.e(100, 104, 16, 22, K); poly(p, [(84, 104), (100, 58), (116, 104)], K); p.t(100, 176, "GAS", 34, K, "mm"); p.done(1.0)
    p = P("fire", RED); p.r(80, 60, 124, 160, W, 12); p.r(92, 42, 112, 62, W); p.l([(112, 50), (146, 60), (150, 110)], W, 7); p.t(102, 182, "FIRE", 30, W, "mm"); p.done(.9)
    p = P("deliveries", (232, 230, 220)); p.r(6, 6, 414, 144, None, 6, K, 3); p.t(210, 52, "DELIVERIES", 66, K, "mm", gap=3); p.t(210, 112, "7 - 10 and 14 - 16     RING TWICE", 24, RED, "mm"); p.done(1.0)
    p = P("staff", (24, 96, 88)); p.t(157, 42, "STAFF ONLY", 50, W, "mm", gap=2); p.t(157, 84, "No customers past this door", 20, W, "mm"); p.done(.9)
    p = P("meter", (206, 208, 200)); p.t(12, 10, "MAINS   400 V   63 A", 22, K); [(p.r(14 + j * 74, 46, 76 + j * 74, 100, (40, 42, 44), 3), p.t(45 + j * 74, 73, f"{rnd.randrange(10000, 99999)}", 20, (214, 220, 214), "mm")) for j in range(4)]; p.small(14, 112, 290, 4, K, 10, 12); p.done(.9)
    p = P("plate", (120, 122, 120)); p.t(8, 13, "HALDEN METALWORKS   TYPE 4   No 22817", 18, K, "lm"); p.done(.9)

if __name__ == "__main__":
    for i in range(14): medicine(i)
    bits(); posters(); sheet.save(HERE / "Textures" / "T_Area1Label_D.png"); print("labels")
