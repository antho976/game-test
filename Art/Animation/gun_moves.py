"""First-person moves of a pistol, made the way round that works: the gun's path first, then the hands tied to the gun, the magazine or the slide, then the arms.
    $PY Art/Animation/gun_moves.py look reload 0 .2 .4 ...     pictures through his eyes at those seconds
    $PY Art/Animation/gun_moves.py make                        every clip as tracks for the engine, with the curves the gun's own parts follow
    $PY Art/Animation/gun_moves.py check                       numbers
Places are (forward, left, up) in cm from the eye. Turns are degrees: yaw to the left, pitch muzzle up, roll top to the right."""
import json, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
import grasp, gun_scene, rig
from grasp import WELL
from rig import rv2m, slerp, unit
D = grasp.D; FPS = 60; C = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]])      # eye axes -> the rig's
EYE = np.array([0, -21., 171.5]); FOV = 64.


def turn(y, p, r): y, p, r = np.radians([y, p, r]); return rv2m(np.array([0, 0, 1.]) * y) @ rv2m(np.array([0, -1., 0]) * p) @ rv2m(np.array([1., 0, 0]) * r)
def soft(u): u = np.clip(u, 0, 1); return u * u * u * (10 - 15 * u + 6 * u * u)


def through(keys, t):
    """Keys (second, values, stop?): passes each one without slowing down unless it is a stop."""
    ts = np.array([k[0] for k in keys], float); v = np.array([k[1] for k in keys], float); n = len(ts); m = np.zeros_like(v)
    for i in range(1, n - 1):
        if len(keys[i]) > 2 and keys[i][2]: continue
        a, b = (v[i] - v[i - 1]) / (ts[i] - ts[i - 1]), (v[i + 1] - v[i]) / (ts[i + 1] - ts[i]); h0, h1 = ts[i] - ts[i - 1], ts[i + 1] - ts[i]; m[i] = np.where(a * b > 0, (a * h1 + b * h0) / (h0 + h1), 0); m[i] = np.sign(m[i]) * np.minimum(np.abs(m[i]), 2.4 * np.minimum(np.abs(a), np.abs(b)))
    i = np.clip(np.searchsorted(ts, t, "right") - 1, 0, n - 2); h = (ts[i + 1] - ts[i])[:, None]; u = np.clip((t[:, None] - ts[i][:, None]) / h, 0, 1)
    return v[i] * (2 * u ** 3 - 3 * u ** 2 + 1) + m[i] * h * (u ** 3 - 2 * u ** 2 + u) + v[i + 1] * (3 * u ** 2 - 2 * u ** 3) + m[i + 1] * h * (u ** 3 - u ** 2)


def knock(t, at, hz=7., damp=.32, rise=.02):
    """What a push at a moment leaves behind: out fast, back past the middle, done. Its highest point is 1."""
    s = np.maximum(t - at, 0); w = 2 * np.pi * hz; y = np.exp(-damp * w * s) * np.sin(w * np.sqrt(1 - damp ** 2) * s); s0 = np.linspace(0, 1 / hz, 200); top = (np.exp(-damp * w * s0) * np.sin(w * np.sqrt(1 - damp ** 2) * s0)).max(); return y / top


HIP = ((32, -7.8, -12.6), (3.5, 1.5, -4)); AIM = ((39, 0, -8.62), (0, 0, 0)); RAISED = ((32.5, -4, -7.2), (17, 24, 27))
g = np.load(D + "/grips.npz"); GRIP = {n: (g[f"{n}/H"], g[f"{n}/p"], g[f"{n}/a"]) for n in ("right", "ready", "left", "hold", "push", "rack", "button", "catch", "over")}; OPEN = np.radians([8, 2, 14, 8, 10, 0, 16, 9, 12, 0, 18, 10, 14, 0, 20, 12, 0, 0, 0, 8, 8.]); REST = np.radians([24, 2, 32, 18, 30, 0, 36, 20, 34, 0, 38, 22, 36, 0, 38, 22, 0, 0, 0, 14, 14.])


