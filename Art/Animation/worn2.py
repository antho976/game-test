"""Second go at the talking move (the take that was picked, its arms resting elsewhere) and at the new blow (a fist, a straight wrist)."""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
import acting, layer, measure, rig, three, wear
from scipy.ndimage import gaussian_filter1d
r = three.r; i = r.ix; W = wear.Wear(r); FPS = 30


def wrists(lr, most=22, give=.2, soft=2.0):
    """A wrist that bends more than `most` degrees gives up most of the rest, and never flips from one picture to the next."""
    lr = lr.copy(); R0 = r.rest[0][0]
    for s in "lr":
        h, l = i["hand_" + s], i["lowerarm_" + s]; r0 = R0[l].T @ R0[h]; mid = [b for b in [r.parent[h]]]; assert mid[0] == l, r.names[mid[0]]
        v = rig.m2rv(r0.T @ lr[:, h]); a = np.degrees(np.linalg.norm(v, axis=1)); b = np.where(a > most, most + (a - most) * give, a); v = v * (b / np.maximum(a, 1e-6))[:, None]; lr[:, h] = r0 @ rig.rv2m(gaussian_filter1d(v, soft, axis=0, mode="nearest"))
    return lr


def spin(lr, lp):
    G = r.fk(lr, lp)[0]; return {s: round(float(np.degrees(np.linalg.norm(rig.m2rv(np.swapaxes(G[:-1, i[b + s]], 1, 2) @ G[1:, i[b + s]]), axis=1)).max())) for b in ("hand_", "lowerarm_") for s in "lr" for s, b in ((s, b),)}


def blow():
    d = np.load(three.NEW + "attack_flat.npz", allow_pickle=True); lr, lp = d["lr"].astype(float), d["lp"].astype(float); warn, hang, step, hit, low, up = d["at"] / FPS; t = np.arange(len(lr)); turn = {b: np.degrees(np.linalg.norm(rig.m2rv(np.swapaxes(lr[:-1, i[b]], 1, 2) @ lr[1:, i[b]]), axis=1)) for b in ("lowerarm_l", "hand_l", "upperarm_l", "lowerarm_r", "hand_r")}; print("turn per picture", {b: (x.max().round(), int(x.argmax())) for b, x in turn.items()})
    lr = wrists(lr); slack, fist = (.2, .15, .15), (1, .9, 1)
    three.fists(lr, "r", [(0, slack), (warn * .35, slack), (warn * .9, fist), (low, fist), (low + .7, (.45, .35, .4)), (up, slack)]); three.fists(lr, "l", [(0, slack), (warn * .5, (.1, .1, .05)), (step, (.1, .1, .05)), (hit, (.6, .5, .55)), (low, (.6, .5, .55)), (up, slack)])
    lr, deg = W.keep_out(lr, lp); print("swung", deg); return lr, lp


def tell(k, lr, lp):
    t, d = W.clip(lr, lp, 3); print(k, {n: f"{x.max():.1f} {100 * (x > 1).mean():.0f}%" for n, x in d.items()}, measure.check(r, lr, lp), flush=True); acting.hand_over(r, "Elias/T" + k, layer.clean(lr), lp)


if __name__ == "__main__":
    d = np.load(three.NEW + "talk3.npz"); tell("TalkWorn", d["lr"], d["lp"]); a, b = blow(); tell("HitWorn", a, b); G, Q = r.fk(a, b)
    for s in "lr": h = i["hand_" + s]; x = np.degrees(np.linalg.norm(rig.m2rv(np.swapaxes(G[:-1, h], 1, 2) @ G[1:, h]), axis=1)); print(s, "hand turns at most", x.max().round(), "a picture, at", x.argmax())
