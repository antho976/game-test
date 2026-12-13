"""Makes the face animation for each recorded line: Content/Voice/V_X -> Content/Voice/Faces/F_X.
Runs in the headless editor: python3 Tools/ue.py Tools/Voice/faces.py
The engine's own voice-to-face model does the work, on this machine. Only lines without a face are done; delete a face to redo it."""
import json, os, unreal
import sys; sys.path.insert(0, unreal.Paths.convert_relative_path_to_full(unreal.Paths.engine_plugins_dir()) + "MetaHuman/MetaHumanAnimator/Content/Python")
import process_audio_performance as pap
from process_audio_performance import create_performance_asset
from process_performance import process_shot

ONLY = []            # line names, or everything that is missing
SKIP = ("D05", "W05", "A05")    # heard over the television and the radio, never seen
SKELETON = "/Game/Characters/MetaHumanCommon/Face/Face_Archetype_Skeleton"
MOODS = {}           # line -> (mood, strength); the rest is read from the voice
try: MOODS = json.load(open(unreal.Paths.project_dir() + "Art/Voice/moods.json"))
except OSError: pass

# The engine's own table of moods names some that its current version does not have.
M = unreal.AudioDrivenAnimationMood
pap.convert_mood = lambda m: next((getattr(M, k) for k in {"Auto": ["AUTO_DETECT"], "Sad": ["SADNESS", "SAD"], "Happy": ["HAPPINESS", "HAPPY"], "Anger": ["ANGER", "ANGRY"], "Fear": ["FEAR"], "Surprise": ["SURPRISE"], "Neutral": ["NEUTRAL"], "Disgust": ["DISGUST"]}[m] if hasattr(M, k)))
E, done = unreal.EditorAssetLibrary, []
for path in E.list_assets("/Game/Voice", recursive=False):
    name = path.split(".")[-1].removeprefix("V_")
    if (ONLY and name not in ONLY) or name.startswith(SKIP): continue
    out = "/Game/Voice/Faces/F_" + name
    if E.does_asset_exist(out) and not ONLY: continue
    if E.does_asset_exist(out): E.delete_asset(out)
    if E.does_asset_exist("/Game/Voice/Faces/Work"): E.delete_asset("/Game/Voice/Faces/Work")
    mood, strength = MOODS.get(name, ("Auto", 1.0))
    work = create_performance_asset(path, "/Game/Voice/Faces", asset_name="Work", mood=mood, mood_intensity=strength, head_movement_mode="ControlRig")
    process_shot(work)
    s = unreal.MetaHumanPerformanceExportAnimationSettings()
    s.show_export_dialog, s.package_path, s.asset_name = False, "/Game/Voice/Faces", "F_" + name
    s.target_skeleton_or_skeletal_mesh = unreal.load_asset(SKELETON)
    s.enable_head_movement = True
    s.export_range = unreal.PerformanceExportRange.PROCESSING_RANGE
    anim = unreal.MetaHumanPerformanceExportUtils.export_animation_sequence(work, s)
    E.delete_asset("/Game/Voice/Faces/Work")
    if not anim: done.append(name + " FAILED"); continue
    E.save_asset(out, only_if_is_dirty=False)
    curves = unreal.AnimationLibrary.get_animation_curve_names(anim, unreal.RawCurveTrackTypes.RCT_FLOAT)
    done.append(f"{name} {anim.get_play_length():.2f}s {len(curves)} curves")
"\n".join(done) or "nothing to do"
