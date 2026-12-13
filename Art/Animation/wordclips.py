"""What people do, in sentences. See words.py. Speeds are the ones the scenes move them at, so steps fit the ground they cover."""
import numpy as np


def window(r):
    d = np.load(__file__.rsplit("/Art/", 1)[0] + "/Saved/AnimFbx/final/Elias/WindowStand.npz"); return dict(text="A tired person stands still at a window looking outside, shifts their weight from one leg to the other, looks to one side, then looks outside again.", seconds=9.5, poses=(d["lr"], d["lp"], {0: 0, 285: 0}), posture=.45, tries=8)


CLIPS = {
    "Window": dict(make=window),
    "TrenchRun": dict(make=dict(text="A person sprints forward fast, leaning forward.", seconds=2.8, path=500., posture=.5, tries=16)),
    "SprintArms": dict(make=dict(text="A person sprints forward at full speed, pumping their bent arms hard.", seconds=2.8, path=500., posture=0., tries=32)),
    "TrenchRunLow": dict(make=dict(text="A person runs forward crouched with their head down, like a soldier under fire.", seconds=3.1, path=450., posture=.5, tries=16)),
    "RifleRun": dict(make=dict(text="A soldier jogs forward while holding a rifle low in front of their body with both hands.", seconds=3.2, path=430., posture=.7, tries=16)),
    "CrewWalk": dict(make=dict(text="A tired person walks forward with heavy steps, leaning forward slightly, looking at the ground ahead.", seconds=8, path=130., tries=8)),
}

# The tries that were worth keeping: name in the game -> (clip, try, loops). Picked by look.
PICKS = {
    "KWindow": ("Window", 5, False),
    "KSprint": ("SprintArms", 26, True),
    "KWalkA": ("CrewWalk", 3, True),
    "KWalkB": ("CrewWalk", 4, True),
    "KWalkC": ("CrewWalk", 7, True),
}
