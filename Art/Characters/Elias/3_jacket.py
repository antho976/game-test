"""His old army field jacket, worn open: body and sleeves are simulated over the shirt and trousers, then the collar,
pockets, shoulder straps, cuffs, zip and buttons are built on the cloth where it came to rest."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from tailor import *
CELL, BEND, LONG, STIFF, SLEEVE = (float(x) for x in os.environ.get("TR", "0.0075,20,1.10,24,.09").split(",")); TAG = os.environ.get("TAG", "")
RX, RV = .096, .100; HEM = .835
reset(); body, head, rigs = import_body(); solid = solid_body(body, head); tr, = load("trousers", "Trousers"); sh, = load("shirt", "Shirt")
t = dup(solid, "Jacket"); c, n = coords(t), normals(t); z = c[:, 2]; ax = np.abs(c[:, 0])
arm = smoothstep(.20, .27, ax)
off = np.interp(z, [.8, .95, 1.1, 1.3, 1.45, 1.55], [.034, .036, .036, .030, .018, .012]) * (1 - arm) + .027 * arm
set_coords(t, c + n * off[:, None]); voxel(t, CELL)
cut(t, (0, 0, 1.64), (0, 0, 1)); neck_hole(t, RX, RV); cut(t, (0, 0, HEM), (0, 0, -1)); sleeves(t, (.492, -.145, 1.093), (.60, -.70, -.40)); biggest(t)


def rim(o, w=.035):
    x, v, h = neck_space(coords(o)); return smoothstep(1 + w / .098, 1.03, np.hypot(x / RX, v / RV)) * (h > -.06)


def front(c, w): return smoothstep(w, w * .3, np.abs(c[:, 0])) * (c[:, 1] < -.02)


smooth(t, 40, .6, keep=1 - rim(t)); form = dressed_form(solid, tr, sh); [cut(form, (.515 * s, -.170, 1.072), (.60 * s, -.70, -.40), only=lambda p, s=s: p.x * s > .4) for s in (1, -1)]      # no hands, so the cuffs can slide
S = tree_of(form)
for _ in range(5): push_out(t, S, .0095); smooth(t, 3, .5, keep=1 - rim(t))
push_out(t, S, .0085)
# Open front: the edges hang a little apart, wider at the hem.
gap = lambda z: np.interp(z, [.83, 1.15, 1.40, 1.50], [.052, .042, .034, .030])
for s in (1, -1): cut(t, (.030 * s, 0, 1.50), (-s, 0, -.030 * s * 0 - .0), clear=False, only=lambda p: p.y < -.02 and abs(p.x) < .08)
bm = bmesh.new(); bm.from_mesh(t.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < -.02 and abs(f.calc_center_median().x) < .0299], context="FACES"); bm.to_mesh(t.data); bm.free(); biggest(t)
c = coords(t); z = c[:, 2]; k = smoothstep(.16, .03, np.abs(c[:, 0])) * (c[:, 1] < -.02); c[:, 0] += np.sign(c[:, 0]) * (gap(z) - .030) * k; set_coords(t, c); push_out(t, S, .0085); clean(t)
c = coords(t); z = c[:, 2]; ax = np.abs(c[:, 0]); print("jacket", len(c), c.min(0), c.max(0))
# Slack: sleeves cut long so they stack above the cuff and at the elbow, a little ease down the body.
P = np.array([[.185, .020, 1.487], [.365, .012, 1.252], [.508, -.163, 1.080]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
D = np.array([1.0, 0, 0]); a = np.column_stack([ax, c[:, 1], z]); ts = np.linspace(0, L[-1] + .03, 400)
Q = np.column_stack([np.interp(ts, np.r_[L, L[-1] + .05], np.r_[P[:, i], P[-1, i] + (P[2, i] - P[1, i]) / (L[2] - L[1]) * .05]) for i in range(3)])
i = np.array([np.argmin(((Q - p) ** 2).sum(1)) for p in a]); far = np.sqrt(((Q[i] - a) ** 2).sum(1)); on_arm = smoothstep(.215, .29, ax) * (ts[i] > .04) * (far < .11)
slack = on_arm * np.interp(ts[i], [0, .08, .16, .30, .44, .50], [0, .4, .8, 1, 1, 0]) + (1 - on_arm) * np.interp(z, [.83, .88, 1.0, 1.25, 1.42], [0, .25, .5, .4, 0])
# The sleeves start too long and the cuffs are pushed back up to the wrist, which stacks real folds along the arm.
ext = np.interp(ts[i], [.10, .22, .52], [0, .25, 1]) * SLEEVE * on_arm
tang = np.gradient(Q, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]; mv = tang[i] * ext[:, None]; mv[:, 0] *= np.sign(c[:, 0]); set_coords(t, c + mv)
cuff = smoothstep(L[-1] - .052, L[-1] - .030, ts[i]) * on_arm
shoulder = smoothstep(1.45, 1.50, z) * (ax < .20)
pin = np.maximum.reduce([rim(t, .03), cuff, .25 * shoulder, .10 * front(c, .07) * smoothstep(1.0, 1.4, z)])
simulate(t, [form], 90, pull=-mv, slack=slack, grow=LONG - 1, pin=pin, gap=.0035, mass=.5, stiff=STIFF, bend=BEND, quality=10, self_gap=0)
smooth(t, 1, .35); push_out(t, S, .004)
for nm, w in (("cuff", cuff), ("arm", on_arm), ("rim", rim(t, .02))): group(t, nm, w)
cut(t, (0, 0, .842), (0, 0, -1)); clean(t, .0008)
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/jacket{TAG}.blend")
show(f"{WORK}/shots/jk{TAG}", [(t, (.16, .17, .11)), (sh, (.33, .33, .33)), (tr, (.13, .13, .14)), (body, (.5, .35, .28)), (head, (.5, .35, .28))], target=(0, 0, 1.15), views=((.7, -2.6, 1.4), (-1.0, 2.4, 1.4)), samples=24, lens=58, size=(800, 900))
