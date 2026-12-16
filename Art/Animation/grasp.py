"""Closes a real hand on a real thing: finds the wrist and the finger bends at which the skin lies on the surface without going through it.
    $PY Art/Animation/grasp.py right left mag ...      solves the named grips of the pistol (GRIPS below) into Saved/AnimFbx/gun/grips.npz
Everything in cm in the gun's own space: x along the barrel, y to its left, z up. The thing is a distance field (Art/Weapons/gun_parts.py), the hand his own skinned mesh."""
import os, sys
import numpy as np, torch
import rig
from rig import unit
D = rig.ROOT + "/Saved/AnimFbx/gun"; torch.set_num_threads(6); T_ = lambda a: torch.as_tensor(np.asarray(a), dtype=torch.float32); FING = ("index", "middle", "ring", "pinky")


def rvm(v):
    a = torch.sqrt((v * v).sum(-1, keepdim=True) + 1e-12); u = v / a; x, y, z = u.unbind(-1); o = torch.zeros_like(x); K = torch.stack([o, -z, y, z, o, -x, -y, x, o], -1).reshape(*v.shape[:-1], 3, 3); a = a[..., None]
    return torch.eye(3) + torch.sin(a) * K + (1 - torch.cos(a)) * (K @ K)


class Field:
    """Distance to whatever is named, each part moved by where (a 3-vector)."""
    def __init__(self, parts, path=None):
        z = np.load(path or D + "/field.npz"); self.lo, self.step = T_(z["lo"]), float(z["step"]); g = [(T_(z[p]), T_(m)) for p, m in parts.items()]; self.g = [(a[None, None], m) for a, m in g]; self.n = torch.tensor(g[0][0].shape, dtype=torch.float32)
    def add(self, v, n):
        """A hand that is already there becomes part of the thing: the left one closes over the right."""
        from scipy.spatial import cKDTree
        a = [int(x) for x in self.n]; q = np.stack(np.meshgrid(*[self.lo[k].item() + self.step * np.arange(a[k]) for k in range(3)], indexing="ij"), -1).reshape(-1, 3); d, k = cKDTree(v).query(q, k=4, workers=6); s = np.einsum("nka,nka->nk", q[:, None] - v[k], n[k]).mean(1); self.g.append((T_(np.where(s < 0, -d[:, 0], d[:, 0]).reshape(a))[None, None], T_((0, 0, 0)))); return self
    def one(self, p, g, m):
        u = (p - m - self.lo) / self.step / (self.n - 1) * 2 - 1; out = torch.relu(u.abs() - 1); far = (out * (self.n - 1) / 2 * self.step).norm(dim=-1); return torch.nn.functional.grid_sample(g, u.flip(-1)[None, None, None], align_corners=True, padding_mode="border")[0, 0, 0, 0] + far
    def __call__(self, p): return torch.stack([self.one(p, g, m) for g, m in self.g]).min(0).values


