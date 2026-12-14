"""Makes the clips.   python make.py [Elias/PickFloor ...] [--fresh] [--sheet]
Plan (clips.py) -> Kimodo -> exact feet, hands and end poses -> Saved/AnimFbx. Run with Kimodo's venv."""
import hashlib, json, os, sys, time
import numpy as np
import finish, look, pose, rig, soma
from clips import CLIPS
from say import SAY
from rig import m2q, m2rv, rv2m, slerp, turn, flip_p, flip_q, X, Y, Z

OUT = rig.ROOT + "/Saved/AnimFbx"; FPS = 30; OVER = 12; RIGS = {}
ORDER = ["Elias/ReadLoop", "Elias/DinnerListen", "Mara/DinnerListen", "Lily/DinnerListen", "Elias/LookBook", "Elias/KnifeFight", "Elias/WindowStand", "Elias/SitIdle", "Mara/CookLoop", "Mara/TableTalk", "Lily/TableDraw"]      # others start or end in these


def rig_of(who):
    if who not in RIGS: RIGS[who] = rig.elias() if who == "Elias" else rig.person(who)
    return RIGS[who]


def path(kind, key, ext="npz"): d = f"{OUT}/{kind}/{key.split('/')[0]}"; os.makedirs(d, exist_ok=True); return f"{d}/{key.split('/')[1]}.{ext}"


def weights(keys, t):
    if not keys: return np.zeros(len(t))
    w = np.interp(t, [k[0] for k in keys], [k[1] for k in keys]); return w * w * (3 - 2 * w)


def target(r, word):
    """The exact pose a clip has to start or end in."""
    if word == "idle": return r.idle
    if word == "KWindow": d = np.load(f"{rig.ROOT}/Saved/AnimFbx/words/Window_5.npz"); return d["lr"][0], d["lp"][0]
    if word == "idle turned 180":
        lr, lp = r.idle[0].copy(), r.idle[1].copy(); i = r.ix["pelvis"]; lr[i] = lr[0].T @ turn(180) @ lr[0] @ lr[i]; lp[i] = lr[0].T @ turn(180) @ lr[0] @ lp[i]; return lr, lp
    if word.endswith("Loop") or word in ("WindowStand", "SitIdle", "TableDraw"): d = np.load(path("final", f"{r.who}/{word}")); return d["lr"][0], d["lp"][0]
    if word == "TableTalk": d = np.load(path("final", f"{r.who}/{word}")); return d["lr"][-1], d["lp"][-1]
    if os.path.exists(path("final", f"{r.who}/{word}")): d = np.load(path("final", f"{r.who}/{word}")); return d["lr"][0], d["lp"][0]


def snap(lr, lp, pose_, end, n=9):
    """Bends the first or last frames into a known pose."""
    T = len(lr); f = T - 1 if end else 0; dr = m2rv(np.swapaxes(lr[f], -1, -2) @ pose_[0]); dp = pose_[1] - lp[f]
    for k in range(min(n, T)):
        w = .5 + .5 * np.cos(np.pi * k / n); t = T - 1 - k if end else k; lr[t] = lr[t] @ rv2m(dr * w); lp[t] = lp[t] + dp * w
    return float(np.degrees(np.linalg.norm(dr, axis=-1)).max())


def freeze(r):
    """Mara after 21:00. Only her head, at one speed, too far."""
    a, b = target(r, "DinnerListen"); T = 121; lr, lp = np.repeat(a[None], T, 0), np.repeat(b[None], T, 0); t = np.arange(T) / FPS; gr, gp = r.fk(a[None], b[None]); g = gr[0]
    drop = np.interp(t, [.55, .62], [0, 1]); yaw = np.interp(t, [1.25, 2.50, 2.53, 2.63, 2.66, 3.85], [0, 42.5, 43.5, 43.5, 42.6, 88]); tip = np.interp(t, [2.63, 3.85], [0, 11])
    def add(bone, f, D): j = r.ix[bone]; p = r.parent[j]; G = np.array(GR[f][p]); lr[f, j] = G.T @ D @ G @ lr[f, j]
    for f in range(T):
        GR = {f: g}
        add("spine_03", f, turn(0, .55 * drop[f], 0))
        for s, k in (("l", 1), ("r", -1)): add("clavicle_" + s, f, rv2m(Y * np.radians(1.1 * drop[f]) * k))
        for bone, share in (("neck_01", .24), ("neck_02", .34), ("head", .42)): add(bone, f, turn(yaw[f] * share, 0, tip[f] * share * -1))
    return lr, lp


def in_boxes(r, gr, gp, boxes):
    """How deep hands and forearms go into the furniture at the worst moment, in cm."""
    deep = 0.
    for x, y, z, w, d, h in boxes:
        lo, hi = np.array([x - w / 2, -y - d / 2, z - h / 2]), np.array([x + w / 2, -y + d / 2, z + h / 2])
        for n in ("hand_l", "hand_r", "middle_02_l", "middle_02_r", "lowerarm_l", "lowerarm_r"): p = gp[:, r.ix[n]]; deep = max(deep, float(np.minimum(p - lo, hi - p).min(-1).max()))
    return max(deep, 0.)


