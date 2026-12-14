"""Cloth simulation on the graphics card that gives the clothes their folds, in the poses the game uses.

Each garment is the sculpted sheet (3 mm squares) with a little more cloth than it needs. It is worn by the character's own body,
which moves from the pose the clothes were cut in to a pose taken from a game animation. The result is carried back to the cutting
pose, so it can be baked onto the game mesh as if the folds had been sculpted there.

python drape.py <who> <pose name> <clip or -> <frame> [elbow bend]     reads <CLOTHES_WORK>/<who>/mesh.npz (dump.py), writes <who>/<pose>.npz"""
import os, sys, time
import numpy as np, torch
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, ROOT + "/Art/Animation")
import rig as R
WORK = os.environ["CLOTHES_WORK"]; DEV = "cuda"; T = lambda a, k=torch.float32: torch.as_tensor(np.asarray(a), dtype=k, device=DEV)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

# along = extra length down the sleeve, leg or body, round = extra width, bend = stiffness against folding, crush = resistance to bunching up
CLOTH = {"elias/Jacket_high": dict(along_arm=1.09, along=1.03, round=1.015, bend=.45, wide=.40, gap=.0040, thick=.0032, under=["Trousers_high", "Shirt_high"]),
         "elias/Trousers_high": dict(along_arm=1, along=1.045, round=1.01, bend=.35, wide=.22, gap=.0030, thick=.0030, under=["Boots"]),
         "mara/Jumper_high": dict(along_arm=1.09, along=1.035, round=1.01, bend=.40, wide=.30, gap=.0035, thick=.0036, under=["Trousers_high"]),
         "mara/Trousers_high": dict(along_arm=1, along=1.04, round=1.008, bend=.35, wide=.22, gap=.0028, thick=.0030, under=["Feet"]),
         "lily/Jumper_high": dict(along_arm=1.10, along=1.04, round=1.015, bend=.40, wide=.30, gap=.0035, thick=.0036, under=["Trousers_high"]),
         "lily/Trousers_high": dict(along_arm=1, along=1.04, round=1.008, bend=.35, wide=.22, gap=.0028, thick=.0030, under=["Feet"])}


def person(who): return R.elias() if who == "elias" else R.person(who.capitalize())


def skin_of(z, name, r):
    """Weights on the body's own bones. Bones that only the face has go to the neck or the head."""
    g = [str(x) for x in z[name + "/g"]]; top = r.ix["head"]; v = z[name + "/v"]; b = z[name + "/b"]; w = z[name + "/w"].copy()
    lut = np.array([r.ix.get(n, -1) for n in g] + [-1]); j = lut[b]; lost = (j < 0) & (b >= 0)
    neck = np.where(v[:, 2] > z["chin"], top, r.ix["neck_01"])[:, None]; j = np.where(j < 0, np.broadcast_to(neck, j.shape), j); w[b < 0] = 0
    return j, w / w.sum(1, keepdims=True).clip(1e-9)


def blend(M, j, w): return torch.einsum("nk,nkab->nab", w, M[j])
def move(A, p): return torch.einsum("nab,nb->na", A[:, :3, :3], p) + A[:, :3, 3]


def quads(z, n): return z[n + "/li"].reshape(-1, 4)
def tris(z, n):
    ls, lt, li = z[n + "/ls"], z[n + "/lt"], z[n + "/li"]; out = []
    for k in range(1, lt.max() - 1): m = lt > k + 1; out.append(np.stack([li[ls[m]], li[ls[m] + k], li[ls[m] + k + 1]], 1))
    return np.vstack(out)


def normals(p, f):
    n = torch.zeros_like(p); a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]; x = torch.linalg.cross(b - a, c - a)
    for k in range(3): n.index_add_(0, f[:, k], x)
    return torch.nn.functional.normalize(n, dim=1)


