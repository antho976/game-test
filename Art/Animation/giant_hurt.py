"""The giant takes a cut in the leg: the knee gives, he catches himself on one hand, and gets up angry. Key poses, like giant_swing.py.
    $PY Art/Animation/giant_hurt.py      -> Saved/AnimFbx/giant/hurt.npz and a sheet
Beats: stands - flinches (fast, away from the cut in his left leg) - the leg gives, he drops - rests on his hand, breathing - pushes himself up."""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
from scipy.interpolate import PchipInterpolator
import acting, attack, giant, layer, rig
from giant_attack import body, onto, slower
FPS = 30
REST = dict(foot_l=(14, 6, 0), foot_r=(-18, -2, 0), foot_l_r=(0, 0, 0, 0), foot_r_r=(-10, 0, 0, 0))
FLINCH = dict(**REST, hips=(-12, -8, -12), hips_r=(14, 8, -8), bend=(10, 18, -12), look=(22, 28, 0), look_w=1, hand_l=(30, 12, 66), fing_l=(.1, .3, -.95), palm_l=(-.9, .2, -.1), pole_l=(.8, -.5, .1), hand_r=(-62, 10, 120), fing_r=(-.6, .4, .5), palm_r=(.2, .5, -.8), pole_r=(-.6, -.6, -.2), shrug_l=(6, 8), shrug_r=(14, 2), fist_r=(.1, .1, .1), fist_l=(.3, .3, .3))
DROP = dict(foot_l=(16, -26, 0), foot_r=(-18, 22, 0), foot_l_r=(0, 40, 0, 0), foot_r_r=(-8, 0, 0, 0), hips=(0, 2, -42), hips_r=(8, 22, -6), bend=(8, 34, -8), look=(6, 20, 0), look_w=1, hand_l=(34, 50, 30), fing_l=(.2, .5, -.8), palm_l=(-.1, -.8, -.6), pole_l=(.8, -.4, .2), hand_r=(-40, 36, 62), fing_r=(-.2, .5, -.8), palm_r=(.8, -.2, -.3), pole_r=(-.8, -.5, .1), shrug_l=(10, 6), shrug_r=(4, 8), fist_r=(.3, .3, .3), fist_l=(.4, .3, .3))
BREATHE = {**DROP, "hips": (-3, 0, -45), "bend": (4, 40, -5), "look": (0, 4, 0), "shrug_l": (14, 8), "shrug_r": (8, 10)}
UP = dict(hips=(-2, 18, -6), hips_r=(0, 8, 2), bend=(0, 10, 0), foot_l=(15, 30, 0), foot_r=(-18, 20, 0), look=(0, 4, 0), look_w=1)

if __name__ == "__main__":
    r = rig.elias(); r.who = "Elias"; g = giant.giant(r); body(g); i = r.ix; G, root, at, on = attack.build(r, [("flinch", 18, FLINCH), ("drop", 22, DROP), ("breathe", 34, BREATHE), ("up", 46, UP)]); n = list(at.values())
    new = [9, 30, 78, 142]; lr, lp = attack.finish_(r, G, root); t = PchipInterpolator([0, *new], [0, *n])(np.arange(new[-1] + 1)).clip(0, len(lr) - 1); lr, lp = slower(lr, lp, t); lr, lp = onto(r, g, lr, lp, low=3); print("beats", dict(zip(at, new)), round(len(lr) / FPS, 2), "s")
    G, Q = g.fk(lr, lp); h = i["hand_l"]; hold = Q[:, h] + np.einsum("tij,j->ti", G[:, h], g.grip["l"]); k = new[1]; print("hand when he drops", hold[k].round(), "hips", Q[k, i["pelvis"]].round()); lr, lp, did, _ = layer.reach(g, lr, lp, "l", k, np.array([hold[k][0], hold[k][1], 14.]), before=12, hold=new[2] - k, after=20, hips=.2); print("who went how far", did)
    for f in range(len(lr)): g.close_hand(lr[f], "l", np.array([.3, .25, .3]) * np.interp(f, [5, new[1] - 6, new[2], new[2] + 20], [.3, 1, 1, .4])); g.close_hand(lr[f], "r", np.array([.3, .25, .3]) * np.interp(f, [0, new[0], new[1], new[2], new[3]], [.5, 0, .5, 1, .5]))
    G, Q = g.fk(lr, lp)
    for s in "lr": b = Q[:, i["ball_" + s]]; k_ = Q[:, i["calf_" + s]]; print("foot", s, b[:, 2].min().round(1), b[:, 2].max().round(1), "lowest knee", k_[:, 2].min().round(1))
    np.savez_compressed(giant.OUT + "/hurt.npz", lr=lr, lp=lp, at=new); f = [0, 4, new[0], 18, 24, new[1], 54, new[2], 100, 120, 140]
    acting.show("giant_hurt", g, lr, lp, [x / FPS for x in f], views=(-20, -75), step=3.2, tall=560, mid=(0, -40, 0), px=210)
