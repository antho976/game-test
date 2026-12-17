"""The carbine through his own eyes, made like the pistol's moves (gun_moves.py): the gun's path, then the hands on it, then the arms.
    $PY Art/Animation/rifle_moves.py look reload 0 .2 .4 ...  |  check [names]  |  make
The shoulders are further ahead under the eye than with the pistol (EYE): a long gun is held close, and nobody sees the shoulders."""
import sys
import numpy as np
import gun_moves as gm      # first: it reads the pistol's grips, and the next line turns grasp.py to the rifle
import rifle_grips as rg, grasp, gun_scene, rig
from gun_moves import Move, through, soft, turn, slerp, FPS
D = grasp.D; gun_scene.D, gun_scene.P_ = D, None; g = np.load(D + "/grips.npz"); gm.D = D; gm.GRIP = {n: (g[f"{n}/H"], g[f"{n}/p"], g[f"{n}/a"]) for n in ("right", "ready", "button", "left", "hold", "rack")}
gm.EYE = np.array([-3., -9., 168.]); gm.WELL = WELL = rg.WELL; GRIP = gm.GRIP
SIGHT = 15.5
HIP = ((21.5, -8.6, -18.2), (4.5, 1.2, -5)); AIM = ((17.5, 0, -SIGHT), (0, 0, 0)); RUN = ((22.5, -8.5, -21.5), (36, 12, -26))
DOWN = ((20, 18, -44), ((.5, .1, -.85), (-.2, -1, 0)))
still = lambda m: m.magazine([(0, "gun", 0, (0, 0, 0)), (9, "gun", 0, (0, 0, 0))])


def idle(): m = Move(.1); m.gun([(0, *HIP), (.1, *HIP)]); still(m); return m.left([(None, 0, "left")])
def aim(): m = Move(.1); m.gun([(0, *AIM), (.1, *AIM)]); still(m); return m.left([(None, 0, "left")])
def run(): m = Move(.1); m.gun([(0, *RUN), (.1, *RUN)]); still(m); return m.left([(None, 0, "left")]).finger(-1, 9)


def fill(m, t0):
    """Both reloads up to the magazine being home. He brings it up in his fist, rocks its top into the well and drives it home with the same hand."""
    lined, inn, home = t0 + .70, t0 + .84, t0 + .95; m.mag = (m.t < t0).astype(float)
    s = through([(0, [8.]), (lined, [8.]), (inn, [2.2]), (inn + .04, [2.0], 1), (home, [0.], 1), (9, [0.])], m.t)[:, 0]; m.depth = s
    m.magazine([(0, "eye", (20, 22, -56), (30, -25, 0)), (t0 + .26, "eye", (20, 21, -52), (30, -25, 0)), (t0 + .50, "eye", (28, 10., -27), (28, 8, 36)), (lined, "gun", (-WELL * 8. + np.array([-1.2, .5, 0])), (3, -9, 5)), (lined + .05, "gun", 8., (0, 0, 0)), (9, "gun", 8., (0, 0, 0))])
    w = soft((m.t - lined + .03) / .07); gp = m.Gp + np.einsum("tij,tj->ti", m.GR, -WELL * s[:, None]); m.Mp = m.Mp * (1 - w[:, None]) + gp * w[:, None]; m.MR = np.stack([slerp(a, b, float(x)) for a, b, x in zip(m.MR, m.GR, w)])
    m.new = np.where(m.t < t0 + .24, 0, np.where(m.t < home, np.where(m.t >= lined + .06, 2, 1), 0)); m.mag = np.where(m.t >= home, 1, m.mag); return lined, inn, home


UP = [(.12, (21.8, -8.2, -17.6), (6, 5, 2)), (.32, (25.2, -6.4, -10.0), (17, 26, 33), 1), (.62, (24.8, -7.0, -11.4), (20, 22, 29), 1), (.98, (25.2, -5.7, -9.6), (19, 29, 36), 1)]
KNOCKS = lambda t0: [(t0 - .05, (0, 0, -.9), (0, -4, -2.5), 4.5, .5), (t0 + .75, (.15, 0, .5), (0, 1.6, -1), 7, .5), (t0 + .91, (-.3, -.2, 1.5), (-1., 4.2, -2.6), 5, .38)]


