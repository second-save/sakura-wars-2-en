#!/bin/sh
# keys.sh SHOT key...  send keys to the running Flycast, then save work/fc/shots/SHOT.png
cd "$(dirname "$0")/.."; N=$1; shift
osascript -l JavaScript tools/key.js $(cat work/fc/pid) "$@" >/dev/null; tools/shot.sh $N
