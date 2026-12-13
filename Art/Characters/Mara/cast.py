"""Tailoring tools for home clothes, measured from the body's own bones. Built on Elias's tailor.py:
a garment starts as a loose shell round the body, gets more cloth than it has room for, and is dropped on with a cloth
simulation, so the folds are real. Set ELIAS_WORK to the working folder (fbx, b, shots, tex) of the person being dressed."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Elias"))
import tailor
from tailor import *


def mesh(name, v, f):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def outward(o, centre=None):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if centre is not None and ((coords(o) - centre) * normals(o)).sum() < 0: o.data.flip_normals()
    return o


class Person:
    """The body, head and skeleton, with the few measurements the clothes need."""
    def __init__(s):
        reset(); s.body, s.head, rigs = import_body(); s.rigs = rigs; s.rig = [r for r in rigs if "ring_01_l" in r.data.bones][0]; s.solid = solid_body(s.body, s.head)
        b = s.bone = lambda n: np.array(s.rig.matrix_world @ s.rig.data.bones[n].head_local)
        s.top = coords(s.head)[:, 2].max(); s.k = s.top / 1.85                # 1 for Elias
        s.arm = np.array([b("upperarm_l"), b("lowerarm_l"), b("hand_l")]); s.leg = np.array([b("thigh_l"), b("calf_l"), b("foot_l"), b("ball_l")])
        s.neck, s.pelvis, s.chest = b("neck_01"), b("pelvis"), b("spine_05")
        c = coords(s.solid); mid = c[(np.abs(c[:, 0]) < .012 * s.k) & (c[:, 2] > s.leg[1][2]) & (c[:, 2] < s.pelvis[2])]; s.crotch = mid[:, 2].min()
        tailor.NECK_C = s.neck_c = np.array([0, s.neck[1] - .012 * s.k, s.neck[2] + .022 * s.k])      # the collar line: round the neck, tipped forward
        print(f"PERSON top {s.top:.3f} neck {s.neck} crotch {s.crotch:.3f} pelvis {s.pelvis} arm {s.arm.round(3).tolist()} leg {s.leg.round(3).tolist()}", flush=True)

    def along_arm(s, c):
        """Distance along the arm from the shoulder, distance from the arm's line, and its direction, for points on either side."""
        a = c.copy(); a[:, 0] = np.abs(a[:, 0]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.arm, axis=0), axis=1))]; t = np.linspace(0, L[-1] * 1.25, 400)
        P = np.vstack([s.arm, s.arm[2] + (s.arm[2] - s.arm[1]) / (L[2] - L[1]) * L[-1] * .25]); Q = np.column_stack([np.interp(t, np.r_[L, L[-1] * 1.25], P[:, i]) for i in range(3)])
        i = np.concatenate([np.argmin(((Q[None] - a[j:j + 4000, None]) ** 2).sum(2), 1) for j in range(0, len(a), 4000)]); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; d = T[i].copy(); d[:, 0] *= np.sign(c[:, 0])
        return t[i], np.linalg.norm(a - Q[i], axis=1), d, L


def rim_of(o, rx, rv, w, low=.06):
    x, v, h = neck_space(coords(o)); return smoothstep(1 + w / rx, 1.03, np.hypot(x / rx, v / rv)) * (h > -low)


