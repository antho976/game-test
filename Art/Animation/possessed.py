"""How the possessed move, in sentences.   ~/tools/kimodo/venv-gpu/bin/python Art/Animation/possessed.py [name ...] [--fresh | --export | --sheet]
Made the same way as wordclips.py (read words.py first), on Elias's skeleton. Names in the game start with P.
Reading a new sentence takes 9 GB of memory for a few seconds: run --read through Tools/engine-slot.sh first. The rest needs no turn, only a free card."""
import os, sys
import numpy as np
import words, wordclips, rig

between = wordclips.between


def still(text, seconds=8, **more):
    """Stands or looks about without going anywhere, cut to a loop afterwards."""
    return dict(text=text, seconds=seconds, tries=12, rests=True, **more)


CLIPS = {
    # Waiting. Nobody stands like this by themselves.
    "Hang": still("A person stands completely still with their arms hanging limp, shoulders dropped and head tilted to one side, swaying very slightly.", 9, posture=.2, seed=31),
    "Bowed": still("A person stands still, bent slightly forward, head hanging down, arms dangling loosely, breathing slowly.", 9, posture=.1, seed=32),
    "Twitch": still("A person stands still with stiff arms, then their head jerks suddenly to the side and slowly turns back.", 8, posture=.4, seed=33),
    # Going to look.
    "Drag": dict(text="A person walks forward slowly and stiffly, arms hanging still, dragging one foot, body leaning to one side.", seconds=9, path=110., posture=.3, tries=24, seed=34),
    "Stalk": dict(text="A person walks forward slowly with stiff legs, upper body completely still, arms not swinging, head pushed forward.", seconds=8, path=130., posture=.3, tries=24, seed=35),
    # Coming for him.
    "Rush": dict(text="A person runs forward fast and off balance, leaning far forward, arms hanging loose and flailing.", seconds=3.4, path=400., posture=.1, tries=32, seed=36),
    "RushReach": dict(text="A person runs forward fast with both arms stretched out in front to grab someone.", seconds=3.4, path=400., posture=.3, tries=24, seed=37),
    # Noticing him.
    "Notice": between("A person standing still suddenly snaps their head up, straightens their back and stares ahead.", 1.6, posture=.4, seed=38),
    # At him.
    "Grab": between("A person lunges forward with both arms and grabs someone violently by the throat.", 1.7, posture=.3, seed=39),
    "Claw": between("A person steps forward and swings their right arm down hard, striking someone, then swings the left arm.", 1.9, posture=.3, seed=40),
    # Hit, and still standing.
    "HitChest": between("A person is hit hard in the chest, their upper body is thrown back, they stagger two steps backwards and stay on their feet.", 1.7, posture=.4, seed=41),
    "HitLeft": between("A person is shot in the left shoulder, their left side twists back violently, they stumble and stay on their feet.", 1.6, posture=.4, seed=42),
    "HitRight": between("A person is shot in the right shoulder, their right side twists back violently, they stumble and stay on their feet.", 1.6, posture=.4, seed=43),
    "HitLeg": between("A person is shot in the leg, the leg buckles, they drop onto one knee and struggle back up.", 2.4, posture=.4, seed=44),
    "HitBack": between("A person is hit hard from behind, they are thrown forward, stumble two steps forward and catch themselves.", 1.7, posture=.4, seed=45),
    # Going down. The game lets the body fall by itself for the last part.
    "DieBack": between("A person is shot in the chest and falls backwards flat onto their back, lying still.", 2.4, posture=.3, seed=46),
    "DieKnees": between("A person is shot in the stomach, drops to their knees and then collapses forward onto their face, lying still.", 3.2, posture=.3, seed=47),
    "DieDrop": between("A person suddenly goes limp and collapses straight down to the ground, legs folding under them.", 2.2, posture=.3, seed=48),
    "DieForward": between("A person running is shot from behind and falls forward flat onto their face, lying still.", 2.2, posture=.3, seed=49),
}

# Name in the game -> (clip, try, loops). Picked by look.
LOOPS = {"PHang": ("PHang", 6, True), "PBowed": ("PBowed", 4, True), "PTwitch": ("PTwitch", 1, True), "PDrag": ("PDrag", 7, True), "PStalk": ("PStalk", 5, True), "PRush": ("PRush", 6, True), "PRushReach": ("PRushReach", 7, True)}
# Name -> (try, first frame, last frame). Of the 16 for the left shoulder only 4 and 6 drive the left one back. A hit starts at the picture where it lands, a strike where the body starts to go.
MOVES = {"PNotice": (7, 8, 46), "PGrab": (3, 12, 50), "PClaw": (14, 6, 52), "PHitChest": (12, 5, 48), "PHitLeft": (6, 2, 46), "PHitRight": (2, 2, 46), "PHitLeg": (9, 3, 56), "PHitBack": (5, 1, 48),
         "PDieBack": (2, 7, 66), "PDieKnees": (1, 2, 80), "PDieDrop": (6, 1, 58), "PDieForward": (3, 8, 62)}