def ahead(Q, E, n):
    """For every edge and direction, the next edge straight on: walks the weave thread by thread."""
    key = lambda a, b: a.astype(np.int64) * n + b; he = {}
    a = np.concatenate([Q[:, i] for i in range(4)]); b = np.concatenate([Q[:, (i + 1) % 4] for i in range(4)]); c = np.concatenate([Q[:, (i + 2) % 4] for i in range(4)])
    k = key(a, b); o = np.argsort(k); k, c = k[o], c[o]                           # the corner after b in the face left of a->b
    def after(a, b):
        q = key(a, b); i = np.searchsorted(k, q).clip(0, len(k) - 1); return np.where(k[i] == q, c[i], -1)
    # straight on from a->b: turn round b from the left face's next corner c; the edge after b->c in the face left of c->b... is b->d
    L = after(a, b); D = after(np.where(L >= 0, L, 0), b); D = np.where(L >= 0, D, -1)
    return a, b, D


def coloured(E, n):
    """Splits links into groups that share no point, so each group can be solved at once."""
    used = np.zeros((n, 64), bool); col = np.empty(len(E), int)
    for i, (a, b) in enumerate(E): k = int(np.argmin(used[a] | used[b])); used[a, k] = used[b, k] = True; col[i] = k
    return [np.nonzero(col == k)[0] for k in range(col.max() + 1)]


def field(z, name, r, P):
    """Where each point of the garment is along the arm (0 shoulder, 1 wrist) and how much it belongs to an arm."""
    G = r.rest[1][0] / 100; out = np.zeros(len(P)); t = np.zeros(len(P)); ax = np.zeros((len(P), 3)); ax[:, 2] = 1
    for s, sg in (("l", 1), ("r", -1)):
        a, b, c = (G[r.ix[k + "_" + s]] for k in ("upperarm", "lowerarm", "hand")); la, lb = np.linalg.norm(b - a), np.linalg.norm(c - b); best = None
        for p0, p1, t0, t1 in ((a, b, 0, la), (b, c, la, la + lb)):
            d = p1 - p0; u = ((P - p0) @ d / (d @ d)); uc = np.clip(u, 0 if p0 is b else -1, 1.3 if p1 is c else 1); dist = np.linalg.norm(P - p0 - uc[:, None] * d, axis=1); tt = t0 + uc * (t1 - t0)
            if best is None: best = [dist, tt, np.repeat((d / np.linalg.norm(d))[None], len(P), 0)]
            else: m = dist < best[0]; best[0][m], best[1][m] = dist[m], tt[m]; best[2][m] = d / np.linalg.norm(d)
        on = step(.02, .09, best[1]) * (P[:, 0] * sg > a[0] * sg - .01); m = on > out; out[m], t[m], ax[m] = on[m], best[1][m] / (la + lb), best[2][m]
    return out, t, ax


def pins(z, name, r, P, on, t):
    """1 = sewn to where the body carries it: collar, cuffs and waist. The rest hangs."""
    zc = P[:, 2]; q = quads(z, name); e = np.sort(np.vstack([q[:, [i, (i + 1) % 4]] for i in range(4)]), 1); u, n = np.unique(e, axis=0, return_counts=True); rim = np.unique(u[n == 1])
    if "Trousers" in name:
        mid = np.abs(P[:, 0]); fork = zc[mid < .012].min()
        return np.maximum.reduce([step(-.07, -.035, zc - zc.max()), .62 * step(.05, .004, zc - zc.min()), step(.085, .050, mid) * step(fork - .13, fork - .07, zc) * step(fork + .10, fork + .05, zc)])
    neck = rim[(np.abs(P[rim, 0]) < .13) & (zc[rim] > r.rest[1][0, r.ix["clavicle_l"], 2] / 100 - .09)]; cuff = rim[on[rim] > .5]
    d = cKDTree(P[neck]).query(P)[0]; c = cKDTree(P[cuff]).query(P)[0]; return np.maximum(step(.05, .015, d), step(.045, .02, c) * (on > .5))


