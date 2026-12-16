"""Makes the lizard move: feet that stand on planned spots, a back that bends like a bow, a neck that keeps the head on its goal, a tail that trails.
Every number is a track over time, so a walk, a charge and a bite all go through build()."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from lizard import *

smooth = lambda x: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip(x, 0, 1)); z = Lizard(); I = z.ix; REST = {e: z.at[I["foot_" + e]] for e in LEGS}; SIDE = dict(fl=1, hl=1, fr=-1, hr=-1)
TOE_R = np.interp(np.arange(15), [0, 1, 4, 9, 14], [39, 35, 25, 13.5, 3.2])          # how thick the tail is
SPOT = {e: V(0, 0, 0) for e in LEGS}


def keys(K, T, soft=1.5):
    """[(frame, value)] -> a smooth track that does not overshoot."""
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import gaussian_filter1d
    t, v = np.array([k[0] for k in K], float), np.array([np.atleast_1d(k[1]) for k in K], float); o = PchipInterpolator(t, v)(np.clip(np.arange(T), t[0], t[-1])) if len(K) > 1 else np.repeat(v, T, 0); o = gaussian_filter1d(o, soft, axis=0, mode="nearest") if soft else o; return o[:, 0] if o.shape[1] == 1 else o


def trail(drive, n, w=9., damp=.62, start=None):
    """Each part of a chain follows the one before it like a weight on a spring. drive [T] -> [T, n], degrees. w: how firm he holds it, may change over time: 9 hangs behind like a rope, 40 and more is a blow."""
    T = len(drive); w_ = np.broadcast_to(np.asarray(w, float), (T,)); o = np.zeros((T, n)); x = np.full(n, drive[0]) if start is None else start.copy(); v = np.zeros(n); sub = 8; dt = 1 / FPS / sub
    for f in range(-90, T):                                         # three seconds before the clip, so that it begins in full swing
        for k in range(sub): d, w = drive[max(f, 0)], w_[max(f, 0)]; goal = np.concatenate([[d], x[:-1]]); v += (w * w * (goal - x) - 2 * damp * w * v) * dt; x = x + v * dt
        if f >= 0: o[f] = x
    return o


def steps(T, lands, stand):
    """lands: {leg: [(frame it lands, (x, y), yaw)]}, the first one long before the clip; stand: {leg: frames from landing to lifting} or a list of them."""
    out = {}
    for e in LEGS:
        L = lands[e]; s = stand[e] if isinstance(stand, dict) else stand; s = [s] * len(L) if np.isscalar(s) else s; p = np.zeros((T, 3)); yaw = np.zeros(T); air = np.zeros(T); off = np.zeros(T); on = np.zeros(T, bool)
        for k, (a, at, y) in enumerate(L):
            up = a + s[k] if k + 1 < len(L) else 1e9; nxt = L[k + 1] if k + 1 < len(L) else None
            for f in range(max(0, int(np.ceil(a))), T):
                if f < up: p[f, :2] = at; yaw[f] = y; on[f] = True; r_ = min(.28 * s[k], 9); off[f] = np.clip((f - (up - r_)) / r_, 0, 1) if up < 1e8 else 0          # the heel comes up before the foot does
                elif nxt and f < nxt[0]:
                    u = (f - up) / (nxt[0] - up); x = smooth(u * .94 + .03); far = np.linalg.norm(np.subtract(nxt[1], at)); p[f, :2] = np.array(at) * (1 - x) + np.array(nxt[1]) * x + [SIDE[e] * np.sin(np.pi * u) * min(9, .08 * far), 0]; yaw[f] = y + (nxt[2] - y) * x; air[f] = u; off[f] = 1.; p[f, 2] = np.sin(np.pi * u ** .85) ** 1.35 * min(26, 13 + .09 * far)
        out[e] = dict(p=p, yaw=yaw, air=air, off=off, on=on)
    return out


def build(T, tr, feet, tail=None):
    """tr: tracks [T] in degrees and cm: at (T, 2) middle of the body, head (which way he goes), up, pitch, roll, hip, chest (how far pelvis and shoulders turn against his way), arch, neck (yaw), neck_up, look, nod, tilt, jaw, tail, tail_up."""
    g = lambda k, d=0.: np.broadcast_to(np.asarray(tr.get(k, d), float), (T,)); at = np.asarray(tr["at"], float); way = g("head"); R = np.repeat(np.eye(3)[None, None], T, 0).repeat(len(z.names), 1); Q = np.zeros((T, len(z.names), 3)); short = {e: np.zeros(T) for e in LEGS}
    wave = trail(way + g("hip") + g("tail"), 14, g("grip", 9.)) if tail is None else tail; lift = trail(g("tail_up") - .35 * g("pitch"), 14, 10, .7); yaw_chest = way + g("chest")
    for f in range(T):
        P, C = way[f] + g("hip")[f], yaw_chest[f]; pit, rol = g("pitch")[f], g("roll")[f]; R[f, I["pelvis"]] = rz(P) @ rx(pit) @ ry(rol * .6)
        for k, n in enumerate(SPINE): u = (k + 1) / 5; R[f, I[n]] = rz(P + (C - P) * smooth(u * .9 + .05)) @ rx(pit + g("arch")[f] * (u - .5) * 2 + g("chest_up")[f] * u ** 2) @ ry(rol * (.6 + .4 * u))
        look, nod = C + g("neck")[f] + g("look")[f], 0.
        for k, n in enumerate(NECK):
            u = (k + 1) / 5; bend = C + (way[f] + g("neck")[f] - C) * smooth(u); S = np.sin(np.pi * u); R[f, I[n]] = rz(bend) @ rx(pit * (1 - u) + g("chest_up")[f] * (1 - u) + g("neck_up")[f] * (1.15 - .75 * u) + g("crane")[f] * S)
        R[f, I["head"]] = rz(way[f] + g("neck")[f] + g("look")[f]) @ rx(g("nod")[f]) @ ry(g("tilt")[f]); R[f, I["jaw"]] = R[f, I["head"]] @ rx(21 - g("jaw")[f])          # at rest the mouth is 21 degrees open
        for k, n in enumerate(TAIL): R[f, I[n]] = rz(wave[f, k]) @ rx(-lift[f, k])
        for s, q in (("l", 1), ("r", -1)):
            e = "f" + s; d = rz(-C) @ np.append(feet[e]["p"][f, :2] - at[f], 0); R[f, I["shoulder_" + e]] = R[f, I["chest"]] @ rz(q * np.clip((d[1] - REST[e][1]) / 60, -1, 1) * 11)
        X = z.fk(R[f], np.zeros(3)); m = (X[I["pelvis"]] + X[I["chest"]]) / 2; r0 = (z.at[I["pelvis"]] + z.at[I["chest"]]) / 2; X += np.array([at[f, 0], at[f, 1], r0[2] + g("up")[f]]) - m + [0, 0, 0] + rz(way[f]) @ np.array([0, r0[1], 0])
        for e in LEGS:
            F = feet[e]; q = SIDE[e]; a = I["foot_" + e]; turn = rz(F["yaw"][f]); u, off = F["air"][f], smooth(F["off"][f]); heel = 34 * off if u == 0 else 34 * (1 - smooth(u / .45)) - 16 * np.sin(np.pi * np.clip((u - .4) / .6, 0, 1)); foot = turn @ rx(-heel); ball = V(0, -20 if e[0] == "f" else -27, -REST[e][2] + 3)
            goal = np.array([F["p"][f, 0], F["p"][f, 1], REST[e][2] + F["p"][f, 2]]) + turn @ ball - foot @ ball          # it rolls over the toes
            curl = -22 * np.sin(np.pi * np.clip(u / .7, 0, 1)) + 10 * np.sin(np.pi * np.clip((u - .55) / .45, 0, 1)) if u > 0 else 0.
            for t in range(1, 6): R[f, I[f"toe{t}a_{e}"]] = turn @ rx(-heel * .5 * smooth(u / .22) + curl * .6); R[f, I[f"toe{t}b_{e}"]] = turn @ rx(curl)
            G = "chest" if e[0] == "f" else "pelvis"; knee = rz(C if e[0] == "f" else P) @ (V(q, .38, .42) if e[0] == "f" else V(q * .95, -.5, .5)); short[e][f] = z.leg(R[f], X, e, goal, foot, knee)
        # the tail lies on the ground at most, never in it
        for k in range(13):
            n, c = I[TAIL[k]], I[TAIL[k + 1]]; X[n] = X[n] if k == 0 else X[I[TAIL[k - 1]]] + R[f, I[TAIL[k - 1]]] @ z.off[n]; d = R[f, n] @ z.off[c]; low = TOE_R[k + 1] * .95 + 1 - (X[n][2] + d[2])
            if low > 0: L = np.linalg.norm(d); now = np.arcsin(np.clip(d[2] / L, -1, 1)); need = np.arcsin(np.clip((d[2] + low) / L, -1, 1)); R[f, n] = rz(wave[f, k]) @ rx(-np.degrees(need - now)) @ rz(-wave[f, k]) @ R[f, n]; d = R[f, n] @ z.off[c]
            X[c] = X[n] + d
        Q[f] = X
    return R, Q, short


def skin(R, Q, light=4.):
    """[T, V, 3] of a light copy of his skin, and its faces."""
    global _B
    if "_B" not in globals():
        d = np.load(OUT + "/body.npz", allow_pickle=True); _, first, cell = np.unique((d["v"] / light).round().astype(int), axis=0, return_index=True, return_inverse=True); t = cell.ravel()[d["t"]]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; _B = (d["v"][first].astype(float), t, np.vectorize(lambda n: I[n])(d["bones"][d["who"][first]]), d["how"][first].astype(float))
    v, t, who, how = _B; o = np.zeros((len(R), len(v), 3))
    for k in range(4): j = who[:, k]; o += how[:, k:k + 1] * (np.einsum("tvij,vj->tvi", R[:, j], v - z.at[j]) + Q[:, j])
    return o, t


def check(R, Q, feet, short):
    """The same questions as for the giant: under the floor, sliding, hovering, stretched."""
    v = np.concatenate([skin(R[k:k + 20], Q[k:k + 20])[0] for k in range(0, len(R), 20)]); j = _B[2][np.arange(len(_B[0])), _B[3].argmax(1)]; name = np.array(z.names)[j]; o = {}
    for e in LEGS:
        m = np.array([n.endswith("_" + e) and n.startswith(("foot", "toe")) for n in name]); low = v[:, m, 2].min(1); tip = Q[:, I[f"toe3b_{e}"], :2]; on = feet[e]["on"] & (feet[e]["off"] < .02); s = np.linalg.norm(np.diff(tip, axis=0), axis=1)[on[1:] & on[:-1]].sum(); o[e] = f"lowest {low.min():.1f} highest {low.max():.1f} standing at {low[feet[e]['on']].max() if feet[e]['on'].any() else 0:.1f} slid {s:.1f} short {short[e].max():.1f}@{short[e].argmax()}"
    for part, st in (("belly", ("pelvis", "spine", "chest")), ("tail", ("tail",)), ("head", ("head", "jaw"))): m = np.array([n.startswith(st) for n in name]); low = v[:, m, 2].min(1); o[part] = f"lowest {low.min():.1f}@{low.argmin()}"
    a = np.linalg.norm(np.diff(Q, 3, axis=0), axis=2); o["jolt"] = f"{a.max():.1f} cm at frame {a.max(1).argmax()} in {z.names[a.max(0).argmax()]}"; return o


def shots(name, R, Q, at, side=(-760, -330, 260), lens=34, tall=85, px=640, cols=3, man=None, lead=0.):
    """Pictures of some frames in a grid, the camera goes along with him."""
    import glob, subprocess
    from PIL import Image
    from scipy.ndimage import gaussian_filter1d
    v, t = skin(R[at], Q[at]); c = (Q[:, I["pelvis"]] + Q[:, I["chest"]]) / 2; c = gaussian_filter1d(c, 6, axis=0, mode="nearest")[at]; c[:, 2] = 0; out = f"{OUT}/shot_{name}"; [os.remove(x) for x in glob.glob(out + "_*.png")]
    d = dict(v=v.astype(np.float32), t=t, cam=c + side, look=c + [0, 40 - lead, tall], out=out, w=px, h=px * 9 // 16, lens=lens, samples=12)
    if man is not None: d["man"] = man
    np.savez(out + ".npz", **d); r = subprocess.run([os.path.expanduser("~/.local/bin/blender"), "-b", "--factory-startup", "--python-exit-code", "3", "--python", os.path.dirname(os.path.abspath(__file__)) + "/creature_look.py", "--", out + ".npz"], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}); f = sorted(glob.glob(out + "_*.png")); assert len(f) == len(at), r.stdout[-800:] + r.stderr[-800:]
    ims = [Image.open(x).convert("RGB") for x in f]; w, h = ims[0].size; o = Image.new("RGB", (w * cols, h * -(-len(ims) // cols))); [o.paste(i, (w * (k % cols), h * (k // cols))) for k, i in enumerate(ims)]; o.save(f"{OUT}/s_{name}.png"); [os.remove(x) for x in f + [out + ".npz"]]; return f"{OUT}/s_{name}.png"


def walk(T, period=48., duty=.68, stride=195., bend=(15, 13), begin=0, low=0., phase=dict(hl=0., fr=.92, hr=.5, fl=.42), start=(0., 0.), wide=(0., 0.)):
    """A walk straight ahead. Returns tracks and feet; add to the tracks before build()."""
    t = np.arange(T); v = stride / period; at = np.stack([np.full(T, start[0]), start[1] - v * (t - begin)], 1); ph = lambda e: 2 * np.pi * (t / period - phase[e]); lands = {}
    for e in LEGS:
        L = []
        for n in range(-3, int(T / period) + 3): a = (n + phase[e]) * period; m = a + duty * period / 2; L.append((a, ((REST[e][0] + SIDE[e] * wide[e[0] == "h"]) + start[0] - SIDE[e] * low * .0, start[1] - v * (m - begin) + REST[e][1]), SIDE[e] * -9 if e[0] == "f" else SIDE[e] * -6))
        lands[e] = L
    hip = -bend[0] * np.cos(ph("hl")); chest = bend[1] * np.cos(ph("fr")); lag = lambda x, f: np.interp(t - f, t, x, period=None)
    tr = dict(at=at + np.stack([3.5 * np.sin(ph("hl") + .6), 0 * t], 1), hip=hip, chest=chest, up=-4 - low + 2.2 * np.cos(2 * ph("hl") + .5), roll=3.2 * np.sin(ph("hl") + .3), pitch=1.2 * np.cos(2 * ph("hl") - .6), neck=-.0 + 5.5 * np.cos(ph("fr") - .9), look=-2.5 * np.cos(ph("fr") - 1.6), neck_up=-9 + 2.2 * np.cos(2 * ph("fr") - .8), nod=-3 + 1.8 * np.cos(2 * ph("fr") - 1.6), jaw=3., tail_up=0 * t)
    return tr, steps(T, lands, duty * period)


def stand(T, moves=None, at=(0., 0.), head=0.):
    """He stands; moves: {leg: [(lifts, lands, (x, y) from its place at rest, yaw)]}. Places are in the world."""
    lands, st = {}, {}
    for e in LEGS:
        L = [(-9999, (REST[e][0] + at[0], REST[e][1] + at[1]), SIDE[e] * (-9 if e[0] == "f" else -6))]; s = []
        for up, down, d, y in (moves or {}).get(e, []): s.append(up - L[-1][0]); L.append((down, (REST[e][0] + at[0] + d[0], REST[e][1] + at[1] + d[1]), SIDE[e] * (-9 if e[0] == "f" else -6) + y))
        lands[e] = L; st[e] = s + [1e9]
    return steps(T, lands, st)


def round_(e, deg, move=(0, 0)):
    """Where a foot stands when he has turned by so many degrees, from its place at rest."""
    q = rz(deg) @ np.append(REST[e][:2], 0); return (q[0] - REST[e][0] + move[0], q[1] - REST[e][1] + move[1])


def breath(T, every=96, deep=1.): t = np.arange(T); return deep * np.sin(2 * np.pi * t / every)


# ---------------------------------------------------------------- his moves
def m_walk():
    T = 193; tr, feet = walk(T); return T, tr, feet, dict(lands=sorted(round(a) for e in LEGS for a in ((n + dict(hl=0., fr=.92, hr=.5, fl=.42)[e]) * 48 for n in range(-1, 5)) if 0 <= a < T))


def m_charge(WIDE=(-10, 24), fp=.45):
    """Runs with the diagonal feet together and his belly off the ground; the back bends twice as far as in the walk."""
    T = 85; ph = dict(hl=0., fr=.5 + fp, hr=.5, fl=fp); tr, feet = walk(T, 21., .44, 345., (23, 19), phase=ph, wide=WIDE); tr["up"] = tr["up"] + 7; tr["neck_up"] = tr["neck_up"] + 4; tr["nod"] = tr["nod"] - 4; tr["jaw"] = keys([(0, 6), (30, 14), (70, 26)], T); tr["tail_up"] = np.full(T, 7.); return T, tr, feet, dict(lands=sorted(round((n + ph[e]) * 21) for e in LEGS for n in range(0, 5) if (n + ph[e]) * 21 < T))


def m_threat():
    """Hears something: the head comes up and round first, the body after it. Then up on straight arms, mouth wide, a hiss that shakes him."""
    T = 190; K = lambda *k: keys(k, T, 2.); t = np.arange(T); on = np.interp(t, [92, 104, 138, 152], [0, 1, 1, 0]); shiver = on * np.sin(t * 2.1) * 1.1
    tr = dict(at=np.stack([K((0, 0), (50, 4), (80, -2), (190, 0)), K((0, 0), (40, 2), (74, 26), (96, -14), (140, -8), (189, 0))], 1), head=0 * t, hip=K((0, 5), (50, 4), (84, -5), (189, 3)), chest=K((0, -7), (30, -4), (60, 9), (100, -3), (150, 2), (189, -4)), up=-5 + 1.2 * breath(T) + K((0, 0), (70, -9), (98, 8), (140, 7), (189, 0)), pitch=K((0, 0), (70, -2), (98, 7), (142, 6), (189, 0)), chest_up=K((0, 0), (72, -3), (99, 8), (142, 7), (189, 0)), roll=K((0, 2), (60, -2), (100, 1.5), (189, 1)),
              neck=K((0, 34), (14, 34), (32, -20), (60, -14), (90, 0), (189, 0)) + shiver, look=K((0, 8), (12, 8), (24, -16), (60, -4), (90, 0), (189, 0)), neck_up=K((0, -14), (14, -14), (34, 22), (74, 4), (98, 40), (140, 36), (189, -4)), crane=K((0, 0), (74, 16), (98, -8), (189, 0)), nod=K((0, -14), (16, -12), (34, 6), (74, -16), (92, -6), (104, 10), (140, 6), (189, -5)), tilt=K((0, 0), (40, 7), (70, 3), (95, 0), (189, 0)) + shiver * 1.5,
              jaw=K((0, 3), (80, 3), (101, 52), (136, 47), (150, 12), (189, 3)) + shiver * 1.4, tail=K((0, -16), (40, -10), (74, 22), (96, -18), (120, 14), (146, -12), (189, 6)), tail_up=K((0, 0), (80, 2), (100, 12), (140, 9), (189, 0)))
    feet = stand(T, dict(fr=[(66, 80, (-12, -26), 4)], fl=[(84, 97, (12, -20), -4)], hl=[(52, 66, (8, 20), 0)])); return T, tr, feet, dict(lands=[80, 97], roar=101)


def m_bite():
    """Weight back and the neck folds like a spring; it opens before the mouth arrives; the mouth shuts at the far end; then he tears."""
    T = 135; K = lambda *k: keys(k, T, 1.2); t = np.arange(T); tear = np.interp(t, [52, 57, 84, 92], [0, 1, 1, 0]) * np.sin((t - 52) * 2 * np.pi / 15)
    tr = dict(at=np.stack([K((0, 0), (36, 6), (48, 0), (134, 0)), K((0, 0), (34, 52), (41, 46), (50, -108), (59, -124), (90, -116), (128, -46), (134, -46))], 1), head=0 * t, hip=K((0, 3), (36, 10), (49, -8), (90, 4), (134, -3)) + 2 * tear, chest=K((0, -4), (36, -14), (49, 9), (90, -4), (134, 4)) - 7 * tear, up=-5 + breath(T) + K((0, 0), (36, -20), (47, 2), (56, -10), (92, -8), (134, 0)), pitch=K((0, 0), (36, 5), (47, -3), (60, -4), (134, 0)), roll=5 * tear,
              neck=K((0, 4), (34, 20), (41, 16), (49, 0), (134, 0)) + 17 * tear, look=K((0, 0), (34, -20), (41, -16), (49, 0), (134, 0)) + 12 * tear, neck_up=K((0, -8), (36, 44), (41, 42), (49, -16), (60, -26), (90, -20), (134, -8)), crane=K((0, 0), (36, -26), (41, -24), (49, 6), (134, 0)), nod=K((0, -4), (34, -22), (43, -4), (49, 4), (56, -16), (90, -12), (134, -4)), tilt=K((0, 0), (49, 0), (134, 0)) + 16 * tear,
              jaw=K((0, 3), (34, 8), (40, 22), (46, 56), (49, 52), (52, 9), (90, 9), (96, 20), (104, 3), (134, 3)), tail=K((0, 6), (36, -20), (48, 16), (70, -10), (134, 6)) - 8 * tear, tail_up=K((0, 0), (36, -2), (48, 12), (70, 0), (134, 0)))
    feet = stand(T, dict(fl=[(6, 18, (4, 30), 0), (42, 50, (6, -118), 0), (98, 112, (0, -46), 0)], fr=[(18, 30, (-4, 34), 0), (43, 52, (-10, -134), 0), (112, 126, (0, -46), 0)], hl=[(48, 61, (6, -104), 0), (119, 132, (0, -46), 0)], hr=[(44, 55, (-4, -112), 0), (104, 118, (0, -46), 0)])); return T, tr, feet, dict(lands=[51], bite=51)


def m_tail(fl_=114, fr_=98, hr_=117, hl_=101, home=130, GRIP=36):
    """Looks back over his shoulder, winds the tail up on one side, and the hips throw it round. The tip arrives last and fastest."""
    T = 150; K = lambda *k: keys(k, T, 1.4); t = np.arange(T)
    W = -46          # how far round he ends up
    tr = dict(at=np.stack([K((0, 0), (40, 8), (60, -6), (84, -8), (149, 0)), K((0, 0), (40, -8), (60, -16), (149, 0))], 1), head=K((0, 0), (38, 10), (46, 10), (64, W), (90, W), (home, 0), (149, 0)), hip=K((0, 3), (38, 15), (46, 16), (60, -15), (84, -8), (136, 2), (149, 3)), chest=K((0, -3), (38, -13), (46, -14), (62, 14), (90, 4), (149, -3)), up=-5 + breath(T) + K((0, 0), (40, -12), (54, -5), (66, -13), (96, -5), (149, 0)), roll=K((0, 0), (40, 6), (58, -8), (80, -3), (149, 0)), pitch=K((0, 0), (42, -3), (58, 3), (149, 0)),
              neck=K((0, 0), (26, 46), (44, 50), (62, 44), (92, 34), (138, 0), (149, 0)), look=K((0, 0), (22, 22), (46, 24), (64, 18), (90, 8), (149, 0)), neck_up=K((0, -8), (30, 14), (60, 4), (149, -8)), nod=K((0, -4), (30, -2), (149, -4)), tilt=K((0, 0), (30, -8), (62, 4), (149, 0)), jaw=K((0, 3), (40, 8), (54, 34), (70, 26), (96, 3), (149, 3)),
              tail=K((0, 4), (34, 42), (44, 46), (55, -34), (70, -30), (100, 8), (149, 4)), grip=K((0, 9), (26, 9), (44, 22), (52, GRIP), (66, GRIP), (84, 14), (110, 9), (149, 9)), tail_up=K((0, 0), (40, 12), (50, 9), (60, 2), (72, 4), (92, 1), (149, 0)))
    feet = stand(T, dict(hr=[(42, 52, round_("hr", W * .55), W * .55), (60, 69, round_("hr", W), W), (hr_, hr_ + 14, (0, 0), 0)], hl=[(50, 60, round_("hl", W), W), (hl_, hl_ + 13, (0, 0), 0)], fl=[(43, 53, round_("fl", W * .6), W * .6), (64, 74, round_("fl", W), W), (fl_, fl_ + 13, (0, 0), 0)], fr=[(53, 63, round_("fr", W), W), (fr_, fr_ + 13, (0, 0), 0)])); return T, tr, feet, dict(lands=[60], sweep=60)


def m_hurt():
    """Hit on the left shoulder: it gives way first, the head is thrown round and comes back last; two steps catch him; a short angry hiss; he limps on it."""
    T = 115; K = lambda *k: keys(k, T, .8); t = np.arange(T); shake_ = np.interp(t, [40, 44, 58, 64], [0, 1, 1, 0]) * np.sin((t - 40) * 2 * np.pi / 9)
    tr = dict(at=np.stack([K((0, 0), (10, 0), (15, -20), (26, -38), (60, -34), (114, -34)), K((0, 0), (10, 0), (16, 16), (28, 34), (70, 28), (114, 28))], 1), head=K((0, 0), (10, 0), (24, -9), (60, -5), (114, -4)), hip=K((0, 4), (12, 4), (28, -6), (70, 2), (114, 2)), chest=K((0, -4), (10, -4), (16, 12), (30, 7), (70, -2), (114, -3)), up=-5 + breath(T) + K((0, 0), (10, 0), (18, -22), (34, -8), (60, -6), (114, -3)), roll=K((0, 0), (10, 0), (16, -9), (30, 4), (60, 2), (114, 1)), pitch=K((0, 0), (10, 0), (18, -5), (36, 2), (114, 0)),
              neck=K((0, 10), (10, 10), (20, -38), (36, 14), (60, 10), (114, 6)) + 8 * shake_, look=K((0, 4), (11, 4), (23, -22), (38, 14), (60, 6), (114, 4)) + 10 * shake_, neck_up=K((0, -4), (10, -4), (19, 16), (34, 24), (60, 20), (114, -2)), nod=K((0, -6), (11, -6), (20, 16), (34, -6), (60, 0), (114, -6)), tilt=K((0, 0), (11, 0), (21, 22), (38, -6), (60, 0), (114, 0)) + 14 * shake_, jaw=K((0, 3), (11, 3), (18, 30), (30, 14), (42, 40), (58, 34), (72, 6), (114, 3)),
              tail=K((0, 6), (12, 6), (22, -26), (40, 18), (70, -6), (114, 4)), tail_up=K((0, 0), (12, 0), (24, 10), (50, 3), (114, 0)))
    feet = stand(T, dict(fr=[(13, 23, (-44, 26), -8)], hr=[(19, 30, (-38, 34), -6)], fl=[(27, 40, (-26, 34), -4)], hl=[(38, 50, (-32, 28), -4)])); return T, tr, feet, dict(lands=[23, 30], hit=11)


MOVES = dict(hurt=m_hurt, walk=m_walk, charge=m_charge, threat=m_threat, bite=m_bite, tail=m_tail)
PICS = dict(hurt=(0, 12, 16, 20, 24, 30, 36, 44, 52, 62, 80, 114), walk=range(0, 48, 4), charge=range(21, 63, 4), threat=(0, 24, 34, 60, 76, 90, 100, 110, 130, 150, 170, 189), bite=(0, 20, 36, 42, 46, 49, 52, 58, 64, 72, 100, 134), tail=(0, 24, 44, 50, 54, 58, 62, 66, 72, 84, 110, 149)); VIEW = dict(hurt=dict(side=(620, -620, 230), lens=30), tail=dict(side=(-560, 900, 560), lens=26), bite=dict(side=(-760, -420, 230), lens=30, lead=60))

if __name__ == "__main__":
    for n in [a for a in sys.argv[1:] if a in MOVES] or MOVES:
        T, tr, feet, at = MOVES[n](); R, Q, short = build(T, tr, feet); print(n, T, at); [print("   ", k, v) for k, v in check(R, Q, feet, short).items()]; np.savez_compressed(f"{OUT}/{n}.npz", R=R, Q=Q, at=str(at))
        if "nopics" not in sys.argv: print("   ", shots(n, R, Q, [min(f, T - 1) for f in PICS[n]], **VIEW.get(n, {})), flush=True)
