"""Plain crew-neck shirt, worn untucked over the trousers."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from tailor import *
reset(); body, head, rigs = import_body(); solid = solid_body(body, head); tr, = load("trousers", "Trousers")
def rim(o, w=.035):
    x, v, h = neck_space(coords(o)); return smoothstep(1 + w / .084, 1.03, np.hypot(x / .082, v / .086)) * (h > -.06)


t = dup(solid, "Shirt"); c, n = coords(t), normals(t); z = c[:, 2]
arm = smoothstep(.21, .27, np.abs(c[:, 0]))
off = np.interp(z, [.8, .95, 1.1, 1.3, 1.45, 1.55], [.020, .020, .020, .013, .007, .005]) * (1 - arm) + .013 * arm
set_coords(t, c + n * off[:, None]); voxel(t, 0.007)
cut(t, (0, 0, 1.62), (0, 0, 1)); neck_hole(t, .082, .086); cut(t, (0, 0, .905), (0, 0, -1))
sleeves(t, (.335, .012, 1.29), (.608, -.03, -.79))
biggest(t); smooth(t, 30, .6, keep=1 - rim(t)); smooth(t, 3, .5, keep=1 - rim(t))
S = tree_of(solid, tr)
for _ in range(4): push_out(t, S, .0070); smooth(t, 2, .5, keep=1 - rim(t))
push_out(t, S, .0062)
clean(t); c = coords(t); z = c[:, 2]
slack = np.interp(z, [.8, 1.0, 1.1, 1.3, 1.45], [.3, 1, 1, .5, 0])
pin = np.maximum(rim(t, .03), .12 * smoothstep(1.38, 1.46, z))
simulate(t, [solid, tr], 60, slack=slack, grow=.05, pin=pin, gap=.003, mass=.2, stiff=12, bend=2.5, quality=9, self_gap=.002)
smooth(t, 1, .3); push_out(t, S, .0025)
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/shirt.blend")
show(f"{WORK}/shots/sh", [(t, (.33, .33, .33)), (tr, (.13, .13, .14)), (body, (.5, .35, .28)), (head, (.5, .35, .28))], target=(0, 0, 1.1), views=((.7, -2.6, 1.4), (-1.0, 2.4, 1.4)), samples=24, lens=60, size=(800, 1000))
