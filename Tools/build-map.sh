#!/usr/bin/env bash
# Rebuilds a map: 'test' (default), 'home', 'area1', 'area1-play', or the opening's 'war' and 'after'. For a few seconds after a map loads the engine locks navigation and drops changes made
# meanwhile, so this waits, asks for a full rebuild, and saves again once the tiles are in.
cd "$(dirname "$0")/.." || exit 1
python3 Tools/mcp.py call EditorToolset.EditorAppToolset StopPIE >/dev/null 2>&1; sleep 1
case "$1" in
  war|after) { echo "WHICH = '${1^}'; TUNE = ${2:-{\}}"; cat Tools/Editor/build_set_map.py; } | python3 Tools/ue.py - || exit 1; exit 0 ;;
  area1) { echo "${2:-}"; cat Tools/Editor/build_area1_map.py; } | python3 Tools/ue.py - || exit 1 ;;       # second argument: "GREY = 1" for the plan in boxes, "TUNE = {...}" to try lights
  area1-play) python3 Tools/ue.py Tools/Editor/area1_play.py || exit 1 ;;       # who and what is in it: the possessed, the loot, the checkpoints
  *) python3 Tools/ue.py "Tools/Editor/build_${1:-test}_map.py" || exit 1 ;;
esac
sleep 5
python3 Tools/ue.py - <<'PY' >/dev/null
unreal.SystemLibrary.execute_console_command(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(), "RebuildNavigation")
PY
last=0; steady=0
for _ in $(seq 1 90); do
  n=$(python3 Tools/ue.py - <<'PY'
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
sum(d["activeTileCount"] for d in await call_tool("NavMeshToolset.NavMeshToolset.ListNavData", world=world))
PY
  )
  if [ "$n" = "$last" ] && [ "${n:-0}" -gt 1 ]; then steady=$((steady+1)); else steady=0; fi
  last=$n; [ $steady -ge 4 ] && break; sleep 1
done
python3 Tools/mcp.py call EditorToolset.LevelToolset SaveCurrentLevel >/dev/null; echo "navmesh tiles: $last"
