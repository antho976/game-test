"""Last pass over the giant's finished blows: $PY Art/Animation/giant_ground.py"""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
import giant, ground, rig
from giant_attack import body
r = rig.elias(); g = giant.giant(r); body(g); LEAN = dict(attack=("r", 3, 4, 1), hurt=("l", 1, 2, 10), swing=None)
for c in sys.argv[1:] or LEAN:
    d = np.load(f"{giant.OUT}/{c}.npz"); lr, lp, at = d["lr"], d["lp"], [int(x) for x in d["at"]]; print(c, "before", ground.check(r, g, lr, lp)); lr, told = ground.steps(r, g, lr, lp, at=dict(l=[(2, 12)], r=[(14, 13)]) if c == "hurt" else None); print("  steps (from, to, cm)", told)
    if LEAN.get(c): s, a, b, into = LEAN[c]; lr, push = ground.lean(r, g, lr, lp, s, at[a], at[b], into=into); print("  hand pushed at most", push)
    lr, lp = ground.out_of_floor(r, g, lr, lp, hands=[LEAN[c][0]] if LEAN.get(c) else [])
    G, Q = g.fk(lr, lp); i = r.ix
    for s in "lr": a_, b_, c_ = (Q[:, i[x + s]] for x in ("thigh_", "calf_", "foot_")); out = np.linalg.norm(c_ - a_, axis=1) / (np.linalg.norm(b_[0] - a_[0]) + np.linalg.norm(c_[0] - b_[0])); print("  leg", s, "stretched to", out.max().round(3), "at", out.argmax())
    print("  after ", ground.check(r, g, lr, lp)); np.savez_compressed(f"{giant.OUT}/{c}2.npz", lr=lr, lp=lp, at=at)
