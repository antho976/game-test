# The recorded lines, from Saved/Voice/lines to /Game/Voice/V_<id>. Run with Tools/ue.py after Tools/Voice/record.py.
import unreal, os
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Saved/Voice/lines/"
tasks = []
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".wav"): continue
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name, t.automated, t.replace_existing, t.save = SRC + f, "/Game/Voice", "V_" + f[:-4], True, True, True
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
print(len([t for t in tasks if t.imported_object_paths]), "of", len(tasks), "lines imported")
