"""Bakes Mara's folds, contact shadows and seam lines with the same script as Elias's."""
import importlib.util as iu, os
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Elias", "6_bake.py"); s = iu.spec_from_file_location("bake", path); m = iu.module_from_spec(s)
m.SETS = {"Jumper": (4096, ["Jumper_high"]), "Trousers": (2048, ["Trousers_high"]), "Feet": (2048, ["ShoeUpper_high", "Sock_high"]), "Hardware": (512, [])}; s.loader.exec_module(m)
