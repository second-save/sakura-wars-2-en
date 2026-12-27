#!/bin/sh
# tour.sh N KEYS [WIDTH]: press KEYS N times, one shot after each -> work/fc/shots/s.png (frames identical to the last one are skipped)
cd "$(dirname "$0")/.."; i=0; L=""; rm -f work/fc/shots/t*.png; P=""
while [ $i -lt $1 ]; do i=$((i+1)); osascript -l JavaScript tools/key.js $(cat work/fc/pid) $2 >/dev/null; tools/shot.sh t$i; [ -f work/fc/shots/t$i.png ] || continue
  M=$(md5 -q work/fc/shots/t$i.png); [ "$M" != "$P" ] && L="$L work/fc/shots/t$i.png"; P=$M; done
work/venv/bin/python tools/sheet.py work/fc/shots/s.png ${3:-360} $L
