"""Takes for a whole moment, told what happens and how it feels, with nothing pinned but what the move itself needs.
    fresh.py read                 the sentences as numbers (9 GB of memory for a few seconds)
    fresh.py take Name [tries]    raw takes -> Saved/AnimFbx/new/<Name>.pkl as [(R, P, down)]"""
import os, pickle, sys
import numpy as np
import rig, words, soma
OUT = rig.ROOT + "/Saved/AnimFbx/new"
S = dict(
    TalkA=dict(text="A person sits at a table and tells a funny story, leaning forward and gesturing with their right hand, then leans back and shrugs.", seconds=8, seed=101),
    TalkB=dict(text="A person sitting on a chair explains something to a friend, shifts in the seat, gestures with one hand and shakes their head.", seconds=8, seed=102),
    TalkC=dict(text="A tired person sits on a chair, leans forward with their forearms on a table, talks and gestures with the right hand, then leans back.", seconds=8, seed=103),
    ReachA=dict(text="A person steps forward, reaches out with the right hand, picks up a bottle from a table, and stands back up looking at it.", seconds=4, seed=111),
    ReachB=dict(text="A person standing in front of a table leans forward and picks up an object with their right hand, then brings it to their chest and looks at it.", seconds=4, seed=112),
    ReachC=dict(text="A person leans over and reaches far across a table with their right hand to grab something, then straightens up.", seconds=4, seed=113),
    # For the giant. He plays them 1.45 times slower, so they are told a little quicker than he should look.
    GWalkA=dict(text="A huge heavy monster walks forward with slow stomping steps, shoulders swaying from side to side, arms hanging low.", seconds=6, seed=201),
    GWalkB=dict(text="A person walks forward like a gorilla, hunched over, with wide heavy steps, swinging their arms.", seconds=6, seed=202),
    GSeeA=dict(text="A person stands hunched, hears something, turns their head, then leans forward and roars with both arms spread wide.", seconds=6, seed=211),
    GSeeB=dict(text="A person notices an enemy, straightens up, beats their chest with both fists and leans forward screaming.", seconds=6, seed=212),
    GSwingA=dict(text="A person winds up and swings their right arm in a wide horizontal hook, turning the whole body, and stumbles one step forward.", seconds=4, seed=221),
    GSwingB=dict(text="A person steps forward and sweeps their right arm from right to left in a wide backhand slap.", seconds=4, seed=222),
    GHurtA=dict(text="A person is hit hard in the chest, staggers two steps backward, bends over holding their stomach, then stands up again.", seconds=5, seed=231),
    GHurtB=dict(text="A person is stabbed in the side, flinches away from it, stumbles back and drops to one knee, breathing heavily.", seconds=5, seed=232),
)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "read": [words.meaning(c["text"]) for c in S.values()]; print("read"); sys.exit()
    r = rig.elias(); n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    for name in (S if sys.argv[2] == "all" else [sys.argv[2]]):
        c = S[name]; got = []
        for part in range(0, n, 4): got += words.act(r, c["text"], c["seconds"], tries=min(4, n - part), seed=c["seed"] + part, posture=.4)
        pickle.dump(got, open(f"{OUT}/{name}.pkl", "wb")); print(name, len(got), flush=True)
