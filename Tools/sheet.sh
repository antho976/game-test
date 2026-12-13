#!/usr/bin/env bash
# Tiles screenshots into one image. usage: sheet.sh out.png columns a.png b.png ...
out=$1; cols=$2; shift 2; n=$#; rows=$(( (n + cols - 1) / cols )); args=(); for f in "$@"; do args+=(-i "$f"); done
f=""; for i in $(seq 0 $((n-1))); do f+="[$i:v]scale=960:-2,setsar=1[v$i];"; done
l=""; for i in $(seq 0 $((n-1))); do l+="[v$i]"; done
g=""; for i in $(seq 0 $((n-1))); do c=$((i%cols)); r=$((i/cols)); x=0; y=0; [ $c -gt 0 ] && x=$(printf 'w0+%.0s' $(seq 1 $c) | sed 's/+$//'); [ $r -gt 0 ] && y=$(printf 'h0+%.0s' $(seq 1 $r) | sed 's/+$//'); g+="${x}_${y}|"; done
ffmpeg -v error -y "${args[@]}" -filter_complex "$f${l}xstack=inputs=$n:layout=${g%|}:fill=black" -frames:v 1 "$out"
