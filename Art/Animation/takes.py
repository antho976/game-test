"""What each acted move is told. Run it, look at the sheet, keep one try in acted.py.
    ~/tools/kimodo/venv-gpu/bin/python Art/Animation/takes.py Name [Name ...]
Short moves are played slower (slow=) and hurried afterwards: the model has no feeling for half a second."""
import os, pickle, sys, time
import numpy as np
import acting, clips, make, rig, soma
from clips import CLIPS

IDLE = "idle"                                  # the pose he stands in


def seat(d): return clips.merge(clips.hold({k: v for k, v in d.items() if v is not None}), dict(look_w=[(0, 1)]))
def bare(d): return seat({k: v for k, v in d.items() if not k.startswith(("hand", "fing", "palm", "pole", "fist"))})
def old(key): return dict(CLIPS[key]["plan"])


def slowed(plan, k): return {c: [(v[0] * k, *v[1:]) for v in keys] if isinstance(keys, list) else keys for c, keys in plan.items()}


T = {
 "Elias/LocketSit": dict(plan=seat(clips.SIT), text="A man sits on the edge of a bed and looks down at a small locket that he holds in both hands in front of his stomach, strokes it with his thumb, closes it, and then holds it against his chest with one hand.", seconds=7, seat=True, every=3.5, posture=.3),
 "Elias/WindowNecklace": dict(plan=seat(clips.WIN), text="A man stands still looking ahead, slowly lifts his right hand to the middle of his chest and holds a pendant that hangs from his neck, then bows his head to look at it.", seconds=4, poses={0: "WindowStand"}, every=4),
 "Elias/LeverPull": dict(plan=old("Elias/LeverPull"), text="A man grabs the end of a tall heavy lever in front of him with both hands and pulls it down towards himself with all his weight, then holds it down.", seconds=2.8, poses={0: IDLE}, feet=False, hands=dict(r=[.85, 1.6], l=[.85, 1.6])),
 "Elias/WakeSit": dict(plan=seat(clips.SIT), text="A man sits on the edge of a bed with his elbows on his knees and his head down, breathes heavily after a nightmare, rubs his face with one hand, then looks up to his left at someone standing there.", seconds=6, seat=True, every=3, posture=.3),
 "Elias/PackBag": dict(plan={}, text="A man goes down on one knee, holds a backpack on the floor open with his left hand and pushes a bottle down into it with his right hand, then stands up again.", seconds=3.2, poses={0: IDLE, 3.2: IDLE}, feet=False),
 "Elias/TakeMap": dict(plan={}, text="A man reaches up with both hands, tears a big sheet of paper off the wall in front of him and folds it together in front of his chest.", seconds=3.4, poses={0: IDLE}, feet=False),
 "Elias/TrenchShout": dict(plan={}, text="A soldier under fire stands half crouched, looks back over his shoulder, shouts and swings his left arm forward again and again to send the others past him.", seconds=4.5, poses={0: IDLE}, feet=False),
 "Elias/GateRadio": dict(plan={}, text="A soldier stands in a doorway, presses the radio on his chest with his right hand and talks into it urgently, leans forward to look outside, then listens.", seconds=8, poses={0: IDLE}, feet=False),
 "Elias/GateAfter": dict(plan={}, text="A man takes one slow step back from a door, stands still and stares at it, shocked, breathing hard, his arms hanging down.", seconds=6, poses={0: IDLE}, feet=False),
 "Elias/KBriggsPoint": dict(plan={}, text="An angry soldier turns to his left, points outside with his left arm and shouts at someone, then throws his arm up.", seconds=3.6, poses={0: IDLE}, feet=False),
 "Elias/KPoundA": dict(plan={}, text="A desperate man stands close to a locked door and pounds on it hard with both fists above his head, shouting, again and again.", seconds=6, feet=False),
 "Elias/KPoundB": dict(plan={}, text="A man hammers against a wall in front of him with his right fist, then pushes against it with his shoulder and both hands, panicking.", seconds=6, feet=False),
 "Elias/KLimp": dict(plan={}, text="A wounded man hurries forward, limping badly on his right leg and holding his stomach with his left arm.", seconds=6, feet=False),
}


