"""Where he stands, where the man stands and where the camera is for each of the lizard's moves -> Saved/AnimFbx/lizard/shots.json, read by creature_stage.py.   $PY Art/Animation/lizard_shots.py"""
import ast, json
import numpy as np
from scipy.ndimage import gaussian_filter1d
from lizard_move import OUT, I

load = lambda c: np.load(f"{OUT}/{c}.npz"); beats = lambda c: ast.literal_eval(str(load(c)["at"]))


def follow(c, start, high, lead=90):
    """The camera looks at his shoulders, a little late and smooth, as a person would hold it."""
    p = gaussian_filter1d(load(c)["Q"][:, I["chest"]].astype(float), 9, axis=0, mode="nearest"); return [[round(float(x), 1) for x in (start[0] + q[0], start[1] - q[1] + lead, high)] for q in p]


AWAY = (0, 9000, 0, 0)
S = [dict(clip="threat", at=(0, 0, 0), man=(125, 545, 0, 158), cam=(-330, 790, 100), look=(60, 230, 145), fov=62, shake=[(80, .12), (97, .2)]),
     dict(clip="walk", at=(0, -700, 0), man=AWAY, cam=(-430, 330, 60), look=(0, 0, 100), follow=follow("walk", (0, -700), 95, -10), fov=64, shake=[(f, .12) for f in beats("walk")["lands"]]),
     dict(clip="charge", at=(0, -1300, 0), man=AWAY, cam=(430, 620, 60), look=(0, 0, 100), follow=follow("charge", (0, -1300), 105, 40), fov=60, shake=[(f, .16) for f in beats("charge")["lands"]]),
     dict(clip="bite", at=(0, 60, 0), man=(20, 665, 0, 181), cam=(690, 520, 110), look=(0, 290, 100), fov=68, shake=[(51, .5)]),
     dict(clip="tail", at=(0, 0, 0), man=AWAY, cam=(-260, -1060, 290), look=(60, -190, 70), fov=70, shake=[(60, .35)]),
     dict(clip="hurt", at=(0, 0, 0), man=AWAY, cam=(520, 600, 110), look=(-30, 130, 115), fov=62, shake=[(11, .5)])]
json.dump(S, open(OUT + "/shots.json", "w")); print([x["clip"] for x in S])
