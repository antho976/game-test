"""What everybody does, in plain numbers. Points are (left, forward, up) in centimetres from where the character stands
(for people at the table: from under the middle of the chair's seat). Times are seconds. See pose.py for the channels.
Heights come from the flat in Art/Home: hob 92, worktop 91.5, table 75, chair 46, sill 78, shelf 160."""
import numpy as np

I = None                                     # "as in the idle pose"
CLIPS = {}
TABLE = [(0, 69, 73.5, 136, 80, 3)]          # (left, forward, up, width, depth, height) of things to draw in the check sheets
CHAIR = [(0, -.5, 45, 42, 41, 2), (0, -23.5, 71.5, 41, 2, 19)]


def clip(who, name, length, keys, plan, loop=False, pin=None, contact=None, reach=None, boxes=(), extra=None, kimodo=1.0, start="idle", end="idle", note="", **more):
    CLIPS[who + "/" + name] = dict(who=who, name=name, length=length, loop=loop, keys=keys, plan=plan, pin=pin or {}, contact=contact, reach=reach, boxes=list(boxes), extra=extra, kimodo=kimodo, start=start, end=end, note=note, **more)


def at_contact(t): return [(0, 0), (max(t - .28, .01), 0), (t - .03, 1), (t + .08, 1), (t + .34, 0)]


# ================================================================ Elias: picking up and putting down
def pick(name, length, t, target, plan, let_go=False, keys=(), boxes=(), **kw):
    """`t` is the moment the hand is there. Picking closes the hand just after it, putting opens it."""
    P = dict(plan); P["hand_r_w"] = [(0, 1)]
    open_, shut = (-.12, -.15, -.2), (.55, .55, .5)
    P["fist_r"] = [(0, I), (.2, shut), (t + .02, shut), (t + .13, open_), (length - .25, I), (length, I)] if let_go else [(0, I), (t - .22, open_), (t - .02, (-.02, 0, -.05)), (t + .10, shut), (t + (length - t) * .55, (.5, .5, .45)), (length, I)]
    clip("Elias", name, length, [0, t, length] + list(keys), P, pin=dict(r=at_contact(t)), contact=t, reach=target, boxes=boxes, **kw)


def floor_plan(T, t, at):
    """The right foot steps back, the right knee goes down, the left hand takes the weight on the left knee."""
    return dict(
        hips=[(0, I), (.10, (-.8, -1.5, -1.0)), (.34, (-1.5, -5, -24)), (t, (-1.5, -3.5, -47.5)), (t + .12, (-1.5, -3.5, -47)), (T - .42, (-.5, -4, -19)), (T - .17, (.3, 0, -1.2)), (T - .06, (0, 0, .4)), (T, I)],
        hips_r=[(0, I), (.34, (8, 14, 2)), (t, (14, 24, 3)), (t + .14, (13, 23, 3)), (T - .42, (6, 15, 0)), (T, I)],
        bend=[(0, I), (.12, (0, 5, 0)), (.36, (6, 22, 0)), (t, (18, 50, 6)), (t + .12, (17, 49, 6)), (T - .40, (5, 20, 0)), (T - .14, (0, 1, 0)), (T, I)],
        look=[(0, (0, 10, 0)), (.16, (-4, 42, 0)), (t, (0, 56, 0)), (t + .16, (-3, 54, 0)), (T - .38, (0, 18, 0)), (T, (0, 6, 0))], look_w=[(0, 0), (.16, .9), (T - .45, .9), (T, 0)],
        foot_r=[(0, I), (.07, I), (.20, (-20, -22, 5.5)), (.34, (-17, -35, 0)), (T - .52, (-17, -35, 0)), (T - .36, (-20, -22, 5.0)), (T - .20, I), (T, I)],
        foot_r_r=[(0, I), (.07, (2, 8, 0, 0)), (.20, (18, 34, 0, 0)), (.34, (33, 46, 0, 0)), (t, (35, 63, 0, 0)), (t + .14, (35, 62, 0, 0)), (T - .52, (32, 44, 0, 0)), (T - .36, (16, 26, 0, 0)), (T - .20, (2, 4, 0, 0)), (T - .1, I), (T, I)],
        knee_r=[(0, I), (.34, (-.35, 1, 0)), (t, (-.12, 1, -.4)), (T - .42, (-.35, 1, 0)), (T, I)], knee_l=[(0, I), (t, (.22, 1, .3)), (T, I)],
        hand_r=[(0, I), (.14, (-27, -2, 78)), (.36, (-22, 24, 46)), (t - .08, (at[0] - 1, at[1] - 1, at[2] + 6)), (t, at), (t + .09, (at[0], at[1] - .5, at[2] + .4)), (T - .50, (-14, 30, 40)), (T - .22, (-25, 10, 73)), (T, I)],
        fing_r=[(0, I), (t - .08, (.18, .62, -.75)), (t + .1, (.18, .6, -.75)), (T - .2, I)], palm_r=[(0, I), (t - .08, (.45, -.62, -.62)), (t + .1, (.45, -.62, -.62)), (T - .2, I)], pole_r=[(0, I), (t, (-.75, -.6, .35)), (T, I)],
        hand_l=[(0, I), (.16, (25, 24, 82)), (.44, (23, 26, 61)), (t, (22, 25, 58)), (t + .16, (22, 25, 57.5)), (T - .40, (23, 26, 71)), (T - .16, I), (T, I)], hand_l_w=[(0, 1)],
        fing_l=[(0, I), (.44, (-.3, .92, -.2)), (t + .2, (-.3, .92, -.2)), (T - .16, I)], palm_l=[(0, I), (.44, (0, -.15, -1)), (t + .2, (0, -.15, -1)), (T - .16, I)], pole_l=[(0, I), (t, (1, -.6, .1)), (T, I)],
        shrug_r=[(0, I), (t, (-6, 10)), (T - .3, I)])


FLOOR = (-5, 45, 8)
pick("PickFloor", 1.5, .60, FLOOR, floor_plan(1.5, .60, FLOOR), keys=(.34, .98))
pick("PutFloor", 1.5, .62, (-5, 45, 7), floor_plan(1.5, .62, (-5, 45, 7)), let_go=True, keys=(.34, .98))

LOW = (-8, 50, 45)
pick("PickLow", 1.2, .50, LOW, dict(
    hips=[(0, I), (.09, (-.5, -1, -.6)), (.28, (-1, -8, -13)), (.50, (-1.5, -13, -25)), (.62, (-1.5, -12.5, -24.5)), (.92, (-.5, -3, -5)), (1.08, (0, 0, .4)), (1.2, I)],
    hips_r=[(0, I), (.28, (5, 16, 0)), (.50, (9, 29, 2)), (.62, (9, 28, 2)), (.92, (2, 7, 0)), (1.2, I)],
    bend=[(0, I), (.10, (-2, 1, 0)), (.30, (6, 10, 0)), (.50, (15, 22, 3)), (.62, (14, 22, 3)), (.90, (3, 8, 0)), (1.08, (0, -.5, 0)), (1.2, I)],
    look=[(0, (0, 10, 0)), (.14, (-2, 34, 0)), (.50, (-2, 42, 0)), (.64, (-2, 40, 0)), (.95, (0, 12, 0)), (1.2, (0, 6, 0))], look_w=[(0, 0), (.14, .85), (.8, .85), (1.2, 0)],
    foot_r_r=[(0, I), (.50, (6, 13, 0, 0)), (.64, (6, 13, 0, 0)), (1.0, I)], knee_r=[(0, I), (.5, (-.45, 1, 0)), (1.2, I)], knee_l=[(0, I), (.5, (.25, 1, 0)), (1.2, I)],
    hand_r=[(0, I), (.10, (-27, -1, 79)), (.30, (-22, 26, 62)), (.43, (-9, 47.5, 49)), (.50, LOW), (.58, (-8, 49.5, 45.6)), (.84, (-18, 30, 66)), (1.06, (-25, 6, 79)), (1.2, I)],
    fing_r=[(0, I), (.42, (.22, .85, -.5)), (.6, (.22, .85, -.5)), (1.06, I)], palm_r=[(0, I), (.42, (.72, -.3, -.5)), (.6, (.72, -.3, -.5)), (1.06, I)], pole_r=[(0, I), (.5, (-.7, -.7, .1)), (1.2, I)], shrug_r=[(0, I), (.5, (-3, 9)), (1.0, I)],
    hand_l=[(0, I), (.5, (28, 14, 63)), (.62, (28, 14, 63)), (1.1, I)], hand_l_w=[(0, 1)], fing_l=[(0, I), (.5, (-.05, .75, -.65)), (1.1, I)], palm_l=[(0, I), (.5, (-.9, .1, -.4)), (1.1, I)]), boxes=[(-8, 62, 20, 60, 34, 40)])


def table_plan(T, t, at, heavy=0):
    return dict(
        hips=[(0, I), (.08, (-.4, -1, -.4)), (t, (-1.6, 8, -4.6)), (t + .10, (-1.6, 8, -4.4)), (T - .12, (0, 0, .25)), (T, I)], hips_r=[(0, I), (t, (7, 5, 0)), (t + .1, (7, 5, 0)), (T, I)],
        bend=[(0, I), (.08, (-2, 0, 0)), (t, (22, 17, 2)), (t + .1, (21, 17, 2)), (T - .1, (0, -.4, 0)), (T, I)],
        look=[(0, (0, 8, 0)), (.12, (-4, 30, 0)), (t, (-5, 35, 0)), (t + .12, (-4, 32, 0)), (T, (0, 6, 0))], look_w=[(0, 0), (.12, .8), (T - .3, .8), (T, 0)],
        foot_r_r=[(0, I), (t, (3, 19 + heavy, 0, 0)), (t + .1, (3, 19 + heavy, 0, 0)), (T - .08, I)],
        hand_r=[(0, I), (.07, (-27, -1, 80)), (t * .6, (-22, 27, 84)), (t - .06, (at[0] - .5, at[1] - 3, at[2] + 3.2)), (t, at), (t + .07, (at[0], at[1] - .5, at[2] + .8)), (t + .22, (at[0] - 6, at[1] - 16, at[2] + 8)), (T - .09, (-25, 6, 82)), (T, I)],
        fing_r=[(0, I), (t - .06, (.25, .93, -.28)), (t + .08, (.25, .93, -.28)), (T - .08, I)], palm_r=[(0, I), (t - .06, (.85, -.2, -.45)), (t + .08, (.85, -.2, -.45)), (T - .08, I)], pole_r=[(0, I), (t, (-.55, -.5, -.7)), (T, I)], shrug_r=[(0, I), (t, (-2, 14)), (T, I)])


AT = (-11, 47, 78)
pick("PickTable", .8, .33, AT, table_plan(.8, .33, AT), boxes=[(0, 66, 73.5, 110, 72, 3)])
pick("PutTable", .9, .40, AT, table_plan(.9, .40, AT, 2), let_go=True, boxes=[(0, 66, 73.5, 110, 72, 3)])