def pick(name, slow, at, text):
    c = CLIPS["Elias/" + name]; s = c["length"] * slow; T["Elias/" + name] = dict(plan=slowed(dict(c["plan"]), slow), text=text, seconds=s, poses={0: IDLE, s: IDLE}, feet=[0, s], hands=dict(r=[at * slow]))


pick("PickFloor", 1.5, .60, "A man bends his knees, reaches down and picks up a small thing from the floor in front of him with his right hand, then stands up again.")
pick("PutFloor", 1.5, .62, "A man bends his knees and carefully puts a small thing down on the floor in front of him with his right hand, then stands up again.")
pick("PickLow", 1.5, .50, "A man leans down and picks up a bottle from a low stool in front of him with his right hand, then stands upright again.")
pick("PickTable", 1.6, .33, "A standing man reaches forward and picks up a bottle from a table with his right hand, then stands upright again.")
pick("PutTable", 1.6, .40, "A standing man reaches forward and puts a bottle down on a table with his right hand, then lets his arm hang down again.")
pick("PickHigh", 1.6, .43, "A man reaches up with his right hand and takes a can down from a shelf above his head.")
pick("PutHigh", 1.6, .48, "A man reaches up with his right hand and puts a can on a shelf above his head, then lowers his arm.")

WHO = dict(Elias="man", Mara="woman", Lily="young woman")
for who, B in (("Elias", clips.ET), ("Mara", clips.MT), ("Lily", clips.LT)):
    a = WHO[who]; T[who + "/DinnerListen"] = dict(plan=bare(B), text=f"A {a} sits at a dinner table in a relaxed way, both forearms resting on the table, a spoon in the right hand, listens to someone and nods a little.", seconds=6, seat=True, every=3, posture=.3)
    T[who + "/DinnerEat"] = dict(plan=old(who + "/DinnerEat"), text=f"A {a} sits at a table, eats a spoon of soup from a bowl with the right hand, then puts the hand back on the table.", seconds=5.2, seat=True, every=2.6, posture=.3, poses={0: "DinnerListen", 5.2: "DinnerListen"})
    T[who + "/DinnerTalk"] = dict(plan=old(who + "/DinnerTalk"), text=f"A {a} sits at a dinner table and says something to the others, moving the right hand a little while talking, then rests it on the table again.", seconds=3.6, seat=True, every=1.8, posture=.3, poses={0: "DinnerListen", 3.6: "DinnerListen"})


T["Mara/CookLoop"] = dict(plan=old("Mara/CookLoop"), text="A woman stands at a stove and slowly stirs a pot in front of her with a spoon in her right hand, her left hand resting on the edge of the counter, shifts her weight a little.", seconds=8, every=8, hands=dict(r=[0, 4, 8], l=[0, 4, 8]))
T["Mara/Rise"] = dict(plan=old("Mara/Rise"), text="A woman sits at a table, pushes herself up with both hands on the table top and slowly stands up from the chair, staring straight ahead.", seconds=2.8, poses={0: "DinnerListen"}, every=2.8, hands=dict(r=[.6], l=[.6]))


T["Elias/WindowTurn"] = dict(plan=old("Elias/WindowTurn"), text="A tired man standing at a window slowly turns around over his left shoulder to face the room behind him, taking two small steps, and stands still.", seconds=2.6, poses={0: "KWindow", 2.6: "idle turned 180"}, feet=[0, 2.6])


def run(key):
    a = dict(T[key]); who, name = key.split("/"); r = make.rig_of(who); r.who = who; t = time.time(); S = []
    if a.get("poses"): a["poses"] = {x: r.idle if p == IDLE else make.target(r, p) for x, p in a["poses"].items()}
    got, _ = acting.play(r, a.pop("plan"), a.pop("text"), a.pop("seconds"), tries=10, **a)
    for k, (R, Q) in enumerate(got): lr, lp = soma.pose_from(r, R, Q); S.append((k, r.fk(lr, lp)))
    os.makedirs(acting.OUT, exist_ok=True); pickle.dump(got, open(f"{acting.OUT}/{who}_{name}.pkl", "wb")); print(key, round(time.time() - t), "s", acting.look_at(f"{who}_{name}", r, S, n=7, size=150), flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:]: run(a if "/" in a else "Elias/" + a)
