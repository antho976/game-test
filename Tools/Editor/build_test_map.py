# Builds /Game/Maps/Lvl_MechanicsTest from nothing. Run through Tools/build-map.sh, which also saves the navmesh.
# A hub with four doors: stealth (+X), combat (+Y), movement (-Y), chase (-X).
import unreal

MAP = "/Game/Maps/Lvl_MechanicsTest"
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
lib = unreal.EditorAssetLibrary
V, R = unreal.Vector, lambda yaw=0, pitch=0, roll=0: unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
CUBE = lib.load_asset("/Engine/BasicShapes/Cube")
mat = lambda n: lib.load_asset("/Game/Weapons/Models/MI_GT_" + n)
GT = lambda n: unreal.load_class(None, "/Script/GameTest." + n)
WALL_H = 320

if lib.does_asset_exist(MAP):
    levels.load_level(MAP)
    for a in actors.get_all_level_actors():
        if not isinstance(a, (unreal.WorldSettings, unreal.Brush)) or isinstance(a, unreal.Volume): actors.destroy_actor(a)
else:
    levels.new_level(MAP)


def spawn(cls, at, rot=None, label=None, folder=None, **props):
    a = actors.spawn_actor_from_class(cls, at, rot or R())
    if label: a.set_actor_label(label)
    if folder: a.set_folder_path(folder)
    for k, v in props.items(): a.set_editor_property(k, v)
    return a


