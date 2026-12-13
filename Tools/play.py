"""Drives the game in the headless editor: real key presses, state readouts, screenshots, video."""
import base64, json, pathlib, threading, time
from mcp import Mcp

APP, CAP = "EditorToolset.EditorAppToolset", "SceneCaptureToolset.SceneCaptureToolset"
PY = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"
SHOTS = pathlib.Path(__file__).resolve().parent.parent / "Saved" / "Shots"
PRE = """import unreal, json
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
pc = unreal.GameplayStatics.get_player_controller(w, 0)
E = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Script/GameTest.GTEnemy"))
def near(x, y): return min(E, key=lambda e: (e.get_actor_location() - unreal.Vector(x, y, 94)).length())
"""


class Play:
    def __init__(self, level="/Game/Maps/Lvl_MechanicsTest"):
        self.m = Mcp()
        if self.tool(APP, "IsPIERunning").get("returnValue"): self.stop()
        self.tool("EditorToolset.LevelToolset", "LoadLevel", {"levelPath": level}, ok=True)
        self.tool(APP, "StartPIE", {"options": {"warmupSeconds": 3.2}})
        self.world = self.py("w.get_path_name()")

    def tool(self, toolset, name, args=None, ok=False):
        r = self.m.call(toolset, name, args)
        t = "".join(c.get("text", "") for c in r.get("content", []))
        if r.get("isError") and not ok: raise RuntimeError(f"{name}: {t[:900]}")
        self.images = [c for c in r.get("content", []) if c["type"] == "image"]
        try: return json.loads(t)
        except ValueError: return {"text": t}

    def py(self, code):
        v = self.tool(PY, "execute_python", {"script": {"content": PRE + code, "language": "Python"}}).get("returnValue")
        try: return json.loads(v)
        except (TypeError, ValueError): return v

    def key(self, keys, seconds=0.05):
        e = [{"key": {"keyName": k}, "value": {"x": 1, "y": 0, "z": 0}} for k in keys.split("+")]
        self.tool("InputToolset.InputToolset", "ApplyInput", {"request": {"entries": e, "durationSeconds": seconds, "world": {"refPath": self.world}}})

    def wait(self, seconds): time.sleep(seconds)

    def at(self, x, y, yaw, z=94, pitch=-4):
        self.py(f"p.set_actor_location_and_rotation(unreal.Vector({x},{y},{z}), unreal.Rotator(0,0,{yaw}), False, True); pc.set_control_rotation(unreal.Rotator(roll=0,pitch={pitch},yaw={yaw})); 0")

    def look(self, yaw, pitch=-4): self.py(f"pc.set_control_rotation(unreal.Rotator(roll=0,pitch={pitch},yaw={yaw})); 0")

    def hold(self, keys, seconds):
        """Holds keys in the background while other calls run. join() the result."""
        other = object.__new__(Play); other.m, other.world = Mcp(), self.world
        t = threading.Thread(target=other.key, args=(keys, seconds)); t.start(); return t

    def aim_at(self, x, y, z=110):
        """Turns the view so the crosshair is on a point. Run it while aiming."""
        for _ in range(2):
            self.py(f"c = pc.player_camera_manager.get_camera_location(); pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(c, unreal.Vector({x},{y},{z}))); 0")
            time.sleep(0.25)

    def me(self):
        return self.py("""l = p.get_actor_location()
g = lambda n: p.get_editor_property(n)
json.dumps(dict(x=round(l.x), y=round(l.y), z=round(l.z), yaw=round(p.get_actor_rotation().yaw), speed=round(p.get_velocity().length()), health=g("health"), strain=round(g("strain")), pistol=g("has_pistol"), loaded=g("loaded"), reserve=g("reserve"), melee=str(g("melee")), uses=g("melee_uses"), aiming=g("aiming"), vault=g("vaulting"), takedown=g("takedown"), crouched=p.get_editor_property("is_crouched"), hiding=p.is_hiding(), visible=round(p.get_visibility(), 2), noise=g("last_noise")))""")

    def enemies(self):
        return self.py("""json.dumps([dict(n=e.get_actor_label(), type=str(e.get_editor_property("type")).split(".")[-1][:8], aware=str(e.get_editor_property("awareness")).split(".")[-1].split(":")[0], notice=round(e.get_editor_property("notice"), 2), hp=e.get_editor_property("health"), dormant=e.get_editor_property("dormant"), x=round(e.get_actor_location().x), y=round(e.get_actor_location().y)) for e in E])""")

    def shot(self, name, size=1280):
        self.tool(CAP, "CaptureGameViewport", {"world": {"refPath": self.world}, "maxResolution": size})
        SHOTS.mkdir(parents=True, exist_ok=True)
        p = SHOTS / f"{name}.png"; p.write_bytes(base64.b64decode(self.images[0]["data"])); return str(p)

    def record(self):
        """Starts writing down, every frame, where the body and feet are. Ends with recorded()."""
        self.py("""
import builtins
builtins.gt_rec = []
def tick(dt, p=p, w=w):
    try:
        l = p.get_actor_location(); v = p.get_velocity(); m = p.mesh; a, b, h, k = [m.get_socket_location(n) for n in ("ball_l", "ball_r", "head", "pelvis")]
        builtins.gt_rec.append((unreal.GameplayStatics.get_time_seconds(w), l.x, l.y, l.z, v.x, v.y, a.x, a.y, a.z, b.x, b.y, b.z, h.z, k.z, p.get_actor_rotation().yaw))
    except Exception: pass
builtins.gt_cb = unreal.register_slate_post_tick_callback(tick); 0""")

    def recorded(self):
        names = "t x y z vx vy lx ly lz rx ry rz head pelvis yaw".split()
        rows = self.py("import builtins\nunreal.unregister_slate_post_tick_callback(builtins.gt_cb)\njson.dumps([[round(v, 3) for v in r] for r in builtins.gt_rec])")
        out, last = [], None
        for r in rows:
            if r[0] != last: out.append(dict(zip(names, r)))
            last = r[0]
        return out

    def stop(self): self.tool(APP, "StopPIE", ok=True)
