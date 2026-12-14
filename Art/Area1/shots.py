"""Pictures of the area from the running headless editor, at full size:  python3 Art/Area1/shots.py street shop ...   -> Saved/Area1Shots/ue_<name>.png
x,y,z,yaw,pitch,fov in metres and degrees, yaw as on a map (0 east, 90 north)."""
import sys, os, subprocess, time
VIEWS = dict(start=(-1.6, -1.2, 1.75, 3, 1, 75), street=(12, -5.6, 1.7, 12, 2, 75), cross=(20.4, 2.4, 1.6, -90, 6, 75), front=(14.2, 3.5, 1.7, -48, 4, 75), east=(27.5, -1.4, 1.65, 180, 2, 75), puddle=(17.5, .2, .55, 20, -6, 60),
    shop=(20.6, -8.6, 1.75, -100, -4, 80), shopback=(26.9, -15.9, 1.75, 140, -5, 80), till=(20.4, -13.0, 1.6, -62, -12, 60), shelf=(17.0, -12.2, 1.55, 18, -8, 60), counter=(16.6, -15.9, 1.65, 10, -3, 75),
    corridor=(13.9, -17.9, 1.7, 0, -2, 80), corridor2=(26.8, -17.9, 1.7, 180, -2, 80), store=(15.0, -19.6, 1.7, -62, -6, 80), staff=(23.8, -19.8, 1.7, -138, -8, 80), lobby=(26.2, -19.0, 1.7, -92, -2, 80),
    alley=(11.7, -8.2, 1.7, -90, 2, 75), alleyback=(11.7, -24.2, 1.7, 90, 2, 75), yard=(26.6, -26.2, 1.75, -122, 2, 85), yard2=(13.4, -44.4, 1.7, 52, 4, 85), gallery=(10.9, -27.8, 1.65, -88, 0, 80), dock=(22.6, -31.0, 1.7, -42, 2, 75), yardmid=(19.8, -28.2, 1.7, -86, 4, 80),
    passage=(18.5, -46.4, 1.7, -90, 0, 75), plaza=(18.5, -58.4, 1.75, -90, 4, 80), plazawide=(13.2, -60.2, 1.75, -62, 6, 85), metro=(18.5, -62.6, .9, -90, -14, 80), above=(20, 4, 26, -70, -42, 80))
ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../.."); OUT = ROOT + "/Saved/Area1Shots/"
sys.path.insert(0, ROOT + "/Tools")
from play import Play
import play
from pathlib import Path
play.SHOTS = Path(OUT)
CAM = """
x, y, z, yaw, pitch, fov = %r
c = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Script/GameTest.GTWeather"))[0]       # any actor that may move serves as the eye, and the rain follows the eye anyway
if pc.get_view_target() != c: p.set_actor_hidden_in_game(True); pc.set_view_target_with_blend(c)
c.set_actor_location_and_rotation(unreal.Vector(x * 100, -y * 100, z * 100), unreal.Rotator(roll=0, pitch=pitch, yaw=-yaw), False, True); unreal.SystemLibrary.execute_console_command(w, f"fov {fov}")
0"""
g = Play("/Game/Maps/Lvl_Area1")
try:
    for c in os.environ.get("CMD", "").split(";"):
        if c: g.py(f"unreal.SystemLibrary.execute_console_command(w, {c!r}); 0")
    for n in sys.argv[1:] or VIEWS:
        g.py(CAM % (VIEWS[n],)); time.sleep(float(os.environ.get("SETTLE", 3))); f = OUT + f"ue_{n}.png"
        if os.path.exists(f): os.remove(f)
        g.py(f"unreal.SystemLibrary.execute_console_command(w, 'HighResShot 1920x1080 filename={f}'); 0")
        for _ in range(80):
            time.sleep(.25)
            if os.path.exists(f) and os.path.getsize(f) > 1000: break
        print(n if os.path.exists(f) else "no picture: " + n)
finally: g.stop()
