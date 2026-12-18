"""The dinner, one long performance per person: DinnerOpen, DinnerLong, DinnerAsk and DinnerAfter for Elias, Mara and Lily.
The model acts a person's whole dinner part by part (grow): for each sentence it makes a dozen tries that go on from where the one before
ended, and the best few go on to the next. The very first frame is pinned to our chair and table, and for Mara and Lily the last one to the
DinnerLong they already had; nothing else is. Afterwards the feet and a hand that rests on the table are held loosely, and fingers and
breath go on top. There is no typed-in head, back or gesture.
    PY=~/tools/kimodo/venv-gpu/bin/python               with KIMODO_CPU=1 CUDA_VISIBLE_DEVICES= for everything but `grow`
    $PY Art/Animation/dinner.py read                    the sentences as numbers (8 GB for a minute)
    $PY Art/Animation/dinner.py grow Elias 1 0          a performance, every part saved as soon as it is there. Another number: another performance. 0: the first piece only. Then, if you like, how many of the best go on and half the ways each (3 6); 2 4 is enough on the processor
    $PY Art/Animation/dinner.py make [DinnerOpen] [Lily]  the performances in KEPT become clips, and what their hands touch
    $PY Art/Animation/dinner.py times                   who says what when"""
import glob, os, pickle, re, subprocess, sys, threading, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
OUT = ROOT + "/Saved/AnimFbx/acts/dinner"; FPS = 30; SPARE = .7          # how much more is acted at each end, so that a take can be shifted

# Second of the scene at which each clip starts and ends. 0.3 s of it at each end are for the blend.
SPAN = dict(DinnerOpen=(.9, 29.4), DinnerLong=(29.1, 41.7), DinnerAsk=(41.4, 65.2), DinnerAfter=(65.4, 72.0))

# The words that get a gesture in DinnerLong, in seconds of the line. Read from the sound's spectrum, nobody has listened.
STRESS = dict(D13=[("job", 1.65)], D14=[("book", .40)], D15=[("yeah", .30), ("morning", 1.65), ("all", 2.90), ("drawings", 3.35)], D16=[("Lily", .30), ("amazing", 1.02), ("why", 1.65), ("call", 3.05)])

# What each is told: (until which second of the scene, sentence), one thing at a time.
# Measured on one start pose, six tries each: "listens, nods, shifts" over 8 s leaves 43% of the joints still and 4 s frozen, over 4.5 s 34% and 0.3 s. A small action
# and a mild feeling ("nods slowly and leans back a little, proud and tired") 27% and none. So: parts of 3 to 5 s, each with something to do. "Upright": without it everyone
# sinks over the table. "Calmly", "quietly": without them they talk with both arms. "Folded hands" end up in the lap. Nobody eats.
M_ = "A strong man sits at a table, relaxed, his elbows wide apart and his forearms resting on the table"; MG_ = "A strong man sits at a table, relaxed, his elbows wide apart, and talks "; BROAD = {"narrow": 1.5, "sinks": 2.5, "looks down": 2.}          # performance 2 was broad, but from 12 s on he sank over the table with his head down
HOME = BROAD | {"home": 1}          # this part ends in the pose the performance began with: every part goes on from the one before, so a slump only ever grows
T_ = "A person sits upright at a table "; I_ = T_ + "with their forearms on it"; G_ = T_ + "and talks "
B_ = "A person sits at a table, leaning back in the chair, "; READS = {"looks down": 0, "looks": 0, "listens": 0, "lap": .5, "floats": 0, "hands in hands": .3, "still": .3}; REACHES = {"looks down": 0, "looks": 0, "lap": 0, "sinks": .2, "flies": .3, "listens": 0, "twins": 0}; LAPS = {"sinks": 0, "lap": -.3, "floats": 1.5, "listens": .2}; RESTS = {"floats": 2.5, "talks": 0}; UPRIGHT = {"looks down": 1.5, "sinks": 2.5, "lap": 2.5}; LEANS = {"sinks": 0, "lap": .4, "floats": .5}
SAID = dict(
    # (first second, the clip it goes on from), parts with what counts differently there, (the clip it has to arrive in, when)
    Elias=[((.2, None), [(4.4, M_ + ", listens to someone across the table and nods slowly.", BROAD),
                         (8.3, M_ + ", leans forward a little on his forearms, listens and smiles.", BROAD),
                         (12.0, M_ + ", turns to someone on his left, listens and shifts his arms on the table.", HOME),
                         (15.8, M_ + ", sits upright, looks at someone across the table and listens.", BROAD),
                         (20.3, MG_ + "to someone across the table with his head up, gesturing with one hand.", HOME | {"talks": .4, "hurries": .3}),
                         (24.6, M_ + ", listens to someone across the table, nods and shifts his arms on the table.", BROAD),
                         (29.0, M_ + ", turns to someone on his left, smiles and nods.", HOME),
                         (33.4, M_ + ", looks at someone on his left, curious, and shifts on the chair.", BROAD),
                         (38.0, M_ + ", looks at someone on his left, smiles, proud, and nods.", HOME),
                         (42.4, M_ + ", looks at someone on his left, happy, and shifts on the chair.", BROAD)], None),
           ((41.4, "DinnerLong"), [(43.9, I_ + ", listens to someone on their left and nods slowly."),
                         (46.6, T_ + "and takes a book from someone on their left with both hands.", REACHES),
                         (51.9, T_ + "and holds an open book in front of them with both hands, looks down at it, smiles and nods slowly.", READS),
                         (55.0, T_ + "and puts both hands down on the table, then looks up at someone on their left.", {"lap": .5, "listens": 0, "looks down": .4}),
                         (58.4, I_ + ", talks to someone on their left, smiles and gestures with one hand.", UPRIGHT),
                         (61.4, I_ + ", looks at someone on their left, smiles and shrugs a little.", UPRIGHT),
                         (65.3, I_ + ", looks at someone across the table, smiles and shifts on the chair.", UPRIGHT)], None),
           ((62.2, None), [(65.3, B_ + "full and relaxed, with one hand on the table.", LEANS), (68.7, B_ + "relaxed, and talks quietly to someone across the table.", LEANS), (72.3, B_ + "relaxed, listens and nods slowly.", LEANS)], None)],
    Mara=[((.2, None), [(4.2, I_ + ", smiles and starts to talk calmly to the others."),
                        (8.3, G_ + "calmly to the others about their day, gesturing with one hand."),
                        (11.4, I_ + ", listens to someone on their right, nods and smiles."),
                        (15.6, G_ + "quietly to someone across the table, a little tired, gesturing with one hand."),
                        (20.1, I_ + ", listens to someone across the table, nods slowly, a little sad."),
                        (24.2, G_ + "softly, a little worried, opening one hand."),
                        (29.4, G_ + "calmly to someone on their right, smiling, gesturing with one hand.")], ("DinnerLong", 29.4)),
          ((41.4, "DinnerLong"), [(45.2, I_ + ", listens to someone on their right, smiles and nods slowly."),
                        (48.8, I_ + ", watches someone across the table, curious, and leans forward a little."),
                        (52.4, I_ + ", smiles, happy, and shifts on the chair."),
                        (56.6, I_ + ", listens to someone across the table and leans back a little."),
                        (61.1, I_ + ", listens quietly, shifts on the chair and smiles."),
                        (65.3, G_ + "calmly to someone across the table, smiling, gesturing with one hand.")], None),
          ((62.2, None), [(65.3, B_ + "full and relaxed, with their hands in their lap.", LAPS), (68.8, B_ + "relaxed, listens and smiles, with their hands in their lap.", LAPS), (72.3, B_ + "relaxed, and talks calmly, gesturing with one hand.", LEANS)], None)],
    Lily=[((.2, None), [(4.4, I_ + ", listens to someone on their left and smiles."),
                        (8.2, I_ + ", listens, nods and shifts on the chair."),
                        (11.6, G_ + "calmly to someone on their left, curious, opening one hand."),
                        (15.7, I_ + ", listens to someone on their left, nods and leans back a little."),
                        (19.6, I_ + ", turns to someone on their right and listens, shifting on the chair."),
                        (22.8, I_ + ", listens quietly, leans forward a little and smiles."),
                        (26.3, G_ + "calmly and shrugs a little, gesturing with one hand."),
                        (29.4, I_ + ", laughs quietly and shifts on the chair.")], ("DinnerLong", 29.4)),
          ((41.4, "DinnerLong"), [(43.0, G_ + "calmly to the others."),
                        (46.6, T_ + "and picks up a sheet of paper from beside the chair with their right hand and hands it to someone on their right.", REACHES),
                        (51.7, I_ + ", watches someone on their right, shy, and shifts on the chair."),
                        (55.2, G_ + "calmly to someone on their right, curious, gesturing with one hand."),
                        (59.4, G_ + "to someone on their right, amused, opening one hand."),
                        (62.0, I_ + ", looks at someone on their right, smiles and shifts on the chair."),
                        (65.3, I_ + ", looks at someone on their left, laughs quietly and nods.")], None),
          ((62.2, None), [(65.3, B_ + "full and relaxed, with their hands in their lap.", LAPS), (68.8, B_ + "relaxed, listens and smiles, with their hands in their lap.", LAPS), (72.3, B_ + "relaxed, turns to someone on their left and listens, with their hands in their lap.", LAPS)], None)])


def span(clip): return SPAN[clip][0], SPAN[clip][1] - SPAN[clip][0]


# ---------------------------------------------------------------- when they speak
def times():
    """The sums of AGTScene::StartDinner: the talk starts at 3.0 s, each line so long after the one before has ended."""
    g, l = open(ROOT + "/Source/GameTest/GTScene.cpp").read(), open(ROOT + "/Source/GameTest/GTLines.inl").read()
    line = {a: (w, x, float(s)) for a, w, x, s in re.findall(r'TEXT\("(D\d+)"\), TEXT\("(\w+)"\), TEXT\("[^"]*"\), TEXT\("([^"]*)"\), ([\d.]+)f', l)}; T, out = 3.0, []
    for i, gap in re.findall(r"TEXT\(\"(D\d+)\"\), '\w', ([\d.]+)f, '\w'", g): w, x, s = line[i]; T += float(gap); out.append((i, dict(maria="Mara", lily="Lily", elias="Elias")[w], T, T + s, x)); T += s
    return out


