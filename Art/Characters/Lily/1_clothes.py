"""Lily's clothes: a loose old sweatshirt she paints in, faded jeans and thick wool socks. No chip: she never wanted one.
Uses Mara's tailoring tools. Writes b/clothes.blend."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Mara"))
from cast import *
p = Person(); k = p.k
sock = foot_shell(p, "Sock", .20 * k, .0034, merge=.014)
if not os.environ.get("QUICK"):
    tr = trousers(p, "Trousers", p.pelvis[2] + .075 * k, .050 * k, (.020, .013, .010, .009, .006), long=1.05, bend=12, hem_oval=(.060 * k, .074 * k)); save("trousers", ("Form",))
else: tr, = load("trousers", "Trousers")
ju = jumper(p, "Jumper", (.024, .028, .022, .011, .018), (.070 * k, .074 * k), p.pelvis[2] - .060 * k, .74, .060, slack=1.16, bend=3.0, under=(tr,), mass=.30, stiff=11, body_slack=1.0)
bands = jumper_bands(p, ju, .020 * k, .052 * k, .050 * k, .0030, hem_in=-.06, cuff_in=-.24, neck_in=-.16)
for b in bands:                                          # the hem rests on the jeans instead of sinking into them
    if b.name.startswith("Hem"):
        for _ in range(6): push_out(b, tree_of(tr), .0050 * k); smooth(b, 1, .3)
        push_out(b, tree_of(tr), .0035 * k)
save("clothes", ("Form",)); skin = (.5, .35, .28); oat = (.42, .37, .29)
pal = [(ju, oat), (tr, (.07, .10, .16)), (p.body, skin), (p.head, skin), (sock, (.34, .10, .045))] + [(b, oat) for b in bands]
show(f"{WORK}/shots/cl", pal, target=(0, 0, .95 * k), views=((.8, -3.4, 1.3), (-1.1, 3.2, 1.3)), samples=20, lens=60, size=(700, 1150))
show(f"{WORK}/shots/cu", pal, target=(0, 0, 1.28 * k), views=((.7, -2.0, 1.5), (2.0, -.2, 1.5)), samples=24, lens=75, size=(900, 900))
