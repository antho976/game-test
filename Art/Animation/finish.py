"""Plan + Kimodo -> finished clip, and the numbers that say whether it is any good."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import pose, soma
from rig import *

MAIN = ["pelvis"] + SPINE + ["neck_01", "neck_02", "head"] + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")]
FPS = 30


def smooth_rot(R, sigma):
    q = m2q(R)
    for t in range(1, len(q)): q[t] *= np.sign(np.sum(q[t] * q[t - 1])) or 1
    return q2m(gaussian_filter1d(q, sigma, axis=0))


def solved(rig, c):
    """The plan on its own: main bone rotations and pelvis path, plus how far short the limbs fell."""
    T = len(c["hips"]); R = {b: np.empty((T, 3, 3)) for b in MAIN}; P = np.empty((T, 3)); worst = {}
    for f in range(T):
        gr, gp, sh = pose.solve(rig, c, f); P[f] = gp[rig.ix["pelvis"]]
        for b in MAIN: R[b][f] = gr[rig.ix[b]]
        for k, v in sh.items():
            if v > worst.get(k, (0,))[0]: worst[k] = (round(float(v), 1), f)
    return R, P, worst


def marry(plan, kim, keys, mix=1.0):
    """Kimodo's motion, bent so that it passes exactly through the planned key poses."""
    (Rp, Pp), (Rk, Pk) = plan, kim; T = len(Pp); t = np.arange(T); keys = np.array(sorted(set(keys))); R = {}
    for b in MAIN:
        k = smooth_rot(Rk[b], .8); off = m2rv(Rp[b][keys] @ np.swapaxes(k[keys], -1, -2)); o = PchipInterpolator(keys, off)(t); R[b] = rv2m(o) @ k
        if mix < 1: R[b] = slerp(Rp[b], R[b], mix)
    k = gaussian_filter1d(Pk, .8, axis=0); P = k + PchipInterpolator(keys, (Pp - k)[keys])(t); return R, Pp + (P - Pp) * mix


def contacts(rig, R, P, c, pins, over=None):
    """Puts the feet exactly where the plan has them and the hands too, as far as `pins` says (one weight per frame)."""
    T = len(P); lr, lp = soma.pose_from(rig, R, P); gr, gp = rig.fk(lr, lp); i = rig.ix
    for f in range(T):
        G, Q = gr[f], gp[f]
        for s in "lr":
            yaw, lift, toe, roll = c["foot_" + s + "_r"][f]; at, F = rig.ankle(s, c["foot_" + s][f], yaw, lift, toe, roll); n = pose.PARTS[s]["l"]; a, b, e = (i[x] for x in n); u = unit(Q[e] - Q[a]); k = (Q[b] - Q[a]) - u * np.dot(Q[b] - Q[a], u)
            pole = unit(k + unit(c["knee_" + s][f]) * 2.0); rig.limb(G, Q, n, (rig.sign["thigh_" + s], rig.sign["calf_" + s]), rig.sign["hinge_thigh_" + s], at, pole); G[e] = F; j = i["ball_" + s]; A = turn(yaw) @ rig.foot_axes(s); G[j] = A @ rv2m(X * np.radians(-toe)) @ rig.foot_axes(s).T @ rig.gr0[j]
            w = float(pins[s][f])
            if w > 1e-3:
                n = pose.PARTS[s]["a"]; a, b, e = (i[x] for x in n); H = slerp(G[e], frame(c["fing_" + s][f], c["palm_" + s][f]) @ rig.palm[s].T, w); goal = Q[e] + w * (c["hand_" + s][f] - H @ rig.grip[s] - Q[e]); u = unit(Q[e] - Q[a]); k = (Q[b] - Q[a]) - u * np.dot(Q[b] - Q[a], u)
                pole = unit(k * (1 - .6 * w) + unit(c["pole_" + s][f]) * 12 * w + 1e-6); rig.limb(G, Q, n, (rig.sign["upperarm_" + s], rig.sign["lowerarm_" + s]), rig.sign["hinge_upperarm_" + s], goal, pole); G[e] = H
    out = {b: gr[:, i[b]] for b in MAIN}; lr, lp = soma.pose_from(rig, out, P)
    for f in range(T):
        for s in "lr": rig.close_hand(lr[f], s, c["fist_" + s][f])
    return lr, lp