def alive(r, gr, gp):
    """How much the body itself moves, in cm: head, chest and elbows around where they mostly are, without the hands."""
    h = r.ix["head"]; nose = gp[:, h] + gr[:, h] @ r.rest[0][0, h].T @ np.array([0., -12, 0]); p = np.stack([nose] + [gp[:, r.ix[n]] for n in ("head", "spine_05", "lowerarm_l", "lowerarm_r")], 1); return float(np.sqrt(((p - p.mean(0)) ** 2).sum(-1).mean()))


def sits(C): return "chair" in C or any(w in C["name"] for w in ("Dinner", "Table", "Laugh", "PassBook", "Sit"))


def make(key, fresh=False):
    """Plan, Kimodo, then everything that has to be exact. With a sentence there are many tries; all are finished and the best one is kept."""
    C = CLIPS[key]; r = rig_of(C["who"]); r.who = C["who"]; n = round(C["length"] * FPS); t0 = time.time(); S = SAY.get(key) if "--plain" not in sys.argv else None; size = r.lp[r.ix["calf_l"]].__abs__()[0] / 45.5
    if C.get("special") == "freeze":
        lr, lp = freeze(r); done = [(lr, lp, {"foot_l": np.zeros((len(lr), 3)), "foot_r": np.zeros((len(lr), 3))}, {})]
    else:
        ext = OVER if C["loop"] else 0; f = np.arange(-ext, n + ext + 1); t = f / FPS; L = C["length"] if C["loop"] else 0; soft = C.get("soft", 1.2)
        base = pose.sample(r, C["plan"], t, L, soft); plan = finish.solved(r, base); keys = [int(round(k * FPS)) + ext for k in (S["keep"] if S else C["keys"])]
        if C["loop"]: keys = sorted(({0, len(f) - 1} if S else set(keys) | {0, len(f) - 1}))
        mix = S.get("mix", 1.0) if S else C["kimodo"]; tries = S.get("tries", 12) if S else 3; note = dict(short=plan[2]); kims = [(None, {})]
        if mix > 0:
            con = sorted({min(max(k + d, 0), len(f) - 1) for k in keys for d in (0, 1)}); gl, gp = soma.pose_from(r, *plan[:2]); G, Q = r.fk(gl, gp); sig = hashlib.md5(G.astype(np.float32).tobytes() + str(con).encode() + r.lp.astype(np.float32).tobytes() + (S["text"] + str(tries) if S else "").encode()).hexdigest(); cache = path("raw", key)
            if not fresh and os.path.exists(cache) and str(np.load(cache)["sig"]) == sig: d = np.load(cache); res, err = [(dict(zip(finish.MAIN, x)), p.astype(float)) for x, p in zip(d["R"].astype(float), d["P"])], d["err"]
            else:
                res, pj, pl = soma.fill(r, G, Q, con, samples=tries, steps=100 if S else 50, seed=7, text=S["text"] if S else ""); err = np.array([np.linalg.norm(x[con] - pl[con], axis=-1).mean() * 100 for x in pj])
                np.savez_compressed(cache, R=np.stack([np.stack([x[0][b] for b in finish.MAIN]) for x in res]).astype(np.float32), P=np.stack([x[1] for x in res]).astype(np.float32), err=err, sig=sig, bones=finish.MAIN)
            kims = [(x, dict(key_error_cm=round(float(e), 1))) for x, e in zip(res, err)]
        pins = {s: weights((S or {}).get("pin", C["pin"]).get(s), np.mod(t, L) if L else t) for s in "lr"}; done = []
        for kim, info in kims:
            R, P = finish.marry(plan[:2], kim, keys, mix) if kim else ({b: v.copy() for b, v in plan[0].items()}, plan[1].copy()); c = base; info = {**note, **info}
            if S and sits(C) and key != "Mara/Rise" and key != "Elias/Sit": P = plan[1] + (P - plan[1]) * .3          # the seat holds them
            if S and S.get("eyes"):                     # the eyes stay on the thing, as far as `eyes` says
                for b, w in (("neck_01", .5), ("neck_02", .8), ("head", 1)): R[b] = slerp(R[b], plan[0][b], float(S["eyes"]) * w)
            if S and S.get("turn"):                     # the game turns the head to whoever is spoken to, so the clip itself may only move it so many degrees
                for b, w in (("neck_01", .6), ("neck_02", .8), ("head", 1)): v = m2rv(R[b] @ np.swapaxes(plan[0][b], -1, -2)); a = np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9; m = np.radians(S["turn"] * w); R[b] = rv2m(v / a * m * np.tanh(a / m)) @ plan[0][b]
            if C["extra"]:                              # the quick small things go on top: stirring, strokes, laughter, breath
                c = {k: v.copy() for k, v in base.items()}; tl = np.mod(t, L) if L else t
                if L: add = C["extra"](np.arange(n + 1) / FPS); idx = np.mod(f, n)
                else: add = C["extra"](t); idx = np.arange(len(f))
                for k, v in add.items(): v = pose.to_space(k, v)[idx]; c[k] = c[k] + (np.pad(v, ((0, 0), (0, c[k].shape[1] - v.shape[1]))) if v.shape[1] < c[k].shape[1] else v)
                top = finish.solved(r, c); P = P + top[1] - plan[1]
                for b in finish.MAIN: R[b] = top[0][b] @ np.swapaxes(plan[0][b], -1, -2) @ R[b]
            if C["contact"] and C["reach"]:             # the hand is exactly there at the moment of contact
                s = "hand_" + C.get("hand", "r"); k = int(round(C["contact"] * FPS)); c = {**c, s: c[s] + (rig.P(*C["reach"]) - c[s][k]) * np.exp(-((t - k / FPS) / .09) ** 2)[:, None]}
            lr, lp = finish.contacts(r, R, P, c, pins)
            if not C["loop"]: finish.soften(r, lr, pins)
            if C["loop"]: lr, lp = finish.close_loop(lr, lp, n, OVER); c = {k: v[OVER:OVER + n + 1] for k, v in c.items()}
            done.append((lr, lp, c, info))
    out = []
    for lr, lp, c, info in done:
        for end, word in ((False, C["start"]), (True, C["end"])):
            p = None if word in ("self", "own", "stand") else target(r, word)
            if p is not None: info["bent_to_" + ("end" if end else "start")] = round(snap(lr, lp, p, end), 1)
        res = finish.judge(r, lr, lp, c, C["loop"], size); gr, gp = r.fk(lr, lp); res["in_furniture_cm"] = round(in_boxes(r, gr, gp, C["boxes"]), 1)
        if C["contact"]:
            s = C.get("hand", "r"); k = int(round(C["contact"] * FPS)); at = gp[k, r.ix["hand_" + s]] + gr[k, r.ix["hand_" + s]] @ r.grip[s]; want = rig.P(*C["reach"]); res["contact_error_cm"] = round(float(np.linalg.norm(at - want)), 2)
        res.update(info); res["alive_cm"] = round(alive(r, gr, gp), 2); res["bad"] = round(-6 * min(res["alive_cm"], S.get("calm", 2.5) if S else 0) + res.get("key_error_cm", 0) + 2 * res["hand_jerk_cm"] + 4 * res["body_jerk_cm"] + res["pop_deg"][0] / 4 - 2 * sum(v[0] for v in res["inside_body"].values()) + 3 * res["in_furniture_cm"] + 2 * res["foot_slide_cm"] + .1 * max(res.get("bent_to_start", 0), res.get("bent_to_end", 0)), 1); out.append((res["bad"], lr, lp, gr, gp, res))
    order = np.argsort([x[0] for x in out]); best = S["pick"] if S and "pick" in S else int(order[0]); _, lr, lp, gr, gp, res = out[best]; res["try"] = best; r.others = [(int(k), out[k][3], out[k][4]) for k in order[:4]]
    np.savez_compressed(path("final", key), lr=lr, lp=lp, names=r.names); res["seconds"] = round(time.time() - t0, 1); return r, gr, gp, res


