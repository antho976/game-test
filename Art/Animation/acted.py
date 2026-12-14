"""The finished acted moves: which try was kept, and what the hands hold. The takes come from acting.play (Saved/AnimFbx/acts/*.pkl).
    ~/tools/kimodo/venv-gpu/bin/python Art/Animation/acted.py [Name ...] [--look]     makes the clips; then import_anims.py in the editor"""
import os, pickle, sys
import numpy as np
import acting, clips, make, rig, takes, words
from rig import P, unit

DONE = {}


def done(who):
    def add(f): DONE[f"{who}/{f.__name__}"] = f; return f
    return add


def take(name, k): return pickle.load(open(f"{acting.OUT}/{name if "_" in name else "Elias_" + name}.pkl", "rb"))[k]
def V(l, f, u): return P(l, f, u)                    # a direction: left, ahead, up
SEAT = clips.merge(clips.hold({k: v for k, v in clips.SIT.items() if v is not None}), dict(look_w=[(0, 1)]))


STANCE = rig.turn(-25)                               # he stands with his right shoulder back: what he works on is there, and the game turns him so
def A(l, f, u): return STANCE @ P(l, f, u)           # a point or direction in front of his chest


def path(keys):
    """A point that moves: [(second, P(...))]."""
    from scipy.interpolate import PchipInterpolator
    if len({k[0] for k in keys}) == 1: return lambda t, *_: np.array(keys[0][1])
    T = [k[0] for k in keys]; f = PchipInterpolator(T, np.array([k[1] for k in keys])); return lambda t, *_: f(np.clip(t, T[0], T[-1]))


def locket_in(r, fist):
    """Where the open locket lies in his left hand: the same sum as AGTScene::TickHands."""
    d = acting.in_hand(r, "l", fist); n = unit(np.cross(d["middle_03"] - d["middle_01"], d["index_01"] - d["pinky_01"])); n = n if np.dot(n, d["thumb_03"] - d["index_01"]) > 0 else -n
    return d["middle_03"] * .6 + d["index_03"] * .4 + n * 2.3


@done("Elias")
def LocketSit(r):
    """He has it open in his left hand, strokes it with a finger, shuts it at 4.6 and closes both hands round it."""
    fl = [(0, (.16, .12, .10)), (4.7, (.18, .15, .12)), (5.5, (.62, .5, .55)), (7, (.62, .5, .55))]; shut = acting.keyed(fl, np.arange(211) / 30, 1.5)
    left = path([(0, P(3, 19, 85)), (2.2, P(3, 20, 87)), (4.7, P(3, 19.5, 86)), (5.7, P(3, 13.5, 95)), (7, P(3, 13, 96))])
    off = path([(0, V(-3, 1, 2.5)), (.9, V(-1.5, .5, 1.5)), (1.5, V(.2, -.6, .8)), (2.1, V(-.8, 1.2, .8)), (2.7, V(.3, -.4, .8)), (3.4, V(-2.5, 1.5, 2.5)), (4.15, V(-.8, 2.5, 3.6)), (4.6, V(0, .4, 1.0)), (5.0, V(.5, 0, 1.2)), (5.7, V(3.5, 1.2, 1.0)), (7, V(3.5, 1.2, 1.0))])
    right = lambda t, r, G, Q: Q[r.ix["hand_l"]] + G[r.ix["hand_l"]] @ locket_in(r, shut[min(int(round(t * 30)), 210)]) + off(t)
    up, cup = V(.1, -.45, .9), V(-.55, -.60, .55)
    return acting.settle(r, take("LocketSit", 6), 7.0, when=[(0, .2), (2.2, 1.6), (4.6, 3.6), (7, 6.2)], seat=SEAT, spine=[(0, (0, -3, 0)), (2, (0, -6, 0)), (4, (0, -12, 0)), (7, (0, -14, 0))], head=[(0, (0, -14, 0)), (3, (0, -20, 0)), (4.8, (0, -24, 0)), (7, (0, -16, 0))],
        hands=dict(l=[(0, V(-.62, .76, .10), up, 1), (4.8, V(-.62, .76, .10), up, 1), (5.7, V(-.70, .55, .45), cup, 1), (7, V(-.70, .55, .45), cup, 1)],
                   r=[(0, V(.80, .58, -.12), V(.30, -.25, -.9), 1), (4.7, V(.80, .55, -.15), V(.35, -.2, -.9), 1), (5.7, V(.66, .45, .60), V(.70, -.65, -.25), 1), (7, V(.66, .45, .60), V(.70, -.65, -.25), 1)]),
        touch=[("l", [(0, 1)], left), ("r", [(0, 1)], right, ("index_03",))],
        fists=dict(l=fl, r=[(0, (.5, .35, .25)), (1.2, (.55, .45, .18)), (4.2, (.55, .30, .12)), (4.6, (.55, .50, .25)), (5.6, (.42, .35, .38)), (7, (.42, .35, .38))]))


