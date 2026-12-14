"""The bridge to Kimodo. Moves poses between a MetaHuman Rig and Kimodo's 30-joint SOMA skeleton, and runs the model on
the processor, or on the graphics card while nobody plays. The model fills in between key poses; with a sentence (words.py, say.py) it also knows what the person is doing."""
import glob, os, subprocess, sys, types
import numpy as np
from rig import *

KIMODO = os.environ.get("KIMODO_HOME", os.path.expanduser("~/tools/kimodo")); MODEL = "Kimodo-SOMA-RP-v1.2"
K = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])                                    # SOMA is y up, facing +z
LIMBS = {f"{a}_{s}": (f"{S}{b}", (1 if s == "l" else -1) * X, -Z * 0 + Y * 0 + (-Z if s == "l" else Z)) for s, S in (("l", "Left"), ("r", "Right")) for a, b in (("upperarm", "Arm"), ("lowerarm", "ForeArm"))}
_k = {}


def card_is_free(wait=600):
    """The card is shared with games and other sessions. One run at a time, and it waits up to `wait` seconds for the 2.3 GB it takes: the processor needs twenty times as long.
    Call card_done() as soon as the model is off the card again."""
    if os.environ.get("KIMODO_CPU"): return False
    import fcntl, time
    os.makedirs("/tmp/cradle-engine", exist_ok=True); end = time.time() + wait
    if "turn" not in _k: f = open("/tmp/cradle-engine/kimodo", "a"); fcntl.flock(f, fcntl.LOCK_EX); _k["turn"] = f
    while True:
        try:
            if int(subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"])) + 2300 < 11900: return True
        except (OSError, ValueError, subprocess.CalledProcessError): return False
        if time.time() > end: card_done(); return False
        time.sleep(3)


def card_done():
    """Lets the next one on the card."""
    f = _k.pop("turn", None)
    if f: f.close()


def kimodo():
    """The model, without its text encoder and without touching the network."""
    if "model" in _k: return _k
    import torch
    sys.path.insert(0, KIMODO + "/repo"); stub = types.ModuleType("kimodo.model.llm2vec"); stub.LLM2VecEncoder = object; sys.modules["kimodo.model.llm2vec"] = stub
    os.environ.update(CHECKPOINT_DIR=KIMODO + "/weights", HF_HUB_OFFLINE="1")
    from kimodo.model.load_model import load_model
    from kimodo.constraints import FullBodyConstraintSet, EndEffectorConstraintSet

    class NoText(torch.nn.Module):
        def forward(self, texts): return torch.zeros(len(texts), 1, 4096), [0] * len(texts)
    torch.set_num_threads(8); m = load_model(MODEL, device="cpu", text_encoder=NoText()); sk = m.skeleton
    _k.update(torch=torch, model=m, names=[b for b, _ in sk.bone_order_names_with_parents], joints=sk.neutral_joints.numpy().astype(float), parents=[int(p) for p in sk.joint_parents], Full=FullBodyConstraintSet, End=EndEffectorConstraintSet); return _k


def calibration(rig):
    """Constant turn between each SOMA joint (arms out, palms down) and the MetaHuman bone that does the same job."""
    k = kimodo(); N = k["names"]; J = k["joints"] @ K.T; G, p, i = rig.rest[0][0], rig.rest[1][0], rig.ix; C = {}
    for b in ("pelvis", "neck_01", "neck_02", "head"): C[b] = G[i[b]]
    for s, S in (("l", "Left"), ("r", "Right")):
        side = X if s == "l" else -X
        for b in ("upperarm", "lowerarm"):
            n = f"{b}_{s}"; h = rig.sign["hinge_upperarm_" + s]; t = frame(side, np.cross(side, -Y)); local = frame(X * rig.sign[n], Z * h); C[n] = t @ local.T
        for b in ("thigh", "calf"):
            n = f"{b}_{s}"; t = frame(-Z, np.cross(-Z, Y)); local = frame(X * rig.sign[n], Z * rig.sign["hinge_thigh_" + s]); C[n] = t @ local.T
        C["hand_" + s] = frame(side, -Z) @ rig.palm[s].T
        for b, j, c in (("foot", "Foot", "ToeBase"), ("ball", "ToeBase", None)):
            d = p[i["ball_" + s]] - p[i["foot_" + s]]; d[2] = 0; C[f"{b}_{s}"] = frame(-Y, Z) @ frame(d, Z).T @ G[i[f"{b}_{s}"]]
        a, b = N.index(S + "Shoulder"), N.index(S + "Arm"); C["clavicle_" + s] = frame(J[b] - J[a], Z) @ frame(p[i["upperarm_" + s]] - p[i["clavicle_" + s]], Z).T @ G[i["clavicle_" + s]]
    return C


PAIR = dict(pelvis="Hips", neck_01="Neck1", neck_02="Neck2", head="Head"); PAIR.update({f"{a}_{s}": S + b for s, S in (("l", "Left"), ("r", "Right")) for a, b in (("clavicle", "Shoulder"), ("upperarm", "Arm"), ("lowerarm", "ForeArm"), ("hand", "Hand"), ("thigh", "Leg"), ("calf", "Shin"), ("foot", "Foot"), ("ball", "ToeBase"))})


def ratios(rig):
    k = kimodo(); J, N = k["joints"], k["names"]; leg = J[N.index("LeftLeg"), 1] - J[N.index("LeftFoot"), 1]; mine = sum(rig.leg["l"]) / 100
    mid = (J[N.index("LeftLeg")] + J[N.index("RightLeg")]) / 2; ankle = J[N.index("LeftFoot"), 1] - J[N.index("LeftToeBase"), 1]
    return leg / mine, mid, ankle


def to_soma(rig, gr, gp):
    """-> global joint rotations [T,30,3,3] and root positions [T,3], metres, y up."""
    k = kimodo(); C = calibration(rig); N = k["names"]; T = len(gr); out = np.repeat(np.eye(3)[None, None], T * 30, 0).reshape(T, 30, 3, 3); i = rig.ix; D = {}
    for b, j in PAIR.items(): D[j] = gr[:, i[b]] @ C[b].T
    G = rig.rest[0][0]
    for b, j in (("spine_01", "Spine1"), ("spine_02", "Spine2"), ("spine_05", "Chest")): D[j] = gr[:, i[b]] @ G[i[b]].T
    par = {n: (N[p] if p >= 0 else None) for n, p in zip(N, k["parents"])}
    for n in N: D.setdefault(n, None)
    for n in N:
        if D[n] is None: D[n] = D[par[n]]
        out[:, N.index(n)] = K.T @ D[n] @ K
    r, mid, ankle = ratios(rig); hip = (gp[:, i["thigh_l"]] + gp[:, i["thigh_r"]]) / 2; floor = rig.rest[1][0, i["foot_l"], 2]
    h = np.stack([hip[:, 0] / 100 * r, (hip[:, 2] - floor) / 100 * r + ankle, -hip[:, 1] / 100 * r], -1)
    return out, h - np.einsum("tij,j->ti", out[:, 0], mid)


def from_soma(rig, G, root):
    """Kimodo's motion -> global rotations of the main MetaHuman bones and the pelvis path."""
    k = kimodo(); C = calibration(rig); N = k["names"]; D = {b: K @ G[:, N.index(j)] @ K.T for b, j in PAIR.items()}; out = {b: D[b] @ C[b] for b in PAIR}; R = rig.rest[0][0]; i = rig.ix
    s1, s2, ch = (K @ G[:, N.index(j)] @ K.T for j in ("Spine1", "Spine2", "Chest"))
    for b, d in dict(spine_01=s1, spine_02=s2, spine_03=slerp(s2, ch, .4), spine_04=slerp(s2, ch, .8), spine_05=ch).items(): out[b] = d @ R[i[b]]
    r, mid, ankle = ratios(rig); h = root + np.einsum("tij,j->ti", G[:, 0], mid); floor = rig.rest[1][0, i["foot_l"], 2]
    hip = np.stack([h[:, 0] / r * 100, -h[:, 2] / r * 100, (h[:, 1] - ankle) / r * 100 + floor], -1); off = (rig.lp[i["thigh_l"]] + rig.lp[i["thigh_r"]]) / 2
    return out, hip - np.einsum("tij,j->ti", out["pelvis"], off)


def pose_from(rig, main, pelvis):
    """Main bone rotations + pelvis path -> full global pose."""
    T = len(pelvis); i = rig.ix; lr = np.repeat(rig.idle[0][None], T, 0); lp = np.repeat(rig.idle[1][None], T, 0); full = {i["root"]: np.repeat(np.eye(3)[None], T, 0) @ rig.idle[0][0]}
    full.update({i[b]: g for b, g in main.items()})
    for j, g in full.items():
        p = rig.parent[j]
        if p >= 0: lr[:, j] = np.swapaxes(full[p], -1, -2) @ g
    lp[:, i["pelvis"]] = pelvis @ rig.idle[0][0]; return lr, lp


def fill(rig, gr, gp, frames, samples=4, steps=60, seed=0, ends=None, weight=2.0, kind="full", text=""):
    """Keeps the poses at `frames` and lets Kimodo invent the rest. ends = {joint group: frames} for hands and feet that stay put."""
    if text: import words; words.model()
    k = kimodo(); torch = k["torch"]; m = k["model"]; G, root = to_soma(rig, gr, gp); T = len(gr); o = root[0] * [1, 0, 1]; root = root - o
    tt = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32); lr = m.skeleton.global_rots_to_local_rots(tt(G)); g, j, _ = m.skeleton.fk(lr, tt(root)); con = []
    if len(frames): f = torch.tensor(list(frames)); con.append(k["Full"](m.skeleton, f, j[f], g[f]))
    for names, fr in (ends or {}).items():
        f = torch.tensor(list(fr)); con.append(k["End"](m.skeleton, f, j[f], g[f], None, joint_names=list(names)))
    dev = "cuda" if torch.cuda.is_available() and card_is_free() else "cpu"; m.to(dev); m.device = dev; con = [c.to(device=dev) for c in con]
    torch.manual_seed(seed); d = G[0, 0] @ [0, 0, 1]; head = float(np.arctan2(d[0], d[2]))
    out = m(text, T, steps, constraint_lst=[con] * samples, num_samples=samples, cfg_type="separated", cfg_weight=[2.0 if text else 0.0, weight], first_heading_angle=torch.tensor([head] * samples, device=dev), return_numpy=True, progress_bar=lambda x: x)
    m.to("cpu"); m.device = "cpu"
    if dev == "cuda": torch.cuda.empty_cache()
    card_done()
    sel = [[b for b, _ in m.skeleton.somaskel77.bone_order_names_with_parents].index(n) for n in k["names"]]; res = []
    for s in range(samples): res.append(from_soma(rig, out["global_rot_mats"][s][:, sel].astype(float), out["root_positions"][s].astype(float) + o))
    return res, out["posed_joints"][:, :, sel], j.numpy()
