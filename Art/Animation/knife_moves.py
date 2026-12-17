"""The knife through his own eyes. Like the guns: the thing's path first, the arm after it. A blade is not aimed but cuts, so a key says where the blade points and where its edge faces.
    $PY Art/Animation/knife_moves.py look slash 0 .1 .15 ...  |  check [names]  |  make
The knuckles lie between the blade and the edge (about .62 of one and .78 of the other), and have to point where the forearm points: that decides what a cut can look like.
The edge always leads: in every cut it faces the way the blade goes. The cut itself takes 0.08 to 0.1 s, the way out before it and the way home after it take the time.
The curve called Slide is 1 while the blade can hit something; the game slows the clip down when it does."""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
import gun_moves as gm      # first: it reads the pistol's grips, and the next line turns grasp.py to the knife
import knife_grips as kg, grasp, gun_scene, rig
from gun_moves import Move, through, FPS
from rig import unit
D = grasp.D; gun_scene.D, gun_scene.P_ = D, None; g = np.load(D + "/grips.npz"); one = tuple(g[f"right/{k}"] for k in "Hpa"); gm.D = D; gm.GRIP = dict(right=one, ready=one, hold=one)
gm.EYE = np.array([-1., -7., 168.]); gm.WELL = np.array([0, 0, 1.])
FIST = np.radians([70, 2, 98, 52, 76, 0, 100, 54, 80, 0, 100, 56, 82, 0, 98, 54, 20, 5, -30, 30, 45]); BEND = 58.


def way(blade, edge): x = unit(np.array(blade, float)); z = -unit(np.array(edge, float) - x * (np.array(edge, float) @ x)); return np.stack([x, np.cross(z, x), z], 1)
def euler(R): x = R[:, 0]; p = np.arcsin(np.clip(x[2], -1, 1)); y = np.arctan2(x[1], x[0]); q = gm.turn(np.degrees(y), np.degrees(p), 0).T @ R; return tuple(np.degrees([y, p, np.arctan2(q[2, 1], q[1, 1])]))


def path(m, keys):
    """keys: (second, place, blade, edge, stop?)."""
    Q = [rig.m2q(way(k[2], k[3])[None])[0] for k in keys]
    for a in range(1, len(Q)):
        if Q[a] @ Q[a - 1] < 0: Q[a] = -Q[a]
    x = through([(k[0], (*k[1], *(q * 40)), *k[4:]) for k, q in zip(keys, Q)], m.t); q = unit(x[:, 3:]); m.Gp = x[:, :3]; m.GR = rig.q2m(q); m.x = x; m.Mp, m.MR = m.Gp, m.GR; m.depth = np.zeros(m.T); m.mag = np.ones(m.T); m.new = np.zeros(m.T); return m
def cuts(m, a, b): m.slide = ((m.t >= a - 1e-6) & (m.t <= b + 1e-6)).astype(float); return m


def guard(m, keys):
    """The free hand, a fist, low: it balances what the other one does. keys: (second, place, fingers, palm, stop?)."""
    keys = [(k[0], (k[1][0] + 2.5, k[1][1] + 2, k[1][2] - 3), *k[2:]) for k in keys]
    H = [m.hand_turn(k[2], k[3]) for k in keys]; Q = [rig.m2q(h[None])[0] for h in H]
    for a in range(1, len(Q)):
        if Q[a] @ Q[a - 1] < 0: Q[a] = -Q[a]
    x = through([(k[0], (*k[1], *(q * 40)), *k[4:]) for k, q in zip(keys, Q)], m.t); m.Lp, m.LR = x[:, :3], rig.q2m(unit(x[:, 3:])); m.La = np.repeat(FIST[None], m.T, 0); return m


REST = ((31, -11, -10.5), (.50, .36, .79), (.80, .08, -.55)); LEFT = ((31, 12, -12.5), (.52, -.26, .81), (.12, -.95, -.28)); RUN = ((30, -11.5, -13.5), (.50, .62, .60), (.60, .15, -.78))
def idle(): m = path(Move(.1), [(0, *REST), (.1, *REST)]); return guard(m, [(0, *LEFT), (.1, *LEFT)])


