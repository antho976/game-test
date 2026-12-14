#!/usr/bin/env bash
# Builds the models of the first area into Saved/Area1Fbx. Each argument is one process:  build.sh "Road* room" "Shelf*"
cd "$(dirname "$0")/../.." || exit 1
pids=(); set -f
for g in "${@:-*}"; do ( set -f; blender -b --factory-startup --python-exit-code 1 -P Art/Area1/build_area1.py -- "$PWD/Saved/Area1Fbx" $g 2>&1 | grep -E 'tris|shards|placed|boolean|Error|error|Traceback|line [0-9]+| s$|assert'; exit ${PIPESTATUS[0]} ) & pids+=($!); done
bad=0; for p in "${pids[@]}"; do wait "$p" || bad=1; done; exit $bad
