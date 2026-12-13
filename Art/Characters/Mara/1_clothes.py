"""Mara's clothes: a rust wool jumper with the sleeves pushed up for cooking, soft dark trousers, socks, felt house shoes,
her wedding ring and a civilian Cradle chip. Writes b/clothes.blend."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cast import *
p = Person(); k = p.k
sock = foot_shell(p, "Sock", .20 * k, .0022, merge=.012); shoe = house_shoe(p)
if not os.environ.get("QUICK"):
    tr = trousers(p, "Trousers", p.pelvis[2] + .075 * k, .046 * k, (.030, .020, .016, .010, .006), long=1.03, bend=7, hem_oval=(.072 * k, .088 * k)); save("trousers", ("Form",))
else: tr, = load("trousers", "Trousers")
ju = jumper(p, "Jumper", (.018, .020, .016, .010, .019), (.070 * k, .075 * k), p.pelvis[2] - .070 * k, .46, .045, slack=1.14, bend=1.8, under=(tr,), mass=.32, stiff=9, body_slack=1.0)
bands = jumper_bands(p, ju, .019 * k, .055 * k, .042 * k, .0036, hem_in=-.035, cuff_in=-.04, neck_in=-.13)
for b in bands:                                          # the hem rests on the trousers instead of sinking into them
    if b.name.startswith('Hem'):
        for _ in range(6): push_out(b, tree_of(tr), .0050 * k); smooth(b, 1, .3)
        push_out(b, tree_of(tr), .0035 * k)
hard = chip(p, *behind_ear(p, down=.034)) + [ring(p)]; save("clothes", ("Form",))
skin = (.5, .35, .28); rust = (.34, .10, .045); pal = [(ju, rust), (tr, (.06, .062, .07)), (p.body, skin), (p.head, skin), (sock, (.3, .3, .28)), (shoe[0], (.16, .15, .13)), (shoe[1], (.10, .09, .08)), (shoe[2], (.04, .04, .04)), (hard[0], (.05, .05, .05)), (hard[1], (.78, .74, .64)), (hard[2], (.1, .8, .9)), (hard[3], (.7, .5, .2))] + [(b, rust) for b in bands]
show(f"{WORK}/shots/cl", pal, target=(0, 0, .95 * k), views=((.8, -3.4, 1.3), (-1.1, 3.2, 1.3)), samples=20, lens=60, size=(700, 1150))
show(f"{WORK}/shots/cu", pal, target=(0, 0, 1.28 * k), views=((.7, -2.0, 1.5), (2.0, -.2, 1.5)), samples=24, lens=75, size=(900, 900))
show(f"{WORK}/shots/ch", pal, target=(-.06, .03, p.neck[2] + .10), views=((-.9, .42, p.neck[2] + .16),), samples=32, lens=85, size=(900, 700))
show(f"{WORK}/shots/sh", pal, target=(.13, -.05, .05), views=((.75, -.8, .45), (.6, .75, .35)), samples=24, lens=85, size=(900, 700))
