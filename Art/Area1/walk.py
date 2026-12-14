"""Walks the real body through the area along the enemies' own map of the ground, both ways, doors lifted away. Needs the headless editor.
  python3 Art/Area1/walk.py      says where he gets stuck, and which play points cannot be reached"""
import sys, time, os, json
ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../.."); sys.path.insert(0, ROOT + "/Tools")
from play import Play
WAYS = dict(loud=["P_Start", "P_Check1", "P_Shop", "P_Corridor", "P_Check2", "P_Yard2", "P_Check3", "P_Exit"], quiet=["P_Start", "P_Hide3", "P_Corridor", "P_Store", "P_Check2", "P_Yard3", "P_Check3", "P_Exit"])
g = Play("/Game/Maps/Lvl_Area1")
try:
    g.py("""for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Script/GameTest.GTDoor")): d.add_actor_world_offset(unreal.Vector(0, 0, 600), False, True)
for e in E: e.destroy_actor()
0"""); time.sleep(6)
    print("not reachable:", g.py("""
P = {str(a.tags[0]): a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.TargetPoint) if len(a.tags)}; s = P['P_Start'].get_actor_location(); bad = []
for n, a in P.items():
    q = unreal.NavigationSystemV1.find_path_to_location_synchronously(w, s, a.get_actor_location()); e = list(q.path_points) if q else []
    if n != 'P_Start' and (not e or (e[-1] - a.get_actor_location()).length() > 110): bad.append((n, round((e[-1] - a.get_actor_location()).length()) if e else None))
json.dumps(bad)"""))
    for name, stops in WAYS.items():
        g.py(f"""import builtins, math
P = {{str(a.tags[0]): a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.TargetPoint) if len(a.tags)}}; S = {stops!r}; builtins.way, builtins.n = [], 0
p.set_actor_location(P[S[0]].get_actor_location() + unreal.Vector(0, 0, 95), False, True)
for a, b in zip(S, S[1:]): builtins.way += [(v.x, v.y) for v in unreal.NavigationSystemV1.find_path_to_location_synchronously(w, P[a].get_actor_location(), P[b].get_actor_location()).path_points]
def tick(dt, p=p, pc=pc):
    b = builtins
    if b.n >= len(b.way): return
    l = p.get_actor_location(); x, y = b.way[b.n][0] - l.x, b.way[b.n][1] - l.y; r = math.hypot(x, y)
    if r < 28: b.n += 1; return
    p.add_movement_input(unreal.Vector(x / r, y / r, 0), 1.0, False); pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=math.degrees(math.atan2(y, x))))
builtins.cb = unreal.register_slate_post_tick_callback(tick); 0""")
        last, still, t0 = None, 0, time.time()
        while time.time() - t0 < 200:
            time.sleep(1); m = g.me(); n = g.py("import builtins\njson.dumps([builtins.n, len(builtins.way)])"); still = still + 1 if last and abs(m["x"] - last["x"]) + abs(m["y"] - last["y"]) < 8 else 0; last = m
            if n[0] >= n[1] or still > 4: break
        g.py("import builtins\nunreal.unregister_slate_post_tick_callback(builtins.cb); 0")
        print(name, "arrived" if n[0] >= n[1] else "STUCK", n, "at", m["x"] / 100, -m["y"] / 100, m["z"], round(time.time() - t0), "s"); g.shot("walk_" + name, 960)
finally: g.stop()
