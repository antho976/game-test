"""Turns a plan (where the hips, hands, feet and eyes go, and when) into poses on a Rig.

A plan is {channel: [(seconds, value), ...]}. Channels that are not mentioned stay as in the idle pose.
  hips     (left, forward, up) cm away from the idle      hips_r  (yaw, pitch, roll) added to the idle
  bend     (yaw, pitch, roll) of the chest against the hips, shared along the spine
  look     (yaw, pitch, roll) of the head in the room, 0 = straight ahead and level       look_w  0 keeps the idle head
  hand_l/r (left, forward, up) of the middle of the closing hand         hand_x_w  0 lets the arm hang from the chest
  fing_l/r direction the fingers point     palm_l/r direction the palm faces     pole_l/r direction the elbow goes
  foot_l/r (left, forward, up) of the ball of the foot     foot_x_r  (yaw against the idle foot, heel lift, toe lift, roll)
  knee_l/r direction the knee goes     shrug_l/r (up, forward) degrees     fist_l/r  (fingers, thumb, index) 0 open .. 1 closed"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from rig import *

VEC = {"hand_l", "hand_r", "fing_l", "fing_r", "palm_l", "palm_r", "pole_l", "pole_r", "foot_l", "foot_r", "knee_l", "knee_r", "hips"}
PARTS = {s: dict(a=("upperarm_" + s, "lowerarm_" + s, "hand_" + s), l=("thigh_" + s, "calf_" + s, "foot_" + s)) for s in "lr"}


def curve(keys, t, soft=1.2, loop=0):
    """Eased keys without overshoot, then a little smoothing so that speed never jumps."""
    k = sorted(keys, key=lambda x: x[0]); T = np.array([x[0] for x in k], float); V = np.array([np.atleast_1d(x[1]) for x in k], float); fps = 1 / (t[1] - t[0]) if len(t) > 1 else 30.
    if len(T) == 1: return np.repeat(V, len(t), 0)
    if loop:
        L = loop; T = np.concatenate([T - L, T, T + L]); V = np.concatenate([V, V, V]); keep = np.concatenate([[True], np.diff(T) > 1e-6]); out = PchipInterpolator(T[keep], V[keep])(t)
        return gaussian_filter1d(out, soft, axis=0, mode="nearest") if soft else out
    pad = 8; tt = np.concatenate([t[0] - np.arange(pad, 0, -1) / fps, t, t[-1] + np.arange(1, pad + 1) / fps]); out = PchipInterpolator(T, V)(np.clip(tt, T[0], T[-1]))
    return (gaussian_filter1d(out, soft, axis=0) if soft else out)[pad:-pad]


def home(rig):
    """The idle pose in the words of a plan."""
    g, p, i = rig.gr0, rig.gp0, rig.ix; h = dict(hips=np.zeros(3), hips_r=np.zeros(3), bend=np.zeros(3), look=np.zeros(3), look_w=0., waist_w=0.)
    for s in "lr":
        H = g[i["hand_" + s]]; F = H @ rig.palm[s]; side = 1 if s == "l" else -1
        h.update({"hand_" + s: p[i["hand_" + s]] + H @ rig.grip[s], "fing_" + s: F[:, 0], "palm_" + s: F[:, 2], "hand_" + s + "_w": 0., "foot_" + s: p[i["ball_" + s]] * [1, 1, 0], "foot_" + s + "_r": np.zeros(4), "shrug_" + s: np.zeros(2), "fist_" + s: np.zeros(3),
                  "hang_" + s: .7})
        a, b, c = (p[i[n]] for n in PARTS[s]["a"]); u = unit(c - a); h["pole_" + s] = unit((b - a) - u * np.dot(b - a, u))
        a, b, c = (p[i[n]] for n in PARTS[s]["l"]); u = unit(c - a); h["knee_" + s] = unit((b - a) - u * np.dot(b - a, u))
    return h


def to_space(name, v):
    v = np.asarray(v, float); return np.stack([v[..., 0], -v[..., 1], v[..., 2]], -1) if name in VEC else v


ROUND = np.array([-1., -1, 1])


def sample(rig, plan, t, loop=0, soft=1.2):
    """All channels at all times, in rig space. "idle+180" is the idle pose after turning right round."""
    h = home(rig); p0 = rig.gp0[rig.ix["pelvis"]]; out = {}
    def value(c, v):
        if v is None: return h[c]
        if isinstance(v, str): return p0 * ROUND - p0 if c == "hips" else h[c] * ROUND
        return to_space(c, v)
    for c, v in h.items():
        if c in plan:
            out[c] = curve([(k[0], value(c, k[1])) for k in plan[c]], t, soft, loop)
        else: out[c] = np.repeat(np.atleast_1d(np.asarray(v, float))[None], len(t), 0)
    unknown = set(plan) - set(h); assert not unknown, unknown
    return out


def solve(rig, c, f):
    """Frame f of the sampled channels c -> global rotations and positions, and how far each limb fell short."""
    i = rig.ix; g0, p0 = rig.gr0, rig.gp0; gr, gp = g0.copy(), p0.copy(); v = {k: x[f] for k, x in c.items()}; short = {}
    hip = turn(*v["hips_r"]); pel = i["pelvis"]; gp[pel] = p0[pel] + v["hips"]; gr[pel] = hip @ g0[pel]
    delta = {"pelvis": hip}; b = v["bend"]
    for n in SPINE:
        w = SHARE[n]; delta[n] = hip @ turn(b[0] * w, b[1] * w, b[2] * w)
    chest = delta["spine_05"]; lw = float(v["look_w"][0]); face0 = g0[i["head"]] @ rig.rest[0][0, i["head"]].T; want = turn(*v["look"]) @ face0.T; head = slerp(chest, want, lw) if lw > 0 else chest
    delta.update(neck_01=slerp(chest, head, .3), neck_02=slerp(chest, head, .62), head=head)
    for s in "lr":
        up, fw = v["shrug_" + s]; k = 1 if s == "l" else -1
        delta["clavicle_" + s] = chest @ rv2m(-Y * np.radians(up) * k) @ rv2m(-Z * np.radians(fw) * k)
        rvh = m2rv(chest); hang = float(v["hang_" + s][0]); yaw = np.arctan2(chest[1, 0] - chest[0, 1], chest[0, 0] + chest[1, 1]); arm = slerp(chest, rv2m(Z * yaw), hang)       # a hanging arm keeps pointing down when he bows
        for n in PARTS[s]["a"]: delta[n] = arm
    # Every bone follows the nearest bone above it that has been given a turn.
    d = [None] * len(rig.names); d[0] = np.eye(3)
    for j, p in enumerate(rig.parent):
        if p < 0: continue
        n = rig.names[j]; d[j] = delta.get(n, d[p])
        if j != pel: gp[j] = gp[p] + gr[p] @ rig.lp[j]
        gr[j] = d[j] @ g0[j]
    lr = rig.idle[0].copy()
    for s in "lr":
        k = 1 if s == "l" else -1
        # Leg
        yaw, lift, toe, roll = v["foot_" + s + "_r"]; at, F = rig.ankle(s, v["foot_" + s], yaw, lift, toe, roll); hinge = rig.sign["hinge_thigh_" + s]; names = PARTS[s]["l"]
        short["leg_" + s] = rig.limb(gr, gp, names, (rig.sign["thigh_" + s], rig.sign["calf_" + s]), hinge, at, unit(v["knee_" + s])); gr[i["foot_" + s]] = F
        ball = i["ball_" + s]; bend = turn(yaw) @ rig.foot_axes(s) @ rv2m(X * np.radians(-toe)) @ rig.foot_axes(s).T; gr[ball] = bend @ g0[ball]; gp[ball] = gp[i["foot_" + s]] + F @ rig.lp[ball]
        # Arm
        w = float(v["hand_" + s + "_w"][0])
        if w > 1e-3:
            names = PARTS[s]["a"]; H = frame(v["fing_" + s], v["palm_" + s]) @ rig.palm[s].T; goal = v["hand_" + s] - H @ rig.grip[s]; a = [gr[i[n]].copy() for n in names]; hand0 = a[2]
            short["arm_" + s] = rig.limb(gr, gp, names, (rig.sign["upperarm_" + s], rig.sign["lowerarm_" + s]), rig.sign["hinge_upperarm_" + s], goal, unit(v["pole_" + s])); gr[i["hand_" + s]] = H
            if w < .999:
                for n, o in zip(names, a): gr[i[n]] = slerp(o, gr[i[n]], w)
                for n in names[1:]: gp[i[n]] = gp[rig.parent[i[n]]] + gr[rig.parent[i[n]]] @ rig.lp[i[n]]
    return gr, gp, short


def build(rig, c):
    """Whole clip -> local rotations [T,J,3,3] and pelvis-carrying positions [T,J,3]."""
    T = len(c["hips"]); main = {rig.ix[n] for n in ["root", "pelvis", "neck_01", "neck_02", "head"] + SPINE + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")]}
    LR = np.repeat(rig.idle[0][None], T, 0); LP = np.repeat(rig.idle[1][None], T, 0); shorts = []
    for f in range(T):
        gr, gp, short = solve(rig, c, f); shorts.append(short)
        for j in main:
            p = rig.parent[j]
            if p >= 0: LR[f, j] = gr[p].T @ gr[j]
        LP[f, rig.ix["pelvis"]] = gr[0].T @ (gp[rig.ix["pelvis"]] - gp[0])
        for s in "lr": rig.close_hand(LR[f], s, c["fist_" + s][f])
    return LR, LP, shorts