def strokes(r): return [(w, t0 - span(r.clip)[0] + s) for i, by, t0, _, _ in times() if by == r.who for w, s in STRESS.get(i, [])] if r.clip == "DinnerLong" else []


def lines(r): A, L = span(r.clip); return [(i, t0 - A, t1 - A) for i, by, t0, t1, _ in times() if by == r.who and t1 > A and t0 < A + L]


# ---------------------------------------------------------------- the model
def free_gb(): return int(re.search(r"MemAvailable:\s+(\d+)", open("/proc/meminfo").read())[1]) / 1048576


def guard(need=7, least=4):
    """Other sessions and the engine come first: no start without room, and this process ends itself when memory runs out. Acting takes about 2 GB."""
    import fcntl
    os.makedirs(OUT, exist_ok=True); guard.turn = open(OUT + "/turn", "a")
    try: fcntl.flock(guard.turn, fcntl.LOCK_EX | fcntl.LOCK_NB)          # one at a time
    except BlockingIOError: print("another one is running", flush=True); sys.exit(75)
    if free_gb() < need: print(f"not now: {free_gb():.1f} GB free", flush=True); sys.exit(75)
    def watch():
        while True:
            if free_gb() < least: print("memory is running out, stopped", flush=True); os._exit(3)
            time.sleep(1)
    threading.Thread(target=watch, daemon=True).start()


# The pose every performance starts from, held for one frame: how high our chair and table are. (clip, second) of a clip that is right there.
FROM = dict(Elias=("as himself", 0), Mara=("DinnerLong", 2.), Lily=("DinnerLong", 1.)); LAP = 5          # frames that two parts share


def elbow_out(r, G, Q, s, deg):
    """Turns an arm round the line from shoulder to wrist: the hand stays, the elbow goes out (and up)."""
    from rig import rv2m
    a, b, h = (r.ix[x + s] for x in ("upperarm_", "lowerarm_", "hand_")); u = Q[h] - Q[a]; M = rv2m(u / np.linalg.norm(u) * np.radians(deg) * (-1 if s == "r" else 1)); G[a], G[b] = M @ G[a], M @ G[b]; Q[b] = Q[a] + M @ (Q[b] - Q[a])


def his_start():
    """He has no clip in which he sits up with both hands on the table. So: Mara's pose, left and right changed, on his body and his chair, his hands laid on the table.
    Left like that he sat like a small woman, elbows in, through the whole dinner ("timid"). So his elbows go out, as far as a broad man has them."""
    import acting, finish, make, soma
    m, r = make.rig_of("Mara"), make.rig_of("Elias"); m.who, r.who, r.clip = "Mara", "Elias", "DinnerLong"; gr, gp = m.fk(*pose_of("Mara", *FROM["Mara"])); R, _ = acting.mirrored(m, ({b: gr[:, m.ix[b]] for b in finish.MAIN}, gp[:, m.ix["pelvis"]]))
    R = {b: np.repeat(v @ m.rest[0][0][m.ix[b]].T @ r.rest[0][0][r.ix[b]], 30, 0) for b, v in R.items()}; lr, lp = feet(r, R, np.repeat(old(r)[1][:, r.ix["pelvis"]].mean(0)[None], 30, 0))
    for s in "lr": fingers(r, lr, s, np.zeros((30, 15, 3)), np.zeros(30), np.zeros(30))
    gr, gp = r.fk(lr, lp); keep = [j for n, j in r.ix.items() if n.startswith(FINGERS)]; shape = lr[:, keep].copy()
    for s, to in (("l", (21, 31)), ("r", (-22, 33))):
        j = r.ix["hand_" + s]; gr[:, j] = laid_hand(r, s, np.array([0, -1., 0]), 0, 10); q = soma.pose_from(r, {b: gr[:, r.ix[b]] for b in finish.MAIN}, gp[:, r.ix["pelvis"]]); q[0][:, keep] = shape; low = lowest(r, r.fk(*q)[1], s)
        for f in range(30): acting.arm_to(r, gr[f], gp[f], s, point("Elias", (*to, 0)) * [1, 1, 0] + [0, 0, gp[f, j, 2] + TOP - low[f]]); elbow_out(r, gr[f], gp[f], s, 32)
    lr, lp = soma.pose_from(r, {b: gr[:, r.ix[b]] for b in finish.MAIN}, gp[:, r.ix["pelvis"]]); lr[:, keep] = shape; return lr[:1], lp[:1]


def pose_of(who, name, at, n=1):
    """n frames of a finished clip from second `at` of the clip on. The very first pose is kept apart: its clip may be made anew."""
    f = f"{OUT}/start_{who}.npz"; first = (name, at) == FROM[who]; kept = first and os.path.exists(f)
    if name == "as himself" and not kept: d = his_start(); np.savez(f, lr=d[0], lp=d[1]); return d
    d = np.load(f if kept else f"{ROOT}/Saved/AnimFbx/final/{who}/{name}.npz"); a = 0 if kept else int(round(at * FPS)); lr, lp = d["lr"][a:a + n], d["lp"][a:a + n]
    if first and not kept: np.savez(f, lr=lr, lp=lp)
    return lr, lp


class Actor:
    """The model, and the way from it to one person's body and back."""
    def __init__(self, who):
        import make, rig, soma, words
        from rig import turn
        self.r = r = make.rig_of(who); r.who = who; self.k = k = words.model(); self.torch, self.m = k["torch"], k["model"]
        self.fix = {b: r.rest[0][0][r.ix[b]].T @ turn(0, v * .3) @ r.rest[0][0][r.ix[b]] for b, v in words.upright(r).items()}; self.sel = [[b for b, _ in self.m.skeleton.somaskel77.bone_order_names_with_parents].index(x) for x in k["names"]]

    def whole(self, G, root):
        """Joint places for joint turns, all in the model's own measures."""
        tt = lambda a: self.torch.tensor(np.asarray(a), dtype=self.torch.float32).to(self.m.device); sk = self.m.skeleton; g, j, _ = sk.fk(sk.global_rots_to_local_rots(tt(G)), tt(root)); return g.cpu(), j.cpu()

    def of_body(self, lr, lp):
        import soma
        gr, gp = self.r.fk(lr, lp)
        for b, F in self.fix.items(): gr[:, self.r.ix[b]] = gr[:, self.r.ix[b]] @ F.T
        return soma.to_soma(self.r, gr, gp)

    def to_body(self, G, root):
        import soma
        R, P = soma.from_soma(self.r, G.astype(float), root.astype(float))
        for b, F in self.fix.items(): R[b] = R[b] @ F
        return R, P

    def tries(self, text, frames, first, last, seed, n, strong, pin=1.):
        """n ways to go on from the frames in `first` (and to arrive at `last`): [(G, root)]."""
        torch, m, k = self.torch, self.m, self.k; dev = m.device; o = first[1][0] * [1, 0, 1]; con = []
        for (G, root), at in [(first, np.arange(len(first[0])))] + ([(last, np.arange(frames - len(last[0]), frames))] if last else []):
            g, j = self.whole(G, root - o); f = torch.tensor(at); con += [k["Full"](m.skeleton, f, j, g), k["End"](m.skeleton, f, j, g, None, joint_names=["LeftHand", "RightHand", "LeftFoot", "RightFoot"])]
        con = [c.to(device=dev) for c in con]; d = first[0][0, 0] @ [0, 0, 1]; torch.manual_seed(seed)
        with torch.no_grad(): out = m(text, frames, 60, constraint_lst=[con] * n, num_samples=n, cfg_type="separated", cfg_weight=[strong, 2. if last else pin], first_heading_angle=torch.tensor([float(np.arctan2(d[0], d[2]))] * n, device=dev), post_processing=True, return_numpy=True, progress_bar=lambda x: x)
        return [(out["global_rot_mats"][q][:, self.sel], out["root_positions"][q] + o) for q in range(n)]


WEIGH = {"sinks": 1.3, "lap": 1.5, "floats": 1., "flies": .8, "talks": .8, "hurries": .6, "listens": .5, "twins": .6, "jolt": 1.5, "hips": .5, "still": .7, "freezes": .5, "looks": .8, "looks down": .7, "in things": 1.2, "hands in hands": .8, "face": 1., "narrow": 0.}
AIM = dict(Lily=dict(Mara=57, Elias=-52), Mara=dict(Lily=-33, Elias=0), Elias=dict(Lily=38, Mara=0))           # where the others sit, degrees to the left


def stir(R):
    """Degrees a second of every joint against the one before it in the chain, frame by frame."""
    line = [("pelvis", "spine_01")] + [(f"spine_0{n}", f"spine_0{n + 1}") for n in range(1, 5)] + [("spine_05", "neck_01"), ("neck_01", "head")] + [(f"{a}_{s}" if a != "spine_05" else a, f"{b}_{s}") for s in "lr" for a, b in (("spine_05", "clavicle"), ("clavicle", "upperarm"), ("upperarm", "lowerarm"), ("lowerarm", "hand"))]; out = []
    for a, b in line:
        if a not in R or b not in R: continue
        L = np.swapaxes(R[a], -1, -2) @ R[b]; D = np.swapaxes(L[:-1], -1, -2) @ L[1:]; out.append(np.degrees(np.arccos(((np.trace(D, axis1=-2, axis2=-1) - 1) / 2).clip(-1, 1))) * FPS)
    return np.stack(out, 1)


def longest(on):
    best = n = 0
    for x in on: n = n + 1 if x else 0; best = max(best, n)
    return best


