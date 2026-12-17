"""$PY Art/Animation/giant_tracks.py attack ...      the giant's clips as tracks for the bones as the engine has them."""
import json, sys
import numpy as np
import export, giant, rig
from rig import flip_p, flip_q, m2q, q2m
r = rig.elias(); g = giant.giant(r); E = json.load(open(giant.OUT + "/engine_rest.json")); B = {b["name"]: b for b in json.load(open(giant.OUT + "/bones.json"))["bones"]}; R0 = {n: q2m(flip_q(np.array(e["q"]))) for n, e in E.items()}; P0 = {n: flip_p(e["p"]) for n, e in E.items()}
assert max(np.abs(P0[n] - B[n]["at"]).max() for n in B) < .1
for clip in sys.argv[1:]:
    d = np.load(f"{giant.OUT}/{clip}.npz"); G, Q = g.fk(d["lr"], d["lp"]); T = len(G); W = {n: (G[:, r.ix[n]] @ g.rest[0][0, r.ix[n]].T @ R0[n], Q[:, r.ix[n]]) for n in B}; W["root"] = (np.repeat(R0["root"][None], T, 0), np.zeros((T, 3))); out = {}
    for n, (a, p) in W.items():
        up = None if n == "root" else (B[n]["parent"] or "root"); A, O = (np.eye(3)[None], np.zeros((1, 3))) if up is None else W[up]; l = np.swapaxes(A, 1, 2) @ a; q = np.einsum("tji,tj->ti", np.broadcast_to(A, (T, 3, 3)), p - O); out[n] = dict(p=np.round(flip_p(q), 4).tolist(), q=np.round(flip_q(export.steady(m2q(l))), 6).tolist())
    json.dump(dict(name=clip, frames=T - 1, bones=out, check={n: flip_p(W[n][1][T // 2]).tolist() for n in ("hand_r", "head", "ball_l")}), open(f"{giant.OUT}/{clip}_tracks.json", "w")); print(clip, T)