@done("Elias")
def WindowNecklace(r):
    """At the window: his right hand comes up and takes the necklace at his breastbone between thumb and fingers. 4 s, and he stays so."""
    chest = lambda t, r, G, Q: Q[r.ix["spine_04"]] * .45 + Q[r.ix["spine_05"]] * .55 + P(-1.5, 15.5 if t < 1.6 else 14.5, 1.0 + .9 * np.sin(t * 1.9))
    return acting.settle(r, take("WindowNecklace", 7), 4.0, when=[(0, .5), (1.5, 2.1), (4, 3.15)], start=make.target(r, "WindowStand"), head=[(0, (0, 0, 0)), (1.3, (0, 2, 0)), (2.4, (-3, 15, -2)), (4, (-3, 17, -2))],
        hands=dict(r=[(0, V(0, 0, -1), V(1, 0, 0), 0), (.9, V(.62, -.05, .78), V(.35, -.92, .1), .5), (1.5, V(.66, -.12, .74), V(.35, -.92, .1), .9), (4, V(.66, -.12, .74), V(.35, -.92, .1), .9)]),
        touch=[("r", [(0, 0), (.7, .15), (1.5, 1), (4, 1)], chest, ("thumb_03", "index_03"))], fists=dict(r=[(0, (.12, .1, .05)), (1.0, (.35, .2, .2)), (1.5, (.62, .62, .55)), (4, (.66, .66, .58))]))


@done("Elias")
def PackBag(r):
    """Bends to the open bag (41 cm high, 50 ahead of his chest), left hand on its rim, pushes what he holds down into it. It leaves his hand at 1.45 s."""
    into = path([(0, A(-8, 46, 62)), (.95, A(-5, 50, 57)), (1.4, A(-3, 51, 37)), (1.65, A(-3, 51, 38)), (2.0, A(-6, 46, 60)), (2.7, A(-8, 40, 74))]); rim = path([(0, A(15, 47, 46)), (2, A(15, 47, 43))])
    return acting.settle(r, take("PackBag", 7), 2.7, when=[(0, .1), (.95, 1.1), (1.7, 2.1), (2.7, 3.2)], start=r.idle, end=r.idle,
        touch=[("r", [(0, 0), (.45, .1), (.95, 1), (1.75, 1), (2.15, 0), (2.7, 0)], into), ("l", [(0, 0), (.5, .1), (.9, 1), (1.8, 1), (2.2, 0), (2.7, 0)], rim)],
        hands=dict(l=[(0, A(0, .5, -.8), A(-.9, 0, -.2), 0), (.9, A(-.35, .75, -.5), A(-.75, -.1, -.6), .7), (1.8, A(-.35, .75, -.5), A(-.75, -.1, -.6), .7), (2.3, A(0, .5, -.8), A(-.9, 0, -.2), 0)]),
        fists=dict(r=[(0, (.5, .45, .45)), (1.35, (.5, .45, .45)), (1.5, (.15, .05, .05)), (2.7, (.12, .1, .05))], l=[(0, (.12, .1, .05)), (.85, (.2, .05, .1)), (1.0, (.5, .4, .45)), (1.75, (.5, .4, .45)), (2.1, (.12, .1, .05))]))


