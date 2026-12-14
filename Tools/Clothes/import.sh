#!/usr/bin/env bash
# import.sh <Who>: brings a character's folded clothes into the running headless editor. Needs CLOTHES_WORK.
cd "$(dirname "$0")/../.." || exit 1
sed -e "s#__WORK__#$CLOTHES_WORK#" -e "s#__WHO__#$1#" Tools/Clothes/import_clothes.py > "$CLOTHES_WORK/import_$1.py" && python3 Tools/ue.py "$CLOTHES_WORK/import_$1.py"