def high_plan(T, t, at):
    return dict(
        hips=[(0, I), (.11, (-.3, -1, -3.2)), (t - .06, (-1, 2.5, 2.2)), (t, (-1, 3.5, 3.4)), (t + .12, (-1, 3.5, 3.3)), (T - .18, (0, 1, -1.2)), (T - .07, (0, 0, .2)), (T, I)], hips_r=[(0, I), (.11, (0, 4, 0)), (t, (15, -4, -5)), (t + .12, (15, -4, -5)), (T - .15, (0, 1, 0)), (T, I)],
        bend=[(0, I), (.11, (-2, 5, 0)), (t, (16, -4, -9)), (t + .12, (16, -4, -9)), (T - .16, (0, 2, 0)), (T, I)],
        look=[(0, (0, 8, 0)), (.12, (-3, -14, 0)), (t, (-4, -27, 2)), (t + .14, (-4, -25, 2)), (T - .2, (0, 2, 0)), (T, (0, 6, 0))], look_w=[(0, 0), (.12, .85), (T - .3, .85), (T, 0)],
        foot_r_r=[(0, I), (.12, (0, 3, 0, 0)), (t, (12, 33, 0, 0)), (t + .12, (12, 33, 0, 0)), (T - .2, (2, 4, 0, 0)), (T - .1, I)], foot_l_r=[(0, I), (.14, I), (t, (0, 17, 0, 0)), (t + .12, (0, 17, 0, 0)), (T - .2, (0, 1, 0, 0)), (T - .1, I)],
        knee_r=[(0, I), (t, (-.4, 1, 0)), (T, I)],
        hand_r=[(0, I), (.11, (-27, 0, 78)), (t * .58, (-25, 31, 124)), (t - .07, (at[0] - 1, at[1] - 5, at[2] + 1)), (t, at), (t + .08, (at[0], at[1] - 1, at[2] + 1.5)), (t + .24, (-21, 33, 132)), (T - .12, (-26, 8, 86)), (T, I)],
        fing_r=[(0, I), (t * .58, (.1, .75, .6)), (t - .07, (.12, .85, .5)), (t + .1, (.12, .85, .5)), (T - .12, I)], palm_r=[(0, I), (t * .58, (.8, -.2, .1)), (t - .07, (.9, -.25, .1)), (t + .1, (.9, -.25, .1)), (T - .12, I)], pole_r=[(0, I), (t, (-.75, -.1, -.8)), (T, I)], shrug_r=[(0, I), (t, (21, 9)), (t + .1, (21, 9)), (T - .16, (1, 0)), (T, I)])


HIGH = (-10, 50, 176)
pick("PickHigh", 1.0, .43, HIGH, high_plan(1.0, .43, HIGH), boxes=[(0, 66, 162, 100, 24, 2.5)])
pick("PutHigh", 1.1, .48, HIGH, high_plan(1.1, .48, HIGH), let_go=True, boxes=[(0, 66, 162, 100, 24, 2.5)])

# ================================================================ Elias: reading
BOOK = np.array((0., 34., 113.)); BUP = np.array((0., .62, .785)); PAGE = np.array((0., -.785, .62))      # middle of the open book, up along its page, and out of its page


def book(dx, rise=0.): return tuple(BOOK + BUP * (-3 + rise) + (dx, 0, 0))


READ = dict(hips=(-1.0, -1.5, -.8), hips_r=(12, -1, 0), bend=(6, 3, 0), look=(0, 36, 0), hand_r=book(-12.5), hand_l=book(12.5), fing_r=(.62, .5, .6), fing_l=(-.62, .5, .6), palm_r=tuple(PAGE), palm_l=tuple(PAGE), pole_r=(-.6, -.35, -1), pole_l=(.6, -.35, -1), fist_r=(-.2, .5, -.25), fist_l=(-.2, .5, -.25), shrug_r=(1, 5), shrug_l=(1, 5))


def hold(d, **t):
    """A pose held: every channel keyed once."""
    return {k: [(0, v)] for k, v in d.items()}


def through(a, b, T, lead=(), w=None):
    """From pose a to pose b, with `lead` = {channel: (from, to)} for channels that go earlier or later."""
    out = {}
    for k in set(a) | set(b): s, e = dict(lead).get(k, (0, T)); out[k] = [(0, a.get(k))] + ([(s, a.get(k))] if s > 0 else []) + [(e, b.get(k))] + ([(T, b.get(k))] if e < T else [])
    return out


def merge(*ps):
    out = {}
    for p in ps: out.update(p)
    return out


clip("Elias", "ReadEnter", .9, [0, .45, .9], merge(through({}, READ, .9, dict(look=(.05, .6), hips=(0, .8), fist_l=(.4, .8), fist_r=(.4, .8))),
     dict(look_w=[(0, 0), (.45, 1), (.9, 1)], hand_l_w=[(0, 1)], hand_r_w=[(0, 1)], hand_r=[(0, I), (.4, (-20, 27, 96)), (.78, book(-13, .6)), (.9, book(-12.5))], hand_l=[(0, I), (.12, I), (.5, (19, 27, 100)), (.82, book(13, .6)), (.9, book(12.5))])),
     pin=dict(l=[(0, 0), (.5, .3), (.8, 1)], r=[(0, 0), (.45, .3), (.75, 1)]), end="ReadLoop", note="The book is in both hands at the end.")


def reading(t):
    """The head goes along the lines and jumps back; the page drifts with his breath."""
    line = 2.0; x = (t % line) / line; sweep = np.where(x < .86, x / .86, 1 - (x - .86) / .14); return dict(look=np.stack([4.2 - 8.4 * sweep, 2.0 * np.sin(2 * np.pi * t / 8), 0 * t], -1))


breath = lambda t, n, L, a=1.: a * np.sin(2 * np.pi * n * t / L)
clip("Elias", "ReadLoop", 8.0, [0, 2, 4, 6, 8], merge(hold(READ), dict(look_w=[(0, 1)], hand_l_w=[(0, 1)], hand_r_w=[(0, 1)], hips=[(0, READ["hips"]), (2.2, (1.2, -1.0, -.9)), (4.6, (2.0, -.8, -1.1)), (6.4, (-.4, -1.4, -.7)), (8, READ["hips"])], hips_r=[(0, READ["hips_r"]), (4, (14, -1, 1.2)), (8, READ["hips_r"])])),
     loop=True, pin=dict(l=[(0, 1)], r=[(0, 1)]), start="self", end="self", kimodo=.7, note="Starts and ends in the same pose as the end of ReadEnter.",
     extra=lambda t: {**reading(t), "bend": np.stack([0 * t, -.9 * np.sin(2 * np.pi * 2 * t / 8), 0 * t], -1), "hand_l": np.stack([0 * t, 0 * t, .45 * np.sin(2 * np.pi * 2 * t / 8)], -1), "hand_r": np.stack([0 * t, 0 * t, .45 * np.sin(2 * np.pi * 2 * t / 8)], -1)})
clip("Elias", "ReadExit", .8, [0, .4, .8], merge(through(READ, {}, .8, dict(look=(0, .5), hips=(.1, .8), fist_l=(.1, .5), fist_r=(.2, .7))),
     dict(look_w=[(0, 1), (.3, 1), (.8, 0)], hand_l_w=[(0, 1)], hand_r_w=[(0, 1)], hand_r=[(0, book(-12.5)), (.1, book(-12.5)), (.45, (-21, 26, 95)), (.8, I)], hand_l=[(0, book(12.5)), (.12, book(13)), (.42, (22, 24, 98)), (.74, I), (.8, I)])),
     pin=dict(l=[(0, 1), (.1, 1), (.35, 0)], r=[(0, 1), (.15, 1), (.4, 0)]), start="ReadLoop", note="The left hand lets go first; the book stays in the right hand.")

# ================================================================ Elias: at the window
SILL = [(0, 45, 76.7, 200, 40, 3)]
# Upright, his weight on the right leg, arms down. The sill is too low to lean on: reaching for it folded his whole back.
WIN = dict(hips=(-2.2, 0, -.4), hips_r=(9, -1, 2.5), bend=(3, -5, -3), look=(7, 3, 0), foot_l=(13, 7, 0), foot_l_r=(6, 0, 0, 0), foot_r=(-13, -1, 0), foot_r_r=(12, 0, 0, 0), knee_l=(.2, 1, 0), knee_r=(-.2, 1, 0), shrug_l=(0, -4), shrug_r=(0, -4))
clip("Elias", "WindowStand", 8.0, [0, 2, 4, 6, 8], merge(hold(WIN), dict(look_w=[(0, 1)],
     hips=[(0, WIN["hips"]), (2.6, (-1.6, -.3, -.4)), (4.4, (-1.1, -.2, -.3)), (6.6, (-1.9, .2, -.4)), (8, WIN["hips"])], hips_r=[(0, WIN["hips_r"]), (4.2, (7, -1, 1.6)), (8, WIN["hips_r"])],
     look=[(0, (7, 3, 0)), (1.2, (8, 3, 0)), (2.3, (-9, 6, 1)), (4.3, (-11, 7, 1)), (5.5, (3, 1, 0)), (6.9, (9, 2, -1)), (8, (7, 3, 0))])),
     loop=True, start="self", end="self", boxes=SILL, kimodo=.5, note="Front edge of the sill is 25 cm in front of him. The last pose equals the first; WindowTurn starts there.",
     extra=lambda t: {"bend": np.stack([0 * t, -1.1 * np.sin(2 * np.pi * 2 * t / 8), 0 * t], -1), "shrug_l": np.stack([.9 * np.sin(2 * np.pi * 2 * t / 8), 0 * t - 0], -1), "shrug_r": np.stack([.9 * np.sin(2 * np.pi * 2 * t / 8), 0 * t], -1)})


def round_(x): return (-x[0], -x[1], x[2])      # the same spot after turning right round