def marks(r, R, P, A):
    """What is wrong with a part, by kind: sinking over the table, hands in the lap, floating, flying or in things, too much or too little of them, a jolt, looking elsewhere. A: its first second in the scene."""
    import soma, words
    i = r.ix; gr, gp = r.fk(*soma.pose_from(r, R, P)); T = len(P); t = A + np.arange(T) / FPS; me = r.who; mine = np.zeros(T, bool); to = np.full(T, np.nan); over = lambda x, a, b: float((np.maximum(0, x - a) / b).clip(0, 3).mean())
    for _, by, a, b, _ in times():
        on = (t > a - .3) & (t < b + .1)
        if by == me: mine |= on
        else: to[on] = AIM[me][by]
    low = {s: lowest(r, gp, s) - TOP for s in "lr"}; H = {s: gp[:, i["hand_" + s]] for s in "lr"}; ahead = {s: -H[s][:, 1] - back(me) for s in "lr"}; v = {s: speed(gp, i["hand_" + s]) * FPS for s in "lr"}; m = {}; head = gp[:, i["head"]]; was = r.first_head
    m["sinks"] = over(was[2] - head[:, 2], 3, 4) + over(np.linalg.norm(head[:, :2] - was[:2], axis=-1), 9, 6)
    m["lap"] = float(sum(((low[s] < -7) | (ahead[s] < 16)).mean() for s in "lr")); m["floats"] = float(sum(((low[s] > 7) & (v[s] < 5) & (ahead[s] > 10)).mean() for s in "lr")); m["flies"] = sum(over(low[s], 26, 10) + over(ahead[s], 52, 6) for s in "lr")
    far = lambda x, least, most: float(np.log(x / most) ** 2 if x > most else np.log(x / least) ** 2 if x < least else 0); both = [v[s].mean() + .5 for s in "lr"]
    # Everyday talk: in a line one hand goes 10 to 28 cm, once or twice. Whoever listens moves a little, too.
    own = [on for on in ((t > a - .3) & (t < b) for _, by, a, b, _ in times() if by == me) if on.sum() > 25]; m["talks"] = float(np.mean([far(max(np.linalg.norm(np.ptp(H[s][on], axis=0)) for s in "lr") + .1, 10, 28) for on in own])) if own else 0.; m["hurries"] = over(np.array([max(v[s].max() for s in "lr")]), 70, 25)
    m["listens"] = far(max(v[s][~mine].mean() for s in "lr") + .01, 1.2, 4) if (~mine).sum() > 15 else 0.; m["twins"] = max(0, min(both) / max(both) - .75) * 2 if max(both) > 4 else 0.
    m["jolt"] = float(max(0, np.linalg.norm(np.diff(gp[:, [i[b] for b in ("hand_l", "hand_r", "head", "pelvis")]], 3, axis=0), axis=-1).max() - 1.2)); m["hips"] = max(0., 1 - float(np.linalg.norm(np.ptp(gp[:, i["pelvis"]], axis=0))) / .5) * .5
    far_out = np.linalg.norm(gp[:, i["lowerarm_l"]] - gp[:, i["lowerarm_r"]], axis=1) / np.linalg.norm(gp[:, i["upperarm_l"]] - gp[:, i["upperarm_r"]], axis=1); m["narrow"] = float(((1.65 - far_out) / .2).clip(0, 3).mean())          # elbows near the ribs look timid on a big man
    w = stir(R); m["still"] = over((w < 1.5).mean(1), .25, .25); on = np.convolve(w.mean(1), np.ones(15) / 15, "valid") < 2.; m["freezes"] = over(np.array([longest(on) / FPS]), .8, 1.)
    yaw = yaw_of(r, gr[:, i["head"]], "head"); on = np.isfinite(to); m["looks"] = over(np.abs(yaw[on] - to[on]), 35, 25) if on.any() else over(np.abs(yaw), 60, 25)
    m["looks down"] = over(words.pitch(R, "head", r), 13, 10); p = {s: skin(r, gp, s) for s in "lr"}; m["in things"] = float(sum(((depth(q, th) - rad).min(1) < -1.).mean() for q, rad, _ in p.values() for th in things() if th[0] in ("bowl", "glass", "bottle", "salt", "loaf")))
    a, b = p["l"][0][:, ::2], p["r"][0][:, ::2]; m["hands in hands"] = float(((np.linalg.norm(a[:, :, None] - b[:, None], axis=-1) - p["l"][1][::2][:, None] - p["r"][1][::2]).min((1, 2)) < -1.2).mean())
    c = np.concatenate([room(me, head[:, 0], -head[:, 1] - back(me)), head[:, 2:] + 6 + UP[me]], -1); m["face"] = float((np.linalg.norm(np.concatenate([p["l"][0], p["r"][0]], 1) - c[:, None], axis=-1).min(1) < 11).mean()); return m


def grow(who, take, pieces=(), keep=3, each=6):
    """A performance, part by part: the `keep` best so far each go on 2 x `each` ways, half of them told a little more strongly."""
    import soma
    a = Actor(who); r, m, torch = a.r, a.m, a.torch; dev = "cuda" if not os.environ.get("KIMODO_CPU") and torch.cuda.is_available() and soma.card_is_free() else "cpu"; m.to(dev); m.device = dev; os.makedirs(OUT, exist_ok=True); r.first_head = r.fk(*pose_of(who, *FROM[who]))[1][0, r.ix["head"]]
    for n, ((A, of), parts, end) in enumerate(SAID[who]):
        if pieces and n not in pieces: continue
        G, root = a.of_body(*(pose_of(who, *FROM[who]) if of is None else pose_of(who, of, A - SPAN[of][0], LAP))); best = [dict(G=G, root=root, mark=0., how=[])]; t = A
        for q, (till, text, *other) in enumerate(parts):
            f = f"{OUT}/{who}_{take}_{n}_{q}.pkl"; lap = min(LAP, len(best[0]["G"])); last = None; tries = []; new = []; began = time.time()
            if os.path.exists(f): best = pickle.load(open(f, "rb")); t = till; continue
            if end and q == len(parts) - 1: last = a.of_body(*pose_of(who, end[0], end[1] - SPAN[end[0]][0] - (LAP - 1) / FPS, LAP))
            if other and "home" in other[0]: last = a.of_body(*pose_of(who, *FROM[who])); last = tuple(np.repeat(np.asarray(x), LAP, 0) for x in last)
            for b, B in enumerate(best):
                for w, strong in enumerate((2., 2.5)):
                    for g, p in a.tries(text, int(round(till * FPS)) - int(round(t * FPS)) + lap, (B["G"][-lap:], B["root"][-lap:]), last, 100000 * take + 10000 * n + 1000 * q + 100 * b + w, each if len(best) > 1 else 2 * each, strong):
                        x = marks(r, *a.to_body(g, p), t - (lap - 1) / FPS); tries.append(dict(of=b, G=g, root=p, marks=x, mark=sum((other[0] if other else {}).get(y, WEIGH[y]) * z for y, z in x.items())))
            for x in sorted(tries, key=lambda x: x["mark"] * (till - t) + best[x["of"]]["mark"]):
                if len(new) < keep and sum(y["of"] == x["of"] for y in new) < (2 if len(best) > 1 else keep): B = best[x["of"]]; new.append(dict(of=x["of"], G=np.concatenate([B["G"], x["G"][lap:]]), root=np.concatenate([B["root"], x["root"][lap:]]), mark=B["mark"] + x["mark"] * (till - t), how=B["how"] + [dict(x["marks"], part=round(x["mark"], 2))]))
            best = new; t = till; pickle.dump(best, open(f, "wb")); print(who, take, n, q, f"to {till}", "of", [x["of"] for x in best], "marks", [x["how"][-1]["part"] for x in best], {y: round(z, 2) for y, z in best[0]["how"][-1].items() if z > .05}, round(time.time() - began), "s", round(free_gb(), 1), "GB free", flush=True)
        R, P = a.to_body(best[0]["G"], best[0]["root"]); pickle.dump(dict(R={b: v.astype(np.float32) for b, v in R.items()}, P=P, start=A), open(f"{OUT}/{who}_{take}_{n}.pkl", "wb"))


# ---------------------------------------------------------------- from a take to a clip
# Places as in clips.py: left, ahead of the middle of the seat, up. AGTScene::SeatEveryone lays the table by them.
TOP, EDGE = 75.0, 29.0; UP = dict(Elias=2.0, Mara=0., Lily=0.)          # UP: how far their feet are above the floor in the running game while they sit, measured
FINGERS = ("thumb_", "index_", "middle_", "ring_", "pinky_")
BREATH = {("DinnerLong", "Lily"): [.25, 3.95, 6.35, 9.3, 12.4], ("DinnerLong", "Mara"): [-.6, 2.85, 5.4, 8.1, 9.8, 12.6]}              # when each breath is full; for the others see breaths()


def back(who): return -36. if who == "Elias" else 0.                       # he is placed in front of his chair


def yaw_of(r, G, b): D = G @ r.rest[0][0][r.ix[b]].T; return np.degrees(np.arctan2(D[..., 1, 0] - D[..., 0, 1], D[..., 0, 0] + D[..., 1, 1]))


def old(r, name="DinnerListen"): d = np.load(f"{ROOT}/Saved/AnimFbx/final/{r.who}/{name}.npz"); return r.fk(d["lr"], d["lp"])


def load(clip, who, k): d = pickle.load(open(f"{OUT}/{clip}_{who}_{k:02d}.pkl", "rb")); return {b: v.astype(float) for b, v in d["R"].items()}, d["P"]


def grown(r, take, n, sit):
    """The seconds of a performance that a clip needs, where they were acted."""
    import finish
    from scipy.ndimage import gaussian_filter1d
    d = pickle.load(open(f"{OUT}/{r.who}_{take}_{n}.pkl", "rb")); A, L = span(r.clip); a = int(round((A - d["start"]) * FPS)); m = int(round(L * FPS)); assert a >= 0 and a + m < len(d["P"]), (r.who, r.clip, a, m, len(d["P"]))
    return {b: finish.smooth_rot(v.astype(float), .7)[a:a + m + 1] for b, v in d["R"].items()}, gaussian_filter1d(d["P"], .7, axis=0)[a:a + m + 1] + [sit[0], -sit[1], sit[2]]


