"""The three moves with the coat respected: T<Move>Worn. Takes that stay nearly clear by themselves, then wear.keep_out for what is left."""
import os, sys; sys.path.insert(0, os.environ["M"])
import numpy as np
import acting, layer, measure, three, wear
from rig import P
r = three.r; W = wear.Wear(r); GOAL = P(-12, 60, 82)


def tell(k, lr, lp):
    t, d = W.clip(lr, lp, 3); print(k, len(lr), {n: f"{x.max():.1f} cm, {100 * (x > 1).mean():.0f}%" for n, x in d.items()}, measure.check(r, lr, lp), flush=True); acting.hand_over(r, "Elias/T" + k, layer.clean(lr), lp)


def reach():
    """Arms clear first, then the whole clip shifted until the hand is over the thing: only the height is left to correct."""
    a, b, f = three.reach_new(); a, b = a[:88], b[:88]; a, deg = W.keep_out(a, b); h = three.grip(a, b)[f]; a, b = layer.move(r, a, b, 0, [GOAL[0] - h[0], GOAL[1] - h[1], 0]); a, b, did, w = layer.reach(r, a, b, "r", f, GOAL); print("reach swung", deg, "corrected", did["all"], "touch off by", np.linalg.norm(three.grip(a, b)[f] - GOAL).round(2)); return a, b


if __name__ == "__main__":
    a, b = three.new_talk(9, "TalkA"); a, b = a[:226], b[:226]; a, deg = W.keep_out(a, b); print("talk swung", deg); tell("TalkWorn", a, b); tell("ReachWorn", *reach()); a, b = three.old_attack(); a, deg = W.keep_out(a, b); print("hit swung", deg); tell("HitWorn", a, b)
