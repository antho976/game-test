#!/usr/bin/env bash
# Compiles the editor build. Close the editor first.
root=$(cd "$(dirname "$0")/.." && pwd); engine=${UE_ROOT:-$HOME/Applications/UE_5.9.0}
"$engine/Engine/Build/BatchFiles/Linux/Build.sh" GameTestEditor Linux Development -Project="$root/GameTest.uproject" -WaitMutex 2>&1 | grep -E 'error|Result|warning: '
exit "${PIPESTATUS[0]}"
