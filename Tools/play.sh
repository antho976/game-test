#!/usr/bin/env bash
# Opens a map as a game window, without the editor: Tools/play.sh [home|test|area|range|boss]. Alt+F4 closes it.
cd "$(dirname "$0")/.." || exit 1
case "${1:-home}" in test) map=/Game/Maps/Lvl_MechanicsTest; shift;; boss) map="/Engine/Maps/Entry?game=/Script/GameTest.GTBossMode"; shift;; area) map=/Game/Maps/Lvl_Area1; shift;; range) map=/Game/Test/L_Range; shift;; home) map=/Game/Maps/Lvl_Home; [ $# -gt 0 ] && shift;; *) map=/Game/Maps/Lvl_Home;; esac
Tools/build.sh || exit 1
exec "${UE_ROOT:-$HOME/Applications/UE_5.9.0}/Engine/Binaries/Linux/UnrealEditor" "$PWD/GameTest.uproject" "$map" -game -windowed -ResX=1920 -ResY=1080 "$@"
