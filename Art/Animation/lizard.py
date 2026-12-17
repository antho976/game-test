"""A lizard 9 m long, built like a Komodo dragon: low, heavy, legs out to the sides. His bones, how a pose is made from a few numbers, and legs that reach for the ground.
    $PY Art/Animation/lizard.py      writes his skeleton for lizard_body.py (Blender), which grows the body round it.
Places: cm, x to his left, y behind him, z up. He looks along -y."""
import json, os
import numpy as np
from scipy.spatial.transform import Rotation as Rot

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = ROOT + "/Saved/AnimFbx/lizard"; FPS = 30
V = lambda *a: np.array(a, float); unit = lambda v: v / max(np.linalg.norm(v), 1e-9)
SPINE = ["spine_01", "spine_02", "spine_03", "spine_04", "chest"]; NECK = ["neck_01", "neck_02", "neck_03", "neck_04"]; TAIL = [f"tail_{n:02d}" for n in range(1, 15)]; LEGS = ("fl", "fr", "hl", "hr")


def bones():
    """{name: (place at rest, parent)}. He stands straight, feet flat, the mouth a little open so that it is really a mouth."""
    B = dict(pelvis=(V(0, 118, 112), None)); up = "pelvis"
    for n, y, z in zip(SPINE, (72, 28, -16, -60, -102), (117, 121, 123, 122, 119)): B[n] = (V(0, y, z), up); up = n
    for n, y, z in zip(NECK, (-142, -174, -205, -234), (124, 133, 143, 151)): B[n] = (V(0, y, z), up); up = n
    B["head"] = (V(0, -260, 155), up); B["jaw"] = (V(0, -268, 143), "head"); up = "pelvis"
    for k, n in enumerate(TAIL): f = k / 13; B[n] = (V(0, 152 + 33 * k + .55 * k * k, 108 - 92 * f ** .82), up); up = n
    for s, q in (("l", 1), ("r", -1)):
        B["shoulder_f" + s] = (V(24 * q, -104, 122), "chest"); B["upper_f" + s] = (V(44 * q, -106, 112), "shoulder_f" + s); B["lower_f" + s] = (V(98 * q, -84, 92), "upper_f" + s); B["foot_f" + s] = (V(101 * q, -112, 17), "lower_f" + s)
        B["upper_h" + s] = (V(33 * q, 122, 106), "pelvis"); B["lower_h" + s] = (V(92 * q, 84, 96), "upper_h" + s); B["foot_h" + s] = (V(100 * q, 132, 19), "lower_h" + s)
        for e, (dx, dy) in (("f", (4, -14)), ("h", (3, -20))):
            f = B[f"foot_{e}{s}"][0]
            for t, (way, ln) in enumerate(zip((-34, -10, 10, 30, 62) if e == "f" else (-30, -8, 8, 24, 60), (17, 23, 25, 23, 17) if e == "f" else (18, 27, 33, 35, 22))):          # degrees outwards from straight ahead, cm
                d = V(np.sin(np.radians(way)) * q, -np.cos(np.radians(way)), 0); a = V(f[0] + dx * q, f[1] + dy, 8) + d * 5 + V((t - 2) * 4.5 * q, 0, 0); B[f"toe{t + 1}a_{e}{s}"] = (a, f"foot_{e}{s}"); B[f"toe{t + 1}b_{e}{s}"] = (a + d * ln * .55 + V(0, 0, -1.5), f"toe{t + 1}a_{e}{s}")
    return B


class Lizard:
    """Turns are kept against rest: at rest every bone's turn is the identity, so a turn of the whole body is just that turn."""
    def __init__(self):
        B = bones(); self.names = list(B); self.ix = {n: k for k, n in enumerate(self.names)}; self.parent = [self.ix[B[n][1]] if B[n][1] else -1 for n in self.names]; self.at = np.array([B[n][0] for n in self.names]); self.off = np.array([self.at[k] - (self.at[p] if p >= 0 else 0) for k, p in enumerate(self.parent)])
        self.len = {e: (np.linalg.norm(self.at[self.ix[f"lower_{e}"]] - self.at[self.ix[f"upper_{e}"]]), np.linalg.norm(self.at[self.ix[f"foot_{e}"]] - self.at[self.ix[f"lower_{e}"]])) for e in LEGS}

    def fk(self, R, root):
        """R [J, 3, 3]: each bone's turn in the world (against rest). root: where the pelvis is."""
        Q = np.zeros((len(self.names), 3))
        for k, p in enumerate(self.parent): Q[k] = root if p < 0 else Q[p] + R[p] @ self.off[k]
        return Q

    def leg(self, R, Q, e, goal, foot, knee):
        """The foot's joint goes to `goal` with turn `foot`; the knee points towards `knee`. Writes into R and Q. Returns how far it came short."""
        i = self.ix; a, b, c = i[f"upper_{e}"], i[f"lower_{e}"], i[f"foot_{e}"]; l1, l2 = self.len[e]; d = goal - Q[a]; D = np.linalg.norm(d); full = (l1 + l2) * .992; short = max(0, D - full); u = d / max(D, 1e-6); D = np.clip(D, abs(l1 - l2) + 4, full); goal = Q[a] + u * D
        x = (l1 * l1 + D * D - l2 * l2) / (2 * D); h = np.sqrt(max(l1 * l1 - x * x, 0)); p = unit(knee - u * np.dot(knee, u)); K = Q[a] + u * x + p * h
        for j, frm, to in ((a, Q[a], K), (b, K, goal)):
            # the bone's own axes at rest (along it, and the way the knee bends) onto the ones it needs
            r1, r2 = (self.at[b] - self.at[a], self.at[c] - self.at[b]); along = r1 if j == a else r2; n0 = unit(np.cross(r1, r2)); n1 = unit(np.cross(K - Q[a], goal - K)); A = np.stack([unit(along), n0, np.cross(unit(along), n0)], 1); w = unit(to - frm); n1 = unit(n1 - w * np.dot(n1, w)); R[j] = np.stack([w, n1, np.cross(w, n1)], 1) @ A.T
        R[c] = foot; Q[b], Q[c] = K, goal
        for k, n in enumerate(self.names):
            if n.startswith("toe") and n.endswith("_" + e): Q[k] = Q[self.parent[k]] + R[self.parent[k]] @ self.off[k]
        return short


def rz(d): return Rot.from_euler("z", d, degrees=True).as_matrix()
def rx(d): return Rot.from_euler("x", -d, degrees=True).as_matrix()          # + lifts the nose: he looks along -y
def ry(d): return Rot.from_euler("y", d, degrees=True).as_matrix()          # + rolls him onto his left side


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); B = bones(); json.dump(dict(bones=[dict(name=n, parent=p, at=a.round(3).tolist()) for n, (a, p) in B.items()]), open(OUT + "/bones.json", "w"), indent=1); z = Lizard(); print(len(B), "bones, legs", {k: np.round(v) for k, v in z.len.items()}, "tail ends at", B["tail_14"][0].round())
