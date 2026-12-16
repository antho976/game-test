"""A giant on two legs, 4 m tall, with the names of a person's bones, so that movement made for people plays on him.
    $PY Art/Animation/giant.py      writes his skeleton for giant_body.py (Blender), which grows the body round it."""
import copy, json, os
import numpy as np
import rig
from rig import P

OUT = rig.ROOT + "/Saved/AnimFbx/giant"; K = 1.2; TEMPO = 1.45      # bodies this much bigger fall this much slower: the root of twice the height, about
SCALE = dict(pelvis=1.45, spine_01=2.1, spine_02=2.3, spine_03=2.4, spine_04=2.4, spine_05=2.4, neck_01=1.8, neck_02=1.2, head=1.2, clavicle=2.3, upperarm=2.95, lowerarm=2.6, hand=3.1, thigh=2.7, calf=1.45, foot=1.45, ball=2.2)
MAIN = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"] + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball", *(f"{f}_0{n}" for f in ("thumb", "index", "middle", "ring", "pinky") for n in (1, 2, 3)))]


def giant(r):
    """The rig of a person with a giant's lengths. Turns are the same, so a person's clip can be put on him as it is."""
    g = copy.copy(r); g.who = "Giant"; g.lp = r.lp.copy()
    for n, j in {n: r.ix[n] for n in r.names}.items():
        b = n[:-2] if n[-2:] in ("_l", "_r") else n; up = r.names[r.parent[j]] if r.parent[j] >= 0 else ""; g.lp[j] = r.lp[j] * K * SCALE.get(b, 2.75 if up.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")) or "metacarpal" in up else 2.0)
    # The head sits low and in front of the shoulders, not on top of them.
    i = r.ix; G = r.rest[0][0]; g.lp[i["neck_01"]] += G[i["spine_05"]].T @ (P(0, 36, -22) * K); g.rest = g.fk(g.lr[None], g.lp[None]); lr, lp = r.idle_clip; g.set_idle(lr[0], follow(r, g, lr[:1], lp[:1])[0]); return g


def follow(r, g, lr, lp):
    """The person's places -> the giant's: his own lengths, and the hips carried as far as his legs reach."""
    q = np.repeat(g.lp[None], len(lr), 0); j = r.ix["pelvis"]; q[:, j] = lp[:, j] * SCALE["pelvis"] * K; q[:, r.ix["root"]] = lp[:, r.ix["root"]] * SCALE["pelvis"] * K; return q


if __name__ == "__main__":
    r = rig.elias(); g = giant(r); R, Q = g.rest; os.makedirs(OUT, exist_ok=True); keep = set(MAIN); up = {}
    for n in MAIN:
        p = r.parent[r.ix[n]]
        while p >= 0 and r.names[p] not in keep: p = r.parent[p]
        up[n] = r.names[p] if p >= 0 else None
    json.dump(dict(bones=[dict(name=n, parent=up[n], at=(Q[0, r.ix[n]]).round(3).tolist()) for n in MAIN]), open(OUT + "/bones.json", "w"), indent=1)
    for n in ("pelvis", "spine_05", "neck_01", "head", "upperarm_l", "hand_l", "middle_03_l", "calf_l", "foot_l", "ball_l"): print(n, Q[0, r.ix[n]].round())