def laid(r, take, shift, sit=(0, 0, 0)):
    """The take as it was acted, moved and turned onto the chair by one offset. shift: the second of the take the clip starts at. sit: cm to the left, forward and up on the seat."""
    import finish
    from rig import turn
    from scipy.ndimage import gaussian_filter1d
    R, P = take; a, n = int(round(shift * FPS)), int(round(span(r.clip)[1] * FPS)); f = np.arange(a, a + n + 1); real = (f >= 0) & (f < len(P)); f = np.clip(f, 0, len(P) - 1); Q = old(r)[1]; i = r.ix; R = {b: finish.smooth_rot(v, .7)[f] for b, v in R.items()}; P = gaussian_filter1d(P, .7, axis=0)[f]
    D = turn(-yaw_of(r, R["pelvis"], "pelvis")[real].mean()); return {b: D @ v for b, v in R.items()}, (P - P[real].mean(0)) @ D.T + Q[:, i["pelvis"]].mean(0) + [sit[0], -sit[1], sit[2]]


def joined(r, parts, sit):
    """parts: [(second of the clip, take, second of that take minus second of the clip)]. From that second on that take plays, as it was acted. Half a second of both at a join."""
    from rig import slerp
    R = P = None
    for at, k, shift in parts:
        a, p = laid(r, load(r.clip, r.who, k), shift, sit)
        if R is None: R, P = a, p; continue
        w = np.clip((np.arange(len(p)) / FPS - at) / .6 + .5, 0, 1); w = w * w * (3 - 2 * w); R = {b: np.stack([x if u <= 0 else y if u >= 1 else slerp(x, y, float(u)) for x, y, u in zip(R[b], a[b], w)]) for b in R}; P = P + (p - P) * w[:, None]
    return R, P


def runs(on, least=8):
    import words
    return words.runs(on, least)


def feet(r, R, P):
    """Each foot stays where it is while it carries nothing but itself: at the take's own place, on our floor."""
    import soma, words
    lr, lp = soma.pose_from(r, R, P); _, gp = r.fk(lr, lp); down = np.zeros((len(P), 4), bool)
    for k, s in enumerate("lr"): b = gp[:, r.ix["ball_" + s]]; down[:, 2 * k + 1] = (np.linalg.norm(np.gradient(b, axis=0), axis=-1) < .5) & (b[:, 2] < np.percentile(b[:, 2], 20) + 2.5)
    return words.plant(r, R, P, down)


def breaths(r):
    """When each breath is full: just before they speak, and every four seconds or so in between."""
    if (r.clip, r.who) in BREATH: return BREATH[r.clip, r.who]
    L = span(r.clip)[1]; rng = np.random.default_rng(sum(map(ord, r.clip + r.who))); at = [rng.uniform(-1.5, -.5)] + [a - .12 for _, a, _ in lines(r) if a > .6] + [L + rng.uniform(.5, 1.5)]; out = [at[0]]
    for a, b in zip(at, at[1:]): n = max(1, round((b - a) / 4.1)); out += [a + (b - a) * (j + rng.uniform(-.13, .13) * (j < n)) / n for j in range(1, n + 1)]
    return out


def breathed(r, R):
    """Chest and collarbones, small, at the times above."""
    from rig import SHARE, SPINE, X, Y, rv2m, turn
    from scipy.interpolate import PchipInterpolator
    t = np.arange(len(R["pelvis"])) / FPS; full = breaths(r); K = []
    for k, x in enumerate(full): K += [(x - (1.1 if k and x - full[k - 1] > 3 else .7), 0.), (x, 1.), (x + .35, .85)]
    K = [k for j, k in enumerate(sorted(K)) if j == 0 or k[0] - sorted(K)[j - 1][0] > .05]; b = PchipInterpolator(*np.array(K).T)(np.clip(t, K[0][0], K[-1][0])); R = {x: v.copy() for x, v in R.items()}
    for f in range(len(t)):
        for x in SPINE: R[x][f] = turn(0, -.8 * b[f] * SHARE[x]) @ R[x][f]
        for s, d in (("l", -1), ("r", 1)): R["clavicle_" + s][f] = rv2m(Y * np.radians(.9 * b[f] * d)) @ R["clavicle_" + s][f]
    return R


# Hands that rest. The model gives none, and a hand that is only lowered until it touches stands on its fingertips like a spider (that was filmed once, and refused).
# roll: degrees from palm down onto the little finger's side; 105: half turned up. Then how far each finger is bent at its three joints, and where the tip of the thumb is:
# cm along the hand from the wrist, towards the thumb's side, out of the palm. Heights are for Elias, the women's hands are smaller.
HANDS = dict(flat=dict(roll=10, bend=((12, 15, 6), (14, 17, 7), (17, 19, 8), (21, 20, 8)), thumb=(9.0, 4.6, 2.4)),
             side=dict(roll=32, bend=((20, 26, 10), (20, 25, 10), (20, 23, 9), (19, 20, 8)), thumb=(9.0, 4.0, 3.0)),
             closed=dict(roll=46, bend=((34, 50, 26), (40, 56, 28), (44, 58, 28), (46, 54, 26)), thumb=(8.6, 3.2, 3.9)),
             up=dict(roll=118, bend=((14, 18, 8), (20, 24, 10), (26, 27, 12), (30, 27, 12)), thumb=(9.0, 5.2, 3.2)),
             air=dict(roll=0, bend=((13, 18, 9), (19, 23, 11), (25, 27, 13), (31, 29, 14)), thumb=(8.8, 5.0, 4.2)),
             open=dict(roll=0, bend=((4, 7, 3), (6, 9, 4), (9, 11, 5), (13, 13, 6)), thumb=(8.6, 5.8, 3.8)),
             page=dict(roll=0, bend=((5, 8, 4), (6, 9, 4), (7, 9, 4), (8, 10, 5)), thumb=(8.8, 4.0, 4.3)),
             hold=dict(roll=0, bend=((30, 36, 18), (33, 38, 20), (37, 40, 20), (40, 40, 20)), thumb=(8.6, 2.6, 5.2)))
CLOSE = dict(index=-9., middle=-7., ring=-5., pinky=-2.)          # the way each finger points in the plane of the palm, degrees: side by side. The rest pose of the body spreads them by 21
JOINTS = [f"{f}_{n}" for f in ("thumb", "index", "middle", "ring", "pinky") for n in ("01", "02", "03")]
HEEL = 3.5                                                         # cm from the wood to the wrist joint when the heel of the hand lies on it
# When a hand rests, where, and how, through the whole dinner: from this second of the scene on (wrist left, ahead; hand; degrees it is turned in against the forearm).
RESTS_AT = dict(
    Elias=dict(l=[(0, 22, 33, "side", 8), (9.5, 20, 34.5, "flat", 4), (21, 25, 33, "side", 8), (27.2, 22, 31.5, "side", 8), (31.5, 21.5, 32.5, "flat", 2), (38.5, 21, 33, "side", 10), (47, 23, 34, "flat", 4), (57, 21, 33, "side", 8), (64.5, 25, 33, "flat", 2)],
               r=[(0, -22, 33, "closed", 4), (6.5, -23, 34.5, "side", 0), (13, -22, 33, "closed", 4), (21.8, -23, 33.5, "closed", 0), (28, -23, 34, "side", 0), (35.8, -24, 33, "closed", 0), (44, -23, 34, "side", 0), (56, -22, 33, "closed", 4), (64.5, -27, 33, "closed", 0)]),
    Mara=dict(l=[(0, 26, 34, "flat", 4), (7.3, 23, 33, "flat", 8), (16, 20, 34, "side", 4), (24.5, 24, 34.5, "flat", 4), (33, 27, 33, "flat", 2), (41, 23, 34, "side", 6), (50, 25, 34.5, "flat", 6), (58, 22, 33, "flat", 8), (64.5, 23, 33, "flat", 4)],
              r=[(0, -22, 33, "side", 2), (5.6, -23, 34, "up", 2), (12, -24, 33, "up", -2), (18.6, -22, 34, "side", 0), (26.6, -23, 33, "up", 2), (34.5, -23, 34, "side", 0), (45, -23, 33, "up", 2), (54, -23, 34.5, "side", 0), (64.5, -23, 33, "up", 2)]),
    Lily=dict(l=[(0, 16, 33, "side", 0), (7.8, 14, 33, "closed", 4), (15, 17, 33.5, "side", 0), (21, 14, 32.5, "closed", 2), (27, 16.5, 33, "side", -4), (41, 15, 33, "closed", 2), (49, 18.5, 33, "side", -2), (59, 16, 32.5, "closed", 0), (64.5, 17, 33, "side", 0)],
              r=[(0, -22, 34, "flat", 4), (9.6, -21, 33, "side", 2), (18, -25, 34.5, "flat", 6), (25.3, -21, 34, "flat", 0), (33, -23, 33, "side", 2), (47, -23, 34, "flat", 4), (56, -22, 33, "side", 0), (64.5, -23, 33, "flat", 4)]))


