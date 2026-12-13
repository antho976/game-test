"""Reads animation curves and reference skeletons straight out of editor-saved .uasset files, so nothing here needs an
open Unreal editor. Values are Unreal's: centimetres, parent space, quaternions x y z w."""
import struct
import numpy as np


def names(d):
    best = []
    for s in range(400, 2500):
        p, out = s, []
        while p + 4 < len(d):
            n = struct.unpack_from("<i", d, p)[0]
            if not 1 < n < 300 or p + 4 + n > len(d) or d[p + 3 + n] != 0: break
            out.append(d[p + 4:p + 3 + n].decode("latin1")); p += 8 + n
        if len(out) > len(best): best = out
        if len(out) > 100: break
    return best


def quat(roll, pitch, yaw):
    """FRotator.Quaternion(), degrees to x y z w."""
    r, p, y = [np.radians(np.asarray(a, float)) / 2 for a in (roll, pitch, yaw)]
    sr, cr, sp, cp, sy, cy = np.sin(r), np.cos(r), np.sin(p), np.cos(p), np.sin(y), np.cos(y)
    return np.stack([cr * sp * sy - sr * cp * cy, -cr * sp * cy - sr * cp * sy, cr * cp * sy - sr * sp * cy, cr * cp * cy + sr * sp * sy], -1)


def tracks(path):
    """{bone: (positions [T,3], quaternions [T,4])}"""
    d = open(path, "rb").read(); table = names(d); bones = {i: n[:-8] for i, n in enumerate(table) if n.endswith("_CONTROL")}
    found, p, sig = [], 0, b"\x04\x04\x04\0\0\0"            # a float channel: both extrapolation modes, then the size of a key time
    while (p := d.find(sig, p)) >= 0:
        n = struct.unpack_from("<i", d, p + 6)[0]; q = p + 10 + 4 * max(n, 0)
        if 0 <= n < 20000 and q + 8 < len(d) and struct.unpack_from("<ii", d, q) == (28, n):
            v = np.array([struct.unpack_from("<f", d, q + 8 + 28 * i)[0] for i in range(n)]); e = q + 8 + 28 * n
            found.append((v if n else np.array(struct.unpack_from("<f", d, e)), e + 16)); p = e
        else: p += 1
    assert found and len(found) % 9 == 0, f"{path}: {len(found)} channels"
    length, out = max(len(v) for v, _ in found), {}
    for k in range(0, len(found), 9):
        ch = [np.full(length, v[0]) if len(v) == 1 else v for v, _ in found[k:k + 9]]; q = found[k + 8][1]      # the bone's name follows its nine channels
        bone = next(bones[i] for r in range(q, q + 60) if (i := struct.unpack_from("<i", d, r)[0]) in bones and d[r + 4:r + 8] == b"\0\0\0\0")
        out[bone] = (np.stack(ch[:3], -1), quat(*ch[3:6]))
    return out


def reference(path):
    """The reference skeleton of a USkeleton or USkeletalMesh: [(name, parent index, position, quaternion)]"""
    d = open(path, "rb").read(); table = names(d); root = table.index("root")
    for q in range(0, len(d) - 60):
        if struct.unpack_from("<iii", d, q) != (root, 0, -1): continue
        count = struct.unpack_from("<i", d, q - 4)[0]
        if not 20 < count < 2000: continue
        p, info = q, []
        for _ in range(count):
            i, _n, parent, ln = struct.unpack_from("<iiii", d, p); info.append((table[i], parent)); p += 16 + ln
        m = struct.unpack_from("<i", d, p)[0]
        if m != count: continue
        return [(n, par, np.array(struct.unpack_from("<3d", d, p + 4 + 80 * i + 32)), np.array(struct.unpack_from("<4d", d, p + 4 + 80 * i))) for i, (n, par) in enumerate(info)]
    raise ValueError("no reference skeleton in " + path)
