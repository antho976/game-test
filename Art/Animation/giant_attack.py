"""The heavy blow of attack.py on the giant: slower, feet where his own legs put them, the fist in the ground.
    $PY Art/Animation/giant_attack.py      -> Saved/AnimFbx/giant/attack.npz and a sheet"""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
from scipy.interpolate import PchipInterpolator
import acting, giant, layer, look, rig
from rig import P, slerp, unit

FPS = 30; LEG = giant.SCALE["pelvis"] * giant.K


def body(g):
    """look.py draws him instead of a person."""
    d = np.load(giant.OUT + "/body.npz", allow_pickle=True); _, first, cell = np.unique((d["v"] / 4).round().astype(int), axis=0, return_index=True, return_inverse=True); f = cell.ravel()[d["t"]]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]      # a light copy
    m = dict(v=d["v"][first].astype(float), f=f, b=np.pad(d["bones"][d["who"][first]], ((0, 0), (0, 4)), constant_values="pelvis"), w=np.pad(d["how"][first].astype(float), ((0, 0), (0, 4)))); look.body = lambda: m


def slower(lr, lp, t):
    """The clip at the moments t (frames, may lie in between)."""
    a = np.clip(t.astype(int), 0, len(lr) - 2); w = t - a; return layer.clean(slerp(lr[a], lr[a + 1], np.repeat(w[:, None], lr.shape[1], 1))), lp[a] * (1 - w)[:, None, None] + lp[a + 1] * w[:, None, None]


def onto(r, g, lr, lp, low=0.):
    """A person's clip on the giant. His feet go where the person's go, times the length of his legs, and no further apart than his hips ask for."""
    G0, Q0 = r.fk(lr, lp); lr = lr.copy(); q = giant.follow(r, g, lr, lp); j = r.ix["pelvis"]; q[:, j, 2] -= low; i = r.ix
    for f in range(len(lr)):
        G, Q = (x[0] for x in g.fk(lr[f:f + 1], q[f:f + 1])); L = lr[f].copy()
        for s in "lr":
            n = [f"{b}_{s}" for b in ("thigh", "calf", "foot")]; a, b, e = (i[x] for x in n); out = (g.rest[1][0, e, 0] - r.rest[1][0, e, 0] * LEG) * .8; at = Q0[f, e] * LEG + [out, 0, 0]; at[2] = g.rest[1][0, e, 2] + (Q0[f, e, 2] - r.rest[1][0, e, 2]) * LEG
            foot, toe = G[e].copy(), G[i["ball_" + s]].copy(); u = unit(Q[e] - Q[a]); knee = (Q[b] - Q[a]) - u * np.dot(Q[b] - Q[a], u); g.limb(G, Q, n, (r.sign["thigh_" + s], r.sign["calf_" + s]), r.sign["hinge_thigh_" + s], at, knee)
            for x, p, v in ((a, r.parent[a], G[a]), (b, a, G[b]), (e, b, foot), (i["ball_" + s], e, toe)): L[x] = G[p].T @ v; G[x] = v
        lr[f] = L
    return lr, q


if __name__ == "__main__":
    r = rig.elias(); r.who = "Elias"; g = giant.giant(r); body(g); d = np.load(rig.ROOT + "/Saved/AnimFbx/new/attack_flat.npz", allow_pickle=True); n = dict(zip(("warn", "hang", "step", "hit", "low", "up"), d["at"].tolist())); end = len(d["lr"]) - 1; T = giant.TEMPO
    # Everything in his tempo. Longer up there, so that it can be read; longer down there, so that it can be used.
    new = {"warn": n["warn"] * T, "hang": n["warn"] * T + 22}; new["step"] = new["hang"] + (n["step"] - n["hang"]) * T; new["hit"] = new["step"] + (n["hit"] - n["step"]) * T; new["low"] = new["hit"] + 34; new["up"] = new["low"] + (end - n["low"]) * T; new = {k: round(v) for k, v in new.items()}
    t = PchipInterpolator([0, *new.values()], [0, *list(n.values())[:-1], end])(np.arange(new["up"] + 1)); lr, lp = slower(d["lr"].astype(float), d["lp"].astype(float), t); lr, lp = onto(r, g, lr, lp, low=3); print("beats", new, round(len(lr) / FPS, 2), "s")
    h = i = r.ix["hand_r"]; k = new["hit"]; G, Q = g.fk(lr, lp); at = Q[:, h] + np.einsum("tij,j->ti", G[:, h], g.grip["r"]); print("fist at the hit", at[k].round(), "wrist", Q[k, h].round())
    lr, lp, did, _ = layer.reach(g, lr, lp, "r", k, np.array([at[k][0], at[k][1], 14.]), before=12, hold=new["low"] - k, after=34, hips=.3); print("who went how far to the ground, cm", did)
    for f in range(len(lr)): g.close_hand(lr[f], "r", np.array([.34, .3, .34]) * np.interp(f, [new["warn"] - 10, new["step"], new["low"], new["low"] + 40], [.2, 1, 1, .3])); g.close_hand(lr[f], "l", (.15, .1, .1))
    G, Q = g.fk(lr, lp)
    for s in "lr": b = Q[:, r.ix["ball_" + s]]; print("foot", s, "height", b[:, 2].min().round(1), b[:, 2].max().round(1), "moves while down", np.ptp(b[new["hit"]:, :2], axis=0).round(1))
    np.savez_compressed(giant.OUT + "/attack.npz", lr=lr, lp=lp, at=list(new.values())); f = [0, new["warn"], new["hang"], (new["hang"] + new["step"]) // 2, new["step"], new["hit"] - 3, new["hit"], new["low"], (new["low"] + new["up"]) // 2]
    acting.show("giant_attack", g, lr, lp, [x / FPS for x in f], views=(-20, -75), step=1.0, tall=440, mid=(0, -60, 0), px=230)