IDLE = dict(hips=(-1.7 * 2, 1.3 * 2, 0))      # his idle pelvis is a little off centre, so turning round moves it
clip("Elias", "WindowTurn", 2.3, [0, .55, 1.05, 1.6, 2.3], dict(
     hips=[(0, WIN["hips"]), (.25, (-5.5, -1, -1.8)), (.60, (-7, -6, -3.2)), (1.0, (-13, -11, -3.4)), (1.45, (-5, 0, -2.6)), (1.85, "idle+180"), (2.3, "idle+180")], hips_r=[(0, WIN["hips_r"]), (.22, (16, 1, 2)), (.60, (72, 4, -1)), (1.0, (122, 3, -2)), (1.5, (170, 3, 1)), (1.9, (181, .5, 0)), (2.3, (180, 0, 0))],
     bend=[(0, WIN["bend"]), (.22, (12, -2, 0)), (.60, (22, 0, 0)), (1.0, (16, 0, 0)), (1.5, (3, 0, 0)), (1.95, I), (2.3, I)],
     look=[(0, WIN["look"]), (.20, (30, 6, 0)), (.55, (118, 8, 0)), (1.0, (172, 8, 0)), (1.5, (183, 7, 0)), (2.3, (180, 7, 0))], look_w=[(0, 1), (1.5, 1), (2.3, 0)],
     foot_l=[(0, WIN["foot_l"]), (.28, WIN["foot_l"]), (.46, (12, -6, 6)), (.66, (-12, -24, 0)), (2.3, "idle+180")], foot_l_r=[(0, WIN["foot_l_r"]), (.28, (0, 14, 0, 0)), (.46, (60, 20, 0, 0)), (.66, (128, 0, 6, 0)), (.76, (134, 0, 0, 0)), (1.1, (150, 0, 0, 0)), (1.5, (180, 0, 0, 0)), (2.3, (180, 0, 0, 0))],
     foot_r=[(0, WIN["foot_r"]), (1.02, WIN["foot_r"]), (1.22, (4, 14, 7)), (1.44, "idle+180"), (2.3, "idle+180")], foot_r_r=[(0, WIN["foot_r_r"]), (.45, (42, 4, 0, 0)), (.95, (92, 26, 0, 0)), (1.22, (140, 24, 0, 0)), (1.44, (178, 0, 7, 0)), (1.56, (180, 0, 0, 0)), (2.3, (180, 0, 0, 0))],
     knee_l=[(0, WIN["knee_l"]), (.5, (1, .5, 0)), (.9, (.75, -.65, 0)), (1.5, (.05, -1, 0)), (2.3, "idle+180")], knee_r=[(0, WIN["knee_r"]), (.6, (.4, 1, 0)), (1.0, (1, .2, 0)), (1.3, (.8, -.6, 0)), (1.6, (.6, -.8, 0)), (2.3, "idle+180")],
     shrug_l=[(0, WIN["shrug_l"]), (.6, I), (2.3, I)], shrug_r=[(0, WIN["shrug_r"]), (.6, I), (2.3, I)]), start="WindowStand", end="idle turned 180", boxes=SILL, end_yaw=180, soft=1.6,
     note="Turns over his left shoulder in two steps. The last pose is the idle turned 180 degrees about the root: on the last frame turn the actor by 180 and stop the clip with no blend.")

# ================================================================ Elias: sitting
EC = -36                                    # his chair's seat is this far behind where he stands
ECH = [(x, y + EC, z, a, b, c) for x, y, z, a, b, c in CHAIR]
SIT = dict(hips=(-1.7, EC - 5.7, -38.8), hips_r=(23, -13, 0), bend=(0, 11, 0), look=(0, 7, 0), foot_r=(-15, 22, 0), foot_r_r=(40, 0, 0, 0), foot_l=(17, 25.4, 0), foot_l_r=(6, 0, 0, 0), knee_l=(.22, 1, .6), knee_r=(-.22, 1, .6),
           hand_l=(17, EC + 25, 62.0), hand_r=(-16, EC + 21, 62.5), fing_l=(-.38, .9, -.16), fing_r=(.42, .88, -.14), palm_l=(-.12, -.1, -1), palm_r=(.12, -.1, -1), pole_l=(.75, -.9, -.2), pole_r=(-.8, -.9, -.2), fist_l=(-.1, -.05, -.1), fist_r=(0, -.05, 0))
clip("Elias", "Sit", 1.8, [0, .45, 1.05, 1.8], merge(through({}, SIT, 1.8), dict(
     hips=[(0, I), (.14, (1.5, 0, -.8)), (.46, (3, -6, -5)), (.80, (0, -27, -23)), (1.12, (-1.7, EC - 4.5, -38.0)), (1.22, (-1.7, EC - 5.2, -39.8)), (1.45, (-1.7, EC - 5.7, -38.8)), (1.8, SIT["hips"])], hips_r=[(0, I), (.46, (12, 13, 0)), (.80, (20, 22, 0)), (1.12, (23, 6, 0)), (1.5, (23, -12, 0)), (1.8, SIT["hips_r"])],
     bend=[(0, I), (.46, (4, 9, 0)), (.80, (2, 19, 0)), (1.12, (0, 22, 0)), (1.52, (0, 12, 0)), (1.8, SIT["bend"])], look=[(0, (0, 8, 0)), (.16, (28, 24, 0)), (.40, (30, 30, 0)), (.75, (4, 26, 0)), (1.2, (0, 16, 0)), (1.8, SIT["look"])], look_w=[(0, 0), (.18, .9), (.8, 1), (1.8, 1)],
     foot_r=[(0, I), (.16, I), (.32, (-19, 8, 6)), (.50, SIT["foot_r"]), (1.8, SIT["foot_r"])], foot_r_r=[(0, I), (.16, (4, 12, 0, 0)), (.32, (22, 12, 0, 0)), (.50, (38, 0, 5, 0)), (.60, SIT["foot_r_r"]), (1.8, SIT["foot_r_r"])],
     foot_l=[(0, I)], foot_l_r=[(0, I), (1.0, I), (1.8, I)], knee_r=[(0, I), (.5, (-.25, 1, .2)), (1.8, SIT["knee_r"])],
     hand_r=[(0, I), (.46, (-27, 14, 80)), (.80, (-24, 2, 70)), (1.16, (-17, EC + 25, 66)), (1.36, SIT["hand_r"]), (1.8, SIT["hand_r"])], hand_l=[(0, I), (.46, (27, 16, 80)), (.84, (24, 4, 70)), (1.20, (18, EC + 29, 66)), (1.42, SIT["hand_l"]), (1.8, SIT["hand_l"])], hand_l_w=[(0, 1)], hand_r_w=[(0, 1)])),
     pin=dict(l=[(0, 0), (1.1, 0), (1.4, 1)], r=[(0, 0), (1.05, 0), (1.35, 1)]), end="SitIdle", boxes=ECH, chair=(0, EC), soft=1.5, note="Chair seat centre 36 cm behind him, 46 cm high. Touches the seat at 1.12 s.")
SIT["foot_l"] = I; SIT["foot_l_r"] = I
clip("Elias", "SitIdle", 6.0, [0, 2, 4, 6], merge(hold({k: v for k, v in SIT.items() if v is not None}), dict(look_w=[(0, 1)], hand_l_w=[(0, 1)], hand_r_w=[(0, 1)], look=[(0, SIT["look"]), (1.6, (4, 6, 0)), (3.4, (-5, 9, 0)), (4.8, (-3, 8, 0)), (6, SIT["look"])],
     bend=[(0, SIT["bend"]), (3, (-1.5, 13, 1)), (6, SIT["bend"])])), loop=True, pin=dict(l=[(0, 1)], r=[(0, 1)]), start="self", end="self", boxes=ECH, chair=(0, EC), kimodo=.7,
     extra=lambda t: {"bend": np.stack([0 * t, -1.2 * np.sin(2 * np.pi * 2 * t / 6), 0 * t], -1), "shrug_l": np.stack([1.0 * np.sin(2 * np.pi * 2 * t / 6), 0 * t], -1), "shrug_r": np.stack([1.0 * np.sin(2 * np.pi * 2 * t / 6), 0 * t], -1)})

# ================================================================ Mara: cooking
HOB = [(0, 56, 45.7, 140, 60, 91.5), (0, 44, 94.5, 24, 24, 4)]
# The stew pot: middle 44 cm in front of her, rim 106 cm up, the stew at 102. Its near handle points to her left hand. The spoon goes down steeply, 25 cm from her grip to its tip.
PAN = np.array((0., 44., 0.)); SPOON = 121.0
COOK = dict(hips=(3.0, 2.2, -.5), hips_r=(-3, 2, -2.5), bend=(0, 6, 2), look=(-2, 34, 0), foot_l=(13, 13, 0), foot_r=(-15, 8, 0), foot_l_r=(0, 0, 0, 0), foot_r_r=(-8, 0, 0, 0), knee_l=(.12, 1, 0), knee_r=(-.3, 1, 0),
            hand_r=(-1.7, 42, SPOON), fing_r=(.45, .85, .22), palm_r=(.84, -.49, .16), pole_r=(-1, -.5, -.6), fist_r=(.85, .7, .8), hand_l=(8.8, 33.6, 102.6), fing_l=(-.60, .76, -.25), palm_l=(-.15, -.1, -1), pole_l=(1, -.7, -.5), fist_l=(.7, .5, .7), shrug_r=(1, 5))
ONE = dict(look_w=[(0, 1)], hand_l_w=[(0, 1)], hand_r_w=[(0, 1)])


def stir(t, turns, L, r=4.6, slow=None):
    """The spoon goes round the pan; the wrist leads and the elbow follows."""
    a = 2 * np.pi * turns * t / L if slow is None else slow; a = a + .25 * np.sin(a)
    return {"hand_r": np.stack([r * (np.cos(a) - 1), -r * .8 * np.sin(a), .5 * np.sin(2 * a)], -1), "fing_r": np.stack([.10 * np.sin(a), -.16 * np.cos(a), .05 * np.sin(a)], -1), "bend": np.stack([.9 * np.sin(a), .5 * np.cos(a), 0 * a], -1), "hips_r": np.stack([.45 * np.sin(a - .7), 0 * a, 0 * a], -1), "shrug_r": np.stack([.8 * np.sin(a), 1.2 * np.sin(a + .5)], -1)}


clip("Mara", "CookLoop", 8.0, [0, 1.6, 3.2, 4.8, 6.4, 8], merge(hold(COOK), ONE, dict(
     hips=[(0, COOK["hips"]), (2.0, (3.6, 2.4, -.6)), (3.4, (-2.6, 2.6, -.2)), (5.6, (-3.4, 2.2, -.6)), (7.0, (2.4, 2.0, -.2)), (8, COOK["hips"])], hips_r=[(0, COOK["hips_r"]), (2.0, (-3, 2, -3)), (3.4, (3, 2, 2.2)), (5.6, (4, 2, 3)), (7.0, (-2, 2, -2)), (8, COOK["hips_r"])],
     bend=[(0, COOK["bend"]), (2.0, (0, 6, 2.5)), (3.4, (-2, 8, -2)), (5.6, (-3, 7, -2.5)), (7.0, (0, 5, 1.5)), (8, COOK["bend"])], look=[(0, COOK["look"]), (2.4, (-3, 36, 2)), (3.6, (-2, 30, 0)), (4.6, (9, 27, 0)), (5.7, (4, 33, -1)), (7.0, (-3, 35, 0)), (8, COOK["look"])],
     foot_l_r=[(0, (0, 0, 0, 0)), (3.2, (0, 0, 0, 0)), (4.1, (2, 13, 0, 0)), (5.8, (2, 12, 0, 0)), (6.7, (0, 0, 0, 0)), (8, (0, 0, 0, 0))])),
     loop=True, pin=dict(l=[(0, 1)], r=[(0, 1)]), start="self", end="self", boxes=HOB, kimodo=.6, extra=lambda t: stir(t, 7, 8.0), hob=(0, 44), note="Pot centre 44 cm in front of her; worktop edge at 26 cm. The right hand stirs with the spoon, the left hand holds the near handle of the pot.")


def slowing(t):
    """Stirs on without looking, slows while she talks, then picks up again. Three whole rounds, so it joins the loop."""
    k = np.interp(t, [0, .5, 1.0, 2.3, 2.9, 3.4], [1, .9, .45, .45, .9, 1]); a = np.cumsum(k) * (t[1] - t[0]); a = a - a[0]; return 2 * np.pi * 2 * a / a[-1]


