#!/usr/bin/env bash
# Stop the headless editor, compile, start it again and wait until it answers. Log: Saved/headless-editor.log
cd "$(dirname "$0")/.." || exit 1
Tools/stop-editor.sh; Tools/build.sh || exit 1
# Each checkout has its own eight ports, so that two sessions waiting for a turn never pick the same one.
# A port closed less than a minute ago can't be reused, so take the first free one.
port=$(python3 - "$PWD" <<'PY'
import socket, sys, zlib
first = 8200 + zlib.crc32(sys.argv[1].encode()) % 1000 * 8
for p in range(first, first + 8):
    with socket.socket() as s:
        try: s.bind(("127.0.0.1", p)); print(p); break
        except OSError: pass
PY
)
[ -n "$port" ] || { echo "no free port, try again in a minute"; exit 1; }
mkdir -p Saved; echo "$port" > Saved/mcp.port
setsid nohup Tools/editor-headless.sh "$port" > Saved/headless-editor.log 2>&1 < /dev/null &
pid=$!; until grep -aq "engine-slot: go" Saved/headless-editor.log || ! kill -0 $pid 2>/dev/null; do sleep 2; done; sleep 4
for _ in $(seq 1 100); do
  [ "$(echo 1+1 | python3 Tools/ue.py - 2>/dev/null)" = 2 ] && { echo ready; exit 0; }
  kill -0 "$(cat Saved/headless-editor.pid)" 2>/dev/null || { echo "editor died"; grep -E 'Fatal|Assert|error' Saved/headless-editor.log | tail -15; exit 1; }
  sleep 3
done
echo "editor did not answer"; exit 1
