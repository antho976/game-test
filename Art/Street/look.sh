#!/usr/bin/env bash
# Pictures of the Street set: see look.py
cd "$(dirname "$0")/../.." || exit 1
blender -b --factory-startup --python-exit-code 1 -P Art/Street/look.py -- "$@" 2>&1 | grep -E '^shot|^no |Error|error|Traceback|line [0-9]+'
