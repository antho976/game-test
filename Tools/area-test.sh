#!/usr/bin/env bash
# Plays the first area by itself with real key presses, off-screen and silent, and says how far it got, what it took and how often it died.
# Tools/area-test.sh [quiet: crouched, and no shot until it is found out] [longest time in seconds]. Compile first, with the editor closed.
# GT_ROUNDS=2: comes to the first checkpoint with only so many rounds. GT_FPS=15: fewer pictures a second.
root=$(cd "$(dirname "$0")/.." && pwd); log="$root/Saved/area-test.log"; mkdir -p "$root/Saved"
quiet=0; [ "${1:-}" = quiet ] && { quiet=1; shift; }
"$root/Tools/engine-slot.sh" "${UE_ROOT:-$HOME/Applications/UE_5.9.0}/Engine/Binaries/Linux/UnrealEditor" "$root/GameTest.uproject" /Game/Maps/Lvl_Area1 -game -RenderOffscreen -Unattended -NoSound -ResX=640 -ResY=360 -ForceRes -usefixedtimestep -fps=${GT_FPS:-30} -dpcvars=gt.Robot=1,gt.RobotQuiet=$quiet,gt.RobotRounds=${GT_ROUNDS:--1} > "$log" 2>&1 &
game=$!; trap 'kill $game 2>/dev/null' EXIT INT TERM; until grep -aq "engine-slot: go" "$log" || ! kill -0 $game 2>/dev/null; do sleep 1; done; end=$((SECONDS + ${1:-600}))
until grep -aqE "ROBOT.*(FINISHED|GAVE UP)" "$log" || ! kill -0 $game 2>/dev/null || [ $SECONDS -gt $end ]; do sleep 1; done
kill $game 2>/dev/null; wait $game 2>/dev/null
grep -aE "ROBOT|Fatal error|Assertion failed" "$log" | sed 's/.*Display: //' | cut -c1-200
grep -aq "ROBOT.*FINISHED" "$log"
