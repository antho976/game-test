"""In the editor: python3 Tools/ue.py Art/Animation/gun_stage.py      a stone hall with things to shoot at, seen by the one who shoots: /Game/Test/L_Range."""
import unreal, math, random
DIR = "/Game/Test"; MAP = DIR + "/L_Range"; EAL = unreal.EditorAssetLibrary; les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V = unreal.Vector; random.seed(3)
if EAL.does_asset_exist(MAP): les.load_level(MAP); [eas.destroy_actor(a) for a in eas.get_all_level_actors() if a.get_actor_label().startswith("TM_")]
else: les.new_level(MAP)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); W.get_world_settings().set_editor_property("default_game_mode", unreal.load_class(None, "/Script/GameTest.GTRangeMode"))
cube, cyl = [unreal.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder")]; mi = lambda n: unreal.load_asset(n) ; stone, slab, wood, wall = [mi(f"{DIR}/MI_{n}") for n in ("Stone", "Slab", "Wood", "Wall")]; steel = mi("/Game/Weapons/Models/MI_GT_Worn"); crate = mi("/Game/Weapons/Models/MI_GT_Wood")
def spawn(c, label, loc, rot=(0, 0, 0)): a = eas.spawn_actor_from_class(c, V(*loc), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1])); a.set_actor_label("TM_" + label); return a
def box(label, loc, size, m, mesh=cube, rot=(0, 0, 0), loose=False, mass=0):
    a = spawn(unreal.StaticMeshActor, label, loc, rot); c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE if loose else unreal.ComponentMobility.STATIC); c.set_static_mesh(mesh); c.set_material(0, m); a.set_actor_scale3d(V(*[s / 100 for s in size]))
    if loose: c.set_simulate_physics(True); c.set_mass_override_in_kg("None", mass, True); c.set_collision_profile_name("PhysicsActor")
    return a
def light(c, label, loc, at, power, kelvin, reach=2600, w=0, h=0):
    a = spawn(c, label, loc); a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(V(*loc), V(*at)), False); l = a.light_component; l.set_mobility(unreal.ComponentMobility.MOVABLE); l.set_editor_property("intensity_units", unreal.LightUnits.LUMENS); l.set_intensity(power); l.set_editor_property("use_temperature", True); l.set_temperature(kelvin); l.set_attenuation_radius(reach)
    if w: l.set_source_width(w); l.set_source_height(h)
    return a
spawn(unreal.PlayerStart, "Start", (-900, 0, 100))
box("Floor", (0, 0, -10), (3600, 1700, 20), stone); [box(f"Slab{x}{y}", (x * 200, y * 200, .4), (196, 196, 2), slab if random.random() < .6 else stone) for x in range(-8, 9) for y in range(-4, 5)]
for y in (-800, 800): box(f"Side{y}", (0, y, 330), (3600, 40, 700), wall)
box("End", (1700, 0, 330), (40, 1700, 700), wall); box("Start_", (-1700, 0, 330), (40, 1700, 700), wall); box("Roof", (0, 0, 690), (3600, 1700, 20), wall)
for x in range(-1200, 1500, 600):
    for y in (-560, 560): box(f"Pillar{x}{y}", (x, y, 340), (110, 110, 700), stone, cyl); box(f"Foot{x}{y}", (x, y, 20), (160, 160, 44), slab)
    box(f"Beam{x}", (x, 0, 640), (70, 1700, 70), stone)
for k, (x, y) in enumerate([(350, -260), (560, 170), (820, -60), (1000, 330), (700, -420)]):      # tables with things that jump when they are hit
    box(f"Table{k}", (x, y, 45), (70, 110, 90), stone)
    for j in range(3): box(f"Loose{k}{j}", (x, y - 34 + j * 34, 90 + 12.5), (14, 14, 24), (steel, crate, steel)[j], (cyl, cube, cyl)[j], (0, random.uniform(-20, 20), 0), True, 2.5)
for k, (x, y) in enumerate([(480, 420), (900, -330), (1250, 60)]): box(f"Board{k}", (x, y, 105), (8, 60, 190), crate)
def gallows(label, x, y, turn):      # a post, an arm, and a sack of straw that swings when it is hit
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); at = lambda a, b: (x + c * a - s * b, y + s * a + c * b)
    box(label + "Post", (*at(0, 95), 160), (16, 16, 320), crate, rot=(0, turn, 0)); box(label + "Foot", (*at(0, 95), 8), (70, 70, 16), crate, rot=(0, turn, 0)); arm = box(label + "Arm", (*at(0, 38), 312), (14, 150, 14), crate, rot=(0, turn, 0)); box(label + "Brace", (*at(0, 70), 285), (9, 78, 9), crate, rot=(0, turn, 42))
    sack = spawn(unreal.StaticMeshActor, label, (x, y, 304)); m = sack.static_mesh_component; m.set_mobility(unreal.ComponentMobility.MOVABLE); m.set_static_mesh(unreal.load_asset("/Game/Weapons/View/SM_GT_Sack")); m.set_collision_profile_name("PhysicsActor"); m.set_simulate_physics(True); m.set_mass_override_in_kg("None", 34, True); m.set_angular_damping(1.8); m.set_linear_damping(.15)
    pin = spawn(unreal.PhysicsConstraintActor, label + "Pin", (x, y, 304)); k = pin.constraint_comp; k.set_editor_property("constraint_actor1", arm); k.set_editor_property("constraint_actor2", sack); k.set_disable_collision(True)
gallows("Sack", -520, -250, -123); gallows("Sack2", -420, 300, -57)      # the post stands behind the sack, out of the way of a swing
for i in range(4): box(f"Near{i}", (-586 - 14.6 * (i - 1.5) * math.sin(math.radians(75)), -78 + 14.6 * (i - 1.5) * math.cos(math.radians(75)), 95 - 2 * (i % 2)), (5, 14, 190), crate, rot=(0, 75, 0))
light(unreal.RectLight, "Window", (-300, -740, 560), (-300, 100, 60), 11000, 7400, 2600, 220, 260); light(unreal.RectLight, "Window2", (700, -740, 560), (700, 100, 60), 11000, 7400, 2600, 220, 260); light(unreal.RectLight, "Back", (-1400, 300, 520), (-700, 0, 120), 9000, 5600, 2000, 200, 200)
for k, (x, y) in enumerate([(-600, 500), (0, 500), (600, 500), (1200, 500), (0, -500), (1200, -500)]): box(f"Iron{k}", (x, y, 190), (14, 14, 14), steel); light(unreal.PointLight, f"Fire{k}", (x, y * .96, 210), (0, 0, 0), 2400, 2000, 1000)
light(unreal.RectLight, "Far", (1500, 0, 640), (1300, 0, 0), 7000, 4600, 1800, 300, 300); spawn(unreal.SkyLight, "Sky", (0, 0, 300)).light_component.set_intensity(.35)
pp = spawn(unreal.PostProcessVolume, "Post", (0, 0, 0)); pp.set_editor_property("unbound", True); st = pp.get_editor_property("settings")
for a, b in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=-4.0, vignette_intensity=.35, bloom_intensity=.35, motion_blur_amount=.35).items(): st.set_editor_property("override_" + a, True); st.set_editor_property(a, b)
pp.set_editor_property("settings", st); les.save_current_level(); str(len(eas.get_all_level_actors()))
