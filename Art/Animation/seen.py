"""Measures how people move in the running game, not in the clip: what the game adds, holds back or jerks is in here too.
Run the scene with gt.PoseLog=1, which writes Saved/poses.csv. Then
    python3 Art/Animation/seen.py Saved/poses.csv [other.csv]      one table per recording
    ... --from 1 --to 64                                           only these seconds of the scene
For each person: how far each part travels within two seconds (median, cm or degrees), how high the hands lie over the table,
and how hard the head starts to turn around a cut. Numbers find what is wrong. They don't say that it looks alive."""
import csv, sys
import numpy as np

TABLE = 75.0          # cm, the top of the table at home


def read(path):
    rows = list(csv.reader(open(path))); names = [h.split()[0] for h in rows[0][4:] if h.endswith(" x")]; out = {}
    for r in rows[1:]:
        if len(r) < 11: continue
        out.setdefault(r[3], []).append([float(r[0]), float(r[1]), float(r[2])] + [float(x) for x in r[4:]])
    return names, {k: np.array([x for x in v if len(x) == len(v[0])]) for k, v in out.items()}


def turned(a, b): return np.degrees(2 * np.arccos(np.abs((a * b).sum(-1)).clip(0, 1)))


def local(p, c):
    """c seen from p, as quaternions x y z w."""
    x, y, z, w = np.moveaxis(p * [-1, -1, -1, 1], -1, 0); a, b, d, e = np.moveaxis(c, -1, 0)
    return np.stack([w * a + x * e + y * d - z * b, w * b - x * d + y * e + z * a, w * d + x * b - y * a + z * e, w * e - x * a - y * b - z * d], -1)


def show(path, t0, t1):
    names, who = read(path); print(path)
    for n in ("Elias", "Mara", "Lily"):
        if n not in who: continue
        d = who[n]; d = d[(d[:, 1] >= t0) & (d[:, 1] < t1) & (d[:, 0] == d[0, 0])]; t = d[:, 1]; fps = 1 / np.median(np.diff(t)); k = int(fps * 2)
        P = {b: d[:, 3 + 7 * i:6 + 7 * i] for i, b in enumerate(names)}; Q = {b: d[:, 6 + 7 * i:10 + 7 * i] for i, b in enumerate(names)}
        way = lambda p: float(np.median([np.linalg.norm(np.ptp(p[i:i + k], axis=0)) for i in range(0, len(p) - k, k // 4)]))
        bend = lambda q: float(np.median([turned(q[i:i + k], q[i + k // 2]).max() for i in range(0, len(q) - k, k // 4)]))
        print(f"  {n:6s} in 2 s: " + "  ".join(f"{a} {way(P[b]):.1f}" for a, b in (("chest", "spine_05"), ("shoulder l", "upperarm_l"), ("shoulder r", "upperarm_r"), ("elbow l", "lowerarm_l"), ("elbow r", "lowerarm_r"), ("hand l", "hand_l"), ("hand r", "hand_r"), ("head", "head"))) + " cm"
              + f"; chest turns {bend(Q['spine_05']):.1f}, head on chest {bend(local(Q['spine_05'], Q['head'])):.1f}, collarbones {bend(local(Q['spine_05'], Q['clavicle_l'])):.1f} {bend(local(Q['spine_05'], Q['clavicle_r'])):.1f} degrees")
        for s in "lr":
            h = P["hand_" + s]; v = np.linalg.norm(np.gradient(h, axis=0), axis=1) * fps; tips = np.min([P[f"{f}_03_{s}"][:, 2] for f in ("index", "middle", "ring", "pinky")], 0) - TABLE; wrist = h[:, 2] - TABLE; lies = (v < 6) & (wrist > -4) & (wrist < 14)
            if lies.any(): print(f"         {'left' if s == 'l' else 'right'} hand waits {100 * lies.mean():.0f}% of the time: wrist {np.median(wrist[lies]):.1f} cm over the table (90% under {np.percentile(wrist[lies], 90):.1f}), lowest finger end joint {np.median(tips[lies]):.1f} ({np.percentile(tips[lies], 10):.1f} to {np.percentile(tips[lies], 90):.1f})")
        w = turned(Q["head"][1:], Q["head"][:-1]) * fps; a = np.abs(np.diff(w)) * fps; cuts = np.flatnonzero(np.diff(d[:, 2]) != 0); near = np.zeros(len(a), bool)
        for c in cuts: near[max(0, c - 1):c + 6] = True
        print(f"         head speeds up by at most {np.percentile(a[near], 95) if near.any() else 0:.0f} degrees/s2 right after {len(cuts)} cuts, {np.percentile(a[~near], 95):.0f} the rest of the time")
    if "Page" in who and len(who["Page"]): print(f"  page seen {who['Page'][0, 1]:.1f} to {who['Page'][-1, 1]:.1f} s")


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda k, v: float(a[a.index(k) + 1]) if k in a else v; t0, t1 = opt("--from", 1.0), opt("--to", 64.0)
    for p in [x for x in a if x.endswith(".csv")]: show(p, t0, t1)
