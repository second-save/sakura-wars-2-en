#!/bin/sh
# run.sh WIDTH "keys" "keys" ... : after each key group take a shot; one sheet -> work/fc/shots/s.png
cd "$(dirname "$0")/.."; W=$1; shift; i=0; L=""
for k in "$@"; do i=$((i+1)); osascript -l JavaScript tools/key.js $(cat work/fc/pid) $k >/dev/null; tools/shot.sh r$i; L="$L work/fc/shots/r$i.png"; done
work/venv/bin/python tools/sheet.py work/fc/shots/s.png $W $L
