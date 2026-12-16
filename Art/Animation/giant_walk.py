"""The giant's walk and charge, from acted takes: turned straight, his tempo, his feet.   $PY Art/Animation/giant_walk.py"""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
import acting, giant, ground, layer, rig, words
from giant_attack import body
from giant_pick import big, take
FPS = 30; r = rig.elias(); r.who = "Elias"; g = giant.giant(r); body(g); i = r.ix
for name, sent, k, a, b, tempo, lower, fist in (("walk", "GWalkA", 1, 15, 172, 1.4, 6, (.5, .4, .5)), ("charge", "GWalkB", 3, 40, 150, 1.22, 14, (.8, .7, .8))):
    (lr, lp), down = take(r, sent, k); lr, lp = lr[a:b], lp[a:b]; p = r.fk(lr, lp)[1][:, i["pelvis"]]; d = p[-1] - p[0]; off = np.degrees(np.arctan2(d[0], -d[1])); best = min((np.abs((lambda q: q[-1, 0] - q[0, 0])(r.fk(*layer.move(r, lr, lp, y))[1][:, i["pelvis"]])), y) for y in (off, -off)); lr, lp = layer.move(r, lr, lp, best[1]); p = r.fk(lr, lp)[1][0, i["pelvis"]]; lr, lp = layer.move(r, lr, lp, 0, (-p[0], -p[1], 0))
    d4 = words.feet(down)[a:b]; lr, lp = big(r, g, lr, lp, tempo, low=lower); lr = ground.hold(r, g, lr, lp, d4[np.clip((np.arange(len(lr)) / tempo).round().astype(int), 0, len(d4) - 1)]); G, Q = g.fk(lr, lp); q = Q[:, i["pelvis"]]; print(name, round(len(lr) / FPS, 2), "s, goes", (q[-1] - q[0])[:2].round(), "cm,", round(-(q[-1] - q[0])[1] * 1.15 / len(lr) * .3, 2), "m/s", ground.check(r, g, lr, lp))
    lr, lp = ground.out_of_floor(r, g, lr, lp); G, Q = g.fk(lr, lp)
    if name == "charge": lr, lp, G, Q = (x[:127] for x in (lr, lp, G, Q))                  # the half step at the end jolts
    for f in range(len(lr)): [g.close_hand(lr[f], s, fist) for s in "lr"]
    land = sorted(round(int(x) * tempo) for k_ in (0, 2) for x in np.flatnonzero(np.diff((d4[:, k_] | d4[:, k_ + 1]).astype(int)) == 1) + 1)                     # the moments a foot comes down, for the ground to shake
    for s in "lr":
        a_, b_, c_ = (Q[:, i[x + s]] for x in ("thigh_", "calf_", "foot_")); full = np.linalg.norm(b_[0] - a_[0]) + np.linalg.norm(c_[0] - b_[0]); out = np.linalg.norm(c_ - a_, axis=1) / full; tw = [int(np.degrees(np.linalg.norm(rig.m2rv(np.swapaxes(lr[:-1, i[x + s]], 1, 2) @ lr[1:, i[x + s]]), axis=1)).max()) for x in ("thigh_", "calf_", "foot_")]; print("  leg", s, "stretched to", out.max().round(3), "at", out.argmax(), "turns per picture", tw)
    land = [x for x in land if x < len(lr) - 2]
    print("  lands", sorted(land)); np.savez_compressed(f"{giant.OUT}/{name}.npz", lr=lr, lp=lp, at=sorted(land)); acting.show("giant_" + name, g, lr, lp - 0, np.linspace(0, len(lr) / FPS - .1, 12), views=(-80,), step=2.2, tall=620, mid=(0, -150, 0), px=220)
