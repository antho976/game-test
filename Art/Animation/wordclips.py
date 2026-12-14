"""What people do, in sentences. See words.py. Speeds are the ones the scenes move them at, so steps fit the ground they cover."""
import numpy as np


def window(r):
    d = np.load(__file__.rsplit("/Art/", 1)[0] + "/Saved/AnimFbx/final/Elias/WindowStand.npz"); return dict(text="A tired person stands still at a window looking outside, shifts their weight from one leg to the other, looks to one side, then looks outside again.", seconds=9.5, poses=(d["lr"], d["lp"], {0: 0, 285: 0}), posture=.45, tries=8)


def stand(text, seconds=9, **more):
    """Starts and ends in his idle pose, so it loops and every other move still joins."""
    return lambda r: dict(text=text, seconds=seconds, poses=(r.idle[0][None], r.idle[1][None], {0: 0, int(seconds * 30): 0}), posture=.45, tries=12, **more)


def between(text, seconds, **more):
    """Starts in his idle pose and goes where the sentence goes."""
    return lambda r: dict(text=text, seconds=seconds, poses=(r.idle[0][None], r.idle[1][None], {0: 0}), tries=16, **more)


def turn(r):
    """From the window, right round to the left, on his own feet: the planned steps crossed his legs."""
    import make; r.who = "Elias"; a, b = make.target(r, "WindowStand"), make.target(r, "idle turned 180"); return dict(text="A person turns around to their left with small steps and then stands still.", seconds=2.3, poses=(np.stack([a[0], b[0]]), np.stack([a[1], b[1]]), {0: 0, 69: 1}), posture=.45, tries=24, seed=5)


CLIPS = {
    "Turn": dict(make=turn),
    "Idle": dict(make=stand("A tired person stands relaxed with their arms hanging, shifts their weight from one leg to the other, looks around slowly and breathes out.", 9.5)),
    "CrewIdleA": dict(make=stand("A tired person stands and waits, looks to the left, rolls their shoulders under a heavy backpack and looks ahead again.", 9, seed=11)),
    "CrewIdleB": dict(make=stand("A person stands guard, looks slowly to the right, turns a little, shifts their weight and looks back.", 9, seed=12)),
    "CrewIdleC": dict(make=stand("A nervous person stands, shifts from foot to foot, rubs their hands together and looks around.", 9, seed=13)),
    "WalkSteady": dict(make=dict(text="A man walks forward at a steady pace with long steps, arms swinging naturally.", seconds=7, path=185., posture=.7, tries=32, seed=21)),
    "Sneak": dict(make=dict(text="A person sneaks forward in a low crouch, knees deeply bent, stepping carefully and quietly.", seconds=8, path=150., posture=.3, tries=24)),
    "SneakIdle": dict(make=dict(text="A person crouches low with deeply bent knees and holds still, listening and looking around.", seconds=6, tries=12, posture=.3)),
    "Punch": dict(make=between("A person throws one hard punch forward with their right fist, stepping into it, then lowers their arms.", 1.8, posture=.5)),
    "Shot": dict(make=between("A soldier is shot in the chest, staggers, falls to their knees and collapses face down onto the ground, lying still.", 3.5, posture=.3)),
    "Window": dict(make=window),
    "TrenchRun": dict(make=dict(text="A person sprints forward fast, leaning forward.", seconds=2.8, path=500., posture=.5, tries=16)),
    "SprintArms": dict(make=dict(text="A person sprints forward at full speed, pumping their bent arms hard.", seconds=2.8, path=500., posture=0., tries=32)),
    "TrenchRunLow": dict(make=dict(text="A person runs forward crouched with their head down, like a soldier under fire.", seconds=3.1, path=450., posture=.5, tries=16)),
    "RifleRun": dict(make=dict(text="A soldier jogs forward while holding a rifle low in front of their body with both hands.", seconds=3.2, path=430., posture=.7, tries=16)),
    "CrewWalk": dict(make=dict(text="A tired person walks forward with heavy steps, leaning forward slightly, looking at the ground ahead.", seconds=8, path=130., tries=8)),
}

# The tries that were worth keeping: name in the game -> (clip, try, loops, and how far out the hands may swing, in cm). Picked by look.
PICKS = {
    "KWindow": ("Window", 5, False),
    "KSprint": ("SprintArms", 26, True),
    "KWalkA": ("CrewWalk", 3, True),
    "KWalkB": ("CrewWalk", 4, True),
    "KWalkC": ("CrewWalk", 7, True),
    "KIdle": ("Idle", 4, False),
    "KWalk": ("WalkSteady", 8, True, 27),
    "KIdleA": ("CrewIdleB", 7, False),
    "KIdleB": ("CrewIdleC", 9, False),
    "KIdleC": ("Idle", 0, False),
    "KShot": ("Shot", 13, False),
    "WindowTurn": ("Turn", 22, False),          # instead of the planned one in clips.py
}