@done("Elias")
def TakeMap(r):
    """Both hands on the map, down with it, and he folds it twice in front of his chest. Off the wall at 1.15 s, folded at 2.5."""
    def both(s, *keys): return path([(t, A(s * x, y, z)) for t, x, y, z in keys])
    k = [(0, 24, 40, 150), (.8, 24, 48, 171), (1.15, 24, 46, 169), (1.55, 21, 37, 146), (1.95, 10, 31, 136), (2.25, 14, 31, 133), (2.55, 6, 29, 131), (3.0, 6, 29, 127), (3.4, 6, 29, 124)]; w = [(0, 0), (.35, .2), (.8, 1), (3.4, 1)]
    return acting.settle(r, take("TakeMap", 5), 3.4, when=[(0, 0), (.8, 1.15), (1.15, 1.3), (1.6, 1.9), (2.6, 2.4), (3.4, 2.62)], start=r.idle, touch=[("r", w, both(-1, *k)), ("l", w, both(1, *k))], head=[(0, (0, 0, 0)), (1.3, (0, 4, 0)), (1.9, (0, 28, 0)), (3.4, (0, 26, 0))],
        hands={s: [(0, A(0, .5, -.8), A(d, 0, 0), 0), (.8, A(-.1 * d, .45, .9), A(-.5 * d, .8, -.3), .6), (1.2, A(-.1 * d, .45, .9), A(-.5 * d, .8, -.3), .6), (1.9, A(-.55 * d, .75, .35), A(-.7 * d, -.35, .5), .7), (3.4, A(-.55 * d, .75, .35), A(-.7 * d, -.35, .5), .7)] for s, d in (("l", 1), ("r", -1))},
        fists={s: [(0, (.12, .1, .05)), (.6, (.1, .1, .05)), (.85, (.6, .6, .55)), (3.4, (.55, .6, .5))] for s in "lr"})


@done("Elias")
def WakeSit(r):
    """Woken: forearms on his thighs, head hanging, he breathes; at 3.2 s he lifts his head to the one who stands on his left."""
    sway = lambda t: np.array([.5 * np.sin(t * 1.1), 0, .6 * np.sin(t * 2.2)]); left = lambda t, *_: P(6, 34, 60) + sway(t); right = lambda t, *_: P(-7, 35, 62 - 2 * np.exp(-((t - 2.6) / .5) ** 2)) + sway(t + .5)
    return acting.settle(r, take("WakeSit", 4), 6.0, seat=SEAT, spine=[(0, (0, 2, 0)), (1.2, (0, 4, 0)), (3.2, (0, 0, 0)), (4.0, (5, -9, 0)), (6, (6, -10, 0))], head=[(0, (0, -20, 0)), (1.5, (0, -14, 0)), (3.0, (0, -18, 0)), (3.8, (26, -50, 10)), (4.5, (30, -56, 14)), (6, (29, -54, 14))],
        touch=[("l", [(0, 1)], left), ("r", [(0, 1)], right)], hands=dict(l=[(0, V(-.50, .62, -.60), V(-.70, -.30, -.30), .85)], r=[(0, V(.50, .62, -.60), V(.70, -.30, -.30), .85)]),
        fists={s: [(0, (.30, .2, .22)), (2.2, (.6, .45, .5)), (3.2, (.35, .25, .28)), (6, (.3, .2, .22))] for s in "lr"})


LEVER = dict(away=80, up=115, reach=50, down=(.95, 1.85), angle=(55, -55))      # AGTScene::TickGate turns the lever by the same numbers


def lever_at(t):
    """Degrees. Nothing at first, then it gives and comes down with his weight."""
    a, b = LEVER["down"]; x = np.clip((t - a) / (b - a), 0, 1); x = x * x * (3 - 2 * x); return LEVER["angle"][0] + (LEVER["angle"][1] - LEVER["angle"][0]) * x


def on_lever(t, along): q = np.radians(lever_at(t)); return np.array([0, LEVER["away"] - along * np.cos(q), LEVER["up"] + along * np.sin(q)])


