#!/usr/bin/env bash
# Compiles the editor build. Close the editor first. More options go through to the build tool.
# -NoUBA: the build accelerator catches every program start, and an agent shell's rm guard then starts itself for ever after the link.
root=$(cd "$(dirname "$0")/.." && pwd); engine=${UE_ROOT:-$HOME/Applications/UE_5.9.0}
"$engine/Engine/Build/BatchFiles/Linux/Build.sh" GameTestEditor Linux Development -Project="$root/GameTest.uproject" -WaitMutex -NoUBA "$@" 2>&1 | grep -E 'error|Result|warning: |Exception|Aborted|Read-only|denied'
exit "${PIPESTATUS[0]}"
