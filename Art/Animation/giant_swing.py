"""A wide sweep of the arm, low enough to duck under, for the giant. Key poses with a reason each, like attack.py.
    $PY Art/Animation/giant_swing.py      -> Saved/AnimFbx/giant/swing.npz and a sheet
Beats: stands - winds up to his right, arm far out (which side it comes from has to be readable) - hangs - the hips turn first and the foot steps - the arm comes round last - its weight carries him past the middle - he catches himself."""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
from scipy.interpolate import PchipInterpolator
import acting, attack, giant, rig
from giant_attack import body, onto, slower
FPS = 30
# left, forward, up in cm of a person. hips_r, bend: (turn to his left, lean forward, lean to his left)
WIND = dict(hips=(-8, -6, -12), hips_r=(-38, 4, 3), bend=(-34, 4, -6), look=(16, 2, 0), look_w=1, foot_l=(14, 24, 0), foot_r=(-20, -20, 0), foot_r_r=(-40, 0, 0, 0), foot_l_r=(0, 0, 0, 0),
            hand_r=(-70, -46, 112), fing_r=(-.75, -.6, -.2), palm_r=(.5, .2, -.8), pole_r=(-.2, -.8, .5), hand_l=(12, 46, 96), fing_l=(-.4, .8, -.1), palm_l=(-.4, -.2, -.8), pole_l=(.8, -.2, -.4), shrug_r=(8, -10), shrug_l=(2, 6), fist_r=(.3, .3, .3), fist_l=(.3, .3, .3))
HANG = {**WIND, "hips": (-10, -9, -14), "hips_r": (-44, 4, 3), "bend": (-40, 4, -7), "hand_r": (-66, -54, 118)}
STEP = {**WIND, "hips": (0, 22, -14), "hips_r": (6, 8, 0), "bend": (-26, 10, -4), "foot_r": (-18, 58, 0), "foot_r_r": (6, 0, 0, 0), "foot_l_r": (0, 12, 0, 0), "hand_r": (-84, 12, 104), "fing_r": (-.95, .2, -.2), "palm_r": (.2, .9, -.3), "hand_l": (40, 20, 92), "look": (0, 6, 0)}
HIT = {**STEP, "hips": (5, 32, -20), "hips_r": (30, 12, 0), "bend": (18, 16, 2), "hand_r": (-14, 100, 92), "fing_r": (.2, .95, -.2), "palm_r": (.95, -.2, -.1), "pole_r": (-.8, -.2, .5), "hand_l": (58, -4, 84), "pole_l": (.6, -.7, .2), "foot_l_r": (0, 24, 0, 0), "look": (0, 8, 0)}
PAST = {**HIT, "hips": (12, 36, -22), "hips_r": (48, 12, 4), "bend": (46, 20, 8), "hand_r": (62, 62, 84), "fing_r": (.9, .1, -.4), "palm_r": (.1, -.95, -.3), "pole_r": (-.3, .7, -.5), "hand_l": (52, -34, 84), "fing_l": (.5, -.5, -.6), "palm_l": (-.6, -.3, -.6), "shrug_r": (2, 16), "look": (-30, 10, 0)}
UP = dict(hips=(2, 44, -4), hips_r=(0, 3, 0), foot_l=(14, 38, 0), foot_r=(-15, 54, 0), look=(0, 2, 0), look_w=1)

if __name__ == "__main__":
    r = rig.elias(); r.who = "Elias"; g = giant.giant(r); body(g); G, root, at, on = attack.build(r, [("wind", 30, WIND), ("hang", 18, HANG), ("step", 18, STEP), ("hit", 18, HIT), ("past", 18, PAST), ("up", 46, UP)])
    n = list(at.values()); T = giant.TEMPO; new = [40, 56]; new += [new[1] + 15]; new += [new[2] + 6]; new += [new[3] + 11]; new += [new[4] + 78]          # the arm needs six pictures from behind to the front, then 11 to run out
    lr, lp = attack.finish_(r, G, root); t = PchipInterpolator([0, *new], [0, *n])(np.arange(new[-1] + 1)).clip(0, len(lr) - 1); lr, lp = slower(lr, lp, t); lr, lp = onto(r, g, lr, lp, low=3); print("beats", dict(zip(at, new)), round(len(lr) / FPS, 2), "s")
    for f in range(len(lr)): g.close_hand(lr[f], "r", np.array([.25, .22, .25]) * np.interp(f, [10, new[0], new[4], new[4] + 40], [.3, 1, 1, .4])); g.close_hand(lr[f], "l", (.15, .1, .1))
    G, Q = g.fk(lr, lp); h = Q[:, r.ix["hand_r"]]; print("hand at the hit", h[new[3]].round(), "height while it sweeps", h[new[2]:new[4], 2].min().round(), h[new[2]:new[4], 2].max().round(), "fastest, m/s", (np.linalg.norm(np.diff(h, axis=0), axis=1).max() * .3).round(1), "at", np.linalg.norm(np.diff(h, axis=0), axis=1).argmax())
    for s in "lr": b = Q[:, r.ix["ball_" + s]]; print("foot", s, "height", b[:, 2].min().round(1), b[:, 2].max().round(1), "moves after the hit", np.ptp(b[new[3]:, :2], axis=0).round(1))
    np.savez_compressed(giant.OUT + "/swing.npz", lr=lr, lp=lp, at=new); f = [0, new[0], new[1], (new[1] + new[2]) // 2, new[2], new[2] + 3, new[3], new[3] + 4, new[4], (new[4] + new[5]) // 2]
    acting.show("giant_swing", g, lr, lp, [x / FPS for x in f], views=(-20, -75), step=3.4, tall=560, mid=(0, -60, 0), px=230); print(acting.OUT + "/sheets/giant_swing.png")
