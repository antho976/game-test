"""Motion between poses you write yourself (NVIDIA MotionBricks, human model). It knows nothing of words: it gets four poses
that just happened and one to four poses to arrive at, and invents the weight, steps and delays in between.
Runs on the processor. 18 to 58 frames a stretch, longer moves are chained. Model: MOTIONBRICKS_HOME, onnxruntime: ORT_HOME."""
import os, sys
import numpy as np
import soma
from rig import m2rv, rv2m, unit

HOME = os.environ.get("MOTIONBRICKS_HOME", ""); _s = {}
FPS = 30; EDGE = 3


def session():
    if "s" not in _s:
        sys.path.append(os.environ.get("ORT_HOME", "")); import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = int(os.environ.get("BRICKS_THREADS", "6")); o.log_severity_level = 3
        _s["s"] = ort.InferenceSession(f"{HOME}/motionbricks/assets/onnx/soma/mmm_v6_soma_fp32.onnx", o, providers=["CPUExecutionProvider"])
    return _s["s"]


def rest():
    """The turn and place of every joint in the pose MotionBricks counts from (Kimodo counts from the same pose with all turns at zero)."""
    if "rest" not in _s: d = np.load(os.environ.get("MOTIONBRICKS_REST", HOME + "/../soma_rest.npz")); n = [str(x) for x in d["names"]]; W = world(d); i = [n.index(b) for b in soma.kimodo()["names"]]; _s["rest"] = (np.stack([x / np.linalg.norm(x, axis=0) for x in W[i, :3, :3]]), (W[i, :3, 3] - W[i[0], :3, 3]) / 100)
    return _s["rest"]


def world(d):
    path = [str(x) for x in d["paths"]]; W = []
    for q, l in zip(path, d["rest"]): W.append(W[path.index(q.rsplit("/", 1)[0])] @ l if "/" in q else l)
    return np.array(W)


def joints(G, root):
    """Global turns [T,30,3,3] and hip positions [T,3] (metres, y up) -> joint positions [T,30,3]."""
    k = soma.kimodo(); J, par = rest()[1], k["parents"]; p = np.empty((len(G), 30, 3))
    for j, a in enumerate(par): p[:, j] = root if a < 0 else p[:, a] + np.einsum("tij,j->ti", G[:, a], J[j] - J[a])
    return p


def heading(p):
    N = soma.kimodo()["names"]; a = p[..., N.index("RightLeg"), :] - p[..., N.index("LeftLeg"), :]; a = a * [1, 0, 1]; f = np.cross([0., 1, 0], unit(a)); return np.arctan2(f[..., 0], f[..., 2])


def about_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def between(before, after, frames=None, velocity=True):
    """before: (G [4,30,3,3], root [4,3]) the poses just shown. after: the same with 1 to 4 poses to arrive at; the first is met exactly.
    frames: how long, None lets the model choose. -> (G, root, contacts) that starts on the last pose of `before` and ends on the first of `after`."""
    Gb, rb = before; Ga, ra = after; na = len(Ga); pad = lambda x: np.concatenate([x, np.repeat(x[-1:], 4 - na, 0)]); G = np.concatenate([Gb[-4:], pad(Ga)]); root = np.concatenate([rb[-4:], pad(ra)]); p = joints(G, root)
    o = root[3] * [1, 0, 1]; A = about_y(heading(p[3]) - np.pi / 2); p = (p - o) @ A; R = np.einsum("ji,tnjk,nkl->tnil", A, G, rest()[0]); h = heading(p); nxt = [1, 2, 3, 3, 5, 6, 7, 7]
    d = h[nxt] - h; d = np.arctan2(np.sin(d), np.cos(d)); feed = dict(global_root_values=np.column_stack([p[:, 0], np.cos(h), np.sin(h)]), local_root_values=np.column_stack([d * FPS, (p[nxt, 0, 0] - p[:, 0, 0]) * FPS, (p[nxt, 0, 2] - p[:, 0, 2]) * FPS, p[:, 0, 1]]),
        local_poses=np.concatenate([(p[:, 1:] - p[:, :1] * [1, 0, 1]).reshape(8, -1), np.concatenate([R[..., 0], R[..., 1]], -1).reshape(8, -1)], 1))
    has = np.array([1] * 4 + [1] * na + [0] * (4 - na)); speed = has.copy(); speed[3] = 0; speed[3 + na] = 0
    allowed = np.ones(11, int) if frames is None else (np.arange(6, 17) == round((frames + 2 * EDGE) / 4)).astype(int); assert allowed.sum(), "18 to 58 frames"
    run = {k: v[None].astype(np.float32) for k, v in feed.items()}; run.update(has_global_root_values=has[None].astype(np.int32), has_local_root_values=(speed if velocity else has * 0)[None].astype(np.int32), has_local_poses=has[None].astype(np.int32), allowed_pred_num_tokens=allowed[None].astype(np.int32))
    m, n = session().run(["pred_global_motions", "pred_num_tokens"], run); m = m[0, EDGE:int(n[0]) * 4 - EDGE].astype(float); T = len(m); six = m[:, 92:272].reshape(T, 30, 6); x = unit(six[..., :3]); z = unit(np.cross(x, six[..., 3:])); Rm = np.einsum("tnij,nkj->tnik", np.stack([x, np.cross(z, x), z], -1), rest()[0])
    said = m[:, 5:92].reshape(T, 29, 3) + (m[:, :3] * [1, 0, 1])[:, None]; gap = np.linalg.norm(joints(Rm, m[:, :3])[:, 1:] - said, axis=-1) * 100
    out = np.einsum("ij,tnjk->tnik", A, Rm); r = m[:, :3] @ A.T + o; w = np.linspace(0, 1, T); D0 = m2rv(Gb[-1] @ np.swapaxes(out[0], -1, -2)); D1 = m2rv(Ga[0] @ np.swapaxes(out[-1], -1, -2)); _s["miss"] = np.degrees(np.linalg.norm(np.stack([D0, D1]), axis=-1)); miss = np.degrees(np.linalg.norm(np.stack([D0, D1]), axis=-1)).max(-1)
    for t in range(T): out[t] = rv2m(D0 * (1 - w[t]) + D1 * w[t]) @ out[t]
    r = r + (rb[-1] - r[0]) * (1 - w)[:, None] + (ra[0] - r[-1]) * w[:, None]; _s["last"] = dict(frames=T, positions_agree_cm=round(float(gap.mean()), 2), start_miss_deg=round(miss[0], 1), end_miss_deg=round(miss[1], 1)); return out, r, np.clip(m[:, -4:], 0, 1)