def hand_over(r):
    """The kept tries as bone tracks for Tools/Characters/import_anims.py. In the moves the root goes along under the hips, so that the game can carry the body there and stop it at a wall."""
    import export as ex, json
    from scipy.ndimage import gaussian_filter1d
    words.export(r, LOOPS); root, hips = r.ix["root"], r.ix["pelvis"]
    for name, (n, first, last) in MOVES.items():
        d = np.load(f"{words.OUT}/{name}_{n}.npz"); lr, lp = d["lr"][first:last + 1].copy(), d["lp"][first:last + 1].copy(); gr, gp = r.fk(lr, lp); T = len(lr)
        way = gaussian_filter1d(gp[:, hips], 2, axis=0, mode="nearest"); way -= way[0]; way[:, 2] = 0
        lp[:, root] += way; lp[:, hips] -= np.einsum("tji,tj->ti", gr[:, root], way); now = r.fk(lr, lp)[1]; assert np.abs(now[:, hips] - gp[:, hips]).max() < .01, name
        check = [dict(frame=k, **{b: np.round(rig.flip_p(now[k, r.ix[b]]), 2).tolist() for b in ("pelvis", "head", "hand_l", "hand_r", "foot_l", "foot_r")}) for k in (0, (T - 1) // 2, T - 1)]
        json.dump(dict(who="Elias", name=name, fps=words.FPS, frames=T - 1, loop=False, made_on="own body", carries=True, bones=ex.bones(r, lr, lp), check=check), open(f"{rig.ROOT}/Saved/AnimFbx/tracks/Elias/{name}.json", "w"))
        print(name, n, round((T - 1) / words.FPS, 2), "s, goes", way[-1].round().tolist())


def make(r, name, c):
    spec = c(r) if callable(c) else dict(c); rests = spec.pop("rests", False)
    for n, (R, P, down) in enumerate(words.act(r, **spec)):
        lr, lp = words.plant(r, R, P, down); words.save("P" + name, n, lr, lp, down); j = words.judge(r, lr, lp, down)
        if spec.get("path") or rests:
            q = words.loop(r, lr, lp, spec.get("path", 0.), **(dict(short=120, long=230) if rests else {}))
            np.savez_compressed(f"{words.OUT}/P{name}_{n}_loop.npz", lr=q[0], lp=q[1], down=down[q[3][0]:q[3][1] + 1]); j.update(join_cm=q[2], frames=q[3], faces_off=words.facing(r, q[0], q[1]))
        print(name, n, j, flush=True)


def sheet(r, name, shown=8):
    """Every try of a clip, one row each."""
    import look
    from PIL import Image
    tries = [n for n in range(40) if os.path.exists(f"{words.OUT}/P{name}_{n}.npz")]; loops = os.path.exists(f"{words.OUT}/P{name}_0_loop.npz")
    for part in range(0, len(tries), 8):
        Gr, Gp, tags = [], [], []
        for n in tries[part:part + 8]:
            d = np.load(f"{words.OUT}/P{name}_{n}{'_loop' if loops else ''}.npz"); gr, gp = r.fk(d["lr"], d["lp"])
            for f in np.linspace(0, len(gr) - 1, shown).round().astype(int): Gr.append(gr[f]); Gp.append(gp[f]); tags.append(f"{n}: {f / words.FPS:.1f}s")
        out = f"{rig.ROOT}/Saved/AnimFbx/sheets/P{name}_{part // 8}.png"; os.makedirs(os.path.dirname(out), exist_ok=True)
        look.sheet(out, look.skin(r, np.array(Gr), np.array(Gp), 1.0, r), tags, views=(-50,), px=170)
        # One long strip comes out; each try gets its own line.
        strip = Image.open(out); w = strip.width * shown // len(tags); page = Image.new("RGB", (w, strip.height * (len(tags) // shown)))
        for k in range(len(tags) // shown): page.paste(strip.crop((k * w, 0, (k + 1) * w, strip.height)), (0, k * strip.height))
        page.save(out); print(out, flush=True)


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")]; r = rig.elias()
    if "--export" in sys.argv: hand_over(r); sys.exit()
    if "--read" in sys.argv: [words.meaning((c(r) if callable(c) else c)["text"]) for c in CLIPS.values()]; sys.exit()
    for name, c in CLIPS.items():
        if want and name not in want: continue
        if "--sheet" in sys.argv: sheet(r, name); continue
        if "--fresh" in sys.argv or not os.path.exists(f"{words.OUT}/P{name}_0.npz"): make(r, name, c)