class Move:
    def __init__(self, seconds):
        self.T = 2 * int(round(seconds * FPS / 2)) + 1      # an even number of frames: the engine keeps clips at 30 a second too, and an odd one brings the editor down
        self.t = np.arange(self.T) / FPS; n = self.T; self.slide = np.zeros(n); self.trigger = np.zeros(n); self.hammer = np.zeros(n); self.mag = np.ones(n); self.new = np.zeros(n); self.events = []; self.tail = []; self.Mg = None; self.right = np.repeat(GRIP["right"][2][None], n, 0)
    def gun(self, keys, knocks=()):
        """keys: (second, place, turn, stop?). knocks: (second, place, turn, hz, damping) on top."""
        x = through([(k[0], (*k[1], *k[2]), *k[3:]) for k in keys], self.t)
        for at, p, r, *how in knocks: x = x + knock(self.t, at, *how)[:, None] * np.array([*p, *r])
        self.x = x; self.Gp = x[:, :3]; self.GR = np.stack([turn(*v) for v in x[:, 3:]]); return self
    def magazine(self, keys):
        """The fresh one: (second, 'eye' or 'gun', place or how far out of the well, turn)."""
        pose = []
        for k in keys:
            p, R = (np.repeat(np.array(k[2], float)[None], self.T, 0), np.repeat(turn(*k[3])[None], self.T, 0)) if k[1] == "eye" else (None, None)
            if k[1] == "gun": o = np.array(k[2], float) if np.ndim(k[2]) else -WELL * k[2]; p = self.Gp + np.einsum("tij,j->ti", self.GR, o); R = self.GR @ turn(*k[3])
            pose.append((k[0], p, R))
        self.Mp, self.MR = self.mix(pose); return self
    def mix(self, pose, bulge=None):
        p = pose[0][1].copy(); R = pose[0][2].copy(); ts = np.array([x[0] for x in pose])
        # speed carries on through the middle keys: the share of each key is a smooth bump, not a stop at each one
        w = through([(a, np.eye(len(pose))[i]) for i, a in enumerate(ts)], self.t) if len(pose) > 2 else np.stack([1 - soft((self.t - ts[0]) / (ts[1] - ts[0])), soft((self.t - ts[0]) / (ts[1] - ts[0]))], 1)
        for t in range(self.T):
            k = np.flatnonzero(w[t] > 1e-6); p[t] = sum(w[t, i] * pose[i][1][t] for i in k) / w[t, k].sum(); Q = pose[k[0]][2][t]; s = w[t, k[0]]
            for i in k[1:]: s += w[t, i]; Q = slerp(Q, pose[i][2][t], w[t, i] / s)
            R[t] = Q
        return p, R
    def place(self, what):
        """Where the left hand bone is when it has hold of something: every frame, as the eye sees it."""
        if isinstance(what, tuple): return np.repeat(np.array(what[0], float)[None], self.T, 0), np.repeat(self.hand_turn(*what[1])[None], self.T, 0)
        name, off = (what.split("+") + [0])[:2]; H, p, _ = GRIP[name]; Bp, BR = (self.Mp, self.MR) if name == "hold" else (self.Gp, self.GR); o = np.repeat(p[None], self.T, 0)
        if name == "rack": o = o + np.array([-1., 0, 0]) * self.slide[:, None]
        return Bp + np.einsum("tij,tj->ti", BR, o), BR @ H
    def hand_turn(self, fingers, palm): return rig.frame(unit(np.array(fingers, float)), np.array(palm, float)) @ LEFT.palm["l"].T
    def left(self, keys, smooth=1.):
        """keys: (second he lets go, second he has the next one, what, how far the way bows out (forward, left, up)). The first: (None, 0, what)."""
        p, R = self.place(keys[0][2]); fa = GRIP[keys[0][2]][2] if isinstance(keys[0][2], str) else REST; A = np.repeat(fa[None], self.T, 0)
        for go, has, what, *more in keys[1:]:
            bow = np.array(more[0] if more else (0, 0, 0), float); q, Q = self.place(what); b = GRIP[what][2] if isinstance(what, str) else more[1] if len(more) > 1 else REST; u = (self.t - go) / (has - go); w = soft(u); m = u > 0; wr = soft(np.clip(u * 1.12, 0, 1)); lift = np.where((u > 0) & (u < 1), np.sin(np.pi * np.clip(u, 0, 1)) ** 2, 0)
            p = np.where(m[:, None], p * (1 - w[:, None]) + q * w[:, None] + lift[:, None] * bow, p); R = np.stack([slerp(R[k], Q[k], float(wr[k])) if m[k] else R[k] for k in range(self.T)])
            # the fingers open as soon as he lets go, the little finger first, and close in the last part of the way
            for f in range(5):
                s = slice(4 * f, 4 * f + 4) if f < 4 else slice(16, 21); d = .02 * (3 - f) if f < 4 else 0.; o = soft((self.t - go - d * .5) / .09); c = soft((self.t - (has - .13 + d * .6)) / .14); far = OPEN[s] if isinstance(what, str) else b[s]; now = A[:, s] * (1 - o[:, None]) + far * o[:, None]; A[:, s] = now * (1 - c[:, None]) + b[s] * c[:, None]
        self.Lp, self.LR, self.La = p, R, A; return self
    def finger(self, off, on):
        """The trigger finger lies along the frame between these moments."""
        w = soft((self.t - off) / .1) * (1 - soft((self.t - on) / .12)); self.right = GRIP["right"][2] * (1 - w[:, None]) + GRIP["ready"][2] * w[:, None]; return self
    def say(self, *ev): self.events = sorted(ev); return self


