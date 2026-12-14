"""How much of each clip is really the acted take. Run it before importing: a clip that plays a moment of a take forwards and
backwards, or stretches half a second over six, is a typed-in pose with extra steps, and it looks stiff.
    CUDA_VISIBLE_DEVICES= KIMODO_CPU=1 ~/tools/kimodo/venv-gpu/bin/python Art/Animation/used.py [Name ...]
Needs the takes in Saved/AnimFbx/acts, which are not in git. Ends with an error when a clip fails."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import acted, acting, make


class Found(Exception): pass


def settle(r, take, seconds, when=None, **on_top): raise Found(seconds, when, (len(take[1]) - 1) / acting.FPS, [k for k, v in on_top.items() if v is not None and k in ("seat", "head", "spine", "gaze", "hands", "touch", "wrists")])


acting.settle = settle; want = sys.argv[1:]; bad = count = 0
for key, clip in acted.DONE.items():
    who, name = key.split("/")
    if want and name not in want and key not in want: continue
    r = make.rig_of(who); r.who = who
    if name in ("TableFreeze", "KLimp"): continue                    # meant to look dead; taken whole
    try: clip(r)
    except Found as e:
        long, when, whole, typed = e.args; w = np.array(when if when else [(0, 0), (long, min(long, whole))], float); dt, dx = np.diff(w[:, 0]), np.diff(w[:, 1])
        back = dt[dx < 0].sum() / long; used = np.ptp(w[:, 1]); wrong = back > .05 or used < .6 * long; bad += wrong; count += 1
        print(f"{'STIFF' if wrong else 'ok   '} {key:22s} {long:4.1f} s made from {used:4.2f} s of acting, {back * 100:3.0f}% of it played backwards, typed in on top: {', '.join(typed) or 'nothing'}")
print(f"{bad} of {count} clips are stiff by this measure"); sys.exit(bool(bad))
