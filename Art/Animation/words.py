"""Clips made from a description.   ~/tools/kimodo/venv-gpu/bin/python Art/Animation/words.py [name ...] [--fresh]
A sentence -> Llama 3 (8-bit, on the processor, kimodo.cpp) -> Kimodo -> Elias's skeleton -> feet held still while they carry weight.
Saves every try as Saved/AnimFbx/words/<name>_<n>.npz and prints what is wrong with each. PICKS in wordclips.py says which are kept; --export hands those to the game."""
import hashlib, os, subprocess, sys, tempfile
import numpy as np
from scipy.ndimage import gaussian_filter1d
import finish, rig, soma
from rig import m2rv, rv2m, turn, unit

HOME = os.environ.get("KIMODO_TEXT", os.path.expanduser("~/dev3/tools-kimodo")); OUT = rig.ROOT + "/Saved/AnimFbx/words"; FPS = 30
sys.path.append(HOME + "/lib")                      # motion_correction, Kimodo's own clean-up of sliding feet


def meaning(text):
    """The sentence as 4096 numbers. Kept on disk, so each sentence is only read once."""
    f = f"{OUT}/text/{hashlib.md5(text.encode()).hexdigest()}.f32"; os.makedirs(os.path.dirname(f), exist_ok=True)
    if not os.path.exists(f):
        with tempfile.NamedTemporaryFile("w", suffix=".txt") as t:
            t.write(text); t.flush(); subprocess.run([HOME + "/cpp/build/cpu/kmd-encode", HOME + "/text/Llama-3-Kimodo-Q8_0.gguf", t.name, f], check=True, env={**os.environ, "KIMODO_THREADS": "8"})
    v = np.fromfile(f, np.float32); assert v.shape == (4096,) and np.isfinite(v).all(), text; return v


def model():
    k = soma.kimodo(); torch = k["torch"]
    if "words" not in k:
        class Words(torch.nn.Module):
            def forward(self, texts): return torch.tensor(np.stack([meaning(t) for t in texts]))[:, None].to(k["model"].device), [1] * len(texts)
        k["model"].text_encoder = Words(); k["words"] = True
    return k


TORSO = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"]


def pitch(R, b, r):
    """How far a bone is tipped forward from its rest pose, in degrees, whatever way he faces."""
    d = R[b] @ r.rest[0][0][r.ix[b]].T; f, u = -d[..., :, 1], d[..., :, 2]; return np.degrees(np.arctan2(-f[..., 2], np.hypot(f[..., 0], f[..., 1])))


def upright(r):
    """Elias's spine curves differently from the model's, which left him leaning back with his chin up. Both stand still here, and the difference is taken out of every clip."""
    f = OUT + "/upright.npz"
    if not os.path.exists(f):
        all_ = act(r, "A person stands still and looks straight ahead.", 4, tries=8, seed=3, raw=True); his = {b: pitch({b: r.gr0[r.ix[b]]}, b, r) for b in TORSO}
        np.savez(f, **{b: np.float64(his[b] - np.mean([pitch(R, b, r)[30:].mean() for R, _, _ in all_])) for b in TORSO})
    return {b: float(v) for b, v in np.load(f).items()}