def slash():
    """From his right across to the left, a little downward. Palm up, edge to the left."""
    m = path(Move(.70), [(0, *REST), (.10, (25, -15.5, -4), (-.05, -.42, .90), (.80, .50, .30), 1), (.150, (33, -9, -4.5), (.42, -.12, .90), (.58, .79, -.15)), (.195, (36, 1.5, -8), (.55, .38, .74), (.10, .85, -.50)), (.245, (31.5, 10, -11), (.55, .78, .30), (-.45, .60, -.66)), (.36, (28.5, 11.5, -12.5), (.48, .87, .10), (-.50, .35, -.79), 1), (.50, (28.5, 1, -17), (.60, .62, .50), (.45, .25, -.85)), (.64, *REST), (.70, *REST)])
    guard(m, [(0, *LEFT), (.10, (33, 10, -12), (.56, -.22, .80), (.12, -.95, -.28)), (.22, (24, 15, -17), (.62, -.32, .70), (.12, -.95, -.28)), (.40, (23, 16, -18), (.62, -.32, .70), (.12, -.95, -.28), 1), (.66, *LEFT), (.70, *LEFT)]); cuts(m, .13, .245); return m.say((.02, "cloth"), (.125, "whoosh"))


def back():
    """The answer from the left: the hand turns over, palm down, and the edge leads to the right."""
    m = path(Move(.74), [(0, (28.5, 11.5, -12.5), (.48, .87, .10), (-.50, .35, -.79)), (.055, (26, 13.5, -10), (.30, .95, .05), (.25, -.10, -.96)), (.11, (25, 13.5, -7.5), (-.10, .97, .20), (.98, .08, .10), 1), (.165, (35, 3, -7.5), (.25, .82, .52), (.88, -.42, .22)), (.21, (37, -8, -7), (.58, .52, .62), (.68, -.72, .10)), (.26, (31, -16, -9), (.93, .10, .35), (.10, -.98, .10)), (.38, (29, -17, -11), (.95, -.15, .25), (-.05, -.95, -.30), 1), (.54, (29, -14, -14), (.75, .10, .60), (.60, -.10, -.80)), (.68, *REST), (.74, *REST)])
    guard(m, [(0, (23, 16, -18), (.62, -.32, .70), (.12, -.95, -.28)), (.11, (22, 16.5, -18.5), (.62, -.32, .70), (.12, -.95, -.28)), (.22, (23, 16.5, -18), (.62, -.32, .70), (.12, -.95, -.28)), (.36, (32.5, 11.5, -12.5), (.56, -.22, .80), (.12, -.95, -.28), 1), (.68, *LEFT), (.74, *LEFT)]); cuts(m, .145, .26); return m.say((.02, "cloth"), (.14, "whoosh"))


def stab():
    """Back to the ribs, then straight out from the shoulder with a quarter turn at the end."""
    m = path(Move(.74), [(0, (29, -17, -11), (.95, -.15, .25), (-.05, -.95, -.30)), (.13, (18.5, -10, -8), (.90, .22, .38), (.38, .05, -.92), 1), (.205, (46, -3, -6.5), (.93, .12, .35), (.35, .20, -.91)), (.225, (47, -2.6, -6.2), (.93, .12, .33), (.25, .50, -.83), 1), (.30, (45.5, -3, -7), (.93, .12, .32), (.25, .54, -.80), 1), (.44, (32, -9, -10), (.78, .24, .58), (.58, .20, -.79)), (.64, *REST), (.74, *REST)])
    guard(m, [(0, (32.5, 11.5, -12.5), (.56, -.22, .80), (.12, -.95, -.28)), (.13, (37, 9, -11), (.56, -.22, .80), (.12, -.95, -.28)), (.23, (22, 15.5, -17), (.62, -.32, .70), (.12, -.95, -.28)), (.34, (22, 15.5, -17), (.62, -.32, .70), (.12, -.95, -.28), 1), (.66, *LEFT), (.74, *LEFT)]); cuts(m, .165, .26); return m.say((.02, "cloth"), (.15, "whoosh"))