def shaped(r, s, name):
    """One hand with every finger joint set: its turns against the rest pose of the body [15, 3], how steep it lies, and how high the wrist is, so that heel and fingers touch the wood together."""
    from rig import frame, rv2m, unit
    from scipy.optimize import brentq, least_squares
    from scipy.spatial.transform import Rotation
    key = (s, name); r.hands = getattr(r, "hands", {})
    if key in r.hands: return r.hands[key]
    q = HANDS[name]; i = r.ix; gr, gp = r.rest[0][0], r.rest[1][0]; F = gr[i["hand_" + s]] @ r.palm[s]; side = np.cross(F[:, 2], F[:, 0]); side = side * np.sign(np.dot(side, gp[i["index_01_" + s]] - gp[i["pinky_01_" + s]])); B = np.stack([F[:, 0], side, F[:, 2]], 1); out = np.zeros((15, 3)); rv = lambda M: Rotation.from_matrix(M).as_rotvec()
    for k, f in enumerate(("index", "middle", "ring", "pinky")):
        j = i[f"{f}_01_{s}"]; d = (gp[i[f"{f}_03_{s}"]] - gp[j]) @ B; now = np.degrees(np.arctan2(d[1], d[0])); up = np.cross(B[:, 0], B[:, 1])          # turning round `up` takes the hand's length towards the thumb's side
        u = [(gp[i[f"{f}_{y}_{s}"]] - gp[i[f"{f}_{x}_{s}"]]) @ B for x, y in (("01", "02"), ("02", "03"))]; own = [np.degrees(np.arctan2(v[2], np.hypot(v[0], v[1]))) for v in u]; own = [own[0], own[1] - own[0], 0]          # the rest pose of the body is bent a little already
        for n, x in enumerate(("01", "02", "03")):
            j = i[f"{f}_{x}_{s}"]; M = rv2m(r.curl[f, x, s] * np.radians(q["bend"][k][n] - own[n]))
            if n == 0: M = rv2m(gr[j].T @ up * np.radians(CLOSE[f] - now)) @ M
            out[3 + 3 * k + n] = rv(M)
    k = 1. if r.who == "Elias" else .88; J = [i[f"thumb_{x}_{s}"] for x in ("01", "02", "03")]; par = i["hand_" + s]; L = [gr[par].T @ gr[J[0]], gr[J[0]].T @ gr[J[1]], gr[J[1]].T @ gr[J[2]]]; O = [gr[par].T @ (gp[J[0]] - gp[par]), gr[J[0]].T @ (gp[J[1]] - gp[J[0]]), gr[J[1]].T @ (gp[J[2]] - gp[J[1]])]
    def tip(x):
        G, p = gr[par], gp[par]; P = []
        for n, M in enumerate((rv2m(x[:3]), rv2m(r.curl["thumb", "02", s] * x[3]), rv2m(r.curl["thumb", "03", s] * x[4]))): p = p + G @ O[n]; G = G @ L[n] @ M; P.append(p)
        return (P[2] + (P[2] - P[1]) * .62 - gp[par]) @ B, M
    x = least_squares(lambda x: np.concatenate([tip(x)[0] - np.array(q["thumb"]) * k, x[:3] * .6, [(x[3] - .2) * .6, (x[4] - .25) * .6]]), np.zeros(5)).x; out[0] = x[:3]; out[1] = r.curl["thumb", "02", s] * x[3]; out[2] = r.curl["thumb", "03", s] * x[4]
    # How it lies: the wrist joint at the height of the heel, and as steep as it takes for the lowest finger to touch the wood.
    lr, lp = r.idle[0][None].copy(), r.idle[1][None].copy(); base = np.stack([r.lr[i[f"{n}_{s}"]] for n in JOINTS]); lr[:, [j for n, j in i.items() if "_metacarpal_" + s in n]] = r.lr[[j for n, j in i.items() if "_metacarpal_" + s in n]]
    def low(deg):
        g, p = r.fk(lr, lp); M = laid_hand(r, s, np.array([0., -1., 0.]), deg, q["roll"]); lq = lr.copy(); lq[0, par] = g[0, r.parent[par]].T @ M
        for n, jn in enumerate(JOINTS): lq[0, i[f"{jn}_{s}"]] = base[n] @ rv2m(out[n])
        g, p = r.fk(lq, lp); B_, rad, name_ = skin(r, p, s); u = [c for c, z in enumerate(name_) if z not in ("forearm", "wrist")]; return float((B_[0, u, 2] - rad[u]).min() - UP[r.who] - p[0, par, 2]) + HEEL * k
    try: deg = brentq(low, -35, 30)
    except ValueError: deg = min((-35, 30), key=lambda x: abs(low(x)))
    r.hands[key] = (out, deg, HEEL * k); return r.hands[key]


def laid_hand(r, s, d, deg, roll):
    """The turn of a hand whose fingers point along d (level), tipped `deg` up, rolled by `roll` onto its little finger's side."""
    from rig import frame
    x = d * np.cos(np.radians(deg)) + np.array([0, 0, np.sin(np.radians(deg))]); inward = np.cross([0, 0, 1.], d); inward = inward * (1 if inward[0] * (-1 if s == "l" else 1) > 0 else -1); down = np.cross(x, np.cross([0, 0, -1.], x)); down = down / np.linalg.norm(down); n = down * np.cos(np.radians(roll)) + inward * np.sin(np.radians(roll)); return frame(x, n) @ r.palm[s].T


def plan(r, s, n):
    """The rests of one hand through the clip: the wrist on the table (left, ahead, up), degrees turned in, steepness, roll, finger turns. It changes from one to the next in about a second, a little off the wood."""
    t = span(r.clip)[0] + np.arange(n) / FPS; K = RESTS_AT[r.who][s]; V = []
    for _, x, y, name, turned in K: out, deg, high = shaped(r, s, name); V.append(np.concatenate([[x, y, high, turned, deg, HANDS[name]["roll"]], out.ravel()]))
    v = np.repeat(V[0][None], n, 0)
    for k in range(1, len(K)): w = np.clip((t - K[k][0]) / 1.1, 0, 1); w = (w * w * (3 - 2 * w))[:, None]; v = v + w * (V[k] - V[k - 1]); v[:, 2] += 2.4 * (w * (1 - w))[:, 0]
    return v


def fingers(r, lr, s, rest, w, stroke, grip=0., how="hold"):
    """rest: finger turns while the hand rests [T, 15, 3]. w: how much it does. stroke: how much it opens in a gesture. grip: how much it holds something flat. Every finger a little on its own."""
    from rig import rv2m
    T = len(lr); t = np.arange(T) / FPS; one = lambda x: np.broadcast_to(np.asarray(x, float), (T,))[:, None, None]; rng = np.random.default_rng(sum(map(ord, r.who + s))); q = shaped(r, s, "air")[0]; q = q + (shaped(r, s, "open")[0] - q) * one(stroke); q = rest * one(w) + q * (1 - one(w)); q = q + (shaped(r, s, how)[0] - q) * one(grip)
    for j in (j for n, j in r.ix.items() if "_metacarpal_" + s in n): lr[:, j] = r.lr[j]
    for k, f in enumerate(("thumb", "index", "middle", "ring", "pinky")):
        z = sum(a * np.sin(2 * np.pi * (u * t + p)) for a, u, p in zip((.030, .020, .012), rng.uniform((.11, .27, .55), (.19, .41, .8)), rng.uniform(0, 1, 3))) * (1 - .4 * w)
        for n in range(3): j = r.ix[f"{f}_0{n + 1}_{s}"]; lr[:, j] = r.lr[j] @ rv2m(q[:, 3 * k + n] + r.curl[f, f"0{n + 1}", s] * z[:, None])


def lap(r, gp, s):
    """For a hand under the table's top: where its wrist lies on the thigh of its own side [T, 3], and when it is there at all and slow."""
    i = r.ix; k = 1. if r.who == "Elias" else .88; H = gp[:, i["hand_" + s]]; a, b = gp[:, i["thigh_" + s]], gp[:, i["calf_" + s]]; u = ((H - a)[:, :2] * (b - a)[:, :2]).sum(1) / ((b - a)[:, :2] ** 2).sum(1); c = a + (b - a) * np.clip(u, .2, .5)[:, None]; dx = np.clip(H[:, 0] - c[:, 0], -3.5, 3.5); to = c + np.stack([dx, 0 * dx, np.sqrt((8.2 * k) ** 2 - dx ** 2) + HEEL * k - .6], -1)
    S, E = gp[:, i["upperarm_" + s]], gp[:, i["lowerarm_" + s]]; p, q = np.linalg.norm(S - E, axis=1), np.linalg.norm(E - H, axis=1); far = p ** 2 + q ** 2 - 2 * p * q * np.cos(np.radians(138))          # lower down than it was acted, so nearer to the body: the elbow stays bent
    to[:, 1] = np.maximum(to[:, 1], S[:, 1] - np.sqrt(np.maximum(far - (S[:, 2] - to[:, 2]) ** 2 - (S[:, 0] - to[:, 0]) ** 2, 4)))
    return to, (lowest(r, gp, s) < TOP - 5) & (-H[:, 1] - back(r.who) < EDGE) & (speed(gp, i["hand_" + s]) < .5) & (np.linalg.norm(to - H, axis=1) < 16)


def lowest(r, gp, s):
    """The lowest bit of skin of a hand, fingertips included: within half a centimetre of the real mesh."""
    p, rad, name = skin(r, gp, s); k = [j for j, n in enumerate(name) if n != "forearm"]; return (p[:, k, 2] - rad[k]).min(1)


def inside(r, gp, s):
    """How far a hand is in the table top, cm, frame by frame. Not for a hand that is under the table."""
    p, rad, name = skin(r, gp, s); table = things()[0]; k = [j for j, n in enumerate(name) if n != "forearm"]; return np.maximum(0, -(depth(p[:, k], table) - rad[k]).min(1) - .2) * (gp[:, r.ix["hand_" + s], 2] + UP[r.who] > TOP - 2)


