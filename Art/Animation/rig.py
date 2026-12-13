"""A MetaHuman body as numbers: forward kinematics, inverse kinematics and posing by intent.

Space: centimetres, right-handed, x is the character's left, y is BEHIND him, z is up (Unreal's mesh space with y flipped).
Intent is written as P(left, forward, up), so a point 45 cm in front on the floor is P(0, 45, 0)."""
import glob, os
import numpy as np
import uasset_anim

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); CHARS = ROOT + "/Content/Characters/"
X, Y, Z = np.eye(3)
SPINE = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
SHARE = dict(spine_01=.12, spine_02=.34, spine_03=.58, spine_04=.82, spine_05=1.0)      # how much of the bend each bone has by then


def P(left, forward, up): return np.array([left, -forward, up], float)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def q2m(q):
    x, y, z, w = np.moveaxis(unit(np.asarray(q, float)), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def rv2m(v):
    """Rotation vector (radians) to matrix."""
    v = np.asarray(v, float); a = np.linalg.norm(v, axis=-1, keepdims=True); u = v / np.maximum(a, 1e-12)
    return q2m(np.concatenate([u * np.sin(a / 2), np.cos(a / 2)], -1))


def m2q(m):
    m = np.asarray(m, float); t = np.trace(m, axis1=-2, axis2=-1); d = np.stack([m[..., 0, 0], m[..., 1, 1], m[..., 2, 2], t], -1); k = np.argmax(d, -1); q = np.empty(m.shape[:-2] + (4,))
    for c in range(4):
        s = k == c
        if not np.any(s): continue
        a = m[s]
        if c == 3: v = np.stack([a[:, 2, 1] - a[:, 1, 2], a[:, 0, 2] - a[:, 2, 0], a[:, 1, 0] - a[:, 0, 1], 1 + t[s]], -1)
        else:
            i, j, l = c, (c + 1) % 3, (c + 2) % 3; v = np.empty((len(a), 4)); v[:, i] = 1 + a[:, i, i] - a[:, j, j] - a[:, l, l]; v[:, j] = a[:, j, i] + a[:, i, j]; v[:, l] = a[:, l, i] + a[:, i, l]; v[:, 3] = a[:, l, j] - a[:, j, l]
        q[s] = unit(v)
    return q


def m2rv(m):
    q = m2q(np.asarray(m, float)[None] if np.ndim(m) == 2 else m); q = np.where(q[..., 3:] < 0, -q, q); s = np.linalg.norm(q[..., :3], axis=-1, keepdims=True); out = q[..., :3] / np.maximum(s, 1e-12) * 2 * np.arctan2(s, q[..., 3:])
    return out[0] if np.ndim(m) == 2 else out


def slerp(a, b, t): return a @ rv2m(m2rv(np.swapaxes(a, -1, -2) @ b) * (np.asarray(t, float)[..., None] if np.ndim(t) else t))


def turn(yaw=0, pitch=0, roll=0):
    """Degrees. Yaw turns to the left, pitch bows forward and down, roll tips to the right."""
    y, p, r = np.radians([yaw, pitch, roll]); return rv2m(Z * y) @ rv2m(X * p) @ rv2m(-Y * r)


def frame(x, z):
    """Axes as columns: x exactly along x, z as near z as it can be."""
    x = unit(x); y = unit(np.cross(z, x)); return np.stack([x, y, np.cross(x, y)], -1)


def flip_p(p): return np.asarray(p) * [1, -1, 1]
def flip_q(q): return np.asarray(q) * [-1, 1, -1, 1]


class Rig:
    def __init__(self, reference, scale=1.0):
        self.names = [b[0] for b in reference]; self.ix = {k: i for i, n in enumerate(self.names) for k in (n, n.lower())}; self.parent = [b[1] for b in reference]
        self.lp = np.array([flip_p(b[2]) for b in reference]) * scale; self.lr = q2m(np.array([flip_q(b[3]) for b in reference])); self.rest = self.fk(self.lr[None], self.lp[None])
        self.idle = None

    def load(self, path):
        """A clip made for this skeleton: local rotations [T,J,3,3] and positions [T,J,3]."""
        t = uasset_anim.tracks(path); n = len(t["pelvis"][0]); lr, lp = np.repeat(self.lr[None], n, 0), np.repeat(self.lp[None], n, 0)
        for b, (p, q) in t.items(): b = self.ix[b.lower()]; lp[:, b] = flip_p(p); lr[:, b] = q2m(flip_q(q))
        return lr, lp

    def fk(self, lr, lp):
        gr, gp = np.empty_like(lr), np.empty_like(lp)
        for i, p in enumerate(self.parent):
            if p < 0: gr[:, i], gp[:, i] = lr[:, i], lp[:, i]
            else: gr[:, i] = gr[:, p] @ lr[:, i]; gp[:, i] = gp[:, p] + np.einsum("tij,tj->ti", gr[:, p], lp[:, i])
        return gr, gp

    def set_idle(self, lr, lp):
        self.idle = (lr, lp); gr, gp = self.fk(lr[None], lp[None]); self.gr0, self.gp0 = gr[0], gp[0]; i = self.ix
        self.length = {s: (np.linalg.norm(self.lp[i["lowerarm_" + s]]), np.linalg.norm(self.lp[i["hand_" + s]])) for s in "lr"}
        self.leg = {s: (np.linalg.norm(self.lp[i["calf_" + s]]), np.linalg.norm(self.lp[i["foot_" + s]])) for s in "lr"}
        # Each limb bone runs along its own x; elbows and knees turn round z. Signs come from the bent rest and idle poses.
        self.sign = {}
        for a, b in (("upperarm", "lowerarm"), ("lowerarm", "hand"), ("thigh", "calf"), ("calf", "foot")):
            for s in "lr": self.sign[a + "_" + s] = np.sign(self.lp[i[f"{b}_{s}"]][0])
        for a, b, c in (("upperarm", "lowerarm", "hand"), ("thigh", "calf", "foot")):
            for s in "lr":
                A, B, C = (gp[0, i[f"{n}_{s}"]] for n in (a, b, c)); self.sign["hinge_" + a + "_" + s] = np.sign(np.dot(np.cross(B - A, C - B), gr[0, i[f"{a}_{s}"]][:, 2]))
        # The hand as a person would describe it: where the fingers point and where the palm faces.
        gr, gp = self.rest; self.palm, self.grip = {}, {}
        for s in "lr":
            H = gr[0, i["hand_" + s]]; o = gp[0, i["hand_" + s]]; f = unit(gp[0, i["middle_01_" + s]] - o); across = gp[0, i["index_01_" + s]] - gp[0, i["pinky_01_" + s]]
            n = unit(np.cross(f, across)) * (1 if s == "r" else -1)
            thumb = gp[0, i["thumb_03_" + s]] - gp[0, i["index_01_" + s]]; n = n if np.dot(n, gp[0, i["middle_03_" + s]] - gp[0, i["middle_01_" + s]]) > 0 else -n
            self.palm[s] = H.T @ frame(f, n); self.grip[s] = H.T @ (gp[0, i["middle_01_" + s]] + f * 2.5 + n * 3.2 - o)       # middle of a closing hand
        # Fingers curl round the line across the knuckles, measured in the open hand of the rest pose.
        self.curl = {}
        for s in "lr":
            F = gr[0, i["hand_" + s]] @ self.palm[s]; axis = np.cross(F[:, 0], F[:, 2])
            for f in ("thumb", "index", "middle", "ring", "pinky"):
                for n in ("01", "02", "03"):
                    j = i[f"{f}_{n}_{s}"]; ax = axis
                    if f == "thumb":                 # the thumb folds across the palm, towards the little finger
                        along = unit(gp[0, i["thumb_03_" + s]] - gp[0, i["thumb_02_" + s]]); to = unit(gp[0, i["ring_01_" + s]] + F[:, 2] * 2.5 - gp[0, i["thumb_03_" + s]]); ax = unit(np.cross(along, to))
                    self.curl[f, n, s] = gr[0, j].T @ ax

    def close_hand(self, lr, s, fist):
        """fist = (fingers, thumb, index), 0 as in the idle pose, 1 closed, below 0 straighter."""
        for f, amount, k in (("thumb", fist[1], (.2, .5, .6)), ("index", fist[2], (.95, 1.25, .75)), ("middle", fist[0], (1.0, 1.3, .8)), ("ring", fist[0], (1.05, 1.3, .8)), ("pinky", fist[0], (1.05, 1.2, .75))):
            for n, a in zip(("01", "02", "03"), k): j = self.ix[f"{f}_{n}_{s}"]; lr[j] = lr[j] @ rv2m(self.curl[f, n, s] * a * amount)

    # ------------------------------------------------------------ posing
    def ankle(self, s, at, yaw=0., lift=0., toe=0., roll=0.):
        """Where the ankle is and how the foot is turned when the ball of the foot is at `at` (its floor point) and the heel is `lift` degrees up.
        Yaw is relative to where the foot points in the idle pose. `toe` lifts the toes round the heel instead."""
        i = self.ix; F = self.gr0[i["foot_" + s]]; a0, b0 = self.gp0[i["foot_" + s]], self.gp0[i["ball_" + s]]
        tilt = lambda a: turn(yaw) @ self.foot_axes(s) @ rv2m(X * np.radians(a)) @ rv2m(Y * np.radians(roll)) @ self.foot_axes(s).T
        return np.array([at[0], at[1], at[2] + b0[2]]) + tilt(lift) @ (a0 - b0), tilt(lift - toe) @ F

    def foot_axes(self, s):
        d = self.gp0[self.ix["ball_" + s]] - self.gp0[self.ix["foot_" + s]]; d[2] = 0; f = unit(d); return np.stack([np.cross(-f, Z), -f, Z], -1)       # x left, y back, z up, along this foot

    def limb(self, gr, gp, names, sign, hinge, goal, pole):
        """Two-bone reach. Returns how far short of the goal it fell."""
        a, b, c = (self.ix[n] for n in names); A = gp[a]; l1, l2 = np.linalg.norm(self.lp[b]), np.linalg.norm(self.lp[c]); v = goal - A; full = np.linalg.norm(v); d = np.clip(full, abs(l1 - l2) + .5, (l1 + l2) * .9985); u = unit(v)
        side = pole - u * np.dot(pole, u); side = unit(side); ca = np.clip((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1); B = A + u * l1 * ca + side * l1 * np.sqrt(1 - ca * ca); C = A + u * d
        n = unit(np.cross(B - A, C - B)) * hinge
        gr[a] = frame((B - A) * sign[0], n); gr[b] = frame((C - B) * sign[1], n); gp[b], gp[c] = B, C
        return full - d

    def local(self, gr, gp, lr0, lp0):
        """Global rotations back to local ones; only the pelvis and root keep their own positions."""
        lr, lp = lr0.copy(), lp0.copy()
        for i, p in enumerate(self.parent): lr[i] = gr[p].T @ gr[i] if p >= 0 else gr[i]
        i = self.ix["pelvis"]; lp[i] = gr[0].T @ (gp[i] - gp[0]); return lr, lp


def _neutral(r):
    """Standing straight, with Elias's relaxed fingers: the base for people who never use his idle."""
    lr = r.rest_lr.copy(); e = elias()
    for n, i in e.ix.items():
        if any(n.startswith(f) for f in ("thumb", "index", "middle_", "ring", "pinky")): lr[r.ix[n]] = e.idle[0][i]
    r.set_idle(lr, r.lp); return r


def mesh_of(name):
    """The person's own built body: here, or in a sibling worktree where the cast is being made. None when there is none yet."""
    rel = f"Content/Characters/{name}/Built/{name}/Body/SKM_MHC_{name}_BodyMesh.uasset"; found = [p for p in [f"{ROOT}/{rel}"] + sorted(glob.glob(os.path.dirname(ROOT) + "/*/" + rel)) if os.path.exists(p)]; return found[0] if found else None


def tall(reference):
    r = Rig(reference); return r.rest[1][0, r.ix["head"], 2]


def person(name):
    """Mara and Lily stand in on Epic's base skeleton until their own bodies exist; Lily is scaled to 1.38 m."""
    own = mesh_of(name); ref = uasset_anim.reference(own or CHARS + "MetaHumanCommon/Female/Medium/NormalWeight/Body/metahuman_base_skel.uasset")
    r = Rig(ref, 1.0 if own or name != "Lily" else 138.0 / (tall(ref) + 13.5)); r.own = bool(own); r.rest_lr = r.lr; return _neutral(r)


def elias():
    r = Rig(uasset_anim.reference(CHARS + "Elias/Built/Elias/Body/SKM_MHC_Elias_BodyMesh.uasset")); r.clip_dir = CHARS + "Elias/Anims/"
    lr, lp = r.load(r.clip_dir + "Unarmed/MM_Idle.uasset"); r.idle_clip = (lr, lp); r.set_idle(lr[0], lp[0]); r.own = True; return r