clip("Mara", "CookGlance", 3.4, [0, .7, 1.3, 2.1, 2.8, 3.4], merge(hold(COOK), ONE, dict(
     hips=[(0, COOK["hips"]), (.7, (4.5, 2.4, -.8)), (2.3, (4.5, 2.0, -.8)), (3.1, COOK["hips"]), (3.4, COOK["hips"])], hips_r=[(0, COOK["hips_r"]), (.25, (0, 2, -2.5)), (.8, (14, 1, -3)), (2.3, (14, 1, -3)), (3.0, (-2, 2, -2.5)), (3.4, COOK["hips_r"])], bend=[(0, COOK["bend"]), (.22, (4, 5, 2)), (.85, (26, 2, -2)), (2.25, (25, 2, -2)), (3.0, (1, 6, 2)), (3.4, COOK["bend"])],
     look=[(0, COOK["look"]), (.12, (6, 24, 0)), (.60, (94, 3, -4)), (.95, (98, 2, -6)), (1.25, (97, 6, -5)), (1.55, (99, 0, -8)), (1.95, (96, 5, -6)), (2.25, (94, 4, -4)), (2.75, (14, 24, 0)), (3.1, (-2, 33, 0)), (3.4, COOK["look"])])),
     pin=dict(l=[(0, 1)], r=[(0, 1)]), start="CookLoop", end="CookLoop", boxes=HOB, kimodo=.8, extra=lambda t: stir(t, 2, 3.4, slow=slowing(t)), note="Looks over her left shoulder, where the window and the table are. She speaks from 0.65 to 2.2 s. The spoon is in the same place as at the start of CookLoop at both ends.")
DOWN = (6, 42, 94)
clip("Mara", "PutPanDown", 2.0, [0, .5, 1.1, 2.0], merge(hold(COOK), ONE, dict(
     hand_l=[(0, (16, 22, 112)), (.35, (17, 23, 112)), (.85, (26, 28, 103)), (1.0, (27, 29, 99.0)), (1.2, (27, 29, 99.0)), (1.45, (28, 24, 104)), (2.0, (23, 6, 77.5))], fing_l=[(0, (-.42, .85, 0)), (1.2, (-.42, .85, 0)), (2.0, (0, .3, -.95))], palm_l=[(0, (-.3, -.1, -1)), (1.2, (-.2, -.1, -1)), (2.0, (-1, -.1, -.1))], fist_l=[(0, (.75, .75, .7)), (1.12, (.75, .75, .7)), (1.3, (-.05, -.1, -.1)), (2.0, (0, 0, 0))], pole_l=[(0, (1, -.7, -.6)), (2.0, (.6, -1, 0))],
     hand_r=[(0, (-8, 36, 107)), (.3, (-10, 34, 106)), (.8, (-19, 31, 96)), (1.1, (-19, 31, 92.5)), (1.4, (-20, 28, 93)), (2.0, (-22, 4, 77))], fing_r=[(0, COOK["fing_r"]), (.9, (.5, .85, -.1)), (1.3, (.5, .85, -.1)), (2.0, (0, .3, -.95))], palm_r=[(0, COOK["palm_r"]), (.9, (.1, 0, -1)), (1.3, (.1, 0, -1)), (2.0, (1, -.1, -.1))], fist_r=[(0, COOK["fist_r"]), (.95, COOK["fist_r"]), (1.15, (-.1, 0, -.1)), (2.0, (0, 0, 0))], pole_r=[(0, COOK["pole_r"]), (2.0, (-.6, -1, 0))],
     hips=[(0, (1, 1.8, -.3)), (.5, (3, 2.0, -.6)), (1.0, (6, 3, -1.8)), (1.25, (5.4, 2.6, -1.5)), (2.0, (0, 0, 0))], hips_r=[(0, (-3, 1, -1)), (1.0, (-9, 4, 1)), (2.0, (0, 0, 0))], bend=[(0, (2, 3, 0)), (.5, (-3, 4, 0)), (1.0, (-8, 13, 0)), (1.25, (-7, 12, 0)), (2.0, (0, 2, 0))],
     look=[(0, (5, 30, 0)), (.3, (-22, 38, 0)), (.75, (20, 40, 0)), (1.2, (20, 40, 0)), (2.0, (0, 6, 0))], foot_l=[(0, COOK["foot_l"])], shrug_r=[(0, (1, 5)), (2.0, (0, 0))])),
     pin=dict(l=[(0, 1), (1.2, 1), (1.6, .5), (2.0, 1)], r=[(0, 1)]), start="own", end="stand", boxes=HOB[:1], contact=1.0, reach=(27, 29, 99), hand="l", note="Lifts the pan off the ring by its handle (left hand) and sets it on the worktop to her left; the spoon is laid down at 1.1 s. The pan is in her hand from frame 0.")

# ================================================================ Mara: at the table
AT_TABLE = CHAIR + TABLE
MS = dict(hips=(0, -7, -33.0), hips_r=(0, -10, 0), bend=(0, 15, 0), look=(12, 6, 0), foot_l=(9, 39, 0), foot_r=(-11, 30, 0), foot_l_r=(0, 0, 0, 0), foot_r_r=(0, 12, 0, 0), knee_l=(.12, 1, .6), knee_r=(-.12, 1, .6),
          hand_l=(15, 38, 75.2), fing_l=(-.85, .5, -.02), palm_l=(0, 0, -1), pole_l=(1, -.4, -.5), fist_l=(-.05, 0, -.05), hand_r=(-11, 39, 75.2), fing_r=(.85, .5, -.02), palm_r=(0, 0, -1), pole_r=(-1, -.4, -.5), fist_r=(-.05, 0, -.05))
LASTR, LASTL = (-13, 37, 100), (12, 35, 93)
clip("Mara", "TableTalk", 6.0, [0, .9, 1.7, 2.5, 3.3, 4.1, 5.0, 6.0], merge(hold(MS), ONE, dict(
     hand_r=[(0, MS["hand_r"]), (.35, MS["hand_r"]), (.8, (-16, 37, 94)), (1.15, (-19, 40, 91)), (1.6, (-13, 35, 101)), (2.0, (-21, 41, 96)), (2.45, (-9, 36, 88)), (2.9, (-5, 34, 91)), (3.3, (-19, 33, 107)), (3.75, (-26, 36, 103)), (4.2, (-12, 36, 90)), (4.7, (-9, 38, 89)), (5.15, (-16, 37, 101)), (5.5, LASTR), (6.0, LASTR)],
     hand_l=[(0, MS["hand_l"]), (1.4, MS["hand_l"]), (1.9, (17, 40, 92)), (2.4, (9, 36, 88)), (2.9, (6, 35, 90)), (3.35, (20, 32, 105)), (3.8, (26, 34, 100)), (4.3, (15, 38, 80)), (4.7, (15, 38, 76)), (5.1, (14, 39, 84)), (5.55, LASTL), (6.0, LASTL)],
     fing_r=[(0, MS["fing_r"]), (.35, MS["fing_r"]), (.8, (.35, .85, .35)), (1.6, (.5, .7, .5)), (2.0, (-.1, .95, .25)), (2.6, (.85, .4, .1)), (3.3, (.1, .6, .8)), (3.75, (-.3, .7, .6)), (4.4, (.7, .7, .1)), (5.15, (.3, .8, .45)), (5.5, (.32, .85, .4)), (6, (.32, .85, .4))], palm_r=[(0, MS["palm_r"]), (.35, MS["palm_r"]), (.8, (.85, -.3, .2)), (1.6, (.5, -.75, .3)), (2.0, (.4, -.2, .9)), (2.6, (.1, -.6, .5)), (3.3, (.8, -.3, .1)), (3.75, (.7, -.2, .7)), (4.4, (.3, -.2, -.6)), (5.15, (.7, -.4, .4)), (5.5, (.7, -.4, .5)), (6, (.7, -.4, .5))],
     fing_l=[(0, MS["fing_l"]), (1.4, MS["fing_l"]), (1.9, (-.3, .85, .3)), (2.6, (-.85, .45, .1)), (3.35, (-.1, .6, .8)), (3.8, (.3, .7, .6)), (4.5, (-.85, .5, 0)), (4.8, (-.85, .5, 0)), (5.5, (-.4, .85, .25)), (6, (-.4, .85, .25))], palm_l=[(0, MS["palm_l"]), (1.4, MS["palm_l"]), (1.9, (-.8, -.3, .3)), (2.6, (-.1, -.6, .4)), (3.35, (-.8, -.3, .1)), (3.8, (-.7, -.2, .7)), (4.5, (0, 0, -1)), (4.8, (0, 0, -1)), (5.5, (-.7, -.3, .3)), (6, (-.7, -.3, .3))],
     fist_r=[(0, MS["fist_r"]), (.8, (.05, 0, -.1)), (1.6, (.35, .35, .15)), (2.0, (-.1, -.1, -.15)), (2.8, (.2, .1, .1)), (3.4, (-.15, -.2, -.2)), (4.4, (.1, 0, 0)), (5.3, (.12, .1, -.05)), (6, (.12, .1, -.05))], fist_l=[(0, MS["fist_l"]), (1.9, (0, 0, -.1)), (2.8, (.2, .1, .1)), (3.4, (-.15, -.2, -.2)), (4.6, (0, 0, 0)), (6, (.08, .05, 0))],
     pole_r=[(0, MS["pole_r"]), (.8, (-.8, -.4, -1)), (3.4, (-1, -.2, -1)), (6, (-.8, -.4, -1))], pole_l=[(0, MS["pole_l"]), (1.4, MS["pole_l"]), (2.0, (.8, -.4, -1)), (3.4, (1, -.2, -1)), (4.5, (1, -.4, -.7)), (6, (.8, -.4, -1))],
     bend=[(0, MS["bend"]), (.8, (2, 11, 0)), (1.7, (-5, 17, 1)), (2.6, (0, 20, 0)), (3.4, (4, 6, -2)), (4.4, (-2, 17, 0)), (5.4, (3, 13, 1)), (6, (3, 13, 1))], hips_r=[(0, MS["hips_r"]), (2.6, (0, -7, 0)), (3.5, (0, -12, 0)), (5.4, (0, -9, 0)), (6, (0, -9, 0))],
     look=[(0, MS["look"]), (.7, (16, 3, 2)), (1.3, (18, 6, 0)), (1.9, (-14, 10, -2)), (2.6, (-16, 14, 0)), (3.2, (8, -2, 3)), (3.9, (18, 2, 4)), (4.5, (14, 11, 0)), (5.1, (16, 4, 2)), (5.5, (17, 5, 2)), (6, (17, 5, 2))], shrug_r=[(0, (0, 0)), (3.3, (7, 2)), (4.3, (0, 0)), (6, (2, 1))], shrug_l=[(0, (0, 0)), (3.4, (7, 2)), (4.4, (0, 0)), (6, (1, 1))])),
     pin=dict(l=[(0, 1), (1.35, 1), (1.6, .75), (4.2, .75), (4.5, 1), (4.8, 1), (5.0, .8), (5.6, 1)], r=[(0, 1), (.35, 1), (.6, .75), (5.2, .8), (5.6, 1)]), start="own", end="own", boxes=AT_TABLE, kimodo=.85,
     extra=lambda t: {"look": np.stack([0 * t, 1.7 * np.sin(2 * np.pi * 1.35 * t) * np.interp(t, [0, .5, 5.0, 5.5], [0, 1, 1, 0]), 0 * t], -1)}, note="The last pose is a hand in the air in the middle of a word; hold it, or go on to TableFreeze, which starts there. Still from 5.6 s.")
