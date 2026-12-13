#!/usr/bin/env bash
# Pictures of the War set into Saved/WarShots: see preview.py.
cd "$(dirname "$0")/../.." || exit 1
blender -b --factory-startup --python-exit-code 1 -P Art/War/preview.py -- "$@" 2>&1 | grep --line-buffered -E 'shot |!!|Error|error|Traceback|line [0-9]+'
