"""The floor, for the giant: feet stand still or take a real step, hands that lean on the ground stay on it, nothing goes under it."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
import acting
from rig import unit
ease = lambda x: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip(x, 0, 1))


def steps(r, g, lr, lp, floor=None, quick=1.1, least=9., longest=24, high=.13, at=None):
    """Every drag of a foot becomes a step: it stands, lifts, lands. at: {"l": [(from, frames) or None, ...]} when a step has to come at a certain moment, so that two feet are never in the air together."""
    i = r.ix; lr = lr.copy(); G, Q = g.fk(lr, lp); T = len(lr); want = {}; told = {}
    for s in "lr":
        b = i["ball_" + s]; p = Q[:, b].copy(); v = np.linalg.norm(np.gradient(gaussian_filter1d(p[:, :2], 1.5, axis=0, mode="nearest"), axis=0), axis=1); m = v > quick; runs = []; t = 0
        while t < T:
            if m[t]:
                e = t
                while e + 1 < T and m[e + 1:e + 5].any(): e += 1
                runs.append([t, e]); t = e + 1
            else: t += 1
        runs = [(a, e) for a, e in runs if np.linalg.norm(p[e, :2] - p[a, :2]) > least]; z0 = np.median(g.rest[1][0, b, 2]); out = p.copy(); edge = [0] + [x for q in runs for x in q] + [T - 1]; told[s] = []
        spots = [np.median(p[edge[k]:edge[k + 1] + 1], 0) for k in range(0, len(edge), 2)]
        for k in range(0, len(edge), 2): out[edge[k]:edge[k + 1] + 1, :2] = spots[k // 2][:2]
        for k, (a, e) in enumerate(runs):
            if at and s in at and k < len(at[s]) and at[s][k]: a, e = min(a, at[s][k][0]), max(e, sum(at[s][k]))
            w = np.cumsum(v[a:e + 1]); c = a + int(np.searchsorted(w, w[-1] / 2)); n = min(e - a, longest); a2 = int(np.clip(c - n // 2, a, e - n)); a2, n = at[s][k] if at and s in at and k < len(at[s]) and at[s][k] else (a2, n); x = ease((np.arange(a, e + 1) - a2) / max(n, 1)); d = spots[k + 1] - spots[k]; out[a:e + 1, :2] = spots[k][:2] + d[:2] * x[:, None]; lift = 4 * x * (1 - x) * (high * np.linalg.norm(d[:2]) + 5); out[a:e + 1, 2] = np.maximum(p[a:e + 1, 2], z0 + lift); told[s].append((a2, a2 + n, int(np.linalg.norm(d[:2]))))
        out[:, 2] = np.maximum(out[:, 2], z0 if floor is None else floor); want[s] = out
    return feet_to(r, g, lr, G, Q, want), told


def feet_to(r, g, lr, G, Q, want):
    """The balls of the feet go where `want` says; feet keep their turn, knees their side."""
    i = r.ix; T = len(lr)
    for f in range(T):
        G1, Q1 = G[f].copy(), Q[f].copy()
        for s in "lr":
            n = [f"{b}_{s}" for b in ("thigh", "calf", "foot")]; a, b, e = (i[x] for x in n); foot, toe = G1[e].copy(), G1[i["ball_" + s]].copy(); goal = want[s][f] + Q[f, e] - Q[f, i["ball_" + s]]; u = unit(Q1[e] - Q1[a]); knee = (Q1[b] - Q1[a]) - u * np.dot(Q1[b] - Q1[a], u)
            g.limb(G1, Q1, n, (r.sign["thigh_" + s], r.sign["calf_" + s]), r.sign["hinge_thigh_" + s], goal, knee); G1[e] = foot; G1[i["ball_" + s]] = toe
            for x, par in ((a, r.parent[a]), (b, a), (e, b), (i["ball_" + s], e)): lr[f, x] = G1[par].T @ G1[x]
    return lr


def hold(r, g, lr, lp, down, soft=3, rise=13.):
    """For walks: a foot that is down ([T, 4], see words.feet) stays on its spot, and the ball never goes under the floor."""
    i = r.ix; lr = lr.copy(); G, Q = g.fk(lr, lp); T = len(lr); want = {}
    for k, s in enumerate("lr"):
        b = i["ball_" + s]; p = Q[:, b].copy(); z0 = g.rest[1][0, b, 2]; off = np.zeros((T, 3)); known = np.zeros(T, bool); on = down[:, 2 * k + 1]; e = np.flatnonzero(np.diff(np.pad(on.astype(int), 1)))
        for a, z in zip(e[::2], e[1::2]): spot = np.median(p[a:z], 0); spot[2] = z0; off[a:z] = spot - p[a:z]; known[a:z] = True
        x = np.arange(T); off = np.stack([np.interp(x, x[known], off[known, c]) for c in range(3)], 1) if known.any() else off; out = p + gaussian_filter1d(off, soft / 3, axis=0, mode="nearest"); out[:, 2] = np.maximum(out[:, 2], z0)
        for a, z in zip(e[1::2], e[2::2]): x = np.arange(a, z); out[a:z, 2] = np.maximum(out[a:z, 2], z0 + rise * np.sin(np.pi * (x - a + 1) / (z - a + 1)))          # a foot in the air is clearly in the air
        if len(e) and e[0] > 0: out[:e[0], 2] = np.maximum(out[:e[0], 2], z0 + rise * np.cos(np.pi / 2 * np.arange(e[0]) / e[0]))
        if len(e) and e[-1] < T: out[e[-1]:, 2] = np.maximum(out[e[-1]:, 2], z0 + rise * np.sin(np.pi / 2 * np.arange(1, T - e[-1] + 1) / (T - e[-1])))
        want[s] = out
    return feet_to(r, g, lr, G, Q, want)


def lean(r, g, lr, lp, s, a, b, height=14., into=10, out=16):
    """Hand s rests on one spot of the ground from frame a to b; before and after it is only kept above the ground."""
    i = r.ix; h = i["hand_" + s]; lr = lr.copy(); G, Q = g.fk(lr, lp); p = Q[:, h] + np.einsum("tij,j->ti", G[:, h], g.grip[s]); spot = np.array([*(p[a, :2] if into < 4 else np.median(p[a:b + 1, :2], 0)), height]); T = len(lr); f = np.arange(T); w = ease((f - a + into) / into) * ease((b + out - f) / out); goal = p + (spot - p) * w[:, None]
    z = goal[:, 2]; goal[:, 2] = np.where(z < height + 6, height + 6 * np.exp((z - height - 6) / 6), z)                          # comes to the ground softly, never below it
    push = goal - p; names = [f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"]
    for t in np.flatnonzero(np.linalg.norm(push, axis=1) > .05):
        G1, Q1 = G[t].copy(), Q[t].copy(); hand = G1[h].copy(); acting.arm_to(g, G1, Q1, s, Q1[h] + push[t], hand)
        for n in names: x = i[n]; lr[t, x] = G1[r.parent[x]].T @ G1[x]
    x = np.linalg.norm(push, axis=1); return lr, (round(float(x.max()), 1), "at", int(x.argmax()))


def toes(r, g, lr, lp):
    """Toes bend flat on the ground when the heel lifts, instead of pointing into it."""
    from scipy.spatial.transform import Rotation as R
    i = r.ix; lr = lr.copy(); G, Q = g.fk(lr, lp); U = np.array([0, 0, 1.])
    for s in "lr":
        a, b = i["foot_" + s], i["ball_" + s]; z0 = g.rest[1][0, b, 2]; A0, B0 = g.rest[0][0, a], g.rest[0][0, b]; ahead = np.array([0, -1., 0])
        for t in range(len(lr)):
            near = 1 - ease((Q[t, b, 2] - z0 - 8) / 16); f = G[t, b] @ B0.T @ ahead                          # where the toes point now
            if f[2] >= 0 or near <= 0: continue
            flat = np.array([f[0], f[1], 0]); n = np.linalg.norm(flat)
            if n < .2: continue
            ax = np.cross(f, flat / n); ang = np.arctan2(np.linalg.norm(ax), f @ flat / n); G1 = R.from_rotvec(unit(ax) * ang * near).as_matrix() @ G[t, b]; lr[t, b] = G[t, a].T @ G1
    return lr


def out_of_floor(r, g, lr, lp, hands=(), deep=-2.5, rounds=3):
    """Measured on his skin (giant_skin.low): knees lift the hips, feet and leaning hands are lifted by what is under the floor, and one foot always stands."""
    from scipy.ndimage import maximum_filter1d
    from giant_skin import low
    i = r.ix; lp = lp.copy(); wide = lambda x, n=7: gaussian_filter1d(maximum_filter1d(x, n, mode="nearest"), n / 4, mode="nearest"); lr = toes(r, g, lr, lp)
    for _ in range(rounds):
        o = low(g, lr, lp); G, Q = g.fk(lr, lp); knee = wide(np.maximum.reduce([np.maximum(deep - o[f"shin_{s}"], 0) for s in "lr"] + [np.maximum(deep - o[f"thigh_{s}"], 0) for s in "lr"]), 13); up = r.parent[i["pelvis"]]; lp[:, i["pelvis"]] += np.einsum("tji,tj->ti", G[:, up], knee[:, None] * np.array([0, 0, 1.]))
        G, Q = g.fk(lr, lp); both = np.minimum(o["foot_l"], o["foot_r"]); drop = wide(np.maximum(both - 0, 0), 5); want = {}
        for s in "lr": p = Q[:, i["ball_" + s]].copy(); p[:, 2] = Q[:, i["ball_" + s], 2] - knee + wide(np.maximum(deep - o["foot_" + s], 0), 5) - drop * np.clip(1 - (o["foot_" + s] - both) / 6, 0, 1); want[s] = p
        # the legs are solved against the raised hips, so the feet stay where they were
        lr = feet_to(r, g, lr, G, Q, want); lr = toes(r, g, lr, lp)
        for s in hands:
            o = low(g, lr, lp); G, Q = g.fk(lr, lp); push = wide(np.maximum(deep - o["hand_" + s], 0), 9)
            for t in np.flatnonzero(push > .05):
                G1, Q1 = G[t].copy(), Q[t].copy(); h = i["hand_" + s]; hand = G1[h].copy(); acting.arm_to(g, G1, Q1, s, Q1[h] + [0, 0, push[t]], hand)
                for n in (f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"): x = i[n]; lr[t, x] = G1[r.parent[x]].T @ G1[x]
    return lr, lp


def check(r, g, lr, lp):
    G, Q = g.fk(lr, lp); o = {}
    for s in "lr":
        h = r.ix["hand_" + s]; p = Q[:, h] + np.einsum("tij,j->ti", G[:, h], g.grip[s]); b = Q[:, r.ix["ball_" + s]]; z0 = g.rest[1][0, r.ix["ball_" + s], 2]; v = np.linalg.norm(np.diff(b[:, :2], axis=0), axis=1); m = (b[1:, 2] < z0 + 2) & (b[:-1, 2] < z0 + 2)
        o[s] = dict(palm_lowest=p[:, 2].min().round(1), slid_on_floor=v[m].sum().round(1), foot_lowest=(b[:, 2].min() - z0).round(1), foot_highest=(b[:, 2].max() - z0).round(1))
    return o
