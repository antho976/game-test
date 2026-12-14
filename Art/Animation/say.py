"""What each planned clip of clips.py is, said in a sentence for Kimodo. The plan still decides where hands, feet and seat are; the sentence decides how the body gets there.
keep: the seconds at which the whole planned pose has to be met (default: start, contact, end). Fewer is freer.
pin: hands that may wander more than the plan lets them. eyes: 0..1, how strictly the head looks where the plan says. turn: degrees the head may leave the plan, for clips where the game itself turns it to someone. mix: less than 1 stays closer to the plan. pick: the try to use, after looking at them (default: the best by the numbers)."""
SAY = {}


def say(key, text, keep=None, **more): SAY[key] = dict(text=text, keep=keep, **more)


# Picking up and putting down
say("Elias/PickFloor", "A person goes down on one knee, picks something up from the floor with their right hand, and stands back up.", [0, .6, 1.5])
say("Elias/PutFloor", "A person goes down on one knee, carefully puts something down on the floor with their right hand, and stands back up.", [0, .62, 1.5])
say("Elias/PickLow", "A person bends forward, picks something up from a low surface with their right hand, and straightens up.", [0, .5, 1.2])
say("Elias/PickTable", "A standing person reaches forward and picks something up from a table with their right hand.", [0, .33, .8])
say("Elias/PutTable", "A standing person reaches forward and puts something down on a table with their right hand.", [0, .4, .9])
say("Elias/PickHigh", "A person reaches up with their right hand and takes something from a high shelf.", [0, .43, 1.0])
say("Elias/PutHigh", "A person reaches up with their right hand and puts something on a high shelf.", [0, .48, 1.1])
# Reading
say("Elias/ReadEnter", "A standing person lifts a book with both hands and opens it to read.", [0, .9])
say("Elias/ReadLoop", "A person stands and reads a book held in both hands, shifts their weight from one leg to the other, tilts their head and leans a little closer.", [0, 8], eyes=0.75)
say("Elias/ReadExit", "A standing person closes a book and lowers their arms.", [0, .8])
# At the window
say("Elias/WindowTurn", "A person standing still looks over their left shoulder, then slowly turns around to the left and stands still.", [0, 1.05, 2.3])
say("Elias/WindowNecklace", "A person stands still, raises their right hand to their chest, holds a necklace and looks down, thinking.", [0, 1.5, 4])
# Sitting
say("Elias/Sit", "A person looks behind them, sits down on a chair and puts their hands on their thighs.", [0, 1.05, 1.8])
say("Elias/SitIdle", "A tired person sits on a chair with their hands on their thighs, looks to one side, looks to the other side, rolls their shoulders and sighs.", [0, 6])
say("Elias/LocketSit", "A tired person sits bent forward, looks at a small object in their hands for a long time, then holds it to their chest.", [0, 4.3, 7], eyes=0.6)
say("Elias/WakeSit", "A tired person sits with their elbows on their knees, looks up at someone standing to their left, then looks down again.", [0, 2.8, 5], eyes=0.8)
# The lever
say("Elias/LeverPull", "A person reaches up, grabs a heavy lever with both hands and pulls it down with their whole body weight.", [0, .85, 1.22, 1.5, 2.4], mix=.6, tries=20)
# Dinner
for who in ("Elias", "Mara", "Lily"):
    say(who + "/DinnerListen", "A person sits at a table with their forearms on it, turns their head from one person to another, nods and shifts in their seat.", [0, 6], turn=14)
    say(who + "/DinnerEat", "A person sitting at a table eats soup with a spoon in their right hand, leaning forward to the spoon.", [0, 1.9, 5.2], turn=14)
    say(who + "/DinnerTalk", "A person sitting at a table explains something to someone across the table, raises their right hand and waves it while talking, tilts their head and shrugs.", [0, 3.6], pin=dict(l=[(0, 1), (.7, 1), (1.1, .4), (2.5, 1)], r=[(0, 1), (.5, .1), (2.7, .1), (3.3, 1)]), tries=24, turn=14)
say("Lily/PassBook", "A person sitting at a table picks up a book from beside their chair and hands it to the person across the table.", [0, .7, 1.5, 3.0], eyes=0.4)
say("Elias/TakeBook", "A person sitting at a table reaches out, takes a book that is handed to them and looks at it.", [0, .8, 2.2], eyes=0.5)
say("Elias/LookBook", "A person sits at a table with an open book in both hands, leans closer, tilts their head to look at it and leans back again.", [0, 6], eyes=0.75)
# The knife: his own arm against him
say("Elias/KnifeTake", "A person sitting at a table grabs their own right wrist with their left hand, startled, and fights to hold it back.", [0, .35, 1.3])
say("Elias/KnifeFight", "A sitting person struggles hard, holding back their own right arm with their left hand, shaking with effort.", [0, 2.4], eyes=.7)
say("Elias/KnifeDrop", "A sitting person suddenly relaxes, lowers both arms onto the table, exhausted, and looks up.", [0, 1.6])
# Maria at the stove and at the table
say("Mara/CookLoop", "A person stands at a stove stirring a pot, sways from one leg to the other, leans closer to look into the pot, then leans back.", [0, 2, 3.4, 5.6, 8], eyes=0.5)
say("Mara/CookGlance", "A person stirring a pot at a stove looks back over their left shoulder and talks to someone, then looks at the pot again.", [0, 1.5, 3.4])
say("Mara/CookKnock", "A person at a stove taps a spoon on the edge of a pot with their right hand.", [0, 1.8], eyes=0.7)
say("Mara/PutPanDown", "A standing person lifts a heavy pan with their left hand and sets it down on the counter to their left.", [0, 1.1, 2.0])
say("Mara/TableTalk", "A person sits at a table and talks with both hands, gesturing, telling a story.", [0, 6], pin=dict(l=[(0, 1), (1.35, 1), (1.7, .3), (4.1, .3), (4.6, 1), (5.6, 1)], r=[(0, 1), (.3, 1), (.7, .3), (5.0, .3), (5.6, 1)]))
say("Mara/Rise", "A person sitting on a chair stands up slowly and very straight, without using their hands, staring ahead.", [0, 1.1, 2.4], eyes=1)
# Lily at the table
say("Lily/TableDraw", "A person sits at a table bent over a sheet of paper and draws, tilts their head, sits back to look at the drawing, then bends over it again.", [0, 8], eyes=0.6)
say("Lily/TableLookUp", "A person drawing at a table looks up to their left at someone standing, smiles and talks, then goes back to drawing.", [0, 1.2, 2.6])
say("Lily/UnderTablePoint", "A person sitting at a table leans far out to their left and points at the floor with their left hand, then sits up again.", [0, 1.7, 3.2])
say("Lily/LaughThenFear", "A person sitting at a table laughs out loud, rocking forward and back with laughter, suddenly stops, then slowly leans back, scared.", [0, 1.75, 2.35, 4.0], tries=24)
# Mara/TableFreeze is not here: it is meant to look like nobody is moving her.
