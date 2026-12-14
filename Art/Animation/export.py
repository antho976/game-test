"""Finished clips -> what the game needs:   python export.py
Saved/AnimFbx/tracks/<who>/<clip>.json  bone tracks in Unreal's own space, read by Tools/Characters/import_anims.py
Saved/AnimFbx/<who>/<clip>.fbx          the same motion on the metahuman_base_skel bones, for other programs
Saved/AnimFbx/raw/<who>/<clip>.fbx      what Kimodo gave, before the feet, hands and end poses were made exact (loops have 12 extra frames at each end)
Saved/AnimFbx/clips.json                the list: lengths, loops, contact times, heights"""
import json, os, subprocess, sys
import numpy as np
import clips, finish, make, rig, soma, wordclips
from clips import CLIPS
from rig import flip_p, flip_q, m2q

HERE = os.path.dirname(os.path.abspath(__file__))


def lfu(p): return [round(float(x), 2) for x in (p[0], -p[1], p[2])]
def steady(q):
    for t in range(1, len(q)): q[t] *= np.sign(np.sum(q[t] * q[t - 1])) or 1
    return q


def bones(r, lr, lp):
    out = {}
    for j, n in enumerate(r.names):
        q = steady(m2q(lr[:, j])); p = lp[:, j]
        if np.abs(q - q[0]).max() < 1e-5: q = q[:1]
        if np.abs(p - p[0]).max() < 1e-4: p = p[:1]
        out[n] = dict(p=np.round(flip_p(p), 4).tolist(), q=np.round(flip_q(q), 6).tolist())
    return out


def held(r, gr, gp, s):
    """Middle of the closed hand, seen from the hand bone, in Unreal's space."""
    return np.round(flip_p(r.grip[s]), 2).tolist()


def relative(r, gr, gp, at, basis):
    """Where a thing is as seen from the right hand bone: location and quaternion in Unreal's space."""
    h = r.ix["hand_r"]; return dict(location=np.round(flip_p(gr[h].T @ (at - gp[h])), 2).tolist(), quaternion=np.round(flip_q(m2q(gr[h].T @ basis)), 4).tolist())


def job(r, key, kind, gr, gp, out):
    """Hands one motion to export_fbx.py."""
    f = make.path(kind, key)[:-4] + "_global.npz"; np.savez_compressed(f, names=r.names, gr=gr.astype(np.float32), gp=gp.astype(np.float32), rest_r=r.rest[0][0], rest_p=r.rest[1][0]); return f, out


def run():
    todo, table = [], []
    for key, C in CLIPS.items():
        f = make.path("final", key)
        if not os.path.exists(f): print("not made yet:", key); continue
        if C["who"] == "Elias" and C["name"] in wordclips.PICKS: print("comes from words.py --export:", key); continue
        r = make.rig_of(C["who"]); d = np.load(f); lr, lp = d["lr"], d["lp"]; gr, gp = r.fk(lr, lp); T = len(lr); hand = C.get("hand", "r")
        row = dict(who=C["who"], name=C["name"], asset=f"/Game/Characters/{C['who']}/Anims/Acts/{C['name']}", seconds=round((T - 1) / 30, 4), frames=T - 1, loop=C["loop"], starts_in=C["start"], ends_in=C["end"], contact_seconds=None, contact_hand=None, contact_point=None, reach_height_cm=None, note=C["note"])
        check = [0, (T - 1) // 2, T - 1]
        if C["contact"]:
            k = int(round(C["contact"] * 30)); h = r.ix["hand_" + hand]; at = gp[k, h] + gr[k, h] @ r.grip[hand]; check.append(k)
            row.update(contact_seconds=round(k / 30, 4), contact_hand=hand, contact_point=lfu(at), reach_height_cm=round(float(at[2]), 1), wrist_at_contact=lfu(gp[k, h]))
        if "chair" in C: row["chair_seat_centre"] = dict(left=C["chair"][0], forward=C["chair"][1], height=46)
        elif C["boxes"] and C["who"] != "Elias" and C["boxes"][0] is clips.CHAIR[0]: row["chair_seat_centre"] = dict(left=0, forward=0, height=46)
        if "end_yaw" in C: row["turn_actor_at_end_degrees"] = -C["end_yaw"]          # Unreal's yaw runs the other way; 180 is the same both ways
        if C["name"].startswith("Read"):
            k = T - 1 if C["name"] == "ReadEnter" else 0; up, page = rig.P(*clips.BUP), rig.P(*clips.PAGE); row["book_in_right_hand"] = relative(r, gr[k], gp[k], rig.P(*clips.BOOK), np.stack([rig.X, up, np.cross(rig.X, up)], -1)); row["book_centre"] = list(clips.BOOK); row["book_axes"] = "x to his left along the lines, y up the page, z out of the page towards his face"
        row["grip_in_hand_bone"] = {s: held(r, gr, gp, s) for s in "lr"}; row["made_on"] = "own body" if r.own else "stand-in skeleton"
        os.makedirs(os.path.dirname(make.path("tracks", key, "json")), exist_ok=True)
        json.dump(dict(who=C["who"], name=C["name"], fps=30, frames=T - 1, loop=C["loop"], made_on=row["made_on"], bones=bones(r, lr, lp), check=[dict(frame=int(k), **{b: np.round(flip_p(gp[k, r.ix[b]]), 2).tolist() for b in ("pelvis", "head", "hand_l", "hand_r", "foot_l", "foot_r")}) for k in check]), open(make.path("tracks", key, "json"), "w"))
        table.append(row); os.makedirs(f"{make.OUT}/{C['who']}", exist_ok=True); todo.append(job(r, key, "final", gr, gp, f"{make.OUT}/{key}.fbx")); raw = make.path("raw", key)
        if C["kimodo"] and os.path.exists(raw): k = np.load(raw); todo.append(job(r, key, "raw", *r.fk(*soma.pose_from(r, dict(zip(finish.MAIN, k["R"][0])), k["P"][0])), make.path("raw", key, "fbx")))
    json.dump(dict(space="Points are [left, forward, up] in cm from the character's root on the floor. The contact point is the middle of the closing hand; contact is the frame the hand gets there.", fps=30, clips=table), open(make.OUT + "/clips.json", "w"), indent=1)
    if "--no-fbx" in sys.argv: return
    jobs = make.OUT + "/final/fbx_jobs.json"; json.dump(todo, open(jobs, "w")); env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    p = subprocess.run([os.path.expanduser("~/.local/bin/blender"), "-b", "--factory-startup", "--python", HERE + "/export_fbx.py", "--", jobs, make.OUT + "/source/body.fbx"], capture_output=True, text=True, env=env); print("\n".join(l for l in p.stdout.splitlines() if " read back " in l) or p.stdout[-2000:] + p.stderr[-2000:])
    for g, _ in todo: os.remove(g)


if __name__ == "__main__": run()