def block(x1, y1, z1, x2, y2, z2, m="GreyWall", folder="Geometry", label="Block"):
    a = spawn(unreal.StaticMeshActor, V((x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2), None, label, folder)
    a.static_mesh_component.set_static_mesh(CUBE)
    a.static_mesh_component.set_material(0, mat(m))
    a.set_actor_scale3d(V(abs(x2 - x1) / 100, abs(y2 - y1) / 100, abs(z2 - z1) / 100))
    return a


def wall(axis, at, a, b, gaps=(), h=WALL_H):
    """A wall along x or y with 160-wide doorways centred on gaps."""
    def seg(s, e, z1=0, z2=h):
        if e - s < 1: return
        if axis == "x": block(s, at - 10, z1, e, at + 10, z2, label="Wall")
        else: block(at - 10, s, z1, at + 10, e, z2, label="Wall")
    s = a
    for g in sorted(gaps):
        seg(s, g - 80); seg(g - 80, g + 80, 260, h); s = g + 80
    seg(s, b)


def door(x, y, axis, hold=0.0, label="Door"):
    d = spawn(GT("GTDoor"), V(x, y, 129), None, label, "Doors", hold_seconds=hold)
    d.mesh.set_material(0, mat("Door"))
    d.set_actor_scale3d(V(1.58, 0.12, 2.58) if axis == "x" else V(0.12, 1.58, 2.58))


def sign(text, x, y, z, yaw, size=44, color=(150, 235, 150)):
    t = spawn(unreal.TextRenderActor, V(x, y, z), R(yaw), "Sign", "Signs")
    c = t.text_render
    c.set_text(text); c.set_world_size(size); c.set_text_render_color(unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    c.set_vertical_alignment(unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)


def lamp(x, y, z=300, power=900, radius=900, color=(255, 214, 170), shadows=True):
    l = spawn(unreal.PointLight, V(x, y, z), None, "Lamp", "Lights")
    c = l.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
    c.set_intensity(power); c.set_attenuation_radius(radius); c.set_cast_shadows(shadows); c.set_source_radius(12)
    c.set_light_color(unreal.LinearColor(color[0] / 255, color[1] / 255, color[2] / 255, 1))


def volume(cls, x, y, z, ex, ey, ez, label, **props):
    a = spawn(GT(cls), V(x, y, z), None, label, "Volumes", **props)
    a.get_component_by_class(unreal.BoxComponent).set_box_extent(V(ex, ey, ez))
    return a


def enemy(kind, x, y, yaw, **props):
    e = spawn(GT("GTEnemy"), V(x, y, 94), R(yaw), kind.title(), "Enemies", type=getattr(unreal.GTEnemyType, kind.upper()))
    for k, v in props.items(): e.set_editor_property(k, v)


def item(kind, x, y, z, yaw=0, amount=4, pitch=0, roll=0):
    i = spawn(GT("GTPickup"), V(x, y, z), R(yaw, pitch, roll), "Pickup " + kind.title(), "Pickups")
    i.set_editor_property("amount", amount)
    i.set_editor_property("kind", getattr(unreal.GTPickupKind, kind.upper()))


def locker(x, y, yaw):
    l = spawn(GT("GTHideSpot"), V(x, y, 105), R(yaw), "Locker", "Hiding")
    l.mesh.set_material(0, mat("Locker")); l.set_actor_scale3d(V(0.8, 0.9, 2.1))


def dark(x1, y1, x2, y2):
    volume("GTShadow", (x1 + x2) / 2, (y1 + y2) / 2, 120, abs(x2 - x1) / 2, abs(y2 - y1) / 2, 120, "Shadow")
    block(x1, y1, 0.2, x2, y2, 0.8, "Dark", label="Dark floor").static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)


# ---- ground and hub
block(-5200, -3400, -20, 3600, 3600, 0, "GreyFloor", label="Ground")
wall("y", 700, -700, 700, [0]); wall("x", 700, -700, 700, [0]); wall("x", -700, -700, 700, [0]); wall("y", -700, -700, 700, [0])
spawn(unreal.PlayerStart, V(-300, 0, 95), R(0), "Start")
for x, y in ((-350, -350), (350, -350), (-350, 350), (350, 350)): lamp(x, y, power=420)
door(700, 0, "y", label="Door stealth"); door(0, 700, "x", label="Door combat"); door(0, -700, "x", label="Door movement"); door(-700, 0, "y", label="Door chase")
sign("STEALTH", 688, 0, 288, 180); sign("COMBAT", 0, 688, 288, -90); sign("MOVEMENT", 0, -688, 288, 90); sign("CHASE", -688, 0, 288, 0)
sign("WASD  MOVE        SHIFT  SPRINT<br>C  CROUCH          SPACE  VAULT<br>RMB  AIM          LMB  SHOOT / SWING<br>R  RELOAD          Q  SWAP SHOULDER<br>E  USE / TAKE DOWN<br>X  CHIP SWEEP<br>F5  BACK TO CHECKPOINT", 688, 400, 170, 180, 26)
# Everything to try, on one bench.
block(330, -560, 0, 560, -470, 88, "Cover", label="Bench"); block(330, -320, 0, 560, -230, 88, "Cover", label="Bench")
item("PISTOL", 400, -515, 90, 30, 7, roll=90); item("AMMO", 490, -515, 88.5, 15, 7)
item("PIPE", 360, -262, 91, 0, 8, pitch=-90); item("KNIFE", 500, -300, 90, 0, 3, pitch=-90, roll=0); item("MEDKIT", 530, -262, 88.5, 80, 50)
volume("GTTrigger", -300, 0, 100, 120, 120, 100, "Start", objective="TEST AREA. TAKE WHAT YOU NEED, PICK A DOOR")

# ---- stealth: three listeners, then two that can see
wall("x", -900, 700, 3100); wall("x", 900, 700, 3100); wall("y", 3100, -900, 900)
wall("y", 700, -900, -700); wall("y", 700, 700, 900)
volume("GTTrigger", 980, 0, 100, 60, 400, 100, "CP stealth", checkpoint=True, objective="REACH THE FAR WALL. NOBODY HAS TO NOTICE")
block(1050, -420, 0, 1130, -120, 105, "Cover"); block(1350, 180, 0, 1430, 560, 105, "Cover"); block(1750, -700, 0, 1830, -250, 210, "Cover")
block(1850, 100, 0, 2150, 180, 105, "Cover"); block(2350, -500, 0, 2430, -100, 105, "Cover"); block(2450, 350, 0, 2530, 800, 210, "Cover")
enemy("LISTENER", 1500, -150, 0); enemy("LISTENER", 1650, 650, 0); enemy("LISTENER", 2050, -450, 90)
enemy("CROWD", 2250, 450, 0); enemy("CROWD", 2800, -100, 180)
dark(1150, -890, 2350, -560); dark(1500, 300, 1800, 520)
locker(1600, 845, -90); locker(2250, 845, -90); locker(1250, -845, 90)
lamp(1050, 300, power=1100); lamp(1900, 350, power=1300); lamp(2800, 0, power=1500); lamp(1500, -100, power=500, radius=600)
item("AMMO", 2950, 650, 1, 20, 4)
volume("GTTrigger", 2990, 0, 100, 90, 800, 100, "End stealth", objective="CLEAR. TRY IT AGAIN WITH F5, OR ANOTHER DOOR")

# ---- combat: a crowd that turns together, and one that only talks
wall("y", -1100, 700, 3300); wall("y", 1100, 700, 900); wall("y", 1100, 900, 3300); wall("x", 3300, -1100, 1100)
wall("x", 700, -1100, -700); wall("x", 700, 700, 1100)
volume("GTTrigger", 0, 980, 100, 400, 60, 100, "CP combat", checkpoint=True, objective="ONE SHOT TURNS EVERY HEAD")
for x, y, sx, sy, h in ((-500, 1200, 220, 80, 105), (350, 1350, 220, 80, 105), (-150, 1750, 300, 80, 105), (600, 2000, 80, 300, 210), (-750, 2100, 80, 300, 210), (200, 2500, 260, 80, 105)):
    block(x - sx / 2, y - sy / 2, 0, x + sx / 2, y + sy / 2, h, "Cover")
for x, y, yaw in ((-120, 2250, 100), (60, 2330, 60), (-30, 2120, 80), (170, 2200, 130)): enemy("CROWD", x, y, yaw)
enemy("MIMIC", 800, 2900, -120)
item("AMMO", -950, 1500, 1, 0, 7); item("PIPE", 950, 1300, 3, 60, 8, pitch=-90); item("MEDKIT", -950, 3100, 1, 0, 50)
locker(1045, 1700, 180)
for x, y in ((-500, 1150), (500, 1150), (0, 2200), (-700, 2900), (700, 2900)): lamp(x, y, power=700, radius=1100)

# ---- movement
wall("y", -600, -3100, -700); wall("y", 600, -3100, -700); wall("x", -3100, -600, 600)
volume("GTTrigger", 0, -970, 100, 400, 60, 100, "CP movement", checkpoint=True, objective="VAULT, CRAWL, SPRINT")
for y, h in ((-1150, 60), (-1450, 95), (-1750, 120)):
    block(-600, y - 20, 0, 600, y + 20, h, "Cover", label=f"Vault {h}"); sign(f"{h} CM", 0, y + 23, h * 0.6, 90, 22)
wall("x", -2060, -600, -90, h=WALL_H); wall("x", -2060, 90, 600, h=WALL_H)
block(-90, -2450, 148, 90, -2050, WALL_H, label="Crawl roof"); wall("y", -100, -2450, -2070); wall("y", 100, -2450, -2070); wall("x", -2460, -600, -90); wall("x", -2460, 90, 600)
sign("CROUCH", 0, -2040, 170, 90, 24)
block(-300, -2900, 0, 300, -2700, 110, "Cover", label="Platform"); sign("CLIMB ON", 0, -2690, 60, 90, 24)
for y in (-900, -1600, -2600, -2950): lamp(0, y, power=420, radius=1000)
lamp(0, -2250, z=136, power=14, radius=350, shadows=False)

# ---- chase: the chip goes, something that cannot be killed comes
wall("x", -260, -4300, -700); wall("x", 260, -4300, -700); wall("y", -4300, -260, 260, [0]); wall("y", -4900, -260, 260); wall("x", -260, -4900, -4300); wall("x", 260, -4900, -4300)
volume("GTTrigger", -980, 0, 100, 60, 250, 100, "CP chase", checkpoint=True, objective="WALK TO THE END")
sign("YOUR CHIP FAILS HALFWAY.<br>RUN. HOLD E AT THE DOOR.", -1150, -248, 190, 90, 20)
volume("GTTrigger", -1900, 0, 100, 50, 250, 100, "Hijack", hijack_flags=5, hijack_seconds=9.0, wake_tag="Chase", objective="RUN")
enemy("PURSUER", -980, 0, 180, dormant_tag="Chase")
block(-2350, -250, 0, -2310, 90, WALL_H); block(-2750, -90, 0, -2710, 250, WALL_H); block(-3200, -250, 0, -3160, 250, 95, "Cover", label="Vault"); block(-3650, -250, 0, -3610, 60, WALL_H)
door(-4300, 0, "y", hold=1.3, label="Door out")
volume("GTTrigger", -4560, 0, 100, 90, 250, 100, "Safe", checkpoint=True, sleep_tag="Chase", objective="IT LOST YOU. WALK BACK TO THE HUB")
for x, p in ((-900, 500), (-1500, 300), (-2500, 260), (-3400, 260), (-4150, 260), (-4600, 500)): lamp(x, 0, power=p, radius=800, color=(255, 190, 150) if x > -2000 else (255, 90, 70))

# ---- shared
sky = spawn(unreal.SkyLight, V(0, 0, 600), None, "Sky", "Lights")
sc = sky.light_component; sc.set_mobility(unreal.ComponentMobility.MOVABLE)
sc.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
sc.set_editor_property("cubemap", lib.load_asset("/Engine/EngineResources/GrayTextureCube")); sc.set_intensity(0.35)
pp = spawn(unreal.PostProcessVolume, V(0, 0, 0), None, "Look", "Lights", unbound=True)
s = pp.settings
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=1.2, auto_exposure_apply_physical_camera_exposure=False, vignette_intensity=0.45, motion_blur_amount=0.15, film_grain_intensity=0.15).items():
    s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
pp.set_editor_property("settings", s)
nav = spawn(unreal.NavMeshBoundsVolume, V(-800, 100, 100), None, "Nav"); nav.set_actor_scale3d(V(44, 36, 4))
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property("default_game_mode", GT("GTGameMode"))
levels.save_current_level()
f"{len(actors.get_all_level_actors())} actors"