class Arms:
    """His own body, shoulders where they are, arms solved to the hands. The elbow goes where the wrist bends least."""
    def __init__(self, r):
        self.r = r; i = r.ix; self.lr0 = r.lr.copy(); G, Q = r.rest[0][0], r.rest[1][0]; self.G, self.Q = G, Q; self.h = {s: grasp.Hand(r, s) for s in "lr"}; self.low = {}
        for s in "lr": self.low[s] = [k for k in range(len(r.names)) if self.under(k, i["upperarm_" + s])]
        # which of the two twist bones is nearer the hand
        self.tw = {s: [(i[f"lowerarm_twist_0{k}_{s}"], float(np.clip(np.linalg.norm(Q[i[f"lowerarm_twist_0{k}_{s}"]] - Q[i["lowerarm_" + s]]) / np.linalg.norm(Q[i["hand_" + s]] - Q[i["lowerarm_" + s]]), 0, 1))) for k in (1, 2)] for s in "lr"}
    def under(self, b, top):
        while b >= 0:
            if b == top: return True
            b = self.r.parent[b]
        return False
    def to_rig(self, p, R): return EYE + p @ C.T, C @ R
    def solve(self, mv, forward=0., down=0.):
        r, i = self.r, self.r.ix; T = mv.T; lr = np.repeat(self.lr0[None], T, 0); lp = np.repeat(r.lp[None], T, 0); Hr, pr, _ = GRIP["right"]; rp, rR = mv.Gp + np.einsum("tij,j->ti", mv.GR, pr), mv.GR @ Hr; out = {}
        for s, (p, R, a) in dict(r=(rp, rR, mv.right), l=(mv.Lp, mv.LR, mv.La)).items():
            p, R = self.to_rig(p, R); S0 = self.Q[i["upperarm_" + s]]; neck = self.Q[i["clavicle_" + s]]; L = r.length[s] if hasattr(r, "length") else None; l1, l2 = np.linalg.norm(r.lp[i["lowerarm_" + s]]), np.linalg.norm(r.lp[i["hand_" + s]]); side = 1 if s == "l" else -1
            # the shoulder goes along with a long reach
            d = p - S0; far = np.linalg.norm(d, axis=1); need = np.clip(far - .9 * (l1 + l2), 0, 7)[:, None] * unit(d); need = gaussian_filter1d(need + np.array([0, -1.5, .6]), 3, axis=0, mode="nearest"); cR = np.stack([self.swing(S0 - neck, S0 + n - neck) for n in need]); S = neck + np.einsum("tij,j->ti", cR, S0 - neck)
            d = p - S; u = unit(d); far = np.clip(np.linalg.norm(d, axis=1), 12, (l1 + l2) * .997); ca = (l1 ** 2 + far ** 2 - l2 ** 2) / (2 * l1 * far); rad = l1 * np.sqrt(np.clip(1 - ca ** 2, 0, 1)); mid = S + u * (l1 * ca)[:, None]; down_ = np.array([side * .45, .25, -1.]); e1 = unit(down_ - u * (u @ down_)[:, None]); e2 = np.cross(u, e1); ang = np.radians(np.arange(-70, 71, 5)); fing = np.einsum("tij,j->ti", R, r.palm[s][:, 0]); cost = []
            for x in ang: E = mid + rad[:, None] * (np.cos(x) * e1 + np.sin(x) * e2); bend = np.degrees(np.arccos(np.clip(np.sum(unit(p - E) * fing, 1), -1, 1))); cost.append((np.maximum(bend - 12, 0) / 22) ** 2 + (np.degrees(x) / 38) ** 2)
            cost = np.array(cost).T; soft_ = np.exp(-(cost - cost.min(1, keepdims=True)) * 3); best = (soft_ * ang).sum(1) / soft_.sum(1); best = gaussian_filter1d(best, 5, mode="nearest"); E = mid + rad[:, None] * (np.cos(best)[:, None] * e1 + np.sin(best)[:, None] * e2); W = S + u * far[:, None]
            out[s] = dict(short=np.linalg.norm(p - W, axis=1), wrist=np.degrees(np.arccos(np.clip(np.sum(unit(W - E) * fing, 1), -1, 1))), elbow=E)
            for t in range(T):
                G = {b: self.G[b] for b in (i["clavicle_" + s],)}; c = i["clavicle_" + s]; G[c] = cR[t] @ self.G[c]; n = unit(np.cross(E[t] - S[t], W[t] - E[t])) * r.sign["hinge_upperarm_" + s]; up, lo, ha = (i[f"{x}_{s}"] for x in ("upperarm", "lowerarm", "hand")); G[up] = rig.frame((E[t] - S[t]) * r.sign["upperarm_" + s], n); G[lo] = rig.frame((W[t] - E[t]) * r.sign["lowerarm_" + s], n); G[ha] = R[t]
                lr[t, c] = self.G[r.parent[c]].T @ G[c]; lr[t, up] = G[c].T @ G[up]; lr[t, lo] = G[up].T @ G[lo]; lr[t, ha] = G[lo].T @ G[ha]
                # the forearm's skin turns with the hand, more the nearer it is
                rel = G[lo].T @ G[ha] @ (self.G[lo].T @ self.G[ha]).T; q = rig.m2q(rel[None])[0]; tw = 2 * np.arctan2(q[0], q[3]); tw = (tw + np.pi) % (2 * np.pi) - np.pi
                for b, share in self.tw[s]: lr[t, b] = rv2m(np.array([1., 0, 0]) * tw * share) @ self.lr0[b]
                out.setdefault("twist_" + s, []).append(np.degrees(tw))
            h = self.h[s]
            for q, f in enumerate(grasp.FING):
                j = [i[f"{f}_0{k}_{s}"] for k in (1, 2, 3)]; cu = [r.curl[f, n, s] for n in ("01", "02", "03")]; lr[:, j[0]] = self.lr0[j[0]] @ rv2m(h.abd[f].numpy() * a[:, 4 * q + 1:4 * q + 2]) @ rv2m(cu[0] * a[:, 4 * q:4 * q + 1]); lr[:, j[1]] = self.lr0[j[1]] @ rv2m(cu[1] * a[:, 4 * q + 2:4 * q + 3]); lr[:, j[2]] = self.lr0[j[2]] @ rv2m(cu[2] * a[:, 4 * q + 3:4 * q + 4])
            for k, v in ((1, a[:, 16:19]), (2, r.curl["thumb", "02", s] * a[:, 19:20]), (3, r.curl["thumb", "03", s] * a[:, 20:21])): b = i[f"thumb_0{k}_{s}"]; lr[:, b] = self.lr0[b] @ rv2m(v)
        self.out = out; return lr, lp
    def swing(self, a, b): a, b = unit(a), unit(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-7 else rv2m(c / s * np.arctan2(s, a @ b))


r = rig.elias(); LEFT = r; ARMS = None
DOWN = ((20, 17, -44), ((.5, .1, -.85), (-.2, -1, 0)))      # at his belt, out of the picture


def idle(): m = Move(.1); m.gun([(0, *HIP), (.1, *HIP)]); m.magazine([(0, "gun", 0, (0, 0, 0)), (.1, "gun", 0, (0, 0, 0))]); return m.left([(None, 0, "left")])
def aim(): m = Move(.1); m.gun([(0, *AIM), (.1, *AIM)]); m.magazine([(0, "gun", 0, (0, 0, 0)), (.1, "gun", 0, (0, 0, 0))]); return m.left([(None, 0, "left")])


def fill(m, t0):
    """Both reloads up to the magazine being home. t0: when the old one drops."""
    m.mag = (m.t < t0).astype(float); lined, inn, home = t0 + .56, t0 + .69, t0 + .80
    s = through([(0, [9.]), (lined, [9.]), (inn, [1.5]), (inn + .03, [1.35], 1), (home, [0.], 1), (9, [0.])], m.t)[:, 0]; m.depth = s
    m.magazine([(0, "eye", (24, 20, -48), (30, -20, 0)), (t0 + .22, "eye", (24, 19, -44), (30, -20, 0)), (t0 + .42, "eye", (34, 9., -20), (30, 14, 44)), (lined, "gun", (-WELL * 9. + np.array([-.5, .4, 0])), (4, -6, 4)), (lined + .04, "gun", 8., (0, 0, 0)), (9, "gun", 8., (0, 0, 0))])
    w = soft((m.t - lined + .02) / .05); gp = m.Gp + np.einsum("tij,tj->ti", m.GR, -WELL * s[:, None]); m.Mp = m.Mp * (1 - w[:, None]) + gp * w[:, None]; m.MR = np.stack([slerp(a, b, float(x)) for a, b, x in zip(m.MR, m.GR, w)]); m.new = np.where(m.t < t0 + .2, 0, np.where(m.t < home, 1, 0)); m.mag = np.where(m.t >= home, 1, m.mag); return lined, inn, home


def reload():
    m = Move(1.8); t0 = .27; H = HIP; m.gun([(0, *H), (.10, (31.8, -7.2, -12.2), (6, 5, 2)), (.26, (35, -6.2, -2.6), (16, 33, 38), 1), (.52, (34.6, -6.9, -4.2), (20, 27, 33), 1), (.82, (35, -5.4, -2.2), (19, 36, 42), 1), (1.10, (34.4, -5.8, -2.6), (16, 30, 32)), (1.42, (32.3, -8.1, -13.1), (3, 0, -5)), (1.58, *H), (1.8, *H)],
        [(t0 - .05, (0, 0, -1.1), (0, -5, -3), 5, .5), (t0 + .67, (.2, 0, .5), (0, 2, 0), 8, .5), (t0 + .77, (-.4, -.2, 1.5), (-1.5, 5.5, -3), 5.5, .38), (1.40, (0, 0, -.3), (0, -1.2, 0), 6, .4)])
    lined, inn, home = fill(m, t0); m.left([(None, 0, "left"), (.09, .40, DOWN, (-2, 5, -3)), (.40, .50, "hold"), (inn - .03, home - .01, "push", (0, 1.2, -1.4)), (home + .07, 1.42, "left", (3, 4.5, -2.5))]).finger(.04, 1.40); m.press = [("button", t0 - .12, t0 - .03, .12)]
    return m.say((.03, "cloth"), (t0 - .02, "magout"), (inn - .05, "magtap"), (home - .015, "magin"), (1.40, "grab"))


def reload_empty():
    """The slide stands open. With the fresh one home he thumbs the catch down while the gun is still up, so that the slide is seen running home."""
    m = Move(2.1); t0 = .27; H = HIP; go = 1.31; m.gun([(0, *H), (.10, (31.8, -7.2, -12.2), (6, 5, 2)), (.26, (35, -6.2, -2.6), (16, 33, 38), 1), (.52, (34.6, -6.9, -4.2), (20, 27, 33), 1), (.82, (35, -5.4, -2.2), (19, 36, 42), 1), (1.10, (34.6, -5.8, -2.8), (18, 29, 31)), (1.24, (33.6, -6, -5.4), (22, 21, 14), 1), (go, (33.4, -6, -5.6), (22, 20, 13)), (1.68, (32.3, -8.1, -13.1), (3, 0, -5)), (1.84, *H), (2.1, *H)],
        [(t0 - .05, (0, 0, -1.1), (0, -5, -3), 5, .5), (t0 + .67, (.2, 0, .5), (0, 2, 0), 8, .5), (t0 + .77, (-.4, -.2, 1.5), (-1.5, 5.5, -3), 5.5, .38), (go + .02, (1.1, 0, -.5), (0, -5.5, -3), 6.5, .36), (1.66, (0, 0, -.3), (0, -1.2, 0), 6, .4)])
    lined, inn, home = fill(m, t0); m.slide = through([(0, [3.0]), (go, [3.0], 1), (go + .035, [0.], 1), (9, [0.])], m.t)[:, 0]
    m.left([(None, 0, "left"), (.09, .40, DOWN, (-2, 5, -3)), (.40, .50, "hold"), (inn - .03, home - .01, "push", (0, 1.2, -1.4)), (home + .10, 1.66, "left", (2, 6, -4))]).finger(.04, 1.66); m.press = [("button", t0 - .12, t0 - .03, .12), ("over", home + .02, go - .06, .0), ("catch", go - .05, go, .16)]
    return m.say((.03, "cloth"), (t0 - .02, "magout"), (inn - .05, "magtap"), (home - .015, "magin"), (go + .02, "slidehome"), (1.65, "grab"))


def draw():
    m = Move(.8); H = HIP; m.gun([(0, (24, -15, -42), (28, -62, -20)), (.10, (25, -14.5, -36), (26, -50, -18)), (.34, (31.5, -7.4, -11.4), (4, 8, 1)), (.48, (32.6, -8, -13), (3, 0, -5)), (.62, *H), (.8, *H)], [(.46, (0, 0, -.25), (0, -1.5, 0), 6, .4)]); m.magazine([(0, "gun", 0, (0, 0, 0)), (.8, "gun", 0, (0, 0, 0))]); m.left([(None, 0, ((22, 14, -40), ((.8, -.3, .3), (-.3, -1, -.1)))), (.12, .50, "left", (-1, 4, -2))]); w = 1 - soft((m.t - .45) / .12); m.right = GRIP["right"][2] * (1 - w[:, None]) + GRIP["ready"][2] * w[:, None]; return m.say((.02, "up"), (.48, "grab"))


def shot(seed, base, hard, last=False):
    """The gun goes straight back into the hands, the muzzle goes up a moment later, and it comes down slower than it went up, a little past the middle."""
    k = np.random.default_rng(seed); m = Move(.42); y, ro = k.uniform(-1, 1, 2); z = k.uniform(.9, 1.1); t = m.t; back = np.where(t < .03, soft(t / .03), np.exp(-(t - .03) / .055) * np.cos((t - .03) * 11)); up = np.where(t < .05, soft(t / .05), np.exp(-(t - .05) / .085) * np.cos((t - .05) * 9.5)); e = 1 - soft((t - .3) / .12); x = np.array([*base[0], *base[1]])[None] + hard * z * e[:, None] * (back[:, None] * np.array([-2.6, 0, .1, 0, 0, 0]) + up[:, None] * np.array([0, 0, .9, .9 * y, 8.5, 1.8 * ro]))
    m.x = x; m.Gp = x[:, :3]; m.GR = np.stack([turn(*v) for v in x[:, 3:]]); m.magazine([(0, "gun", 0, (0, 0, 0)), (9, "gun", 0, (0, 0, 0))]); m.left([(None, 0, "left")]); m.slide = np.interp(t, [0, 1 / 60, 2 / 60, 3 / 60, 5 / 60, 9], [0, 3.3, 3.3, 3.3 if last else 2.2, 3. if last else 0, 3. if last else 0]); m.trigger = np.interp(t, [0, .07, .13, 9], [1, 1, 0, 0]); m.hammer = np.interp(t, [0, 1 / 60, 9], [0, 1, 1]); return m.say((0., "shot"))


def dry(): m = Move(.3); m.gun([(0, *HIP), (.05, (32.1, -7.8, -12.7), (3.5, .2, -4.2)), (.16, (32, -7.8, -12.6), (3.5, 2, -4)), (.3, *HIP)]); m.magazine([(0, "gun", 0, (0, 0, 0)), (9, "gun", 0, (0, 0, 0))]); m.left([(None, 0, "left")]); m.slide[:] = 3.; m.trigger = np.interp(m.t, [0, .03, .1, .18, 9], [0, 1, 1, 0, 0]); return m.say((.02, "dry"))


MOVES = dict(idle=idle, aim=aim, draw=draw, reload=reload, reload_empty=reload_empty, dry=dry, **{f"fire{k}": (lambda k=k: shot(k, HIP, 1.)) for k in (1, 2, 3)}, fire_last=lambda: shot(4, HIP, 1.1, True), **{f"aimfire{k}": (lambda k=k: shot(10 + k, AIM, .55)) for k in (1, 2, 3)}, aimfire_last=lambda: shot(14, AIM, .6, True))


def built(name):
    global ARMS
    ARMS = ARMS or Arms(r); m = MOVES[name]()
    pr = getattr(m, "press", [])
    for k, (n, a, b, stay) in enumerate(pr):      # his thumb goes to a button, stays a moment and comes back, or goes on to the next one
        nxt = pr[k + 1][1] if k + 1 < len(pr) and pr[k + 1][1] - b < .1 else None; w = soft((m.t - a) / (b - a)) * (1 if nxt else 1 - soft((m.t - b - stay) / .14)); m.right[:, 16:] = m.right[:, 16:] * (1 - w[:, None]) + GRIP[n][2][16:] * w[:, None] if not (k and pr[k - 1][2] > a - .1) else np.where(m.t[:, None] < a, m.right[:, 16:], GRIP[pr[k - 1][0]][2][16:] * (1 - soft((m.t - a) / (b - a)))[:, None] + GRIP[n][2][16:] * soft((m.t - a) / (b - a))[:, None]) * (1 - soft((m.t - b - stay) / .14))[:, None] + GRIP["right"][2][16:] * soft((m.t - b - stay) / .14)[:, None]
    lr, lp = ARMS.solve(m); return m, lr, lp, ARMS.out


def seen(name, times, out, size=(800, 450), eye=True, samples=10, cols=3, extra=None):
    """Pictures through his eyes (eye=False: from the side)."""
    import wear
    m, lr, lp, info = built(name); ks = [min(m.T - 1, int(round(t * FPS))) for t in times]; G, Q = r.fk(lr[ks], lp[ks]); w = wear.Wear(r); E = lambda v, p, R: (v @ R.T + p) @ C.T + EYE; ms = []
    for part, keep, col in (("Body", w.p["Body"]["arm"] > .6, "skin"), ("Jacket", w.p["Jacket"]["arm"] > .75, "cloth")):
        ids = np.flatnonzero(keep); lut = np.full(len(keep), -1); lut[ids] = np.arange(len(ids)); f = lut[w.p[part]["f"]]; f = f[(f >= 0).all(1)]
        if part == "Body": hid = w.p["Body"]["hand"][ids] > .02; f = f[hid[f].any(1)]
        ms.append((np.stack([w.posed(part, G[k], Q[k], ids) for k in range(len(ks))]), f, col))
    P = gun_scene.parts()
    for n, (v, f) in P.items():
        V = []
        for k in ks:
            o = v.copy()
            if n in ("slide", "bolt"): o[:, 0] -= m.slide[k]
            if n == "mag" and m.mag[k] < .5: o[:] = (0, 0, -900)
            V.append(E(o, m.Gp[k], m.GR[k]))
        ms.append((np.stack(V), f, n))
    if "mag" in P: v, f = P["mag"]; ms.append((np.stack([E(v if m.new[k] > .5 else v * 0 - 900, m.Mp[k], m.MR[k]) for k in ks]), f, "mag"))
    look = EYE + np.array([0, -100, 0.]); cams = [(EYE, look, FOV)] if eye else [(EYE + np.array([75, -20, 5]), EYE + np.array([0, -28, -14.]), 45)]
    return gun_scene.scene(ms, cams, out, range(len(ks)), size, ((45, -60, 215), (-50, -30, 190), (0, -55, 160)), samples, cols, [f"{name} {m.t[k]:.2f}" for k in ks])


SAID = dict(cloth=1, magout=2, magtap=3, magin=4, slidehome=5, grab=6, up=7)      # what the game does when the clip's "Event" curve changes to this


def make(names=("idle", "draw", "reload", "reload_empty"), prefix="", places=None, name="Pistol", lined=.27 + .56 + .05):
    """Tracks and curves for the engine, and the few fixed places the code needs, so that no number is typed twice."""
    import export; from rig import flip_p, flip_q, m2q
    out = D + "/tracks"; os.makedirs(out, exist_ok=True); F = np.diag([1., -1, 1]); say = lambda v: ", ".join(f"{float(x):.5f}f" for x in v)
    for n in names:
        m, lr, lp, _ = built(n); G, Q = r.fk(lr, lp); k = m.T // 2; ev = np.zeros(m.T)
        for at, what in m.events: ev[int(round(at * FPS)):] = SAID.get(what, 0)
        depth = getattr(m, "depth", np.zeros(m.T)); sw = np.flatnonzero(m.new > .5); new = m.new.copy()
        if len(sw) and lined: new[(m.new > .5) & (m.t >= lined)] = 2      # from here on it slides in the handle and no longer lies in the hand
        json.dump(dict(name=prefix + n, fps=FPS, frames=m.T - 1, bones=export.bones(r, lr, lp), curves=dict(Slide=m.slide.tolist(), MagHome=m.mag.tolist(), MagNew=new.tolist(), MagDepth=depth.tolist(), Event=ev.tolist()), check={b: np.round(flip_p(Q[k, r.ix[b]]), 3).tolist() for b in ("hand_l", "hand_r", "index_03_r", "thumb_03_l", "lowerarm_l")}, at=k), open(f"{out}/{n}.json", "w")); print(n, m.T)
    hip, sights, run = places or (HIP, AIM, ((30, -6.5, -10.5), (42, 4, -30))); T = lambda H, p: f"FTransform(FQuat({say(flip_q(m2q(H[None])[0]))}), FVector({say(flip_p(p))}))"; c = [r.curl["index", n, "r"] for n in ("02", "03")]
    L = ["// Written by make in gun_moves.py and rifle_moves.py. Centimetres. Eye space: x ahead, y to his right, z up.", f"static const FGTViewPlaces {name}Places = {{", f"\tFVector({say(flip_p(EYE))}),"]
    L += [f"\t{T(H.T, -H.T @ p)}," for H, p, _ in (GRIP["right"], GRIP["hold"])] + [f"\t{T(turn(*t), np.array(p, float))}," for p, t in (hip, sights, run)] + [f"\tFVector({say(flip_p(WELL))}),", "\t" + ", ".join(f"FVector({say([-v[0], v[1], -v[2]])})" for v in c) + " };"]
    open(rig.ROOT + f"/Source/GameTest/GTView{name}.inl", "w").write("\n".join(L) + "\n")


def check(names):
    for n in names:
        m, lr, lp, o = built(n); v = np.diff(m.Lp, axis=0); print(f"{n:13} {m.T / FPS:.2f} s  short l {o['l']['short'].max():.1f} r {o['r']['short'].max():.1f}  wrist l {o['l']['wrist'].max():.0f} at {m.t[o['l']['wrist'].argmax()]:.2f}, r {o['r']['wrist'].max():.0f}  forearm turn l {np.abs(o['twist_l']).max():.0f} r {np.abs(o['twist_r']).max():.0f}  left hand up to {np.linalg.norm(v, axis=1).max() * FPS / 100:.1f} m/s")


if __name__ == "__main__":
    what, *a = sys.argv[1:] or ["check"]
    if what in ("look", "side"): seen(a[0], [float(x) for x in a[1:]] or [0], f"{D}/{what}_{a[0]}.png", eye=what == "look")
    if what == "make": make()
    if what == "check": check(a or MOVES)
