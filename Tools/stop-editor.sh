#!/usr/bin/env bash
# Stops the headless editor this checkout started, and waits until it is gone.
root=$(cd "$(dirname "$0")/.." && pwd); f=$root/Saved/headless-editor.pid
[ -f "$f" ] || exit 0
pid=$(cat "$f")
grep -qa "UnrealEditor" "/proc/$pid/cmdline" 2>/dev/null && grep -qa "$root/GameTest.uproject" "/proc/$pid/cmdline" || { rm -f "$f"; exit 0; }
kill "$pid"; for _ in $(seq 1 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
kill -0 "$pid" 2>/dev/null && kill -9 "$pid"; rm -f "$f"
