#!/usr/bin/env bash
# Brings a set of the opening into the running headless editor: import-set.sh War|Street|Hide [textures|materials|meshes|names...]
cd "$(dirname "$0")/.." || exit 1
set_=$1; shift; only=$(python3 -c 'import sys,json; print(json.dumps(sys.argv[1:]))' "$@")
{ echo "SET = '$set_'; ONLY = $only"; cat Tools/Editor/import_set.py; } | python3 Tools/ue.py -
