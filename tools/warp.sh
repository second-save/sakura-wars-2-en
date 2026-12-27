#!/bin/sh
# warp.sh DISC SCENE [end]: start Flycast at the first frame of a scene, or (end) in its battle
# needs work/program.state, a state taken at the Program menu of build/sw1/s1d1
cd "$(dirname "$0")/.."; [ -f work/fc/pid ] && kill -9 $(cat work/fc/pid) 2>/dev/null
work/venv/bin/python tools/sw1_warp.py $1 $2 $3 || exit 1
STATE=work/program.state tools/fc.sh $PWD/build/warp/disc.gdi >/dev/null
osascript -l JavaScript tools/key.js $(cat work/fc/pid) w800 a w3000 >/dev/null
