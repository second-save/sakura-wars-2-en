#!/bin/sh
# warp.sh DISC SCENE [end|over]: start Flycast at the first frame of a scene, in its battle (end), or right after it (over)
# needs work/program-DISC.state, made by progstate.sh
cd "$(dirname "$0")/.."; [ -f work/fc/pid ] && kill -9 $(cat work/fc/pid) 2>/dev/null
work/venv/bin/python tools/sw1_warp.py $1 $2 $3 || exit 1
STATE=work/program-$1.state tools/fc.sh $PWD/build/warp/disc.gdi >/dev/null
osascript -l JavaScript tools/key.js $(cat work/fc/pid) w800 a w3000 >/dev/null