def picture(key, r, gr, gp, n=10, views=(-35, -90), **kw):
    C = CLIPS[key]; T = len(gr); f = sorted({int(round(x)) for x in np.linspace(0, T - 1, n)} | ({int(round(C["contact"] * FPS))} if C["contact"] else set())); e = rig_of("Elias"); scale = np.linalg.norm(r.lp[r.ix["spine_04"]]) / np.linalg.norm(e.lp[e.ix["spine_04"]])
    V = look.skin(r, gr[f], gp[f], scale, e); boxes = [(b[0], -b[1], *b[2:]) for b in C["boxes"]]; dots = [[rig.P(*C["reach"])]] * len(f) if C["reach"] else None
    out = path("sheets", key, "png"); look.sheet(out, V, [f"{key.split('/')[1]} {x} ({x / FPS:.2f}s)" for x in f], boxes, dots, views, **kw); return out


def show(res): return "  ".join(f"{k}={(tuple(round(float(x), 1) if not isinstance(x, str) else x for x in v) if isinstance(v, tuple) else round(v, 2) if isinstance(v, float) else v)}" for k, v in res.items())


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")]; keys = sorted(CLIPS, key=lambda k: (ORDER.index(k) if k in ORDER else 99)); keys = [k for k in keys if not want or any(w in k for w in want)]
    for k in keys:
        r, gr, gp, res = make(k, "--fresh" in sys.argv); print(k, show(res), flush=True)
        if "--sheet" in sys.argv: picture(k, r, gr, gp)