END = {}


def freeze(t):
    """Nothing but the head, turning at one speed as a machine would, past where a neck stops."""
    return {}


clip("Mara", "TableFreeze", 4.0, None, None, kimodo=0.0, start="TableTalk", end="own", boxes=AT_TABLE, special="freeze", note="First frame is TableTalk's last. Dead still to 0.55 s; a 5 mm drop of hands and chest over two frames; still to 1.25 s; then the head alone turns left at 34 degrees a second, 88 degrees past where it was, with a hitch at 2.5 s; stops dead at 3.85 s. No breathing: turn off additive idles.")

# ================================================================ Lily, 27, 1.72 m: she leans over her drawing with her feet flat
LS = dict(hips=(0, -4.0, -33.2), hips_r=(0, -2, 0), bend=(0, 24, 0), look=(-4, 46, 5), foot_l=(10, 40, 0), foot_r=(-11, 27, 0), foot_l_r=(4, 0, 0, 0), foot_r_r=(-4, 14, 0, 0), knee_l=(.12, 1, .6), knee_r=(-.12, 1, .6),
          hand_r=(-7, 41, 79.0), fing_r=(.62, .62, -.42), palm_r=(.45, -.15, -.85), pole_r=(-1, -.3, -.25), fist_r=(.52, .62, .42), hand_l=(12, 41, 75.0), fing_l=(-.72, .68, -.04), palm_l=(0, 0, -1), pole_l=(1, -.3, -.2), fist_l=(-.1, -.05, -.1), shrug_r=(5, 4), shrug_l=(6, 4))


def scribble(t, L=8.0):
    """Short quick strokes in bursts, with pauses to look at what she has made. Whole rounds, so it loops."""
    on = np.clip(np.interp(t, [0, .15, 1.7, 1.95, 2.35, 2.6, 4.3, 4.6, 5.3, 5.5, 7.6, 7.9, L], [0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0]), 0, 1); f = 2 * np.pi * np.round(2.75 * L) / L * t; g = 2 * np.pi * np.round(1.1 * L) / L * t
    x = np.interp(t, [0, 1.7, 2.4, 4.3, 5.4, 7.6, L], [0, 3.6, -1.6, 2.6, -2.2, 1.6, 0]); y = np.interp(t, [0, 1.7, 2.4, 4.3, 5.4, 7.6, L], [0, .4, 2.6, 2.2, -1.2, -1.6, 0])
    return {"hand_r": np.stack([x + on * .85 * np.sin(f), y + on * (1.0 * np.sin(f + .9) + .4 * np.sin(g)), (1 - on) * 1.3], -1), "fing_r": np.stack([on * .05 * np.sin(f), on * .06 * np.cos(f), 0 * t], -1), "look": np.stack([.8 * x * .5, -.6 * y, 0 * t], -1),
            "bend": np.stack([.25 * x, -.4 * np.sin(2 * np.pi * 3 * t / L), 0 * t], -1), "foot_r_r": np.stack([0 * t, 3 * np.sin(2 * np.pi * 10 * t / L) * np.interp(t, [0, .6, 3.0, 3.6, L], [0, 1, 1, 0, 0]), 0 * t, 0 * t], -1)}


clip("Lily", "TableDraw", 8.0, [0, 2, 4, 6, 8], merge(hold(LS), ONE, dict(look=[(0, LS["look"]), (1.9, (-2, 48, 8)), (2.6, (-5, 51, 9)), (4.4, (-4, 49, 3)), (4.9, (-3, 42, -7)), (5.5, (-5, 47, -4)), (7.0, (-6, 51, 4)), (8, LS["look"])], bend=[(0, LS["bend"]), (2.4, (2, 27, 2)), (4.8, (0, 20, -3)), (6.4, (-1, 25, 0)), (8, LS["bend"])], hips=[(0, LS["hips"]), (3.4, (.8, -3.8, -33.2)), (6, (-.6, -4.2, -33.3)), (8, LS["hips"])])),
     loop=True, pin=dict(l=[(0, 1)], r=[(0, 1)]), start="self", end="self", boxes=AT_TABLE, kimodo=.5, extra=scribble, note="Pencil in the right hand; paper centre 45 cm in front of the middle of the seat.")
clip("Lily", "TableLookUp", 2.6, [0, .5, 1.2, 1.9, 2.6], merge(hold(LS), ONE, dict(
     look=[(0, LS["look"]), (.10, LS["look"]), (.42, (22, 2, -2)), (.62, (27, -12, -5)), (1.0, (26, -9, 4)), (1.35, (27, -12, 7)), (1.7, (25, -8, 4)), (1.9, (22, -4, 0)), (2.3, (-2, 44, 4)), (2.6, LS["look"])], bend=[(0, LS["bend"]), (.14, (0, 25, 0)), (.58, (9, 7, -2)), (1.0, (9, 9, 1)), (1.4, (10, 6, 3)), (1.85, (8, 9, 0)), (2.4, (0, 24, 0)), (2.6, LS["bend"])],
     hips=[(0, LS["hips"]), (.6, (0, -5, -32.6)), (1.8, (0, -5, -32.6)), (2.5, LS["hips"])], hips_r=[(0, LS["hips_r"]), (.6, (2, -3, 0)), (1.8, (2, -3, 0)), (2.5, LS["hips_r"])],
     hand_r=[(0, LS["hand_r"]), (.2, LS["hand_r"]), (.6, (-9, 38, 82)), (1.15, (-11, 39, 87)), (1.45, (-9, 38, 83)), (1.9, (-8, 39, 81)), (2.3, LS["hand_r"]), (2.6, LS["hand_r"])], fing_r=[(0, LS["fing_r"]), (.2, LS["fing_r"]), (.7, (.5, .75, .1)), (1.8, (.5, .75, .05)), (2.3, LS["fing_r"])], shrug_r=[(0, LS["shrug_r"]), (.6, (1, 2)), (1.2, (6, 2)), (1.5, (1, 2)), (2.4, LS["shrug_r"])], shrug_l=[(0, LS["shrug_l"]), (.6, (1, 2)), (1.2, (6, 2)), (1.5, (1, 2)), (2.4, LS["shrug_l"])])),
     pin=dict(l=[(0, 1)], r=[(0, 1), (.2, 1), (.5, .8), (2.0, .8), (2.3, 1)]), start="TableDraw", end="TableDraw", boxes=AT_TABLE, kimodo=.8, note="Looks up to her left at somebody standing. Speaks from 0.55 to 1.9 s.")
clip("Lily", "UnderTablePoint", 3.2, [0, .7, 1.2, 2.1, 2.6, 3.2], merge(hold(LS), ONE, dict(
     hips=[(0, LS["hips"]), (.25, (-1, -4.5, -32.7)), (.9, (3, -6, -33.3)), (2.1, (3, -6, -33.3)), (2.8, (0, -4.4, -33.0)), (3.2, LS["hips"])], hips_r=[(0, LS["hips_r"]), (.25, (0, -4, 3)), (.9, (2, 12, -15)), (2.1, (2, 13, -16)), (2.8, (1, -4, 1)), (3.2, LS["hips_r"])],
     bend=[(0, LS["bend"]), (.25, (0, 17, 2)), (.95, (0, 9, -40)), (1.4, (0, 10, -42)), (2.05, (0, 9, -41)), (2.75, (0, 21, 2)), (3.2, LS["bend"])], look=[(0, LS["look"]), (.22, (18, 40, -6)), (.95, (0, 16, -50)), (1.35, (-6, 14, -55)), (1.75, (4, 18, -52)), (2.1, (0, 16, -49)), (2.65, (10, 28, 0)), (3.2, LS["look"])],
     hand_r=[(0, LS["hand_r"]), (.2, LS["hand_r"]), (.5, (-1, 32, 80)), (.75, (3, 31, 75.4)), (2.2, (3, 31, 75.4)), (2.6, (-3, 36, 80)), (2.95, LS["hand_r"]), (3.2, LS["hand_r"])], fing_r=[(0, LS["fing_r"]), (.2, LS["fing_r"]), (.7, (.3, .95, -.05)), (2.2, (.3, .95, -.05)), (2.95, LS["fing_r"])], palm_r=[(0, LS["palm_r"]), (.2, LS["palm_r"]), (.7, (.05, 0, -1)), (2.2, (.05, 0, -1)), (2.95, LS["palm_r"])],
     hand_l=[(0, LS["hand_l"]), (.18, LS["hand_l"]), (.5, (36, 20, 78)), (.75, (45, 18, 60)), (1.0, (44, 26, 46)), (1.25, (40, 37, 38)), (1.5, (40, 34, 41)), (1.75, (39, 38, 37)), (2.05, (42, 32, 42)), (2.4, (42, 18, 62)), (2.65, (35, 21, 79)), (2.95, LS["hand_l"]), (3.2, LS["hand_l"])], fing_l=[(0, LS["fing_l"]), (.18, LS["fing_l"]), (.6, (.1, .8, -.5)), (1.1, (-.2, .85, -.5)), (2.05, (-.2, .85, -.5)), (2.5, (-.2, .9, .1)), (2.95, LS["fing_l"])], palm_l=[(0, LS["palm_l"]), (.18, LS["palm_l"]), (.7, (-.9, 0, -.3)), (2.1, (-.8, -.2, -.5)), (2.95, LS["palm_l"])],
     fist_l=[(0, LS["fist_l"]), (.6, (.5, .5, 0)), (1.0, (.85, .8, -.15)), (2.1, (.85, .8, -.15)), (2.6, (.1, .1, 0)), (3.0, LS["fist_l"])], pole_l=[(0, LS["pole_l"]), (.6, (1, -.6, .2)), (1.1, (.9, -.8, .3)), (2.1, (.9, -.8, .3)), (2.9, LS["pole_l"])], shrug_l=[(0, LS["shrug_l"]), (1, (2, 10)), (2.1, (2, 10)), (2.9, LS["shrug_l"])],
     foot_r_r=[(0, LS["foot_r_r"]), (.9, (-4, 26, 0, 0)), (2.1, (-4, 26, 0, 0)), (2.9, LS["foot_r_r"])])),
     pin=dict(l=[(0, 1), (.2, 1), (.5, .7), (1.0, .9), (2.1, .9), (2.5, .7), (2.9, 1)], r=[(0, 1)]), start="TableDraw", end="TableDraw", boxes=AT_TABLE, kimodo=.8, note="Leans out to her left past the table edge, right hand holding the edge, and points at the floor under the table with her left hand.")
FEAR = dict(hips=(0, -8, -33.2), hips_r=(-4, -15, 2), bend=(-5, 8, 4), look=(12, 8, 6))


