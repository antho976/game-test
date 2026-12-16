"""Where a clip pushes hands, sleeves, chin or legs into the clothes. Every frame, the real meshes, on the processor.
   $PY Art/Animation/wear.py            the three test moves, old and new"""
import os, sys; sys.path.insert(0, os.environ.get("M", "."))
import numpy as np
from scipy.spatial import cKDTree
import rig
MESH = rig.ROOT + "/Saved/Clothes/elias_readonly/mesh.npz"
ARMS = ("upperarm", "lowerarm", "hand", "wrist", "thumb", "index", "middle", "ring", "pinky"); HANDS = ARMS[2:]


class Wear:
    def __init__(self, r):
        self.r = r; z = np.load(MESH, allow_pickle=True); R0 = r.rest[0][0]; P0 = r.rest[1][0]; self.p = {}
        for n in ("Jacket", "Head", "Body", "Trousers"):
            v = z[n + "/v"] * 100; g = [str(x) for x in z[n + "/g"]]; b, w = z[n + "/b"], z[n + "/w"].copy(); w[b < 0] = 0; lut = np.array([r.ix.get(x, -1) for x in g] + [-1]); j = lut[b]
            neck = np.where(v[:, 2] > 163, r.ix["head"], r.ix["neck_01"])[:, None]; j = np.where(j < 0, neck, j); w /= w.sum(1, keepdims=True).clip(1e-9)
            ls, lt, li = z[n + "/ls"], z[n + "/lt"], z[n + "/li"]; f = np.vstack([np.stack([li[ls[m]], li[ls[m] + k], li[ls[m] + k + 1]], 1) for k in range(1, lt.max() - 1) for m in [lt > k + 1]])
            share = lambda pre: sum((w * np.isin(j, [i for i, x in enumerate(r.names) if x.startswith(pre) and x.endswith(s)])).sum(1) * k for s, k in (("_l", 1), ("_r", 1)))
            self.p[n] = dict(v=v, j=j, w=w, f=f, arm=share(ARMS), hand=share(HANDS), head=(w * (j == r.ix["head"])).sum(1), side=np.sign(v[:, 0]))
        self.R0, self.P0 = R0, P0; J, B = self.p["Jacket"], self.p["Body"]; self.J_body = np.flatnonzero(J["arm"] < .25); self.sleeve = {s: np.flatnonzero((J["arm"] > .97) & (J["side"] == k) & self._low(J)) for s, k in (("l", 1), ("r", -1))}
        self.hand = {s: np.flatnonzero((B["hand"] > .9) & (B["side"] == k)) for s, k in (("l", 1), ("r", -1))}; h = self.p["Head"]; self.collar = np.flatnonzero((J["arm"] < .1) & (J["v"][:, 2] > 146)); self.face = np.flatnonzero(h["head"] > .3)
    def _low(self, J): return np.isin(J["j"][np.arange(len(J["j"])), J["w"].argmax(1)], [i for i, x in enumerate(self.r.names) if x.startswith(("lowerarm", "hand"))])
    def posed(self, n, G, Q, ids=None):
        p = self.p[n]; v, j, w = (p[k] if ids is None else p[k][ids] for k in "vjw"); M = G @ np.swapaxes(self.R0, 1, 2); t = Q - np.einsum("jab,jb->ja", M, self.P0); return np.einsum("nk,nkab,nb->na", w, M[j], v) + np.einsum("nk,nka->na", w, t[j])
    def normals(self, n, v): f = self.p[n]["f"]; x = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); o = np.zeros_like(v); [np.add.at(o, f[:, k], x) for k in range(3)]; return rig.unit(o)
    def depth(self, pts, v, nrm, ids, far=14):
        """cm that each point is behind the nearest cloth (0 outside)."""
        d, i = cKDTree(v[ids]).query(pts, k=6, distance_upper_bound=far); ok = np.isfinite(d[:, 0]); i = np.where(i < len(ids), i, i[:, :1]); i = np.where(i < len(ids), i, 0); s = np.einsum("nka,nka->nk", pts[:, None] - v[ids][i], nrm[ids][i]); return np.where(ok & (np.median(s, 1) < 0), -np.median(s, 1), 0)
    def frame(self, G, Q):
        v = self.posed("Jacket", G, Q); n = self.normals("Jacket", v); o = {}
        for s in "lr":
            o["hand_" + s] = self.depth(self.posed("Body", G, Q, self.hand[s]), v, n, self.J_body).max(); o["sleeve_" + s] = self.depth(v[self.sleeve[s]], v, n, self.J_body).max()
        h = self.posed("Head", G, Q); nh = self.normals("Head", h); o["collar"] = self.depth(v[self.collar], h, nh, self.face, 4).max(); return o
    def clip(self, lr, lp, every=2):
        G, Q = self.r.fk(lr, lp); at = range(0, len(G), every); x = [self.frame(G[t], Q[t]) for t in at]; return np.array(list(at)), {k: np.array([a[k] for a in x]) for k in x[0]}

    def keep_out(self, lr, lp, gap=.8, rounds=5, steps=6, wide=9, soft=3):
        """The same clip with the arms carried round the coat instead of through it: each upper arm swings out as little as it has to."""
        r, i, lr = self.r, self.r.ix, lr.copy(); T = len(lr); far = 22
        G, Q = r.fk(lr, lp); coat = [(v, self.normals("Jacket", v)) for v in (self.posed("Jacket", G[t], Q[t]) for t in range(T))]; tree = [cKDTree(v[self.J_body]) for v, _ in coat]; total = {s: np.zeros(T) for s in "lr"}
        for s in "lr":
            up, low = i["upperarm_" + s], i["spine_01"]; hi = i["spine_05"]; hand, sl = self.hand[s][::6], self.sleeve[s][::5]
            for k in range(rounds):
                G, Q = r.fk(lr, lp); D = np.zeros((T, 3))
                for t in range(T):
                    g, q = G[t].copy(), Q[t].copy(); kids = [b for b in range(len(r.names)) if self.under(b, up)]; v, n = coat[t]; turn = np.eye(3)
                    for _ in range(steps):
                        pts = np.vstack([self.posed("Body", g, q, hand), self.posed("Jacket", g, q, sl)]); d, a = tree[t].query(pts, k=4, distance_upper_bound=far); ok = np.isfinite(d).all(1)
                        if not ok.any(): break
                        x, a = pts[ok], self.J_body[a[ok]]; deep = gap - np.median(np.einsum("nka,nka->nk", x[:, None] - v[a], n[a]), 1); m = deep > .05
                        if not m.any(): break
                        x, deep = x[m], deep[m]; ax = rig.unit(q[hi] - q[low]); out = (x - q[low]) - ((x - q[low]) @ ax)[:, None] * ax; out = rig.unit(rig.unit(out) + n[a[m]].mean(1) * .7); top = deep > .6 * deep.max()
                        c = x[top].mean(0) - q[up]; push = out[top].mean(0) * deep.max(); w = np.cross(c, push) / (c @ c); R = rig.rv2m(w); turn = R @ turn
                        for b in kids: g[b] = R @ g[b]; q[b] = q[up] + R @ (q[b] - q[up])
                    D[t] = rig.m2rv(turn)
                if np.linalg.norm(D, axis=1).max() < .004: break
                from scipy.ndimage import gaussian_filter1d, maximum_filter1d
                size = np.linalg.norm(D, axis=1); w = gaussian_filter1d(maximum_filter1d(size, wide, mode="nearest"), soft, mode="nearest"); dirs = gaussian_filter1d(D, max(5, soft), axis=0, mode="nearest"); D = rig.unit(dirs) * w[:, None]; total[s] += w
                par = G[:, r.parent[up]]; lr[:, up] = np.swapaxes(par, 1, 2) @ rig.rv2m(D) @ G[:, up]
        return lr, {s: round(float(np.degrees(x.max())), 1) for s, x in total.items()}
    def settle_arms(self, lr, lp, table=None, every=10, weight=.25):
        """One turn of shoulder, elbow and wrist-keeping per arm for the WHOLE clip that clears the coat best: the arms rest elsewhere, everything they do stays as it was acted.
        table: (height of its top, its thickness, how far forward it begins) in cm."""
        from scipy.optimize import minimize
        r, i, lr = self.r, self.r.ix, lr.copy(); G, Q = r.fk(lr, lp); at = range(0, len(lr), every); coat = []
        for t in at: v = self.posed("Jacket", G[t], Q[t]); coat.append((v, self.normals("Jacket", v), cKDTree(v[self.J_body])))
        told = {}
        for s in "lr":
            u, l, h = (i[b + s] for b in ("upperarm_", "lowerarm_", "hand_")); ku, kl, kh = ([b for b in range(len(r.names)) if self.under(b, x)] for x in (u, l, h)); hand, sl = self.hand[s][::8], self.sleeve[s][::7]; hinge = rig.unit(np.cross(G[:, l] @ np.eye(3)[0], np.eye(3)[2]))
            hinge = rig.unit(np.median(np.einsum("tji,tj->ti", G[:, l], rig.unit(np.cross(Q[:, l] - Q[:, u], Q[:, h] - Q[:, l]))), 0))          # the axis the elbow bends round, in the forearm's own space
            def apply(x): a = lr.copy(); chest = G[:, r.parent[u]]; a[:, u] = np.swapaxes(chest, 1, 2) @ (G[:, i["spine_05"]] @ rig.rv2m(x[:3]) @ np.swapaxes(G[:, i["spine_05"]], 1, 2)) @ G[:, u]; a[:, l] = a[:, l] @ rig.rv2m(hinge * x[3]); return a
            def cost(x):
                a = apply(x); g, q = r.fk(a[::every], lp[::every]); c = 0
                for k, (v, n, tree) in enumerate(coat):
                    pts = np.vstack([self.posed("Body", g[k], q[k], hand), self.posed("Jacket", g[k], q[k], sl)]); d, j = tree.query(pts, k=4, distance_upper_bound=22); ok = np.isfinite(d).all(1)
                    if ok.any(): b = self.J_body[j[ok]]; dp = np.clip(.8 - np.median(np.einsum("nka,nka->nk", pts[ok][:, None] - v[b], n[b]), 1), 0, 15); c += dp.max() ** 2 + (dp ** 2).mean()
                    if table: z, th, y = table; m = (-pts[:, 1] > y) & (pts[:, 2] < z) & (pts[:, 2] > z - th - 6); c += (np.minimum(z - pts[m, 2], -pts[m, 1] - y) ** 2).max() if m.any() else 0
                return c / len(coat) + weight * np.degrees(np.linalg.norm(x)) ** 2 / 25
            best = min((minimize(cost, x0, method="Powell", options=dict(maxfev=260, xtol=.01, ftol=.01)) for x0 in (np.zeros(4), np.array([0, 0, .2 if s == "l" else -.2, -.2]))), key=lambda o: o.fun); lr = apply(best.x); told[s] = (np.degrees(best.x).round(), round(float(cost(np.zeros(4))), 1), round(float(best.fun), 1))
        return lr, told
    def under(self, b, top):
        while b >= 0:
            if b == top: return True
            b = self.r.parent[b]
        return False


if __name__ == "__main__":
    import three; r = three.r; W = Wear(r); G, Q = r.fk(r.lr[None], r.lp[None]); print("cutting pose", {k: round(float(x), 1) for k, x in W.frame(G[0], Q[0]).items()}); atk = np.load(three.NEW + "attack_flat.npz", allow_pickle=True); a, b, f = three.reach_new()
    for k, (lr, lp) in dict(Idle=three.idle(2), TalkOld=three.old_talk(), TalkNew=three.new_talk(), ReachNew=(a[:88], b[:88]), HitOld=three.old_attack(), HitNew=(atk["lr"].astype(float), atk["lp"].astype(float))).items():
        t, d = W.clip(lr, lp, 4); print(f"{k:9}", {n: f"{x.max():.1f} at {t[x.argmax()]}, {100 * (x > 1).mean():.0f}%" for n, x in d.items()}, flush=True)
