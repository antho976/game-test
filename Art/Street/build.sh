#!/usr/bin/env bash
# Builds the Street set into Saved/StreetFbx, several pieces at a time. Names or patterns of assets rebuild only those ("room" = only the list of places).
# Each argument is one process:  build.sh "Road* room" "Car*" "Pave* Stairs"
cd "$(dirname "$0")/../.." || exit 1
[ $# -eq 0 ] && set -- "room Road*" "Pave* Apron Sinkhole Plates Puddles Stairs Ground" "Weeds[0-2]" "Weeds[3-5]" "Leaves* Papers Bay*" "Shop* Roof* Gable* Core* End* Curtain*" "CarA CarB CarC" "CarD CarE CarF" "Bus* Truck* Engine*" "Plane*" "Far*" "Heap* Slab* Barricade* Lamp* Traffic* Wires* Screen* Case* Shoes* Manhole*"
pids=(); set -f
for g in "$@"; do ( set -f; blender -b --factory-startup --python-exit-code 1 -P Art/Street/build_street.py -- "$PWD/Saved/StreetFbx" $g 2>&1 | grep -E 'tris|shards|placed|road|boolean|Error|error|Traceback|line [0-9]+| s$|assert' ; exit ${PIPESTATUS[0]} ) & pids+=($!); done
bad=0; for p in "${pids[@]}"; do wait "$p" || bad=1; done; exit $bad
