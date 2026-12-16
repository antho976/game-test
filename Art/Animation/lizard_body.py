"""blender -b --python Art/Animation/lizard_body.py      grows the lizard's clay body round his bones (lizard.py). Saved/AnimFbx/lizard/{lizard.fbx, body.npz, look*.png}"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "Saved/AnimFbx/lizard")
from grow import V, grow, turned
B = {b["name"]: b for b in json.load(open(OUT + "/bones.json"))["bones"]}; J = {k: np.array(v["at"], float) for k, v in B.items()}; L = []; CUT = []; EYE = []
def cap(bone, a, b, ra, rb, k=7): L.append(("cap", bone, (np.array(a, float), np.array(b, float), ra, rb), k))
def egg(bone, c, r, k=9, rot=(0, 0, 0)): L.append(("egg", bone, (np.array(c, float), np.array(r, float), turned(rot)), k))

# ---- trunk: wider than high, the belly hangs, a ridge along the back
for n, w, h, down in (("pelvis", 46, 38, 2), ("spine_01", 53, 42, 8), ("spine_02", 60, 46, 12), ("spine_03", 62, 47, 13), ("spine_04", 57, 45, 9), ("chest", 52, 44, 4)): egg(n, J[n] - V(0, 0, down), (w, 40, h), 16)
for n in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "chest"): egg(n, J[n] + V(0, 0, 30), (20, 34, 14), 12)
# ---- neck: thick, loose skin under the throat
N = [J[n] for n in ("chest", "neck_01", "neck_02", "neck_03", "neck_04", "head")]
for k, (n, ra, rb) in enumerate((("neck_01", 43, 37), ("neck_01", 37, 33), ("neck_02", 33, 30), ("neck_03", 30, 28), ("neck_04", 28, 25))): cap(n, N[k] + V(0, -4 if k == 0 else 0, -2), N[k + 1] + V(0, 0, -2), ra, rb, 12)
for k, n in enumerate(("neck_01", "neck_02", "neck_03", "neck_04")): egg(n, N[k + 1] + V(0, -10, -27 + 2 * k), (17 - k, 13, 11), 6)
# ---- tail: deep and flat from the side, then a whip
T = [J[n] for n in B if n.startswith("tail_")]; T.append(T[-1] + (T[-1] - T[-2])); R = np.interp(np.arange(15), [0, 1, 4, 9, 14], [39, 35, 25, 13.5, 3.2]); cap("tail_01", J["pelvis"] + V(0, 12, 0), T[0], 42, 39, 12)
for k in range(14):
    n = f"tail_{k + 1:02d}"; cap(n, T[k], T[k + 1], R[k], R[k + 1], 10); m = (T[k] + T[k + 1]) / 2; h = (R[k] + R[k + 1]) / 2; egg(n, m + V(0, 0, h * .55), (h * .42, 21, h * .75), 6)
# ---- plates in rows, low and worn
P = [(n, J[n], 38) for n in ("chest", "spine_04", "spine_03", "spine_02", "spine_01", "pelvis")]
def plates(n, at, up, size):
    for q in (-1, 0, 1): egg(n, at + V(q * size * 1.5, 0, up - abs(q) * size * .32), (size * .42, size * 1.05, size * .6), 2.4, (0, q * 24, 0))
for n, at, up in P:
    for dy in (-11, 11): plates(n, at + V(0, dy, 0), up + 3.5, 10)
for k in range(11): plates(f"tail_{k + 1:02d}", (T[k] + T[k + 1]) / 2, (R[k] + R[k + 1]) / 2 * 1.12, max(3.2, 9 - .62 * k), ) if k < 9 else None
for k in range(1, 5): plates(("neck_01", "neck_02", "neck_03", "neck_04")[k - 1], N[k], (36, 32, 29, 27)[k - 1], 7.5 - .5 * k)
for q, s in ((1, "l"), (-1, "r")):
    S = lambda x, y, z: V(x * q, y, z); j = lambda n: J[n + s]
    # ---- front leg: the upper arm goes straight out, the forearm straight down
    sh, up, lo, fo = j("shoulder_f"), j("upper_f"), j("lower_f"), j("foot_f"); egg("shoulder_f" + s, sh + S(8, 8, 2), (30, 36, 34), 10, (0, 14 * q, 0)); egg("chest", J["chest"] + S(24, -18, -20), (26, 28, 22), 10)
    cap("upper_f" + s, up, lo, 29, 20, 10); egg("upper_f" + s, up + (lo - up) * .45 + V(0, 8, 6), (27, 19, 19), 7, (0, 18 * q, 0)); egg("upper_f" + s, up + (lo - up) * .5 + V(0, -11, -2), (25, 15, 16), 7, (0, 18 * q, 0)); egg("lower_f" + s, lo + V(0, 9, 1), (13, 12, 13), 6)
    cap("lower_f" + s, lo, fo, 19, 13.5, 8); egg("lower_f" + s, lo + (fo - lo) * .34 + S(7, -4, 0), (14, 15, 25), 7, (20, 0, 0)); egg("lower_f" + s, lo + (fo - lo) * .3 + S(-7, 3, 0), (12, 14, 24), 7, (20, 0, 0)); cap("foot_f" + s, fo + V(0, 5, -4), fo + S(4, -12, -6), 14.5, 13.5, 6)
    # ---- hind leg: a heavy thigh, the knee ahead and out
    th, kn, an = j("upper_h"), j("lower_h"), j("foot_h"); cap("upper_h" + s, th, kn, 35, 23, 12); egg("upper_h" + s, th + (kn - th) * .42 + V(0, 14, 2), (32, 25, 23), 9, (0, 8 * q, -30 * q)); egg("upper_h" + s, th + (kn - th) * .5 + V(0, -10, 4), (27, 18, 19), 8, (0, 8 * q, -30 * q)); egg("lower_h" + s, kn + V(0, -8, 1), (13, 12, 13), 6)
    cap("lower_h" + s, kn, an, 21, 14, 8); egg("lower_h" + s, kn + (an - kn) * .32 + S(1, 10, 0), (16, 16, 26), 8, (-28, 0, 0)); cap("foot_h" + s, an + V(0, 9, -5), an + S(3, -18, -7), 14.5, 14, 6); cap("tail_01", J["pelvis"] + S(20, 18, -8), T[1] + S(12, 0, -6), 24, 18, 10)
    for e in "fh":
        f = J[f"foot_{e}{s}"]
        for t in range(1, 6):
            a, b = J[f"toe{t}a_{e}{s}"], J[f"toe{t}b_{e}{s}"]; d = (b - a) / np.linalg.norm(b - a); w = 7.2 if t in (2, 3, 4) else 6.4; cap(f"foot_{e}{s}", f + V(0, -4, -6), a, 11, w + 1, 5); cap(f"toe{t}a_{e}{s}", a, b, w + .6, w - .6, 2.4); tip = b + d * np.linalg.norm(b - a) * .8; cap(f"toe{t}b_{e}{s}", b, tip, w, w - 1.6, 2.4)
            cap(f"toe{t}b_{e}{s}", tip + V(0, 0, 2), tip + d * 9 + V(0, 0, 2.5), 4.2, 3.2, 1.2); cap(f"toe{t}b_{e}{s}", tip + d * 9 + V(0, 0, 2.5), tip + d * 18 + V(0, 0, -3.5), 3.2, .9, .8)
# ---- head: a long flat wedge, brows like shelves; the jaw hangs open by some 21 degrees
h, jw = J["head"], J["jaw"]; egg("head", h + V(0, -8, 4), (27, 30, 20), 8); cap("head", h + V(0, -24, 2), h + V(0, -78, -2), 20, 13.5, 8); egg("head", h + V(0, -50, 1), (20, 38, 12), 7); egg("head", h + V(0, -84, -1), (14.5, 14, 11), 5)
a = np.radians(21); fwd = V(0, -np.cos(a), -np.sin(a)); JJ = lambda x, f, z: jw + fwd * f + V(x, 0, z)
for q in (-1, 1):
    S = lambda x, y, z: h + V(x * q, y, z); egg("head", S(20, 0, -3), (13, 22, 16), 7); egg("head", S(14.5, -33, 13), (8.5, 18, 4.6), 4.5, (6, 16 * q, 12 * q)); CUT.append(("egg", (S(24.5, -37, 6), V(5, 7.5, 4), np.eye(3)), 2)); EYE.append(S(18.2, -36.5, 6.6)); egg("head", S(17, -14, 9), (9, 10, 7), 4); egg("head", S(9, -88, 8), (4.5, 6, 3.6), 2.5); CUT.append(("egg", (S(11.5, -93, 7), V(2.2, 3.4, 1.8), np.eye(3)), 1)); CUT.append(("egg", (S(31, 6, 2), V(4, 4, 5.5), np.eye(3)), 2))
    cap("jaw", JJ(17 * q, -2, -3), JJ(15 * q, 34, -5), 10, 8, 4); cap("jaw", JJ(15 * q, 34, -5), JJ(5.5 * q, 80, -2), 8, 6.6, 4); cap("head", S(14.5, -26, -8), S(8, -86, -9), 8.5, 6.5, 4)          # lips
    for t in range(8):
        f = t / 7; x, y = 15.6 - 8 * f, -36 - 52 * f; cap("head", S(x, y, -14), S(x - .6, y + 1.5, -20.5 - 2 * (t % 2) - 1.5 * (t > 4)), 2.5, .9, .6)
        if t < 7: cap("jaw", JJ((14.4 - 8 * f) * q, 28 + 50 * f, 2), JJ((13.8 - 8 * f) * q, 27 + 50 * f, 8 + 1.5 * (t % 2)), 2.3, .9, .6)
egg("jaw", JJ(0, 4, -6), (20, 18, 10), 6); egg("jaw", JJ(0, 78, -2.5), (10, 9, 7), 4); egg("jaw", JJ(0, 38, -9), (14, 44, 5), 5); cap("jaw", JJ(0, 10, 0), JJ(0, 56, -1), 8, 5, 2.5)          # the floor of the mouth and the tongue
grow("Lizard", OUT, B, L, CUT, (((560, -860, 330), (0, 60, 70)), ((1150, 180, 260), (0, 170, 80)), ((250, -560, 190), (0, -270, 130)), ((0, 150, 1350), (0, 160, 0))), V(60, 125, 60), VOX=1.7, FACES=170000, SOFT=70, BALLS=[("head", e, 4.9) for e in EYE])