@done("Elias")
def LeverPull(r):
    """Leans to the lever, both hands on its end, hangs his weight on it until it is down, and stays on it."""
    def hold(along, side): return lambda t, *_: A(*(on_lever(t, along) + [side, 0, 1.0]))
    w = [(0, 0), (.3, .1), (.78, 1), (2.8, 1)]; h = {}
    for s, d in (("l", -1), ("r", 1)): h[s] = [(0, A(0, .5, -.8), A(d, 0, 0), 0), (.75, A(.45 * d, .85, .35), A(.75 * d, -.35, -.35), .8), (1.85, A(.80 * d, .60, .10), A(.15 * d, .05, -1), .85), (2.8, A(.80 * d, .60, .10), A(.15 * d, .05, -1), .85)]
    return acting.settle(r, take("LeverPull", 8), 2.8, when=[(0, .25), (.8, .95), (1.85, 1.9), (2.8, 2.1)], start=r.idle, touch=[("r", w, hold(50, -1.5)), ("l", w, hold(40, 1.5))], hands=h, head=[(0, (0, 0, 0)), (.9, (0, -6, 0)), (1.8, (0, -16, 0)), (2.8, (0, -22, 0))],
        fists={s: [(0, (.12, .1, .05)), (.5, (.05, -.1, 0)), (.78, (.85, .8, .8)), (2.8, (.9, .85, .85))] for s in "lr"})


# ---------------------------------------------------------------- dinner: one body each, the hands go where the table was laid (clips.py)
BODY = dict(Elias=6, Mara=6, Lily=3)


def from_plan(plan, k, shift=0):
    """A channel of the old plan as points: those places were right, only the arms were not."""
    return [(t, P(*v)) for t, v in plan[k] if v is not None]


def at_table(who, name, seconds, when, gaze=None, spine=None, turn=.8, loop=False, ease=12, ends=("DinnerListen", "DinnerListen"), shake=None):
    """ends: the clips it has to start and end like; None: free."""
    def make_it(r):
        plan = clips.CLIPS[f"{who}/{name}"]["plan"]; plan = {k: v if isinstance(v, list) else [(0, v)] for k, v in plan.items()}; B = clips.DIN[who][0]; hands = {}
        for s in "lr":
            F, N = from_plan(plan, "fing_" + s), from_plan(plan, "palm_" + s); T = sorted({t for t, _ in F + N}); at = lambda K, x: np.array([np.interp(x, [k[0] for k in K], [k[1][c] for k in K]) for c in range(3)]); hands[s] = [(x, at(F, x), at(N, x), turn) for x in T]
        first, last = (None if e is None or name == "DinnerListen" else make.target(r, e) for e in ends); b0 = clips.ET["bend"][1]
        face = gaze or [(t, v) for t, v in plan["look"]]; lean = spine or [(t, (v[0], v[1] - b0 - 2, v[2])) for t, v in plan["bend"]]
        fists = {s: [(t, tuple(v)) for t, v in plan["fist_" + s]] for s in "lr"}
        return acting.settle(r, take("DinnerListen" if who == "Elias" else who + "_DinnerListen", BODY[who]), seconds, when=when, seat=takes.bare(B), gaze=face, spine=lean, start=first, end=last, ease=ease, hands=hands,
            touch=[(s, [(0, 1)], shaken(path(from_plan(plan, "hand_" + s)), shake)) for s in "lr"], fists=fists)
    make_it.loop = loop; DONE[f"{who}/{name}"] = make_it


def shaken(f, shake):
    """Two arms that hold against each other never stand still. shake: (second, cm)."""
    if not shake: return f
    return lambda t, *_: f(t) + np.interp(t, [k[0] for k in shake], [k[1] for k in shake]) * np.array([np.sin(t * 2 * np.pi * 7.5) * .6, np.sin(t * 2 * np.pi * 8.75 + 1), np.sin(t * 2 * np.pi * 6.25 + 2)])