def heavy():
    """Up over the shoulder, a moment of nothing, then the whole arm comes down across the picture. The free hand reaches out first and is pulled away as he strikes."""
    m = path(Move(1.16), [(0, *REST), (.16, (27, -14, -3), (.15, .05, .98), (.97, .10, -.15)), (.30, (22, -15, 1), (-.30, -.15, .94), (.93, .15, .32), 1), (.39, (21, -15.5, 2.5), (-.40, -.20, .90), (.90, .15, .42), 1), (.455, (31, -8, 3), (.25, -.02, .97), (.95, .15, -.25)), (.50, (37, -1, -4), (.70, .22, .68), (.68, .15, -.72)), (.545, (34, 5, -10.5), (.80, .50, .05), (-.02, .10, -1)), (.60, (29.5, 9, -13.5), (.70, .66, -.25), (-.30, -.05, -.95)), (.74, (28, 9.5, -15), (.64, .70, -.30), (-.35, -.05, -.93), 1), (.92, (29, 0, -17), (.62, .50, .60), (.60, .15, -.78)), (1.10, *REST), (1.16, *REST)])
    guard(m, [(0, *LEFT), (.30, (38, 8, -8), (.66, -.10, .74), (.1, -.90, -.40), 1), (.39, (39, 8, -7.5), (.66, -.10, .74), (.1, -.90, -.40), 1), (.52, (24, 15, -15), (.62, -.32, .70), (.12, -.95, -.28)), (.78, (22, 16, -18), (.62, -.32, .70), (.12, -.95, -.28), 1), (1.08, *LEFT), (1.16, *LEFT)]); cuts(m, .44, .60); return m.say((.03, "cloth"), (.43, "whoosh"))


def draw():
    """Out of the sheath on his back hip, point down, and round into the guard."""
    m = path(Move(.74), [(0, (15, -17, -42), (.10, .0, -1), (.9, .2, 0)), (.10, (18, -18, -34), (.35, -.10, -.93), (.9, .2, .3)), (.26, (27, -15, -17), (.88, -.10, .42), (.42, .25, -.87)), (.38, (30.5, -12, -14.6), (.50, .38, .78), (.80, .10, -.60)), (.56, *REST), (.74, *REST)])
    guard(m, [(0, (22, 18, -42), (.62, -.32, .70), (.12, -.95, -.28)), (.14, (24, 17, -36), (.62, -.32, .70), (.12, -.95, -.28)), (.42, (31.5, 11.8, -12), LEFT[1], LEFT[2]), (.62, *LEFT), (.74, *LEFT)]); return m.say((.02, "up"))


def run(): m = path(Move(.1), [(0, *RUN), (.1, *RUN)]); return guard(m, [(0, *LEFT), (.1, *LEFT)])


def eased(move):
    """No wrist past BEND degrees: where a key asks for more, the knife gives way, as little as it takes and not suddenly."""
    def made():
        m = move(); gm.ARMS = gm.ARMS or gm.Arms(gm.r); H = gm.GRIP["right"][0]; palm = gm.r.palm["r"][:, 0]
        for _ in range(6):
            gm.ARMS.solve(m); o = gm.ARMS.out["r"]; wrist = m.Gp + np.einsum("tij,j->ti", m.GR, gm.GRIP["right"][1]); elbow = (o["elbow"] - gm.EYE) @ gm.C; fore = unit(wrist - elbow); hand = np.einsum("tij,j->ti", m.GR @ H, palm); over = gaussian_filter1d(np.maximum(o["wrist"] - BEND, 0), 1.2, mode="nearest")
            if over.max() < 2: break
            ax = unit(np.cross(hand, fore)); m.GR = np.stack([rig.rv2m(a * np.radians(x)) @ g for a, x, g in zip(ax, over, m.GR)])
        m.MR = m.GR; return m
    return made


gm.MOVES = dict(idle=idle, run=run, draw=draw, slash=slash, back=back, stab=stab, heavy=heavy); gm.MOVES = {n: eased(f) for n, f in gm.MOVES.items()}; gm.SAID["whoosh"] = 9
if __name__ == "__main__":
    what, *a = sys.argv[1:] or ["check"]; P = lambda k: (k[0], euler(way(k[1], k[2])))
    if what in ("look", "side"): gm.seen(a[0], [float(x) for x in a[1:]] or [0], f"{D}/{what}_{a[0]}.png", eye=what == "look", extra=1)
    if what == "make": gm.make(tuple(n for n in gm.MOVES if n != "run"), prefix="knife_", places=(P(REST), P(REST), P(RUN)), name="Knife", lined=None)
    if what == "check": gm.check(a or gm.MOVES)
