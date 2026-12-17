"""Where he stands and the camera is for each of the giant's moves -> Saved/AnimFbx/giant/shots.json, read by giant_moves_stage.py.   $PY Art/Animation/giant_shots.py"""
import json, os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
from scipy.ndimage import gaussian_filter1d
import giant, rig
r = rig.elias(); g = giant.giant(r); BIG = 1.15; at = lambda c: [int(x) for x in np.load(f"{giant.OUT}/{c}.npz")["at"]]


def follow(c, start, high):
    """The camera looks at the middle of him, a little late and smooth, as a person would hold it."""
    d = np.load(f"{giant.OUT}/{c}.npz"); p = g.fk(d["lr"].astype(float), d["lp"].astype(float))[1][:, r.ix["pelvis"]]; p = gaussian_filter1d(p, 9, axis=0, mode="nearest"); return [[round(float(x), 1) for x in (start[0] + q[0] * BIG, start[1] - q[1] * BIG, high)] for q in p]


w, c, a, s, h = at("walk"), at("charge"), at("attack2"), at("swing2"), at("hurt2")
S = [dict(clip="see", at=(0, -60, 0), cam=(20, 860, 120), look=(10, 0, 270), fov=66, shake=[]),
     dict(clip="walk", at=(-40, -640, 0), cam=(-430, 520, 80), look=(0, 0, 200), follow=follow("walk", (-40, -640), 205), fov=68, shake=[(f, .22) for f in w]),
     dict(clip="charge", at=(-60, -1500, 0), cam=(470, 640, 90), look=(0, 0, 200), follow=follow("charge", (-60, -1500), 190), fov=62, shake=[(f, .3) for f in c]),
     dict(clip="swing2", at=(0, -60, 0), cam=(80, 900, 125), look=(-10, 0, 270), fov=68, shake=[(s[2], .35)]),
     dict(clip="attack2", at=(0, -40, 0), cam=(1050, 290, 135), look=(0, 130, 235), fov=64, shake=[(a[3], 1)]),
     dict(clip="hurt2", at=(0, 0, 0), cam=(-560, 560, 130), look=(0, 40, 190), fov=56, shake=[(h[1], .5)])]
json.dump(S, open(giant.OUT + "/shots.json", "w")); print([x["clip"] for x in S])
