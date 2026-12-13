#!/usr/bin/env bash
# Brings the Home kit into the running headless editor. Names limit it to those meshes; "materials" is just the materials,
# "meshes" all the meshes, "sounds" the sounds, "textures" the textures. Closes the open level: run Tools/build-map.sh home afterwards.
cd "$(dirname "$0")/.." || exit 1
only=$(python3 -c 'import sys,json; print(json.dumps(sys.argv[1:]))' "$@")
{ echo "ONLY = $only"; cat Tools/Editor/import_home.py; } | python3 Tools/ue.py -