def act(r, text, seconds, path=None, poses=None, tries=4, seed=1, steps=100, weight=(2.0, 2.0), posture=1.0, raw=False):
    """text: one sentence. path: {frame: (left, forward)} in cm, or a speed in cm/s for a straight line.
    The model loses its feeling for the floor about 15 m from where it starts, so nothing may go further than 14.
    poses: (lr, lp, {clip frame: pose index}) whole-body poses to pass through. posture: how much of upright() to use; less is straighter. Returns [(R, P, down)] for each try."""
    k = model(); from kimodo.constraints import Root2DConstraintSet
    torch, m = k["torch"], k["model"]; T = int(round(seconds * FPS)) + 1; con = []; o = np.zeros(3); head = 0.; ratio = soma.ratios(r)[0]; tt = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32)
    fix = {} if raw else {b: r.rest[0][0][r.ix[b]].T @ turn(0, v * posture) @ r.rest[0][0][r.ix[b]] for b, v in upright(r).items()}
    if poses:
        lr, lp, at = poses; f = list(at); gr, gp = r.fk(lr[[at[x] for x in f]], lp[[at[x] for x in f]])
        for b, F in fix.items(): gr[:, r.ix[b]] = gr[:, r.ix[b]] @ F.T
        G, root = soma.to_soma(r, gr, gp); o = root[0] * [1, 0, 1]; d = G[0, 0] @ [0, 0, 1]; head = float(np.arctan2(d[0], d[2]))
        g, j, _ = m.skeleton.fk(m.skeleton.global_rots_to_local_rots(tt(G)), tt(root - o)); con.append(k["Full"](m.skeleton, torch.tensor(f), j, g))
    if path is not None:
        p = np.stack([np.zeros(T), np.arange(T) / FPS * path], -1) if np.isscalar(path) else np.stack([np.interp(np.arange(T), list(path), [v[i] for v in path.values()]) for i in (0, 1)], -1)
        con.append(Root2DConstraintSet(m.skeleton, torch.arange(T), tt(p / 100 * ratio), global_root_heading=tt(np.tile([1., 0.], (T, 1))) if np.isscalar(path) else None))
    if path is not None: assert np.linalg.norm(p, axis=-1).max() <= 1400, "further than 14 m"
    dev = "cuda" if torch.cuda.is_available() and soma.card_is_free() else "cpu"; m.to(dev); m.device = dev; con = [c.to(device=dev) for c in con]; torch.manual_seed(seed)
    out = m(text, T, steps, constraint_lst=[con] * tries if con else [], num_samples=tries, cfg_type="separated", cfg_weight=list(weight), first_heading_angle=torch.tensor([head] * tries, device=dev), post_processing=True, return_numpy=True, progress_bar=lambda x: x)
    m.to("cpu"); m.device = "cpu"
    if dev == "cuda": torch.cuda.empty_cache()
    soma.card_done()
    sel = [[b for b, _ in m.skeleton.somaskel77.bone_order_names_with_parents].index(n) for n in k["names"]]
    got = [(*soma.from_soma(r, out["global_rot_mats"][s][:, sel].astype(float), out["root_positions"][s].astype(float) + o), out["foot_contacts"][s].astype(bool)) for s in range(tries)]
    for R, P, _ in got:
        for b, F in fix.items(): R[b] = R[b] @ F
    return got


def runs(on, least=3):
    """Stretches of True, short gaps and blips ignored."""
    e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); e = e.reshape(-1, 2).tolist(); out = []
    for a, b in e:
        if out and a - out[-1][1] <= 2: out[-1][1] = b
        else: out.append([a, b])
    return [(a, b) for a, b in out if b - a >= least]


def feet(down):
    """[T, 4]: left heel, left toe, right heel, right toe. The 1.2 model gives six, with the tip of each toe as a third; read as four, the right foot was nailed down by the left one's steps."""
    return down[:, [0, 1, 3, 4]] if down.shape[1] == 6 else down


def plant(r, R, P, down):
    """His legs are not the model's legs, so steps land a little off. Each foot is held at one spot for as long as it is down, and eased between."""
    down = feet(down)
    T = len(P); i = r.ix; lr, lp = soma.pose_from(r, R, P); gr, gp = r.fk(lr, lp); floor = r.gp0[i["ball_l"], 2]
    for side, s in enumerate("lr"):
        ball = gp[:, i["ball_" + s]]; off = np.zeros((T, 3)); known = np.zeros(T, bool)
        for a, b in runs(down[:, 2 * side] | down[:, 2 * side + 1]):
            toe = np.flatnonzero(down[a:b, 2 * side + 1]) + a; spot = np.median(ball[toe if len(toe) else np.arange(a, b)], 0); spot[2] = floor; at = toe if len(toe) else np.arange(a, b); off[at] = spot - ball[at]; known[at] = True
        if known.any():
            x = np.arange(T)
            for c in range(3): off[:, c] = np.interp(x, x[known], off[known, c])
            off = gaussian_filter1d(off, 1.0, axis=0, mode="nearest")
        off[:, 2] = np.maximum(off[:, 2], floor - .3 - ball[:, 2])        # never through the floor
        for f in range(T):
            n = [f"{b}_{s}" for b in ("thigh", "calf", "foot")]; G, Q = gr[f], gp[f]; a, b, e = (i[x] for x in n); foot = G[e].copy(); u = unit(Q[e] - Q[a]); knee = (Q[b] - Q[a]) - u * np.dot(Q[b] - Q[a], u); toe = G[i["ball_" + s]].copy()
            r.limb(G, Q, n, (r.sign["thigh_" + s], r.sign["calf_" + s]), r.sign["hinge_thigh_" + s], Q[e] + off[f], knee); G[e] = foot; G[i["ball_" + s]] = toe
    return soma.pose_from(r, {b: gr[:, i[b]] for b in finish.MAIN}, P)


