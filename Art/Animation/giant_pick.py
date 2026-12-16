"""Puts every raw take of a sentence on the giant, measures it and draws the best ones.   $PY Art/Animation/giant_pick.py GWalkA GWalkB ..."""
import os, pickle, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
import acting, finish, giant, measure, rig, soma, words
from giant_attack import body, onto, slower
FPS = 30; NEW = rig.ROOT + "/Saved/AnimFbx/new/"


def take(r, name, k):
    """A raw take as a person's clip with its steps planted."""
    R, P, down = pickle.load(open(f"{NEW}{name}.pkl", "rb"))[k]; return words.plant(r, R, P, down), down


def big(r, g, lr, lp, tempo=giant.TEMPO, low=3): t = np.arange(0, len(lr) - 1.001, 1 / tempo); return onto(r, g, *slower(lr, lp, t), low=low)


if __name__ == "__main__":
    r = rig.elias(); r.who = "Elias"; g = giant.giant(r); body(g); i = r.ix; show = int(os.environ.get("SHOW", 3))
    for name in sys.argv[1:]:
        out = []
        for k in range(len(pickle.load(open(NEW + name + ".pkl", "rb")))):
            (lr, lp), down = take(r, name, k); m = measure.check(r, lr, lp); G, Q = r.fk(lr, lp); p = Q[:, i["pelvis"]]; reach = max(np.ptp(Q[:, i["hand_" + s]] - p, axis=0).max() for s in "lr"); sway = np.ptp(G[:, i["spine_05"]][:, 0] @ np.eye(3)[0]); go = (p[-1] - p[0])[:2]
            d = dict(k=k, still=m["still_%"], jerk=m["jerk_max"], creep=m["creep_cm"], reach=round(reach), low=round(p[:, 2].min()), bob=round(np.ptp(p[15:-15, 2]), 1), went=(-go[1]).round().astype(int), side=go[0].round().astype(int)); out.append(d)
        out.sort(key=lambda d: d["jerk"] / 2 + d["still"] / 20 + d["creep"] / 4 - d["reach"] / 60); print(name); [print("  ", d) for d in out]
        for d in out[:show]: (lr, lp), _ = take(r, name, d["k"]); lr, lp = big(r, g, lr, lp); lp[:, i["pelvis"]] -= 0; e = len(lr) / FPS; acting.show(f"g_{name}_{d['k']}", g, lr, lp, np.linspace(0, e - .1, 12), views=(-40,), step=3.2, tall=520, mid=(0, -60, 0), px=200)
