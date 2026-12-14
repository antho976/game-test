"""The sounds of the first playable area: the pistol, what bullets hit, the possessed and picking things up.
Works like effects.py, with its own list:  python3 Tools/Voice/area1_effects.py [names | --finish]   Import:  Tools/import-home.sh sounds"""
import concurrent.futures, sys
from effects import RAW, finish, make

# name: (takes, seconds, loop, peak, what it is)
SOUNDS = {
    # The pistol. Loud and short, with the street answering.
    "GunShot": (4, 2.0, 0, .98, "A single 9mm pistol shot outdoors in an empty city street at night, very loud sharp crack with a heavy low punch, then a short echo off concrete buildings. One shot only. No music, no voices."),
    "GunTail": (2, 4.0, 0, .5, "The echo of a single gunshot rolling away between tall empty buildings at night, only the distant rumbling tail, no initial crack. No music."),
    "GunDry": (2, .6, 0, .5, "The dry click of an empty pistol, hammer falls on nothing, very close up. One click only."),
    "GunRaise": (3, .7, 0, .35, "A pistol is drawn and raised quickly: soft cloth movement and a small metal rattle, very close up. No voices."),
    "MagOut": (2, .7, 0, .55, "A pistol magazine is released and slides out, metal click and slide, very close up."),
    "MagIn": (2, .7, 0, .6, "A loaded pistol magazine is pushed firmly into the grip, solid metal click, very close up."),
    "MagFall": (2, 1.2, 0, .45, "An empty metal pistol magazine drops on a concrete floor and clatters once."),
    "GunSlide": (2, .7, 0, .6, "A pistol slide is pulled back and snaps forward, sharp metal clack, very close up."),
    "Casing": (5, 1.2, 0, .4, "One small brass 9mm shell casing falls on concrete, bright tinkling bounce, two or three bounces, close up, dry."),
    # What a round hits.
    "HitStone": (4, 1.0, 0, .7, "A single bullet hits a concrete wall close by, sharp dry crack, small stones and dust falling. No gunshot sound."),
    "HitMetal": (4, 1.2, 0, .7, "A single bullet hits a thick steel car body, hard metallic punch with a short ring. No gunshot sound."),
    "HitWood": (3, .9, 0, .65, "A single bullet hits a wooden board, dry splintering thud. No gunshot sound."),
    "HitEarth": (3, .8, 0, .55, "A single bullet hits wet soil, dull wet thump, a little dirt falling. No gunshot sound."),
    "HitBody": (5, .8, 0, .75, "A single bullet hits a person in a thick jacket, dull heavy wet thud, very close up. No gunshot sound, no voice."),
    "HitHead": (2, .9, 0, .8, "A single heavy blow cracks bone, short wet crunch, close up. No voice, no gunshot."),
    "Blow": (4, .8, 0, .75, "A steel pipe hits a person in a thick coat hard, dull heavy thump, close up. No voice."),
    "Stab": (3, .7, 0, .55, "A knife goes quickly into thick cloth and body, short wet stab, close up. No voice."),
    "BodyFall": (4, 1.5, 0, .75, "A heavy adult body collapses limp on a concrete floor: knees, then torso, cloth and dull weight. No voice."),
    "PipeBreak": (1, 1.2, 0, .6, "A rusty steel pipe snaps on impact and the broken end clatters on concrete."),
    # The possessed. Quiet. They use the lungs and throats of other people, and not well.
    "PBreath": (4, 5.0, 0, .35, "A person standing still breathes wrong: slow rattling breath in through the mouth, a long pause, then a thin shaky breath out. Very close up, quiet. No words, no music."),
    "PClick": (5, 1.2, 0, .4, "Dry neck and jaw joints crack slowly as a stiff head turns, a few small bone clicks, very close up and quiet."),
    "PNotice": (4, 1.6, 0, .7, "A sudden sharp gasp of breath sucked in by a person who then goes completely silent, with a faint electronic chirp under it. Close up, frightening. No words."),
    "PRush": (4, 2.5, 0, .75, "A person running at you breathes out in hard broken gasps, throat rattling, no scream, no words, close up. Horror."),
    "PStrike": (4, 1.2, 0, .8, "A person lunges and forces all the air out of their lungs in one hoarse strained grunt, throat tight, close up. Horror, no words."),
    "PHurt": (4, 1.0, 0, .65, "Air is knocked out of a person's chest by a hit, short choked exhale, no scream, no words, close up."),
    "PDie": (4, 2.5, 0, .6, "A person's last long rattling breath leaves them, then silence, with a tiny electronic tone that slides down and cuts off. Close up, quiet. No words."),
    "PDrag": (5, 1.0, 0, .4, "One shoe is dragged slowly over gritty concrete, one single slow scrape, close up, dry."),
    "PStep": (6, .7, 0, .45, "One single heavy flat running footstep of a shoe on wet gritty asphalt, close up, dry."),
    "Hive": (2, 2.5, 0, .5, "A low electric pulse passes through many small speakers at once, deep short hum with a thin high whine, unsettling. No melody, no voices."),
    # Him.
    "HurtHim": (4, 1.0, 0, .7, "A middle aged man takes a hard hit to the body, short pained grunt through his teeth, close up. No words."),
    "Heart": (1, 6.0, 1, .5, "Slow heavy heartbeat heard from inside the body, deep and dull, steady. No music."),
    "TakeAmmo": (3, .9, 0, .5, "A hand picks up a small cardboard box of pistol cartridges, loose metal rounds rattle softly, close up."),
    "TakeMetal": (3, .8, 0, .5, "A hand picks up a short steel pipe from concrete, brief scrape and ring, close up."),
    "Bandage": (2, 2.5, 0, .55, "A first aid kit is opened, cloth bandage is torn and pulled tight around an arm, quick, close up. No voice."),
    "ShutterUp": (1, 5.0, 0, .85, "A rusty metal roller shutter is forced up by hand, loud rattling and squealing metal slats, echo in a narrow concrete passage. No voices."),
    "ShutterDrop": (1, 2.0, 0, .85, "A heavy metal roller shutter drops and slams on concrete, loud rattling crash with echo."),
    "GateBar": (2, 1.5, 0, .65, "A heavy steel bar is lifted off a metal gate and the gate creaks open, outdoors at night."),
}

if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a[0] != "-"]
    jobs = [(n, i, s, l, t) for n, (k, s, l, p, t) in SOUNDS.items() for i in range(k) if (n in want) or (not want and not (RAW / f"{n}_{i}.mp3").exists())]
    if "--finish" not in sys.argv:
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            for r in pool.map(make, jobs):
                if r: print(r)
    for n, (k, s, l, p, t) in SOUNDS.items():
        for i in range(k):
            if (RAW / f"{n}_{i}.mp3").exists(): print(finish(n, i, k, l, p))
