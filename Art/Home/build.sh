#!/usr/bin/env bash
# Builds the Home kit into Saved/HomeFbx. Names of assets rebuild only those.
cd "$(dirname "$0")/../.." || exit 1
blender -b --factory-startup --python-exit-code 1 -P Art/Home/build_home.py -- "$PWD/Saved/HomeFbx" "$@" 2>&1 | grep -E 'tris|shards|placed|Error|error|Traceback|line [0-9]+'
