"""Skins the real body onto poses and asks sheet.py for a picture."""
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); BODY = os.environ.get("ANIM_BODY", HERE + "/../../Saved/AnimFbx/source/mesh.npz"); _m = {}


def body():
    if not _m:
        m = np.load(BODY); keep = m["f"][: , :]; _m.update(v=m["v"], f=keep, w=m["w"], b=m["b"])
    return _m


def skin(rig, gr, gp, scale=1.0, source=None):
    """gr [N,J,3,3], gp [N,J,3] -> verts [N,V,3]"""
    m = body(); src = source or rig; ids = np.vectorize(lambda n: src.ix[n.lower()])(m["b"]); R0, P0 = src.rest[0][0], src.rest[1][0]; out = np.zeros((len(gr), len(m["v"]), 3)); tgt = np.vectorize(lambda n: rig.ix[n.lower()])(m["b"])
    for k in range(8):
        i, j, w = ids[:, k], tgt[:, k], m["w"][:, k:k + 1]
        loc = np.einsum("vji,vj->vi", R0[i], m["v"] - P0[i]) * scale
        out += w * (np.einsum("nvij,vj->nvi", gr[:, j], loc) + gp[:, j])
    return out


def sheet(out, verts, labels, boxes=(), dots=None, views=(-35, -90), step=1.15, tall=195, px=230, mid=(0, -15, 0)):
    job = out + ".npz"; n = len(verts); dots = np.full((n, 1, 3), np.nan) if dots is None else np.asarray(dots, float).reshape(n, -1, 3)
    np.savez(job, verts=verts.astype(np.float32), faces=body()["f"], boxes=np.array(boxes, float).reshape(-1, 6), dots=dots, views=np.array(views, float), step=step, tall=tall, px=px, mid=np.array(mid, float))
    r = subprocess.run([os.path.expanduser("~/.local/bin/blender"), "-b", "--factory-startup", "--python", HERE + "/sheet.py", "--", job, out], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")})
    assert os.path.exists(out), r.stdout[-1500:] + r.stderr[-1500:]; os.remove(job)
    im = Image.open(out).convert("RGB"); d = ImageDraw.Draw(im)
    for k, l in enumerate(labels): d.text((int((k + .03) * step * px), 4), str(l), fill=(255, 255, 255))
    im.save(out)
