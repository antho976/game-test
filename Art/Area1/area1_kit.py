"""What the models of the first area share: the Street and Home kits with the road at z = 0, the plan, and a few helpers.
Metres, x east, y north, z up. Import this before anything from Art/Street: houses.py and ground.py take the level of the road from it."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../Home", "../Street"): sys.path.insert(0, os.path.join(HERE, d))
sys.path.insert(0, HERE)
import street_kit as k
k.Z0 = 0.0
from street_kit import *                       # Set, noise, step, obj, cube, prism, boo, bisect, pit, chunk, slab, rubble, tuft, weed, leaf, put, xf ...
import kit, layout as plan
from mathutils import Matrix, Vector
import numpy as np

def put1(mesh, at, yaw=0, rot=None, wet=False, **e):
    """Places a mesh. wet: it stands in the rain, so every slot takes its wet look (MI_Wet_<slot>)."""
    if wet: e["wet"] = True
    put("SM_" + mesh, at, yaw, rot=rot, **e)

def grime(height=.5, streak=.6, base=0.0, seed=3, foot=0.0):
    """The usual ageing for finish(paint=...): dirt climbs from the floor, runs down in streaks, edges are worn."""
    def f(P, N, m, R, G):
        up = np.clip(N[:, 2], 0, 1); low = np.clip(1 - (P[:, 2] - foot) / height, 0, 1) if height else 0
        run = np.clip(noise(P * (1, 1, .10), .16, 3, seed) * 1.5 + .1, 0, 1) * (1 - up)
        return np.clip(R * (.7 + noise(P, .4, 3, seed + 1)) + np.clip(noise(P, .8, 4, seed + 2) * 1.5 - .25, 0, .7), 0, 1), np.clip(base + G * .7 + low * .6 * (1 + noise(P, .5, 2, seed)) + run * streak + np.clip(noise(P, 1.4, 4, seed + 5), 0, .5), 0, 1)
    return f

def wall(x0, x1, z0, z1, t, slot, holes=(), cell=.2):
    """An upright wall along x, its face at y = 0 and its body behind it (y = -t). holes: outlines in (x, z), each [(x, z), ...] or (outline, slot of the cut)."""
    o = cube((x0, -t, z0), (x1, 0, z1), slot)
    for h in holes:
        out, s = h if isinstance(h, tuple) and isinstance(h[1], str) else (h, slot)
        boo(o, prism(out, -t - .3, .3, "y", s))
    return bisect(o, cell, "xz")
