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
)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "read": [words.meaning(c["text"]) for c in S.values()]; print("read"); sys.exit()
    r = rig.elias(); n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    for name in (S if sys.argv[2] == "all" else [sys.argv[2]]):
        c = S[name]; got = []
        for part in range(0, n, 4): got += words.act(r, c["text"], c["seconds"], tries=min(4, n - part), seed=c["seed"] + part, posture=.4)
        pickle.dump(got, open(f"{OUT}/{name}.pkl", "wb")); print(name, len(got), flush=True)
