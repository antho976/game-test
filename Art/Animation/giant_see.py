"""The giant notices somebody: key poses, his hands always clear of his face (a person's roar puts arms this long in front of it).
    $PY Art/Animation/giant_see.py      -> Saved/AnimFbx/giant/see.npz and a sheet
Beats: stands turned away, heavy - the head comes round first - the body follows and he leans down to look - draws breath, rises - roars, arms wide - comes to rest, ready."""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
from scipy.interpolate import PchipInterpolator
import acting, attack, giant, ground, rig
from giant_attack import body, onto, slower
FPS = 30
SIDE = dict(hand_r=(-34, 8, 70), fing_r=(-.1, .3, -.95), palm_r=(.9, .1, .1), pole_r=(-.7, -.7, .1), hand_l=(34, 10, 70), fing_l=(.1, .3, -.95), palm_l=(-.9, .1, .1), pole_l=(.7, -.7, .1))
FEET = dict(foot_l=(15, 8, 0), foot_r=(-16, -8, 0), foot_l_r=(6, 0, 0, 0), foot_r_r=(-12, 0, 0, 0))
AWAY = dict(**SIDE, **FEET, hips=(4, 0, -7), hips_r=(16, 6, 2), bend=(18, 16, 4), look=(52, 24, 0), look_w=1)
HEAD = {**AWAY, "hips": (3, 0, -7), "hips_r": (12, 6, 1), "bend": (10, 14, 2), "look": (-4, 12, 4)}
LEAN = dict(**FEET, hips=(-2, 8, -13), hips_r=(-6, 16, -2), bend=(-6, 30, -4), look=(0, 4, -8), look_w=1, hand_r=(-50, 26, 62), fing_r=(-.3, .5, -.8), palm_r=(.8, -.1, -.4), pole_r=(-.8, -.6, .1), hand_l=(44, 34, 56), fing_l=(.2, .5, -.8), palm_l=(-.8, -.1, -.4), pole_l=(.8, -.6, .1), shrug_l=(4, 8), shrug_r=(6, 6))
BREATH = dict(**FEET, hips=(0, -8, -4), hips_r=(4, -2, 0), bend=(4, -14, 0), look=(0, 8, 0), look_w=1, hand_r=(-58, 12, 84), fing_r=(-.4, .5, -.7), palm_r=(.5, .5, -.6), pole_r=(-.7, -.7, .1), hand_l=(56, 8, 80), fing_l=(.4, .5, -.7), palm_l=(-.5, .5, -.6), pole_l=(.7, -.7, .1), shrug_l=(14, -4), shrug_r=(14, -4))
ROAR = dict(**FEET, hips=(0, 12, -15), hips_r=(0, 14, 0), bend=(-3, 18, 0), look=(0, -22, 0), look_w=1, hand_r=(-82, -12, 92), fing_r=(-.8, .4, -.3), palm_r=(.2, .9, .2), pole_r=(-.3, -.9, .1), hand_l=(80, -16, 98), fing_l=(.8, .4, -.3), palm_l=(-.2, .9, .2), pole_l=(.3, -.9, .1), shrug_l=(6, -12), shrug_r=(6, -12))
SHAKE = {**ROAR, "hips": (3, 15, -17), "hips_r": (5, 16, 2), "bend": (7, 22, 3), "look": (10, -16, 6), "hand_r": (-84, -6, 84), "hand_l": (78, -20, 90)}
READY = dict(**FEET, hips=(0, 6, -9), hips_r=(0, 10, 0), bend=(0, 16, 0), look=(0, 2, 0), look_w=1, **{k: v for k, v in LEAN.items() if k.startswith(("hand_", "fing_", "palm_", "pole_"))})

if __name__ == "__main__":
    r = rig.elias(); r.who = "Elias"; g = giant.giant(r); body(g); i = r.ix; G, root, at, on = attack.build(r, [("away", 30, AWAY), ("head", 22, HEAD), ("lean", 30, LEAN), ("breath", 26, BREATH), ("roar", 18, ROAR), ("shake", 26, SHAKE), ("ready", 34, READY)]); n = list(at.values())
    cut = n[0] - 3; new = [14]; [new.append(new[-1] + x) for x in (20, 40, 26, 11, 44, 44)]                       # he begins turned away; the head is quick, the body is not; the roar bursts out of the breath
    lr, lp = attack.finish_(r, G, root); t = PchipInterpolator([0, *new], [cut, *n])(np.arange(new[-1] + 1)).clip(0, len(lr) - 1); lr, lp = slower(lr, lp, t); lr, lp = onto(r, g, lr, lp, low=3); lr, told = ground.steps(r, g, lr, lp); print("beats", dict(zip(at, new)), round(len(lr) / FPS, 2), "s; steps", told)
    for f in range(len(lr)):
        for s in "lr": g.close_hand(lr[f], s, np.array([.3, .25, .3]) * np.interp(f, [new[2], new[3], new[4], new[5], new[6]], [.6, 1, -.2, .1, .7]))
    print(ground.check(r, g, lr, lp)); np.savez_compressed(giant.OUT + "/see.npz", lr=lr, lp=lp, at=new); f = [0, 14, 24, 34, 54, 74, 100, 106, 111, 132, 155, 180]
    acting.show("giant_see", g, lr, lp, [x / FPS for x in f], views=(0, -60), step=3.6, tall=560, mid=(0, -40, 0), px=210)
