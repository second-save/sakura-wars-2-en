#!/bin/sh
# progstate.sh DISC: boot build/sw1/DISC, walk to the Program menu and save work/program-DISC.state for warp.sh (after every exe or font change)
cd "$(dirname "$0")/.."; [ -f work/fc/pid ] && kill -9 $(cat work/fc/pid) 2>/dev/null
work/venv/bin/python tools/sw1_warp.py $1 boot || exit 1
tools/fc.sh $PWD/build/warp/disc.gdi >/dev/null; P=$(cat work/fc/pid)
osascript -l JavaScript tools/key.js $P w10000 start w3500 start w3500 start w4000 start w4000 a w3500 a w3500 start w4000 a w3500 a w3500 >/dev/null
tools/shot.sh prog-$1
osascript -l JavaScript tools/key.js $P tab w700 right right down right w300 k49 w2000 >/dev/null
cp work/fc/${SAVE:-save}/disc.state work/program-$1.state && ls -l work/program-$1.state