def dodge(r, gp, s):
    """How far and which way a hand has to give way, level, so that it passes beside whatever stands on the table. [T, 3], smooth in time."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    p, rad, name = skin(r, gp, s); out = np.zeros((len(gp), 3))
    for th in things(r.clip):
        if th[0] in ("table", "board", "spoon"): continue
        d = depth(p, th) - rad; j = d.argmin(1); m = .4 - d[np.arange(len(d)), j]; hit = np.flatnonzero(m > .1)
        if not len(hit): continue
        v = p[np.arange(len(d)), j][:, :2] - th[2]; v = v / np.linalg.norm(v, axis=1)[:, None]; v = gaussian_filter1d(np.stack([np.interp(np.arange(len(d)), hit, v[hit, c]) for c in (0, 1)], -1), 5, axis=0, mode="nearest"); a = gaussian_filter1d(maximum_filter1d(np.where(m > .1, np.minimum(m, 3), 0), 15), 5)[:, None] * 1.1
        out += np.stack([v @ np.array(LEFT[r.who]), -(v @ np.array(AHEAD[r.who])), 0 * m], -1) * a
    return out


def point(who, p): return np.array([p[0], -(p[1] + back(who)), p[2] - UP[who]], float)


def speed(gp, j):
    """cm a frame, smoothed."""
    from scipy.ndimage import gaussian_filter1d
    return np.linalg.norm(np.gradient(gaussian_filter1d(gp[:, j], 2, axis=0), axis=0), axis=-1)


def resting(r, gp, s, high=13., under=9., still=.25):
    """Where a hand waits near the top of the table. The model's table is higher or lower than ours, so it may be up to `high` cm too high or `under` cm too low. still: cm a frame; a small gesture low over the table is none."""
    low = lowest(r, gp, s); ahead = -gp[:, r.ix["hand_" + s], 1] - back(r.who); on = np.zeros(len(gp), bool)
    for a, b in runs((speed(gp, r.ix["hand_" + s]) < still) & (low < min(np.percentile(low, 20) + max(5, high - 8), TOP + high)) & (low > TOP - under) & (ahead > EDGE - 14), 12): on[a:b] = True
    return on


def made(r, parts=(), grew=None, sit=(0, 0, 0), hand=None, high=13., under=9., meet=(), grip=None, laps=False, wide=0., settle=False, how="hold"):
    """parts: see joined(). grew: (performance, which of its pieces). hand: {side: (left, ahead)} cm that hand is moved by while it does not rest, or [(second of the scene, left, ahead)]. high, under: see resting().
    meet: [(second, side, (left, ahead, up) of the wrist)] for a thing that is passed on. grip: {side: [(second, 0 to 1)]} while it holds something. laps: hands may lie in the lap. wide: degrees both elbows are turned out by through the whole clip, the hands stay where they are. settle: wherever a hand waits it lies on the wood, however high the take held it: one that hovers for seconds looks like a puppet's."""
    import acting, finish, soma
    from scipy.spatial.transform import Rotation as Rot
    from rig import rv2m, slerp
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    R, P = grown(r, *grew, sit) if grew else joined(r, parts, sit); R = breathed(r, R); lr, lp = feet(r, R, P); i = r.ix; T = len(lr); t = np.arange(T) / FPS; ts = t + span(r.clip)[0]; say = {}; off = {}; W = {}; V = {}; keep = [j for n, j in i.items() if n.startswith(FINGERS)]; bare = lr[:, keep].copy(); none = np.zeros(T); soft = lambda x: x * x * (3 - 2 * x)
    for s in "lr": V[s] = plan(r, s, T); fingers(r, lr, s, V[s][:, 6:].reshape(T, 15, 3), none, none)
    G0, P0 = r.fk(lr, lp); edge = -(EDGE + back(r.who)); hold = {s: gaussian_filter1d(np.interp(t, *np.array(grip[s], float).T), 3) if grip and s in grip else none for s in "lr"}
    for s in "lr":                  # a hand that waits lies where and how plan() says, and goes a little with the body. Away from there it has the take's own path
        H = P0[:, i["hand_" + s]]; low = lowest(r, P0, s); on, quiet = (resting(r, P0, s, high, under, x) & (hold[s] < .1) for x in (.6, .25)); quiet[:4] |= on[:4]; quiet[-4:] |= on[-4:]; near = np.abs(t[:, None] - t[on]).min(1) if on.any() else np.full(T, 99.)
        lift = gaussian_filter1d(np.maximum(0, low - np.median(low[quiet if quiet.any() else slice(None)]) - 2), 2); W[s] = gaussian_filter1d(soft(np.clip(1.15 - near / .5, 0, 1)) * (1 - soft(np.clip((lift - 1.5) / 6, 0, 1))), 6, mode="nearest")          # a hand that only slides stays lying, one that goes up is free
        if settle and quiet.any(): lift = gaussian_filter1d(np.maximum(0, low - np.maximum(np.median(low[quiet]), np.interp(t, t[quiet], low[quiet])) - 1), 2); W[s] = gaussian_filter1d(soft(np.clip(1.15 - near / .5, 0, 1)) * (1 - soft(np.clip((lift - 1.5) / 6, 0, 1))), 6, mode="nearest")
        to = np.stack([V[s][:, 0], -(V[s][:, 1] + back(r.who)), TOP - UP[r.who] + V[s][:, 2] + lift], -1); to[:, :2] += .2 * (H - gaussian_filter1d(H, 45, axis=0, mode="nearest"))[:, :2]
        there, sits = lap(r, P0, s); sits &= (hold[s] < .1) & laps
        if sits.sum() > 15: to2 = gaussian_filter1d(there, 4, axis=0, mode="nearest"); d2 = np.abs(t[:, None] - t[sits]).min(1); w2 = gaussian_filter1d(soft(np.clip(1.15 - d2 / .6, 0, 1)), 3); w2 = w2 * (near > d2); to = np.where((w2 > 0)[:, None], to2, to); W[s] = np.where(w2 > 0, w2, W[s]); V[s][:, 3] = np.where(w2 > 0, 12, V[s][:, 3]); say_lap = round(float(sits.mean()), 2)
        else: say_lap = 0
        x = (hand or {}).get(s, (0, 0)); x = [(0, *x)] if not isinstance(x, list) else x; x = np.array(x, float); away = gaussian_filter1d(np.stack([np.interp(ts, x[:, 0], x[:, 1]), -np.interp(ts, x[:, 0], x[:, 2]), 0 * t], -1), 6, axis=0, mode="nearest")
        if on.any(): away[:, 2] += np.clip(np.median(TOP - low[on]), -4, 4)
        k = np.flatnonzero(quiet | sits); k = k if len(k) else np.flatnonzero(on); D = to - H; z = np.flatnonzero(on | sits)          # a gesture starts and ends where the hand rests, and keeps its whole way in between: the same shift, fading with the time away from a rest
        if len(k): D = gaussian_filter1d(np.stack([np.interp(t, t[j], D[j, c]) for c, j in enumerate((k, k, z))], -1), 3, axis=0, mode="nearest"); f = t[:, None] - t[z]; d1, d2 = np.where(f >= 0, f, 99.).min(1), np.where(f <= 0, -f, 99.).min(1); d = d1 * d2 / np.maximum(d1 + d2, 1e-6); w = np.exp(-(d / .65) ** 2)[:, None]          # from both rests at once: the nearest alone has a corner halfway, and the hand darts there
        else: w = np.zeros((T, 1))
        off[s] = D * w + away * (1 - w); say[s] = dict(rests=round(float(on.mean()), 2), lap=say_lap)
    for x, s, to in meet:
        f = int(round(x * FPS)); e = point(r.who, to) - P0[f, i["hand_" + s]] - off[s][f]; say.setdefault("meets", []).append((x, s, round(float(np.linalg.norm(e)), 1))); off[s] = off[s] + np.exp(-((t - x) / .3) ** 2)[:, None] * e
    lr[:, keep] = bare
    for s in "lr":
        beat = [x for _, x in strokes(r)] if r.clip == "DinnerLong" and strokes(r) else [x for x, _ in beats(r, P0, s)]
        fingers(r, lr, s, V[s][:, 6:].reshape(T, 15, 3), W[s], np.clip(sum((np.exp(-((t - x + .05) / .22) ** 2) for x in beat), np.zeros(T)), 0, 1) * (1 - W[s]), hold[s], how)
    shape = lr[:, keep].copy(); out = {s: np.zeros(T) for s in "lr"}; table = things()[0]
    for again in range(14):          # fingers that still go into the table lift the hand a little more, and an elbow that takes the forearm into its edge goes out
        gr, gp = G0.copy(), P0.copy()
        for s in "lr":
            a, b, h = (i[x + s] for x in ("upperarm_", "lowerarm_", "hand_")); was = None
            for f in range(T):
                acting.arm_to(r, gr[f], gp[f], s, gp[f, h] + off[s][f])
                if out[s][f] + wide > .05: elbow_out(r, gr[f], gp[f], s, out[s][f] + wide)
                if W[s][f] > .01:
                    d = (gp[f, h] - gp[f, b]) * [1, 1, 0]; turned = np.radians(V[s][f, 3]) * (1 if s == "l" else -1); d = rv2m(np.array([0, 0, -turned])) @ (d / np.linalg.norm(d)); q = Rot.from_matrix(gr[f, h].T @ laid_hand(r, s, d, V[s][f, 4], V[s][f, 5])).as_rotvec(); n = np.linalg.norm(q)
                    if was is not None and n > 1: q = min((q, q * (1 - 2 * np.pi / n)), key=lambda x: np.linalg.norm(x - was))          # the same way round as a frame ago, or the hand flips
                    was = q; gr[f, h] = gr[f, h] @ rv2m(q * float(W[s][f]))
                else: was = None
        lr, lp = soma.pose_from(r, {b: gr[:, i[b]] for b in finish.MAIN}, gp[:, i["pelvis"]]); lr[:, keep] = shape; now = r.fk(lr, lp)[1]; left = {s: inside(r, now, s) for s in "lr"}; arm = {}
        for s in "lr": p, rad, name = skin(r, now, s); k = [j for j, n in enumerate(name) if n == "forearm"]; arm[s] = np.maximum(0, -(depth(p[:, k], table) - rad[k]).min(1) - .4) * (now[:, i["hand_" + s], 2] + UP[r.who] > TOP)
        give = {s: dodge(r, now, s) for s in "lr"}
        if max(np.abs(x).max() for x in [*left.values(), *arm.values(), *give.values()]) < .3: break
        for s in "lr": off[s] += give[s]; off[s][:, 2] += gaussian_filter1d(maximum_filter1d(left[s], 11), 2.5); out[s] += gaussian_filter1d(maximum_filter1d(arm[s], 21), 5) * 5
    if how == "page": lr, lp, say["page"] = hold_page(r, lr, lp, hold)
    for s in "lr": say[s] |= dict(moved=round(float(np.linalg.norm(off[s], axis=-1).max()), 1), elbow_out=round(float(out[s].max()), 1), forearm_in=round(float(arm[s].max()), 1))
    return lr, lp, say


