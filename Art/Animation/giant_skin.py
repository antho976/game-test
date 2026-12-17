"""How far each part of the giant's real skin is above (+) or under (-) the floor, in every frame. The joints alone can't tell.
    $PY Art/Animation/giant_skin.py see walk charge swing2 attack2 hurt2"""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
import giant, look, rig
from giant_attack import body
PARTS = dict(foot=("foot", "ball"), shin=("calf",), thigh=("thigh",), hand=("hand", "thumb", "index", "middle", "ring", "pinky"), arm=("lowerarm",))


def low(g, lr, lp):
    """{part_side: [T] lowest point in cm}; the giant's own feet at rest are 0 or just under."""
    m = look.body(); who = np.array([str(x).lower() for x in m["b"][np.arange(len(m["v"])), m["w"].argmax(1)]]); G, Q = g.fk(lr, lp); o = {}; v = np.concatenate([look.skin(g, G[k:k + 20], Q[k:k + 20])[:, :, 2] for k in range(0, len(G), 20)])
    for s in "lr":
        for p, names in PARTS.items():
            pick = np.array([w.endswith("_" + s) and w.startswith(names) for w in who])
            if pick.any(): o[f"{p}_{s}"] = v[:, pick].min(1)
    return o


if __name__ == "__main__":
    r = rig.elias(); r.who = "Elias"; g = giant.giant(r); body(g); rest = low(g, g.lr[None].astype(float), g.lp[None].astype(float)); print("rest", {k: round(float(v[0]), 1) for k, v in rest.items() if k.startswith("foot")})
    for c in sys.argv[1:]:
        d = np.load(f"{giant.OUT}/{c}.npz"); o = low(g, d["lr"].astype(float), d["lp"].astype(float)); print(c, d["at"].tolist())
        for k, v in o.items():
            if v.min() < 12: print(f"   {k:8} lowest {v.min():6.1f} at {v.argmin():3}   highest {v.max():5.1f} at {v.argmax():3}")
        both = np.minimum.reduce([v for k, v in o.items() if not k.startswith(("thigh",))]); print("   nothing of him touches the floor:", int((both > 3).sum()), "frames, worst", round(float(both.max()), 1), "cm at", int(both.argmax()))