def soften(rig, lr, pins):
    """Takes the last small kinks out of the arms wherever the hand is not held to something."""
    for s in "lr":
        free = 1 - gaussian_filter1d(pins[s], 1.5)
        for b in ("clavicle_", "upperarm_", "lowerarm_", "hand_"): j = rig.ix[b + s]; lr[:, j] = np.stack([slerp(a, b_, w) for a, b_, w in zip(lr[:, j], smooth_rot(lr[:, j], 1.5), free)])


def close_loop(lr, lp, n, over):
    """Frames -over..n+over -> a seamless 0..n (the last frame equals the first)."""
    R, P = lr[over:over + n + 1].copy(), lp[over:over + n + 1].copy()
    for t in range(over):
        w = .5 - .5 * np.cos(np.pi * t / over); R[t] = slerp(lr[over + n + t], R[t], w); P[t] = lp[over + n + t] * (1 - w) + P[t] * w
    R[n], P[n] = R[0], P[0]; return R, P


# ---------------------------------------------------------------- judging
def angles(rig, lr):
    out = {}
    for n in [f"{b}_{s}" for b in ("lowerarm", "calf") for s in "lr"]:
        j = rig.ix[n]; out[n] = np.degrees(np.linalg.norm(m2rv(lr[:, j]), axis=-1))
    return out


def seg_dist(p, a, b):
    u = b - a; t = np.clip(np.sum((p - a) * u, -1) / np.sum(u * u, -1), 0, 1); return np.linalg.norm(p - (a + u * t[..., None]), axis=-1)


def judge(rig, lr, lp, c, loop, size=1.0):
    gr, gp = rig.fk(lr, lp); i = rig.ix; T = len(lr); r = {}
    slide = 0
    for s in "lr":
        for n, ch in (("ball_" + s, "foot_" + s),):
            at = c[ch]; still = (np.abs(np.gradient(at, axis=0)).max(-1) < .02) & (at[:, 2] < .3); p = gp[:, i[n], :2]; start = None
            for t in range(T + 1):
                if t < T and still[t]: start = t if start is None else start; continue
                if start is not None and t - start > 2: slide = max(slide, np.linalg.norm(p[start:t] - p[start], axis=-1).max())
                start = None
    r["foot_slide_cm"] = slide
    low = min(gp[:, i["ball_" + s], 2].min() for s in "lr"); r["ball_lowest_cm"] = low
    a = angles(rig, lr); r["pop_deg"] = max((np.abs(np.diff(v, 2)).max(), n, int(np.abs(np.diff(v, 2)).argmax()) + 1) for n, v in a.items())
    v = np.diff(gp[:, [i[b] for b in ("hand_l", "hand_r", "head", "pelvis")]], 3, axis=0); r["hand_jerk_cm"] = float(np.linalg.norm(v, axis=-1)[:, :2].max()); r["body_jerk_cm"] = float(np.linalg.norm(v, axis=-1)[:, 2:].max())
    close = {}
    for s in "lr":
        for part, A, B, rad in (("belly", "pelvis", "spine_03", 12.5), ("chest", "spine_03", "spine_05", 13.0), ("head", "neck_02", "head", 8.0), ("thigh_l", "thigh_l", "calf_l", 7.5), ("thigh_r", "thigh_r", "calf_r", 7.5)):
            for tip in ("hand_" + s, "middle_02_" + s):
                d = seg_dist(gp[:, i[tip]], gp[:, i[A]], gp[:, i[B]]) - (rad + 1.0) * size; t = int(d.argmin())
                if d[t] < 0: close[f"{tip}>{part}"] = (round(float(d[t]), 1), t)
    r["inside_body"] = close
    if loop: r["seam_deg"] = float(np.degrees(np.linalg.norm(m2rv((np.swapaxes(lr[-1], -1, -2) @ lr[0])), axis=-1)).max())
    return r
