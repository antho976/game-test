#!/usr/bin/env bash
# Builds the War kit into Saved/WarFbx. Names (with *) rebuild only those; "room" only places.
cd "$(dirname "$0")/../.." || exit 1
blender -b --factory-startup --python-exit-code 1 -P Art/War/build_war.py -- "$PWD/Saved/WarFbx" "$@" 2>&1 | grep -E 'tris|placed|Error|error|Traceback|line [0-9]+'
