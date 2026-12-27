#!/bin/sh
# snap.sh NAME: Flycast save state of the running game -> work/snap/NAME.state (SAVE as in fc.sh)
cd "$(dirname "$0")/.."; mkdir -p work/snap; S=work/fc/${SAVE:-save}/disc.state; rm -f "$S"
osascript -l JavaScript tools/key.js $(cat work/fc/pid) tab w700 right right down right w300 k49 w2000 >/dev/null
cp "$S" "work/snap/$1.state"