for who, up in (("Elias", 12), ("Mara", 10), ("Lily", 12)):
    at_table(who, "DinnerListen", 6.0, [(0, .02), (3, .22), (6, .02)], [(0, (0, 8, 0)), (1.4, (2, 6, 1)), (2.1, (1, 11, 1)), (2.6, (1, 6, 0)), (4.4, (-2, 7, -2)), (6, (0, 8, 0))], [(0, (0, -2, 0)), (1.5, (0, -3, 0)), (3, (1, -1.6, 0)), (4.5, (0, -3, 0)), (6, (0, -2, 0))], loop=True)
    at_table(who, "DinnerEat", 5.2, [(0, .02), (1.0, .5), (1.8, 1.6), (2.2, 1.7), (3.2, .5), (4.2, .02), (5.2, .02)], [(0, (0, 8, 0)), (.4, (-3, 32, 0)), (1.1, (-3, 28, 0)), (1.8, (0, 14, 0)), (2.15, (0, 12, 0)), (2.9, (1, 9, 0)), (3.8, (0, 12, 1)), (5.2, (0, 8, 0))], [(0, (0, -2, 0)), (.8, (0, 3, 0)), (1.8, (0, up - 2, 0)), (2.2, (0, up - 3, 0)), (3.2, (0, 0, 0)), (5.2, (0, -2, 0))])
    at_table(who, "DinnerTalk", 3.6, [(0, .02), (.7, .6), (1.3, .3), (2.0, .8), (2.8, .3), (3.6, .02)], [(0, (0, 8, 0)), (.5, (3, 2, 3)), (1.1, (-2, 9, -3)), (1.8, (2, 3, 2)), (2.6, (0, 9, 0)), (3.6, (0, 8, 0))], [(0, (0, -2, 0)), (.7, (2, -5, 1)), (1.8, (-3, 3, 0)), (3.2, (0, -2, 0)), (3.6, (0, -2, 0))])


at_table("Elias", "LookBook", 6.0, [(0, .05), (3, .3), (6, .05)], loop=True, ends=(None, None))
at_table("Elias", "TakeBook", 2.2, [(0, .02), (1, .4), (2.2, .05)], ends=("DinnerListen", "LookBook"))
at_table("Lily", "PassBook", 3.0, [(0, .02), (1.5, .5), (3, .02)], ends=("DinnerListen", None))
at_table("Elias", "KnifeFight", 2.4, [(0, .3), (1.2, .4), (2.4, .3)], loop=True, ends=(None, None), shake=[(0, .45)])
at_table("Elias", "KnifeTake", 1.3, [(0, .02), (1.3, .3)], ends=("DinnerListen", "KnifeFight"), ease=9, shake=[(0, 0), (.9, 0), (1.3, .45)])
at_table("Elias", "KnifeDrop", 1.6, [(0, .3), (1.6, .05)], ends=("KnifeFight", None), ease=9, shake=[(0, .45), (.3, .45), (.6, 0)])
at_table("Lily", "TableDraw", 8.0, [(0, .05), (4, .45), (8, .05)], loop=True, ends=(None, None))


@done("Elias")
def TrenchShout(r):
    """Points down the trench, turns to the ones behind him (1.2 s) and waves them past. He shouts from 1.95 s, his face about 40 degrees to his right."""
    return acting.settle(r, take("TrenchShout", 5), 4.5, when=[(0, .35), (.6, .75), (2.0, 2.25), (2.9, 3.0), (4.5, 4.3)], start=r.idle, fists=dict(l=[(0, (.12, .1, .05)), (.5, (.35, .3, .0)), (1.2, (.1, .1, 0)), (2.7, (.3, .2, .2))], r=[(0, (.2, .2, .1)), (2, (.4, .3, .3))]))


@done("Elias")
def GateRadio(r):
    """Leans out, hand at his mouth, and shouts for the others (0.6 s); from 4.2 s he stands and listens to the radio."""
    return acting.settle(r, take("GateRadio", 1), 8.0, when=[(0, .3), (.5, 1.1), (3.4, 4.2), (4.6, 5.9), (8, 7.5)], start=r.idle, gaze=[(0, (-20, 12, 0)), (.5, (-24, 2, 0)), (1.6, (-18, 1, 2)), (3.3, (-26, 3, 0)), (4.6, (-8, 14, 3)), (6, (-16, 10, 2)), (8, (-22, 8, 0))], fists=dict(r=[(0, (.12, .1, .05)), (.5, (.15, .1, .1)), (3.6, (.15, .1, .1)), (4.6, (.35, .3, .3))], l=[(0, (.3, .2, .2))]))


