#!/usr/bin/env bash
# Runs the Unreal editor off-screen with the MCP server on. Never opens a window.
# Waits for a turn first (engine-slot.sh): stop it when you are done.
# usage: Tools/editor-headless.sh [port] [extra editor args...]
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
engine=${UE_ROOT:-$HOME/Applications/UE_5.9.0}
port=${1:-8123}; shift || true
mkdir -p "$root/Saved"; echo "$port" > "$root/Saved/mcp.port"; echo $$ > "$root/Saved/headless-editor.pid"
exec env -u DISPLAY -u WAYLAND_DISPLAY SDL_VIDEODRIVER=dummy \
  "$root/Tools/engine-slot.sh" "$engine/Engine/Binaries/Linux/UnrealEditor" "$root/GameTest.uproject" \
  -RenderOffscreen -Unattended -NoSplash -NoSound -ResX=1280 -ResY=720 \
  -ModelContextProtocolStartServer -ModelContextProtocolPort="$port" -stdout -FullStdOutLogOutput "$@"