def reload():
    m = Move(2.15); t0 = .34; m.gun([(0, *HIP), *UP, (1.32, (24.2, -6.4, -10.8), (16, 23, 26)), (1.72, (21.6, -8.9, -18.7), (4, 0, -6)), (1.9, *HIP), (2.15, *HIP)], KNOCKS(t0) + [(1.72, (0, 0, -.3), (0, -.9, 0), 5.5, .4)])
    lined, inn, home = fill(m, t0); m.left([(None, 0, "left"), (.10, .46, DOWN, (-3, 5, -4)), (.46, .57, "hold"), (home + .07, 1.74, "left", (1, 5, -3.5))]).finger(.04, 1.72)
    m.press = [("button", t0 - .13, t0 - .03, .12)]; return m.say((.03, "cloth"), (t0 - .02, "magout"), (inn - .07, "magtap"), (home - .015, "magin"), (1.71, "grab"))


def reload_empty():
    """The bolt closed on an empty chamber. With the fresh one home his hand goes up to the handle, draws it all the way and lets it fly: the gun is turned so that he sees it."""
    m = Move(2.75); t0 = .34; take, back, go, B = 1.62, 1.82, 1.85, 7.2
    m.gun([(0, *HIP), *UP, (1.40, (25., -7.2, -12.0), (15, 16, 25)), (take, (25.4, -7.8, -13.4), (13, 11, 24), 1), (back, (22.8, -8.3, -14.2), (15, 14, 27), 1), (go + .16, (25.0, -7.9, -13.4), (12, 10, 20)), (2.34, (21.6, -8.9, -18.7), (4, 0, -6)), (2.5, *HIP), (2.75, *HIP)],
          KNOCKS(t0) + [(take - .02, (.3, 0, 0), (0, .8, 0), 8, .5), (go + .04, (1.1, 0, -.4), (0, -4, -2.4), 6, .34), (2.32, (0, 0, -.3), (0, -.9, 0), 5.5, .4)])
    lined, inn, home = fill(m, t0); pull = [(0, [0.]), (take + .02, [0.], 1), (back, [B], 1)]; m.slide = through(pull + [(9, [B])], m.t)[:, 0]                       # the hand stays back when the bolt flies
    m.left([(None, 0, "left"), (.10, .46, DOWN, (-3, 5, -4)), (.46, .57, "hold"), (home + .05, take, "rack", (-2, 5, -2)), (go + .02, 2.34, "left", (-2, 6, -3))]).finger(.04, 2.32); m.slide = through(pull + [(go, [B], 1), (go + .045, [0.], 1), (9, [0.])], m.t)[:, 0]
    m.press = [("button", t0 - .13, t0 - .03, .12)]; return m.say((.03, "cloth"), (t0 - .02, "magout"), (inn - .07, "magtap"), (home - .015, "magin"), (take + .05, "boltback"), (go + .03, "slidehome"), (2.33, "grab"))


def draw():
    """Up from his side, muzzle first, the free hand catches the wood on the way, then the bolt handle is checked by nobody: it is ready."""
    m = Move(1.0); m.gun([(0, (17, -15, -50), (30, -55, -28)), (.12, (18, -14, -43), (28, -44, -26)), (.42, (21.4, -7.9, -16.6), (4, 8, 2)), (.60, (21.9, -8.9, -18.9), (4, -.6, -6.5)), (.78, *HIP), (1., *HIP)], [(.5, (0, 0, -.35), (0, -1.6, -1), 5, .4)]); still(m)
    m.left([(None, 0, ((30, 13, -42), ((.8, -.3, .4), (-.1, -.6, .8)))), (.10, .52, "left", (-1, 3, -2))]).finger(-1, .62); return m.say((.02, "up"), (.50, "grab"))


gm.MOVES = dict(idle=idle, aim=aim, run=run, draw=draw, reload=reload, reload_empty=reload_empty); gm.SAID["boltback"] = 8
if __name__ == "__main__":
    what, *a = sys.argv[1:] or ["check"]
    if what in ("look", "side"): gm.seen(a[0], [float(x) for x in a[1:]] or [0], f"{D}/{what}_{a[0]}.png", eye=what == "look", extra=1)
    if what == "make": gm.make(tuple(n for n in gm.MOVES if n not in ("aim", "run")), prefix="rifle_", places=(HIP, AIM, RUN), name="Rifle", lined=None)
    if what == "check": gm.check(a or gm.MOVES)
