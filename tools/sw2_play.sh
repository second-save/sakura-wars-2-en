#!/bin/sh
# sw2_play.sh DISC.gdi: boot Sakura 2, load the system file and start episode 1 up to its title card (SAVE=save2 has the system file)
cd "$(dirname "$0")/.."; [ -f work/fc/pid ] && kill -9 $(cat work/fc/pid) 2>/dev/null
SAVE=save2 tools/fc.sh "$1"
osascript -l JavaScript tools/key.js $(cat work/fc/pid) w10000 start w4000 start w4000 start w4000 start w4000 start w4000 a w3000 a w3500 a w3500 start w4000 start w4000 start w4000 a w3000 a w3000 start w4000 a w3000 a w3000 a w3000 start w4000 start w4000 start w3000 >/dev/null
