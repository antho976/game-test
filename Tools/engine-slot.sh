#!/usr/bin/env bash
# Several sessions share this machine: 30 GB of memory, a 12 GB card, and an editor or game takes 8 to 10 GB.
# Two may run at once, and the second only when there is memory for it. Waits for a turn, then runs the command.
# First come, first served: the files in /tmp/cradle-engine/line say who is in line.
# The turn lasts as long as the command does, so stop the editor as soon as you don't need it.
# usage: Tools/engine-slot.sh command...      GT_ALONE=1 takes both turns, for measuring speed.
set -euo pipefail
dir=${GT_SLOTS:-/tmp/cradle-engine}; mkdir -p "$dir"; who=$(basename "$(cd "$(dirname "$0")/.." && pwd)")
need=${GT_FREE_GB:-11}; share=${GT_SHARE_MB:-5200}; said=
say() { [ -n "$said" ] || echo "engine-slot: waiting ($1). Running: $(cat "$dir"/*.who 2>/dev/null | tr '\n' ' ')" >&2; said=1; }
mkdir -p "$dir/line"; me=$$; mine="$dir/line/$(date +%s%N).$me"; echo "$who since $(date +%H:%M:%S)" > "$mine"; trap 'rm -f "$mine"' EXIT
first() { # nobody who still waits came before, except those who ask for more room than there is now: they let the others pass
  local f
  for f in "$dir"/line/*; do
    [ "$f" = "$mine" ] && return 0
    if ! kill -0 "${f##*.}" 2>/dev/null; then rm -f "$f"; continue; fi
    grep -q 'no room' "$f" 2>/dev/null || return 1
  done
}
left() { # free on the card, after the engine that runs has taken its full share: an editor that sits idle takes the rest when it loads its level
  local l u; l=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1) || true; [ -n "$l" ] || return 0
  u=$(nvidia-smi --query-compute-apps=used_memory,process_name --format=csv,noheader,nounits 2>/dev/null | awk -F, '/UnrealEditor|GameTest/{if($1+0>m)m=$1+0} END{print m+0}') || true
  [ "${u:-0}" -ge "$share" ] && echo "$l" || echo $((l - share + ${u:-0}))
}
card() { # next to another editor there has to be room on the graphics card too, or the second one crashes while it starts
  local other=8 l; [ "$got" = 1 ] || other=7
  [ "$got" = 12 ] && return 0
  if flock -n $other; then flock -u $other; return 0; fi
  l=$(left); [ "${l:-99999}" -ge "${GT_CARD_MB:-5200}" ]
}
exec 7>>"$dir/1" 8>>"$dir/2" 9>>"$dir/start"
while :; do
  got=
  if ! first; then say "others came first: $(cat "$dir"/line/* 2>/dev/null | tr '\n' ' ')"; sleep 3; continue; fi
  if [ -n "${GT_ALONE:-}" ]; then
    if flock -n 7; then if flock -n 8; then got=12; else flock -u 7; fi; fi
  elif flock -n 7; then got=1; elif flock -n 8; then got=2; fi
  if [ -n "$got" ]; then
    # One starts at a time, and the next waits until the first has taken its memory.
    if flock -n 9; then
      free=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
      if [ "$free" -ge "$need" ] && card; then break; fi
      grep -q 'no room' "$mine" 2>/dev/null || echo "$who waits, no room yet" > "$mine"
      flock -u 9; say "only $free GB of memory and $(left) MB on the graphics card to spare"
    fi
    flock -u 7 2>/dev/null || true; flock -u 8 2>/dev/null || true
  fi
  say "no free turn"; sleep 3
done
case $got in 1) exec 8>&- ;; 2) exec 7>&- ;; esac
for n in $(echo "$got" | fold -w1); do echo "$who since $(date +%H:%M:%S)" > "$dir/$n.who"; done
( exec 7>&- 8>&-; sleep "${GT_SETTLE:-45}" ) >/dev/null 2>&1 < /dev/null &
exec 9>&-
rm -f "$mine"; trap - EXIT
echo "engine-slot: go" >&2
# The command must not hold the turn itself: the first editor starts helpers that outlive it and would keep it. A watcher holds it for as long as the command runs.
( while kill -0 "$me" 2>/dev/null; do sleep 1; done ) >/dev/null 2>&1 < /dev/null &
exec 7>&- 8>&-
exec "$@"
