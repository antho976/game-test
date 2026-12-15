"""The three test moves, old way and new way, as clips for the game: T<Move>Old and T<Move>New."""
import os, pickle, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
import acting, layer, make, measure, rig, soma, words
from rig import P, slerp
NEW = rig.ROOT + "/Saved/AnimFbx/new/"; r = rig.elias(); r.who = "Elias"; i = r.ix; FPS = 30
def final(k, d="final"): a = np.load(f"{make.OUT}/{d}/Elias/{k}.npz"); return a["lr"].astype(float), a["lp"].astype(float)
def raw(name, k): R, Q, down = pickle.load(open(f"{NEW}{name}.pkl", "rb"))[k]; return soma.pose_from(r, R, Q), down
def fists(lr, s, keys):
    v = acting.keyed(keys, np.arange(len(lr)) / FPS, 2)
    for f in range(len(lr)): r.close_hand(lr[f], s, v[f])
def grip(lr, lp): G, Q = r.fk(lr, lp); return Q[:, i["hand_r"]] + np.einsum("tij,j->ti", G[:, i["hand_r"]], r.grip["r"])



def fade(a, b, at, n):
    """The game's plain cross-fade: clip b starts at frame `at` of clip a and is fully in n frames later."""
    (la, pa), (lb, pb) = a, b; T = at + len(lb); hold = lambda x: np.concatenate([x, np.repeat(x[-1:], max(0, T - len(x)), 0)])[:T]; la, pa = hold(la), hold(pa); L, Q = la.copy(), pa.copy(); w = np.clip(np.arange(1, len(lb) + 1) / n, 0, 1); w = w * w * (3 - 2 * w)
    L[at:] = layer.clean(slerp(la[at:], lb, w[:, None])); Q[at:] = pa[at:] * (1 - w)[:, None, None] + pb * w[:, None, None]; return L, Q


def idle(sec):
    return tuple(x[:int(sec * FPS) + 1] for x in (lambda a: (a["lr"].astype(float), a["lp"].astype(float)))(np.load(rig.ROOT + "/Saved/AnimFbx/words/Idle_4.npz")))


def old_talk():
    """As the game plays a line: listens, the talking gesture, listens again, with its cross-fades."""
    l, t = final("DinnerListen"), final("DinnerTalk"); n = 60; a = fade(tuple(x[:n + 12] for x in l), t, n, 8); return tuple(x[:241] for x in fade(a, l, n + 108, 11))


def new_talk(k=9, name="TalkB"):
    (lr, lp), down = raw(name, k); q = r.fk(lr, lp)[1]; h = final("DinnerListen"); want = r.fk(h[0][:1], h[1][:1])[1][0, i["pelvis"]]; lr, lp = layer.move(r, lr, lp, 0, want - q[:, i["pelvis"]].mean(0)); rng = np.linspace(0, 1, 5)
    fists(lr, "r", [(0, (.35, .3, .3)), (3.6, (.35, .3, .3)), (4.3, (.1, .08, .06)), (5.8, (.14, .1, .08)), (6.6, (.38, .3, .32))]); fists(lr, "l", [(0, (.28, .25, .2))]); return lr, lp


def old_attack():
    a = np.load(rig.ROOT + "/Saved/AnimFbx/words/PClaw_14.npz"); a = a["lr"][6:53].astype(float), a["lp"][6:53].astype(float); l, p = idle(2.6); j = i["pelvis"]; at = r.fk(*a)[1][-1, j] - r.fk(l[:1], p[:1])[1][0, j]; at[2] = 0
    return fade(a, layer.move(r, l, p, 0, at), 40, 8)          # back to standing where he ended up, by the game's cross-fade
def reach_new(k=7, name="ReachB", goal=P(-12, 60, 82)):
    (lr, lp), down = raw(name, k); R = {b: r.fk(lr, lp)[0][:, i[b]] for b in __import__("finish").MAIN}; g = r.fk(lr, lp)[1]; lr, lp = words.plant(r, R, g[:, i["pelvis"]], down)
    h = grip(lr, lp); q = r.fk(lr, lp)[1]; out = -(h - q[:, i["pelvis"]])[:, 1]; low = h[:, 2]; v = np.linalg.norm(np.gradient(h, axis=0), axis=-1); a, b = int(.6 * FPS), int(2.2 * FPS); f = a + int(np.argmax((out - .6 * low - 12 * v)[a:b])); print("touches at", f, "hand at", h[f].round(1), "wanted", goal, "speed", v[f].round(2))
    lr, lp = layer.move(r, lr, lp, 0, [goal[0] - h[f][0], goal[1] - h[f][1], 0])          # the table stands where he reaches: only the height is left over
    lr, lp, did, w = layer.reach(r, lr, lp, "r", f, goal); print("who did what, cm:", did); t = f / FPS; fists(lr, "r", [(0, (.12, .1, .05)), (t - .35, (.02, .0, .0)), (t, (.45, .4, .42)), (t + .15, (.5, .45, .45))]); fists(lr, "l", [(0, (.12, .1, .05))]); return lr, lp, f
if __name__ == "__main__":
    a, b, f = reach_new(); atk = np.load(NEW + "attack_flat.npz", allow_pickle=True); o = fade(idle(.8), final("PickTable"), 18, 5); o = fade(o, idle(1.2), 18 + 32, 8)
    C = dict(TalkOld=old_talk(), TalkNew=new_talk(), ReachOld=o, ReachNew=(a[:88], b[:88]), HitOld=old_attack(), HitNew=(atk["lr"].astype(float), atk["lp"].astype(float)))
    for k, (lr, lp) in C.items(): print(k, len(lr), measure.check(r, lr, lp), flush=True); acting.hand_over(r, "Elias/T" + k, layer.clean(lr), lp)
    h = grip(*C["ReachOld"]); print("old grip at touch", h[18 + 13].round(1), "new", grip(*C["ReachNew"])[f].round(1), "frame", f)
