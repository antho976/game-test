#!/usr/bin/env bash
# Plays the opening by itself with real key presses, off-screen and silent, and says how far it got.
# Tools/play-test.sh [scene, 1 = from the start] [longest time in seconds]. Compile first, with the editor closed.
root=$(cd "$(dirname "$0")/.." && pwd); log="$root/Saved/play-test.log"; mkdir -p "$root/Saved"
"$root/Tools/engine-slot.sh" "${UE_ROOT:-$HOME/Applications/UE_5.9.0}/Engine/Binaries/Linux/UnrealEditor" "$root/GameTest.uproject" /Game/Maps/Lvl_Home -game -RenderOffscreen -Unattended -NoSound -ResX=640 -ResY=360 -ForceRes -usefixedtimestep -fps=30 -dpcvars=gt.Scene="${1:-1}",gt.Film=0,gt.Robot=1 > "$log" 2>&1 &
game=$!; trap 'kill $game 2>/dev/null' EXIT INT TERM; until grep -aq "engine-slot: go" "$log" || ! kill -0 $game 2>/dev/null; do sleep 1; done; end=$((SECONDS + ${2:-600}))
until grep -aqE "ROBOT.*(FINISHED|GAVE UP)" "$log" || ! kill -0 $game 2>/dev/null || [ $SECONDS -gt $end ]; do sleep 1; done
kill $game 2>/dev/null; wait $game 2>/dev/null
grep -aE "ROBOT|Fatal error|Assertion failed" "$log" | sed 's/.*Display: //' | cut -c1-200
grep -aq "ROBOT.*FINISHED" "$log"
