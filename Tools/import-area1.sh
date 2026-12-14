#!/usr/bin/env bash
# Brings the first area into the running headless editor: import-area1.sh [textures|materials|meshes|names such as "Shelf*"]
cd "$(dirname "$0")/.." || exit 1
only=$(python3 -c 'import sys,json; print(json.dumps(sys.argv[1:]))' "$@")
{ echo "ONLY = $only"; cat Tools/Editor/import_area1.py; } | python3 Tools/ue.py -