def giggle(t):
    """Laughter lives in the belly and shoulders: five shakes a second that run out of breath."""
    a = np.interp(t, [0, .12, .5, .9, 1.1, 1.5, 1.72, 4.0], [0, 1, 1, .35, 1, .6, 0, 0]); w = 2 * np.pi * 4.8 * t; s = a * np.maximum(np.sin(w), -.4)
    return {"bend": np.stack([0 * t, 2.1 * s, .5 * s], -1), "shrug_l": np.stack([3.2 * s, 0 * t], -1), "shrug_r": np.stack([3.2 * s, 0 * t], -1), "look": np.stack([0 * t, -1.8 * s, 0 * t], -1), "hips": np.stack([0 * t, 0 * t, .18 * s], -1)}


clip("Lily", "LaughThenFear", 4.0, [0, .55, 1.2, 1.75, 2.4, 3.2, 4.0], merge(hold(LS), ONE, dict(
     look=[(0, (10, 8, 0)), (.35, (13, -13, -7)), (.8, (12, -9, -8)), (1.15, (9, 12, -3)), (1.5, (12, 3, 3)), (1.72, (12, 4, 4)), (2.35, (12, 4, 4)), (3.3, FEAR["look"]), (4, (12, 9, 6))], bend=[(0, (2, 12, 0)), (.35, (3, 2, -2)), (.8, (3, 5, -3)), (1.2, (0, 22, 0)), (1.55, (2, 14, 2)), (1.75, (2, 13, 2)), (2.35, (2, 13, 2)), (3.3, FEAR["bend"]), (4, (-5.5, 7, 4))],
     hips=[(0, (0, -5, -32.9)), (1.75, (0, -5, -32.9)), (2.4, (0, -5, -32.9)), (3.3, FEAR["hips"]), (4, (0, -8.5, -33.2))], hips_r=[(0, (0, -5, 0)), (.4, (0, -10, 0)), (1.2, (0, -3, 0)), (1.75, (0, -5, 0)), (2.4, (0, -5, 0)), (3.3, FEAR["hips_r"]), (4, (-4, -16, 2))],
     hand_r=[(0, (-10, 40, 76)), (.3, (-9, 33, 86)), (.75, (-7, 31, 88)), (1.2, (-10, 38, 78)), (1.5, (-11, 39, 74.8)), (2.3, (-11, 39, 74.8)), (2.9, (-9, 26, 81)), (3.5, (-5, 15.5, 85)), (4, (-5, 14.5, 85.5))], hand_l=[(0, (11, 35, 75)), (2.35, (11, 35, 75)), (3.0, (10, 27, 80)), (3.6, (5, 17, 81)), (4, (5, 16, 81.5))], fing_r=[(0, (.75, .65, -.05)), (.4, (.7, .4, .6)), (.8, (.7, .4, .6)), (1.4, (.75, .65, -.05)), (2.3, (.75, .65, -.05)), (3.4, (.85, .05, .5)), (4, (.85, .05, .5))], palm_r=[(0, (.05, 0, -1)), (.4, (.4, -.8, -.1)), (.8, (.4, -.8, -.1)), (1.4, (.05, 0, -1)), (2.3, (.05, 0, -1)), (3.4, (.1, -1, -.1)), (4, (.1, -1, -.1))],
     fing_l=[(0, LS["fing_l"]), (2.35, LS["fing_l"]), (3.5, (-.85, .1, .45)), (4, (-.85, .1, .45))], palm_l=[(0, (0, 0, -1)), (2.35, (0, 0, -1)), (3.5, (-.1, -1, -.1)), (4, (-.1, -1, -.1))], fist_r=[(0, (0, .1, 0)), (1.7, (0, .1, 0)), (2.3, (.1, .15, .1)), (3.5, (.6, .45, .55)), (4, (.65, .5, .6))], fist_l=[(0, (-.05, 0, -.05)), (2.35, (-.05, 0, -.05)), (3.5, (.55, .45, .5)), (4, (.6, .5, .55))],
     pole_r=[(0, LS["pole_r"]), (2.3, LS["pole_r"]), (3.5, (-.7, -.3, -1))], pole_l=[(0, LS["pole_l"]), (2.35, LS["pole_l"]), (3.5, (.7, -.3, -1))], shrug_r=[(0, (2, 2)), (1.7, (2, 2)), (2.1, (4, 3)), (3.4, (14, 9)), (4, (15, 9))], shrug_l=[(0, (2, 2)), (1.7, (2, 2)), (2.1, (4, 3)), (3.4, (14, 9)), (4, (15, 9))],
     foot_r=[(0, LS["foot_r"]), (2.5, LS["foot_r"]), (2.9, (-7, 15, 2)), (3.3, (-6, 9, 0)), (4, (-6, 9, 0))], foot_r_r=[(0, LS["foot_r_r"]), (2.5, LS["foot_r_r"]), (3.3, (-4, 34, 0, 0)), (4, (-4, 34, 0, 0))], foot_l=[(0, LS["foot_l"]), (2.7, LS["foot_l"]), (3.1, (7, 18, 2)), (3.5, (5, 12, 0)), (4, (5, 12, 0))], foot_l_r=[(0, LS["foot_l_r"]), (2.7, LS["foot_l_r"]), (3.5, (4, 30, 0, 0)), (4, (4, 30, 0, 0))])),
     pin=dict(l=[(0, 1), (2.35, 1), (2.8, .8), (3.5, 1)], r=[(0, 1), (.1, .9), (1.2, .9), (1.5, 1), (2.3, 1), (2.8, .8), (3.5, 1)]), start="own", end="own", boxes=AT_TABLE, kimodo=.8, extra=giggle, note="Laughs to 1.7 s, stops in the middle of it, does not move or blink until 2.35 s, then draws back with her eyes fixed where they were. The last pose can be held.")

# ================================================================ dinner: the three of them at the table, seat to seat the same table
FLAT = dict(fing_l=(-.62, .78, -.02), palm_l=(0, 0, -1), pole_l=(.42, -.6, -1), fist_l=(-.05, 0, -.05), fing_r=(.62, .78, -.02), palm_r=(0, 0, -1), pole_r=(-.42, -.6, -1), fist_r=(-.05, 0, -.05))
SPOONY = dict(fing_r=(.50, .70, -.50), palm_r=(.35, -.35, -.87), pole_r=(-.42, -.6, -1), fist_r=(.55, .6, .42))     # a spoon between finger and thumb
ET = {k: v for k, v in SIT.items() if v is not None} | FLAT | dict(hips_r=(6, -9, 0), bend=(0, 14, 0), look=(0, 8, 0), hand_l=(15, 3, 75.4), hand_r=(-14, 4, 78.0)) | SPOONY
MT = MS | FLAT | dict(look=(0, 8, 0), hand_l=(15, 38, 75.4), hand_r=(-13, 39, 78.0)) | SPOONY
LT = LS | FLAT | dict(look=(0, 8, 0), bend=(0, 14, 0), hand_l=(14, 38, 75.4), hand_r=(-13, 39, 78.0), shrug_r=(1, 2), shrug_l=(1, 2)) | SPOONY
DIN = {"Elias": (ET, EC, ECH + [(0, 69 + EC, 73.5, 136, 80, 3)], dict(chair=(0, EC))), "Mara": (MT, 0, AT_TABLE, {}), "Lily": (LT, 0, AT_TABLE, {})}
MOUTH = {"Elias": (0, EC + 22, 117), "Mara": (0, 20, 110), "Lily": (0, 20, 108)}


def breathing(T, n, a=.9):
    return lambda t: {"bend": np.stack([0 * t, -a * np.sin(2 * np.pi * n * t / T), 0 * t], -1), "shrug_l": np.stack([a * .8 * np.sin(2 * np.pi * n * t / T), 0 * t], -1), "shrug_r": np.stack([a * .8 * np.sin(2 * np.pi * n * t / T), 0 * t], -1)}


for who, (B, y0, boxes, more) in DIN.items():
    m = MOUTH[who]; sx = {"Elias": 1, "Mara": .9, "Lily": 1.1}[who]; G = dict(boxes=boxes, **more); both = dict(l=[(0, 1)], r=[(0, 1)])
    clip(who, "DinnerListen", 6.0, [0, 2, 4, 6], merge(hold(B), ONE, dict(look=[(0, B["look"]), (1.4, (2, 6, 1)), (2.1, (1, 10, 1)), (2.6, (1, 6, 0)), (4.4, (-2, 7, -2)), (6, B["look"])], bend=[(0, B["bend"]), (3.2, (B["bend"][0] + 1.5, B["bend"][1] - 3, 1)), (6, B["bend"])],
         hand_r=[(0, B["hand_r"]), (2.4, (-15 * sx, y0 + 40, 78.6)), (4.6, (-12 * sx, y0 + 38.5, 78.0)), (6, B["hand_r"])])), loop=True, pin=both, start="self", end="self", kimodo=.6, extra=breathing(6, 2), note="Forearms on the table, spoon in the right hand.", **G)
    up = (m[0] - 8.5, m[1] + 10, m[2] - 1.5)
    clip(who, "DinnerEat", 5.2, [0, .8, 1.9, 3.0, 5.2], merge(hold(B), ONE, dict(
         hand_r=[(0, B["hand_r"]), (.35, (-8, y0 + 38, 87)), (.65, (-5, y0 + 39, 83.5)), (.95, (-4, y0 + 44, 83)), (1.2, (-6, y0 + 40, 89)), (1.8, up), (2.15, up), (2.5, (-9, y0 + 33, 98)), (3.1, B["hand_r"]), (5.2, B["hand_r"])],
         fing_r=[(0, B["fing_r"]), (.4, (.55, .45, -.7)), (1.2, (.6, .55, -.45)), (1.8, (.90, -.35, .12)), (2.15, (.90, -.35, .12)), (3.1, B["fing_r"])], palm_r=[(0, B["palm_r"]), (1.2, (.35, -.45, -.8)), (1.8, (.0, -.55, -.83)), (2.15, (.0, -.55, -.83)), (3.1, B["palm_r"])], pole_r=[(0, B["pole_r"]), (1.8, (-.7, -.2, -.9)), (2.2, (-.7, -.2, -.9)), (3.1, B["pole_r"])],
         bend=[(0, B["bend"]), (.8, (0, B["bend"][1] + 5, 0)), (1.8, (-1, B["bend"][1] + 11, 0)), (2.2, (-1, B["bend"][1] + 10, 0)), (3.2, B["bend"]), (5.2, B["bend"])], look=[(0, B["look"]), (.35, (-3, 34, 0)), (1.1, (-3, 30, 0)), (1.8, (0, 15, 0)), (2.15, (0, 13, 0)), (2.9, (1, 9, 0)), (3.8, (0, 12, 1)), (5.2, B["look"])])),
         pin=dict(l=[(0, 1)], r=[(0, 1), (1.0, 1), (1.4, .8), (3.1, 1)]), start="DinnerListen", end="DinnerListen", kimodo=.7, extra=breathing(5.2, 2, .6), note="One spoon of stew.", **G)
    g = {"Elias": [(.5, (-17, y0 + 38, 84)), (1.0, (-19, y0 + 41, 88)), (1.7, (-15, y0 + 39, 83)), (2.4, (-18, y0 + 40, 86))], "Mara": [(.45, (-15, y0 + 37, 93)), (.95, (-21, y0 + 40, 97)), (1.5, (-13, y0 + 37, 90)), (2.1, (-20, y0 + 39, 96)), (2.7, (-14, y0 + 38, 88))], "Lily": [(.4, (-14, y0 + 36, 94)), (.8, (-9, y0 + 36, 90)), (1.3, (-19, y0 + 37, 99)), (2.0, (-12, y0 + 37, 91)), (2.6, (-17, y0 + 38, 94))]}[who]
    clip(who, "DinnerTalk", 3.6, [0, 1.0, 2.0, 3.6], merge(hold(B), ONE, dict(hand_r=[(0, B["hand_r"])] + g + [(3.2, B["hand_r"]), (3.6, B["hand_r"])], fing_r=[(0, B["fing_r"]), (.6, (.35, .85, -.1)), (2.4, (.4, .85, -.05)), (3.2, B["fing_r"])], palm_r=[(0, B["palm_r"]), (.6, (.75, -.45, -.4)), (2.4, (.75, -.4, -.35)), (3.2, B["palm_r"])],
         hand_l=[(0, B["hand_l"]), (.7, B["hand_l"]), (1.2, (17 * sx, y0 + 39, 82)), (1.9, (15 * sx, y0 + 38, 77)), (2.5, B["hand_l"]), (3.6, B["hand_l"])], bend=[(0, B["bend"]), (.7, (1, B["bend"][1] - 4, 1)), (1.8, (-2, B["bend"][1] + 2, 0)), (3.4, B["bend"])], look=[(0, B["look"]), (.5, (2, 2, 2)), (1.1, (-1, 8, -2)), (1.8, (1, 3, 1)), (2.6, (0, 8, 0)), (3.6, B["look"])])),
         pin=dict(l=[(0, 1), (.7, 1), (1.1, .7), (2.5, 1)], r=[(0, 1), (.4, .7), (3.2, 1)]), start="DinnerListen", end="DinnerListen", kimodo=.8, extra=breathing(3.6, 1, .6), note="Says something with the spoon still in hand.", **G)

