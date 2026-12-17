"""How his hand holds the knife: $PY Art/Animation/knife_grips.py      into Saved/AnimFbx/knife/grips.npz and grips.png. See grasp.py.
The grip lies slanted across the palm and the thumb along its flat side, so that the blade goes on where the forearm points. In a square fist every cut would break his wrist."""
import sys, numpy as np, grasp, rig
grasp.D = rig.ROOT + "/Saved/AnimFbx/knife"; grasp.HOME = {k: (0, 0, 0) for k in ("blade", "grip")}; grasp.RIGHT = ("right",); ALL = grasp.ALL
X = dict(index=3.6, middle=1.5, ring=-.6, pinky=-2.6)
grasp.HOW = dict(right=dict(parts=("grip", "blade"), fingers=(.62, 0, -.78), palm=(0, 1, 0), at=("palm", (.2, -1.25, .6)), touch={**ALL, "palm": 2., ("thumb", 3): 3., ("thumb", 2): 1.},
    pins=[(f, (x - 1.5, 1.25, .5), 1.) for f, x in X.items()] + [((f, 2), (x + .5, None, -1.7), 1.) for f, x in X.items()] + [("thumb", (5.0, 1.2, .3), 2.)], start=dict(all=(50, 0, 70, 35)), keep=.1, stiff=60.))
if __name__ == "__main__": grasp.main(sys.argv[1:], center=dict(right=(1, 0, 0)))