@done("Elias")
def GateAfter(r):
    """One step back from what he has done. Then he only breathes."""
    breath = [(x, (0, 1.2 * (k % 2), 0)) for k, x in enumerate(np.arange(0, 6.6, .75))]
    return acting.settle(r, take("GateAfter", 0), 6.0, when=[(0, .35), (1.6, 1.9), (3.2, 2.3), (6, 2.1)], start=r.idle, spine=breath, head=[(0, (0, 0, 0)), (2, (0, -2, 0)), (4, (0, 6, 0)), (6, (0, 9, 0))], fists={s: [(0, (.12, .1, .05)), (2, (.12, .1, .05)), (4, (.6, .45, .5)), (6, (.65, .5, .55))] for s in "lr"})


@done("Elias")
def KBriggsPoint(r):
    """Points out at them, then throws his arm up."""
    return acting.settle(r, acting.mirrored(r, take("KBriggsPoint", 8)), 3.3, when=[(0, .5), (.5, 1.10), (1.5, 1.18), (1.95, 1.7), (2.5, 2.3), (3.3, 3.2)], fists=dict(r=[(0, (.2, .2, .1)), (.4, (.8, .6, -.1)), (1.6, (.7, .5, -.1)), (2.1, (.15, .1, .05)), (3.3, (.3, .2, .2))], l=[(0, (.3, .3, .2))]))


def at_stove(name, seconds, when, loop=False, ends=("CookLoop", "CookLoop")):
    """Mara at the stove: one body, the spoon and the pot's handle where they were."""
    def make_it(r):
        C = clips.CLIPS["Mara/" + name]; plan = {k: v if isinstance(v, list) else [(0, v)] for k, v in C["plan"].items()}; t = np.arange(int(round(seconds * 30)) + 1) / 30; add = C["extra"](t) if C["extra"] else {}; hands = {}; touch = []
        row = lambda k, T: np.array([np.interp(T, [x for x, v in plan[k]], [v[c] for x, v in plan[k]]) for c in range(3)]).T
        for s in "lr":
            F, N = row("fing_" + s, t) + add.get("fing_" + s, 0), row("palm_" + s, t); hands[s] = [(x, P(*F[j]), P(*N[j]), .75) for j, x in enumerate(t)][::3]
            H = np.array([path(from_plan(plan, "hand_" + s))(x) for x in t]) + (add["hand_" + s] * [1, -1, 1] if "hand_" + s in add else 0); touch.append((s, [(0, 1)], lambda x, *_, H=H: H[min(int(round(x * 30)), len(H) - 1)]))
        first, last = (None if e is None else make.target(r, e) for e in ends)
        return acting.settle(r, take("Mara_CookLoop", 8), seconds, when=when, start=first, end=last, gaze=[(x, v) for x, v in plan["look"]], spine=[(x, (v[0], v[1] - 6, v[2])) for x, v in plan["bend"]], hands=hands, touch=touch, fists={s: [(x, tuple(v)) for x, v in plan["fist_" + s]] for s in "lr"})
    make_it.loop = loop; DONE["Mara/" + name] = make_it


at_stove("CookLoop", 8.0, [(0, .9), (4, 3.0), (8, .9)], loop=True, ends=(None, None))
at_stove("CookGlance", 3.4, [(0, .9), (1.7, 1.6), (3.4, .9)])
at_stove("CookKnock", 1.8, [(0, .9), (.9, 1.2), (1.8, .9)])


