"""A heavy blow from above, for an enemy seen from the front. Written as key poses with a reason each; MotionBricks makes the movement between them.
    $PY Art/Animation/attack.py            builds it and draws a sheet
Beats at 30 pictures a second: stands - warns (the weight goes back and the arm rises, long enough to read) - hangs there a moment - falls on him in 4 - stays low so he sees it is over - comes back."""
import os, sys
import numpy as np
import acting, bricks, finish, make, pose, rig, soma, words
from rig import P, slerp, unit

FPS = 30


def body(r, spec):
    """A pose in the words of pose.py -> global turns and places of every bone."""
    plan = {k: [(0, v)] for k, v in {**{f"hand_{s}_w": 1 for s in "lr" if f"hand_{s}" in spec}, **spec}.items()}; R, Pp, short = finish.solved(r, pose.sample(r, plan, np.zeros(1))); lr, lp = soma.pose_from(r, R, Pp); G, Q = r.fk(lr, lp)
    bad = {k: v[0] for k, v in short.items() if v[0] > 1}; return G, Q, bad


def to(r, spec):
    G, Q, bad = body(r, spec); return (*soma.to_soma(r, G, Q), bad)


def chain(r, start, steps):
    """start: (G, root) of at least four frames. steps: [(name, frames, spec)]. -> the whole move, and at which frame each pose is met."""
    G, root = start; G, root = G[-4:], root[-4:]; at = {}; on = []
    for name, frames, spec in steps:
        g, p, bad = to(r, spec); g, p = np.repeat(g, 2, 0), np.repeat(p, 2, 0); o, q, c = bricks.between((G, root), (g, p), frames, velocity=False); print(f"  {name:8}", bricks._s["last"], "limbs short:", bad or "none")
        G, root = np.concatenate([G, o[1:]]), np.concatenate([root, q[1:]]); on.append(c[1:]); at[name] = len(G) - 4
    return G[3:], root[3:], at, np.concatenate([np.ones((1, 4)), *on])


def retime(G, root, pairs):
    """pairs: [(frame it comes out at, frame it was)], straight in between with soft corners. Only for blows: acting keeps its own time."""
    from scipy.interpolate import PchipInterpolator
    new = np.arange(pairs[-1][0] + 1); x = PchipInterpolator(*zip(*pairs))(new); a = np.clip(x.astype(int), 0, len(G) - 2); w = x - a
    return np.stack([slerp(G[a, j], G[a + 1, j], w) for j in range(G.shape[1])], 1), root[a] * (1 - w)[:, None] + root[a + 1] * w[:, None], x


# left, forward, up in cm. He stands with the left foot in front and steps into the blow with the right one.
WARN = dict(hips=(-6, -12, -9), hips_r=(-30, -4, 4), bend=(-28, -14, 8), look=(4, 4, 0), look_w=1, foot_l=(13, 26, 0), foot_r=(-16, -24, 0), foot_r_r=(-35, 0, 0, 0), foot_l_r=(0, 0, 0, 0),
            hand_r=(-34, -14, 196), fing_r=(.1, -.5, .85), palm_r=(.2, .95, .3), pole_r=(-.9, .1, .3), hand_l=(22, 44, 128), fing_l=(-.3, .8, .5), palm_l=(-.6, .3, -.7), pole_l=(.7, -.2, -.7), shrug_r=(16, -4), shrug_l=(2, 6), fist_r=(.45, .3, .35), fist_l=(.25, .2, .15))
HANG = {**WARN, "hips": (-7, -16, -6), "hand_r": (-30, -20, 201), "bend": (-32, -19, 9), "hand_l": (18, 48, 134), "look": (4, 0, 0)}
STEP = {**WARN, "hips": (0, 24, -10), "hips_r": (2, 2, 0), "bend": (-22, -16, 6), "foot_r": (-13, 66, 0), "foot_r_r": (0, 0, 14, 0), "foot_l_r": (0, 14, 0, 0), "hand_r": (-30, 4, 198), "hand_l": (36, 62, 112), "look": (0, 10, 0)}      # the foot lands first, the arm is still behind
HIT = dict(hips=(4, 38, -27), hips_r=(24, 16, -4), bend=(30, 34, -8), look=(-4, 22, 0), look_w=1, foot_l=(13, 26, 0), foot_r=(-13, 68, 0), foot_l_r=(0, 24, 0, 0), foot_r_r=(0, 0, 0, 0),
           hand_r=(8, 96, 62), fing_r=(.35, .62, -.7), palm_r=(.5, -.6, -.5), pole_r=(-.8, -.3, .4), hand_l=(50, 24, 72), fing_l=(.5, .1, -.85), palm_l=(-.5, -.75, -.4), pole_l=(.7, -.6, .3), shrug_r=(-2, 16), shrug_l=(4, -8), fist_r=(.4, .3, .3), fist_l=(.4, .3, .3))
LOW = {**HIT, "hips": (5, 42, -31), "bend": (36, 40, -9), "hand_r": (26, 78, 44), "fing_r": (.7, .1, -.75), "look": (-4, 14, 0)}
UP = dict(hips=(0, 48, -3), hips_r=(0, 2, 0), foot_l=(13, 42, 0), foot_r=(-14, 60, 0), look=(0, 2, 0), look_w=1)


def build(r, steps=None, pairs=None):
    lr, lp = r.idle_clip; G, Q = r.fk(lr[:8], lp[:8]); G, root, at, on = chain(r, soma.to_soma(r, G, Q), steps or [("warn", 30, WARN), ("hang", 18, HANG), ("step", 18, STEP), ("hit", 18, HIT), ("low", 18, LOW), ("up", 42, UP)]); return G, root, at, on


def finish_(r, G, root, plant=True):
    R, Pp = soma.from_soma(r, G, root); lr, lp = soma.pose_from(r, R, Pp)
    if plant: g, q = r.fk(lr, lp); lr, lp = words.plant(r, {b: g[:, r.ix[b]] for b in finish.MAIN}, q[:, r.ix["pelvis"]], acting.on_floor(r, q))
    return lr, lp


if __name__ == "__main__":
    r = rig.elias(); r.who = "Elias"; G, root, at, on = build(r); print(at); n = at["warn"], at["hang"], at["step"], at["hit"], at["low"], at["up"]
    fast = [(0, 0), (n[0], n[0]), (n[1] - 2, n[1]), (n[1] + 10, n[2]), (n[1] + 12, n[2] + 7), (n[1] + 16, n[3]), (n[1] + 30, n[4]), (n[1] + 30 + n[5] - n[4], n[5])]; met = {k: int(np.interp(v, [b for _, b in fast], [a for a, _ in fast])) for k, v in at.items()}
    G, root, _ = retime(G, root, fast); n = tuple(met.values()); print("after hurrying the blow:", met, round(len(G) / FPS, 2), "s"); lr, lp = finish_(r, G, root); out = rig.ROOT + "/Saved/AnimFbx/new"; os.makedirs(out, exist_ok=True); np.savez_compressed(out + "/attack_flat.npz", lr=lr, lp=lp, names=r.names, at=n)
    acting.show("attack_flat", r, lr, lp, [x / FPS for x in (0, n[0] // 2, n[0], n[1], (n[1] + n[2]) // 2, n[2], n[3] - 2, n[3], n[4], n[5])], views=(0, -70), step=1.5, tall=225, mid=(0, -35, 0), px=170); print(acting.OUT + "/sheets/attack_flat.png")
