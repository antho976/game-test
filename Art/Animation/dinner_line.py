"""One line of a performance acted again, when the body is right and the arms did nothing: many tries between the pose before it and the pose after it.
    $PY Art/Animation/dinner_line.py act      makes the tries, one file per sentence (first `read`, if a sentence is new)
    $PY Art/Animation/dinner_line.py show     what each does, best first
    $PY Art/Animation/dinner_line.py keep 1 5 puts try 5 of sentence 1 into the performance: Elias_4_0"""
import os, pickle, sys
import numpy as np
import dinner as d, soma
WHO, TAKE, PART, A, B = "Elias", 3, 4, 15.8, 20.3; S = "A strong man sits at a table, relaxed, his elbows wide apart. He "
SAY = [S + "talks to someone across the table and waves one open hand in front of his chest while he explains, then puts it down on the table.",
       S + "opens both hands wide, palms up, shrugs, and then puts his hands back on the table.",
       S + "puts one hand on his chest while he talks, then lowers it to the table."]
F = f"{d.OUT}/line_{WHO}_{TAKE}_{PART}"


def before(): return pickle.load(open(f"{d.OUT}/{WHO}_{TAKE}_0_{PART - 1}.pkl", "rb"))[pickle.load(open(f"{d.OUT}/{WHO}_{TAKE}_0_{PART}.pkl", "rb"))[0]["of"]]


if sys.argv[1] == "read":
    import words
    for x in SAY: words.meaning(x)
if sys.argv[1] == "act":
    d.guard(); a = d.Actor(WHO); a.m.to("cpu"); a.m.device = "cpu"; p = before(); home = tuple(np.repeat(np.asarray(x), d.LAP, 0) for x in a.of_body(*d.pose_of(WHO, *d.FROM[WHO]))); n = int(round((B - A) * d.FPS)) + d.LAP
    for k, s in enumerate(SAY):
        out = [t for strong in (2., 3.) for t in a.tries(s, n, (p["G"][-d.LAP:], p["root"][-d.LAP:]), home, 900 + 10 * k + int(strong), 8, strong)]; pickle.dump(out, open(f"{F}_{k}.pkl", "wb")); print("acted", k, flush=True)
if sys.argv[1] == "show":
    a = d.Actor(WHO); r = a.r; r.first_head = r.fk(*d.pose_of(WHO, *d.FROM[WHO]))[1][0, r.ix["head"]]; rows = []
    for k in range(len(SAY)):
        if not os.path.exists(f"{F}_{k}.pkl"): continue
        for j, (G, root) in enumerate(pickle.load(open(f"{F}_{k}.pkl", "rb"))):
            R, P = a.to_body(G, root); m = d.marks(r, R, P, A - .13); q = r.fk(*soma.pose_from(r, R, P))[1]; up = {s: q[:, r.ix["hand_" + s], 2] - q[0, r.ix["hand_" + s], 2] for s in "lr"}; W = lambda n: np.linalg.norm(q[:, r.ix[n + "_l"]] - q[:, r.ix[n + "_r"]], axis=1)
            rows.append((sum(m[x] * w for x, w in dict(sinks=1.5, lap=1, floats=1, jolt=2, hurries=.6, looks=.5, face=2, narrow=1).items()) + m["looks down"] + max(0, 18 - max(u.max() for u in up.values())) / 5, k, j, {s: (round(float(u.max())), round(float(u.argmax() / 30 + A - .13), 1)) for s, u in up.items()}, round(float((W("lowerarm") / W("upperarm")).min()), 2), {x: round(float(y), 2) for x, y in m.items() if y > .15}))
    for x in sorted(rows, key=lambda x: x[0])[:12]: print(round(float(x[0]), 2), *x[1:])
if sys.argv[1] == "keep":
    from rig import slerp
    a = d.Actor(WHO); G, root = pickle.load(open(f"{F}_{sys.argv[2]}.pkl", "rb"))[int(sys.argv[3])]; R, P = a.to_body(G, root); old = pickle.load(open(f"{d.OUT}/{WHO}_{TAKE}_0.pkl", "rb")); at = int(round((A - old["start"]) * d.FPS)); n = len(P) - d.LAP; w = lambda f: np.clip(min(f / 6, (n - 1 - f) / 8), 0, 1)
    for b in old["R"]:
        for f in range(n): old["R"][b][at + f] = slerp(old["R"][b][at + f].astype(float), R[b][f + d.LAP - 0 if f + d.LAP < len(P) else -1].astype(float), float(w(f)))
    for f in range(n): old["P"][at + f] += (P[min(f + d.LAP, len(P) - 1)] - old["P"][at + f]) * w(f)
    pickle.dump(old, open(f"{d.OUT}/{WHO}_4_0.pkl", "wb")); print("kept", sys.argv[2:])
