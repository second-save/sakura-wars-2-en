#!/bin/sh
# Screenshot the running Flycast to work/fc/shots/NAME.png (640 px wide). Uses its own F12 screenshot, so the window may be hidden;
# Flycast writes to ~/Pictures: only the file it has just made is moved here.
cd "$(dirname "$0")/.."; rm -f "work/fc/shots/$1.png"; touch work/fc/mark
osascript -l JavaScript tools/key.js $(cat work/fc/pid) k111 >/dev/null
for i in 1 2 3 4 5 6 7 8 9 10; do
  f=$(find ~/Pictures -maxdepth 1 -name 'Flycast-*.png' -newer work/fc/mark | head -1)
  [ -n "$f" ] && sleep 0.1 && mv "$f" "work/fc/shots/$1.png" && sips -Z 640 "work/fc/shots/$1.png" >/dev/null && exit 0
  sleep 0.1
done; echo "no screenshot"; exit 1
