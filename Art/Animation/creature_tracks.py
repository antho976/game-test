"""$PY Art/Animation/creature_tracks.py lizard walk ...      clips of a body whose turns are kept against rest (npz with R [T, J, 3, 3] and Q [T, J, 3]) as tracks for the bones as the engine has them."""
import json, os, sys
import numpy as np
import export
from rig import flip_p, flip_q, m2q, q2m
name = sys.argv[1]; D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../Saved/AnimFbx", name); E = json.load(open(D + "/engine_rest.json")); L = json.load(open(D + "/bones.json"))["bones"]; B = {b["name"]: b for b in L}; I = {b["name"]: k for k, b in enumerate(L)}
R0 = {n: q2m(flip_q(np.array(e["q"]))) for n, e in E.items()}; worst = max(np.abs(flip_p(E[n]["p"]) - B[n]["at"]).max() for n in B); assert worst < .1, worst
for clip in sys.argv[2:]:
    d = np.load(f"{D}/{clip}.npz"); R, Q = d["R"], d["Q"]; T = len(R); W = {n: (R[:, I[n]] @ R0[n], Q[:, I[n]]) for n in B}; W["root"] = (np.repeat(R0["root"][None], T, 0), np.zeros((T, 3))); out = {}
    for n, (a, p) in W.items():
        up = None if n == "root" else (B[n]["parent"] or "root"); A, O = (np.eye(3)[None], np.zeros((1, 3))) if up is None else W[up]; q = np.einsum("tji,tj->ti", np.broadcast_to(A, (T, 3, 3)), p - O); out[n] = dict(p=np.round(flip_p(q), 4).tolist(), q=np.round(flip_q(export.steady(m2q(np.swapaxes(A, 1, 2) @ a))), 6).tolist())
    ends = [n for n in B if not any(b["parent"] == n for b in L)]; json.dump(dict(name=clip, frames=T - 1, bones=out, check={n: flip_p(W[n][1][T // 2]).tolist() for n in ends}), open(f"{D}/{clip}_tracks.json", "w")); print(clip, T)
