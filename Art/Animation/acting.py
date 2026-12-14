"""Acted moves, motion first: the model plays the whole move from a sentence and only hears what the room asks of it
(where the seat is, where the feet stand, where a hand is at one moment). It finds its own elbows, shoulders and wrists.
The old way (make.py) told every arm where its elbow goes and it showed: elbows out, fists under the chin.
The sentences are in takes.py, the kept tries and what is corrected on them in acted.py."""
import os
import numpy as np
import finish, pose, rig, soma, words
from rig import m2rv, rv2m, slerp, unit

OUT = rig.ROOT + "/Saved/AnimFbx/acts"; FPS = 30


HAND = {"l": "LeftHand", "r": "RightHand"}


def play(r, plan, text, seconds, whole=(), seat=False, feet=True, hands=None, tries=16, seed=1, steps=100, weight=(2.0, 2.0), posture=.6, every=1.0, poses=None):
    """plan: channels of pose.py; only what is asked for below is taken from it.
    poses: {seconds: (lr, lp)} poses out of other moves to pass through.
    whole: seconds at which the whole planned pose is met. seat: the hips stay on it. feet: they stay where the plan has them, and may be seconds. hands: {"r": [seconds]} where the plan has the hand."""
    k = words.model(); torch, m = k["torch"], k["model"]; n = int(round(seconds * FPS)); T = n + 1; t = np.arange(T) / FPS; base = pose.sample(r, plan, t); R, P, short = finish.solved(r, base)
    fix = {b: r.rest[0][0][r.ix[b]].T @ rig.turn(0, v * posture) @ r.rest[0][0][r.ix[b]] for b, v in words.upright(r).items()}
    gl, gp = soma.pose_from(r, R, P); G, Q = r.fk(gl, gp)
    for x, p in (poses or {}).items(): f = min(int(round(x * FPS)), n); a, b = r.fk(p[0][None], p[1][None]); G[f], Q[f] = a[0], b[0]          # real poses, out of other moves
    whole = [*whole, *(poses or {})]; Gk = G.copy()
    for b, F in fix.items(): Gk[:, r.ix[b]] = Gk[:, r.ix[b]] @ F.T
    S, root = soma.to_soma(r, Gk, Q); o = root[0] * [1, 0, 1]; root = root - o; tt = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32)
    d = S[0, 0] @ [0, 0, 1]; first = float(np.arctan2(d[0], d[2])); g, j, _ = m.skeleton.fk(m.skeleton.global_rots_to_local_rots(tt(S)), tt(root)); con = []
    fr = lambda times: torch.tensor(sorted({min(max(int(round(x * FPS)), 0), n) for x in times}))
    if len(whole): f = fr(whole); con.append(k["Full"](m.skeleton, f, j[f], g[f]))
    def ends(names, f, turned=True):
        c = k["End"](m.skeleton, f, j[f], g[f], None, joint_names=names); con.append(c)
        if not turned: c.rot_indices = c.rot_indices[:0]
    if seat or feet is not False:          # the same joints on the same few frames: the model was taught with sparse, whole sets
        f = fr(np.linspace(0, seconds, int(seconds / every) + 1)) if feet is True or seat else fr(feet)
        ends((["Hips"] if seat else []) + (["LeftFoot", "RightFoot"] if feet is not False else []), f)
    for s, times in (hands or {}).items(): ends([HAND[s]], fr(times), False)          # only where: told how a hand is turned, it lifts the elbow to get there
    import time; done = []; portion = 5
    while sum(len(o["root_positions"]) for o in done) < tries:                    # a game next to it can fill the card in the middle of a run: then again, later
        dev = "cuda" if torch.cuda.is_available() and soma.card_is_free() else "cpu"
        try:
            m.to(dev); m.device = dev; now = [c.to(device=dev) for c in con]; torch.manual_seed(seed + len(done)); k1 = min(portion, tries - sum(len(o["root_positions"]) for o in done))
            done.append(m(text, T, steps, constraint_lst=[now] * k1 if now else [], num_samples=k1, cfg_type="separated", cfg_weight=list(weight), first_heading_angle=torch.tensor([first] * k1, device=dev), return_numpy=True, progress_bar=lambda x: x))
        except torch.OutOfMemoryError: print("the card is full, once more", flush=True); portion = max(1, portion // 2); again = True
        else: again = False
        m.to("cpu"); m.device = "cpu"; con = [c.to(device="cpu") for c in con]
        if dev == "cuda": torch.cuda.empty_cache()
        soma.card_done()
        if again: time.sleep(15)
    out = {x: np.concatenate([o[x] for o in done]) for x in ("global_rot_mats", "root_positions")}
    sel = [[b for b, _ in m.skeleton.somaskel77.bone_order_names_with_parents].index(x) for x in k["names"]]; got = []
    for s in range(tries):
        R1, P1 = soma.from_soma(r, out["global_rot_mats"][s][:, sel].astype(float), out["root_positions"][s].astype(float) + o)
        for b, F in fix.items(): R1[b] = R1[b] @ F
        got.append((R1, P1))
    return got, base


def arm_to(r, G, Q, s, goal, hand=None, w=1.0):
    """Moves a wrist to `goal` and keeps the elbow on the side where the move had it."""
    i = r.ix; n = pose.PARTS[s]["a"]; a, b, e = (i[x] for x in n); H = G[e].copy() if hand is None else slerp(G[e], hand, w); to = Q[e] + w * (goal - Q[e]); u = unit(Q[e] - Q[a]); k = (Q[b] - Q[a]) - u * np.dot(Q[b] - Q[a], u)
    old = G[b].copy(); r.limb(G, Q, n, (r.sign["upperarm_" + s], r.sign["lowerarm_" + s]), r.sign["hinge_upperarm_" + s], to, unit(k)); G[e] = H


def look_at(name, r, sets, at=None, n=8, view=(-35,), step=1.0, size=200):
    """Rows are tries, columns are moments."""
    import look; from PIL import Image; rows = []; os.makedirs(OUT + "/sheets", exist_ok=True)
    for k, (gr, gp) in sets:
        f = np.linspace(0, len(gr) - 1, n).round().astype(int) if at is None else [int(x * FPS) for x in at]; p = f"{OUT}/sheets/_{name}_{k}.png"
        look.sheet(p, look.skin(r, gr[f], gp[f]), [f"{name} {k}  {x / FPS:.2f}s" for x in f], (), None, view, step=step, px=size); rows.append(Image.open(p).convert("RGB")); os.remove(p)
    W = max(x.width for x in rows); H = sum(x.height for x in rows); im = Image.new("RGB", (W, H)); y = 0
    for x in rows: im.paste(x, (0, y)); y += x.height
    im.save(f"{OUT}/sheets/{name}.png"); return f"{OUT}/sheets/{name}.png"


def show(name, r, lr, lp, at, views=(-35,), mid=(0, -15, 0), tall=195, step=1.15, px=230, dots=None, close=None):
    """One clip at some moments. close: (point or joint, size in cm, degrees from above) looks at a hand from near."""
    import look; gr, gp = r.fk(lr, lp); f = [int(round(x * FPS)) for x in at]; out = f"{OUT}/sheets/{name}.png"; v = look.skin(r, gr[f], gp[f]); d = None if dots is None else dots[f]
    if close:
        c, size, above = close; k = 100 / size; c = gp[f][:, r.ix[c]] if isinstance(c, str) else np.array(c, float)[None]; M = rig.turn(0, 0, 0); tall = 100; step = 1.04; mid = (0, 0, 0); z = np.array([0, 0, 50.])
        def near(x, yaw): return ((x - c[:, None]) @ (rig.rv2m(rig.X * np.radians(above)) @ rig.rv2m(rig.Z * np.radians(yaw))).T) * k + z
        from PIL import Image; parts = []
        for w in views: o = out + f".{w}.png"; look.sheet(o, near(v, w), [f"{x:.2f}s" for x in at], (), None if d is None else near(d, w), (0,), step=step, tall=tall, px=px, mid=mid); parts.append(Image.open(o).convert("RGB")); os.remove(o)
        im = Image.new("RGB", (parts[0].width, sum(x.height for x in parts))); y = 0
        for x in parts: im.paste(x, (0, y)); y += x.height
        im.save(out); return out
    look.sheet(out, v, [f"{name} {x:.2f}s" for x in at], (), d, views, step=step, tall=tall, px=px, mid=mid); return out


# ---------------------------------------------------------------- from a kept try to a clip
def keyed(keys, t, soft=2.0):
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import gaussian_filter1d
    k = sorted(keys, key=lambda x: x[0]); T = np.array([x[0] for x in k], float); V = np.array([np.atleast_1d(x[1]) for x in k], float)
    if len(T) == 1: return np.repeat(V, len(t), 0)
    v = PchipInterpolator(T, V)(np.clip(t, T[0], T[-1])); return gaussian_filter1d(v, soft, axis=0, mode="nearest") if soft else v


def on_floor(r, gp):
    """Which foot carries weight, per frame, read from the move itself: low and not moving. Columns as words.plant wants them."""
    from scipy.ndimage import binary_closing, binary_opening
    T = len(gp); down = np.zeros((T, 4), bool); i = r.ix
    for k, s in enumerate("lr"):
        b = gp[:, i["ball_" + s]]; v = np.linalg.norm(np.gradient(b, axis=0)[:, :2], axis=-1); on = (v < .45) & (b[:, 2] < r.gp0[i["ball_" + s], 2] + 5); down[:, 2 * k + 1] = binary_opening(binary_closing(np.pad(on, 4, mode="edge"), np.ones(5)), np.ones(5))[4:-4]
    return down


def in_hand(r, s, fist, names=None):
    """Where finger joints are in a hand closed that much, in the hand's own axes. Without names: all of them, as a dict."""
    key = (id(r), s, tuple(np.round(fist, 3)))
    if key not in _tips:
        lr = r.idle[0].copy(); r.close_hand(lr, s, fist); G, Q = r.fk(lr[None], r.idle[1][None]); h = r.ix["hand_" + s]; _tips[key] = {b: G[0, h].T @ (Q[0, r.ix[f"{b}_{s}"]] - Q[0, h]) for b in ("thumb_02", "thumb_03", "index_01", "index_02", "index_03", "middle_01", "middle_02", "middle_03", "pinky_01")}
    d = _tips[key]; return d if names is None else np.mean([d[n] for n in names], 0)


_tips = {}


def mirrored(r, take):
    """The same move with left and right changed."""
    R, P = take; S = np.diag([-1., 1, 1]); R0 = r.rest[0][0]; other = lambda b: b[:-1] + dict(l="r", r="l")[b[-1]] if b[-2:] in ("_l", "_r") else b
    return {b: S @ R[other(b)] @ R0[r.ix[other(b)]].T @ S @ R0[r.ix[b]] for b in R}, P @ S


def settle(r, take, seconds, when=None, seat=None, start=None, end=None, head=None, spine=None, gaze=None, ease=12, touch=(), fists=None, wrists=None, hands=None, calm=.8, feet=True):
    """take: (R, P) of play(). when: [(second in the clip, second in the take)] to hold or hurry a moment. seat: a plan whose hips and feet are met exactly. start/end: exact poses.
    head/spine: [(second, (yaw, pitch, roll))] on top of the move, in degrees. touch: [(side, [(second, weight)], f(second, r, G, Q) -> where the grip point has to be, or where those finger joints have to be when a 4th item names them)]. fists: {side: [(second, (fingers, thumb, index))]}
    gaze: [(second, (yaw, pitch, roll))] where the face points, whatever the body does; the neck shares it. ease: frames into start and out to end.
    wrists: {side: [(second, (yaw, pitch, roll))]} turns the hand itself, in the body's space.
    hands: {side: [(second, fingers, palm, weight)]} where the fingers point and the palm looks, for a hand that holds or shows something."""
    R, P = take; n0 = len(P) - 1; n = int(round(seconds * FPS)); t = np.arange(n + 1) / FPS; x = np.interp(t, *np.array(when, float).T) * FPS if when else np.minimum(t * FPS, n0); a = np.clip(x.astype(int), 0, n0); b = np.minimum(a + 1, n0); w = x - a
    if when:                              # no jolt where the speed changes
        from scipy.ndimage import gaussian_filter1d
        x = gaussian_filter1d(x, 4, mode="nearest"); a = np.clip(x.astype(int), 0, n0); b = np.minimum(a + 1, n0); w = x - a
    R = {k: finish.smooth_rot(slerp(v[a], v[b], w), calm) for k, v in R.items()}; P = P[a] * (1 - w)[:, None] + P[b] * w[:, None]; i = r.ix
    def add(bones, keys):
        v = keyed(keys, t, 3)
        for f in range(n + 1):
            tot = 0
            for bone, share in bones: R[bone][f] = rig.turn(*(v[f] * share)) @ R[bone][f]
    if spine: add([(b, rig.SHARE[b]) for b in rig.SPINE] + [(b, 1) for b in ("neck_01", "neck_02", "head") + tuple(f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand"))], spine)
    if head: add([("neck_01", .35), ("neck_02", .7), ("head", 1.)], head)
    if gaze:
        v = keyed(gaze, t, 3); H0 = r.rest[0][0][i["head"]]
        for f in range(n + 1):
            D = rig.turn(*v[f]) @ H0 @ R["head"][f].T
            for b, share in (("neck_01", .30), ("neck_02", .62), ("head", 1.)): R[b][f] = rv2m(m2rv(D) * share) @ R[b][f]
    if seat:
        c = pose.sample(r, seat, t); none = {s: np.zeros(n + 1) for s in "lr"}; Rp, Pp, _ = finish.solved(r, c); P = Pp + (P - Pp) * .15; lr, lp = finish.contacts(r, R, P, c, none)
    else:
        lr, lp = soma.pose_from(r, R, P)
        if feet: gr, gp = r.fk(lr, lp); lr, lp = words.plant(r, {b: gr[:, i[b]] for b in finish.MAIN}, gp[:, i["pelvis"]], on_floor(r, gp))
    import make
    for p, e in ((start, False), (end, True)):
        if p is not None: print("   bent", "to end" if e else "from start", round(make.snap(lr, lp, p, e, ease), 1), "deg")
    gr, gp = r.fk(lr, lp); far = 0
    if wrists:
        for s, keys in wrists.items():
            v = keyed(keys, t, 3)
            for f in range(n + 1): gr[f, i["hand_" + s]] = rig.turn(*v[f]) @ gr[f, i["hand_" + s]]
    for s, keys in (hands or {}).items():
        F, N, W = (keyed([(k[0], k[c]) for k in keys], t, 3) for c in (1, 2, 3))
        for f in range(n + 1): gr[f, i["hand_" + s]] = slerp(gr[f, i["hand_" + s]], rig.frame(F[f], N[f]) @ r.palm[s].T, float(np.clip(W[f, 0], 0, 1)))
    shut = {s: keyed((fists or {}).get(s, [(0, (.12, .1, .05))]), t, 1.5) for s in "lr"}
    for s, weight, where, *tip in touch:
        wt = keyed([(a, b) for a, b in weight], t, 1.5)[:, 0]
        for f in range(n + 1):
            if wt[f] < .005: continue
            H = gr[f, i["hand_" + s]]; goal = where(t[f], r, gr[f], gp[f]) - H @ (in_hand(r, s, shut[s][f], tip[0]) if tip else r.grip[s]); far = max(far, wt[f] * float(np.linalg.norm(goal - gp[f, i["hand_" + s]]))); arm_to(r, gr[f], gp[f], s, gp[f, i["hand_" + s]] + (goal - gp[f, i["hand_" + s]]) * wt[f])
    if touch or wrists or hands: lr, lp = soma.pose_from(r, {b: gr[:, i[b]] for b in finish.MAIN}, gp[:, i["pelvis"]])
    if touch: print("   hands moved by at most", round(far, 1), "cm")
    for s in "lr":
        for f in range(n + 1): r.close_hand(lr[f], s, shut[s][f])
    return lr, lp


def hand_over(r, key, lr, lp, loop=False):
    """To the game: Tools/Characters/import_anims.py reads the tracks."""
    import export, json, make
    gr, gp = r.fk(lr, lp); T = len(lr); who, name = key.split("/"); np.savez_compressed(make.path("final", key), lr=lr, lp=lp, names=r.names); os.makedirs(os.path.dirname(make.path("tracks", key, "json")), exist_ok=True)
    json.dump(dict(who=who, name=name, fps=FPS, frames=T - 1, loop=loop, made_on="own body", bones=export.bones(r, lr, lp), check=[dict(frame=int(k), **{b: np.round(rig.flip_p(gp[k, r.ix[b]]), 2).tolist() for b in ("pelvis", "head", "hand_l", "hand_r", "foot_l", "foot_r")}) for k in (0, (T - 1) // 2, T - 1)]), open(make.path("tracks", key, "json"), "w"))
