#!/bin/sh
# Sakura 1: cold-boot DISC.gdi, load system file, new game, skip movies up to the letter in Episode 1
cd "$(dirname "$0")/.."
tools/fc.sh "$1" >/dev/null; sleep 5
osascript -l JavaScript tools/key.js $(cat work/fc/pid) start w1500 start w1500 start w2500 a w2500 a w2500 a w1500 start w2500 start w2000 a w2000 a w3000 a w4000 start w3500 start w2500 start w2500 a w2500 >/dev/null
