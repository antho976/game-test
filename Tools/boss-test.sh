#!/usr/bin/env bash
# A robot plays the grey boss fight off-screen and silent, and says how each fight ended and what hit it.
# Tools/boss-test.sh <robot> [fights] [longest time in seconds]
#   robot 1: only dodges, at the tell (should live 3 minutes). 2: dodges and shoots in the openings (should win about half). 3: only shoots (should die).
# Compile first. Writes Saved/boss-test-<robot>.log.
root=$(cd "$(dirname "$0")/.." && pwd); robot=${1:-2}; fights=${2:-5}; log="$root/Saved/boss-test-$robot.log"; mkdir -p "$root/Saved"
"${UE_ROOT:-$HOME/Applications/UE_5.9.0}/Engine/Binaries/Linux/UnrealEditor" "$root/GameTest.uproject" "/Engine/Maps/Entry?game=/Script/GameTest.GTBossMode" \
	-game -RenderOffscreen -Unattended -NoSound -ResX=640 -ResY=360 -ForceRes -usefixedtimestep -fps=${GT_FPS:-30} \
	-dpcvars=gt.BossRobot=$robot,gt.BossFights=$fights > "$log" 2>&1 &
game=$!; trap 'kill $game 2>/dev/null' EXIT INT TERM; end=$((SECONDS + ${3:-1500}))
until grep -aq "BOSS SUMMARY" "$log" || ! kill -0 $game 2>/dev/null || [ $SECONDS -gt $end ]; do sleep 2; done
sleep 2; kill $game 2>/dev/null; wait $game 2>/dev/null
grep -aE "BOSS (fight|SUMMARY)|Fatal error|Assertion failed" "$log" | sed 's/.*Display: //' | cut -c1-400
grep -aq "BOSS SUMMARY" "$log"
