#!/bin/bash
# cap.sh NAME SECONDS "keys": records the running Flycast window while keys are pressed -> work/media/cap/NAME.mp4 (1280x960, 30 fps) + NAME.png, one picture every 2 s
cd "$(dirname "$0")/.."; mkdir -p work/media/cap; o=work/media/cap/$1
osascript -l JavaScript tools/winid.js $(cat work/fc/pid) > work/fc/win
work/rec $(cat work/fc/win) $2 $o.raw.mp4 & r=$!; sleep 1
osascript -l JavaScript tools/key.js $(cat work/fc/pid) $3 >/dev/null; wait $r
ffmpeg -y -loglevel error -i $o.raw.mp4 -vf "crop=1280:960:0:56,fps=30" -c:v libx264 -crf 14 -preset fast -an $o.mp4 && rm $o.raw.mp4
ffmpeg -y -loglevel error -i $o.mp4 -vf "fps=1/2,scale=200:-1,tile=10x6" -frames:v 1 $o.png; echo "$1 done"