# ---- Lily hands over her sketchbook; he takes it and looks
OPEN = dict(fing_r=(.35, .9, .1), palm_r=(.1, -.2, .97), fist_r=(.35, .55, .3))                # from below, the thumb on top
clip("Lily", "PassBook", 3.0, [0, .7, 1.5, 3.0], merge(hold(LT), ONE, dict(hand_r=[(0, LT["hand_r"]), (.2, (-22, 26, 84)), (.48, (-29, 10, 62)), (.7, (-30, 9, 56)), (1.1, (-35, 22, 88)), (1.55, (-46, 36, 94)), (2.1, (-46, 36, 94)), (2.6, (-22, 38, 84)), (3.0, LT["hand_r"])],
     fing_r=[(0, LT["fing_r"]), (.5, (.2, .95, -.1)), (1.5, (-.65, .75, .1)), (2.1, (-.65, .75, .1)), (3.0, LT["fing_r"])], palm_r=[(0, LT["palm_r"]), (.5, OPEN["palm_r"]), (2.1, OPEN["palm_r"]), (3.0, LT["palm_r"])], fist_r=[(0, LT["fist_r"]), (.45, (0, 0, 0)), (.7, OPEN["fist_r"]), (2.0, OPEN["fist_r"]), (2.2, (0, 0, 0)), (3.0, LT["fist_r"])],
     bend=[(0, LT["bend"]), (.6, (0, 19, 0)), (1.5, (-14, 17, -4)), (2.1, (-13, 15, -4)), (3.0, LT["bend"])], look=[(0, LT["look"]), (.5, (-28, 34, 0)), (1.2, (-30, 10, 2)), (2.2, (-34, 4, 4)), (3.0, (-20, 6, 2))])),
     pin=dict(l=[(0, 1)], r=[(0, 1), (3, 1)]), start="DinnerListen", end="own", kimodo=.5, boxes=AT_TABLE, note="It stands beside her chair. The book is in her hand from .7 to 2.0 s; Elias has it from 1.7.")
LOOKB = ET | dict(hand_l=(13, EC + 36, 86), hand_r=(-13, EC + 36, 85), fing_l=(-.5, .75, .42), fing_r=(.5, .75, .42), palm_l=(-.45, -.65, .6), palm_r=(.45, -.65, .6), pole_l=(1, -.6, -.6), pole_r=(-1, -.6, -.6), fist_l=(.4, .5, .3), fist_r=(.4, .5, .3), look=(0, 40, 0), bend=(0, 18, 0))
EB = dict(boxes=DIN["Elias"][2], chair=(0, EC))
clip("Elias", "LookBook", 6.0, [0, 2, 4, 6], merge(hold(LOOKB), ONE, dict(look=[(0, (0, 40, 0)), (1.5, (3, 41, 1)), (3.2, (-3, 43, -2)), (6, (0, 40, 0))])), loop=True, pin=dict(l=[(0, 1)], r=[(0, 1)]), start="self", end="self", kimodo=.4, extra=breathing(6, 2, .7), note="The sketchbook in both hands above the table.", **EB)
clip("Elias", "TakeBook", 2.2, [0, .8, 2.2], merge(through(ET, LOOKB, 2.2), ONE, dict(hand_l=[(0, ET["hand_l"]), (.5, (30, EC + 42, 88)), (.8, (38, EC + 44, 91)), (1.0, (38, EC + 44, 91)), (1.6, (18, EC + 38, 88)), (2.2, LOOKB["hand_l"])], fing_l=[(0, ET["fing_l"]), (.6, (-.2, .95, .1)), (1.0, (-.2, .95, .1)), (2.2, LOOKB["fing_l"])], palm_l=[(0, ET["palm_l"]), (.6, (-.2, -.2, .95)), (1.0, (-.2, -.2, .95)), (2.2, LOOKB["palm_l"])],
     hand_r=[(0, ET["hand_r"]), (.9, ET["hand_r"]), (1.7, (-12, EC + 37, 84)), (2.2, LOOKB["hand_r"])], look=[(0, ET["look"]), (.5, (26, 18, 0)), (1.0, (22, 26, 0)), (1.7, (4, 38, 0)), (2.2, (0, 40, 0))], bend=[(0, ET["bend"]), (.8, (10, 16, 3)), (1.6, (2, 18, 0)), (2.2, LOOKB["bend"])])),
     pin=dict(l=[(0, 1)], r=[(0, 1)]), start="DinnerListen", end="LookBook", kimodo=.5, note="His left hand has it from .85 s.", **EB)

# ---- nine o'clock: his own hand takes the knife
KN = (-19, EC + 41, 76.5); HIGH = (-13, EC + 37, 99); WRIST = (-7, EC + 36, 93)
GRAB = dict(fing_r=(.55, .75, -.2), palm_r=(.1, -.1, -.99), fist_r=(.95, .85, .9))
FIGHT = ET | dict(hand_r=HIGH, fing_r=(.75, .35, .45), palm_r=(.45, -.75, -.1), fist_r=(1, .9, 1), pole_r=(-1, -.3, -.6), hand_l=WRIST, fing_l=(-.85, .1, .5), palm_l=(-.3, .4, -.85), fist_l=(.8, .7, .8), pole_l=(.9, -.4, -.8), look=(-10, 24, -6), bend=(4, 9, 3), shrug_r=(8, 4), shrug_l=(6, 4))
clip("Elias", "KnifeTake", 1.3, [0, .35, 1.3], merge(through(ET, FIGHT, 1.3), ONE, dict(hand_r=[(0, ET["hand_r"]), (.18, (-17, EC + 40, 81)), (.32, KN), (.5, KN), (.85, (-16, EC + 38, 97)), (1.3, HIGH)], fing_r=[(0, ET["fing_r"]), (.3, GRAB["fing_r"]), (.5, GRAB["fing_r"]), (1.1, FIGHT["fing_r"])], palm_r=[(0, ET["palm_r"]), (.3, GRAB["palm_r"]), (.5, GRAB["palm_r"]), (1.1, FIGHT["palm_r"])], fist_r=[(0, ET["fist_r"]), (.15, (-.1, -.1, -.2)), (.34, (.2, .2, .1)), (.46, (.95, .85, .9)), (1.3, (1, .9, 1))],
     hand_l=[(0, ET["hand_l"]), (.62, ET["hand_l"]), (1.0, (2, EC + 34, 93)), (1.2, WRIST), (1.3, WRIST)], look=[(0, ET["look"]), (.12, (4, -4, 6)), (.4, (-16, 34, 0)), (.9, (-12, 24, -4)), (1.3, FIGHT["look"])], bend=[(0, ET["bend"]), (.14, (0, 4, 3)), (.45, (-3, 17, 0)), (.9, (4, 8, 3)), (1.3, FIGHT["bend"])])),
     pin=dict(l=[(0, 1)], r=[(0, 1)]), start="DinnerListen", end="KnifeFight", kimodo=.3, soft=.7, note="The knife is in his hand from .42 s. His left hand is on his own wrist at 1.2 s.", **EB)


def tremble(t, T=2.4):
    """Two muscles that want opposite things: a fast shake on a slow push and pull. Whole rounds, so it loops."""
    w = 2 * np.pi * t / T; a = .75 + .25 * np.sin(2 * w); s = lambda n, p: np.sin(n * w + p)
    d = np.stack([.7 * a * s(19, 0) + 1.6 * s(1, .5), .6 * a * s(23, 1) + 1.1 * s(2, 0), .8 * a * s(21, 2) + 1.8 * s(1, 2)], -1)
    return {"hand_r": d, "hand_l": d, "look": np.stack([1.5 * s(2, 0), 1.2 * s(17, 1) * .4, 1.5 * s(1, 1)], -1), "bend": np.stack([1.0 * s(1, 0), .8 * s(2, 1) + .25 * s(19, 0), .8 * s(1, 2)], -1), "shrug_r": np.stack([.8 * s(21, 0), 0 * t], -1)}


clip("Elias", "KnifeFight", 2.4, [0, 1.2, 2.4], merge(hold(FIGHT), ONE), loop=True, pin=dict(l=[(0, 1)], r=[(0, 1)]), start="self", end="self", kimodo=0.0, soft=.3, extra=tremble, note="Holds his own right wrist with his left hand.", **EB)
clip("Elias", "KnifeDrop", 1.6, [0, .5, 1.6], merge(through(FIGHT, ET, 1.6), ONE, dict(fist_r=[(0, (1, .9, 1)), (.22, (.8, .5, .8)), (.36, (-.1, -.1, -.2)), (1.6, (-.1, 0, -.1))], hand_r=[(0, HIGH), (.3, (-14, EC + 38, 97)), (.6, (-12, EC + 36, 92)), (1.2, (-12, EC + 38, 77)), (1.6, (-12, EC + 38, 75.6))], fing_r=[(0, FIGHT["fing_r"]), (.4, (.7, .6, .1)), (1.2, (.85, .5, -.02))], palm_r=[(0, FIGHT["palm_r"]), (.4, (.4, -.6, -.5)), (1.2, (0, 0, -1))],
     hand_l=[(0, WRIST), (.5, (-5, EC + 35, 87)), (1.2, (-3, EC + 37, 78)), (1.6, (-3, EC + 37, 78))], look=[(0, FIGHT["look"]), (.5, (-12, 32, 0)), (1.0, (0, 6, 0)), (1.6, (0, 2, 0))], bend=[(0, FIGHT["bend"]), (.5, (0, 20, 0)), (1.6, (0, 13, 0))])),
     pin=dict(l=[(0, 1)], r=[(0, 1)]), start="KnifeFight", end="own", kimodo=.2, soft=.8, note="Lets go at .34 s, then looks up at her.", **EB)

