"""Turns Lily's sculpted clothes into the game mesh, with the same script as Mara's."""
import importlib.util as iu, os
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Mara", "2_game.py"); s = iu.spec_from_file_location("game", path); m = iu.module_from_spec(s)
m.WHO = "Lily"; s.loader.exec_module(m)