@done("Mara")
def Rise(r):
    """Pushes herself up from the table without looking at anyone."""
    C = clips.CLIPS["Mara/Rise"]["plan"]
    return acting.settle(r, take("Mara_Rise", 0), 2.4, when=[(0, .1), (.5, .75), (1.3, 1.55), (2.4, 2.6)], start=make.target(r, "DinnerListen"), gaze=[(0, (0, 4, 0)), (.5, (0, 8, 0)), (1.2, (0, 6, 0)), (2.4, (0, 4, 0))], fists={s: [(0, (.25, .2, .2)), (.5, (.05, .05, .1)), (1.4, (.1, .1, .1)), (2.4, (.35, .3, .3))] for s in "lr"})


# Taking and putting. name: (take, length, [(second, second in the take)], contact second, where his grip is then: right, ahead, up). GTActs.cpp holds the same numbers.
GRABS = dict(
    PickFloor=(("PickFloor", 2), 1.7, [(0, .10), (.68, .90), (.84, 1.02), (1.7, 2.10)], .76, (18, 56, 6)), PutFloor=(("PutFloor", 6), 1.8, [(0, .50), (.74, 1.06), (.94, 1.16), (1.8, 2.15)], .84, (25, 55, 6)),
    PickLow=(("PickLow", 6), 1.35, [(0, .05), (.52, .50), (.66, .53), (1.35, .0)], .58, (29, 50, 45)),
    PickTable=(("PickTable", 9), 1.05, [(0, .05), (.40, .56), (.52, .62), (1.05, 1.25)], .45, (28, 44, 80)), PutTable=(("PickTable", 9), 1.2, [(0, .0), (.46, .56), (.66, .64), (1.2, 1.25)], .55, (28, 44, 80)),
    PickHigh=(("PickHigh", 1), 1.3, [(0, .04), (.50, .55), (.62, .62), (1.3, 1.6)], .56, (19, 53, 182)), PutHigh=(("PickHigh", 1), 1.45, [(0, .04), (.56, .55), (.76, .64), (1.45, 1.6)], .66, (19, 53, 182)))


def grab(name):
    tk, n, when, c, (right, ahead, up) = GRABS[name]; put = name.startswith("Put")
    def make_it(r):
        G, Q = r.fk(*acting.soma.pose_from(r, *take(*tk))); f = min(int(np.interp(c, *np.array(when).T) * 30), len(Q) - 1); print("   the take's own hand is", np.round(np.linalg.norm(Q[f, r.ix["hand_r"]] + G[f, r.ix["hand_r"]] @ r.grip["r"] - P(-right, ahead, up)), 1), "cm from there")
        hold, loose = (.55, .45, .5), (.12, .1, .05); w = min(.25, c * .5)
        shape = [(0, hold), (c - .05, hold), (c + .12, loose), (n, (.3, .25, .2))] if put else [(0, (.25, .2, .2)), (c - .14, loose), (c + .07, hold), (n, hold)]
        return acting.settle(r, take(*tk), n, when=when, start=r.idle, end=r.idle, ease=7, touch=[("r", [(0, 0), (c - w, .25), (c - .05, 1), (c + .06, 1), (c + w, .25), (min(c + 2 * w, n), 0)], lambda *_: P(-right, ahead, up))], fists=dict(r=shape, l=[(0, (.3, .25, .2))]))
    return make_it


for one in GRABS: DONE["Elias/" + one] = grab(one)


@done("Mara")
def TableFreeze(r):
    """Mara after 21:00. Only her head, at one speed, too far."""
    return make.freeze(r)


@done("Elias")
def WindowTurn(r):
    """Away from the window, over his left shoulder; the game turns him round with it when it is over."""
    return acting.settle(r, take("WindowTurn", 8), 2.3, when=[(0, .15), (2.3, 2.55)], start=make.target(r, "KWindow"), end=make.target(r, "idle turned 180"), ease=7, fists={s: [(0, (.3, .25, .2))] for s in "lr"})


def blows(hits, far, rest, back=.17, length=3.2):
    """A fist that goes out to `far` at every hit and back to `rest` between them. Loops."""
    keys = []
    for h in [x + k * length for k in (-1, 0, 1) for x in hits]: keys += [(h - back, rest), (h - .02, far), (h + .05, far)]
    t = np.arange(int(length * 30) + 1) / 30; K = sorted(keys, key=lambda k: k[0]); K = [k for j, k in enumerate(K) if j == 0 or k[0] - K[j - 1][0] > .02]; return path(K)


