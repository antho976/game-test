#!/usr/bin/env bash
# Tries in the running game what broke before (Source/GameTest/GTCheck.cpp), off-screen and silent. Takes half a minute. Compile first, with the editor closed.
root=$(cd "$(dirname "$0")/.." && pwd); log="$root/Saved/check.log"; mkdir -p "$root/Saved"
"$root/Tools/engine-slot.sh" "${UE_ROOT:-$HOME/Applications/UE_5.9.0}/Engine/Binaries/Linux/UnrealEditor" "$root/GameTest.uproject" /Game/Maps/Lvl_MechanicsTest -game -RenderOffscreen -Unattended -NoSound -ResX=640 -ResY=360 -ForceRes -usefixedtimestep -fps=30 -ExecCmds="gt.Check" > "$log" 2>&1 &
game=$!; trap 'kill $game 2>/dev/null' EXIT INT TERM
until grep -aq "engine-slot: go" "$log" || ! kill -0 $game 2>/dev/null; do sleep 1; done; end=$((SECONDS + 240))
until grep -aq "CHECK DONE" "$log" || ! kill -0 $game 2>/dev/null || [ $SECONDS -gt $end ]; do sleep 1; done
kill $game 2>/dev/null; wait $game 2>/dev/null
grep -aE "CHECK|Fatal error|Assertion failed" "$log" | sed 's/.*Display: //' | cut -c1-200
grep -aq "CHECK DONE, 0 failed" "$log"