def judge(r, lr, lp, down):
    down = feet(down)
    gr, gp = r.fk(lr, lp); i = r.ix; slide = 0.
    for side, s in enumerate("lr"):
        for a, b in runs(down[:, 2 * side + 1]): slide = max(slide, float(np.linalg.norm(gp[a:b, i["ball_" + s], :2] - gp[a, i["ball_" + s], :2], axis=-1).max()))
    v = np.linalg.norm(np.diff(gp[:, [i[b] for b in ("hand_l", "hand_r", "head", "pelvis")]], 3, axis=0), axis=-1)
    return dict(slide_cm=round(slide, 1), jerk_cm=round(float(v.max()), 1), lowest_cm=round(float(min(gp[:, i["ball_" + s], 2].min() for s in "lr") - r.gp0[i["ball_l"], 2]), 1), far_cm=round(float(np.linalg.norm(gp[-1, i["pelvis"], :2] - gp[0, i["pelvis"], :2]))), moved_head_cm=round(float(np.ptp(gp[:, i["head"]] - gp[:, i["pelvis"]], axis=0).max()), 1))


def loop(r, lr, lp, speed, short=70, long=150, mix=8):
    """Cuts several strides out of a straight walk or run that join up, and takes the way forward out. Returns the loop and how well it joins."""
    T = len(lr); i = r.ix; short = min(short, int(T * .42)); long = min(long, T - 20); lp = lp.copy(); lp[:, i["pelvis"]] -= (np.arange(T) / FPS * speed)[:, None] * (rig.P(0, 1, 0) @ lr[0, 0]); gr, gp = r.fk(lr, lp)
    x = gp[:, [i[b] for b in ("pelvis", "spine_05", "head", "hand_l", "hand_r", "foot_l", "foot_r", "ball_l", "ball_r", "calf_l", "calf_r")]].reshape(T, -1); x = np.c_[x, np.gradient(x, axis=0) * 4]; best = (1e9, 0, 0)
    for a in range(8, T - short - mix - 3):
        for b in range(a + short, min(a + long, T - mix - 2)):
            e = np.abs(x[a] - x[b]).mean() + np.abs(x[a + mix // 2] - x[b + mix // 2]).mean()
            if e < best[0]: best = (e, a, b)
    # What is left of the difference is spread over the whole loop, half of it before the join and half after, so there is nothing to see at any one moment.
    e, a, b = best; R, P = lr[a:b + 1].copy(), lp[a:b + 1].copy(); share = (np.arange(b - a + 1) / (b - a) - .5)[:, None]; R = R @ rv2m(m2rv(np.swapaxes(lr[b], -1, -2) @ lr[a])[None] * share[..., None]); P = P + (lp[a] - lp[b])[None] * share[..., None]
    R[-1], P[-1] = R[0], P[0]; c = P[:, i["pelvis"]]; mid = c.mean(0); mid = rig.P(0, 0, 1) @ lr[0, 0] * (mid @ (rig.P(0, 0, 1) @ lr[0, 0])); P[:, i["pelvis"]] += mid - c.mean(0); return R, P, round(float(e), 2), (a, b)


def facing(r, lr, lp):
    """How far the hips swing away from straight ahead, in degrees."""
    d = r.fk(lr, lp)[0][:, r.ix["pelvis"]] @ r.rest[0][0][r.ix["pelvis"]].T; return round(float(np.degrees(np.abs(np.arctan2(d[:, 0, 1], d[:, 1, 1]))).max()))


def save(name, n, lr, lp, down): os.makedirs(OUT, exist_ok=True); np.savez_compressed(f"{OUT}/{name}_{n}.npz", lr=lr, lp=lp, down=down)


def arms_in(r, lr, lp, wide):
    """Hands that swing out sideways come in towards `wide` cm from the middle of the body; the upper arm does it, so the swing itself stays."""
    gr, gp = r.fk(lr, lp); i = r.ix; lr = lr.copy()
    for s, side in (("l", 1), ("r", -1)):
        a, h = gp[:, i["upperarm_" + s]], gp[:, i["hand_" + s]]; d = h - a; now = (h - gp[:, i["pelvis"]])[:, 0] * side; want = np.where(now > wide, wide + 4 * np.tanh((now - wide) / 16), now); flat = np.hypot(d[:, 0], d[:, 2])
        was = np.arcsin(np.clip(d[:, 0] * side / flat, -1, 1)); turned = gaussian_filter1d(np.arcsin(np.clip((d[:, 0] * side + want - now) / flat, -1, 1)) - was, 2, mode="wrap")
        R = rv2m(np.array([0., 1, 0]) * (-turned * side)[:, None]); b = i["upperarm_" + s]; up = gr[:, b] @ np.swapaxes(lr[:, b], -1, -2); lr[:, b] = np.swapaxes(up, -1, -2) @ R @ gr[:, b]
    lr[-1] = lr[0]; return lr


def export(r, picks):
    """The kept tries as bone tracks for Tools/Characters/import_anims.py."""
    import export as ex, json
    for name, (clip, n, loops, *wide) in picks.items():
        d = np.load(f"{OUT}/{clip}_{n}{'_loop' if loops else ''}.npz"); lr, lp = d["lr"], d["lp"]; T = len(lr); lr = arms_in(r, lr, lp, *wide) if wide else lr; _, gp = r.fk(lr, lp); f = f"{rig.ROOT}/Saved/AnimFbx/tracks/Elias/{name}.json"; os.makedirs(os.path.dirname(f), exist_ok=True)
        check = [dict(frame=k, **{b: np.round(rig.flip_p(gp[k, r.ix[b]]), 2).tolist() for b in ("pelvis", "head", "hand_l", "hand_r", "foot_l", "foot_r")}) for k in (0, (T - 1) // 2, T - 1)]
        json.dump(dict(who="Elias", name=name, fps=FPS, frames=T - 1, loop=loops, made_on="own body", bones=ex.bones(r, lr, lp), check=check), open(f, "w")); print(name, clip, n, round((T - 1) / FPS, 2), "s")


if __name__ == "__main__":
    import wordclips
    if "--export" in sys.argv: export(rig.elias(), wordclips.PICKS); sys.exit()
    want = [a for a in sys.argv[1:] if not a.startswith("--")]; r = rig.elias()
    for name, c in wordclips.CLIPS.items():
        if want and name not in want: continue
        if "--fresh" not in sys.argv and os.path.exists(f"{OUT}/{name}_0.npz"): continue
        for n, (R, P, down) in enumerate(act(r, **(c["make"](r) if callable(c["make"]) else c["make"]))):
            lr, lp = plant(r, R, P, down); save(name, n, lr, lp, down); j = judge(r, lr, lp, down)
            if not callable(c["make"]) and c["make"].get("path"): q = loop(r, lr, lp, c["make"]["path"]); np.savez_compressed(f"{OUT}/{name}_{n}_loop.npz", lr=q[0], lp=q[1], down=down[q[3][0]:q[3][1] + 1]); j.update(join_cm=q[2], frames=q[3], faces_off=facing(r, q[0], q[1]))
            print(name, n, j, flush=True)