PAGE = dict(half=21.4, low=-4., deep=2.9, inward=.80, over=4.0)          # cm. SM_Sketchbook lies open 43 x 30. AGTScene::TickHands puts it back between the hands by the same numbers


def hold_page(r, lr, lp, hold):
    """Both hands on the open book, for as long as `hold` says: wrists outside its edges, fingers flat under it, pointing inwards and up the page, thumbs on top. The book itself goes where the acted hands go."""
    import acting, finish, soma
    from rig import frame, slerp, unit
    from scipy.ndimage import gaussian_filter1d
    i = r.ix; gr, gp = r.fk(lr, lp); keep = [j for n, j in i.items() if n.startswith(FINGERS)]; shape = lr[:, keep].copy(); H = {s: gp[:, i["hand_" + s]].copy() for s in "lr"}; mid = gaussian_filter1d((H["l"] + H["r"]) / 2, 5, axis=0, mode="nearest"); far = 0.
    right, ahead, up = np.array([-1., 0, 0]), np.array([0, -1., 0]), np.array([0, 0, 1.]); face = unit(-.55 * ahead + .83 * up); head = unit(.83 * ahead + .55 * up); a = PAGE["inward"]; least = TOP - UP[r.who] + 7.
    for f in range(len(gr)):
        if max(hold[s][f] for s in "lr") < .002: continue
        c = mid[f] - head * PAGE["low"] + face * PAGE["deep"]; c = c + up * max(0, least - (c - head * 14.9)[2])          # its lower edge stays off the bowl
        for s, d in (("l", -right), ("r", right)):
            w = float(hold[s][f])
            if w < .002: continue
            f_ = unit(-d * a + head * np.sqrt(1 - a * a)); to = c + d * (PAGE["half"] + PAGE["over"] * a) + head * PAGE["low"] - face * PAGE["deep"]; acted = gr[f, i["hand_" + s]].copy(); far = max(far, float(np.linalg.norm(to - H[s][f])))
            acting.arm_to(r, gr[f], gp[f], s, H[s][f] + w * (to - H[s][f])); gr[f, i["hand_" + s]] = slerp(acted, frame(f_, face) @ r.palm[s].T, w)
    lr, lp = soma.pose_from(r, {b: gr[:, i[b]] for b in finish.MAIN}, gp[:, i["pelvis"]]); lr[:, keep] = shape; return lr, lp, dict(moved=round(far, 1))


def tracks(r, lr, lp):
    """As motion_check.py reads them."""
    import export
    return dict(fps=FPS, loop=False, bones=export.bones(r, lr, lp))


# ---------------------------------------------------------------- what the hands touch
# In the room: x and y in cm as in GTScene.cpp's In(), z up. Seats, then what stands on the table (sizes measured from the meshes).
SEAT = dict(Elias=(158, 235), Mara=(352, 235), Lily=(247, 304)); AHEAD = dict(Elias=(1, 0), Mara=(-1, 0), Lily=(0, -1)); LEFT = dict(Elias=(0, 1), Mara=(0, -1), Lily=(1, 0))
BOWL = {w: (-4, 43) for w in SEAT}; GLASS = dict(Elias=(-3, 64), Mara=(15, 62), Lily=(27, 59)); KNIFE = (-30, 70)          # beside the bread until they have eaten; at -20 or -30, 43 his right hand rests on it
SPOON = {w: (-4, 55.5) for w in SEAT}          # the middle; it lies across, behind the bowl


def room(who, left, ahead): return np.array(SEAT[who]) + np.asarray(left)[..., None] * LEFT[who] + np.asarray(ahead)[..., None] * AHEAD[who]


def things(clip=""):
    """(name, whose, middle, (radius,) or (half length, half width) and the way it points, bottom, top)."""
    way = lambda who: np.degrees(np.arctan2(AHEAD[who][1], AHEAD[who][0])); out = [("table", "", (255, 235), (68, 40), 0, 72., TOP), ("board", "", (262, 220), (19, 12.5), -14, 75, 77), ("loaf", "", (262, 220), (14, 9), -20, 77, 85), ("salt", "", (286, 255), (4.3,), 0, 75, 86.7)]
    for w in SEAT:
        out += [("bowl", w, room(w, *BOWL[w]), (7.8,), 0, 75, 81.4), ("bottle" if w == "Elias" else "glass", w, room(w, *GLASS[w]), (3.4 if w == "Elias" else 3.65,), 0, 75, 98.5 if w == "Elias" else 84.4)]
        if SPOON[w]: out.append(("spoon", w, room(w, *SPOON[w]), (1.6, 9.6), way(w), 75, 76.6))
    return out + [("knife", "Elias", room("Elias", -20 if clip == "DinnerAfter" else KNIFE[0], KNIFE[1] + 1), (16.4, 2.4), -8, 75, 77.1)]


def skin(r, gp, s):
    """Balls along a hand and the forearm: [T, n, 3] in the room, their radius and their names."""
    i = r.ix; k = 1. if r.who == "Elias" else .88; P, rad, name = [], [], []
    def put(p, x, n): P.append(p); rad.append(x * k); name.append(n)
    for f, q in dict(index=(1.2, 1.1, .9, .75, .65), middle=(1.3, 1.1, .9, .75, .65), ring=(1.3, 1.05, .85, .7, .6), pinky=(1.2, 1., .8, .65, .55), thumb=(None, 1.5, 1.15, .95, .8)).items():
        J = [gp[:, i[f"{f}_{n}_{s}"]] for n in (("metacarpal",) if f != "thumb" else ()) + ("01", "02", "03")]; J.append(J[-1] + (J[-1] - J[-2]) * (.62 if f == "thumb" else .72)); q = [x for x in q if x]
        for a, (p, x) in enumerate(zip(J, q)):
            put(p, x, f"{f} {('palm', 'knuckle', 'middle', 'end', 'tip')[a + (f == 'thumb')]}")
            if a: put((p + J[a - 1]) / 2, (x + q[a - 1]) / 2, f"{f}")
    e, h = gp[:, i["lowerarm_" + s]], gp[:, i["hand_" + s]]
    for a, x in ((.2, 4.6), (.4, 4.1), (.6, 3.4), (.78, 2.8), (.92, 2.5), (1., 2.3)): put(e + (h - e) * a, x, "forearm" if a < 1 else "wrist")
    P = np.stack(P, 1); return np.concatenate([room(r.who, P[..., 0], -P[..., 1] - back(r.who)), P[..., 2:] + UP[r.who]], -1), np.array(rad), name


def depth(p, thing):
    """How far each ball's middle is outside a thing (negative: inside)."""
    _, _, c, size, way, z0, z1 = thing; d = p[..., :2] - c; z = np.maximum(z0 - p[..., 2], p[..., 2] - z1)
    if len(size) == 1: q = np.linalg.norm(d, axis=-1)[..., None] - size[0]
    else: a = np.radians(way); q = np.abs(np.stack([d[..., 0] * np.cos(a) + d[..., 1] * np.sin(a), d[..., 1] * np.cos(a) - d[..., 0] * np.sin(a)], -1)) - size
    q = np.concatenate([q, z[..., None]], -1); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0)


def touches(r, lr, lp, slack=.0):
    """Every thing a hand or forearm goes into, in every frame: (thing, whose, hand, from, to in scene seconds, cm deep, where). The table itself only from 0.6 cm on: skin gives."""
    gp = r.fk(lr, lp)[1]; A = span(r.clip)[0]; out = []
    for s in "lr":
        p, rad, name = skin(r, gp, s)
        for th in things(r.clip):
            d = depth(p, th) - rad; m = d.min(1); lim = -.6 if th[0] == "table" else slack
            for a, b in runs(m < lim, 1): f = a + int(m[a:b].argmin()); out.append((th[0], th[1], s, round(A + a / FPS, 2), round(A + b / FPS, 2), round(float(-m[f]), 1), name[int(d[f].argmin())]))
    return out


def spiders(r, lr, lp):
    """Seconds in which a hand stands on its fingertips: slow, over the table, a finger within 1.5 cm of it and the wrist joint more than 5.5 cm up. [(hand, from, to, highest wrist)]"""
    gp = r.fk(lr, lp)[1]; A = span(r.clip)[0]; out = []
    for s in "lr":
        h = gp[:, r.ix["hand_" + s], 2] + UP[r.who] - TOP; low = lowest(r, gp, s) - TOP; on = (low < 1.5) & (low > -2) & (h > 5.5) & (speed(gp, r.ix["hand_" + s]) * FPS < 12) & (-gp[:, r.ix["middle_03_" + s], 1] - back(r.who) > EDGE)
        for a, b in runs(on, 6): out.append((s, round(A + a / FPS, 1), round(A + b / FPS, 1), round(float(h[a:b].max()), 1)))
    return out


def clear(r, lr, lp, what="glass", whose=None):
    """Where a thing of that size could stand: the gap to the hands over the whole clip for places (left, ahead) near it."""
    gp = r.fk(lr, lp)[1]; whose = whose or r.who; base = next(x for x in things() if x[0] == what and x[1] == whose); B = [skin(r, gp, s)[:2] for s in "lr"]; out = {}
    for x in range(-40, 45, 3):
        for y in range(36, 66, 3): th = (*base[:2], room(whose, x, y), *base[3:]); out[x, y] = min(float((depth(p, th) - q).min()) for p, q in B)
    return out


