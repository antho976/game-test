"""Corrections that leave the acting alone: an offset on top of the take, only around one moment, shared by the whole body,
and let in only while the body moves anyway (what Unreal's Adjustment Blend does)."""
import numpy as np
import acting, finish, pose, rig, soma, words
from rig import m2rv, rv2m, slerp, unit

SHARE = [("spine_01", .10), ("spine_02", .12), ("spine_03", .14), ("spine_04", .14), ("spine_05", .14), ("clavicle_", .35)]      # how much of what is missing each takes in a round


def clean(M):
    """The nearest true rotation. Takes and inverses that are off by a thousandth grow without end when they are used again and again."""
    u, _, v = np.linalg.svd(M); d = np.linalg.det(u @ v); u[..., -1] *= np.asarray(d)[..., None]; return u @ v


def moving(p, a, b):
    """0 at frame a to 1 at frame b, rising as fast as the point p travels: nothing creeps while it rests."""
    d = np.linalg.norm(np.diff(p[a:b + 1], axis=0), axis=-1) + 1e-4; w = np.concatenate([[0], np.cumsum(d)]); return w / w[-1]


def reach(r, lr, lp, s, k, goal, before=14, hold=4, after=20, hips=.25, rounds=14):
    """The middle of hand s is at `goal` at frame k and for `hold` frames after. Returns the clip and who did how much of it, in cm."""
    lr = clean(lr); i = r.ix; gr, gp = r.fk(lr, lp); G, Q = gr[k].copy(), gp[k].copy(); grip = lambda G, Q: Q[i["hand_" + s]] + G[i["hand_" + s]] @ r.grip[s]; miss = goal - grip(G, Q); did = {"all": float(np.linalg.norm(miss))}
    L, T = lr[k].copy(), lp[k].copy(); j = i["pelvis"]; go = miss * hips * [1, 1, .6]; par = r.parent[j]; T[j] = T[j] + G[par].T @ go; did["hips"] = float(np.linalg.norm(go))
    def fk(): a, b = r.fk(L[None], T[None]); return a[0], b[0]
    def twist(bone, w):
        G, Q = fk(); b = i[bone]; a, c = grip(G, Q) - Q[b], goal - Q[b]; v = np.cross(unit(a), unit(c)); ang = np.arctan2(np.linalg.norm(v), np.dot(unit(a), unit(c))); L[b] = clean(G[r.parent[b]].T @ rv2m(unit(v) * ang * w) @ G[b]); return float(np.linalg.norm(grip(*fk()) - grip(G, Q)))
    for _ in range(rounds):
        for b, w in SHARE: b = b + s if b.endswith("_") else b; did[b] = did.get(b, 0) + twist(b, w * .25)
    G, Q = fk(); left = goal - grip(G, Q); did["arm"] = float(np.linalg.norm(left)); acting.arm_to(r, G, Q, s, Q[i["hand_" + s]] + left); lr2 = np.array([G[p].T @ G[b] if p >= 0 else G[b] for b, p in enumerate(r.parent)])
    names = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05", f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"]; D = {b: m2rv(lr[k, i[b]].T @ lr2[i[b]]) for b in names}; n = len(lr); h = gp[:, i["hand_" + s]] - gp[:, j]
    w = np.zeros(n); a = max(0, k - before); e = min(n - 1, k + hold); z = min(n - 1, e + after); w[a:k + 1] = moving(h, a, k); w[k:e + 1] = 1; w[e:z + 1] = 1 - moving(h, e, z)
    from scipy.ndimage import gaussian_filter1d
    w = gaussian_filter1d(w, 1.5, mode="nearest"); w[k:e + 1] = 1; lr, lp = lr.copy(), lp.copy(); foot = {f: (gp[:, i["foot_" + f]].copy(), gr[:, i["foot_" + f]].copy()) for f in "lr"}
    for b in names:
        for t in np.flatnonzero(w > 1e-4): lr[t, i[b]] = lr[t, i[b]] @ rv2m(D[b] * w[t])
    lp[:, j] += (T[j] - lp[k, j]) * w[:, None]; gr, gp = r.fk(lr, lp)
    for t in np.flatnonzero(w > 1e-4):                        # the feet stay where they were, the knees give
        for f in "lr":
            q = pose.PARTS[f]["l"]; A, B, C = (gp[t, i[x]] for x in q); u = unit(C - A); pole = unit((B - A) - u * np.dot(B - A, u)); r.limb(gr[t], gp[t], q, (r.sign["thigh_" + f], r.sign["calf_" + f]), r.sign["hinge_thigh_" + f], foot[f][0][t], pole); gr[t, i["foot_" + f]] = foot[f][1][t]
            for b in q: lr[t, i[b]] = gr[t, r.parent[i[b]]].T @ gr[t, i[b]]
    gr, gp = r.fk(lr, lp); did["left over"] = float(np.linalg.norm(goal - grip(gr[k], gp[k]))); return lr, lp, {a: round(b, 1) for a, b in did.items()}, w


def move(r, lr, lp, yaw=0., by=(0, 0, 0)):
    """The whole performance put somewhere else. Free: nothing in it changes."""
    lr, lp = lr.copy(), lp.copy(); p = r.ix["pelvis"]; R0 = lr[0, 0]; M = R0.T @ rig.turn(yaw) @ R0; lr[:, p] = M @ lr[:, p]; lp[:, p] = lp[:, p] @ M.T + np.asarray(by, float) @ R0; return lr, lp