class Hand:
    def __init__(self, r, s):
        self.r, self.s = r, s; i = r.ix; z = np.load(rig.ROOT + "/Saved/Clothes/elias_readonly/mesh.npz", allow_pickle=True); v = z["Body/v"] * 100; g = [str(x) for x in z["Body/g"]]; b, w = z["Body/b"], z["Body/w"].copy(); w[b < 0] = 0; j = np.array([i.get(x, 0) for x in g] + [0])[b]; w /= w.sum(1, keepdims=True).clip(1e-9)
        R0, P0 = r.rest[0][0], r.rest[1][0]; h = i["hand_" + s]; kids = [h]
        for k in range(len(r.names)):
            if r.parent[k] in kids: kids.append(k)
        self.bones = kids; self.at = {b: k for k, b in enumerate(kids)}; mine = (w * np.isin(j, kids)).sum(1); ids = np.flatnonzero(mine > .98); self.ids = ids; loc = np.array([self.at.get(x, 0) for x in range(len(r.names))]); self.jn, self.wn = loc[j[ids]], w[ids] * np.isin(j[ids], kids)
        self.v = v[ids]; f = z["Body/li"].reshape(-1, 3); keep = np.full(len(v), -1); keep[ids] = np.arange(len(ids)); f = keep[f]; self.f = f[(f >= 0).all(1)]; n = np.zeros_like(self.v); c = np.cross(self.v[self.f[:, 1]] - self.v[self.f[:, 0]], self.v[self.f[:, 2]] - self.v[self.f[:, 0]]); [np.add.at(n, self.f[:, k], c) for k in range(3)]; self.n = unit(n)
        self.W = torch.zeros(len(ids), len(kids)); self.W.scatter_add_(1, torch.as_tensor(self.jn), T_(self.wn)); self.W /= self.W.sum(1, keepdim=True)
        self.lr = T_(np.stack([R0[h].T @ R0[h] if k == h else R0[r.parent[k]].T @ R0[k] for k in kids])); self.lp = T_(np.stack([np.zeros(3) if k == h else R0[r.parent[k]].T @ (P0[k] - P0[r.parent[k]]) for k in kids])); self.par = [-1 if k == h else self.at[r.parent[k]] for k in kids]
        self.vb = T_(np.einsum("ba,nb->na", R0[h], self.v - P0[h])); self.nb = T_(self.n @ R0[h]); self.B0 = None; self.B0 = self.fk(torch.zeros(21), raw=True)      # skin, normals, bones as seen from the hand bone, open hand
        F = R0[h] @ r.palm[s]; self.F = F; self.abd = {f: T_(R0[i[f"{f}_01_{s}"]].T @ F[:, 2]) for f in FING}; seg = {}; top = self.W.argmax(1).numpy(); nm = [r.names[k] for k in kids]; facing = self.n @ F[:, 2]
        for f in FING + ("thumb",):
            for k in "123": seg[f, int(k)] = np.flatnonzero([nm[t].startswith(f"{f}_0{k}") for t in top])
        self.pad = {}
        for (f, k), a in seg.items():
            j = i[f"{f}_0{k}_{s}"]; ax = R0[j] @ r.curl[f, f"0{k}", s]; e = P0[i[f"{f}_0{k + 1}_{s}"]] - P0[j] if k < 3 else P0[j] - P0[i[f"{f}_02_{s}"]]; pn = unit(np.cross(ax, unit(e))); a = a[(self.n[a] @ pn) > .45]; self.pad[f, k] = a; 
        self.tip = {f: a[np.argsort(-((self.v[a] - P0[i[f"{f}_03_{s}"]]) @ unit(P0[i[f"{f}_03_{s}"]] - P0[i[f"{f}_02_{s}"]])))][len(a) // 4:len(a) * 3 // 4] for f in FING + ("thumb",) for a in [self.pad[f, 3]]}
        self.palm_ids = np.flatnonzero(np.array([nm[t].startswith(("hand", "index_meta", "middle_meta", "ring_meta", "pinky_meta", "index_01_palm", "middle_01_palm", "ring_01_palm", "pinky_01_palm")) for t in top]) & (facing > .5))
        mid = .5 * (P0[i[f"index_01_{s}"]] + P0[i[f"thumb_02_{s}"]]); self.web = np.argsort(np.linalg.norm(self.v - mid, axis=1) + 2. * (self.n @ F[:, 2]))[:12]; rng = np.random.default_rng(1); self.some = np.unique(np.concatenate([rng.choice(len(ids), min(2200, len(ids)), replace=False), *self.pad.values()]))
    # angles, radians: index, middle, ring, pinky: (first joint, sideways, second, third) then thumb (three for its root, second, third)
    def fk(self, a, raw=False):
        r, s, i = self.r, self.s, self.r.ix; L = self.lr; turn = {}
        if not raw:
            for q, f in enumerate(FING):
                c = [T_(r.curl[f, n, s]) for n in ("01", "02", "03")]; turn[self.at[i[f"{f}_01_{s}"]]] = rvm(self.abd[f] * a[4 * q + 1]) @ rvm(c[0] * a[4 * q]); turn[self.at[i[f"{f}_02_{s}"]]] = rvm(c[1] * a[4 * q + 2]); turn[self.at[i[f"{f}_03_{s}"]]] = rvm(c[2] * a[4 * q + 3])
            turn[self.at[i["thumb_01_" + s]]] = rvm(a[16:19]); turn[self.at[i["thumb_02_" + s]]] = rvm(T_(r.curl["thumb", "02", s]) * a[19]); turn[self.at[i["thumb_03_" + s]]] = rvm(T_(r.curl["thumb", "03", s]) * a[20])
        R, P = [], []
        for k, p in enumerate(self.par):
            l = L[k] @ turn[k] if k in turn else L[k]
            if p < 0: R.append(l); P.append(self.lp[k])
            else: R.append(R[p] @ l); P.append(P[p] + R[p] @ self.lp[k])
        return torch.stack(R), torch.stack(P)
    def skin(self, a, ids=None):
        R, P = self.fk(a); R0, P0 = self.B0; M = R @ R0.transpose(1, 2); t = P - torch.einsum("jab,jb->ja", M, P0); v, n, W = (self.vb, self.nb, self.W) if ids is None else (self.vb[ids], self.nb[ids], self.W[ids]); Mv = torch.einsum("nj,jab->nab", W, M)
        return torch.einsum("nab,nb->na", Mv, v) + W @ t, torch.einsum("nab,nb->na", Mv, n), P
    def start(self, fingers, palm): return rig.frame(unit(np.array(fingers, float)), np.array(palm, float)) @ self.r.palm[self.s].T      # the turn of the hand bone


LOW = np.radians([[-15, -10, 0, 0]] * 4).ravel(); HIGH = np.radians([[85, 10, 105, 70]] * 4).ravel(); RADIUS = dict(index=(.95, .85, .75, .62), middle=(.97, .87, .77, .63), ring=(.92, .82, .72, .6), pinky=(.82, .72, .64, .52))


def solve(h, thing, how, steps=700, seed=None, verbose=True):
    """how: fingers, palm (where they point and face), web or at (where the web of the thumb goes), touch {(finger, segment): weight}, pins [(what, point, weight)], start (angles in degrees), keep (how strongly the angles stay near the start)."""
    r = h.r; H0 = T_(h.start(how["fingers"], how["palm"])); a0 = torch.zeros(21); st = how.get("start", {}); deg = np.radians
    for q, f in enumerate(FING): a0[4 * q:4 * q + 4] = T_(deg(st.get(f, st.get("all", (30, 0, 40, 25)))))
    a0[16:21] = T_(deg(st.get("thumb", (0, 0, 0, 10, 10)))); a0 = a0 if seed is None else T_(seed["a"]); web = h.skin(a0)[0][h.web].mean(0)
    if seed is None: p0 = T_(how["web"]) - H0 @ web
    else: H0, p0 = T_(seed["H"]), T_(seed["p"])
    a = a0.clone().requires_grad_(True); dr = torch.zeros(3, requires_grad=True); p = p0.clone().requires_grad_(True); opt = torch.optim.Adam([dict(params=[a], lr=.02), dict(params=[dr], lr=.012), dict(params=[p], lr=.05)]); sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, 1e-4)
    touch = {k: (np.flatnonzero(np.isin(h.some, h.pad[k] if k != "palm" else h.palm_ids)), w) for k, w in how.get("touch", {}).items()}; lo, hi = T_(LOW), T_(HIGH); J = {f: [h.at[r.ix[f"{f}_0{k}_{h.s}"]] for k in (1, 2, 3)] for f in FING}; keep = how.get("keep", .25); free = torch.ones(21); free[16:19] = .6
    only = how.get('only'); still = torch.ones(21)
    if only: still[:] = 0; [still.__setitem__(slice(16, 21) if f == 'thumb' else slice(4 * FING.index(f), 4 * FING.index(f) + 4), 1.) for f in only]; a1 = T_(deg(how['bend'])) if 'bend' in how else a0; a.data = torch.where(still > 0, a1, a0); a0 = a.data.clone()
    for it in range(steps):
        opt.zero_grad(); R = H0 @ rvm(dr[None])[0]; v, _, P = h.skin(a, h.some); v = v @ R.T + p; d = thing(v); pen = torch.relu(-(d + how.get("squash", .1))); hard = how.get('hard', 1.) * (1 + 14 * it / steps); L = hard * ((pen ** 2).sum() * .4 + 4 * pen.max() ** 2)
        for k, (ids, w) in touch.items(): x = d[ids].clamp(min=-.1); x = x.topk(max(4, len(ids) // 5), largest=False).values; L = L + w * (x ** 2).mean()
        for what, at, w in how.get("pins", []):
            ids = h.web if what == "web" else h.palm_ids if what == "palm" else h.tip[what] if isinstance(what, str) else h.pad[what]; c = (h.skin(a, ids)[0] @ R.T + p).mean(0); m = torch.tensor([float(x is not None) for x in at]); L = L + w * (((c - T_([x or 0. for x in at])) * m) ** 2).sum()
        x = a[:16]; L = L + 40 * (torch.relu(lo - x) ** 2 + torch.relu(x - hi) ** 2).sum() + keep * ((a - a0) ** 2 * free).sum() + how.get("stiff", 1.) * (dr ** 2).sum()
        b = x.reshape(4, 4); L = L + .25 * ((b[:, 3] - .6 * b[:, 2]) ** 2).sum() + 40 * (torch.relu(-.2 - a[19:21]).pow(2).sum() + torch.relu(a[19:21] - 1.1).pow(2).sum()) + 4 * torch.relu(a[16:19].norm() - .75) ** 2
        pts = {}
        for f in FING:
            q = [P[k] for k in J[f]]; R3 = q[2] + (q[2] - q[1]) / (q[2] - q[1]).norm() * 2.; q = q + [R3]; pts[f] = (torch.cat([q[m] + (q[m + 1] - q[m]) * T_([0, .33, .66])[:, None] for m in range(3)] + [q[3][None]]), T_(np.interp(np.arange(10) / 3, range(4), RADIUS[f])))
        for f, g in zip(FING, FING[1:]): A, ra = pts[f]; B, rb = pts[g]; L = L + 3 * (torch.relu((ra[:, None] + rb[None]) * .93 - torch.cdist(A, B)) ** 2).sum()
        L.backward()
        if only: a.grad *= still; dr.grad.zero_(); p.grad.zero_()
        opt.step(); sched.step()
    with torch.no_grad():
        R = H0 @ rvm(dr[None])[0]; v, n, _ = h.skin(a); v, n = v @ R.T + p, n @ R.T; d = thing(v); out = dict(H=R.numpy().astype(float), p=p.numpy().astype(float), a=a.numpy().astype(float), v=v.numpy(), n=n.numpy())
        if verbose: print(f"  loss {float(L):.2f}  deepest {float(-d.min()):.2f} cm, {int((d < -.15).sum())} of {len(d)} points over 1.5 mm in;  gaps " + " ".join(f"{k[0][0] + str(k[1]) if k != 'palm' else k}:{float(d[h.pad[k] if k != 'palm' else h.palm_ids].min()):.2f}" for k in how.get("touch", {})), " bends", np.degrees(out["a"]).round().astype(int).tolist())
    return out


WRAP = {(f, k): w for f in ("middle", "ring", "pinky") for k, w in ((1, 1.), (2, 3.), (3, 3.))}; ALL = {(f, k): w for f in FING for k, w in ((1, .7), (2, 2.), (3, 3.))}
HOME = dict(frame=(0, 0, 0), slide=(0, 0, 0), trigger=(0, 0, 0), hammer=(0, 0, 0), mag=(0, 0, 0)); WELL = np.array([.18, 0, .984])      # the way the magazine goes
strap = lambda z: .3 + (z - 1.8) * 1.7 / 8.4      # the front of the handle at a height
around = lambda z0, dz, back, y: [p for q, f in enumerate(("middle", "ring", "pinky")) for z in [z0 - q * dz] for p in (((f, 2), (strap(z), None, z), 2.), (f, (strap(z) - back, y, z - .1), 1.5))]
HOW = dict(
    right=dict(fingers=(1, .1, -.15), palm=(-.1, 1, 0), web=(-6, 0, 3), touch={**WRAP, "palm": .5, ("thumb", 2): 1., ("thumb", 3): 3.}, pins=[("web", (-6, 0, 3.2), .5), ("index", (3.2, 0, 2), 3.), ("thumb", (1, None, 4.3), .6)] + around(-1., 1.75, 2.2, 1.5), start=dict(index=(15, 0, 25, 15), all=(35, 0, 45, 25)), keep=.1),
    ready=dict(seed="right", only=("index",), pins=[("index", (4.6, -1.35, 4.3), 4.)], touch={("index", 3): 2.}, keep=.1),
    button=dict(seed="right", only=("thumb",), pins=[("thumb", (-.4, 1.6, 2.5), 5.)], touch={("thumb", 3): 2.}, keep=.05),
    catch=dict(seed="right", only=("thumb",), pins=[("thumb", (-1.8, 1.6, 4.5), 5.)], touch={("thumb", 3): 2.}, keep=.05),
    over=dict(seed="right", only=("thumb",), pins=[("thumb", (-1.6, 2.3, 5.8), 5.)], keep=.05),
    left=dict(over="right", fingers=(.85, -.35, -.45), palm=(-.35, -1, .1), web=(-1.6, 3.2, 3.0), touch={**ALL, "palm": 1.5, ("thumb", 3): 3., ("thumb", 2): 1.}, pins=[("thumb", (5.2, 1.5, 4.3), 2.), ("index", (1., -2.9, -.4), 1.), ("middle", (.6, -3., -2.2), 1.), ("ring", (0., -3., -3.9), 1.), ("pinky", (-.6, -2.8, -5.3), .7), (("index", 2), (2.2, None, -.7), 1.), (("middle", 2), (1.9, None, -2.4), 1.), (("ring", 2), (1.5, None, -4.1), 1.), ("web", (-1.4, 3., 2.8), .5)], start=dict(all=(45, 0, 45, 25)), keep=.1),
    hold=dict(parts=("mag",), fingers=(.15, -.15, 1), palm=(-.75, -.65, .1), at=("palm", (-3.2, .9, -7.8)), touch={("index", 2): 1., ("index", 3): 3., ("middle", 3): 3., ("middle", 2): 1., ("ring", 3): 2., ("ring", 2): 1., ("thumb", 3): 3., "palm": 1.}, pins=[("index", (-.9, -.2, -1.2), 2.), ("middle", (-2.2, -1.1, -3.), 1.5), ("ring", (-3.6, -1.1, -4.4), 1.), ("thumb", (-3.9, 1.1, -3.2), 2.)], start=dict(index=(10, 0, 15, 8), all=(30, 0, 40, 20)), keep=.12),
    push=dict(parts=("mag", "frame"), over="right", fingers=(.75, -.65, .1), palm=(-.05, 0, 1), at=("palm", (-4.2, .6, -7.5)), touch={"palm": 4.}, pins=[], start=dict(all=(22, 0, 30, 18), index=(14, 0, 22, 12)), keep=1.),
    rack=dict(over="right", fingers=(.35, -.9, -.15), palm=(-.05, -.15, -1), at=("palm", (-2.2, 1.6, 9.4)), touch={"palm": 1., ("index", 3): 3., ("middle", 3): 3., ("ring", 3): 2., ("pinky", 3): 1., ("thumb", 3): 3., ("index", 2): .5, ("middle", 2): .5}, pins=[("index", (-4., -1.5, 6.5), 2.), ("middle", (-2.3, -1.5, 6.3), 2.), ("ring", (-.6, -1.5, 6.4), 1.), ("pinky", (1.1, -1.5, 6.9), 1.5), ("thumb", (-3.6, 1.5, 6.2), 2.)], start=dict(all=(40, 0, 45, 25)), keep=.15, stiff=3.))
RIGHT = ("right", "ready", "button", "catch", "over")


def grip(hands, name, done, how=None):
    how = how or HOW[name]; s = "r" if name in RIGHT else "l"; h = hands[s]; thing = Field({k: HOME[k] for k in how.get("parts", HOME)}); seed = done.get(how.get("seed"))
    if "over" in how: thing.add(done[how["over"]]["v"], done[how["over"]]["n"])
    if seed is not None: how = {**how, "fingers": (1, 0, 0), "palm": (0, 1, 0)}
    if "at" in how: what, at = how["at"]; H0 = h.start(how["fingers"], how["palm"]); v0 = h.skin(T_(np.zeros(21)))[0].numpy(); off = H0 @ (v0[h.web].mean(0) - v0[h.palm_ids].mean(0)); how = {**how, "web": np.array(at) + off}
    print(name, end=""); return solve(h, thing, how, seed=seed)


def main(names=(), views=None, center=dict(hold=(-2, 0, -3), rack=(0, 0, 6))):
    import gun_scene; from PIL import Image
    gun_scene.D, gun_scene.P_ = D, None; r = rig.elias(); hands = {s: Hand(r, s) for s in "lr"}; f = D + "/grips.npz"; done = {}
    if os.path.exists(f): z = np.load(f); done = {n: {k: z[f"{n}/{k}"] for k in "Hpavn"} for n in {x.split("/")[0] for x in z.files if "/" in x}}
    rows = []; names = list(names) or list(HOW)
    for n in names:
        done[n] = o = grip(hands, n, done); left = n not in RIGHT; base = [m for m in gun_scene.gun() if n != "hold" or m[2] in HOW[n]["parts"]]; m = base + [(o["v"], hands["l" if left else "r"].f, "left" if left else "skin")]
        if HOW[n].get("over"): m.append((done["right"]["v"], hands["r"].f, "skin"))
        c = center.get(n, (0, 0, 0)); rows += gun_scene.scene(m, [((c[0] - 4, 38, 6), c, 34), ((c[0] - 4, -38, 6), c, 34), ((c[0] - 30, 16, 22), c, 34), ((c[0] + 20, 28, -12), c, 34)], None, size=(400, 320))
    np.savez_compressed(f, fl=hands["l"].f, fr=hands["r"].f, **{f"{n}/{k}": o[k] for n, o in done.items() for k in "Hpavn"}); S = Image.new("RGB", (1600, 320 * len(names))); [S.paste(p, (i % 4 * 400, i // 4 * 320)) for i, p in enumerate(rows)]; S.save(D + "/grips.png")


if __name__ == "__main__": main(sys.argv[1:])