# ---------------------------------------------------------------- judging takes
def beats(r, gp, s):
    """Seconds at which a gesture of this hand lands: it was fast, and then it stops. With how fast it was, in cm/s."""
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks
    H = gp[:, r.ix["hand_" + s]] - gp[:, r.ix["pelvis"]]; v = np.linalg.norm(np.gradient(gaussian_filter1d(H, 1.2, axis=0), axis=0), axis=-1) * FPS; out = []
    for p in find_peaks(v, height=18, prominence=10, distance=5)[0]:
        e = p
        while e < len(v) - 1 and v[e + 1] < v[e] and v[e] > .35 * v[p]: e += 1
        out.append((e / FPS, float(v[p])))
    return out


def sheet(r, name, lr, lp, at, views=(-35,), wide=10, px=170):
    """Drawn on Elias's body, at the table with its things. Rows of `wide` moments, in scene seconds."""
    import clips, look, make
    from PIL import Image
    gr, gp = r.fk(lr, lp); e = make.rig_of("Elias"); scale = np.linalg.norm(r.lp[r.ix["spine_04"]]) / np.linalg.norm(e.lp[e.ix["spine_04"]]); y0 = back(r.who); A = span(r.clip)[0]; mine = [(*BOWL[r.who], 78.2, 15.6, 15.6, 6.4), (*GLASS[r.who], *((86.7, 6.8, 6.8, 23.5) if r.who == "Elias" else (79.7, 7.3, 7.3, 9.4))), (*SPOON[r.who], 75.5, 19, 2, 1)]
    boxes = [(x, -(y + y0), z - UP[r.who], *b) for x, y, z, *b in [*clips.AT_TABLE, *mine]]; f = [min(max(int(round((x - A) * FPS)), 0), len(gr) - 1) for x in at]; ims = []; os.makedirs(OUT + "/sheets", exist_ok=True); out = f"{OUT}/sheets/{name}.png"
    for j in range(0, len(f), wide):
        g = f[j:j + wide]; p = out + f".{j}.png"; look.sheet(p, look.skin(r, gr[g], gp[g], scale, e), [f"{A + x / FPS:.1f}" for x in g], boxes, None, views, step=1.05, tall=150, px=px, mid=(0, -25 - y0, 0)); ims.append(Image.open(p).convert("RGB")); os.remove(p)
    W = max(x.width for x in ims); im = Image.new("RGB", (W, sum(x.height for x in ims))); y = 0
    for x in ims: im.paste(x, (0, y)); y += x.height
    im.save(out); return out


# ---------------------------------------------------------------- the takes that are kept
HIS = (0, 8, 0)          # he was acted leaning back, so far from the table that his arms were straight when his hands lay on it
KEPT = {
    ("DinnerOpen", "Mara"): dict(grew=(2, 0)), ("DinnerOpen", "Elias"): dict(grew=(4, 0), sit=HIS, high=20, settle=True), ("DinnerOpen", "Lily"): dict(grew=(1, 0), hand=dict(l=[(2, 4.5, -1), (4.5, 1, 0), (20, 0, 0), (22.8, 1.5, -1), (28, 1.5, -1), (29.1, 0, 0)], r=[(16, 0, 0), (17.3, 0, -2), (18.6, 0, -2), (20, 0, 0)])), ("DinnerLong", "Elias"): dict(grew=(4, 0), sit=HIS, high=20, settle=True),
    ("DinnerAsk", "Mara"): dict(grew=(2, 1)), ("DinnerAsk", "Elias"): dict(grew=(1, 1), sit=HIS, how="page", hand=dict(r=[(44.4, 0, 0), (45.1, -4, 0), (45.7, -4, 0), (46.4, 0, 0)]), grip=dict(l=[(3.6, 0), (3.9, .3), (4.5, 1), (11.0, 1), (11.5, 0)], r=[(3.6, 0), (4.2, .3), (4.8, 1), (11.0, 1), (11.5, 0)])), ("DinnerAsk", "Lily"): dict(grew=(1, 1), grip=dict(r=[(1.8, 0), (2.2, .2), (2.9, .2), (3.2, 1), (5.1, 1), (5.5, 0)]), hand=dict(r=[(43.5, 0, 0), (44.3, -4, -10), (45, 0, 0), (53, 0, 0), (54, -6, -2), (56, -6, -2), (57, 0, 0)])),
    ("DinnerAfter", "Mara"): dict(grew=(2, 2), laps=True), ("DinnerAfter", "Elias"): dict(grew=(1, 2), sit=(0, 11, 0), high=20), ("DinnerAfter", "Lily"): dict(grew=(1, 2), laps=True),
    ("DinnerLong", "Lily"): dict(parts=[(0, 4, .25)], sit=(0, 7, 1.2), hand=dict(l=(1, 2.5), r=(-9, 1)), high=6, under=18),
    ("DinnerLong", "Mara"): dict(parts=[(0, 23, 1.1)], sit=(0, 6, 0), hand=dict(l=(8, 4), r=[(40, -6, -3), (41, -4, -8)]), high=6)}


LIVE = ROOT + "/Saved/AnimFbx"; DRAFT = LIVE + "/draft"


def blends(root=DRAFT, over=.35):
    """What the game shows while one clip fades into the next: both poses mixed joint by joint. Checked like a clip."""
    import make
    from scipy.spatial.transform import Rotation as Rot
    for a, b in (("DinnerOpen", "DinnerLong"), ("DinnerLong", "DinnerAsk")):
        for who in SEAT:
            r = make.rig_of(who); r.who, r.clip = who, b; x, y = (np.load(f"{root}/final/{who}/{c}.npz") for c in (a, b)); n = int(round(over * FPS)) + 1; k = np.clip(int(round((SPAN[b][0] - SPAN[a][0]) * FPS)) + np.arange(n), 0, len(x["lr"]) - 1); w = np.linspace(0, 1, n)
            A, B = x["lr"][k], y["lr"][:n]; J = A.shape[1]; D = Rot.from_matrix((np.swapaxes(A, -1, -2) @ B).reshape(-1, 3, 3)).as_rotvec().reshape(n, J, 3) * w[:, None, None]; lr = A @ Rot.from_rotvec(D.reshape(-1, 3)).as_matrix().reshape(n, J, 3, 3); lp = x["lp"][k] * (1 - w)[:, None, None] + y["lp"][:n] * w[:, None, None] if x["lp"].ndim == 3 else x["lp"]
            gp = r.fk(lr, lp)[1]; yield a, b, who, {j: round(float(speed(gp, r.ix[j]).max() * FPS), 0) for j in ("hand_l", "hand_r", "head")}, touches(r, lr, lp)


def deliver():
    """All twelve at once to where the game's import reads them. Say so to whoever imports."""
    import shutil
    for clip, who in KEPT:
        for kind, ext in (("final/", "npz"), ("tracks/", "json"), ("", "fbx")): shutil.copy2(f"{DRAFT}/{kind}{who}/{clip}.{ext}", f"{LIVE}/{kind}{who}/{clip}.{ext}")
    print(len(KEPT), "clips delivered")


def make_all(clips_, people, write=True):
    """final, tracks (what import_anims.py reads) and an FBX for other programs. And everything the hands go into."""
    import acting, export, json, make
    make.OUT = DRAFT; os.makedirs(DRAFT + "/final", exist_ok=True); jobs = []          # the game's paths change only by `deliver`
    for (clip, who), a in KEPT.items():
        if clip not in clips_ or who not in people: continue
        if 'grew' in a and not os.path.exists(f"{OUT}/{who}_{a['grew'][0]}_{a['grew'][1]}.pkl"): print(who, clip, 'is not acted yet'); continue
        key = f"{who}/{clip}"; r = make.rig_of(who); r.who, r.clip = who, clip; lr, lp, say = made(r, **a); acting.hand_over(r, key, lr, lp); gr, gp = r.fk(lr, lp); os.makedirs(f"{make.OUT}/{who}", exist_ok=True); jobs.append(export.job(r, key, "final", gr, gp, f"{make.OUT}/{key}.fbx"))
        print(key, f"{(len(lr) - 1) / FPS:.1f} s as acted, nothing played backwards, stretched or typed in on top.", say, flush=True)
        for x in touches(r, lr, lp): print("   touches", *x, flush=True)
        for x in spiders(r, lr, lp): print("   stands on its fingertips", *x, flush=True)
    f = f"{make.OUT}/final/dinner_jobs.json"; json.dump(jobs, open(f, "w")); p = subprocess.run([os.path.expanduser("~/.local/bin/blender"), "-b", "--factory-startup", "--python", HERE + "/export_fbx.py", "--", f, LIVE + "/source/body.fbx"], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")})
    print("\n".join(x for x in p.stdout.splitlines() if " read back " in x) or p.stdout[-1500:] + p.stderr[-1500:])
    for g in [f] + [g for g, _ in jobs]: os.remove(g)


if __name__ == "__main__":
    do, *a = sys.argv[1:]; clips_ = [x for x in a if x in SPAN] or list(SPAN); people = [x for x in a if x in ("Elias", "Mara", "Lily")] or ["Elias", "Mara", "Lily"]
    if do == "times":
        for i, who, A, B, x in times(): print(f"{i} {who:5s} {A:6.2f} to {B:6.2f}  {x}")
    if do == "read":
        import words
        guard(10)
        for x in [x for p in SAID.values() for _, parts, _ in p for _, x, *_ in parts]: words.meaning(x); print("read", x, flush=True)
    if do == "grow": guard(); grow(a[0], int(a[1]), [int(x) for x in a[2:3]], *[int(x) for x in a[3:5]])
    if do == "make": make_all(clips_, people)
    if do == "blends":
        for x in blends(): print(*x)
    if do == "deliver": deliver()