def even_loop(P, n):
    """A closed ring of points, evenly spaced."""
    P = np.vstack([P, P[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, d[-1], n, endpoint=False); return np.column_stack([np.interp(t, d, P[:, i]) for i in range(3)])


def open_loops(o):
    """Every open edge of a mesh as an ordered ring of vertex numbers, longest first."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); left = {e for e in bm.edges if e.is_boundary}; out = []
    while left:
        e = left.pop(); a, b = e.verts; ring = [a.index, b.index]
        while True:
            nx = [x for x in b.link_edges if x in left]
            if not nx: break
            e = nx[0]; left.discard(e); b = e.other_vert(b)
            if b.index == ring[0]: break
            ring.append(b.index)
        out.append(ring)
    bm.free(); return sorted(out, key=len, reverse=True)


def rib_band(name, ring, axis, width, thick, flare=0.0, n=120):
    """A knitted band sewn to an open edge: it starts inside the edge, rolls out to its full thickness and tucks back in.
    axis points from the garment out through the opening, flare widens (+) or narrows (-) the far end."""
    R = even_loop(ring, n)
    for _ in range(8): R = (np.roll(R, 1, 0) + 2 * R + np.roll(R, -1, 0)) / 4
    axis = np.asarray(axis, float); axis /= np.linalg.norm(axis); c = R.mean(0); rad = R - c; rad -= np.outer(rad @ axis, axis); rl = np.linalg.norm(rad, axis=1)[:, None]; rad /= rl
    prof = [(-.10, -.1), (-.02, .62), (.06, .95), (.30, 1.06), (.60, 1.06), (.88, 1.0), (.97, .72), (1.0, .30), (.97, -.10), (.80, -.30), (.45, -.34), (.05, -.34)]      # along (share of width), out (share of thickness)
    v = np.vstack([R + axis * (width * a) + rad * (thick * b + flare * max(a, 0) * rl) for a, b in prof]); M = len(prof)
    o = outward(mesh(name, v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(M - 1) for i in range(n)]))
    if ((coords(o)[3 * n:4 * n] - c) * normals(o)[3 * n:4 * n]).sum() < 0: o.data.flip_normals()
    o["ring"] = [M, n]; return o


def drape(p, o, keep, top, hem, fall=.16):
    """Lets the body of a garment hang: it spans hollows from side to side, and from its widest point it falls almost straight
    down instead of following what is underneath. keep is 0 where the shape must stay (arms, neck)."""
    c = coords(o); cy = p.chest[1] * .5 + p.pelvis[1] * .5; live = (keep > .5) & (c[:, 2] < top + .03 * p.k); H = np.arange(top + .03 * p.k, hem - .02, -.008 * p.k); A = np.linspace(-np.pi, np.pi, 73)[:-1]; th = np.arctan2(c[:, 0], -(c[:, 1] - cy)); r = np.hypot(c[:, 0], c[:, 1] - cy); G = np.zeros((len(H), 72))
    for i, h in enumerate(H):
        m = live & (np.abs(c[:, 2] - h) < .010 * p.k)
        if m.sum() < 30: G[i] = G[i - 1] if i else 0; continue
        a, q = th[m], r[m]; o_ = np.argsort(a); g = np.interp(A, a[o_], q[o_], period=2 * np.pi); P = np.column_stack([np.sin(A) * g, -np.cos(A) * g])
        for j in range(72):                              # the widest the outline reaches in each direction: a tight string round it
            d = np.array([np.sin(A[j]), -np.cos(A[j])]); s = np.cross(np.r_[d, 0], np.c_[P, np.zeros(72)])[:, 2]; u = P @ d; best = g[j]
            for k1 in range(1, 12):
                a1, a2 = (j + k1) % 72, (j - k1) % 72; den = s[a1] - s[a2]
                if abs(den) > 1e-9: w = -s[a2] / den; best = max(best, u[a2] + (u[a1] - u[a2]) * w) if 0 <= w <= 1 else best
            g[j] = best
        G[i] = g
    for i in range(1, len(H)): G[i] = np.maximum(G[i], G[i - 1] - fall * .008 * p.k * smoothstep(top, top - .10 * p.k, H[i]) - (1 - smoothstep(top, top - .10 * p.k, H[i])))
    G = np.array([np.convolve(np.pad(g, 3, "wrap"), np.ones(7) / 7, "valid") for g in G]); G[1:-1] = (G[:-2] + G[1:-1] + G[2:]) / 3
    fi = np.interp(-c[:, 2], -H, np.arange(len(H))); fj = (th + np.pi) / (2 * np.pi) * 72; i0, j0 = np.floor(fi).astype(int).clip(0, len(H) - 2), np.floor(fj).astype(int) % 72; a, b = fi - i0, fj - np.floor(fj); j1 = (j0 + 1) % 72
    R = (G[i0, j0] * (1 - a) + G[i0 + 1, j0] * a) * (1 - b) + (G[i0, j1] * (1 - a) + G[i0 + 1, j1] * a) * b; f = 1 + (np.maximum(R, r) / r.clip(1e-5) - 1) * keep * smoothstep(top + .03 * p.k, top - .02 * p.k, c[:, 2]); c[:, 0] *= f; c[:, 1] = cy + (c[:, 1] - cy) * f; set_coords(o, c)


def jumper(p, name, loose, neck, hem, cuff, sleeve_extra, slack=1.06, bend=6.0, cell=.0070, under=(), frames=80, mass=.35, stiff=14, body_slack=.6):
    """loose: ease (m) at hem, waist, chest, shoulder, arm. neck: (rx, rv). hem: height. cuff: share of the forearm where the sleeve
    ends. sleeve_extra: how much longer (m) the sleeve is than the arm it covers, which is what stacks into folds."""
    k = p.k; t = dup(p.solid, name); c, n = coords(t), normals(t); z = c[:, 2]; s_, far, d, L = p.along_arm(c); ax = np.abs(c[:, 0]); sh = p.arm[0]
    arm = smoothstep(sh[0] + .010 * k, sh[0] + .075 * k, ax) * (far < .12 * k)
    off = np.interp(z, [hem - .02, p.pelvis[2] + .06 * k, p.chest[2], p.neck[2] - .03 * k, p.neck[2] + .03 * k], list(loose[:4]) + [loose[3] * .7]) * (1 - arm) + loose[4] * arm
    set_coords(t, c + n * off[:, None]); voxel(t, cell * k)
    cut(t, p.neck_c + [0, 0, .09 * k], (0, 0, 1)); neck_hole(t, *neck); cut(t, (0, 0, hem), (0, 0, -1), only=lambda q: abs(q.x) < sh[0] + .03 * k or q.z < hem + .01)
    end = p.arm[1] + (p.arm[2] - p.arm[1]) * cuff; D = (p.arm[2] - p.arm[1]) / np.linalg.norm(p.arm[2] - p.arm[1]); far_x = (sh[0] + p.arm[1][0]) / 2
    for s in (1, -1): cut(t, end * [s, 1, 1], D * [s, 1, 1], only=lambda q, s=s: q.x * s > far_x)
    biggest(t); rim = lambda w: rim_of(t, *neck, w * k)
    smooth(t, 60, .6, keep=(1 - rim(.03)) * smoothstep(p.neck[2], p.chest[2] - .05 * k, coords(t)[:, 2])); smooth(t, 12, .6, keep=1 - rim(.03))      # hangs straight instead of following the body
    c = coords(t); s_, far, d, L = p.along_arm(c); drape(p, t, 1 - smoothstep(sh[0] - .015 * k, sh[0] + .030 * k, np.abs(c[:, 0])) * (far < .13 * k), p.chest[2] + .02 * k, hem); smooth(t, 10, .6, keep=1 - rim(.03))
    S = tree_of(p.solid, *under)
    for _ in range(5): push_out(t, S, .0080 * k); smooth(t, 2, .5, keep=1 - rim(.03))
    push_out(t, S, .0070 * k); clean(t, .0014 * k); c = coords(t); z = c[:, 2]; s_, far, d, L = p.along_arm(c); ax = np.abs(c[:, 0])
    on_arm = smoothstep(sh[0] + .02 * k, sh[0] + .085 * k, ax) * (s_ > .03 * k) * (far < .12 * k); stop = L[1] + (L[2] - L[1]) * cuff
    sl = on_arm * np.interp(s_ / stop, [0, .2, .4, .6, .9, 1], [0, .4, .8, 1, 1, .2]) + (1 - on_arm) * np.interp(z, [hem, hem + .03 * k, p.pelvis[2] + .08 * k, p.chest[2], p.neck[2] - .04 * k], [0, .5, 1, .5, 0]) * body_slack
    ext = np.interp(s_ / stop, [.25, .5, 1], [0, .25, 1]) * sleeve_extra * on_arm; mv = d * ext[:, None]; set_coords(t, c + mv)
    cuffw = smoothstep(stop - .035 * k, stop - .016 * k, s_) * on_arm; hemw = smoothstep(hem + .016 * k, hem + .004 * k, z) * (1 - on_arm); should = smoothstep(p.neck[2] - .06 * k, p.neck[2] - .02 * k, z) * (ax < sh[0])
    pin = np.maximum.reduce([rim(.02), cuffw, .30 * hemw, .18 * should]); form = dup(p.solid, "Form") if not under else dressed_form(p.solid, *under, size=.006 * k)
    simulate(t, [form], frames, pull=-mv, slack=sl, grow=slack - 1, pin=pin, gap=.0032 * k, mass=mass, stiff=stiff, bend=bend, quality=9, self_gap=0)
    bpy.data.objects.remove(form); smooth(t, 2, .4, keep=1 - rim(.01))
    for _ in range(4): push_out(t, S, .0040 * k); smooth(t, 1, .3, keep=1 - rim(.01))
    push_out(t, S, .0030 * k); t["hem"], t["stop"] = float(hem), float(stop)
    for nm, w in (("arm", on_arm), ("cuff", cuffw)): group(t, nm, w)
    return t


def jumper_bands(p, t, neck_w, hem_w, cuff_w, thick, hem_in=-.04, cuff_in=-.05, neck_in=-.10):
    """Ribbed collar, hem and cuffs knitted on to the open edges of a finished jumper."""
    c = coords(t); out = []
    for ring in open_loops(t):
        R = c[ring]; m = R.mean(0)
        if len(ring) < 20: continue
        if abs(m[0]) > p.arm[0][0]: s = np.sign(m[0]); D = (p.arm[2] - p.arm[1]) * [s, 1, 1]; out.append(rib_band("Cuff" + "LR"[int(s < 0)], R, D, cuff_w, thick, cuff_in, 72))
        elif m[2] > p.chest[2]: out.append(rib_band("Collar", R, NECK_N, neck_w, thick, neck_in, 112))
        else: out.append(rib_band("Hem", R, (0, 0, -1), hem_w, thick, hem_in, 176))
    print("BANDS", [o.name for o in out]); return out


def trousers(p, name, waist, hem, ease, long=1.06, bend=9.0, cell=.0075, hem_oval=None, frames=70, stiff=18, mass=.45, colliders=()):
    """Cut like real ones: each leg is one sheet from the inseam round to the inseam, and the halves meet along the rise.
    ease: cloth standing off the leg at hem, knee, thigh, hip, waist. hem_oval: half width and half depth of the hem."""
    k = p.k; hip, knee, foot, ball = p.leg; crotch = p.crotch - .012 * k; T = tree_of(p.solid)
    def arc(q, n, closed=False):
        if closed: q = np.vstack([q, q[:1]])
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = np.linspace(0, d[-1], n); return np.column_stack([np.interp(u, d, q[:, i]) for i in range(q.shape[1])])
    def hull(q):
        q = q[np.lexsort((q[:, 1], q[:, 0]))]
        def half(r):
            h = []
            for a in r:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (a[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (a[0] - h[-2][0]) <= 0: h.pop()
                h.append(a)
            return h
        a, c = half(q), half(q[::-1]); return np.array(a[:-1] + c[:-1])
    cell *= k; N = 2 * int(.50 * k / cell / 2); rows = np.linspace(hem, waist, int((waist - hem) / cell)); ez = lambda z: np.interp(z, [hem, knee[2], (knee[2] + crotch) / 2, crotch + .06 * k, waist], ease); sheet = []
    for z in rows:
        if z < crotch:
            zc = max(z, foot[2] + .06 * k); up = zc > knee[2]; w = (zc - knee[2]) / (hip[2] - knee[2]) if up else (zc - foot[2]) / (knee[2] - foot[2]); q = knee + (hip - knee) * w if up else foot + (knee - foot) * w; cx, cy = q[0], q[1]; P = []
            for a in np.linspace(0, 2 * np.pi, 120, endpoint=False):
                dr = (math.cos(a), math.sin(a), 0); h, *_ = T.ray_cast(Vector((cx, cy, zc)), Vector(dr))
                if h is not None: r = min(math.hypot(h.x - cx, h.y - cy), .15 * k); P.append((cx + dr[0] * r, cy + dr[1] * r))
            P = hull(np.array(P)); m = P.mean(0); q = P - m; P = m + q * (1 + ez(z) / np.linalg.norm(q, axis=1)[:, None]); P = arc(P, 400, True)[:-1]
            if hem_oval and z < knee[2] - .06 * k:
                u = smoothstep(knee[2] - .06 * k, hem + .05 * k, z); a = np.arctan2(P[:, 1] - m[1], P[:, 0] - m[0]); P = P * (1 - u) + np.column_stack([m[0] + hem_oval[0] * np.cos(a), m[1] + hem_oval[1] * np.sin(a)]) * u
            P[:, 0] = np.maximum(P[:, 0], .0040 * k); i = np.argmin(P[:, 0] * 4 + np.abs(P[:, 1] - m[1])); P = np.roll(P, -i, axis=0); P = np.vstack([P, P[:1]])
            if P[len(P) // 4, 1] > P[3 * len(P) // 4, 1]: P = P[::-1]
            P = arc(P, N + 1)
        else:
            pts = []
            for a in np.linspace(-np.pi / 2, np.pi / 2, 100):
                dr = (math.cos(a), math.sin(a), 0); h, *_ = T.ray_cast(Vector((dr[0] * .5, p.pelvis[1] + dr[1] * .5, z)), Vector((-dr[0], -dr[1], 0)), .5)
                if h is not None and abs(h.x) < .26 * k: pts.append([h.x, h.y])
            P = np.array(pts); P = hull(np.vstack([P, P * [-1, 1]])); m = np.array([0, P[:, 1].mean()]); q = P - m; P = m + q * (1 + ez(z) / np.linalg.norm(q, axis=1)[:, None]); P = arc(P, 600, True)[:-1]; P = P[P[:, 0] >= -1e-6]; P = P[np.argsort(np.arctan2(P[:, 1] - m[1], P[:, 0]))]
            dip = smoothstep(crotch + .13 * k, crotch, z); mid = hip[1] + .004 * k; yf = P[0, 1] * (1 - dip ** 2.2) + (mid - .004 * k) * dip ** 2.2; yb = P[-1, 1] * (1 - dip ** 2.2) + (mid + .004 * k) * dip ** 2.2
            P = np.vstack([[0, yf], [.02 * k * (1 + dip), yf * .55 + P[0, 1] * .45], P[6:-6], [.02 * k * (1 + dip), yb * .55 + P[-1, 1] * .45], [0, yb]]); P = arc(P, N + 1)
        sheet.append(np.column_stack([P, np.full(len(P), z)]))
    sheet = np.array(sheet)
    for _ in range(14):
        s = sheet.copy(); s[1:-1] = (sheet[:-2] + 2 * sheet[1:-1] + sheet[2:]) / 4; s[:, 1:-1] = (s[:, :-2] + 2 * s[:, 1:-1] + s[:, 2:]) / 4; up = rows >= crotch; s[up, 0, 0] = s[up, -1, 0] = 0; a = (s[~up, 0] + s[~up, -1]) / 2; s[~up, 0] = s[~up, -1] = a; sheet = s
    J, I = sheet.shape[:2]; verts, faces = [], []
    for sgn in (1, -1):
        o = len(verts); verts += [(sgn * q[0], q[1], q[2]) for r in sheet for q in r]
        for j in range(J - 1):
            for i in range(I - 1): q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q if sgn > 0 else q[::-1]; faces.append([o + a * I + c for a, c in q])
    t = mesh(name, verts, faces); bm = bmesh.new(); bm.from_mesh(t.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(t.data); bm.free()
    if (normals(t) * (coords(t) - [0, p.pelvis[1], 0]))[:, :2].sum() < 0: t.data.flip_normals()
    B = tree_of(p.solid, *colliders)
    for _ in range(4): push_out(t, B, .0070 * k); smooth(t, 2, .5, keep=((coords(t)[:, 2] > hem + .05 * k) & (coords(t)[:, 2] < waist - .03 * k)).astype(float))
    push_out(t, B, .0062 * k); c = coords(t); z = c[:, 2]
    slack = np.interp(z, [hem, hem + .05 * k, hem + .09 * k, knee[2] - .04 * k, knee[2] + .10 * k, crotch - .04 * k, crotch + .05 * k], [0, .3, 1, 1, .5, .25, 0]); seat = smoothstep(.115 * k, .05 * k, np.abs(c[:, 0])) * smoothstep(crotch - .05 * k, crotch, z)
    pin = np.maximum.reduce([smoothstep(waist - .05 * k, waist - .015 * k, z), .35 * smoothstep(knee[2] - .02 * k, crotch - .08 * k, z), .55 * smoothstep(hem + .020 * k, hem + .008 * k, z), .9 * seat])
    simulate(t, [p.solid, *colliders], frames, slack=slack, grow=long - 1, pin=pin, gap=.0036 * k, mass=mass, stiff=stiff, bend=bend, quality=9); smooth(t, 3, .5, keep=seat); smooth(t, 1, .35); push_out(t, B, .0028 * k); return t


def foot_shell(p, name, top, out, merge=.016, cell=.0030):
    """One smooth shape round the left foot with the toes merged, out metres off the skin and open at height top."""
    k = p.k; u = dup(p.solid, name); cut(u, (0, 0, top + .05 * k), (0, 0, 1)); cut(u, (0, 0, 0), (-1, 0, 0)); biggest(u)
    bm = bmesh.new(); bm.from_mesh(u.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(u.data); bm.free()
    set_coords(u, coords(u) + normals(u) * merge * k); voxel(u, cell * k); smooth(u, 14, .6); set_coords(u, coords(u) - normals(u) * (merge * k - out)); voxel(u, cell * k); smooth(u, 10, .5); S = tree_of(p.solid); push_out(u, S, out * .6); smooth(u, 3, .5); cut(u, (0, 0, top), (0, 0, 1)); biggest(u); clean(u, .0006 * k); return u


def house_shoe(p, sole=.010, out=.0062):
    """A soft felt slip-on for the left foot: upper, rolled rim and a thin rubber sole that follows its outline."""
    k = p.k; u = foot_shell(p, "ShoeUpper", .12 * k, out, merge=.014); c = coords(u); heel, toe = c[c[:, 2] < .03 * k, 1].max(), c[:, 1].min(); n = Vector((0, .42, 1)).normalized(); cut(u, (0, heel, .050 * k), n); biggest(u)
    for r in open_loops(u)[:1]: rim = rib_band("ShoeRim", coords(u)[r], n, .010 * k, .0026, -.02, 72)
    c = coords(u); q = c[c[:, 2] < .022 * k][:, :2]; m = (q.max(0) + q.min(0)) / 2; a = np.arctan2(q[:, 0] - m[0], q[:, 1] - m[1]); r = np.linalg.norm(q - m, axis=1); A = np.linspace(-np.pi, np.pi, 97)[:-1]; R = np.array([r[np.abs((a - t + np.pi) % (2 * np.pi) - np.pi) < .10].max() for t in A])
    for _ in range(6): R = (np.roll(R, 1) + 2 * R + np.roll(R, -1)) / 4
    prof = [(-.012, -sole), (-.0035, -sole), (-.0005, -sole * .75), (.0012, -sole * .3), (.0012, .002), (.0002, .0052), (-.006, .0060)]; M = len(A); v = [(m[0] + np.sin(t) * (rr + o), m[1] + np.cos(t) * (rr + o), z) for o, z in prof for t, rr in zip(A, R)]; v += [(m[0], m[1], -sole)]
    f = [(j * M + i, j * M + (i + 1) % M, (j + 1) * M + (i + 1) % M, (j + 1) * M + i) for j in range(len(prof) - 1) for i in range(M)] + [(i, (i + 1) % M, len(v) - 1) for i in range(M)]; s = outward(mesh("ShoeSole", v, f), np.array([m[0], m[1], 0])); return [u, rim, s]


def behind_ear(p, back=.026, down=.010):
    """Where to fix the chip: a point outside the head and the direction to the bone behind the right ear."""
    c = coords(p.head); z = p.neck[2] + (p.top - p.neck[2]) * .52; near = c[(c[:, 2] > z - .05 * p.k) & (c[:, 2] < z + .06 * p.k)]; ear = near[near[:, 0].argmin()]; at = ear + [.012, back * p.k, -down * p.k]; d = np.array([.88, -.47, 0]); print("EAR", ear.round(4)); return at - d * .12, d


def chip(p, where, look, size=(.0150, .0235), tilt=8.0, seg=10):
    """The civilian Cradle: one smooth bone-enamel rounded rectangle, thin, with a small light near its lower end.
    where, look: a point off the skin and the direction to it, behind the right ear."""
    H = tree_of(p.head); q, n, *_ = H.ray_cast(Vector(where), Vector(look).normalized()); assert q is not None
    near = [H.find_nearest(q + Vector(d) * .006)[1] for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0))]; n = (n + sum(near, Vector())).normalized(); print("CHIP at", tuple(round(a, 4) for a in q), "normal", tuple(round(a, 3) for a in n))
    up = Vector((0, 0, 1)); up = (up - n * up.dot(n)).normalized(); F = Matrix.Translation(q) @ Matrix((up.cross(n), up, n)).transposed().to_4x4() @ Matrix.Rotation(math.radians(tilt), 4, "Z"); w, h = size
    def slab(nm, w, h, lift, thick, r, crown, seg=seg, at=(0, 0, 0)):
        """Rounded rectangle with a soft crowned top and a rolled edge."""
        O = np.array([(cx, cy, math.cos(a), math.sin(a)) for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)) for a in (math.radians(a0 + 90 * j / seg) for j in range(seg + 1))])
        e = min(thick * .55, r * .6); prof = [(0, 0)] + [(e * (1 - math.cos(a)), thick - e + e * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)] + [(r * .70, thick + crown * .55), (r * .95, thick + crown * .85)]
        v = [(x + nx * (r - ins), y + ny * (r - ins), lift + z) for ins, z in prof for x, y, nx, ny in O]; M = len(O); v.append((0, 0, lift + thick + crown)); R = len(prof)
        f = [(j * M + i, j * M + (i + 1) % M, (j + 1) * M + (i + 1) % M, (j + 1) * M + i) for j in range(R - 1) for i in range(M)] + [((R - 1) * M + i, (R - 1) * M + (i + 1) % M, R * M) for i in range(M)]
        o = mesh(nm, v, f); o.data.transform(F @ Matrix.Translation(at)); return o
    return [slab("ChipGasket", w + .0016, h + .0016, -.0016, .0024, .0052, 0), slab("ChipShell", w, h, -.0002, .0030, .0046, .0005), slab("ChipLight", .0044, .0013, .0031, .0004, .00064, .0001, 5, (0, -h * .30, 0))]


def ring(p, width=.0032, thick=.0013):
    a, b = Vector(p.bone("ring_01_l")), Vector(p.bone("ring_02_l")); d = (b - a).normalized(); mid = a.lerp(b, .46); bt = tree_of(p.body); lim = .012 * p.k; w0 = d.orthogonal().normalized(); A = np.linspace(0, 2 * math.pi, 24, endpoint=False); r = []
    for t in A: h = bt.ray_cast(mid, Matrix.Rotation(t, 3, d) @ w0)[0]; r.append(min((h - mid).length, lim) if h is not None else .009 * p.k)
    r = np.minimum(r, np.median(r) * 1.15); h = width / 2; sec = [(0, -h), (thick * .65, -h * .9), (thick * .95, -h * .4), (thick, 0), (thick * .95, h * .4), (thick * .65, h * .9), (0, h)]; K = 40; v = []
    for t in np.linspace(0, 2 * math.pi, K, endpoint=False): w = Matrix.Rotation(t, 3, d) @ w0; rr = np.interp(t, np.r_[A, 2 * math.pi], np.r_[r, r[0]]) * .4 + r.mean() * .6; v += [tuple(mid + w * (rr - .0001 + o) + d * z) for o, z in sec]
    S = len(sec); o = outward(mesh("Ring", v, [(i * S + j, i * S + j + 1, ((i + 1) % K) * S + j + 1, ((i + 1) % K) * S + j) for i in range(K) for j in range(S - 1)]), np.array(mid)); print("RING radius", r.min().round(4), r.max().round(4)); return o


def save(name, drop=("Solid", "Form")):
    for o in [o for o in bpy.data.objects if o.name.split(".")[0] in drop]: bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/{name}.blend")