# ---- the necklace: at the window, at the front, and when he wakes up
CHEST = (-2.5, 13.5, 130)
clip("Elias", "WindowNecklace", 4.0, [0, 1.3, 4], merge(hold(WIN), dict(look_w=[(0, 1)], hand_r_w=[(0, 0), (.15, 1), (4, 1)], hand_r=[(0, I), (.6, (-22, 20, 106)), (1.2, (-4, 16, 131)), (1.5, CHEST), (2.6, (-2, 13.8, 129.4)), (4, CHEST)], fing_r=[(0, I), (.7, (.5, .6, .5)), (1.3, (.75, -.05, .55)), (4, (.75, -.05, .55))], palm_r=[(0, I), (.7, (.5, -.5, .2)), (1.3, (.25, -.95, -.1)), (4, (.25, -.95, -.1))],
     pole_r=[(0, I), (1.3, (-.8, -.1, -.8)), (4, (-.8, -.1, -.8))], fist_r=[(0, I), (1.0, (.15, .1, .1)), (1.6, (.85, .75, .7)), (4, (.85, .75, .7))], look=[(0, (7, 3, 0)), (1.2, (4, 5, 0)), (2.2, (1, 12, 0)), (3.4, (0, 15, 1)), (4, (0, 14, 1))])),
     start="WindowStand", end="own", boxes=SILL, kimodo=.4, note="His right hand closes round the locket under his shirt at 1.5 s and stays.")
LOC = (-1.5, EC + 33, 104)
LK = {k: v for k, v in SIT.items() if v is not None} | dict(bend=(0, 27, 0), hips_r=(8, -6, 0), look=(0, 47, 0), hand_l=(5.5, EC + 33, 101), fing_l=(-.55, .6, .5), palm_l=(-.15, -.45, .88), fist_l=(.45, .4, .35), pole_l=(1, -.5, -.9), hand_r=(-6.5, EC + 33, 103), fing_r=(.62, .55, .3), palm_r=(.55, -.5, -.1), fist_r=(.5, .55, .35), pole_r=(-1, -.5, -.9))
BED = dict(boxes=[(0, EC - 10, 43, 190, 70, 4)], chair=(0, EC))
clip("Elias", "LocketSit", 7.0, [0, 2, 4.6, 7], merge(hold(LK), ONE, dict(hand_r=[(0, LK["hand_r"]), (3.6, (-6.2, EC + 33, 102.6)), (4.3, (-4.5, EC + 33, 103.5)), (4.8, (-3.5, EC + 31, 103)), (5.6, (-2, EC + 25, 108)), (7, (-2, EC + 24, 108))], hand_l=[(0, LK["hand_l"]), (4.8, LK["hand_l"]), (5.6, (2, EC + 25.5, 106)), (7, (2, EC + 24.5, 106))], fist_r=[(0, LK["fist_r"]), (4.2, LK["fist_r"]), (4.8, (.85, .8, .8)), (7, (.85, .8, .8))], fist_l=[(0, LK["fist_l"]), (4.8, LK["fist_l"]), (5.6, (.8, .7, .7)), (7, (.8, .7, .7))],
     look=[(0, LK["look"]), (2, (1, 49, 1)), (4.4, (0, 47, 0)), (5.4, (0, 36, 0)), (7, (2, 30, 0))], bend=[(0, LK["bend"]), (3, (0, 29, 1)), (5.4, (0, 23, 0)), (7, (0, 22, 0))])), pin=dict(l=[(0, 1)], r=[(0, 1)]), start="own", end="own", kimodo=.4, extra=breathing(7, 2, .9), note="The open locket lies on the fingers of his left hand; he closes it at 4.7 s and holds it to his chest.", **BED)
WK = {k: v for k, v in SIT.items() if v is not None} | dict(bend=(0, 36, 0), hips_r=(6, 2, 0), look=(0, 50, 0), hand_l=(6, EC + 41, 74), fing_l=(-.75, .4, -.5), palm_l=(-.5, -.6, -.4), fist_l=(.5, .4, .4), pole_l=(1, -.2, -.3), hand_r=(-5, EC + 42, 73), fing_r=(.7, .45, -.5), palm_r=(.5, -.6, .4), fist_r=(.8, .7, .7), pole_r=(-1, -.2, -.3), knee_l=(.35, 1, .6), knee_r=(-.35, 1, .6))
clip("Elias", "WakeSit", 5.0, [0, 1.6, 3.2, 5], merge(hold(WK), ONE, dict(look=[(0, WK["look"]), (1.7, (0, 48, 0)), (2.3, (24, 8, -2)), (3.4, (26, 4, 0)), (4.2, (10, 30, 0)), (5, (4, 44, 0))], bend=[(0, WK["bend"]), (1.7, (0, 37, 0)), (2.5, (4, 27, 0)), (4, (2, 30, 0)), (5, WK["bend"])])),
     pin=dict(l=[(0, 1)], r=[(0, 1)]), start="own", end="own", kimodo=.5, extra=breathing(5, 2, 1.5), note="Elbows on his knees, the locket in his right hand. Looks up to his left at somebody standing from 2 s to 3.6 s.", **BED)

# ---- the lever of the gate: pivot 62 cm in front of him, 115 up, 55 long; from 60 degrees up to 50 down
def lever(a): return (-6, 62 - 55 * np.cos(np.radians(a)) + 4, 115 + 50 * np.sin(np.radians(a)))
clip("Elias", "LeverPull", 2.4, [0, .6, 1.5, 2.4], dict(look_w=[(0, 0), (.3, 1), (2.4, 1)], hand_r_w=[(0, 1)], hand_l_w=[(0, 1)], hand_r=[(0, I), (.35, (-14, 22, 140)), (.6, lever(60)), (.85, lever(60)), (1.05, lever(38)), (1.22, lever(5)), (1.38, lever(-32)), (1.5, lever(-50)), (2.4, lever(-50))],
     hand_l=[(0, I), (.5, (14, 24, 128)), (.8, (2, 62 - 55 * .5 + 3, 151)), (.9, np.array(lever(60)) + (8, 0, -7)), (1.05, np.array(lever(38)) + (8, 0, -5)), (1.22, np.array(lever(5)) + (8, 0, -3)), (1.38, np.array(lever(-32)) + (8, 0, 2)), (1.5, np.array(lever(-50)) + (8, 0, 4)), (2.4, np.array(lever(-50)) + (8, 0, 4))],
     fing_r=[(0, I), (.6, (.75, .6, .2)), (1.5, (.8, .4, -.4)), (2.4, (.8, .4, -.4))], palm_r=[(0, I), (.6, (.1, .75, -.65)), (1.5, (.1, .1, -1)), (2.4, (.1, .1, -1))], fing_l=[(0, I), (.8, (-.75, .6, .2)), (1.5, (-.8, .4, -.4)), (2.4, (-.8, .4, -.4))], palm_l=[(0, I), (.8, (-.1, .75, -.65)), (1.5, (-.1, .1, -1)), (2.4, (-.1, .1, -1))],
     fist_r=[(0, I), (.5, (0, 0, 0)), (.66, (.8, .7, .8)), (2.4, (.8, .7, .8))], fist_l=[(0, I), (.75, (0, 0, 0)), (.9, (.8, .7, .8)), (2.4, (.8, .7, .8))], bend=[(0, I), (.6, (0, -3, 0)), (1.2, (0, 4, 0)), (1.5, (0, 20, 0)), (2.4, (0, 18, 0))], hips=[(0, I), (.6, (0, -7, -1)), (.9, (0, -13, -4)), (1.2, (0, -25, -13)), (1.5, (0, -22, -17)), (2.4, (0, -20, -15))], hips_r=[(0, I), (1.2, (0, 4, 0)), (1.5, (0, 14, 0)), (2.4, (0, 13, 0))],
     foot_r=[(0, I), (.15, I), (.35, (-15, -20, 5)), (.55, (-15, -32, 0)), (2.4, (-15, -32, 0))],
     look=[(0, (0, 4, 0)), (.5, (0, -10, 0)), (1.0, (0, 4, 0)), (1.6, (0, 34, 0)), (2.4, (0, 36, 0))]), pin=dict(r=[(0, 0), (.5, 1), (2.4, 1)], l=[(0, 0), (.8, 1), (2.4, 1)]), start="idle", end="own", kimodo=.5, soft=.9, note="Steps back and hangs his weight on it: level with him the handle comes within 11 cm of where he stood. The lever moves from .9 to 1.5 s.")

# ---- she knocks the spoon on the edge of the pot
clip("Mara", "CookKnock", 1.8, [0, .5, 1.2, 1.8], merge(hold(COOK), ONE, dict(hand_r=[(0, COOK["hand_r"]), (.16, (-9, 33, 127)), (.28, (-9, 32, 122.5)), (.42, (-9, 33, 127)), (.54, (-9, 32, 122.5)), (.70, (-9, 33, 127)), (.82, (-9, 32, 122.5)), (1.2, (-6, 36, 127)), (1.8, COOK["hand_r"])])),
     pin=dict(l=[(0, 1)], r=[(0, 1)]), start="CookLoop", end="CookLoop", boxes=HOB, kimodo=.2, soft=.5, note="The spoon hits the rim at .28, .54 and .82 s.")

# ---- she gets up from the table without using her hands
RISE = MS | FLAT | dict(hand_l=(21, 2, 62), hand_r=(-21, 2, 62), fing_l=(.05, .25, -.97), fing_r=(-.05, .25, -.97), palm_l=(-1, 0, -.1), palm_r=(1, 0, -.1), look=(0, 2, 0), bend=(0, 2, 0))
clip("Mara", "Rise", 2.4, [0, 1.1, 2.4], merge(through(MS | FLAT | dict(hand_l=(15, 38, 75.4), hand_r=(-13, 39, 77), look=(0, 6, 0)), RISE, 1.0), ONE, dict(hips=[(0, MS["hips"]), (.35, (MS["hips"][0], MS["hips"][1] + 2, MS["hips"][2])), (1.1, (0, 9, -22)), (1.9, (0, 5, -2)), (2.4, (0, 4, -1))], bend=[(0, (0, 10, 0)), (.5, (0, 34, 0)), (1.2, (0, 22, 0)), (2.0, (0, 1, 0))], look=[(0, (0, 4, 0)), (.5, (0, -26, 0)), (1.2, (0, -12, 0)), (2.0, (0, 8, 0))])),
     start="own", end="own", kimodo=.3, note="Her eyes stay on him the whole way up.")
