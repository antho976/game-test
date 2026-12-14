# Imports one set made in Art/<SET> (War, Street, Hide) into /game/<KIT>: textures, materials and meshes. Run through Tools/import-set.sh.
# The materials are instances of the Home masters, so Tools/import-home.sh materials has to have run once.
import unreal, json, os
text = open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Editor/import_home.py").read()
WANT = list(globals().get("ONLY") or []); ONLY = []
exec(text[:text.index("\ndone = []")])                # its helpers, without its run
KIT = {"War": "War", "Street": "After", "Hide": "After"}[SET]
DEST, SRC, TEX, HOME = f"/Game/{KIT}", f"{ROOT}Saved/{SET}Fbx/", f"{ROOT}Art/{SET}/Textures/", "/Game/Home"
done = []
unreal.EditorLoadingAndSavingUtils.new_blank_map(False)


def set_textures():
    n_ = 0
    for f in sorted(os.listdir(TEX)):
        n = f.rsplit(".", 1)[0]
        if not n.startswith("T_"): continue
        run_task(TEX + f, DEST + "/Textures"); t = lib.load_asset(f"{DEST}/Textures/{n}"); kind = n.rsplit("_", 1)[-1]
        t.set_editor_property("srgb", kind in "DE"); t.set_editor_property("compression_settings", C.TC_NORMALMAP if kind == "N" else C.TC_BC7 if kind == "D" and f.endswith("png") else C.TC_DEFAULT if kind in "DE" else C.TC_MASKS)
        lib.save_loaded_asset(t); n_ += 1
    log.append(f"{n_} textures")


def instance(name, parent, t=None, **k):
    path = f"{DEST}/Materials/MI_{name}"
    mi = lib.load_asset(path) if lib.does_asset_exist(path) else assets.create_asset("MI_" + name, DEST + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.clear_all_material_instance_parameters(mi); mel.set_material_instance_parent(mi, parent)
    if t:
        for p, s in (("Colour", "D"), ("Bump", "N"), ("Masks", "M")):
            for d in (DEST, HOME):
                if lib.does_asset_exist(f"{d}/Textures/T_{t}_{s}"): mel.set_material_instance_texture_parameter_value(mi, p, lib.load_asset(f"{d}/Textures/T_{t}_{s}")); break
    for p, v in k.items():
        if isinstance(v, (tuple, list)): mel.set_material_instance_vector_parameter_value(mi, p, unreal.LinearColor(*v, 1))
        else: mel.set_material_instance_scalar_parameter_value(mi, p, float(v))
    mel.update_material_instance(mi); lib.save_loaded_asset(mi); return mi


def set_materials():
    master = lambda n: lib.load_asset(f"{HOME}/Materials/M_Home{n if n != 'Surface' else ''}"); kinds = {"Surface": master("Surface"), "Cloth": master("Cloth"), "Glass": master("Glass"), "Glow": master("Glow"), "Sheer": master("Sheer"), "Leaf": master("Leaf")}
    # A finished game cannot add these by itself: without them it draws the grey checkerboard.
    U = unreal.MaterialUsage
    for n, uses in (("Surface", (U.MATUSAGE_NANITE, U.MATUSAGE_INSTANCED_STATIC_MESHES, U.MATUSAGE_SKELETAL_MESH)), ("Cloth", (U.MATUSAGE_NANITE, U.MATUSAGE_SKELETAL_MESH)), ("Glow", (U.MATUSAGE_NANITE, U.MATUSAGE_INSTANCED_STATIC_MESHES)), ("Tile", (U.MATUSAGE_NANITE,)), ("Print", (U.MATUSAGE_NANITE,)), ("Book", (U.MATUSAGE_NANITE,)), ("Sheer", (U.MATUSAGE_NANITE,))):
        m = master(n)
        for u in uses: mel.set_material_usage(m, u)
        mel.recompile_material(m); lib.save_loaded_asset(m)
    L = json.load(open(f"{ROOT}Art/{SET}/materials.json"))
    for slot, k in L.items():
        if k.get("reuse"):
            own = lib.load_asset(f"{HOME}/Materials/MI_{slot}")
            if own: instance(slot, own)
            else: log.append("no Home material " + slot)
        elif slot != "LocketPicture": instance(slot, kinds[k.get("parent") or "Surface"], k.get("set"), **k.get("params", {}))
    steam, cloth = master("Steam"), kinds["Cloth"]
    if KIT == "War":
        instance("LocketPicture", kinds["Surface"], "LocketPicture", Tiles=1, Recolor=0, Tint=(.80, .78, .74), Vary=0, Blotch=.10, Dirt=.5, Dust=0, Wear=0, RMin=.45, RMax=.6, Smear=.05, BumpAmount=0)
        instance("WarSmoke", steam, Tint=(.055, .046, .038), Most=.92); instance("WarHaze", steam, Tint=(.30, .26, .23), Most=.35); instance("WarEmber", kinds["Glow"], Tint=(.1, .05, .02), GlowTint=(1, .30, .06), GlowPower=160)
        instance("WarUniform", cloth, "Wool", Tiles=3.7, Tint=(.030, .029, .021), Recolor=1, Lum=.16, RMin=.7, RMax=1, Fuzz=(.006, .006, .004), Dirt=1, Wear=0, BumpAmount=1.3)
    else: instance("AfterCoat", cloth, "Wool", Tiles=3.7, Tint=(.040, .042, .042), Recolor=1, Lum=.16, RMin=.7, RMax=1, Fuzz=(.010, .010, .010), Dirt=1, Wear=0, BumpAmount=1.3); instance("AfterMist", steam, Tint=(.50, .53, .56), Most=.30)
    log.append(f"{len(L)} materials"); return L


CLEAR = ("Glass", "Puddle", "Curtain", "Gauze", "Water", "Pet", "Lens", "Leaf")


def nanite(names):
    """Film geometry for everything solid: the engine draws only the triangles that can be seen."""
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); k = 0
    for n in names:
        m = lib.load_asset(f"{DEST}/Meshes/{n}")
        if not m or any(isinstance(x.material_interface, unreal.MaterialInstance) and x.material_interface.get_blend_mode() != unreal.BlendMode.BLEND_OPAQUE for x in m.static_materials): continue
        s = m.get_editor_property("nanite_settings"); s.set_editor_property("enabled", True); sub.set_nanite_settings(m, s, True); lib.save_loaded_asset(m); k += 1
    log.append(f"{k} with Nanite")


names = [f[:-4] for f in sorted(os.listdir(SRC)) if f.endswith(".fbx")]
if WANT and "meshes" not in WANT: names = [n for n in names if n in WANT or n[3:] in WANT]
if not WANT or "textures" in WANT: set_textures()
if not WANT or "materials" in WANT: set_materials()
if names:
    meshes(names); nanite(names); empty = [n for n in names if not (m := lib.load_asset(f"{DEST}/Meshes/{n}")) or not m.get_num_triangles(0)]
    log.append(f"EMPTY, nothing to draw: {empty}" if empty else "none empty")
" | ".join(log)
