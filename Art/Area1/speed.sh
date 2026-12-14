#!/usr/bin/env bash
# Frames a second of the area at 1440p, hidden, at a few places: Art/Area1/speed.sh [start shop yard ...]   Takes both engine turns, so nothing else runs; GT_ALONE= takes one, and shares the card.
cd "$(dirname "$0")/../.." || exit 1
declare -A P=([start]="-160 120 180 1 -3" [cross]="2040 -240 170 6 90" [shop]="2060 860 180 -4 100" [corridor]="1390 1790 180 -2 0" [yard]="2660 2620 180 2 122" [gallery]="1090 2780 170 0 88" [plaza]="1850 5840 180 4 90")
for n in "${@:-start}"; do
  read -r x y z pitch yaw <<<"${P[$n]}"; rm -rf Saved/Profiling/CSV
  GT_ALONE="${GT_ALONE-1}" GT_SETTLE=1 env -u DISPLAY -u WAYLAND_DISPLAY SDL_VIDEODRIVER=dummy Tools/engine-slot.sh timeout 110 "${UE_ROOT:-$HOME/Applications/UE_5.9.0}/Engine/Binaries/Linux/UnrealEditor" "$PWD/GameTest.uproject" /Game/Maps/Lvl_Area1 -game -RenderOffscreen -Unattended -NoSplash -NoSound -windowed -ResX=2560 -ResY=1440 -ForceRes -nolimit -csvGpuStats -ExitAfterCsvProfiling -ExecCmds="BugItGo $x $y $z $pitch $yaw 0, r.SetRes 2560x1440w, csvprofile frames=900" -stdout > "Saved/speed_$n.log" 2>&1 &
  game=$!; most=0; while kill -0 $game 2>/dev/null; do m=$(nvidia-smi --query-compute-apps=used_memory,name --format=csv,noheader,nounits | awk -F, '/UnrealEditor/{s+=$1} END{print s+0}'); [ "$m" -gt "$most" ] && most=$m; sleep 1; done; echo "$n: most memory on the card $most MB"
  python3 - "$n" <<'PY'
import csv, glob, sys
f = sorted(glob.glob("Saved/Profiling/CSV/**/*.csv", recursive=True))
if not f: print(sys.argv[1], "no recording"); sys.exit()
rows = [r for r in csv.reader(open(f[-1], errors="ignore"))]; head = rows[0]; body = [r for r in rows[1:] if len(r) >= len(head) - 2 and r[0] != head[0]]
def col(n):
    i = head.index(n) if n in head else None; out = []
    for r in body[len(body) // 2:]:
        try: out.append(float(r[i]))
        except (ValueError, IndexError, TypeError): pass
    return sorted(out)
ms = col("FrameTime"); g = col("GPUTime"); mid = lambda a: a[len(a) // 2] if a else 0
print(sys.argv[1], len(ms), "frames: middle", round(mid(ms), 1), "ms =", round(1000 / max(mid(ms), .01)), "fps, slowest 1 in 100", round(ms[int(len(ms) * .99)], 1) if ms else 0, "ms, card", round(mid(g), 1), "ms")
PY
done
