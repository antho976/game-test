"""Pictures of hands on the gun without the engine: scene() renders meshes from any side and puts the pictures on one sheet."""
import os, subprocess, tempfile
import numpy as np, rig
from PIL import Image, ImageDraw
# a gun of another folder: gun_scene.D = ..., gun_scene.P_ = None
D = rig.ROOT + "/Saved/AnimFbx/gun"; GREY = dict(frame=(.03, .03, .034, .5, 0, 1), slide=(.10, .105, .115, .35, .9, 1), mag=(.08, .08, .085, .4, .7, 1), trigger=(.5, .5, .5, .3, 1, 1), hammer=(.4, .4, .4, .3, 1, 1), bolt=(.4, .4, .42, .3, 1, 1), blade=(.5, .5, .52, .25, 1, 1), grip=(.09, .055, .035, .7, 0, 1), wood=(.13, .062, .028, .5, 0, 1), skin=(.52, .33, .25, .5, 0, 1), left=(.42, .30, .24, .5, 0, 1), cloth=(.12, .10, .075, .85, 0, 1), brass=(.6, .4, .13, .3, 1, 1))
P_ = None
def parts():
    global P_
    if P_ is None: z = np.load(D + "/parts.npz"); P_ = {n: (z[n + "/v"].astype(float), z[n + "/f"]) for n in [k[:-2] for k in z.files if k.endswith("/v")]}
    return P_
def scene(meshes, cams, out, frames=(0,), size=(480, 360), light=((30, 40, 50), (-40, -50, 30), (0, 0, 0)), samples=12, cols=None, names=None):
    """meshes: [(v, f, colour name)], cams: [(eye, look, angle)]."""
    tmp = tempfile.mkdtemp(dir=rig.ROOT + "/Saved/AnimFbx/gun"); d = dict(cams=np.array([[*e, *l, a] for e, l, a in cams], float), frames=np.array(frames), size=np.array(size), light=np.array(light, float))
    for k, (v, f, c) in enumerate(meshes): d |= {f"m{k}_v": np.asarray(v), f"m{k}_f": np.asarray(f), f"m{k}_c": np.array(GREY[c], float)}
    np.savez(tmp + "/s.npz", **d); env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}; q = subprocess.run([os.path.expanduser("~/.local/bin/blender"), "-b", "--factory-startup", "-P", rig.HERE + "/gun_look.py", "--", tmp + "/s.npz", tmp + "/p", str(samples)], capture_output=True, text=True, env=env); n = len(cams) * len(frames); pics = [f"{tmp}/p{k:04d}.png" for k in range(n)]
    if not all(map(os.path.exists, pics)): raise RuntimeError(q.stdout[-1500:] + q.stderr[-1500:])
    ims = [Image.open(p).convert("RGB") for p in pics]
    if out:
        cols = cols or min(n, 4); S = Image.new("RGB", (cols * size[0], -(-n // cols) * size[1]))
        for k, im in enumerate(ims): ImageDraw.Draw(im).text((6, 4), names[k] if names else str(k), fill=(255, 255, 0)); S.paste(im, (k % cols * size[0], k // cols * size[1]))
        S.save(out)
    for p in pics: os.remove(p)
    os.remove(tmp + "/s.npz"); os.rmdir(tmp); return ims
def gun(move=None, mag=True): return [(v + np.array((move or {}).get(n, (0, 0, 0)), float), f, n) for n, (v, f) in parts().items() if mag or n != "mag"]
AROUND = [((-4, 38, 6), (0, 0, 0), 32), ((-4, -38, 6), (0, 0, 0), 32), ((-34, 10, 18), (0, 0, 0), 32), ((34, 12, 4), (0, 0, 0), 32)]
