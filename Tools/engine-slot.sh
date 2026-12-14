#!/usr/bin/env bash
# Several sessions share this machine: 30 GB of memory, a 12 GB card, and an editor or game takes 8 to 10 GB.
# Two may run at once, and the second only when there is memory for it. Waits for a turn, then runs the command.
# The turn lasts as long as the command does, so stop the editor as soon as you don't need it.
# usage: Tools/engine-slot.sh command...      GT_ALONE=1 takes both turns, for measuring speed.
set -euo pipefail
dir=${GT_SLOTS:-/tmp/cradle-engine}; mkdir -p "$dir"; who=$(basename "$(cd "$(dirname "$0")/.." && pwd)")
need=${GT_FREE_GB:-11}; said=
say() { [ -n "$said" ] || echo "engine-slot: waiting ($1). Running: $(cat "$dir"/*.who 2>/dev/null | tr '\n' ' ')" >&2; said=1; }
exec 7>>"$dir/1" 8>>"$dir/2" 9>>"$dir/start"
while :; do
  got=
  if [ -n "${GT_ALONE:-}" ]; then
    if flock -n 7; then if flock -n 8; then got=12; else flock -u 7; fi; fi
  elif flock -n 7; then got=1; elif flock -n 8; then got=2; fi
  if [ -n "$got" ]; then
    # One starts at a time, and the next waits until the first has taken its memory.
    if flock -n 9; then
      free=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
      if [ "$free" -ge "$need" ]; then break; fi
      flock -u 9; say "only $free GB free"
    fi
    flock -u 7 2>/dev/null || true; flock -u 8 2>/dev/null || true
  fi
  say "no free turn"; sleep 3
done
case $got in 1) exec 8>&- ;; 2) exec 7>&- ;; esac
for n in $(echo "$got" | fold -w1); do echo "$who since $(date +%H:%M:%S)" > "$dir/$n.who"; done
( exec 7>&- 8>&-; sleep "${GT_SETTLE:-45}" ) >/dev/null 2>&1 < /dev/null &
exec 9>&-
echo "engine-slot: go" >&2
# The command must not hold the turn itself: the first editor starts helpers that outlive it and would keep it. A watcher holds it for as long as the command runs.
me=$$; ( while kill -0 "$me" 2>/dev/null; do sleep 1; done ) >/dev/null 2>&1 < /dev/null &
exec 7>&- 8>&-
exec "$@"