@done("Elias")
def KPoundA(r):
    """Both fists on the gate, not together. The steel is 54 cm ahead of his chest."""
    a = blows([.15, .62, 1.1, 1.75, 2.15, 2.7], A(-13, 51, 168), A(-15, 30, 178)); b = blows([.36, .88, 1.42, 1.98, 2.45, 2.98], A(11, 51, 163), A(13, 31, 174))
    h = {s: [(0, A(.30 * d, .30, .90), A(.80 * d, .35, -.30), .8)] for s, d in (("l", -1), ("r", 1))}
    return acting.settle(r, take("KPoundB", 5), 3.2, when=[(0, 2.9), (1.6, 2.1), (3.2, 2.9)], touch=[("r", [(0, 1)], a), ("l", [(0, 1)], b)], hands=h, head=[(0, (0, 6, 0)), (1.0, (0, 14, 0)), (2.2, (0, 2, 0)), (3.2, (0, 6, 0))], fists={s: [(0, (.95, .9, .9))] for s in "lr"}, spine=[(0, (4, 0, 0)), (.8, (-4, 3, 0)), (1.6, (4, 0, 0)), (2.4, (-4, 3, 0)), (3.2, (4, 0, 0))])


@done("Elias")
def KPoundB(r):
    """Leans on the gate with the flat left hand and hits it with the right."""
    a = blows([.3, 1.0, 1.35, 2.2, 2.75], A(-12, 51, 160), A(-18, 26, 172), .24); flat = lambda t, *_: A(15, 48.5, 146 + .6 * np.sin(t * 2 * np.pi / 1.6))
    return acting.settle(r, take("KPoundB", 5), 3.2, when=[(0, 2.0), (1.6, 2.9), (3.2, 2.0)], touch=[("r", [(0, 1)], a), ("l", [(0, 1)], flat)], hands=dict(r=[(0, A(.30, .30, .90), A(.80, .35, -.30), .8)], l=[(0, A(.15, .1, .98), A(-.1, 1, 0), .9)]), fists=dict(r=[(0, (.95, .9, .9))], l=[(0, (.05, -.1, 0))]))


def straight(r, take_, a, b):
    """A walk that wanders, turned so that it goes straight ahead from a to b seconds; and how fast that is in cm/s."""
    R, P = take_; a, b = int(a * 30), int(b * 30); d = P[b] - P[a]; M = rig.turn(np.degrees(np.arctan2(-d[0], -d[1]))); M = M if (M @ d)[1] < 0 and abs((M @ d)[0]) < 5 else M.T
    R = {k: M @ v[a:b + 1] for k, v in R.items()}; P = (P[a:b + 1] - P[a] * [1, 1, 0]) @ M.T; return R, P, float(np.hypot(d[0], d[1]) / ((b - a) / 30))


@done("Elias")
def KLimp(r):
    """The last one at the gate. 127 cm/s is AGTExtra::Gait's number for it."""
    R, P, v = straight(r, take("KLimp", 5), .7, 5.8); lr, lp = acting.soma.pose_from(r, R, P); gr, gp = r.fk(lr, lp); lr, lp = words.plant(r, R, P, acting.on_floor(r, gp)); lr, lp, join, at = words.loop(r, lr, lp, v, short=40, long=130)
    print("   limps at", round(v), "cm/s, joins within", join, "cm, frames", at)
    for s in "lr":
        for f in range(len(lr)): r.close_hand(lr[f], s, (.45, .4, .4))
    return lr, lp


KLimp.loop = KPoundA.loop = KPoundB.loop = True


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")]; rigs = {}
    for key, f in DONE.items():
        who, name = key.split("/")
        if want and name not in want and key not in want: continue
        if who not in rigs: rigs[who] = make.rig_of(who); rigs[who].who = who
        r = rigs[who]; print(key); lr, lp = f(r); acting.hand_over(r, key, lr, lp, getattr(f, "loop", False))