def pose_of(r, who, clip, frame, elbow):
    """Bone matrices from the cutting pose to the wanted one, in metres."""
    lr, lp = (r.lr, r.lp) if clip == "-" else (lambda a: (a[0][frame], a[1][frame]))((lambda c: (c["lr"], c["lp"]))(np.load(f"{ROOT}/Saved/AnimFbx/final/{who.capitalize()}/{clip}.npz"))) if not clip.startswith("idle") else r.idle
    return np.array(lr), np.array(lp)


def drape(who, name, r, z, goal, cfg, carried, frames=70, settle=70, sub=24, log=True):
    P = z[name + "/v"].copy(); n = len(P); q = quads(z, name)
    flat = np.zeros(n)
    if "Trousers" in name: mid = np.abs(P[:, 0]); fork = P[mid < .012, 2].min(); flat = step(.085, .05, mid) * step(fork - .10, fork - .05, P[:, 2]) * step(fork + .12, fork + .07, P[:, 2])     # the crotch is knotted in the sculpt: leave it as it is
    _, t, ax = field(z, name, r, P)
    low = name.split("_")[0]; j, w = skin_of(z, low, r); near = cKDTree(z[low + "/v"]); d, i = near.query(P, k=6); k = 1 / (d + .002) ** 2; k /= k.sum(1, keepdims=True)
    J = len(r.names); W = np.zeros((n, J)); [np.add.at(W, (np.arange(n)[:, None], j[i[:, a]]), w[i[:, a]] * k[:, a, None]) for a in range(6)]
    ed = z[name + '/e']; deg = np.bincount(ed.ravel(), minlength=n)[:, None].clip(1); W = torch.tensor(W, dtype=torch.float32, device=DEV); e0, e1 = T(ed[:, 0], torch.long), T(ed[:, 1], torch.long); dg = T(deg)
    for _ in range(40): W = W + (torch.zeros_like(W).index_add_(0, e0, W[e1]).index_add_(0, e1, W[e0]) / dg - W) * .5
    W = W.cpu().numpy(); lone = W.sum(1) < .5; W[lone, r.ix['spine_03']] = 1
    arms = [i for i, b in enumerate(r.names) if b.startswith(('upperarm', 'lowerarm', 'hand', 'wrist'))]; on = step(.35, .65, W[:, arms].sum(1)); ax = ax * on[:, None] + np.array([0, 0, 1.]) * (1 - on)[:, None]; ax /= np.linalg.norm(ax, axis=1, keepdims=True).clip(1e-6)
    pin = pins(z, name, r, P, on, t)
    # A zip keeps the open edge straight, and the cloth below the waist hangs instead of stacking.
    tame = 1 - .75 * step(1.12, 1.0, P[:, 2] / r.rest[1][0, r.ix["spine_01"], 2] * 100) * (1 - on) if "Trousers" not in name else np.ones(n)
    if name.startswith("Jacket"): zipped = step(.13, .07, np.abs(P[:, 0])) * (P[:, 1] < -.02) * (1 - on); tame = tame * (1 - zipped)
    top = np.argsort(-W, 1)[:, :12]; tw = np.take_along_axis(W, top, 1); tw /= tw.sum(1, keepdims=True); top, tw = T(top, torch.long), T(tw)
    # ---- links: along the threads, across the squares, and two and four squares on against sharp folds
    a, b, D = ahead(q, None, n); E = np.unique(np.sort(np.vstack([q[:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0); S = np.vstack([q[:, [0, 2]], q[:, [1, 3]]])
    ok = D >= 0; B1 = np.unique(np.sort(np.column_stack([a[ok], D[ok]]), 1), axis=0)
    nx = {}; key = a.astype(np.int64) * n + b; o = np.argsort(key); ks, Ds = key[o], D[o]
    def go(a, b): m = (a >= 0) & (b >= 0); q_ = np.where(m, a, 0).astype(np.int64) * n + np.where(m, b, 0); i = np.searchsorted(ks, q_).clip(0, len(ks) - 1); return np.where(m & (ks[i] == q_), Ds[i], -1)
    c1 = D; c2 = go(b, c1); c3 = go(c1, c2); c4 = go(c2, c3); c5 = go(c3, c4); ok = c5 >= 0; B2 = np.unique(np.sort(np.column_stack([a[ok], c5[ok]]), 1), axis=0)
    arm, AX, p_, TM = T(on), T(ax), T(pin), T(tame); X0 = T(P)
    def grown(L):
        L = T(L, torch.long); d = X0[L[:, 1]] - X0[L[:, 0]]; l = d.norm(dim=1); m = (arm[L[:, 0]] + arm[L[:, 1]]) / 2; u = (AX[L[:, 0]] + AX[L[:, 1]]); u = u / u.norm(dim=1, keepdim=True); s = (d * u).sum(1) ** 2 / l.clamp_min(1e-9) ** 2
        g = (cfg["along"] + (cfg["along_arm"] - cfg["along"]) * m) * s + cfg["round"] * (1 - s); free = (1 - torch.maximum(p_[L[:, 0]], p_[L[:, 1]])) * (TM[L[:, 0]] + TM[L[:, 1]]) / 2; return L, l, (g - 1) * free
    links = []
    for L, stiff, push in ((E, 1., .9), (S, .55, .35), (B1, cfg["bend"], None), (B2, cfg["wide"], None)):
        for g in coloured(L, n): links.append((*grown(L[g]), stiff, stiff if push is None else push))
    # ---- what it is worn over: each is a skinned mesh or a garment already draped
    def form(m):
        """The body as thick cloth feels it: without its small shapes."""
        v = z[m + "/v"]
        if m != "Body" or "Trousers" in name: return v
        e = z["Body/e"]; u, ix = np.unique(v.round(5), axis=0, return_inverse=True); e = ix.ravel()[e]; k = np.bincount(e.ravel(), minlength=len(u))[:, None].clip(1); c = u.copy(); much = (step(.16, .12, np.abs(u[:, 0])) * step(.95, 1.05, u[:, 2]))[:, None]
        for _ in range(160): a = np.zeros_like(c); np.add.at(a, e[:, 0], c[e[:, 1]]); np.add.at(a, e[:, 1], c[e[:, 0]]); c += (a / k - c) * .5 * much
        return c[ix.ravel()]
    worn = []
    for m in ["Body", "Head"] + cfg["under"]:
        f = T(tris(z, m), torch.long)
        if m in carried: worn.append((None, carried[m], f, .0030))
        else:
            src = m if m + "/w" in z else "Body"; jj, ww = skin_of(z, src, r)
            if src != m: _, ii = cKDTree(z[src + "/v"]).query(z[m + "/v"]); jj, ww = jj[ii], ww[ii]
            if m == "Boots" or m == "Feet":                  # only one is modelled: the other is its mirror image
                v = z[m + "/v"]; sw = np.array([r.ix.get(n[:-2] + "_r", i) if n.endswith("_l") else i for i, n in enumerate(r.names)]); f = torch.cat([f, f[:, [0, 2, 1]] + len(v)]); worn.append(((T(np.vstack([jj, sw[jj]]), torch.long), T(np.vstack([ww, ww])), T(np.vstack([v, v * [-1, 1, 1]]))), None, f, .002)); continue
            worn.append(((T(jj, torch.long), T(ww), T(form(m))), None, f, .0 if m != "Shirt_high" else .0015))
    # The hands never push the clothes about: in the game they are somewhere else a moment later.
    hand = np.array([any(k in b for k in ("hand", "thumb", "index", "middle", "ring", "pinky")) for b in r.names]); lower = hand | np.array([b.startswith("lowerarm") for b in r.names]) | np.array([b.startswith("upperarm") for b in r.names])
    part = lambda mask: np.concatenate([np.zeros(len(tr[0]), bool) if sk is None else (T(mask, torch.float32)[sk[0]] * sk[1]).sum(1).cpu().numpy() > .5 for sk, tr, f, off in worn])
    base = np.concatenate([sk[2].cpu().numpy() if sk else z[m + "/v"] for m, (sk, tr, f, off) in zip(["Body", "Head"] + cfg["under"], worn)]); which = np.concatenate([np.full(len(sk[2]) if sk else len(tr[0]), k) for k, (sk, tr, f, off) in enumerate(worn)]); bad = np.zeros(len(base), bool)
    if "Trousers" not in name: bad |= (np.abs(base[:, 0]) < .07) & (base[:, 2] < r.rest[1][0, r.ix["thigh_l"], 2] / 100 - .03)          # between the legs nothing is there to hang on
    if "Shirt_high" in cfg["under"]: bad |= (which == 2 + cfg["under"].index("Shirt_high")) & (base[:, 2] < 1.02)          # its tail is inside the trousers
    sleeve = on > .5; may = {True: np.nonzero(~part(hand) & ~bad)[0], False: np.nonzero(~part(lower) & ~bad)[0]}
    hold = torch.maximum(p_ ** 8, cfg.get('keep', 2.5e-4) * (.45 + .55 * torch.maximum(arm, T(float('Trousers' in name)))))      # a weak pull towards the tailored shape, as seams and lining give
    x = X0.clone(); v = torch.zeros_like(x); track = []; LE, l0, g0 = grown(E);
    def strain(x): q_ = (x[LE[:, 1]] - x[LE[:, 0]]).norm(dim=1) / (l0 * (1 + g0)); return q_.mean(), q_.quantile(.995)
    dt = 1 / 60 / sub; g = T([0, 0, -9.81]); t0 = time.time(); lr0, lp0 = r.lr, r.lp; rest = np.linalg.inv(affine(*r.rest)[0])
    for fr in range(frames + settle):
        s = float(step(0, 1, (fr + 1) / frames)); M = T(affine(*r.fk(R.slerp(lr0, goal[0], s)[None], (lp0 + (goal[1] - lp0) * s)[None]))[0] @ rest)
        sew = move(blend(M, top, tw), X0); pts, nrm = [], []
        for sk, tr, f, off in worn:
            p = move(blend(M, sk[0], sk[1]), sk[2]) if sk else tr[fr]; m = normals(p, f); pts.append(p + m * off); nrm.append(m)
        pts, nrm = torch.cat(pts), torch.cat(nrm); pn = pts.cpu().numpy(); tree = {k: cKDTree(pn[m]) for k, m in may.items()}; grow = min(1., (fr + 1) / (frames * .6)); sew0 = sew if fr == 0 else sew_last; sew_last = sew
        for half in range(2):
            c = x.cpu().numpy(); d, i = np.empty((n, 4)), np.empty((n, 4), int)
            for k, m in may.items(): s_ = sleeve == k; dk, ik = tree[k].query(c[s_], k=4, workers=-1); d[s_], i[s_] = dk, m[ik]
            kk = T(1 / (d + .001) ** 2); kk /= kk.sum(1, keepdim=True); i = T(i, torch.long); bp = (pts[i] * kk[..., None]).sum(1); bn = torch.nn.functional.normalize((nrm[i] * kk[..., None]).sum(1), dim=1); touch = T(d[:, 0]) < .05
            dd, ii = cKDTree(c).query(c, k=20, distance_upper_bound=.0075, workers=-1); aa = np.repeat(np.arange(n), 19); bb = ii[:, 1:].ravel(); m = bb < n; aa, bb = aa[m], bb[m]; m = aa < bb; aa, bb = aa[m], bb[m]
            m = (np.linalg.norm(P[aa] - P[bb], axis=1) > .011) & (sleeve[aa] == sleeve[bb]); aa, bb = T(aa[m], torch.long), T(bb[m], torch.long); cnt = torch.zeros(n, device=DEV); one = torch.ones(len(aa), device=DEV); cnt.index_add_(0, aa, one); cnt.index_add_(0, bb, one); cnt = cnt.clamp_min(1)[:, None]
            for u in range(sub // 2):
                at = (half * (sub // 2) + u + 1) / sub; old = x; x = x + v * dt + g * dt * dt
                for L, l, gr, st, pu in links:
                    A, B = L[:, 0], L[:, 1]; e = x[B] - x[A]; q_ = e.norm(dim=1).clamp_min(1e-9); dif = q_ - l * (1 + gr * grow); k = torch.where(dif > 0, st, pu); e = e * (dif * k * .5 / q_)[:, None]; x[A] += e; x[B] -= e
                if len(aa):
                    e = x[bb] - x[aa]; q_ = e.norm(dim=1).clamp_min(1e-9); e = e * ((cfg["thick"] - q_).clamp_min(0) * .5 / q_)[:, None]; mv = torch.zeros_like(x); mv.index_add_(0, aa, -e); mv.index_add_(0, bb, e); x = x + mv / cnt * 1.4
                h = ((x - bp) * bn).sum(1); deep = ((cfg["gap"] - h).clamp_min(0) * touch); x = x + bn * deep[:, None]
                slide = x - old; slide = slide - bn * (slide * bn).sum(1, keepdim=True); hit = (deep > 0).float() * .35; x = x - slide * hit[:, None]
                to = sew0 + (sew - sew0) * at; x = x + (to - x) * hold[:, None]
                v = (x - old) / dt * (.996 if fr < frames + settle * .5 else .98); sp = v.norm(dim=1, keepdim=True); v = v * (3. / sp.clamp_min(3.))
        track.append(x.clone())
        if log and fr % 20 == 19: print(f"DRAPE {who} {name} {fr + 1} speed {float(v.norm(dim=1).mean()):.3f} m/s, inside body {int((h < 0).logical_and(touch).sum())}, stretched {float(strain(x)[0]):.3f} at worst {float(strain(x)[1]):.3f}, self touching {len(aa)}, {time.time() - t0:.0f}s", flush=True)
    A = blend(M, top, tw); inv = torch.linalg.inv(A); 
    for k in (.5, -.52, .5, -.52): x = x + (torch.zeros_like(x).index_add_(0, e0, x[e1]).index_add_(0, e1, x[e0]) / dg - x) * k * (dg > 1)          # takes out the last ripple that is only a thread wide
    back = move(inv, x).cpu().numpy(); return track, back + (P - back) * flat[:, None], x.cpu().numpy(), sew.cpu().numpy()


def affine(gr, gp): m = np.zeros((*gp.shape[:-1], 4, 4)); m[..., :3, :3] = gr; m[..., :3, 3] = gp / 100; m[..., 3, 3] = 1; return m


if __name__ == "__main__":
    who, tag, clip, frame = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); only = sys.argv[5:]
    z = dict(np.load(f"{WORK}/{who}/mesh.npz", allow_pickle=True)); r = person(who); z["chin"] = (r.rest[1][0, r.ix["head"], 2]) / 100 + .01
    b = z["Body/v"]; jj, ww = skin_of(z, "Body", r); print("DRAPE the body and the skeleton agree", np.abs(b[jj[:, 0] == r.ix["hand_l"]].mean(0) - r.rest[1][0, r.ix["hand_l"]] / 100).round(3))
    goal = pose_of(r, who, clip, frame, 0); out, carried = {}, {}
    for name in [k.split("/")[1] for k in CLOTH if k.startswith(who + "/")][::-1]:
        if only and name.split("_")[0] not in only: continue
        carried[name], back, posed, out[name + '/sewn'] = drape(who, name, r, z, goal, CLOTH[f"{who}/{name}"], carried); out[name + "/rest"], out[name + "/posed"] = back, posed; np.savez(f"{WORK}/{who}/{tag}.npz", **out)
